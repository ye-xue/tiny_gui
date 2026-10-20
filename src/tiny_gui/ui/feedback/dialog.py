"""
Dialog 对话框组件
基于 Modal 的模态对话框，支持多种类型和自定义内容
"""

from typing import TYPE_CHECKING, Callable, List, Optional, Tuple, Union

from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..display.icons import CheckCircle, Close, CloseCircle, ExclamationCircle, InfoCircle, QuestionCircle
from ..enums import ComponentType, DialogType, MainAxisAlignment, MainAxisSize
from ._overlay_base import _OverlayComponentBase, resolve_command_window, schedule_overlay_destroy
from .modal import Modal

if TYPE_CHECKING:
    from ..window import Window


class Dialog(_OverlayComponentBase):
    """
    对话框组件 - 基于 Modal 的模态对话框

    特性：
    - 基于 Modal 遮罩层，阻止底层交互
    - 支持多种类型（info/success/warning/error/confirm）
    - 支持自定义标题、内容、底部按钮
    - 支持自定义内容组件（child）
    - 点击遮罩可配置是否关闭
    - ESC 键关闭

    用法：
        dialog = Dialog(title="提示", content="操作成功")
        dialog.show()

        dialog = Dialog(
            title="确认",
            content="确定要删除吗？",
            type=DialogType.CONFIRM,
            on_confirm=lambda: print("确认"),
            on_cancel=lambda: print("取消")
        )
        dialog.show()

    """

    # Dialog 通过内部 Modal 间接注册到浮层栈（content_stack），自身不注册
    _overlay_layer_name = None

    # ── 声明式属性（reactive_attr）──
    close_on_esc = reactive_attr(default=True, invalidates=None)

    # type/title/content/show_close_button/dialog_width/confirm_text/cancel_text 保留手写 property：
    # setter 触发 _build_dialog_content() 子组件重建；
    # visible/close_on_click_mask/dialog_type 为代理 / 多字段联动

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
        width: Optional[int] = None,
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
            dialog_type: 对话框类型别名，优先于 type
            close_on_click_mask: 点击遮罩是否关闭
            close_on_esc: 是否支持 ESC 键关闭
            show_close_button: 是否显示关闭按钮
            width: 对话框宽度，None 时使用主题 modal_width
            on_confirm: 确认按钮回调
            on_cancel: 取消按钮回调
            on_close: 关闭回调
            confirm_text: 确认按钮文字
            cancel_text: 取消按钮文字
        """
        # 唯一例外（§11）：基类 Component.__init__ 的 kwargs 循环会在 super() 期间
        # 触发 visible setter（读取 self._modal），故必须前置初始化
        self._modal: Optional[Modal] = None

        super().__init__(**kwargs)

        # 例外：type/title/content/show_close_button/dialog_width/confirm_text/cancel_text 的 setter
        # 均触发 _build_dialog_content()（依赖 _type/_title/_show_close_button 等字段已初始化），
        # 且访问 self.visible（依赖 _modal）。init 阶段直接赋私有字段，末尾统一调用一次 _build_dialog_content()。
        actual_type = dialog_type if dialog_type is not None else type
        self._type = self.convert_enum(actual_type, DialogType)
        self._title = title
        self._content = content
        self._show_close_button = show_close_button
        self._close_on_click_mask = close_on_click_mask
        self._dialog_width = width
        self._confirm_text = confirm_text
        self._cancel_text = cancel_text
        self._custom_child = child
        self._on_confirm = on_confirm
        self._on_cancel = on_cancel
        self._on_close = on_close

        self._dialog_container = None
        self._dialog_body = None

        # property 参数走 setter（visible setter 依赖 _modal，已前置）
        self.visible = False
        self.close_on_esc = close_on_esc

        self._build_dialog_content()

        self.on(EventType.KEY_DOWN, self._handle_key_down)

    @property
    def type(self) -> DialogType:
        return self._type

    @type.setter
    def type(self, value: DialogType):
        self._type = self.convert_enum(value, DialogType)
        was_visible = self.visible
        self._build_dialog_content()
        if was_visible and self._modal is not None:
            self._modal.show()
        self.request_layout()

    @property
    def dialog_type(self) -> DialogType:
        return self._type

    @dialog_type.setter
    def dialog_type(self, value):
        self.type = value

    @property
    def visible(self) -> bool:
        if self._modal:
            return self._modal.visible
        return self._visible

    @visible.setter
    def visible(self, value):
        if self._visible == value and not (self._modal and self._modal.visible != value):
            return
        self._visible = value
        if self._modal:
            self._modal.visible = value
        if getattr(self, "_is_mounted", False):
            self.request_layout()

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        self._title = value
        was_visible = self.visible
        self._build_dialog_content()
        if was_visible and self._modal is not None:
            self._modal.show()
        self.request_layout()

    @property
    def content(self) -> str:
        return self._content

    @content.setter
    def content(self, value: str):
        self._content = value
        was_visible = self.visible
        self._build_dialog_content()
        if was_visible and self._modal is not None:
            self._modal.show()
        self.request_layout()

    @property
    def close_on_click_mask(self) -> bool:
        return self._close_on_click_mask

    @close_on_click_mask.setter
    def close_on_click_mask(self, value: bool):
        self._close_on_click_mask = value
        if self._modal:
            self._modal.close_on_click = value
        self.request_layout()

    @property
    def show_close_button(self) -> bool:
        return self._show_close_button

    @show_close_button.setter
    def show_close_button(self, value: bool):
        self._show_close_button = value
        was_visible = self.visible
        self._build_dialog_content()
        if was_visible and self._modal is not None:
            self._modal.show()
        self.request_layout()

    @property
    def dialog_width(self) -> Optional[int]:
        return self._dialog_width

    @dialog_width.setter
    def dialog_width(self, value: Optional[int]):
        self._dialog_width = value
        was_visible = self.visible
        self._build_dialog_content()
        if was_visible and self._modal is not None:
            self._modal.show()
        self.request_layout()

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
        was_visible = self.visible
        self._build_dialog_content()
        if was_visible and self._modal is not None:
            self._modal.show()
        self.request_layout()

    @property
    def cancel_text(self) -> str:
        return self._cancel_text

    @cancel_text.setter
    def cancel_text(self, value: str):
        self._cancel_text = value
        was_visible = self.visible
        self._build_dialog_content()
        if was_visible and self._modal is not None:
            self._modal.show()
        self.request_layout()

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

        self._dialog_body = Column(
            children=children,
            spacing=0,
            padding=20,
            main_axis_size=MainAxisSize.MIN,
        )

        self._dialog_container = Container(
            child=self._dialog_body,
            width=self.effective_dialog_width,
            color=theme_manager.current_theme.bg_elevated,
            border_radius=theme_manager.current_theme.border_radius,
        )

        self._modal = Modal(
            child=self._dialog_container,
            close_on_click=self._close_on_click_mask,
            on_close=self._handle_close,
            on_click_mask=self._handle_mask_click,
        )
        # 虚拟子组件也建立父链：Modal 是 Dialog 逻辑子树的一部分（布局/事件由
        # Dialog 转发），只是不作为 _children 绘制。父链让浮层宿主能识别它
        # “已由组件树拥有”，避免再次 add_child 到 Window 或强制显示。
        self._modal.parent = self

    def on_mount(self):
        """挂载时注册主题监听：主题切换时重建内容（构建期烘焙的主题色/字号需要刷新）。"""
        super().on_mount()
        theme_manager.add_listener(self._on_theme_changed)

    def on_unmount(self):
        theme_manager.remove_listener(self._on_theme_changed)
        super().on_unmount()

    def _on_theme_changed(self, theme_name: str):
        was_visible = self.visible
        self._build_dialog_content()
        if was_visible and self._modal is not None:
            self._modal.show()
        self.request_layout()

    def show(self):
        """显示对话框（代理到内部 Modal）。"""
        if self._modal:
            self._modal.show()
        self._visible = True
        if getattr(self, "_is_mounted", False):
            self.request_layout()

    def hide(self):
        """隐藏对话框（代理到内部 Modal）。"""
        if self._modal:
            self._modal.hide()
        self._visible = False
        if getattr(self, "_is_mounted", False):
            self.request_layout()

    def is_open(self) -> bool:
        return self._modal.is_open() if self._modal else self._visible

    def _handle_confirm(self):
        if self._on_confirm:
            self._on_confirm()
        self.hide()

    def _handle_cancel(self):
        if self._on_cancel:
            self._on_cancel()
        self.hide()

    def _handle_close(self):
        if self._on_close:
            self._on_close()
        if self._modal is not None and self._modal.is_open():
            self.hide()

    def _handle_mask_click(self):
        if self._on_close:
            self._on_close()
        self.hide()

    def _handle_key_down(self, event):
        if self.close_on_esc and hasattr(event, "key") and event.key:
            if event.key.key_name == "Escape":
                self._handle_cancel()
                event.stop_propagation()

    @property
    def virtual_children(self):
        """Dialog 的虚拟子组件为内部 Modal（通过 all_children 参与树遍历）。"""
        return [self._modal] if self._modal else []

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._modal is None or not self._modal.is_open():
            self.width = 0
            self.height = 0
            return (0.0, 0.0)

        self.width = constraints.max_width
        self.height = constraints.max_height

        if self._modal:
            modal_w, modal_h = self._modal.layout(constraints)
            self._modal.set_bounds_internal(0, 0, modal_w, modal_h)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._modal is None or not self._modal.is_open():
            return

        # 已挂载时 Modal 注册在浮层栈，由窗口的浮层渲染路径统一绘制
        # （base 子组件 + 浮层栈：浮层在 base 之后绘制，层级更高）。此处再绘制会
        # 导致同一 Modal 双绘：遮罩 alpha 双重合成（本层副本压暗遮罩）、文本
        # 抗锯齿叠加、绘制开销翻倍。未注册（未挂载）时回退直接绘制。
        window = self.get_root_window()
        if window is not None and window.content_stack.contains(self._modal):
            return

        self._modal.paint(context)

    def find_component_at(self, x: float, y: float):
        if self._modal is None or not self._modal.is_open():
            return None
        return self._modal.find_component_at(x, y)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if self._modal is None or not self._modal.is_open():
            return False
        return bool(self._modal.hit_test(window_mouse_x, window_mouse_y))

    # ==================== 命令式 API（Naive UI useDialog 风格）====================
    #
    # 用法：
    #     Dialog.info("提示", "内容")                        # 一行命令弹出
    #     Dialog.confirm("确认", "确定吗？", on_confirm=fn)  # 确认框
    #     Dialog.create(child=MyPanel(), title="自定义")     # 自定义内容
    #
    # 自动完成：解析窗口（单窗口架构 O(1)）→ 创建实例 → 挂载窗口树
    # （触发内部 Modal 注册 Overlay 栈）→ 显示。关闭后延迟
    # COMMAND_DESTROY_DELAY_MS 自动从窗口卸载销毁，无需预先创建/持有组件。

    @classmethod
    def info(cls, title: str = "", content: str = "", **kwargs) -> "Dialog":
        """命令式显示 info 对话框。

        Returns:
            已显示的 Dialog 实例（关闭后自动销毁，勿复用）。
        """
        return cls._show_command(DialogType.INFO, title, content, **kwargs)

    @classmethod
    def success(cls, title: str = "", content: str = "", **kwargs) -> "Dialog":
        """命令式显示 success 对话框。

        Returns:
            已显示的 Dialog 实例（关闭后自动销毁，勿复用）。
        """
        return cls._show_command(DialogType.SUCCESS, title, content, **kwargs)

    @classmethod
    def warning(cls, title: str = "", content: str = "", **kwargs) -> "Dialog":
        """命令式显示 warning 对话框。

        Returns:
            已显示的 Dialog 实例（关闭后自动销毁，勿复用）。
        """
        return cls._show_command(DialogType.WARNING, title, content, **kwargs)

    @classmethod
    def error(cls, title: str = "", content: str = "", **kwargs) -> "Dialog":
        """命令式显示 error 对话框。

        Returns:
            已显示的 Dialog 实例（关闭后自动销毁，勿复用）。
        """
        return cls._show_command(DialogType.ERROR, title, content, **kwargs)

    @classmethod
    def confirm(cls, title: str = "", content: str = "", **kwargs) -> "Dialog":
        """命令式显示 confirm 确认框（确认/取消双按钮）。

        Args:
            title: 标题文字
            content: 内容文字
            **kwargs: 其余 Dialog 构造参数（on_confirm/on_cancel/on_close 等）

        Returns:
            已显示的 Dialog 实例（关闭后自动销毁，勿复用）。
        """
        return cls._show_command(DialogType.CONFIRM, title, content, **kwargs)

    @classmethod
    def create(cls, child: Optional[Component] = None, title: str = "", **kwargs) -> "Dialog":
        """命令式显示自定义内容对话框（等同 Naive UI 的 dialog.create）。

        Args:
            child: 自定义内容组件，优先于 content
            title: 标题文字
            **kwargs: 其余 Dialog 构造参数（on_confirm/on_close/width 等）

        Returns:
            已显示的 Dialog 实例（关闭后自动销毁，勿复用）。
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
    ) -> "Dialog":
        """命令式创建并显示对话框（各命令类方法的内部实现）。

        流程：解析目标窗口 → 包装 on_close（用户回调 + 延迟自动销毁）→
        创建实例 → add_child + mount（触发内部 Modal 注册 Overlay 栈）→
        show() 显示。

        Args:
            dialog_type: 对话框类型
            title: 标题文字
            content: 内容文字
            window: 目标窗口，None 时自动解析当前窗口（单窗口架构）
            **kwargs: 其余 Dialog 构造参数；on_close 会被包装以支持自动销毁

        Returns:
            已显示的 Dialog 实例。关闭后自动销毁，调用方不应复用；
            需要编程控制时可保留引用调用 hide()/show()。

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

        def _on_close():
            if user_on_close is not None:
                user_on_close()
            schedule_overlay_destroy(target_win, dialog)

        kwargs.setdefault("type", dialog_type)
        dialog = cls(title=title, content=content, on_close=_on_close, **kwargs)

        win.add_child(dialog)
        dialog.mount()
        dialog.show()
        return dialog
