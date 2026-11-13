"""Upload 上传组件（文件选择 / 拖放 / 文件列表 / 进度 / 大小与类型限制）。

组件只负责文件收集、校验、列表展示与进度绘制；真正的网络上传由业务层完成，
通过 ``set_progress`` 回写进度与状态。
"""

import os
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Tuple

from ...core import Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component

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


class Upload(Component):
    """文件上传组件。

    用法::

        upload = Upload(
            file_types=[".png", ".jpg"],
            max_size=5 * 1024 * 1024,
            on_change=lambda files: ...,
        )
        upload.add_files(["C:/tmp/a.png"])
        upload.set_progress(upload.files[0], 50)
    """

    _DROP_HEIGHT = 84
    _ROW_HEIGHT = 28
    _PAD = 8

    def __init__(
        self,
        files: Optional[List[UploadFile]] = None,
        file_types: Optional[Sequence[str]] = None,
        max_size: Optional[int] = None,
        multiple: bool = True,
        on_change: Optional[Callable[[List[UploadFile]], None]] = None,
        on_reject: Optional[Callable[[str, str], None]] = None,
        button_text: str = "点击或拖拽文件到此区域",
        key=None,
    ):
        """
        Args:
            files: 初始文件列表
            file_types: 允许的扩展名（如 [".png", ".jpg"]；None 不限制）
            max_size: 单文件最大字节数（None 不限制）
            multiple: 是否允许多选
            on_change: 文件列表变化回调（添加/删除/清空）
            on_reject: 校验失败回调 ``(path, reason)``
            button_text: 拖放区提示文本
        """
        super().__init__(key=key)
        self._files: List[UploadFile] = list(files or [])
        self.file_types = [str(ext).lower() for ext in (file_types or [])]
        self.max_size = max_size
        self.multiple = bool(multiple)
        self.on_change = on_change
        self.on_reject = on_reject
        self.button_text = button_text
        self._hovered = False
        self._remove_hovered: Optional[int] = None
        self._remove_rects: List[Tuple[float, float, float, float]] = []

        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.DROP_FILES, self._handle_drop)

    # ==================== 文件 API ====================

    @property
    def files(self) -> List[UploadFile]:
        return list(self._files)

    def add_files(self, paths: Sequence[str]) -> List[UploadFile]:
        """添加文件（按类型/大小校验；返回成功添加的条目）。"""
        added: List[UploadFile] = []
        existing = {entry.path for entry in self._files}
        for path in paths:
            if not self.multiple and (self._files or added):
                self._reject(path, "仅允许单个文件")
                break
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
        """更新进度（0-100）与状态（uploading / done / error）。"""
        entry = self._resolve(target)
        if entry is None:
            return
        entry.progress = max(0.0, min(100.0, float(progress)))
        if status is not None:
            entry.status = status
        elif entry.progress >= 100:
            entry.status = "done"
        elif entry.progress > 0:
            entry.status = "uploading"
        self.request_repaint()

    def _resolve(self, target) -> Optional[UploadFile]:
        if isinstance(target, UploadFile):
            return target if target in self._files else None
        for entry in self._files:
            if entry.path == target or entry.name == target:
                return entry
        return None

    def _validate(self, path: str) -> Optional[str]:
        if self.file_types:
            suffix = os.path.splitext(path)[1].lower()
            if suffix not in self.file_types:
                return f"不支持的文件类型：{suffix or '无扩展名'}"
        if self.max_size is not None:
            try:
                size = os.path.getsize(path)
            except OSError:
                return "无法读取文件"
            if size > self.max_size:
                return f"文件超过大小限制（{self.max_size} 字节）"
        return None

    def _reject(self, path: str, reason: str) -> None:
        if self.on_reject is not None:
            self.on_reject(path, reason)

    def _emit_change(self) -> None:
        if self.on_change is not None:
            self.on_change(self.files)

    # ==================== 选择 / 拖放 ====================

    def _open_dialog(self):
        window = self.get_root_window()
        if window is None:
            return
        try:
            filters = [("允许的文件", " ".join(f"*{ext}" for ext in self.file_types))] if self.file_types else None
            result = window.system_dialogs.open_file(
                title="选择文件",
                filters=filters,
                multi_select=self.multiple,
            )
        except Exception:
            return
        if not result:
            return
        paths = [result] if isinstance(result, str) else list(result)
        self.add_files(paths)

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
        if event.local_y < self._DROP_HEIGHT:
            self._open_dialog()
            event.stop_propagation()

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        index = self._remove_rect_at(event.local_x, event.local_y)
        if index != self._remove_hovered:
            self._remove_hovered = index if index >= 0 else None
            self.request_repaint()
        self.set_cursor(CursorType.HAND if (index >= 0 or event.local_y < self._DROP_HEIGHT) else CursorType.ARROW)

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
        height = self._DROP_HEIGHT + self._PAD
        if self._files:
            height += len(self._files) * self._ROW_HEIGHT + self._PAD
        return (320.0, float(height))

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        self._remove_rects = []
        for index in range(len(self._files)):
            y = self._DROP_HEIGHT + self._PAD + index * self._ROW_HEIGHT
            self._remove_rects.append((self.width - 22, y + 5, 16, 16))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        t = theme_manager.current_theme
        # 拖放区
        drop_rect = Rect(0, 0, self.width, self._DROP_HEIGHT)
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
                (self.width - self._measure(context, self.button_text, font)) / 2,
                (self._DROP_HEIGHT - text_h) / 2,
                self.width,
                text_h,
            ),
            font,
            t.text_secondary,
        )

        # 文件列表
        row_font = Font(size=t.font_size_sm, weight=400)
        for index, entry in enumerate(self._files):
            y = self._DROP_HEIGHT + self._PAD + index * self._ROW_HEIGHT
            context.draw_rectangle(
                Rect(0, y, self.width, self._ROW_HEIGHT - 2), fill_color=t.fill_quaternary, radius=4
            )
            name = self._truncate(context, entry.name, self.width - 160, row_font)
            context.draw_text(name, Rect(8, y + 5, self.width - 160, 18), row_font, t.text)
            status_text = self._status_text(entry)
            context.draw_text(
                status_text,
                Rect(self.width - 140, y + 5, 70, 18),
                row_font,
                t.error if entry.status == "error" else t.text_secondary,
            )
            # 进度条
            bar = Rect(self.width - 66, y + 11, 40, 4)
            context.draw_rectangle(bar, fill_color=t.fill_secondary, radius=2)
            progress = max(0.0, min(100.0, entry.progress)) / 100.0
            if progress > 0:
                color = t.success if entry.status == "done" else (t.error if entry.status == "error" else t.primary)
                context.draw_rectangle(
                    Rect(bar.x, bar.y, bar.width * progress, bar.height), fill_color=color, radius=2
                )
            # 删除按钮
            if index == self._remove_hovered:
                context.draw_rectangle(
                    Rect(self.width - 24, y + 4, 18, 18), fill_color=t.fill_tertiary, radius=9
                )
            cx, cy = self.width - 15, y + 13
            context.draw_line(cx - 4, cy - 4, cx + 4, cy + 4, t.text_secondary, 1.2)
            context.draw_line(cx + 4, cy - 4, cx - 4, cy + 4, t.text_secondary, 1.2)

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
