"""
Message - 消息视图组件

显示由 ``MessageService`` 驱动的消息条目；视图只负责条目渲染、布局与进出场动画。
队列、最大条数、自动关闭定时器由服务层持有（``window.message``）。
"""

from typing import Callable, List, Optional, Tuple, Union

from ...core.animation import AnimationController, CurvedAnimation, EaseOutCurve
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..display.icons import CheckCircle, Close, CloseCircle, ExclamationCircle, InfoCircle
from ..enums import MessagePosition, MessageType
from ..overlay.component import OverlayComponent
from ._items import MessageItem


class Message(OverlayComponent):
    """
    消息视图组件

    通常不直接实例化：使用 ``window.message``（MessageService）获得队列、
    自动关闭与快捷方法。直接使用视图时通过 ``append_item`` / ``remove_item``
    管理条目：

        view = Message()
        view.append_item(MessageItem("操作成功", type="success"))
    """

    # 默认放置到 message 命名层（由 OverlayComponent 惰性 adopt）；服务视图同层
    default_layer = "message"

    # 入场/退场动画时长（秒）
    _ANIM_DURATION = 0.3

    # 入场动画向上滑入的最大距离（px）：render 的 slide_y = -_SLIDE_DISTANCE * (1 - progress)
    _SLIDE_DISTANCE = 24.0

    # ── 声明式属性（reactive_attr）──
    position = reactive_attr(default=MessagePosition.TOP, invalidates="layout", enum=MessagePosition)
    message_spacing = reactive_attr(default=10, invalidates="layout")

    def __init__(
        self,
        position: Union[MessagePosition, str] = MessagePosition.TOP,
        spacing: int = 10,
        **kwargs,
    ):
        """
        Args:
            position: 消息显示位置，可选值 TOP/BOTTOM
            spacing: 消息之间的间距
        """

        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._items: List[MessageItem] = []
        self._layout_dirty = False
        # 服务在条目真正移除（退出动画结束）后收到通知，用于提升等待队列
        self.on_item_removed: Optional[Callable[[MessageItem], None]] = None

        # property 参数走 setter
        self.message_spacing = spacing
        self.position = self.convert_enum(position, MessagePosition)

    # ── 视图 API（低层操作；策略在 MessageService）──

    @property
    def items(self) -> List[MessageItem]:
        """当前消息条目（只读副本，自顶向下顺序）。"""
        return list(self._items)

    def append_item(self, item: MessageItem):
        """添加一条消息并播放入场动画。"""
        # 惰性采用（O1.3）：首次添加消息时把 Message 采用到 "message" 层
        self._ensure_adopted()
        self._items.append(item)
        for comp in self._create_message_parts(item):
            self.add_child(comp)
        self._start_msg_anim(item)
        self.request_layout()

    def remove_item(self, item: MessageItem):
        """立即移除一条消息（不播放退出动画；供 clear / 服务销毁使用）。"""
        if item not in self._items:
            return
        self._items.remove(item)
        self._stop_msg_anim(item)
        for comp in list(item.parts.values()):
            self.remove_child(comp)
        item.parts = {}
        self.request_layout()

    def clear(self):
        """移除全部消息。"""
        for item in list(self._items):
            self.remove_item(item)

    def close_item(self, item: MessageItem):
        """关闭一条消息：先播放退出动画，结束后移除并通知服务（内部）。"""
        if item.closing or item not in self._items:
            return
        if not self._start_msg_exit_anim(item):
            self._finish_close_item(item)

    def _finish_close_item(self, item: MessageItem):
        """退出动画完成后的真正移除：通知服务腾出名额并提升等待消息。"""
        if item not in self._items:
            return
        self.remove_item(item)
        callback = self.on_item_removed
        if callback is not None:
            callback(item)

    # ── 动画 ──

    def _start_msg_anim(self, msg: MessageItem):
        """消息入场动画：淡入 + 从上方滑入（无动画环境时直接显示）。"""
        if msg.anim_ctrl is not None:
            return
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is None:
            return
        ctrl = AnimationController(duration=self._ANIM_DURATION)
        curved = CurvedAnimation(ctrl, EaseOutCurve())
        msg.anim_ctrl = ctrl
        msg.anim_curved = curved
        ctrl.reset()
        ctrl.forward()
        # 逐帧声明失效：帧循环只驱动 WM_PAINT，不驱动分层渲染的脏标记，
        # 入场动画期间由 listener 把消息浮层标脏（绘制周期内调用被 _painting 守卫挂起）
        ctrl.add_listener(self._on_msg_anim_frame)
        am.register(ctrl)

    def _start_msg_exit_anim(self, msg: MessageItem) -> bool:
        """消息退出动画：从当前进度反向播放（淡出 + 向上滑出）。

        Returns:
            True = 已启动退出动画（消息在动画完成前保留在 items）；
            False = 无动画环境，调用方应立即真正移除。
        """
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is None:
            return False

        ctrl = msg.anim_ctrl
        if ctrl is None:
            # 消息创建时尚未挂载（入场未经动画）：补建控制器并置为完成态，
            # 使退出从"全不透明"开始（与 _AnimatedOverlayBase 的初值写法一致）
            ctrl = AnimationController(duration=self._ANIM_DURATION)
            curved = CurvedAnimation(ctrl, EaseOutCurve())
            msg.anim_ctrl = ctrl
            msg.anim_curved = curved
            ctrl._elapsed = ctrl._duration
            ctrl.add_listener(self._on_msg_anim_frame)

        msg.closing = True
        # 退出动画自然完成时真正移除（stop() 不触发 on_end，不会误移除）
        ctrl.on_end = lambda m=msg: self._finish_close_item(m)
        ctrl.reverse()
        am.register(ctrl)
        return True

    def _stop_msg_anim(self, msg: MessageItem):
        ctrl = msg.anim_ctrl
        if ctrl is None:
            return
        ctrl.remove_listener(self._on_msg_anim_frame)
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is not None:
            am.unregister(ctrl)
        msg.anim_ctrl = None

    def _on_msg_anim_frame(self):
        """入场/退场动画逐帧失效：标记消息浮层为脏（分层渲染下驱动动画可见）。"""
        self.request_repaint()

    def _msg_anim_progress(self, msg: MessageItem) -> float:
        """当前消息的入场/退场动画进度（无动画环境时为 1.0 完成态）。"""
        curved = msg.anim_curved
        if curved is None:
            return 1.0
        return float(curved.value)

    def _handle_close_click(self, msg: MessageItem):
        """处理关闭按钮点击事件"""
        self.close_item(msg)

    def _create_message_parts(self, msg: MessageItem) -> List[Component]:
        from ..display import Text

        icons = {
            MessageType.SUCCESS: CheckCircle,
            MessageType.WARNING: ExclamationCircle,
            MessageType.ERROR: CloseCircle,
            MessageType.INFO: InfoCircle,
        }

        type_mapping = {
            MessageType.SUCCESS: "success",
            MessageType.WARNING: "warning",
            MessageType.ERROR: "error",
            MessageType.INFO: "info",
        }

        msg_type = msg.type
        icon_fn = icons.get(msg_type, InfoCircle)
        text_type = type_mapping.get(msg_type, "info")

        icon_size = theme_manager.current_theme.font_size_xl
        type_colors = {
            "success": theme_manager.current_theme.success,
            "warning": theme_manager.current_theme.warning,
            "error": theme_manager.current_theme.error,
            "info": theme_manager.current_theme.info,
        }
        icon = icon_fn(size=icon_size, color=type_colors.get(text_type, theme_manager.current_theme.info))

        parts = {
            "icon": icon,
            # antd 语义：内容文字 colorText，类型色只出现在图标
            "content": Text(
                text=msg.content, font_size=theme_manager.current_theme.font_size_base, type="default", wrap=True
            ),
        }

        if msg.closable:
            btn = Close(
                size=14, color=theme_manager.current_theme.text_tertiary, on_click=lambda m=msg: self._handle_close_click(m)
            )
            parts["close"] = btn

        msg.parts = parts
        return list(parts.values())

    # ── 布局 / 绘制 ──

    def get_preferred_size(self, constraints: Optional[BoxConstraints] = None) -> Tuple[float, float]:
        """计算首选尺寸"""
        if not self._items:
            return (0.0, 0.0)

        children = self.children
        if not children:
            return (0.0, 0.0)

        # 找到最宽的消息
        max_width = 0.0
        total_height = 0.0

        for child in children:
            pref_w, pref_h = child.get_preferred_size()
            max_width = max(max_width, pref_w)
            total_height += pref_h

        # 加上消息之间的间距
        if len(children) > 1:
            total_height += self.message_spacing * (len(children) - 1)

        return (max_width, total_height)

    def layout(self, constraints: BoxConstraints) -> tuple:
        if not self._items:
            return (0, 0)

        pad = 8
        gap = 4
        # 顶部偏移走主题 message_top
        top_offset = theme_manager.current_theme.message_top
        max_message_width = min(constraints.max_width - 80, 600)

        current_y = float(top_offset)
        max_width = 0.0

        for msg in self._items:
            parts = msg.parts
            icon = parts["icon"]
            content = parts["content"]
            close_btn = parts.get("close")

            icon.layout(BoxConstraints())
            icon_w, icon_h = icon.width, icon.height

            btn_w: float = 0
            btn_h: float = 0
            if close_btn:
                close_btn.layout(BoxConstraints())
                btn_w = close_btn.width + gap

            text_max_w = max_message_width - icon_w - gap - btn_w - pad * 2

            content.layout(BoxConstraints(0, text_max_w, 0, float("inf")))
            content_w = content.width
            content_h = content.height

            total_w = icon_w + gap + content_w + (btn_w if close_btn else 0) + pad * 2
            total_h = max(icon_h, content_h, btn_h if close_btn else 0) + pad * 2

            start_x = (constraints.max_width - total_w) // 2

            icon.set_bounds_internal(start_x + pad, current_y + pad + (total_h - pad * 2 - icon_h) // 2, icon_w, icon_h)

            content.set_bounds_internal(icon.offset_x + icon_w + gap, current_y + pad, content_w, content_h)

            if close_btn:
                close_btn.set_bounds_internal(
                    content.offset_x + content_w + gap,
                    current_y + pad + (total_h - pad * 2 - close_btn.height) // 2,
                    close_btn.width,
                    close_btn.height,
                )

            msg_width = total_w
            msg.msg_width = msg_width
            msg.msg_height = total_h
            msg.msg_offset_x = start_x
            msg.msg_offset_y = current_y

            max_width = max(max_width, msg_width)
            current_y += total_h + self.message_spacing

        if len(self._items) > 0:
            current_y -= self.message_spacing

        self.width = max_width
        self.height = current_y - top_offset

        return (self.width, self.height)

    def render(self, context):
        if not self._items:
            return

        from ...core import Rect

        border_radius = theme_manager.current_theme.border_radius

        for msg in self._items:
            # antd 语义：Message 容器用 colorBgElevated + boxShadow，类型色只出现在图标
            bg_color = theme_manager.current_theme.bg_elevated
            shadow_color = theme_manager.current_theme.shadow_medium_color

            # 入场动画：淡入 + 从上方滑入（progress 0→1）
            progress = self._msg_anim_progress(msg)
            if progress <= 0:
                continue
            slide_y = -self._SLIDE_DISTANCE * (1 - progress)

            # 背景/阴影使用布局位置，滑入偏移统一由下方 translate(0, slide_y) 施加
            # （原实现两者都加 slide_y，导致背景以两倍幅度上移、与图标/文字分离）
            bg_rect = Rect(msg.msg_offset_x, msg.msg_offset_y, msg.msg_width, msg.msg_height)

            if progress < 1.0:
                context.save()
                context.translate(0, slide_y)
                context.set_opacity(progress)
            # ✅ bg_elevated 已是 Color 实例，直接使用，避免每帧 Color.from_hex 解析
            shadow_offset_y = theme_manager.current_theme.shadow_medium_offset_y
            shadow_rect = Rect(bg_rect.x, bg_rect.y + shadow_offset_y, bg_rect.width, bg_rect.height)
            context.draw_rectangle(shadow_rect, fill_color=shadow_color, radius=border_radius)
            context.draw_rectangle(bg_rect, fill_color=bg_color, radius=border_radius)

            for comp in msg.parts.values():
                comp.paint(context)
            if progress < 1.0:
                context.restore()

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        """绘制边界（局部坐标）：消息在窗口内水平居中绘制，超出组件布局框。

        §18 溢出声明：render 在布局框之外绘制（居中 + 入场向上滑入 + 阴影下移），
        重写本方法给出保守的绘制边界，供视口剔除与分层渲染脏区归因使用。
        脏区必须覆盖入场动画的全部扫过区域（固定按最大滑入距离扩展），否则
        分层渲染的部分更新会漏掉消息实际绘制区域，消息在下次布局前不可见。
        """
        boxes = [
            (msg.msg_offset_x, msg.msg_offset_y, msg.msg_width, msg.msg_height)
            for msg in self._items
            if msg.msg_width > 0 and msg.msg_height > 0
        ]
        if not boxes:
            return (0.0, 0.0, 0.0, 0.0)

        left = min(box[0] for box in boxes)
        top = min(box[1] for box in boxes)
        right = max(box[0] + box[2] for box in boxes)
        bottom = max(box[1] + box[3] for box in boxes)

        # 上：入场动画从上方 _SLIDE_DISTANCE 处滑入；下：阴影向下偏移（+抗锯齿余量）
        top -= self._SLIDE_DISTANCE + 2
        shadow_pad = max(float(theme_manager.current_theme.shadow_medium_offset_y), 0.0)
        bottom += shadow_pad + 2
        return (left, top, right - left, bottom - top)

    def find_component_at(self, x: float, y: float) -> Optional["Component"]:
        """
        消息组件的查找组件

        Message组件是透明容器，不参与事件查找。
        让子组件（消息Row）自己检测是否被点击。
        如果子组件都没匹配，返回None而不是self（不阻挡事件）。

        注意：传入的x,y是相对于Message组件的坐标（父组件已做过转换）

        ⚠️ 重要：不检查contains_point，因为子组件可能超出Message的width边界（水平居中布局）
        让子组件自己的contains_point来检测。
        """
        if not self.visible:
            return None

        children: List[Component] = self.children

        # 确保布局已更新
        if children and hasattr(self, "layout"):
            if self._layout_dirty:
                if self.width == 0 and self.height == 0:
                    constraints = BoxConstraints.expand()
                else:
                    constraints = BoxConstraints.loose(self.width, self.height)

                width, height = self.layout(constraints)
                self.width = width
                self.height = height
                self._layout_dirty = False

        # 检查子组件（从后往前，顶层优先）
        for child in reversed(children):
            if not child.visible:
                continue

            # 转换坐标到子组件的局部坐标系
            child_x = x - child.offset_x
            child_y = y - child.offset_y
            result = child.find_component_at(child_x, child_y)
            if result:
                return result

        # 子组件都没匹配，返回None（不返回self，让事件穿透到下层）
        return None

    def hit_test(self, x: float, y: float) -> Optional["Component"]:  # type: ignore[override]
        """
        消息组件的命中测试

        Message组件是透明容器，不阻挡任何事件。
        让子组件自己处理hit_test。故意返回 None（非 False），
        与基类的 bool 签名不同——事件系统按真值消费，None 语义更明确。
        """
        return None
