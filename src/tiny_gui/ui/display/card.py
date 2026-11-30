"""
Card 卡片组件
将信息聚合在卡片容器中展示（组合式架构）
"""

from typing import List, Optional, Tuple, Union

from ...core import Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import Theme, theme_manager
from .._component_tokens import surface_colors
from .._metrics import card_metrics
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import CardVariant
from ..layouts import Column, Container
from ..motion import MotionValue, lerp_color
from .divider import Divider
from .text import Text


class Card(Component):
    """
    卡片组件

    组合式架构：
    Card
    └── _root (Container, 白色背景 + 圆角 + 边框)
        └── Column
            ├── Container (title: 标题 + 副标题)
            ├── Divider (title 存在时)
            └── Container (child 内容)

    特性：
    - 支持标题和副标题
    - 支持卡片头部和内容区域
    - 支持 outlined（边框）/ borderless 外观
    - hoverable 悬停阴影
    - 支持自定义内边距
    - 支持圆角

    用法：
        Card(
            title="卡片标题",
            child=Text(text="卡片内容")
        )

        Card(
            title="用户信息",
            subtitle="基本信息",
            children=[Text(text="姓名：张三"), Text(text="年龄：25")]
        )
    """

    # ── 声明式属性（reactive_attr）──
    hoverable = reactive_attr(default=False, invalidates="repaint")
    _variant: CardVariant
    _loading: bool
    _loading_view: Optional[Component]
    _hovered: bool
    _cover: Optional[Component]
    _extra: Optional[Component]
    _actions: List[Component]
    _title: str
    _subtitle: str
    _padding: Optional[int]
    _title_padding: Optional[int]
    _child: Optional[Component]
    # hoverable 阴影 / 边框 0.2s 颜色过渡进度（绘制期，仅 request_repaint）
    _hover_motion: MotionValue

    @property
    def child(self) -> Optional[Component]:
        """卡片内容子组件（运行期可替换 / 置 None，重建内部子树）。"""
        return self._child

    @child.setter
    def child(self, value: Optional[Component]):
        if self._child is value:
            return
        self._child = value
        self._rebuild()

    @property
    def loading(self) -> bool:
        """loading 遮罩（半透明覆盖 + 旋转指示器）。"""
        return self._loading

    @loading.setter
    def loading(self, value: bool):
        value = bool(value)
        if self._loading == value:
            return
        self._loading = value
        if value:
            self._ensure_loading_view()
        if self._loading_view is not None:
            self._loading_view.spinning = value  # type: ignore[attr-defined]
        self.request_layout()

    def _ensure_loading_view(self) -> Component:
        if self._loading_view is None:
            from ..feedback.loading import Spin

            view = Spin(size=card_metrics()["loading_size"])
            self._loading_view = view
            self.add_child(view)
        return self._loading_view

    @property
    def extra(self) -> Optional[Component]:
        """标题栏右侧额外内容。"""
        return self._extra

    @extra.setter
    def extra(self, value: Optional[Component]):
        if self._extra is value:
            return
        self._extra = value
        self._rebuild()

    @property
    def cover(self) -> Optional[Component]:
        """卡片封面（显示在标题上方）。"""
        return self._cover

    @cover.setter
    def cover(self, value: Optional[Component]):
        if self._cover is value:
            return
        self._cover = value
        self._rebuild()

    @property
    def actions(self) -> List[Component]:
        return list(self._actions)

    @actions.setter
    def actions(self, value: Optional[List[Component]]):
        new_actions = list(value or [])
        if new_actions == self._actions:
            return
        self._actions = new_actions
        self._rebuild()

    @property
    def variant(self) -> CardVariant:
        """卡片外观：outlined（默认，画边框）/ borderless（不画边框）。"""
        return self._variant

    @variant.setter
    def variant(self, value: Union[CardVariant, str]):
        converted = self.convert_enum(value, CardVariant)
        if self._variant == converted:
            return
        self._variant = converted
        self._rebuild()

    # title/subtitle/padding/header_padding/border_radius 保留手写 property：setter 触发 _rebuild()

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
    def subtitle(self) -> str:
        return self._subtitle

    @subtitle.setter
    def subtitle(self, value: str):
        if self._subtitle == value:
            return
        self._subtitle = value
        self._rebuild()

    @property
    def padding(self) -> Optional[int]:
        """内容区域内边距（None 使用 card_metrics 默认值）。"""
        return self._padding

    @padding.setter
    def padding(self, value: Optional[int]):
        if self._padding == value:
            return
        self._padding = value
        self._rebuild()

    @property
    def header_padding(self) -> Optional[int]:
        """标题区域内边距（None 使用 card_metrics 默认值）。"""
        return self._title_padding

    @header_padding.setter
    def header_padding(self, value: Optional[int]):
        if self._title_padding == value:
            return
        self._title_padding = value
        self._rebuild()

    @property
    def effective_padding(self) -> int:
        """最终生效的内容内边距（具体值优先于 metrics 默认）。"""
        if self._padding is not None:
            return int(self._padding)
        return int(card_metrics()["padding"])

    @property
    def effective_header_padding(self) -> int:
        """最终生效的标题内边距（具体值优先于 metrics 默认）。"""
        if self._title_padding is not None:
            return int(self._title_padding)
        return int(card_metrics()["header_padding"])

    _border_radius: Optional[int]

    @property
    def border_radius(self) -> Optional[int]:
        return self._border_radius

    @border_radius.setter
    def border_radius(self, value: Optional[int]):
        if self._border_radius == value:
            return
        self._border_radius = value
        self._rebuild()

    @property
    def effective_border_radius(self) -> int:
        """最终生效的圆角（用户值优先于主题 border_radius）。"""
        if self._border_radius is not None:
            return self._border_radius
        return theme_manager.current_theme.border_radius

    def __init__(
        self,
        title: str = "",
        subtitle: str = "",
        child: Optional[Component] = None,
        variant: Union[CardVariant, str] = CardVariant.OUTLINED,
        padding: Optional[int] = None,
        header_padding: Optional[int] = None,
        border_radius: Optional[int] = None,
        cover: Optional[Component] = None,
        extra: Optional[Component] = None,
        actions: Optional[List[Component]] = None,
        children: Optional[List[Component]] = None,
        hoverable: bool = False,
        loading: bool = False,
        **kwargs,
    ):
        """
        Args:
            title: 卡片标题
            subtitle: 卡片副标题
            child: 卡片内容子组件
            variant: 卡片外观（outlined 默认画边框 / borderless 不画边框）
            padding: 内容区域内边距
            header_padding: 标题区域内边距
            border_radius: 边框圆角半径（None 时使用主题 border_radius）
            cover: 封面组件（标题上方，撑满卡片宽度）
            extra: 标题栏右侧额外内容
            actions: 底部操作区组件列表
            children: 内容子组件列表（与 child 二选一；children 纵向排列）
            hoverable: 悬停时高亮边框
            loading: loading 遮罩态
        """
        super().__init__(**kwargs)

        # hoverable 阴影 / 边框颜色过渡（antd Card `box-shadow / border-color .2s`）：
        # 进度只改绘制期属性，逐帧 request_repaint，绝不触发布局。
        # 降级（未挂载 / 无 animation_manager / 动效关闭）由 MotionValue 直接落终值。
        self._hover_motion = MotionValue(self, initial=0.0, duration="base", curve="default")

        # 例外：title/subtitle/padding/header_padding/border_radius 的 setter
        # 均触发 _rebuild() → _build()，而 _build 依赖所有字段已初始化。
        # init 阶段直接赋私有字段，末尾统一调用一次 _build()，避免重复重建及字段未初始化报错。
        self._root: Optional[Container] = None
        self._title = title
        self._subtitle = subtitle
        self._variant = self.convert_enum(variant, CardVariant)
        self._padding = padding
        self._title_padding = header_padding
        self._border_radius = border_radius
        self._child = child
        self._cover = cover
        self._extra = extra
        self._actions = list(actions or [])
        self._content_children = list(children or [])
        self._loading = False
        self._loading_view = None
        self._hovered = False
        # 当前子树烘焙时的主题实例（切主题后需重建，见 on_mount/_on_theme_changed）
        self._built_theme: Optional[Theme] = None

        self._build()
        self.hoverable = hoverable
        self.on(EventType.MOUSE_ENTER, self._handle_hover_enter)
        self.on(EventType.MOUSE_LEAVE, self._handle_hover_leave)
        if loading:
            self.loading = True

    def on_mount(self):
        """挂载时注册主题监听，并补建主题快照（构造后/卸载期间切主题也能生效）。"""
        super().on_mount()
        theme_manager.add_listener(self._on_theme_changed)
        if self._built_theme is not theme_manager.current_theme:
            self._build()
            self.request_layout()

    def on_unmount(self):
        theme_manager.remove_listener(self._on_theme_changed)
        # 停表并注销 controller（保留 MotionValue 实例以便再次挂载复用，与 Tag 一致）
        self._hover_motion.snap_to(self._hover_motion.target)
        super().on_unmount()

    def _build(self):
        column_children: List[Component] = []

        if self._cover is not None:
            column_children.append(self._cover)

        if self._title or self._subtitle or self._extra is not None:
            header_texts: List[Component] = []
            if self._title:
                header_text = Text(text=self._title, font_size=theme_manager.current_theme.font_size_lg, strong=True)
                header_texts.append(header_text)
            if self._subtitle:
                sub_text = Text(text=self._subtitle, font_size=theme_manager.current_theme.font_size_sm)
                header_texts.append(sub_text)

            header_body: Component = Column(children=header_texts, spacing=card_metrics()["header_gap"], padding=0)
            if self._extra is not None:
                from ..layouts import Expanded, Row

                header_body = Row(
                    children=[Expanded(child=header_body), self._extra],
                    spacing=card_metrics()["content_gap"],
                    main_axis_size="max",
                    cross_axis_align="center",
                )
            header_container = Container(child=header_body, padding=self.effective_header_padding)
            column_children.append(header_container)
            # antd Card 头部分隔线与内容贴合，无上下间距
            column_children.append(Divider(margin_vertical=0))

        if self._child:
            content_container = Container(
                child=self._child,
                padding=self.effective_padding,
            )
            column_children.append(content_container)
        elif self._content_children:
            content_container = Container(
                child=Column(children=list(self._content_children), spacing=card_metrics()["content_gap"], padding=0),
                padding=self.effective_padding,
            )
            column_children.append(content_container)

        if self._actions:
            from ..layouts import Row

            # antd Card 操作区分隔线与内容贴合，无上下间距
            column_children.append(Divider(margin_vertical=0))
            column_children.append(
                Container(
                    child=Row(
                        children=list(self._actions),
                        spacing=card_metrics()["actions_gap"],
                        main_axis_align="center",
                        main_axis_size="max",
                    ),
                    padding=card_metrics()["actions_padding"],
                )
            )

        old_root = self._root
        outlined = self._variant is CardVariant.OUTLINED
        new_root = Container(
            child=Column(
                children=column_children,
                spacing=0,
                padding=0,
                cross_axis_align="stretch",
            ),
            color=theme_manager.current_theme.bg_container,
            border_radius=self.effective_border_radius,
            border_color=theme_manager.current_theme.border_secondary if outlined else None,
            border_width=1 if outlined else 0,
        )
        if old_root is not None and old_root in self._children:
            # 运行期重建：卸载旧 root（含 on_unmount 与绑定清理），新 root
            # 随父组件立即挂载；复用子组件在新树中重新挂载并重建绑定
            self.replace_child(old_root, new_root)
        else:
            self.add_child(new_root)
        self._root = new_root
        self._built_theme = theme_manager.current_theme

    def _rebuild(self):
        self._build()
        if self.is_mounted:
            self.request_layout()

    def _handle_hover_enter(self, event):
        if self.hoverable and not self._loading and not self._hovered:
            self._hovered = True
            self.request_repaint()

    def _handle_hover_leave(self, event):
        if self._hovered:
            self._hovered = False
            self.request_repaint()

    def _get_header_height(self) -> float:
        if not self._title and not self._subtitle:
            return 0
        header_gap = card_metrics()["header_gap"]
        h = theme_manager.current_theme.font_size_lg + self.effective_header_padding * 2
        if self._subtitle:
            h += theme_manager.current_theme.font_size_sm + header_gap
        return h

    def get_preferred_size(self) -> Tuple[float, float]:
        return (300, 200)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self._root:
            self.width = 0
            self.height = 0
            return (0, 0)

        w, h = self._root.layout(constraints)
        self._root.set_bounds_internal(0, 0, w, h)
        self.width = w
        self.height = h
        if self._loading_view is not None and self._loading_view.visible:
            loading_size = float(card_metrics()["loading_size"])
            if getattr(self._loading_view, "size", None) != loading_size:
                # 主题切换后组件覆盖的 loading_size 也要生效（视图可能早于切换创建）
                setattr(self._loading_view, "size", int(loading_size))
            spin_w, spin_h = self._loading_view.layout(BoxConstraints.tight(loading_size, loading_size))
            self._loading_view.set_bounds_internal(
                (self.width - spin_w) / 2, (self.height - spin_h) / 2, spin_w, spin_h
            )
        return (w, h)

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        """绘制边界：hover 阴影整体下移 ``shadow_medium_offset_y``，越过布局矩形下缘。"""
        if not self.hoverable:
            return super().paint_bounds()
        offset = float(getattr(theme_manager.current_theme, "shadow_medium_offset_y", 0.0))
        return (0.0, 0.0, self.width, self.height + max(0.0, offset))

    def _sync_hover_motion(self) -> None:
        """把 hoverable / loading / hovered 状态同步为过渡目标（render 首行调用）。"""
        target = 1.0 if (self.hoverable and self._hovered and not self._loading) else 0.0
        self._hover_motion.set_target(target)

    def render(self, context: IGraphicsContext):
        if not self._root:
            return

        self._sync_hover_motion()
        # antd Card hoverable：box-shadow / border-color 0.2s 过渡（绘制期插值）
        hover_progress = max(0.0, min(1.0, self._hover_motion.value))
        if hover_progress > 0.0:
            theme = theme_manager.current_theme
            # hover 阴影使用主题 shadow_medium token（antd boxShadowCardHover 语义）；
            # 过渡期按进度插值透明度与下移偏移，避免阴影突现。
            shadow_color = theme.shadow_medium_color.with_alpha(
                int(theme.shadow_medium_color.a * hover_progress)
            )
            shadow_offset_y = float(getattr(theme, "shadow_medium_offset_y", 0.0)) * hover_progress
            shadow_rect = Rect(0, shadow_offset_y, self.width, self.height)
            context.draw_rectangle(
                shadow_rect,
                fill_color=shadow_color,
                border_color=None,
                radius=self.effective_border_radius,
            )

        self._root.paint(context)

        if hover_progress > 0.0 and self._variant is CardVariant.OUTLINED:
            theme = theme_manager.current_theme
            context.draw_rectangle(
                Rect(0, 0, self.width, self.height),
                fill_color=None,
                border_color=lerp_color(
                    theme.border_secondary,
                    surface_colors(theme).border_hover,
                    hover_progress,
                ),
                border_width=1,
                radius=self.effective_border_radius,
            )

        if self._loading:
            context.draw_rectangle(
                Rect(0, 0, self.width, self.height),
                fill_color=theme_manager.current_theme.bg_container.with_alpha(200),
                radius=self.effective_border_radius,
            )
            if self._loading_view is not None and self._loading_view.visible:
                self._loading_view.paint(context)

    def _on_theme_changed(self, theme_name: str):
        """主题切换：重建内部子树（复用用户 child，不丢用户组件状态）。"""
        self._rebuild()

    def find_component_at(self, x, y):
        if not self._root:
            return None
        return self._root.find_component_at(x, y)

    @property
    def is_mounted(self) -> bool:
        """只读转发基类挂载标志（不可写：挂载状态只应由生命周期系统管理）"""
        return getattr(self, "_is_mounted", False)
