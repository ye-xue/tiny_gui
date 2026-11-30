"""
Alert 警告横幅组件
用于页面中展示重要的提示信息（组合式架构）
"""

from typing import Callable, List, Optional, Tuple, Union, cast

from ...core import Color
from ...theme import theme_manager
from .._component_tokens import alert_colors
from .._metrics import alert_metrics
from ..core import BoxConstraints, Component
from ..display import Text
from ..display.icons import CheckCircle, Close, CloseCircle, ExclamationCircle, InfoCircle
from ..enums import AlertType
from ..layouts import Column, Container, Expanded, Row, SizedBox
from ..overlay._motion import OverlayMotion, OverlayPose

# Alert 只支持 success / warning / error / info 四种语义；
# PRIMARY 与 DEFAULT 一样回退 info（保持历史行为）。
_TYPE_ICON = {
    AlertType.SUCCESS: CheckCircle,
    AlertType.WARNING: ExclamationCircle,
    AlertType.ERROR: CloseCircle,
    AlertType.INFO: InfoCircle,
}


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
            │       └── Text(description)
            │   )
            └── Close 按钮 (closable 时)

    特性：
    - 支持四种类型（success/warning/error/default）
    - 支持标题和描述
    - 支持关闭按钮
    - 支持居中显示

    用法：
        Alert(title="成功", description="操作已完成", type=AlertType.SUCCESS)
        Alert(title="警告", description="请注意风险", type=AlertType.WARNING, closable=True)

    """

    # ── 声明式属性（reactive_attr）──
    # center / color / banner / action 保留手写 property：setter 触发 _rebuild()
    # （布局与配色烘焙进子树），reactive_attr 只能标脏不会重建。
    _center: bool
    _color: Optional[Color]
    _banner: bool
    _action: Optional[Component]
    _type: AlertType
    _title: str
    _description: str
    _closable: bool
    _show_icon: bool

    @property
    def center(self) -> bool:
        """内容是否居中（对齐 AntD ``centered``）。"""
        return self._center

    @center.setter
    def center(self, value: bool):
        value = bool(value)
        if self._center == value:
            return
        self._center = value
        self._rebuild()

    @property
    def color(self) -> Optional[Color]:
        """自定义图标 / 标题颜色（None 使用 type 默认色）。"""
        return self._color

    @color.setter
    def color(self, value: Optional[Color]):
        if self._color == value:
            return
        self._color = value
        self._rebuild()

    @property
    def banner(self) -> bool:
        """横幅模式（无圆角 / 边框，铺满宽度）。"""
        return self._banner

    @banner.setter
    def banner(self, value: bool):
        value = bool(value)
        if self._banner == value:
            return
        self._banner = value
        self._rebuild()

    @property
    def action(self) -> Optional[Component]:
        """右侧操作组件（运行期可替换 / 置 None）。"""
        return self._action

    @action.setter
    def action(self, value: Optional[Component]):
        if self._action is value:
            return
        self._action = value
        self._rebuild()

    def _get_type_colors(self) -> dict:
        """按类型解析配色（主题切换安全；颜色映射见 _component_tokens.alert_colors）。"""
        colors = alert_colors(theme_manager.current_theme, self._type)
        return {
            "bg": colors.bg,
            "border": colors.border,
            "title": colors.title,
            "icon": _TYPE_ICON.get(self._type, InfoCircle),
        }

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
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: str):
        if self._description == value:
            return
        self._description = value
        self._rebuild()

    @property
    def type(self) -> AlertType:
        return self._type

    @type.setter
    def type(self, value):
        converted = self.convert_enum(value, AlertType)
        if self._type == converted:
            return
        self._type = converted
        self._rebuild()

    @property
    def alert_type(self) -> AlertType:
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
    def on_close(self) -> Optional[Callable]:
        """关闭回调（接收 Event；``event.prevent_default()`` 可阻止关闭）。"""
        return self._on_close

    @on_close.setter
    def on_close(self, value: Optional[Callable]):
        self._on_close = value

    def __init__(
        self,
        title: str = "",
        description: str = "",
        type: Union[AlertType, str] = AlertType.INFO,
        closable: bool = False,
        show_icon: bool = False,
        center: bool = False,
        banner: bool = False,
        action: Optional[Component] = None,
        on_close: Optional[Callable] = None,
        color: Optional[Color] = None,
        **kwargs,
    ):
        """
        Args:
            title: 标题文字
            description: 描述信息
            type: 类型，可选值 DEFAULT/SUCCESS/WARNING/ERROR/INFO
            closable: 是否显示关闭按钮
            show_icon: 是否显示图标（默认 False）
            center: 是否居中显示
            banner: 横幅模式（无圆角/边框，铺满宽度）
            action: 右侧操作组件
            on_close: 关闭回调，None 表示无回调
            color: 自定义图标/标题颜色（Color 对象），None 使用 type 默认颜色
        """
        super().__init__(**kwargs)

        # 例外：type/closable/show_icon 的 setter 均触发 _rebuild()（依赖多字段已初始化）。
        # init 阶段直接赋私有字段，末尾统一调用一次 _rebuild()。
        self._root: Optional[Container] = None
        self._type = self.convert_enum(type, AlertType)
        self._on_close = on_close
        self._title = title
        self._description = description
        self._closable = closable
        self._show_icon = show_icon
        self._banner = bool(banner)
        self._action = action
        # 手写 property 的存储字段必须先于首次赋值初始化（setter 相等守卫会读取）
        self._center = False
        self._color = None
        # 动效（批次 3，绘制期）：关闭离场 fade；settled 后再 visible=False
        # （可配合的外部离场容器在本仓尚不存在 → 只做绘制期收场，隐藏时一次性布局）。
        self._close_motion = OverlayMotion(
            self,
            hidden=OverlayPose(opacity=0.0),
            duration="base",
            on_settled=self._on_close_settled,
            initial_open=True,
        )

        # property 参数走 setter（descriptor 无重建副作用，可安全在 _rebuild 前赋值）
        self.color = color
        self.center = center

        self._rebuild()

    def _get_colors(self) -> dict:
        colors = alert_colors(theme_manager.current_theme, self._type, custom_color=self.color)
        return {
            "bg": colors.bg,
            "border": colors.border,
            "title": colors.title,
            "icon": _TYPE_ICON.get(self._type, InfoCircle),
        }

    @property
    def effective_color(self) -> Color:
        if self.color is not None:
            return self.color
        colors = self._get_type_colors()
        return cast(Color, colors["title"])

    def _handle_close(self, event=None):
        if self._on_close is not None:
            self._on_close(event)
        if event is not None and event.is_handled:
            return
        self._start_close_fade()

    # ==================== 动效：关闭离场（绘制期） ====================

    def _start_close_fade(self) -> None:
        """启动关闭淡出；动效关闭 / 无窗口时经 settled 同步落终值。"""
        if not self._visible and not self._close_motion.is_animating:
            return
        self._close_motion.set_open(False)

    def _on_close_settled(self, is_open: bool) -> None:
        """离场收尾（``on_settled``）：淡出完成后再隐藏（一次性布局）。"""
        if not is_open:
            self.visible = False

    def _rebuild(self):
        colors = self._get_colors()
        theme = theme_manager.current_theme

        row_children: List[Component] = []

        if self._show_icon:
            icon_fn = colors["icon"]
            icon = icon_fn(size=theme.font_size_base, color=colors["title"])
            row_children.append(icon)
            row_children.append(SizedBox(width=theme.spacing_sm))

        column_children: List[Component] = []
        if self._title:
            title_text = Text(text=self._title, font_size=theme.font_size_base, strong=True)
            column_children.append(title_text)
        if self._description:
            msg_text = Text(text=self._description, font_size=theme.font_size_sm)
            column_children.append(msg_text)

        content_column = Column(
            children=column_children,
            spacing=theme.spacing_xxs,
            padding=0,
            cross_axis_align="center" if self._center else "start",
        )
        if self._center:
            # 居中模式不占满剩余宽度：图标 + 文本作为一个整体居中
            row_children.append(content_column)
        else:
            row_children.append(Expanded(child=content_column))

        if self._action is not None:
            row_children.append(SizedBox(width=theme.spacing_xs))
            row_children.append(self._action)

        if self._closable:
            close_btn = Close(
                size=theme.font_size_base,
                color=theme.text_tertiary,
                on_click=self._handle_close,
            )
            row_children.append(SizedBox(width=theme.spacing_xs))
            row_children.append(close_btn)

        content_row = Row(
            children=row_children,
            spacing=0,
            padding=0,
            main_axis_align="center" if self._center else "start",
        )

        old_root = self._root
        padding = alert_metrics()
        new_root = Container(
            child=content_row,
            padding=(padding["padding_h"], padding["padding_v"], padding["padding_h"], padding["padding_v"]),
            color=colors["bg"],
            border_color=colors["border"],
            border_width=0 if self._banner else 1,
            border_radius=0 if self._banner else theme.border_radius_sm,
        )
        if old_root is not None and old_root in self._children:
            # 运行期重建：旧 root 走卸载（on_unmount / 绑定清理），新 root 立即挂载
            self.replace_child(old_root, new_root)
        else:
            self.add_child(new_root)
        self._root = new_root

        if self.is_mounted:
            self.request_layout()

    def get_preferred_size(self) -> Tuple[float, float]:
        theme = theme_manager.current_theme
        padding = alert_metrics()
        h = padding["padding_v"]
        if self._title:
            h += theme.font_size_base + theme.spacing_xxs
        if self._description:
            h += theme.font_size_sm + theme.spacing_xxs
        h += padding["padding_v"]
        return (400, float(max(h, 36)))

    def on_mount(self):
        """挂载时注册主题监听：主题切换时重建（_rebuild 烘焙主题色/尺寸进子树）。"""
        super().on_mount()
        theme_manager.add_listener(self._on_theme_changed)

    def on_unmount(self):
        theme_manager.remove_listener(self._on_theme_changed)
        self._close_motion.dispose()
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
        # 关闭离场 fade（绘制期）：用户重新显示时把离场进度复位到完全可见
        motion = self._close_motion
        if self._visible and not motion.is_animating and motion.progress < 1.0:
            motion.snap(True)
        opacity = max(0.0, min(1.0, motion.pose.opacity))
        if opacity < 1.0:
            context.save()
            context.set_opacity(opacity)
            self._root.paint(context)
            context.restore()
        else:
            self._root.paint(context)

    def find_component_at(self, x, y):
        if not self.visible or not self._root or not self.contains_point(x, y):
            return None
        return self._root.find_component_at(x, y)

    @property
    def is_mounted(self) -> bool:
        """只读转发基类挂载标志（不可写：公开 setter 会被响应式包装机制
        意外当作可绑定属性，且挂载状态只应由生命周期系统管理）"""
        return getattr(self, "_is_mounted", False)
