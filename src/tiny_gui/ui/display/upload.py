"""Upload 上传组件（文件选择 / 拖放 / 文件列表 / 进度 / 大小与类型限制）。

组件只负责文件收集、校验、列表展示与进度绘制；真正的网络上传由业务层完成，
通过 ``set_progress`` 回写进度与状态。

参数对齐 AntD 6：``file_list`` / ``accept`` / ``before_upload`` / ``max_count`` /
``show_upload_list``；``max_size`` / ``on_reject`` 为 tiny_gui 扩展。
"""

import mimetypes
import os
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

from ...core import Font, Rect
from ...core.animation import AnimationController, CurvedAnimation, Curves, Tween
from ...core.events import EventType
from ...core.logger import logger
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from .._metrics import upload_metrics
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..motion import animation_manager_of, motion_duration

__all__ = ["Upload", "UploadFile"]


@dataclass
class UploadFile:
    """上传条目（progress 0-100；status: ready/uploading/done/error）。"""

    name: str
    path: str
    size: int = 0
    progress: float = 0.0
    status: str = "ready"
    error: str = ""


def _normalize_accept(accept: Union[str, Sequence[str], None]) -> List[str]:
    """accept 归一化为小写 token 列表（.ext / mime/type / type/*）。"""
    if accept is None:
        return []
    tokens = accept.split(",") if isinstance(accept, str) else list(accept)
    return [str(token).strip().lower() for token in tokens if str(token).strip()]


class Upload(Component):
    """文件上传组件。

    用法::

        upload = Upload(
            accept=".png,.jpg",
            max_size=5 * 1024 * 1024,
            before_upload=lambda file: file.size > 0,
            on_change=lambda files: ...,
        )
        upload.add_files(["C:/tmp/a.png"])
        upload.set_progress(upload.file_list[0], 50)
    """


    # ── 声明式属性（reactive_attr）──
    before_upload: Optional[Callable[[UploadFile], Optional[bool]]] = reactive_attr(
        default=None, invalidates=None
    )
    max_count: Optional[int] = reactive_attr(default=None, invalidates=None)
    show_upload_list = reactive_attr(default=True, invalidates="layout")
    max_size: Optional[int] = reactive_attr(default=None, invalidates=None)
    multiple = reactive_attr(default=True, invalidates=None)
    on_change: Optional[Callable[[List[UploadFile]], None]] = reactive_attr(
        default=None, invalidates=None
    )
    on_reject: Optional[Callable[[str, str], None]] = reactive_attr(default=None, invalidates=None)
    button_text = reactive_attr(default="点击或拖拽文件到此区域", invalidates="layout")

    # accept 保留手写 property：setter 需归一化扩展名 / MIME 列表
    _accept: List[str]

    @property
    def accept(self) -> List[str]:
        return list(self._accept)

    @accept.setter
    def accept(self, value: Optional[Union[str, Sequence[str]]]):
        normalized = _normalize_accept(value)
        if getattr(self, "_accept", None) == normalized:
            return
        self._accept = normalized
        self.request_repaint()

    def __init__(
        self,
        file_list: Optional[List[UploadFile]] = None,
        accept: Union[str, Sequence[str]] = "",
        before_upload: Optional[Callable[[UploadFile], Optional[bool]]] = None,
        max_count: Optional[int] = None,
        show_upload_list: bool = True,
        max_size: Optional[int] = None,
        multiple: bool = True,
        on_change: Optional[Callable[[List[UploadFile]], None]] = None,
        on_reject: Optional[Callable[[str, str], None]] = None,
        button_text: str = "点击或拖拽文件到此区域",
        key=None,
        **kwargs,
    ):
        """
        Args:
            file_list: 初始文件列表（AntD fileList）
            accept: 允许的类型（AntD accept；逗号分隔的扩展名 / MIME，如 ".png,image/*"）
            before_upload: 添加前钩子 ``fn(file) -> bool | None``；返回 False 拒绝该文件
            max_count: 文件数量上限（None 不限制）
            show_upload_list: 是否显示文件列表（False 时仅保留拖放区）
            max_size: 单文件最大字节数（tiny_gui 扩展；None 不限制）
            multiple: 是否允许多选
            on_change: 文件列表变化回调（添加/删除/清空；载荷为文件列表）
            on_reject: 校验失败回调 ``(path, reason)``（tiny_gui 扩展）
            button_text: 拖放区提示文本
        """
        super().__init__(key=key, **kwargs)
        self._files: List[UploadFile] = list(file_list or [])
        self._accept: List[str] = []
        self.accept = _normalize_accept(accept)
        self.before_upload = before_upload
        self.max_count = max_count
        self.show_upload_list = bool(show_upload_list)
        self.max_size = max_size
        self.multiple = bool(multiple)
        self.on_change = on_change
        self.on_reject = on_reject
        self.button_text = button_text
        self._hovered = False
        self._remove_hovered: Optional[int] = None
        self._remove_rects: List[Tuple[float, float, float, float]] = []
        # 进度条绘制期过渡（antd Upload 复用 Progress：条宽 0.3s easeInOutCirc，
        # 时长读主题 duration_slow token）。逐帧只 request_repaint，不触发布局；
        # 列表增删的 appear/leave 属批次 3，本批不做。
        self._display_progress: Dict[int, float] = {}
        self._progress_tweens: Dict[int, Tween] = {}
        self._progress_ctrl = AnimationController(0.0)
        self._progress_curved = CurvedAnimation(self._progress_ctrl, Curves.ease_in_out_circ)
        self._progress_ctrl.add_listener(self._on_progress_frame)

        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.DROP_FILES, self._handle_drop)

    # ==================== 文件 API ====================

    @property
    def _drop_height(self) -> int:
        """拖放区高度：每次读当前主题 metrics（B3-11：构造期快照跨主题失效）。"""
        return int(upload_metrics()["drop_height"])

    @property
    def _row_height(self) -> int:
        """文件行高：每次读当前主题 metrics（B3-11）。"""
        return int(upload_metrics()["row_height"])

    @property
    def _pad(self) -> int:
        """列表上下内边距：每次读当前主题 metrics（B3-11）。"""
        return int(upload_metrics()["pad"])

    @property
    def file_list(self) -> List[UploadFile]:
        """当前文件列表（只读副本）。"""
        return list(self._files)

    @file_list.setter
    def file_list(self, value: Optional[List[UploadFile]]):
        self._files = list(value or [])
        self._remove_hovered = None
        self.request_layout()
        self.request_repaint()

    def add_files(self, paths: Sequence[str]) -> List[UploadFile]:
        """添加文件（按 accept / 大小 / before_upload / 数量校验；返回成功条目）。"""
        added: List[UploadFile] = []
        existing = {entry.path for entry in self._files}
        for path in paths:
            if not self.multiple and (self._files or added):
                self._reject(path, "仅允许单个文件")
                break
            if self.max_count is not None and len(self._files) >= self.max_count:
                self._reject(path, f"超过文件数量上限（{self.max_count}）")
                continue
            if path in existing:
                continue
            reason = self._validate(path)
            if reason is not None:
                self._reject(path, reason)
                continue
            try:
                size = os.path.getsize(path)
            except OSError:
                size = 0
            entry = UploadFile(name=os.path.basename(path) or path, path=path, size=size)
            if self.before_upload is not None and self.before_upload(entry) is False:
                self._reject(path, "before_upload 拒绝")
                continue
            self._files.append(entry)
            added.append(entry)
            existing.add(path)
        if added:
            self.request_layout()
            self._emit_change()
        return added

    def remove_file(self, target) -> bool:
        entry = self._resolve(target)
        if entry is None:
            return False
        self._files.remove(entry)
        self.request_layout()
        self.request_repaint()
        self._emit_change()
        return True

    def clear(self) -> None:
        if not self._files:
            return
        self._files.clear()
        self.request_layout()
        self.request_repaint()
        self._emit_change()

    def set_progress(self, target, progress: float, status: Optional[str] = None) -> None:
        """更新进度（0-100）与状态（uploading / done / error）。

        进度条宽度在绘制期以 0.3s（theme.duration_slow）过渡到新值；动效关闭 /
        无 animation_manager 时直接落终值。状态文本仍立即反映目标进度（antd 语义）。
        """
        entry = self._resolve(target)
        if entry is None:
            return
        previous = entry.progress
        entry.progress = max(0.0, min(100.0, float(progress)))
        if status is not None:
            entry.status = status
        elif entry.progress >= 100:
            entry.status = "done"
        elif entry.progress > 0:
            entry.status = "uploading"
        self._start_progress_transition(entry, previous)
        self.request_repaint()

    # ==================== 进度条绘制期过渡 ====================

    def _start_progress_transition(self, entry: UploadFile, previous: float) -> None:
        """把单个条目从当前显示值过渡到目标进度（可中断：从当前插值续播）。"""
        key = id(entry)
        target = entry.progress
        display = self._display_progress.get(key, previous)
        if display == target:
            self._display_progress[key] = target
            self._progress_tweens.pop(key, None)
            return
        duration = motion_duration("slow")
        manager = animation_manager_of(self)
        if manager is None or duration <= 0.0:
            # 降级路径：无动画环境 / 动效关闭 → 直接落终值
            self._display_progress[key] = target
            self._progress_tweens.pop(key, None)
            self._stop_progress_animation()
            return
        # 重启动画时把其余在途补间重定基到当前显示值，避免进度回跳
        for other_key, other_tween in self._progress_tweens.items():
            other_tween.begin = self._display_progress.get(other_key, other_tween.begin)
        self._progress_tweens[key] = Tween(display, target)
        self._progress_ctrl.duration = duration
        self._progress_ctrl.reset()
        self._progress_ctrl.forward()
        manager.register(self._progress_ctrl)

    def _on_progress_frame(self) -> None:
        """controller listener：按曲线进度更新各条目的显示值并逐帧失效。"""
        if self._progress_ctrl.is_animation_active():
            progress = self._progress_curved.value
            for key, tween in self._progress_tweens.items():
                self._display_progress[key] = tween.lerp(progress)
        else:
            for key, tween in self._progress_tweens.items():
                self._display_progress[key] = tween.end
            self._progress_tweens.clear()
        self.request_repaint()

    def _stop_progress_animation(self) -> None:
        """停止并注销进度过渡 controller（降级 / 卸载），在途补间落终值。"""
        for key, tween in self._progress_tweens.items():
            self._display_progress[key] = tween.end
        self._progress_tweens.clear()
        self._progress_ctrl.stop()
        manager = animation_manager_of(self)
        if manager is not None:
            manager.unregister(self._progress_ctrl)

    def _prune_progress_state(self) -> None:
        """清理已移除条目的过渡状态（进度 / 补间），避免字典随增删泄漏。"""
        live = {id(entry) for entry in self._files}
        for key in list(self._display_progress):
            if key not in live:
                del self._display_progress[key]
        for key in list(self._progress_tweens):
            if key not in live:
                del self._progress_tweens[key]

    def _resolve(self, target) -> Optional[UploadFile]:
        if isinstance(target, UploadFile):
            return target if target in self._files else None
        for entry in self._files:
            if entry.path == target or entry.name == target:
                return entry
        return None

    def _validate(self, path: str) -> Optional[str]:
        if self.accept and not self._matches_accept(path):
            suffix = os.path.splitext(path)[1].lower()
            return f"不支持的文件类型：{suffix or '无扩展名'}"
        if self.max_size is not None:
            try:
                size = os.path.getsize(path)
            except OSError:
                return "无法读取文件"
            if size > self.max_size:
                return f"文件超过大小限制（{self.max_size} 字节）"
        return None

    def _matches_accept(self, path: str) -> bool:
        suffix = os.path.splitext(path)[1].lower()
        mime = (mimetypes.guess_type(path)[0] or "").lower()
        for token in self.accept:
            if token.startswith("."):
                if suffix == token:
                    return True
            elif "/" in token:
                if token.endswith("/*"):
                    if mime.startswith(token[:-1]):
                        return True
                elif mime == token:
                    return True
            elif suffix == f".{token}":
                return True
        return False

    def _reject(self, path: str, reason: str) -> None:
        if self.on_reject is not None:
            self.on_reject(path, reason)

    def _emit_change(self) -> None:
        if self.on_change is not None:
            self.on_change(self.file_list)

    # ==================== 选择 / 拖放 ====================

    def on_mount(self):
        # 拖放是窗口级能力（Windows 后端 DragAcceptFiles），组件挂载时确保根窗口接受外部拖入
        window = self.get_root_window()
        if window is not None:
            window.enable_file_drop(True)

    def on_unmount(self):
        """卸载时关闭本组件独占的窗口级文件拖放能力（仍有其他 Upload 时保留）。"""
        window = self.get_root_window()
        self._stop_progress_animation()
        super().on_unmount()
        if window is not None and not _window_has_upload(window, exclude=self):
            window.enable_file_drop(False)

    def _open_dialog(self):
        window = self.get_root_window()
        if window is None:
            return
        try:
            result = window.system_dialogs.open_file(
                title="选择文件",
                filters=self._dialog_filters(),
                multi_select=self.multiple,
            )
        except Exception:
            logger.warning("打开文件选择对话框失败", exc_info=True)
            return
        if not result:
            return
        paths = [result] if isinstance(result, str) else list(result)
        self.add_files(paths)

    def _dialog_filters(self) -> Optional[List[Tuple[str, str]]]:
        """系统对话框过滤器；Win32 单个过滤器条目内多个模式用 ``;`` 分隔。"""
        extensions: List[str] = []
        for token in self.accept:
            if token.startswith("."):
                extensions.append(token)
            elif "/" not in token:
                extensions.append(f".{token}")
        if not extensions:
            return None
        return [("允许的文件", ";".join(f"*{ext}" for ext in extensions))]

    def _handle_drop(self, event):
        drop = getattr(event, "drop", None)
        if drop is None:
            return
        if not self.hit_test(drop.x, drop.y):
            return
        self.add_files(drop.files)
        event.stop_propagation()

    # ==================== 鼠标 ====================

    def _remove_rect_at(self, lx: float, ly: float) -> int:
        for index, (x, y, w, h) in enumerate(self._remove_rects):
            if x <= lx <= x + w and y <= ly <= y + h:
                return index
        return -1

    def _handle_mouse_down(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        index = self._remove_rect_at(event.local_x, event.local_y)
        if index >= 0 and index < len(self._files):
            self.remove_file(self._files[index])
            event.stop_propagation()
            return
        if event.local_y < self._drop_height:
            self._open_dialog()
            event.stop_propagation()

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        index = self._remove_rect_at(event.local_x, event.local_y)
        if index != self._remove_hovered:
            self._remove_hovered = index if index >= 0 else None
            self.request_repaint()
        self.set_cursor(CursorType.HAND if (index >= 0 or event.local_y < self._drop_height) else CursorType.ARROW)

    def _handle_mouse_enter(self, event):
        self._hovered = True
        self.request_repaint()

    def _handle_mouse_leave(self, event):
        self._hovered = False
        self._remove_hovered = None
        self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    # ==================== 布局 / 绘制 ====================

    def get_preferred_size(self) -> Tuple[float, float]:
        height = self._drop_height + self._pad
        if self.show_upload_list and self._files:
            height += len(self._files) * self._row_height + self._pad
        return (320.0, float(height))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        self._remove_rects = []
        if self.show_upload_list:
            metrics = upload_metrics()
            row_padding_x = int(metrics["row_padding_x"])
            remove_size = int(metrics["remove_size"])
            row_gap = int(metrics["row_gap"])
            hit_y = (self._row_height - row_gap - remove_size) / 2
            for index in range(len(self._files)):
                y = self._drop_height + self._pad + index * self._row_height
                # 删除按钮命中矩形：行内垂直居中，右缘与视觉 hover 底色同列
                self._remove_rects.append(
                    (self.width - remove_size - row_padding_x + row_gap, y + hit_y, remove_size, remove_size)
                )
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        self._prune_progress_state()
        t = theme_manager.current_theme
        metrics = upload_metrics()
        row_padding_x = metrics["row_padding_x"]
        row_padding_y = metrics["row_padding_y"]
        status_width = metrics["status_width"]
        bar_width = metrics["bar_width"]
        bar_height = metrics["bar_height"]
        remove_size = metrics["remove_size"]
        row_gap = metrics["row_gap"]
        # 行有效高度（行距从行高里扣除，行底色之间留出间隙）
        row_height = self._row_height - row_gap
        # 进度条胶囊半径 = 条高/2（antd Upload 复用 Progress 的 lineBorderRadius，§0.1 B-2）
        bar_radius = bar_height / 2
        # 窄宽/多文件时行内坐标可能为负或越出布局矩形：统一裁剪到自身范围，
        # 避免画到相邻组件上（红线 2：越界绘制必须有边界）
        context.save_clip()
        context.clip_rect(0, 0, max(0.0, self.width), max(0.0, self.height))
        try:
            # 拖放区
            drop_rect = Rect(0, 0, self.width, self._drop_height)
            context.draw_rectangle(
                drop_rect,
                fill_color=t.fill_quaternary if self._hovered else t.bg_container,
                border_color=t.primary if self._hovered else t.border_secondary,
                border_width=1,
                radius=t.border_radius_sm,
            )
            font = Font(size=t.font_size_base, weight=400)
            _, text_h = context.measure_text(self.button_text, font)
            context.draw_text(
                self.button_text,
                Rect(
                    max(0.0, (self.width - self._measure(context, self.button_text, font)) / 2),
                    (self._drop_height - text_h) / 2,
                    max(0.0, self.width),
                    text_h,
                ),
                font,
                t.text_secondary,
            )

            # 文件列表
            row_font = Font(size=t.font_size_sm, weight=400)
            # 文件名可用宽度 = 行宽 - 右侧状态/进度/删除区预留（豁免几何：预留宽度非间距令牌）
            name_width = max(0.0, self.width - 160)
            for index, entry in enumerate(self._files if self.show_upload_list else []):
                y = self._drop_height + self._pad + index * self._row_height
                row_top = y + row_padding_y
                context.draw_rectangle(
                    Rect(0, y, max(0.0, self.width), row_height),
                    fill_color=t.fill_quaternary,
                    radius=t.border_radius_sm,
                )
                name = self._truncate(context, entry.name, max(1.0, name_width), row_font)
                context.draw_text(name, Rect(row_padding_x, row_top, name_width, 18), row_font, t.text)
                status_text = self._status_text(entry)
                context.draw_text(
                    status_text,
                    Rect(max(0.0, self.width - status_width * 2), row_top, status_width, 18),
                    row_font,
                    t.error if entry.status == "error" else t.text_secondary,
                )
                # 进度条：底端对齐删除按钮左侧（行内垂直居中）
                bar = Rect(
                    max(0.0, self.width - (row_padding_x + remove_size + row_gap + bar_width)),
                    y + (row_height - bar_height) / 2,
                    bar_width,
                    bar_height,
                )
                context.draw_rectangle(bar, fill_color=t.fill_secondary, radius=bar_radius)
                # 进度条宽度读绘制期过渡值（0.3s easeInOutCirc；关闭动效直接落终值）
                display_progress = self._display_progress.get(id(entry), entry.progress)
                progress = max(0.0, min(100.0, display_progress)) / 100.0
                if progress > 0:
                    color = t.success if entry.status == "done" else (t.error if entry.status == "error" else t.primary)
                    context.draw_rectangle(
                        Rect(bar.x, bar.y, bar.width * progress, bar.height), fill_color=color, radius=bar_radius
                    )
                # 删除图标：与 hover 底色同心（16px 盒内画 8px 叉）
                hover_size = remove_size + row_gap
                hover_x = max(0.0, self.width - remove_size - row_padding_x)
                hover_y = y + (row_height - hover_size) / 2
                if index == self._remove_hovered:
                    context.draw_rectangle(
                        Rect(hover_x, hover_y, hover_size, hover_size),
                        fill_color=t.fill_tertiary,
                        radius=hover_size / 2,
                    )
                cx = hover_x + hover_size / 2
                cy = hover_y + hover_size / 2
                context.draw_line(cx - 4, cy - 4, cx + 4, cy + 4, t.text_secondary, 1.2)
                context.draw_line(cx + 4, cy - 4, cx - 4, cy + 4, t.text_secondary, 1.2)
        finally:
            context.restore_clip()

    @staticmethod
    def _status_text(entry: UploadFile) -> str:
        if entry.status == "error":
            return "失败"
        if entry.status == "done":
            return "完成"
        if entry.status == "uploading":
            return f"{int(entry.progress)}%"
        return Upload._format_size(entry.size)

    @staticmethod
    def _format_size(size: int) -> str:
        if size < 1024:
            return f"{size} B"
        if size < 1024 * 1024:
            return f"{size / 1024:.1f} KB"
        return f"{size / (1024 * 1024):.1f} MB"

    @staticmethod
    def _measure(context: IGraphicsContext, text: str, font: Font) -> float:
        try:
            return float(context.measure_text(text, font)[0])
        except Exception:
            return float(len(text) * font.size * 0.6)

    def _truncate(self, context: IGraphicsContext, text: str, max_width: float, font: Font) -> str:
        if self._measure(context, text, font) <= max_width:
            return text
        result = text
        while result and self._measure(context, result + "…", font) > max_width:
            result = result[:-1]
        return result + "…" if result else ""

    def find_component_at(self, x: float, y: float):
        if not self.visible or not self.contains_point(x, y):
            return None
        return self


def _window_has_upload(window: Any, exclude: Optional[Component] = None) -> bool:
    """窗口组件树内是否还有其它 Upload（卸载时决定关闭文件拖放能力）。"""
    root = getattr(window, "overlay_host", None)
    if root is None:
        return False
    stack: List[Any] = [root]
    while stack:
        node = stack.pop()
        if isinstance(node, Upload) and node is not exclude:
            return True
        stack.extend(getattr(node, "all_children", ()))
    return False
