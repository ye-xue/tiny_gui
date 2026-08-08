"""Window 事件分发 mixin（阶段3.1 拆分）。

三阶段事件流、点击合成、ENTER/LEAVE 追踪、IME 路由。
"""

import time
from typing import TYPE_CHECKING, List

from ..core.events import Event, EventType
from ..core.logger import logger

if TYPE_CHECKING:
    from .core import Component


class _WindowEventMixin:
    """事件分发引擎：要求宿主提供 focus_manager / _mouse_down_targets 等状态。"""

    def _dispatch_event(self, event, target, bubble: bool = True):
            """
            统一的事件分发方法，执行完整的三阶段事件流

            1. 捕获阶段：从 Window 向下传播到目标组件
            2. 目标阶段：触发目标组件的回调
            3. 冒泡阶段：从目标组件向上传播回 Window

            Args:
                event: 事件对象
                target: 目标组件
                bubble: 是否执行冒泡阶段。合成的 MOUSE_ENTER/LEAVE 传 False
                    （DOM mouseenter/mouseleave 不冒泡，避免子组件切换时
                    祖先收到 LEAVE/ENTER 回声导致悬停抖动）
            """
            self._dispatch_capturing(event, target)

            if not event.is_stopped:
                event.event_phase = Event.AT_TARGET
                event.current_target = target
                callbacks = target._event_callbacks.get(event.type)
                if callbacks:
                    for cb in list(callbacks):
                        try:
                            cb(event)
                        except Exception as e:
                            logger.error("Error in target handler for %s: %s", type(target).__name__, e)

            if bubble and not event.is_stopped:
                self._dispatch_bubbling(event, target)

    def _dispatch_capturing(self, event, target):
            """
            捕获阶段：从 Window 向下传播到目标组件

            事件沿组件树从外向内传播，祖先组件可以在事件到达目标之前拦截。
            调用 event.stop_propagation() 可阻止事件继续向下传播。

            与 Web 行为一致：只调用 capture=True 注册的回调（_capture_callbacks）。

            Args:
                event: 事件对象
                target: 目标组件
            """
            path = []
            current = target
            while current and current != self:
                path.append(current)
                current = current.parent

            path.reverse()

            event.event_phase = Event.CAPTURING_PHASE
            for component in path:
                if event.is_stopped:
                    break

                event.current_target = component

                callbacks = component._capture_callbacks.get(event.type)
                if callbacks:
                    for cb in list(callbacks):
                        try:
                            cb(event)
                        except Exception as e:
                            logger.error("Error in capture handler for %s: %s", type(component).__name__, e)

    def _dispatch_bubbling(self, event, target):
            """
            冒泡阶段：从目标组件向上传播回 Window

            事件沿组件树从内向外传播，祖先组件可以在事件被目标处理之后收到通知。
            调用 event.stop_propagation() 可阻止事件继续向上冒泡。

            与 Web addEventListener 行为一致：调用 on() 注册的回调（_event_callbacks），
            这些回调在目标阶段和冒泡阶段都会被触发。

            Args:
                event: 事件对象
                target: 目标组件
            """
            event.event_phase = Event.BUBBLING_PHASE
            current = target.parent
            while current and current != self:
                if event.is_stopped:
                    break

                event.current_target = current

                callbacks = current._event_callbacks.get(event.type)
                if callbacks:
                    for cb in list(callbacks):
                        try:
                            cb(event)
                        except Exception as e:
                            logger.error("Error in bubble handler for %s: %s", type(current).__name__, e)

                current = current.parent

    def _dispatch_key_event_to_tree(self, event):
            def _dispatch_recursive(component):
                callbacks = getattr(component, "_event_callbacks", {}).get(EventType.KEY_DOWN)
                if callbacks:
                    for cb in list(callbacks):
                        try:
                            cb(event)
                        except Exception as e:
                            logger.error("Error in key handler for %s: %s", type(component).__name__, e)
                    if getattr(event, "is_stopped", False):
                        return True

                for child in getattr(component, "_children", []):
                    if _dispatch_recursive(child):
                        return True

                return False

            for child in self._children:
                if _dispatch_recursive(child):
                    break

    def handle_event(self, event):
            """
            重写事件处理方法，实现 Web 标准的三阶段事件流

            事件流三个阶段：
            1. 捕获阶段（Capturing）：从 Window 向下传播到目标父组件
            2. 目标阶段（Target）：触发目标组件的事件
            3. 冒泡阶段（Bubbling）：从目标向上传播回 Window

            Args:
                event: 事件对象
            """
            # ✅ 性能统计：记录事件处理开始时间
            event_start = time.perf_counter()

            from ..core.events import EventType, MouseInputEvent

            # ✅ 对于鼠标事件，先查找目标组件
            if isinstance(event, MouseInputEvent):
                mouse_data = event.get_data()
                if mouse_data:
                    target = None

                    # ✅ 检查是否有组件捕获了鼠标（所有鼠标事件类型均需检查）
                    mouse_capture = self.focus_manager.get_mouse_capture()

                    # ✅ 对于 MOUSE_MOVE 事件，先处理鼠标追踪（触发 MOUSE_ENTER/LEAVE）
                    if event.type == EventType.MOUSE_MOVE:
                        # 查找当前鼠标下的组件（用于鼠标追踪）
                        hover_target = self.find_component_at(mouse_data.x, mouse_data.y)

                        # 处理鼠标追踪，触发 MOUSE_ENTER/LEAVE 事件
                        self.handle_mouse_tracking(event, hover_target)

                        # 如果有组件捕获了鼠标，MOUSE_MOVE 也发给捕获者
                        if mouse_capture:
                            target = mouse_capture
                        else:
                            target = hover_target
                    else:
                        # 其他鼠标事件（DOWN/UP等），正常查找目标
                        if mouse_capture:
                            target = mouse_capture
                        else:
                            # 查找鼠标位置下的组件
                            target = self.find_component_at(mouse_data.x, mouse_data.y)

                    if target and target != self:
                        event.target = target

                        # ✅ 记录按下目标（按按键区分），供 CLICK 合成校验 down/up 目标一致性
                        if event.type == EventType.MOUSE_DOWN:
                            self._mouse_down_targets[mouse_data.button] = target

                        self._dispatch_event(event, target)

                        if event.type == EventType.MOUSE_UP and mouse_data.is_left_button:
                            self._synthesize_click_event(mouse_data, target)

                        return

                    # ✅ 按下发生在空白区域/窗口自身：清除该按键的按下目标，
                    # 避免残留记录导致后续在组件上释放时误判为 CLICK
                    if event.type == EventType.MOUSE_DOWN:
                        self._mouse_down_targets[mouse_data.button] = None

            # 处理窗口级别的事件
            if event.type == EventType.WINDOW_CLOSE:
                # ✅ 托盘模式：隐藏到托盘而不是关闭
                if self._tray_bound:
                    self.hide_to_tray()
                    event.stop_propagation()
                    return
                # 正常关闭
                self.close()
                event.stop_propagation()
                return

            elif event.type == EventType.WINDOW_DESTROY:
                if hasattr(self, "_on_destroy"):
                    self._on_destroy()
                if self.on_window_destroy:
                    # ✅ 用户销毁回调（在内部清理之后调用）
                    self.on_window_destroy()
                event.stop_propagation()
                return

            elif event.type in (EventType.WINDOW_MINIMIZE, EventType.WINDOW_MAXIMIZE, EventType.WINDOW_RESTORE):
                if hasattr(self, "_on_window_state_change"):
                    self._on_window_state_change(event.type)
                event.stop_propagation()
                return

            elif event.type == EventType.WINDOW_MOVE:
                data = event.get_data() if hasattr(event, "get_data") else None
                if data and self.on_window_move:
                    # 回调签名：(x: int, y: int) 逻辑像素客户区坐标
                    self.on_window_move(data.x, data.y)
                event.stop_propagation()
                return

            elif event.type == EventType.DROP_FILES:
                data = event.get_data()
                if data and self.on_drop_files:
                    # 回调签名：(files: List[str], x: int, y: int) 客户区逻辑像素坐标
                    self.on_drop_files(data.files, data.x, data.y)
                event.stop_propagation()
                return

            elif event.type == EventType.DPI_CHANGED:
                data = event.get_data()
                if data:
                    # ✅ DPI 变化：标记重布局 + 强制重测文本（缓存测量失效）
                    self._needs_layout = True
                    self._force_remeasure = True
                    if self.on_dpi_changed:
                        # 回调签名：(old_dpi: int, new_dpi: int, scale: float)
                        self.on_dpi_changed(data.old_dpi, data.new_dpi, data.scale)
                    # 触发重绘（布局会在下一帧 _on_paint 中重算）
                    self.request_repaint()
                event.stop_propagation()
                return

            elif event.type == EventType.MONITOR_CHANGED:
                data = event.get_data()
                if data and self.on_monitor_changed:
                    # 回调签名：(monitor_handle, reason: str)
                    # reason ∈ {"window_moved", "display_change"}
                    self.on_monitor_changed(data.monitor_handle, data.reason)
                event.stop_propagation()
                return

            elif event.type == EventType.APP_FOREGROUND:
                if self.on_app_foreground:
                    self.on_app_foreground()
                event.stop_propagation()
                return

            elif event.type == EventType.APP_BACKGROUND:
                if self.on_app_background:
                    self.on_app_background()
                event.stop_propagation()
                return

            elif event.type == EventType.WINDOW_FOCUS:
                if self.on_window_focus:
                    self.on_window_focus()
                event.stop_propagation()
                return

            elif event.type == EventType.WINDOW_BLUR:
                if self.on_window_blur:
                    self.on_window_blur()
                event.stop_propagation()
                return

            elif event.type == EventType.PAINT:
                # 处理绘制事件
                if self._platform_window is not None and hasattr(self, "_on_paint"):
                    self._on_paint(self.hwnd)
                event.stop_propagation()
                return

            elif event.type == EventType.KEY_DOWN:
                focused = self.focus_manager.get_focused()
                if focused:
                    event.target = focused
                    self._dispatch_event(event, focused)
                else:
                    self._dispatch_key_event_to_tree(event)
                event.stop_propagation()
                return

            elif event.type == EventType.CHAR_INPUT:
                # 字符输入交给有焦点的组件
                focused_component = self.focus_manager.get_focused_component()
                if focused_component and hasattr(focused_component, "handle_char_input"):
                    if focused_component.handle_char_input(ord(event.key.char)):
                        event.stop_propagation()
                        return

            elif event.type == EventType.IME_COMPOSITION_START:
                # IME 开始组合
                focused_component = self.focus_manager.get_focused_component()
                if focused_component and hasattr(focused_component, "_handle_ime_composition"):
                    focused_component._handle_ime_composition("")
                    event.stop_propagation()
                    return

            elif event.type == EventType.IME_PREEDIT:
                # IME 预编辑文本变化
                focused_component = self.focus_manager.get_focused_component()
                if focused_component and hasattr(focused_component, "_handle_ime_composition"):
                    focused_component._handle_ime_composition(event.key.char)
                    event.stop_propagation()
                    return

            elif event.type == EventType.IME_COMPOSITION_END:
                # IME 组合结束
                focused_component = self.focus_manager.get_focused_component()
                if focused_component:
                    if event.key.char:  # 有文本内容
                        if hasattr(focused_component, "_handle_ime_composition_end"):
                            focused_component._handle_ime_composition_end(event.key.char)
                    else:
                        if hasattr(focused_component, "_handle_ime_end_composition"):
                            focused_component._handle_ime_end_composition()
                    event.stop_propagation()
                    return

            # ✅ 性能统计：记录事件处理耗时
            event_time = (time.perf_counter() - event_start) * 1000
            if hasattr(self, "perf_stats"):
                self.perf_stats.record_event(str(event.type), event_time)

    def handle_char_input(self, char_code: int) -> bool:
            """
            处理字符输入（由平台层调用）

            Args:
                char_code: 字符代码

            Returns:
                bool: 如果事件被处理返回 True，否则返回 False
            """
            # ✅ 查找当前有焦点的 Input 组件
            focused_component = self.focus_manager.get_focused_component()

            if focused_component and hasattr(focused_component, "handle_char_input"):
                return focused_component.handle_char_input(char_code)

            return False

    def handle_ime_composition(self, composition_text: str):
            """
            处理 IME 组合事件（由平台层调用）

            Args:
                composition_text: 组合文本
            """
            focused_component = self.focus_manager.get_focused_component()

            if focused_component and hasattr(focused_component, "_handle_ime_composition"):
                focused_component._handle_ime_composition(composition_text)

    def handle_ime_composition_end(self, final_text: str):
            """
            处理 IME 组合结束事件（由平台层调用）

            Args:
                final_text: 最终文本
            """
            focused_component = self.focus_manager.get_focused_component()

            if focused_component and hasattr(focused_component, "_handle_ime_composition_end"):
                focused_component._handle_ime_composition_end(final_text)

    def handle_ime_end_composition(self):
            """
            处理 IME 结束组合事件（由平台层调用）
            """
            focused_component = self.focus_manager.get_focused_component()

            if focused_component:
                # 重置 IME 状态
                if hasattr(focused_component, "_ime_composition_text"):
                    focused_component._ime_composition_text = ""
                if hasattr(focused_component, "_ime_composing"):
                    focused_component._ime_composing = False
                # 记录 IME 结束时间，用于阻止后续 WM_CHAR
                if hasattr(focused_component, "_ime_end_time"):
                    focused_component._ime_end_time = time.time()
                # 触发重绘
                focused_component.request_repaint()

    def _synthesize_click_event(self, mouse_data, target):
            """
            合成点击事件 - 在 MOUSE_UP 后判断是否生成 CLICK/DOUBLE_CLICK/TRIPLE_CLICK

            逻辑（遵循 Web/Flutter 惯例）：
            1. 仅当 MOUSE_DOWN 与 MOUSE_UP 命中同一目标时才合成 CLICK
               （在 A 上按下、拖到 B 上释放 → 不产生点击；空白处按下 → 不产生点击）
            2. 同一按钮、同一目标、同一位置（5px内）、间隔 < 500ms → 累加点击计数
            3. 计数到达 2 时额外触发 MOUSE_DOUBLE_CLICK
            4. 计数到达 3+ 时额外触发 MOUSE_TRIPLE_CLICK 并重置
            """
            from ..core.events import MouseEvent, MouseInputEvent

            # ✅ 按下/释放目标一致性校验（Web 语义：click 只在同一目标上产生）
            down_target = self._mouse_down_targets.get(mouse_data.button)
            if down_target is None or down_target is not target:
                # 拖拽/跨组件释放不产生点击；保持点击计数不跨目标累积
                self._click_count = 0
                self._last_click_target = None
                return

            now = time.time()
            pos = (mouse_data.x, mouse_data.y)
            button = mouse_data.button

            is_same_click = (
                button == self._last_click_button
                and target == self._last_click_target
                and now - self._last_click_time < self._CLICK_INTERVAL
                and abs(pos[0] - self._last_click_pos[0]) <= self._CLICK_DISTANCE
                and abs(pos[1] - self._last_click_pos[1]) <= self._CLICK_DISTANCE
            )

            if is_same_click:
                self._click_count += 1
            else:
                self._click_count = 1

            self._last_click_time = now
            self._last_click_pos = pos
            self._last_click_button = button
            self._last_click_target = target

            # 1. MOUSE_CLICK 总是触发（Web/Flutter 惯例）
            click_data = MouseEvent(
                x=mouse_data.x, y=mouse_data.y, button=button, click_count=1, shift=mouse_data.shift, ctrl=mouse_data.ctrl
            )
            click_event = MouseInputEvent(EventType.MOUSE_CLICK, click_data, source=self.hwnd)
            click_event.target = target
            self._dispatch_event(click_event, target)

            # 2. 计数到达 2 时额外触发 DOUBLE_CLICK
            if self._click_count == 2:
                dbl_data = MouseEvent(
                    x=mouse_data.x,
                    y=mouse_data.y,
                    button=button,
                    click_count=2,
                    shift=mouse_data.shift,
                    ctrl=mouse_data.ctrl,
                )
                dbl_event = MouseInputEvent(EventType.MOUSE_DOUBLE_CLICK, dbl_data, source=self.hwnd)
                dbl_event.target = target
                self._dispatch_event(dbl_event, target)
            # 3. 计数到达 3+ 时额外触发 TRIPLE_CLICK 并重置计数
            elif self._click_count >= 3:
                tri_data = MouseEvent(
                    x=mouse_data.x,
                    y=mouse_data.y,
                    button=button,
                    click_count=3,
                    shift=mouse_data.shift,
                    ctrl=mouse_data.ctrl,
                )
                tri_event = MouseInputEvent(EventType.MOUSE_TRIPLE_CLICK, tri_data, source=self.hwnd)
                tri_event.target = target
                self._dispatch_event(tri_event, target)
                self._click_count = 0

    def handle_mouse_tracking(self, event, current_component):
            """
            处理鼠标移入/移出追踪（由平台层/事件分发调用）

            MOUSE_ENTER / MOUSE_LEAVE 事件遵循 DOM 语义，沿公共祖先链分发：
            - 鼠标从 A 移到 B：对"旧路径中公共祖先之外的组件"（叶子优先）派发 LEAVE，
              对"新路径中公共祖先之外的组件"（根优先）派发 ENTER。
            - 因此父容器在子组件之间移动时不会产生 LEAVE/ENTER 抖动，
              只在真正进出其边界时收到事件。
            - current_component 为 None（鼠标移出窗口或悬停于空白区域）时，
              对旧路径全部组件派发 LEAVE。

            每个组件收到独立的 ENTER/LEAVE 事件（仅捕获 + 目标阶段，不冒泡，
            对齐 DOM mouseenter/mouseleave），某处调用 stop_propagation() 不影响
            其他组件的派发。

            Args:
                event: 鼠标事件对象
                current_component: 当前鼠标下的组件（None = 不在任何组件上/窗口外）

            Returns:
                bool: 如果事件被处理返回 True，否则返回 False
            """
            from ..core.events import EventType, MouseEvent

            if not hasattr(self, "_mouse_tracking"):
                self._mouse_tracking = {"last_component": None, "initialized": False}

            tracking = self._mouse_tracking

            if not tracking["initialized"]:
                # 首次追踪视为"从窗口外进入"：让已悬停的组件也能收到 ENTER
                tracking["initialized"] = True
                tracking["last_component"] = None

            # Window 自身（空白区域）视为"不在任何组件上"
            if current_component is self:
                current_component = None

            last_component = tracking["last_component"]

            if current_component is last_component:
                return True

            mouse_data = MouseEvent(x=event.mouse.x, y=event.mouse.y)

            if current_component is None:
                # 鼠标离开窗口/进入空白区域：沿旧路径逐层派发 LEAVE（叶子优先）
                for comp in reversed(self._mouse_ancestor_path(last_component)):
                    self._dispatch_mouse_enter_leave(EventType.MOUSE_LEAVE, comp, mouse_data)
            else:
                old_path = self._mouse_ancestor_path(last_component)
                new_path = self._mouse_ancestor_path(current_component)

                # 计算公共祖先前缀长度
                common_len = 0
                for a, b in zip(old_path, new_path):
                    if a is b:
                        common_len += 1
                    else:
                        break

                # LEAVE：旧路径公共祖先之外的组件，叶子优先（自内向外）
                for comp in reversed(old_path[common_len:]):
                    self._dispatch_mouse_enter_leave(EventType.MOUSE_LEAVE, comp, mouse_data)
                # ENTER：新路径公共祖先之外的组件，根优先（自外向内）
                for comp in new_path[common_len:]:
                    self._dispatch_mouse_enter_leave(EventType.MOUSE_ENTER, comp, mouse_data)

            tracking["last_component"] = current_component
            return True

    def _mouse_ancestor_path(self, component) -> List["Component"]:
            """返回从窗口根到 component 的祖先路径（不含 Window 自身，根优先）"""
            path = []
            current = component
            while current is not None and current is not self:
                path.append(current)
                current = current.parent
            path.reverse()
            return path

    def _dispatch_mouse_enter_leave(self, event_type, component, mouse_data):
            """为单个组件派发独立的 MOUSE_ENTER / MOUSE_LEAVE 事件

            仅执行捕获 + 目标阶段（bubble=False）：合成悬停事件不冒泡，
            避免子组件切换时祖先收到 LEAVE/ENTER 回声导致悬停抖动
            （对齐 DOM mouseenter/mouseleave 语义）。
            """
            from ..core.events import MouseInputEvent

            if component is None:
                return
            evt = MouseInputEvent(event_type, mouse_data, source=None)
            evt.target = component
            self._dispatch_event(evt, component, bubble=False)

    def _on_mouse_capture_changed(self, captured: bool):
            """
            FocusManager 鼠标捕获钩子：打通平台层 SetCapture/ReleaseCapture

            逻辑捕获（_mouse_capture_component）生效时同步调用平台 SetCapture，
            保证拖拽出窗口后仍能收到 MOUSE_MOVE / MOUSE_UP；释放时调用
            ReleaseCapture 恢复常规分发。
            """
            if self._platform_window is None:
                return
            try:
                if captured:
                    self._platform_window.capture_mouse()
                else:
                    self._platform_window.release_mouse_capture()
            except Exception as e:
                logger.warning("Mouse capture sync error: %s", e)

    def handle_capture_lost(self):
            """
            平台通知：鼠标捕获被系统夺走（如 Alt+Tab / 窗口失活，WM_CAPTURECHANGED）

            清理逻辑捕获状态，避免后续鼠标事件被错误路由给已结束拖拽的组件。
            """
            self.focus_manager.release_mouse_capture()

    def handle_mouse_leave(self):
            """
            处理鼠标离开窗口客户区（由平台层 WM_MOUSELEAVE 调用）

            对当前悬停路径上的全部组件派发 MOUSE_LEAVE（叶子优先），
            并重置追踪状态，使鼠标重新进入时能正常触发 ENTER。
            """
            from ..core.events import EventType, MouseEvent, MouseInputEvent

            if not hasattr(self, "_mouse_tracking") or not self._mouse_tracking["initialized"]:
                return
            tracking = self._mouse_tracking
            last_component = tracking["last_component"]
            tracking["last_component"] = None
            if last_component is None:
                return
            for comp in reversed(self._mouse_ancestor_path(last_component)):
                evt = MouseInputEvent(EventType.MOUSE_LEAVE, MouseEvent(x=-1, y=-1), source=None)
                evt.target = comp
                self._dispatch_event(evt, comp, bubble=False)
