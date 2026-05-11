"""
Dialog 对话框组件
基于 Modal 的模态对话框，支持多种类型和自定义内容
"""

from typing import Optional, Callable, Tuple, Union, List
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens
from ..enums import DialogType, ComponentType, ComponentSize, MainAxisAlignment
from .modal import Modal


class Dialog(Component):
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

    _TYPE_ICON_MAP = {
        DialogType.INFO: "ℹ️",
        DialogType.SUCCESS: "✅",
        DialogType.WARNING: "⚠️",
        DialogType.ERROR: "❌",
        DialogType.CONFIRM: "❓",
    }

    _TYPE_COLOR_MAP = {
        DialogType.INFO: 'info',
        DialogType.SUCCESS: 'success',
        DialogType.WARNING: 'warning',
        DialogType.ERROR: 'danger',
        DialogType.CONFIRM: 'warning',
    }

    def __init__(
        self,
        title: str = "",
        content: str = "",
        child: Component = None,
        type: Union[DialogType, str] = DialogType.INFO,
        dialog_type: Union[DialogType, str] = None,
        close_on_click_mask: bool = False,
        close_on_esc: bool = True,
        show_close_button: bool = True,
        width: int = None,
        on_confirm: Callable = None,
        on_cancel: Callable = None,
        on_close: Callable = None,
        confirm_text: str = None,
        cancel_text: str = None,
        **kwargs
    ):
        super().__init__(**kwargs)

        actual_type = dialog_type if dialog_type is not None else type
        self.init_props(title=title, content=content, type=actual_type)
        self.visible = False
        self._custom_child = child
        self._close_on_click_mask = close_on_click_mask
        self._close_on_esc = close_on_esc
        self._show_close_button = show_close_button
        self._dialog_width = width or 420
        self._on_confirm = on_confirm
        self._on_cancel = on_cancel
        self._on_close = on_close
        self._confirm_text = confirm_text or "确定"
        self._cancel_text = cancel_text or "取消"
        self._hovered_close = False

        self._dialog_container = None
        self._dialog_body = None
        self._modal = None

        self._build_dialog_content()

        self.on(EventType.KEY_DOWN, self._handle_key_down)

    @property
    def type(self) -> DialogType:
        return self._type

    @type.setter
    def type(self, value: DialogType):
        self._type = self.convert_enum(value, DialogType)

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
        self._visible = value

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        self._title = value

    @property
    def content(self) -> str:
        return self._content

    @content.setter
    def content(self, value: str):
        self._content = value

    def _build_dialog_content(self):
        from ..layouts import Column, Row, SizedBox
        from ..display import Text, Divider
        from ..display.button import Button
        from ..layouts.container import Container

        children = []

        header_children = []
        icon = self._TYPE_ICON_MAP.get(self._type, "")
        if icon:
            header_children.append(
                Text(text=icon, font_size=DesignTokens.typography.FONT_SIZE_LG)
            )
            header_children.append(SizedBox(width=DesignTokens.spacing.SPACING_2))

        header_children.append(
            Text(
                text=self._title or "提示",
                font_size=DesignTokens.typography.FONT_SIZE_MD,
                bold=True,
            )
        )

        header = Row(children=header_children, spacing=0)
        children.append(header)

        children.append(SizedBox(height=DesignTokens.spacing.SPACING_3))

        if self._custom_child:
            children.append(self._custom_child)
        elif self._content:
            content_text = Text(
                text=self._content,
                font_size=DesignTokens.typography.FONT_SIZE_BASE,
                type=ComponentType.DEFAULT,
            )
            children.append(content_text)

        children.append(SizedBox(height=DesignTokens.spacing.SPACING_4))
        children.append(Divider())
        children.append(SizedBox(height=DesignTokens.spacing.SPACING_3))

        footer_children = []

        if self._type == DialogType.CONFIRM or self._on_cancel:
            footer_children.append(
                Button(
                    text=self._cancel_text,
                    on_click=self._handle_cancel,
                    size=ComponentSize.DEFAULT,
                )
            )
            footer_children.append(SizedBox(width=DesignTokens.spacing.SPACING_2))

        btn_type = ComponentType.PRIMARY
        if self._type == DialogType.SUCCESS:
            btn_type = ComponentType.SUCCESS
        elif self._type == DialogType.WARNING:
            btn_type = ComponentType.WARNING
        elif self._type == DialogType.ERROR:
            btn_type = ComponentType.DANGER

        footer_children.append(
            Button(
                text=self._confirm_text,
                type=btn_type,
                on_click=self._handle_confirm,
                size=ComponentSize.DEFAULT,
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
            padding=DesignTokens.spacing.SPACING_5,
        )

        border_radius = (
            DesignTokens.border_radius.RADIUS_DIALOG
            if hasattr(DesignTokens.border_radius, 'RADIUS_DIALOG')
            else DesignTokens.border_radius.RADIUS_MESSAGE
        )

        self._dialog_container = Container(
            child=self._dialog_body,
            width=self._dialog_width,
            color=DesignTokens.colors.bg_white,
            border_radius=border_radius,
            border_color=DesignTokens.colors.border_lighter,
            border_width=1,
        )

        self._modal = Modal(
            child=self._dialog_container,
            close_on_click=self._close_on_click_mask,
            on_close=self._handle_close,
        )

    def show(self):
        self._modal.show()
        self.request_layout()

    def hide(self):
        self._modal.hide()
        self.request_layout()

    def close(self):
        self.hide()

    def is_open(self) -> bool:
        return self._modal.is_open()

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

    def _handle_key_down(self, event):
        if self._close_on_esc and hasattr(event, 'key') and event.key:
            if event.key.key_name == 'Escape':
                self._handle_cancel()
                event.stop_propagation()

    @property
    def children(self):
        return [self._modal] if self._modal else []

    @children.setter
    def children(self, value):
        pass

    @property
    def virtual_children(self):
        return [self._modal] if self._modal else []

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self._modal.is_open():
            self.width = 0
            self.height = 0
            return (0, 0)

        self.width = constraints.max_width
        self.height = constraints.max_height

        if self._modal:
            modal_w, modal_h = self._modal.layout(constraints)
            self._modal.set_bounds_internal(0, 0, modal_w, modal_h)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self._modal.is_open():
            return

        self._modal.render(context)

        if self._show_close_button and self._title:
            self._render_close_button(context)

    def _render_close_button(self, context: IGraphicsContext):
        if not self._dialog_container:
            return

        close_size = DesignTokens.typography.FONT_SIZE_LG
        close_x = self._dialog_container.x + self._dialog_container.width - close_size - DesignTokens.spacing.SPACING_3
        close_y = self._dialog_container.y + DesignTokens.spacing.SPACING_3

        if self._hovered_close:
            bg_rect = Rect(close_x - 2, close_y - 2, close_size + 4, close_size + 4)
            bg_rgb = DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page)
            context.draw_rectangle(bg_rect, fill_color=Color.from_tuple(bg_rgb), radius=4)

        font = Font(size=close_size, weight=400)
        text_color_hex = DesignTokens.colors.text_secondary
        text_rgb = DesignTokens.colors.to_rgb(text_color_hex)
        text_color = Color.from_tuple(text_rgb)
        text_rect = Rect(close_x, close_y, close_size, close_size)
        context.draw_text("✕", text_rect, font, text_color)

    def find_component_at(self, x: float, y: float):
        if not self._modal.is_open():
            return None
        return self._modal.find_component_at(x, y)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self._modal.is_open():
            return False
        return self._modal.hit_test(window_mouse_x, window_mouse_y)
