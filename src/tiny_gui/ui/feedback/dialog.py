"""
Dialog 对话框组件（单组件模型，O4.1）

遮罩由 Dialog 自身绘制，面板是它的子组件；浮层模式下 Dialog 本身就是
``"modal"`` 命名层里的条目（``layer=None`` 时内联渲染，无遮罩）。
"""

from typing import TYPE_CHECKING, Callable, List, Optional, Tuple, Union

from ...core import Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..display.icons import CheckCircle, Close, CloseCircle, ExclamationCircle, InfoCircle, QuestionCircle
from ..enums import ComponentType, DialogType, MainAxisAlignment, MainAxisSize
from ..overlay.component import _AnimatedOverlayBase, resolve_command_window, schedule_overlay_destroy

if TYPE_CHECKING:
    from ..overlay.handle import OverlayHandle
    from ..window import Window


class Dialog(_AnimatedOverlayBase):
    """
    对话框组件（单组件模型）

    浮层模式（默认 ``layer="modal"``）：Dialog 自身是 modal 层条目，绘制全窗
    遮罩并把面板居中；点击遮罩 / ESC / 关闭按钮走组件内部处理。
    内联模式（显式 ``layer=None``）：只渲染面板，无遮罩、不进浮层栈。

    特性：
    - 基于全窗遮罩，阻止底层交互（barrier 由宿主层统一拦截）
    - 支持多种类型（info/success/warning/error/confirm）
    - 支持自定义标题、内容、底部按钮、child 子树
    - 点击遮罩（可配置）与 ESC 关闭
    - 声明式开关 ``open=``（Signal getter 自动订阅）
    """

    # 单组件模型（O4.1）：Dialog 自身以默认层 "modal" 采用；
    # 显式 ``layer=None`` 时内联渲染（O2.1）
    default_layer = "modal"

    # ── 声明式属性（reactive_attr）──
    close_on_esc = reactive_attr(default=True, invalidates=None)

    # type/title/content/show_close_button/dialog_width/confirm_text/cancel_text 保留手写 property：
    # setter 触发 _build_dialog_content() 子组件重建；
    # visible/close_on_click_mask/dialog_type 为代理 / 多字段联动

    #: 面板容器 / 面板内容（单组件模型：均为 Dialog 的子组件）
    _dialog_container: Optional[Component]
    _dialog_body: Optional[Component]

    _TYPE_ICON_MAP = {
        DialogType.INFO: InfoCircle,
        DialogType.SUCCESS: CheckCircle,
        DialogType.WARNING: ExclamationCircle,
        DialogType.ERROR: CloseCircle,
        DialogType.CONFIRM: QuestionCircle,
    }

    _TYPE_COLOR_MAP = {
        DialogType.INFO: "info",
        DialogType.SUCCESS: "success",
        DialogType.WARNING: "warning",
        DialogType.ERROR: "error",
        DialogType.CONFIRM: "warning",
    }

    def __init__(
        self,
        title: str = "",
        content: str = "",
        child: Optional[Component] = None,
        type: Union[DialogType, str] = DialogType.INFO,
        dialog_type: Optional[Union[DialogType, str]] = None,
        close_on_click_mask: bool = False,
        close_on_esc: bool = True,
        show_close_button: bool = True,
        dialog_width: Optional[int] = None,
        on_confirm: Optional[Callable] = None,
        on_cancel: Optional[Callable] = None,
        on_close: Optional[Callable] = None,
        confirm_text: str = "确定",
        cancel_text: str = "取消",
        **kwargs,
    ):
        """
        Args:
            title: 标题文字
            content: 内容文字
            child: 自定义内容组件，优先级高于 content
            type: 对话框类型，可选值 INFO/SUCCESS/WARNING/ERROR/CONFIRM
            dialog_type: 等价于 ``type``（旧别名，新代码用 ``type``），优先于 type
            close_on_click_mask: 点击遮罩是否关闭
            close_on_esc: 是否支持 ESC 键关闭
            show_close_button: 是否显示关闭按钮
            dialog_width: 对话框宽度，None 时使用主题 modal_width
            on_confirm: 确认按钮回调
            on_cancel: 取消按钮回调
            on_close: 关闭回调
            confirm_text: 确认按钮文字
            cancel_text: 取消按钮文字
        """
        if "width" in kwargs:
            raise TypeError("Dialog(width=...) 已移除，请改用 dialog_width=...")
        # 例外（§11）：Component.__init__ 的 kwargs 循环会在 super() 期间触发
        # open setter（响应式绑定立即执行一次）；此时 _anim_ctrl/_on_close 尚未就绪，
        # 用就绪标记把初始赋值降级为「只记可见性」，挂载后再走 show/hide 语义。
        self._dialog_ready = False

        super().__init__(**kwargs)

        # 例外：type/title/content/show_close_button/dialog_width/confirm_text/cancel_text 的 setter
        # 均触发 _build_dialog_content()（依赖 _type/_title/_show_close_button 等字段已初始化），
        # init 阶段直接赋私有字段，末尾统一调用一次 _build_dialog_content()。
        actual_type = dialog_type if dialog_type is not None else type
        self._type = self.convert_enum(actual_type, DialogType)
        self._title = title
        self._content = content
        self._show_close_button = show_close_button
        self._close_on_click_mask = close_on_click_mask
        self._dialog_width = dialog_width
        self._confirm_text = confirm_text
        self._cancel_text = cancel_text
        self._custom_child = child
        self._on_confirm = on_confirm
        self._on_cancel = on_cancel
        self._on_close = on_close

        self._dialog_container = None
        self._dialog_body = None

        # property 参数走 setter（visible 由 _AnimatedOverlayBase 提供）
        self._visible = False
        self.close_on_esc = close_on_esc

        self._build_dialog_content()
        # ESC 与遮罩点击（单组件模型：Dialog 自身即 modal 层条目）
        self.on(EventType.KEY_DOWN, self._handle_key_down)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        self._dialog_ready = True

    @property
    def type(self) -> DialogType:
        return self._type

    @type.setter
    def type(self, value: DialogType):
        self._type = self.convert_enum(value, DialogType)
        self._rebuild_modal()

    @property
    def dialog_type(self) -> DialogType:
        return self._type

    @dialog_type.setter
    def dialog_type(self, value):
        self.type = value

    @property
    def open(self) -> bool:
        """声明式开关（``open=signal``）：True 显示、False 隐藏（带进场/退场动画）。"""
        return self._visible

    @open.setter
    def open(self, value: bool):
        if not self._dialog_ready:
            # init 期（kwargs 绑定首次求值）：只记录目标可见性
            self._visible = bool(value)
            return
        if bool(value):
            self.show()
        else:
            self.hide()

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        self._title = value
        self._rebuild_modal()

    @property
    def content(self) -> str:
        return self._content

    @content.setter
    def content(self, value: str):
        self._content = value
        self._rebuild_modal()

    @property
    def close_on_click_mask(self) -> bool:
        return self._close_on_click_mask

    @close_on_click_mask.setter
    def close_on_click_mask(self, value: bool):
        self._close_on_click_mask = value
        self.request_layout()

    @property
    def show_close_button(self) -> bool:
        return self._show_close_button

    @show_close_button.setter
    def show_close_button(self, value: bool):
        self._show_close_button = value
        self._rebuild_modal()

    @property
    def dialog_width(self) -> Optional[int]:
        return self._dialog_width

    @dialog_width.setter
    def dialog_width(self, value: Optional[int]):
        self._dialog_width = value
        self._rebuild_modal()

    @property
    def effective_dialog_width(self) -> int:
        """最终生效的对话框宽度（用户值优先于主题 modal_width）。"""
        if self._dialog_width is not None:
            return self._dialog_width
        return theme_manager.current_theme.modal_width

    @property
    def confirm_text(self) -> str:
        return self._confirm_text

    @confirm_text.setter
    def confirm_text(self, value: str):
        self._confirm_text = value
        self._rebuild_modal()

    @property
    def cancel_text(self) -> str:
        return self._cancel_text

    @cancel_text.setter
    def cancel_text(self, value: str):
        self._cancel_text = value
        self._rebuild_modal()

    def _build_dialog_content(self):
        from ..display import Text
        from ..display.button import Button
        from ..layouts import Column, Row, SizedBox
        from ..layouts.container import Container

        children: List[Component] = []

        header_children: List[Component] = []
        icon_fn = self._TYPE_ICON_MAP.get(self._type)
        if icon_fn:
            color_type = self._TYPE_COLOR_MAP.get(self._type, "info")
            icon_color = getattr(theme_manager.current_theme, color_type, theme_manager.current_theme.text_secondary)
            header_children.append(icon_fn(size=theme_manager.current_theme.font_size_xl, color=icon_color))
            header_children.append(SizedBox(width=8))

        header_children.append(
            Text(
                text=self._title or "提示",
                font_size=theme_manager.current_theme.font_size_lg,
                bold=True,
            )
        )

        header = Row(children=header_children, spacing=0)

        if self._show_close_button:
            close_btn = Close(size=14, color=theme_manager.current_theme.text_tertiary, on_click=self._handle_close)
            header = Row(
                children=[header, close_btn],
                main_axis_align=MainAxisAlignment.SPACE_BETWEEN,
                spacing=0,
            )

        children.append(header)

        children.append(SizedBox(height=12))

        if self._custom_child:
            children.append(self._custom_child)
        elif self._content:
            content_text = Text(
                text=self._content,
                font_size=theme_manager.current_theme.font_size_base,
                type=ComponentType.DEFAULT,
                wrap=True,
            )
            children.append(content_text)

        children.append(SizedBox(height=16))

        footer_children: List[Component] = []

        if self._type == DialogType.CONFIRM or self._on_cancel:
            footer_children.append(
                Button(
                    text=self._cancel_text,
                    on_click=self._handle_cancel,
                )
            )
            footer_children.append(SizedBox(width=8))

        btn_type = ComponentType.PRIMARY
        if self._type == DialogType.SUCCESS:
            btn_type = ComponentType.SUCCESS
        elif self._type == DialogType.WARNING:
            btn_type = ComponentType.WARNING
        elif self._type == DialogType.ERROR:
            btn_type = ComponentType.ERROR

        footer_children.append(
            Button(
                text=self._confirm_text,
                type=btn_type,
                on_click=self._handle_confirm,
            )
        )

        footer = Row(
            children=footer_children,
            spacing=0,
            main_axis_align=MainAxisAlignment.END,
        )
        children.append(footer)

        old_container = self._dialog_container
        self._dialog_body = Column(
            children=children,
            spacing=0,
            padding=20,
            main_axis_size=MainAxisSize.MIN,
        )

        container = Container(
            child=self._dialog_body,
            width=self.effective_dialog_width,
            color=theme_manager.current_theme.bg_elevated,
            border_radius=theme_manager.current_theme.border_radius,
        )
        self._dialog_container = container
        # 单组件模型（O4.1）：面板是 Dialog 的子组件，遮罩由 Dialog 自身绘制
        if old_container is not None and old_container is not container and old_container.parent is self:
            self.remove_child(old_container)
        if container.parent is not self:
            self.add_child(container)

    # ==================== 放置 / 重建 ====================

    def _is_inline(self) -> bool:
        """显式 ``layer=None``：内联渲染（无遮罩、无浮层栈）。"""
        return self.effective_layer is None

    def _on_layer_changed(self):
        # 层策略变化只影响遮罩/尺寸：请求重布局即可（条目由 adopt 换层处理）
        if getattr(self, "_is_mounted", False):
            self.request_layout()

    def _rebuild_modal(self):
        """重建对话框内容（属性/主题变化，方法名沿用）：保留显示状态。"""
        was_visible = self.visible
        self._build_dialog_content()
        if was_visible and not self.visible:
            self.show()
        if getattr(self, "_is_mounted", False):
            self.request_layout()

    def on_mount(self):
        super().on_mount()
        theme_manager.add_listener(self._on_theme_changed)

    def on_unmount(self):
        theme_manager.remove_listener(self._on_theme_changed)
        super().on_unmount()

    def _on_theme_changed(self, theme_name: str):
        self._rebuild_modal()

    def _on_show(self):
        pass

    def _on_hide(self):
        """隐藏完成（含退出动画启动）时触发 on_close（与 0.7 控制器行为一致）。"""
        if self._on_close:
            self._on_close()

    def _handle_confirm(self):
        if self._on_confirm:
            self._on_confirm()
        self.hide()

    def _handle_cancel(self):
        if self._on_cancel:
            self._on_cancel()
        self.hide()

    def _handle_close(self):
        if self._visible:
            self.hide()

    def _handle_mask_click(self):
        if self._visible:
            self.hide()

    def _handle_mouse_down(self, event):
        """遮罩点击：面板内不消费（事件沿逻辑树冒泡）；遮罩消费并按配置关闭。"""
        if self._is_inline() or not hasattr(event, "mouse") or not event.mouse:
            return
        container = self._dialog_container
        if container is None:
            return
        local_x = event.local_x - container.offset_x
        local_y = event.local_y - container.offset_y
        if 0 <= local_x <= container.width and 0 <= local_y <= container.height:
            return
        if self._close_on_click_mask:
            self._handle_mask_click()
        event.stop_propagation()

    def _handle_key_down(self, event):
        if self.close_on_esc and hasattr(event, "key") and event.key:
            if event.key.key_name == "Escape":
                self._handle_cancel()
                event.stop_propagation()

    # ==================== 布局 / 绘制 / 命中 ====================

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        container = self._dialog_container
        if container is None or not self.visible:
            self.width = 0
            self.height = 0
            return (0.0, 0.0)
        if self._is_inline():
            child_w, child_h = container.layout(
                BoxConstraints.loose(constraints.max_width, constraints.max_height)
            )
            self.width, self.height = constraints.constrain(child_w, child_h)
            container.set_bounds_internal(0, 0, child_w, child_h)
            return (self.width, self.height)

        # 浮层模式：铺满窗口（遮罩），面板居中
        self.width, self.height = constraints.constrain(
            constraints.max_width, constraints.max_height
        )
        child_w, child_h = container.layout(
            BoxConstraints.loose(self.width, self.height)
        )
        container.set_bounds_internal(
            max(0.0, (self.width - child_w) / 2.0),
            max(0.0, (self.height - child_h) / 2.0),
            child_w,
            child_h,
        )
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self.visible:
            return
        progress = self._anim_tween.value
        if progress <= 0:
            return
        if not self._is_inline():
            mask = theme_manager.current_theme.bg_mask
            # mask.a 已是 0-255（主题 bg_mask 0.45 → 114）；动画进度只做缩放，
            # 不能再乘 255（否则会钳制为不透明黑，Modal 同款公式见 modal.py）。
            mask_alpha = int(mask.a * progress)
            context.draw_rectangle(
                Rect(0, 0, self.width, self.height),
                fill_color=mask.with_alpha(mask_alpha),
            )
            if progress < 1.0:
                context.set_opacity(progress)
        for child in self._children:
            if child.visible:
                child.paint(context)

    def find_component_at(self, x: float, y: float):
        container = self._dialog_container
        if not self.visible or container is None:
            return None
        local_x = x - container.offset_x
        local_y = y - container.offset_y
        if self._is_inline():
            return container.find_component_at(local_x, local_y)
        if 0 <= local_x <= container.width and 0 <= local_y <= container.height:
            return container.find_component_at(local_x, local_y)
        # 遮罩命中：返回 Dialog 自身，让遮罩点击/外点关闭由本组件处理
        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        return False

    # ==================== 命令式 API（Naive UI useDialog 风格）====================
    #
    # 用法：
    #     Dialog.info("提示", "内容")                        # 一行命令弹出
    #     Dialog.confirm("确认", "确定吗？", on_confirm=fn)  # 确认框
    #     Dialog.create(child=MyPanel(), title="自定义")     # 自定义内容
    #
    # 自动完成：解析窗口（单窗口架构 O(1)）→ 创建实例 →
    # ``show_overlay``（adopt 到 modal 层并显示）→ 返回 ``OverlayHandle``。
    # 关闭后延迟 COMMAND_DESTROY_DELAY_MS 自动销毁，无需预先挂树。

    @classmethod
    def info(cls, title: str = "", content: str = "", **kwargs) -> "OverlayHandle":
        """命令式显示 info 对话框。

        Returns:
            ``OverlayHandle``（组件用 ``handle.component``；关闭后自动销毁，勿复用）。
        """
        return cls._show_command(DialogType.INFO, title, content, **kwargs)

    @classmethod
    def success(cls, title: str = "", content: str = "", **kwargs) -> "OverlayHandle":
        """命令式显示 success 对话框。

        Returns:
            ``OverlayHandle``（组件用 ``handle.component``；关闭后自动销毁，勿复用）。
        """
        return cls._show_command(DialogType.SUCCESS, title, content, **kwargs)

    @classmethod
    def warning(cls, title: str = "", content: str = "", **kwargs) -> "OverlayHandle":
        """命令式显示 warning 对话框。

        Returns:
            ``OverlayHandle``（组件用 ``handle.component``；关闭后自动销毁，勿复用）。
        """
        return cls._show_command(DialogType.WARNING, title, content, **kwargs)

    @classmethod
    def error(cls, title: str = "", content: str = "", **kwargs) -> "OverlayHandle":
        """命令式显示 error 对话框。

        Returns:
            ``OverlayHandle``（组件用 ``handle.component``；关闭后自动销毁，勿复用）。
        """
        return cls._show_command(DialogType.ERROR, title, content, **kwargs)

    @classmethod
    def confirm(cls, title: str = "", content: str = "", **kwargs) -> "OverlayHandle":
        """命令式显示 confirm 确认框（确认/取消双按钮）。

        Args:
            title: 标题文字
            content: 内容文字
            **kwargs: 其余 Dialog 构造参数（on_confirm/on_cancel/on_close 等）

        Returns:
            ``OverlayHandle``（组件用 ``handle.component``；关闭后自动销毁，勿复用）。
        """
        return cls._show_command(DialogType.CONFIRM, title, content, **kwargs)

    @classmethod
    def create(cls, child: Optional[Component] = None, title: str = "", **kwargs) -> "OverlayHandle":
        """命令式显示自定义内容对话框（等同 Naive UI 的 dialog.create）。

        Args:
            child: 自定义内容组件，优先于 content
            title: 标题文字
            **kwargs: 其余 Dialog 构造参数（on_confirm/on_close/dialog_width 等）

        Returns:
            ``OverlayHandle``（组件用 ``handle.component``；关闭后自动销毁，勿复用）。
        """
        kwargs["child"] = child
        return cls._show_command(DialogType.INFO, title, "", **kwargs)

    @classmethod
    def _show_command(
        cls,
        dialog_type: DialogType,
        title: str,
        content: str,
        *,
        window: Optional["Window"] = None,
        **kwargs,
    ) -> "OverlayHandle":
        """命令式创建并显示对话框（各命令类方法的内部实现）。

        流程：解析目标窗口 → 包装 on_close（用户回调 + 延迟自动销毁）→
        创建实例 → ``window.show_overlay``（adopt 到命名层并显示）。

        Args:
            dialog_type: 对话框类型
            title: 标题文字
            content: 内容文字
            window: 目标窗口，None 时自动解析当前窗口（单窗口架构）
            **kwargs: 其余 Dialog 构造参数（``layer`` 单独提取，默认 ``"modal"``）；
                on_close 会被包装以支持自动销毁

        Returns:
            ``OverlayHandle``；关闭后自动销毁，调用方不应复用组件。

        Raises:
            RuntimeError: 解析不到目标窗口（未创建 Window 且未显式传入 window=）
        """
        win = resolve_command_window(window)
        if win is None:
            raise RuntimeError(
                "命令式 Dialog 需要目标窗口：请先创建 Window"
                "（单窗口架构自动解析），或通过 window=... 显式指定"
            )
        # mypy：闭包不继承 if 窄化，用新变量固定非 Optional 类型
        target_win = win

        user_on_close = kwargs.pop("on_close", None)
        layer = kwargs.pop("layer", "modal")

        def _on_close():
            if user_on_close is not None:
                user_on_close()
            schedule_overlay_destroy(target_win, dialog)

        kwargs.setdefault("type", dialog_type)
        dialog = cls(title=title, content=content, on_close=_on_close, **kwargs)

        # 单组件模型：宿主 adopt 即挂载并显示；owner 固定为窗口，避免归属误判
        return target_win.show_overlay(dialog, layer=layer, owner=target_win)
