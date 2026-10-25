"""浮层组件基类

统一 Modal/Dialog/Drawer/Message/Notification/Fullscreen 等浮层组件的共性：

1. **浮层栈自动注册/注销**：通过 ``_overlay_layer_name`` 类属性声明语义层级，
   ``on_mount``/``on_unmount`` 自动注册/注销到所属 Window 的浮层栈
   （``content_stack``；入栈后由 ``OverlayManager`` 放入独立 ``OverlayLayer``）。
   注册不改变可见性（``push(show=False)``）：显示由 ``show()`` 显式驱动。
2. **show/hide/close/toggle/is_open 语义**：基于基类 ``visible`` 属性，
   提供 show/hide/close/toggle/is_open 标准方法 + ``_on_show``/``_on_hide`` 扩展钩子。
3. **visible 代理**：直接复用 ``Component.visible``（``_visible`` + ``request_layout``）。
   子类如需代理到内部子组件状态（如 Dialog → Modal），重写 ``visible`` getter/setter。

设计动机：
- 消除各浮层组件中重复的 on_mount/on_unmount 注册逻辑
- 统一 visible 代理模式，避免 §13 文档中 ``hasattr``/``_root_window`` 防御式检查
  （``request_layout``/``request_repaint`` 已有 ``_is_mounted`` 守卫）
- 为 Message/Notification 等列表式浮层提供浮层栈注册能力

子类配置：
- ``_overlay_layer_name``: 语义层级名称（None 表示不注册到浮层栈，
  如 Dialog 是控制器（内部 Modal 注册）、Drawer 作为普通内容渲染）

子类扩展：
- ``_on_show()``: 显示时调用（如触发 on_open 回调）
- ``_on_hide()``: 隐藏时调用（如触发 on_close 回调）

子类可重写：
- ``visible`` getter/setter：代理到内部子组件状态（如 Dialog → Modal）
- ``show()`` / ``hide()``：自定义显示/隐藏逻辑（如 Dialog 代理到 Modal，
  Message 重写 show() 为"显示一条消息"）
- ``_apply_overlay_visibility()``：浮层宿主驱动显隐时的入口，默认转调
  ``show()`` / ``hide()``；``show()`` 签名被重定义（Message）时必须重写
"""

from typing import TYPE_CHECKING, Optional

from ...core.animation import AnimationController, CurvedAnimation, EaseOutCurve, Tween
from ..core import Component
from ..overlay.placement import OverlayPlacement

if TYPE_CHECKING:
    from ..window import Window

# 命令式浮层（Dialog.info 等 / show_modal）关闭后的延迟销毁间隔（毫秒）：
# 需覆盖 Modal 0.25s 淡出动画 + 帧缓冲，避免卸载截断退出动画
COMMAND_DESTROY_DELAY_MS = 350


def resolve_command_window(window: Optional["Window"] = None) -> Optional["Window"]:
    """解析命令式浮层的目标窗口。

    Args:
        window: 显式指定的窗口；None 时使用单窗口架构的全局当前窗口（O(1)）。

    Returns:
        Window 实例，找不到时返回 None（由调用方决定是否抛错）。
    """
    if window is not None:
        return window
    from ...core import get_current_window

    return get_current_window()


def destroy_component_from_window(component: Component) -> None:
    """从所属窗口卸载并销毁命令式浮层组件（幂等）。

    浮层条目（含出栈但仍由管理器保留层组的组件）走 ``dispose_overlay``：
    出栈并卸载层子树；普通内容控制器（如命令式 Dialog）走 ``remove_child``。

    安全性：仅在组件处于"用户主动隐藏"状态（``_visible=False``，不含
    淡出动画期间的 visible 代理 True）时执行；延迟销毁期间被重新 show()
    的组件（``_visible=True``）会被跳过。
    """
    if getattr(component, "_visible", False):
        return
    win = component.get_root_window()
    if win is None:
        parent = component.parent
        win = parent if getattr(parent, "_is_window", False) else None
    if win is None:
        return
    stack = getattr(win, "content_stack", None)
    host = getattr(win, "overlay_host", None)
    adopted = host is not None and host.is_overlay_component(component)
    if host is not None and (adopted or (stack is not None and stack.contains(component))):
        host.dispose(component)
    else:
        win.remove_child(component)


def schedule_overlay_destroy(window: "Window", component: Component) -> None:
    """延迟销毁命令式浮层组件：等淡出动画结束后从窗口卸载。

    回调经 ``timer_manager`` → ``event_loop.post_event`` 投递主线程执行
    （线程安全，见 ContentStack 线程模型）。无 timer_manager 的环境
    立即同步销毁。
    """
    timer_manager = getattr(window, "timer_manager", None)
    if timer_manager is not None:
        timer_manager.set_timer(
            lambda: destroy_component_from_window(component), COMMAND_DESTROY_DELAY_MS
        )
    else:
        destroy_component_from_window(component)


class _OverlayComponentBase(Component):
    """浮层组件基类

    参考 Flutter Overlay + OverlayEntry 模式，统一浮层组件的生命周期管理。
    不重写 ``visible`` property，直接复用 ``Component.visible``。
    """

    _overlay_layer_name: Optional[str] = None

    @property
    def effective_layer(self) -> Optional[str]:
        """0.7 兼容：未显式 ``layer=`` 且无 ``default_layer`` 时取 ``_overlay_layer_name``。"""
        layer: Optional[str] = super().effective_layer
        if layer is None and not self._layer_is_explicit and self.default_layer is None:
            return self._overlay_layer_name
        return layer

    def _on_layer_changed(self) -> None:
        """放置层变化：已采用的浮层换层 / 显式内联时释放层条目。"""
        if not getattr(self, "_is_mounted", False):
            return
        from ..overlay.host import OverlayHost

        host = OverlayHost.of(self)
        if host is None:
            return
        layer = self.effective_layer
        if layer is None:
            host.release(self)
        elif host.is_overlay_component(self) or self.visible:
            host.adopt(self, layer=layer, show=self.visible)

    # 锚定放置描述（None = 非锚定，保持 (0, 0) loose 语义）。子类可在构造器中
    # 赋值（如 ``self.overlay_placement = OverlayPlacement(anchor=...)``）。
    overlay_placement: Optional[OverlayPlacement] = None
    # 点击面板外是否关闭（由宿主在 MOUSE_DOWN 目标解析前处理）
    overlay_dismiss_on_outside_click: bool = False

    def on_mount(self):
        super().on_mount()
        # 惰性采用（O1.3）：不可见（声明但未 show）的浮层不建层；
        # 默认可见的容器型浮层（Message / Notification 等）在挂载时即采用，
        # 保持 0.7 的"随树可见"语义（服务化在 O3.2 接管）。
        if self.effective_layer is not None and self.visible:
            self._ensure_adopted()

    def on_unmount(self):
        super().on_unmount()

    def _ensure_adopted(self):
        """确保已采用到最近的 ``OverlayHost``（惰性 adopt 的唯一入口）。

        - ``effective_layer is None``：本类组件不参与浮层层（内联渲染）；
        - 未找到宿主时抛明确错误，提示把 ``OverlayHost`` 放进窗口；
        - 幂等：已采用时只返回宿主，不重复建层。
        """
        layer = self.effective_layer
        if layer is None:
            return None
        # 延迟导入：反馈层依赖宿主层，但宿主层不得反向依赖反馈层
        from ..overlay.host import OverlayHost

        host = OverlayHost.of(self)
        if host is None:
            root = self.get_root_window()
            host = getattr(root, "overlay_host", None)
        if host is None:
            # 未挂载的组件（单元测试 / 预挂载 show）没有宿主可归：只切可见性。
            # 已挂载却找不到宿主属于配置错误（窗口没有 OverlayHost）。
            if getattr(self, "_is_mounted", False):
                raise RuntimeError(
                    "浮层组件需要 OverlayHost：请把 OverlayHost 放进窗口，"
                    "或在该宿主子树内声明组件"
                )
            return None
        if host.layer_for(self) is None or host.stack.get_entry(self) is None:
            # show=False：可见性由调用方（show()）驱动，避免 _apply_visibility 重入
            host.adopt(
                self,
                layer=layer,
                placement=self.overlay_placement,
                dismiss_on_outside_click=self.overlay_dismiss_on_outside_click,
                show=False,
            )
        return host

    def show(self):
        """显示浮层（惰性采用：首次 show 时才建层）。

        幂等：已显示时调用无效果。
        触发 ``_on_show`` 钩子（子类可重写以触发 on_open 等回调）。
        """
        if self.visible:
            return
        self._ensure_adopted()
        self.visible = True
        self._on_show()
        self._refresh_window_interaction()

    def hide(self):
        """隐藏浮层。

        幂等：已隐藏时调用无效果。
        触发 ``_on_hide`` 钩子（子类可重写以触发 on_close 等回调）。
        """
        if not self.visible:
            return
        self.visible = False
        self._on_hide()
        self._refresh_window_interaction()

    def _refresh_window_interaction(self):
        """可见性变化后校正焦点/鼠标捕获/悬停（barrier 生效或解除）。"""
        window = self.get_root_window()
        refresh = getattr(window, "refresh_overlay_interaction", None)
        if refresh is not None:
            refresh()

    def _apply_overlay_visibility(self, visible: bool) -> None:
        """浮层宿主（``show_overlay`` / 入栈挂载）驱动的可见性切换。

        默认复用 ``show()`` / ``hide()`` 语义（含 ``_on_show`` / ``_on_hide``
        钩子与子类动画）。``Message`` 把 ``show()`` 重定义为"添加一条消息"，
        需重写本方法走基类可见性切换。
        """
        if visible:
            self.show()
        else:
            self.hide()

    def close(self):
        """关闭浮层（语义等于 hide）。"""
        self.hide()

    def toggle(self):
        """切换显示/隐藏状态。"""
        if self.visible:
            self.hide()
        else:
            self.show()

    def is_open(self) -> bool:
        """是否处于打开状态。"""
        return self.visible

    def _on_show(self):
        """子类扩展钩子：显示时调用（默认空实现）。"""
        pass

    def _on_hide(self):
        """子类扩展钩子：隐藏时调用（默认空实现）。"""
        pass

    def _on_overlay_outside_press(self, x: float, y: float):
        """面板外 MOUSE_DOWN 钩子（宿主在目标解析前调用）。

        默认隐藏自身；需要关闭内部状态（如 Select 下拉）的子类可重写。
        仅当条目声明 ``dismiss_on_outside_click`` 时会被调用。
        """
        self.hide()


class _AnimatedOverlayBase(_OverlayComponentBase):
    """带显示/隐藏过渡动画的浮层基类（Modal / Drawer 共享）。

    消除 Modal/Drawer 中逐字重复的"显示/隐藏驱动动画"样板：

    - ``visible`` 代理动画状态：退出动画期间仍视为可见（保证退出帧渲染与事件拦截），
      且 ``show()`` 在淡出期间可立即反向
    - ``show()`` / ``hide()`` 切换 ``_visible`` 的同时驱动 ``_anim_ctrl`` 前进/后退
    - 无动画环境（测试/未挂载）直接跳变到目标进度
    - ``on_unmount`` 自动停止动画并注销

    子类约定：
    - 类属性 ``_anim_duration`` 配置动画时长（秒）
    - ``render()`` 读取 ``self._anim_tween.value`` 作为进度（0→1）
    """

    _anim_duration: float = 0.25

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 过渡动画（单 controller，进度 0→1）
        self._anim_ctrl = AnimationController(duration=self._anim_duration)
        self._anim_curved = CurvedAnimation(self._anim_ctrl, EaseOutCurve())
        self._anim_tween = Tween(0.0, 1.0).animate(self._anim_curved)
        # 初始置为已完成（进度 1），避免首帧误触发动画
        self._anim_ctrl._elapsed = self._anim_ctrl._duration
        self._anim_ctrl.add_listener(self._on_anim_changed)

    @property
    def visible(self) -> bool:
        """动画退出期间仍视为可见（保证退出帧渲染与事件拦截）。"""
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
        """显示浮层（显示动画；无动画环境时直接显示；首次显示惰性 adopt）。"""
        if self._visible:
            return
        self._ensure_adopted()
        self._visible = True
        self.request_layout()
        self._on_show()
        self._start_anim(forward=True)
        self._refresh_window_interaction()

    def hide(self):
        """隐藏浮层（隐藏动画；无动画环境时直接隐藏）。"""
        if not self._visible:
            return
        self._visible = False
        self.request_layout()
        self._on_hide()
        self._start_anim(forward=False)
        self._refresh_window_interaction()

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
        # 逐帧声明失效（AGENTS §8.8）：帧循环只驱动 WM_PAINT，分层渲染下
        # 干净视觉组由 should_paint_layer 跳过——不逐帧标脏则淡入/淡出冻结，
        # 表面停留在动画起点的内容（dialog/drawer 显示不全或不可见）。
        # 绘制周期内调用被 _painting 守卫挂起（仅上报渲染器脏标记），
        # 单层后端零额外开销。
        self.request_repaint()
        if not self._anim_ctrl.is_animation_active():
            # 退出动画收尾：此时 visible 代理已转为 False，校正被遮挡的交互态
            self._refresh_window_interaction()

    def on_unmount(self):
        self._anim_ctrl.stop()
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is not None:
            am.unregister(self._anim_ctrl)
        super().on_unmount()
