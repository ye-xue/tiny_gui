"""
Alert 警告横幅组件
用于页面中展示重要的提示信息（组合式架构）
"""

from typing import Callable, List, Optional, Tuple, Union, cast

from ...core import Color
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..display import Text
from ..display.icons import CheckCircle, Close, CloseCircle, ExclamationCircle, InfoCircle
from ..enums import ComponentType
from ..layouts import Column, Container, Expanded, Row, SizedBox


class Alert(Component):
    """
    警告横幅组件

    组合式架构：
    Alert
    └── _root (Container: 类型对应背景色 + 边框 + 圆角)
        └── Row(padding)
            ├── Icon (类型对应图标 + 颜色)
            ├── SizedBox
            ├── Expanded(Column
            │       ├── Text(title, bold)
            │       └── Text(message)
            │   )
            └── Close 按钮 (closable 时)

    特性：
    - 支持四种类型（success/warning/danger/default）
    - 支持标题和描述
    - 支持关闭按钮
    - 支持居中显示

    用法：
        Alert(title="成功", message="操作已完成", type=ComponentType.SUCCESS)
        Alert(title="警告", message="请注意风险", type=ComponentType.WARNING, closable=True)

    """

    # 私有字段类型声明：property 在 __init__ 之前引用这些字段，需类级注解供 mypy 推断
    _type: ComponentType
    _title: str
    _message: str
    _closable: bool
    _show_icon: bool
    _center: bool
    _color: Optional[Color]

    def _get_type_colors(self) -> dict:
        """按类型从当前主题动态解析配色（主题切换安全，对齐 EP：bg=X_light9 / border=X_light8 / title=X）。"""
        theme = theme_manager.current_theme
        color_map = {
            ComponentType.SUCCESS: {
                "bg": theme.success_light9,
                "border": theme.success_light8,
                "title": theme.success,
                "icon": CheckCircle,
            },
            ComponentType.WARNING: {
                "bg": theme.warning_light9,
                "border": theme.warning_light8,
                "title": theme.warning,
                "icon": ExclamationCircle,
            },
            ComponentType.DANGER: {
                "bg": theme.error_light9,
                "border": theme.error_light8,
                "title": theme.error,
                "icon": CloseCircle,
            },
            ComponentType.INFO: {
                "bg": theme.info_light9,
                "border": theme.info_light8,
                "title": theme.info,
                "icon": InfoCircle,
            },
            ComponentType.DEFAULT: {
                "bg": theme.info_light9,
                "border": theme.info_light8,
                "title": theme.info,
                "icon": InfoCircle,
            },
        }
        return color_map.get(self._type, color_map[ComponentType.INFO])

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str):
        if self._title == value:
            return
        self._title = value
        self._rebuild()

    @property
    def message(self) -> str:
        return self._message

    @message.setter
    def message(self, value: str):
        if self._message == value:
            return
        self._message = value
        self._rebuild()

    @property
    def type(self) -> ComponentType:
        return self._type

    @type.setter
    def type(self, value):
        converted = self.convert_enum(value, ComponentType)
        if self._type == converted:
            return
        self._type = converted
        self._rebuild()

    @property
    def alert_type(self) -> ComponentType:
        return self._type

    @alert_type.setter
    def alert_type(self, value):
        self.type = value

    @property
    def closable(self) -> bool:
        return self._closable

    @closable.setter
    def closable(self, value: bool):
        if self._closable == value:
            return
        self._closable = value
        self._rebuild()

    @property
    def show_icon(self) -> bool:
        return self._show_icon

    @show_icon.setter
    def show_icon(self, value: bool):
        if self._show_icon == value:
            return
        self._show_icon = value
        self._rebuild()

    @property
    def center(self) -> bool:
        return self._center

    @center.setter
    def center(self, value: bool):
        if self._center == value:
            return
        self._center = value
        self.request_layout()

    @property
    def color(self) -> Optional[Color]:
        return self._color

    @color.setter
    def color(self, value: Optional[Color]):
        if self._color == value:
            return
        self._color = value
        self.request_repaint()

    def __init__(
        self,
        title: str = "",
        message: str = "",
        type: Union[ComponentType, str] = ComponentType.DEFAULT,
        closable: bool = False,
        show_icon: bool = True,
        center: bool = False,
        on_close: Optional[Callable] = None,
        color: Optional[Color] = None,
        **kwargs,
    ):
        """
        Args:
            title: 标题文字
            message: 描述信息
            type: 类型，可选值 DEFAULT/SUCCESS/WARNING/DANGER/INFO
            closable: 是否显示关闭按钮
            show_icon: 是否显示图标
            center: 是否居中显示
            on_close: 关闭回调，None 表示无回调
            color: 自定义图标/标题颜色（Color 对象），None 使用 type 默认颜色
        """
        super().__init__(**kwargs)

        # 例外：type/closable/show_icon 的 setter 均触发 _rebuild()（依赖多字段已初始化）。
        # init 阶段直接赋私有字段，末尾统一调用一次 _rebuild()。
        self._root: Optional[Container] = None
        self._type = self.convert_enum(type, ComponentType)
        self._color = color
        self._on_close = on_close
        self._title = title
        self._message = message
        self._closable = closable
        self._show_icon = show_icon
        self._center = center

        self._rebuild()

    def _get_colors(self) -> dict:
        colors = self._get_type_colors()
        if self._color is not None:
            colors = dict(colors)
            colors["title"] = self._color
            colors["icon"] = self._get_type_colors()["icon"]
        return colors

    @property
    def effective_color(self) -> Color:
        if self._color is not None:
            return self._color
        colors = self._get_type_colors()
        return cast(Color, colors["title"])

    def _handle_close(self):
        self.visible = False
        if self._on_close is not None:
            self._on_close()

    def _rebuild(self):
        colors = self._get_colors()

        row_children: List[Component] = []

        if self._show_icon:
            icon_fn = colors["icon"]
            icon_size = theme_manager.current_theme.font_size_base
            icon = icon_fn(size=icon_size, color=colors["title"])
            row_children.append(icon)
            row_children.append(SizedBox(width=12))

        column_children: List[Component] = []
        if self._title:
            title_text = Text(
                text=self._title,
                font_size=theme_manager.current_theme.font_size_base,
                bold=True,
            )
            column_children.append(title_text)
        if self._message:
            msg_text = Text(
                text=self._message,
                font_size=theme_manager.current_theme.font_size_sm,
                type="default",
            )
            column_children.append(msg_text)

        content_column = Column(
            children=column_children,
            spacing=4,
            padding=0,
        )
        row_children.append(Expanded(child=content_column))

        if self._closable:
            close_btn = Close(size=14, color=theme_manager.current_theme.text_tertiary, on_click=self._handle_close)
            row_children.append(SizedBox(width=8))
            row_children.append(close_btn)

        content_row = Row(
            children=row_children,
            spacing=0,
            padding=0,
        )

        if self._root and self._root in self._children:
            self._children.remove(self._root)
        theme = theme_manager.current_theme
        self._root = Container(
            child=content_row,
            padding=(theme.alert_padding_h, theme.alert_padding_v, theme.alert_padding_h, theme.alert_padding_v),
            color=colors["bg"],
            border_color=colors["border"],
            border_width=1,
            border_radius=theme.border_radius_sm,
        )
        self._children.append(self._root)
        self._root.parent = self

        if self.is_mounted:
            self.request_layout()

    def get_preferred_size(self) -> Tuple[float, float]:
        theme = theme_manager.current_theme
        h = theme.alert_padding_v
        if self._title:
            h += theme.font_size_base + 4
        if self._message:
            h += theme.font_size_sm + 4
        h += theme.alert_padding_v
        return (400, float(max(h, 36)))

    def on_mount(self):
        """挂载时注册主题监听：主题切换时重建（_rebuild 烘焙主题色/尺寸进子树）。"""
        super().on_mount()
        theme_manager.add_listener(self._on_theme_changed)

    def on_unmount(self):
        theme_manager.remove_listener(self._on_theme_changed)
        super().on_unmount()

    def _on_theme_changed(self, theme_name: str):
        self._rebuild()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self._root:
            pref_w, pref_h = self.get_preferred_size()
            self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
            self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
            return (self.width, self.height)

        w, h = self._root.layout(constraints)
        self._root.set_bounds_internal(0, 0, w, h)
        self.width = w
        self.height = h
        return (w, h)

    def render(self, context):
        if not self._root:
            return
        self._root.paint(context)

    def find_component_at(self, x, y):
        if not self._root:
            return None
        return self._root.find_component_at(x, y)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height

    @property
    def is_mounted(self) -> bool:
        """只读转发基类挂载标志（不可写：公开 setter 会被响应式包装机制
        意外当作可绑定属性，且挂载状态只应由生命周期系统管理）"""
        return getattr(self, "_is_mounted", False)
