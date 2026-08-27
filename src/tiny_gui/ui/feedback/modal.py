"""
Modal 模态遮罩组件（组合式架构）
提供全屏半透明遮罩层，阻止用户与底层内容交互
作为 Dialog、Drawer 等覆盖层组件的基础
"""

from typing import Callable, Optional, Tuple

from ...core import Color, Rect
from ...core.animation import AnimationController, CurvedAnimation, EaseOutCurve, Tween
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ._overlay_base import _OverlayComponentBase


class Modal(_OverlayComponentBase):
    """
    模态遮罩组件

    组合式架构：
    Modal
    └── _child (用户传入的内容组件，居中放置)
    （遮罩层由 Modal 自绘，因需要全屏覆盖 + 动态透明度）

    全屏半透明遮罩层，阻止用户与底层内容交互。
    作为 Dialog、Drawer 等覆盖层组件的基础。

    特性：
    - 全屏覆盖，半透明黑色背景
    - 阻止事件穿透到下层组件
    - 支持点击遮罩关闭（可配置）
    - 支持自定义遮罩颜色和透明度
    - 支持 on_click_mask 回调，由调用方控制关闭行为
    - 显示/隐藏淡入淡出过渡动画（无动画环境时直接跳变）
    - 注册到 Overlay 栈的 modal 层级（由 _OverlayComponentBase 自动管理）

    用法：
        modal = Modal(child=MyContent())
        modal.show()
        modal.hide()

    """

    _overlay_layer_name = "modal"

    def __init__(
        self,
        child: Optional[Component] = None,
        close_on_click: bool = False,
        mask_color: Optional[Color] = None,
        mask_opacity: Optional[float] = None,
        on_close: Optional[Callable] = None,
        on_open: Optional[Callable] = None,
        on_click_mask: Optional[Callable] = None,
        **kwargs,
    ):
        """
        Args:
            child: 子组件
            close_on_click: 点击遮罩是否关闭
            mask_color: 遮罩颜色（None 时使用主题 bg_mask，antd colorBgMask）
            mask_opacity: 遮罩透明度，None 使用默认值 0.5
            on_close: 关闭回调
            on_open: 打开回调
            on_click_mask: 点击遮罩回调，优先级高于 close_on_click
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._child = child
        self._on_close = on_close
        self._on_open = on_open
        self._on_click_mask = on_click_mask
        # mask_color setter 有相等性守卫，需前置初始化
        self._mask_color = None

        # 淡入淡出动画（单 controller，进度 0→1）
        self._anim_ctrl = AnimationController(duration=0.25)
        self._anim_curved = CurvedAnimation(self._anim_ctrl, EaseOutCurve())
        self._anim_tween = Tween(0.0, 1.0).animate(self._anim_curved)
        # 初始置为已完成（进度 1），避免首帧误触发动画
        self._anim_ctrl._elapsed = self._anim_ctrl._duration
        self._anim_ctrl.add_listener(self._on_anim_changed)

        # property 参数走 setter
        # Modal 默认不可见（覆盖基类 _visible = True）
        self.visible = False
        self.close_on_click = close_on_click
        # mask_opacity setter 有 max/min 钳制，传参时处理 None 默认值
        self.mask_opacity = mask_opacity if mask_opacity is not None else 0.5
        self.mask_color = mask_color

        if child:
            self.add_child(child)

        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    @property
    def visible(self) -> bool:
        """动画淡出期间仍视为可见（保证淡出帧渲染与事件拦截）。"""
        if self._visible:
            return True
        return self._anim_ctrl.is_animation_active()

    @visible.setter
    def visible(self, value: bool):
        if self._visible == value:
            return
        self._visible = value
        self.request_layout()

    def show(self):
        """显示浮层（淡入动画；无动画环境时直接显示）。"""
        if self._visible:
            return
        self._visible = True
        self.request_layout()
        self._on_show()
        self._start_anim(forward=True)

    def hide(self):
        """隐藏浮层（淡出动画；无动画环境时直接隐藏）。"""
        if not self._visible:
            return
        self._visible = False
        self.request_layout()
        self._on_hide()
        self._start_anim(forward=False)

    def _start_anim(self, forward: bool):
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is None:
            # 无动画环境（测试/未挂载）：直接跳变到目标进度
            self._anim_ctrl._active = False
            self._anim_ctrl._completed = True
            self._anim_ctrl._elapsed = self._anim_ctrl._duration if forward else 0.0
            return
        if forward:
            self._anim_ctrl.reset()
            self._anim_ctrl.forward()
        else:
            self._anim_ctrl.reverse()
        am.register(self._anim_ctrl)

    def _on_anim_changed(self):
        # 帧循环已驱动持续重绘，无需 request_repaint
        pass

    def on_unmount(self):
        self._anim_ctrl.stop()
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is not None:
            am.unregister(self._anim_ctrl)
        super().on_unmount()

    def _on_show(self):
        if self._on_open is not None:
            self._on_open()

    def _on_hide(self):
        if self._on_close is not None:
            self._on_close()

    @property
    def close_on_click(self) -> bool:
        return self._close_on_click

    @close_on_click.setter
    def close_on_click(self, value: bool):
        self._close_on_click = value

    @property
    def mask_opacity(self) -> float:
        return self._mask_opacity

    @mask_opacity.setter
    def mask_opacity(self, value: float):
        self._mask_opacity = max(0.0, min(1.0, value))
        self.request_repaint()

    @property
    def mask_color(self) -> Optional[Color]:
        return self._mask_color

    @mask_color.setter
    def mask_color(self, value: Optional[Color]):
        if getattr(self, "_mask_color", None) == value:
            return
        self._mask_color = value
        self.request_repaint()

    _mask_color: Optional[Color]

    @property
    def effective_mask_color(self) -> Color:
        """最终生效的遮罩颜色（未指定时使用主题 bg_mask）。"""
        if self._mask_color is not None:
            return self._mask_color
        return theme_manager.current_theme.bg_mask

    def _handle_mouse_down(self, event):
        if not self._close_on_click:
            event.stop_propagation()
            return

        if not hasattr(event, "mouse") or not event.mouse:
            return

        local_x, local_y = event.local_x, event.local_y

        if self._child and self._child.contains_point(local_x - self._child.offset_x, local_y - self._child.offset_y):
            event.stop_propagation()
            return

        if self._on_click_mask is not None:
            self._on_click_mask()
        else:
            self.hide()
        event.stop_propagation()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self.visible:
            self.width = 0
            self.height = 0
            return (0, 0)

        self.width = constraints.max_width
        self.height = constraints.max_height

        if self._child and self._child in self._children:
            child_constraints = BoxConstraints(
                min_width=0, max_width=constraints.max_width, min_height=0, max_height=constraints.max_height
            )
            child_w, child_h = self._child.layout(child_constraints)
            child_x = (self.width - child_w) / 2
            child_y = (self.height - child_h) / 2
            self._child.set_bounds_internal(child_x, child_y, child_w, child_h)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if not self.visible:
            return

        progress = self._anim_tween.value
        if progress <= 0:
            return

        # ✅ effective_mask_color 已是 Color；未指定时使用 bg_mask 自带 alpha（0.45）
        mask_color = self.effective_mask_color
        if self._mask_color is not None:
            mask_alpha = int(self._mask_opacity * 255 * progress)
        else:
            mask_alpha = int(mask_color.a * progress)
        mask_rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(mask_rect, fill_color=mask_color.with_alpha(mask_alpha))

        if self._child and self._child in self._children:
            if progress < 1.0:
                context.set_opacity(progress)
            self._child.paint(context)

    def find_component_at(self, x: float, y: float):
        if not self.visible:
            return None

        if self._child and self._child in self._children:
            child_x = x - self._child.offset_x
            child_y = y - self._child.offset_y
            result = self._child.find_component_at(child_x, child_y)
            if result:
                return result

        return self

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        if not self.visible:
            return False
        return True
