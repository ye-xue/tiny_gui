"""
Drawer 抽屉面板组件
从屏幕边缘滑出的面板
"""

from typing import Callable, Optional, Tuple, Union

from ...core import Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from .._metrics import drawer_metrics
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..enums import DrawerPlacement
from ..overlay.component import _AnimatedOverlayBase


class Drawer(_AnimatedOverlayBase):
    """
    抽屉面板组件

    特性：
    - 支持四个方向滑出
    - 支持遮罩层
    - 支持标题
    - 点击遮罩关闭
    - 滑入/滑出过渡动画（无动画环境时直接跳变）

    面板尺寸通过 SizedBox 包裹控制（Flutter 风格）：
        SizedBox(width=300, child=Drawer(placement=DrawerPlacement.RIGHT, child=...))

    用法：
        Drawer(
            title="设置",
            child=Text(text="内容"),
            placement=DrawerPlacement.RIGHT,
            on_close=lambda: print("closed")
        )

    """

    # Drawer 作为普通子组件渲染（默认层为 None，走内容区 / BASE_LAYER）
    default_layer = None

    # 滑入/滑出动画时长（秒），由 _AnimatedOverlayBase 使用
    _anim_duration = 0.3

    # ── 声明式属性（reactive_attr）──
    placement = reactive_attr(default=DrawerPlacement.RIGHT, invalidates="layout", enum=DrawerPlacement)
    title = reactive_attr(default="", invalidates="repaint")
    mask = reactive_attr(default=True, invalidates=None)
    mask_closable = reactive_attr(default=True, invalidates=None)

    @property
    def _panel_width(self) -> float:
        if self.placement in (DrawerPlacement.LEFT, DrawerPlacement.RIGHT):
            return min(self.width, drawer_metrics()["width"])
        return self.width

    @property
    def _panel_height(self) -> float:
        if self.placement in (DrawerPlacement.TOP, DrawerPlacement.BOTTOM):
            return min(self.height, drawer_metrics()["width"])
        return self.height

    def __init__(
        self,
        title: str = "",
        child: Optional[Component] = None,
        placement: Union[DrawerPlacement, str] = DrawerPlacement.RIGHT,
        mask: bool = True,
        mask_closable: bool = True,
        on_close: Optional[Callable] = None,
        after_open_change: Optional[Callable[[bool], None]] = None,
        open: bool = False,
        **kwargs,
    ):
        """
        Args:
            title: 标题文字
            child: 子组件
            placement: 抽屉滑出方向（left/right/top/bottom）
            mask: 是否显示遮罩层
            mask_closable: 点击遮罩是否关闭
            on_close: 用户遮罩关闭请求回调（接收 Event；prevent_default 可阻止关闭）
            after_open_change: 开合动画完成回调，接收 open 布尔值
            open: 初始是否显示
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._child = child
        self._on_close = on_close
        self._after_open_change = after_open_change

        # 滑入/滑出动画（_anim_ctrl / _anim_tween）由 _AnimatedOverlayBase 创建

        # property 参数走 setter
        # Drawer 默认不可见（覆盖基类 _visible = True）
        self.visible = False
        self.title = title
        self.placement = self.convert_enum(placement, DrawerPlacement)
        self.mask = mask
        self.mask_closable = mask_closable

        if self._child:
            self._child.parent = self
            self._children.append(self._child)

        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
        from ...core.reactive import is_reactive

        if is_reactive(open):
            self.open = open
        elif open is True:
            self.show()
        elif open is False:
            self._visible = False

    def _on_animation_settled(self, is_open: bool):
        if self._after_open_change is not None:
            self._after_open_change(is_open)

    @property
    def on_close(self) -> Optional[Callable]:
        """用户遮罩关闭请求回调（接收 Event；可运行时替换/置 None）。"""
        return self._on_close

    @on_close.setter
    def on_close(self, value: Optional[Callable]):
        self._on_close = value

    @property
    def after_open_change(self) -> Optional[Callable[[bool], None]]:
        """开合动画完成回调（接收 open 布尔值；可运行时替换/置 None）。"""
        return self._after_open_change

    @after_open_change.setter
    def after_open_change(self, value: Optional[Callable[[bool], None]]):
        self._after_open_change = value

    def _handle_mouse_down(self, event):
        if not self.visible or not hasattr(event, "mouse") or not event.mouse:
            return
        local_x, local_y = event.local_x, event.local_y

        if self.placement == DrawerPlacement.RIGHT:
            drawer_x = self.width - self._panel_width
            if local_x < drawer_x and self.mask_closable:
                self._request_close(event)
        elif self.placement == DrawerPlacement.LEFT:
            if local_x > self._panel_width and self.mask_closable:
                self._request_close(event)
        elif self.placement == DrawerPlacement.BOTTOM:
            drawer_y = self.height - self._panel_height
            if local_y < drawer_y and self.mask_closable:
                self._request_close(event)
        elif self.placement == DrawerPlacement.TOP:
            if local_y > self._panel_height and self.mask_closable:
                self._request_close(event)

    def _request_close(self, event=None):
        if self._on_close is not None:
            self._on_close(event)
        if event is not None and event.is_handled:
            return
        self.hide()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = constraints.max_width if constraints.max_width != float("inf") else 800
        self.height = constraints.max_height if constraints.max_height != float("inf") else 600

        if self._child and self.visible:
            content_pad_h = 12
            title_area_h = 48

            if self.placement in (DrawerPlacement.LEFT, DrawerPlacement.RIGHT):
                panel_w = self._panel_width
                panel_h = self.height
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=panel_w - content_pad_h * 2,
                    min_height=0,
                    max_height=panel_h - title_area_h - content_pad_h,
                )
                child_w, child_h = self._child.layout(child_constraints)
                panel_x = 0 if self.placement == DrawerPlacement.LEFT else self.width - panel_w
                self._child.set_bounds_internal(panel_x + content_pad_h, title_area_h, child_w, child_h)
            else:
                panel_w = self.width
                panel_h = self._panel_height
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=panel_w - content_pad_h * 2,
                    min_height=0,
                    max_height=panel_h - title_area_h - content_pad_h,
                )
                child_w, child_h = self._child.layout(child_constraints)
                panel_y = 0 if self.placement == DrawerPlacement.TOP else self.height - panel_h
                self._child.set_bounds_internal(content_pad_h, panel_y + title_area_h, child_w, child_h)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self.visible:
            return

        progress = self._anim_tween.value
        if progress <= 0:
            return

        # 动画偏移：面板从屏幕外滑入/滑出
        if self.placement == DrawerPlacement.RIGHT:
            anim_dx = self._panel_width * (1 - progress)
            anim_dy = 0.0
        elif self.placement == DrawerPlacement.LEFT:
            anim_dx = -self._panel_width * (1 - progress)
            anim_dy = 0.0
        elif self.placement == DrawerPlacement.BOTTOM:
            anim_dx = 0.0
            anim_dy = self._panel_height * (1 - progress)
        else:
            anim_dx = 0.0
            anim_dy = -self._panel_height * (1 - progress)

        if self.mask:
            mask_rect = Rect(0, 0, self.width, self.height)
            # ✅ antd 语义：遮罩用 colorBgMask（自带 0.45 alpha）
            mask_color = theme_manager.current_theme.bg_mask
            context.draw_rectangle(mask_rect, fill_color=mask_color.with_alpha(int(mask_color.a * progress)))

        if self.placement == DrawerPlacement.RIGHT:
            dx: float = self.width - self._panel_width
            dy: float = 0
            dw = self._panel_width
            dh = self.height
        elif self.placement == DrawerPlacement.LEFT:
            dx = 0
            dy = 0
            dw = self._panel_width
            dh = self.height
        elif self.placement == DrawerPlacement.BOTTOM:
            dx = 0
            dy = self.height - self._panel_height
            dw = self.width
            dh = self._panel_height
        else:
            dx = 0
            dy = 0
            dw = self.width
            dh = self._panel_height

        dx += anim_dx
        dy += anim_dy

        drawer_rect = Rect(dx, dy, dw, dh)
        context.draw_rectangle(
            drawer_rect,
            fill_color=theme_manager.current_theme.bg_elevated,
            border_color=None,
            radius=0,
        )

        if self.title:
            font = Font(size=theme_manager.current_theme.font_size_lg, weight=700)
            title_rect = Rect(dx + 16, dy + 14, dw - 32, theme_manager.current_theme.font_size_lg)
            context.draw_text(self.title, title_rect, font, theme_manager.current_theme.text)

            context.draw_line(dx, dy + 44, dx + dw, dy + 44, theme_manager.current_theme.border_secondary, 1)

        if self._child:
            if anim_dx != 0 or anim_dy != 0:
                context.save()
                context.translate(anim_dx, anim_dy)
            self._child.paint(context)
            if anim_dx != 0 or anim_dy != 0:
                context.restore()

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.visible:
            return False
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
