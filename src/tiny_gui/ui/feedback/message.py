"""
Message - 消息提示组件
轻量级的全局反馈，自动消失
支持多消息同时显示，新消息排列在旧消息下面
每个消息可独立设置销毁时间和关闭按钮
"""

from typing import List, Optional, Tuple, Union

from ...core.animation import AnimationController, CurvedAnimation, EaseOutCurve
from ...core.logger import logger
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import BoxConstraints, Component
from ..display.icons import CheckCircle, Close, CloseCircle, ExclamationCircle, InfoCircle
from ..enums import MessagePosition, MessageType
from ._overlay_base import _OverlayComponentBase


class Message(_OverlayComponentBase):
    """
    消息提示组件

    轻量级的全局反馈，自动消失。

    使用示例：
        # 创建消息管理器（最多同时显示5条）
        message = Message(max_count=5)

        # 创建无限消息模式（所有消息直接上屏，不排队）
        message = Message(max_count=0)

        # 显示成功消息（使用默认配置）
        message.success("操作成功！")

        # 显示错误消息（自定义销毁时间）
        message.error("操作失败！", duration=5000)

        # 自定义消息（带关闭按钮）
        message.show("提示信息", type="warning", duration=3000, closable=True)

        # 手动关闭指定消息
        msg_id = message.show("重要通知", closable=True)
        message.close(msg_id)  # 手动关闭

    """

    # 注册到浮层栈的 message 层级（由 _OverlayComponentBase 自动管理）
    _overlay_layer_name = "message"

    # 入场/退场动画时长（秒）
    _ANIM_DURATION = 0.3

    # 入场动画向上滑入的最大距离（px）：render 的 slide_y = -_SLIDE_DISTANCE * (1 - progress)
    _SLIDE_DISTANCE = 24.0

    def __init__(
        self,
        duration: int = 3000,
        position: Union[MessagePosition, str] = MessagePosition.TOP,
        max_count: int = 5,
        spacing: int = 10,
        closable: bool = False,
        **kwargs,
    ):
        """
        Args:
            duration: 消息显示时长（毫秒）
            position: 消息显示位置，可选值 TOP/BOTTOM
            max_count: 最大同时显示消息数，0 表示无限制
            spacing: 消息之间的间距
            closable: 是否显示关闭按钮
        """

        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self.active_messages: List[dict] = []
        self.pending_messages: List[dict] = []
        self._cached_message_components: List[Component] = []
        self._timer_id_counter = 0
        self._message_id_counter = 0
        self._layout_dirty = False

        # property 参数走 setter
        self.duration = duration
        self.max_count = max_count
        self.spacing = spacing
        self.closable = closable
        self.position = self.convert_enum(position, MessagePosition)

    # ── 声明式属性（reactive_attr）──
    position = reactive_attr(default=MessagePosition.TOP, invalidates="layout", enum=MessagePosition)
    duration = reactive_attr(default=3000, invalidates=None)
    max_count = reactive_attr(default=5, invalidates=None)
    message_spacing = reactive_attr(default=10, invalidates="layout")
    default_closable = reactive_attr(default=False, invalidates="repaint")

    # spacing/closable 保留手写 property：与 message_spacing/default_closable 共享存储的别名

    @property
    def spacing(self):
        return self.message_spacing

    @spacing.setter
    def spacing(self, value):
        self.message_spacing = value

    @property
    def closable(self):
        return self.default_closable

    @closable.setter
    def closable(self, value):
        self.default_closable = value

    # Message 重写 show() 为"显示一条消息"（签名与基类不同，属 §13 文档允许的语义重定义）
    def show(  # type: ignore[override]
        self,
        content: str,
        type: Union[MessageType, str] = MessageType.INFO,
        duration: Optional[int] = None,
        closable: Optional[bool] = None,
    ) -> int:
        """
        显示消息

        Args:
            content: 消息内容
            type: 消息类型 (success, warning, error, info)
            duration: 显示时长（毫秒），默认使用构造函数的duration
            closable: 是否显示关闭按钮，默认使用构造函数的closable配置

        Returns:
            消息ID，可用于手动关闭消息
        """
        # 惰性采用（O1.3）：首次添加消息时把 Message 采用到 "message" 层
        self._ensure_adopted()
        # 生成唯一消息ID
        self._message_id_counter += 1
        message_id = self._message_id_counter

        # 转换为枚举
        msg_type = self.convert_enum(type, MessageType)

        msg = {
            "id": message_id,
            "content": content,
            "type": msg_type,  # 存储枚举值
            "duration": duration if duration is not None else self.duration,
            "closable": closable if closable is not None else self.closable,
            "timer_id": None,
            "hwnd": None,
            "_anim_ctrl": None,
            "_anim_curved": None,
            "_closing": False,
        }

        # max_count=0 表示无限制，直接显示
        # max_count>0 时检查是否达到上限
        if self.max_count == 0 or len(self.active_messages) < self.max_count:
            self.active_messages.append(msg)
            self._cached_message_components.extend(self._create_message_component(msg))
            self._start_msg_anim(msg)
            self.request_layout()
        else:
            # 否则加入等待队列
            self.pending_messages.append(msg)

        return message_id

    def close(self, message_id: int):  # type: ignore[override]
        """
        手动关闭指定消息

        Args:
            message_id: 消息ID（由show方法返回）
        """
        # 查找并关闭指定消息
        for msg in self.active_messages:
            if msg["id"] == message_id:
                self._close_message(msg)
                return

        # 如果不在活跃消息中，检查等待队列
        for msg in self.pending_messages:
            if msg["id"] == message_id:
                self.pending_messages.remove(msg)
                return

    def _apply_overlay_visibility(self, visible: bool) -> None:
        """浮层宿主驱动显隐：``Message.show()`` 语义是"添加一条消息"，
        因此这里直接走基类的可见性切换（不新增消息）。"""
        if visible:
            _OverlayComponentBase.show(self)
        else:
            _OverlayComponentBase.hide(self)

    def success(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        """显示成功消息"""
        return self.show(content, type=MessageType.SUCCESS, duration=duration, closable=closable)

    def warning(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        """显示警告消息"""
        return self.show(content, type=MessageType.WARNING, duration=duration, closable=closable)

    def error(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        """显示错误消息"""
        return self.show(content, type=MessageType.ERROR, duration=duration, closable=closable)

    def info(self, content: str, duration: Optional[int] = None, closable: Optional[bool] = None) -> int:
        """显示信息消息"""
        return self.show(content, type=MessageType.INFO, duration=duration, closable=closable)

    def _start_auto_close_timer(self, msg: dict):
        """为指定消息启动自动关闭定时器"""
        # ✅ 从根窗口获取定时器管理器
        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is None or timer_manager is None:
            logger.warning("Message: 根窗口中未找到 timer_manager")
            return

        # ✅ 使用窗口级别的定时器管理器
        def on_timeout():
            self._close_message(msg)

        timer_id = timer_manager.set_timer(on_timeout, msg["duration"])
        msg["timer_id"] = timer_id

    def _stop_auto_close_timer(self, msg: dict):
        """停止指定消息的自动关闭定时器"""
        # ✅ 从根窗口获取定时器管理器
        window = self.get_root_window()
        timer_manager = getattr(window, "timer_manager", None)
        if window is not None and timer_manager is not None and msg["timer_id"]:
            timer_manager.kill_timer(msg["timer_id"])
            msg["timer_id"] = None

    def _close_message(self, msg: dict):
        """关闭指定消息：先播放退出动画，动画结束后再真正移除。

        无动画环境（未挂载/无 AnimationManager，如纯逻辑测试）直接移除，
        保证 `close()` 语义在测试与嵌入式场景下仍是同步的。
        """
        if msg.get("_closing"):
            return
        self._stop_auto_close_timer(msg)

        if msg not in self.active_messages:
            return

        if not self._start_msg_exit_anim(msg):
            self._finish_close_message(msg)

    def _finish_close_message(self, msg: dict):
        """退出动画完成后的真正移除：清理动画/子组件，腾出名额并提升等待消息。"""
        if msg not in self.active_messages:
            return
        self.active_messages.remove(msg)
        self._stop_msg_anim(msg)
        for comp in msg.get("_parts", {}).values():
            if comp in self._cached_message_components:
                self._cached_message_components.remove(comp)
        self.request_layout()

        if self.pending_messages and (self.max_count == 0 or len(self.active_messages) < self.max_count):
            next_msg = self.pending_messages.pop(0)
            self.active_messages.append(next_msg)
            self._cached_message_components.extend(self._create_message_component(next_msg))
            self._start_msg_anim(next_msg)
            self.request_layout()

    def _start_msg_anim(self, msg: dict):
        """消息入场动画：淡入 + 从上方滑入（无动画环境时直接显示）。"""
        if msg["_anim_ctrl"] is not None:
            return
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is None:
            return
        ctrl = AnimationController(duration=self._ANIM_DURATION)
        curved = CurvedAnimation(ctrl, EaseOutCurve())
        msg["_anim_ctrl"] = ctrl
        msg["_anim_curved"] = curved
        ctrl.reset()
        ctrl.forward()
        # 逐帧声明失效：帧循环只驱动 WM_PAINT，不驱动分层渲染的脏标记，
        # 入场动画期间由 listener 把消息浮层标脏（绘制周期内调用被 _painting 守卫挂起）
        ctrl.add_listener(self._on_msg_anim_frame)
        am.register(ctrl)

    def _start_msg_exit_anim(self, msg: dict) -> bool:
        """消息退出动画：从当前进度反向播放（淡出 + 向上滑出）。

        Returns:
            True = 已启动退出动画（消息在动画完成前保留在 active_messages）；
            False = 无动画环境，调用方应立即真正移除。
        """
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is None:
            return False

        ctrl = msg.get("_anim_ctrl")
        if ctrl is None:
            # 消息创建时尚未挂载（入场未经动画）：补建控制器并置为完成态，
            # 使退出从"全不透明"开始（与 _AnimatedOverlayBase 的初值写法一致）
            ctrl = AnimationController(duration=self._ANIM_DURATION)
            curved = CurvedAnimation(ctrl, EaseOutCurve())
            msg["_anim_ctrl"] = ctrl
            msg["_anim_curved"] = curved
            ctrl._elapsed = ctrl._duration
            ctrl.add_listener(self._on_msg_anim_frame)

        msg["_closing"] = True
        # 退出动画自然完成时真正移除（stop() 不触发 on_end，不会误移除）
        ctrl.on_end = lambda m=msg: self._finish_close_message(m)
        ctrl.reverse()
        am.register(ctrl)
        return True

    def _stop_msg_anim(self, msg: dict):
        ctrl = msg.get("_anim_ctrl")
        if ctrl is None:
            return
        ctrl.remove_listener(self._on_msg_anim_frame)
        window = self.get_root_window()
        am = getattr(window, "animation_manager", None) if window else None
        if am is not None:
            am.unregister(ctrl)
        msg["_anim_ctrl"] = None

    def _on_msg_anim_frame(self):
        """入场/退场动画逐帧失效：标记消息浮层为脏（分层渲染下驱动动画可见）。"""
        self.request_repaint()

    def _msg_anim_progress(self, msg: dict) -> float:
        """当前消息的入场/退场动画进度（无动画环境时为 1.0 完成态）。"""
        curved = msg.get("_anim_curved")
        if curved is None:
            return 1.0
        return float(curved.value)

    def _handle_close_click(self, msg: dict):
        """处理关闭按钮点击事件"""
        self._close_message(msg)

    def _create_message_component(self, msg: dict):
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

        msg_type = msg["type"]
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
                text=msg["content"], font_size=theme_manager.current_theme.font_size_base, type="default", wrap=True
            ),
        }
        parts["icon"].parent = self
        parts["content"].parent = self

        if msg.get("closable", False):
            btn = Close(
                size=14, color=theme_manager.current_theme.text_tertiary, on_click=lambda m=msg: self._handle_close_click(m)
            )
            btn.parent = self
            parts["close"] = btn

        msg["_parts"] = parts
        return list(parts.values())

    def _create_message_components(self):
        self._cached_message_components = []
        for msg in self.active_messages:
            self._cached_message_components.extend(self._create_message_component(msg))

    @property
    def children(self) -> List[Component]:
        """返回所有消息组件"""
        return self._cached_message_components

    @children.setter
    def children(self, value):
        """禁止直接设置"""
        pass

    @property
    def all_children(self) -> List[Component]:
        """返回所有子组件（包括实际子组件和虚拟子组件）"""
        return self.children + self.virtual_children

    def get_preferred_size(self, constraints: Optional[BoxConstraints] = None) -> Tuple[float, float]:
        """计算首选尺寸"""
        if not self.active_messages:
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
            total_height += self.spacing * (len(children) - 1)

        return (max_width, total_height)

    def layout(self, constraints: BoxConstraints) -> tuple:
        if not self.active_messages:
            return (0, 0)

        pad = 8
        gap = 4
        # 顶部偏移走主题 message_top
        top_offset = theme_manager.current_theme.message_top
        max_message_width = min(constraints.max_width - 80, 600)

        current_y = top_offset
        max_width = 0

        for msg in self.active_messages:
            parts = msg["_parts"]
            icon = parts["icon"]
            content = parts["content"]
            close_btn = parts.get("close")

            icon.layout(BoxConstraints())
            icon_w, icon_h = icon.width, icon.height

            btn_w = btn_h = 0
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
            msg["_msg_width"] = msg_width
            msg["_msg_height"] = total_h
            msg["_msg_offset_x"] = start_x
            msg["_msg_offset_y"] = current_y

            max_width = max(max_width, msg_width)
            current_y += total_h + self.spacing

        if len(self.active_messages) > 0:
            current_y -= self.spacing

        self.width = max_width
        self.height = current_y - top_offset

        return (self.width, self.height)

    def render(self, context):
        if not self.active_messages:
            return

        from ...core import Rect

        border_radius = theme_manager.current_theme.border_radius

        for msg in self.active_messages:
            if msg["timer_id"] is None:
                self._start_auto_close_timer(msg)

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
            bg_rect = Rect(msg["_msg_offset_x"], msg["_msg_offset_y"], msg["_msg_width"], msg["_msg_height"])

            if progress < 1.0:
                context.save()
                context.translate(0, slide_y)
                context.set_opacity(progress)
            # ✅ bg_elevated 已是 Color 实例，直接使用，避免每帧 Color.from_hex 解析
            shadow_offset_y = theme_manager.current_theme.shadow_medium_offset_y
            shadow_rect = Rect(bg_rect.x, bg_rect.y + shadow_offset_y, bg_rect.width, bg_rect.height)
            context.draw_rectangle(shadow_rect, fill_color=shadow_color, radius=border_radius)
            context.draw_rectangle(bg_rect, fill_color=bg_color, radius=border_radius)

            for comp in msg["_parts"].values():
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
            (msg["_msg_offset_x"], msg["_msg_offset_y"], msg["_msg_width"], msg["_msg_height"])
            for msg in self.active_messages
            if "_msg_width" in msg and "_msg_height" in msg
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

        children = self.children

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

    def get_window_manager(self):
        """从父组件链获取平台窗口实例（IWindow）"""
        parent = self.parent
        while parent:
            if getattr(parent, "_is_window", False):
                return getattr(parent, "_platform_window", None)
            parent = getattr(parent, "parent", None)
        return None
