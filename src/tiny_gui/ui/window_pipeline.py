"""Window 渲染管线（T4.1 拆分）

承载帧绘制主流程：分层视觉组声明、组件→视觉组脏区归因、单层/分层绘制
循环、帧循环挂起/恢复。层的表面生命周期、脏状态合并与重绘调度仍由渲染器
（平台层）统一管理；本类只按渲染器协议驱动。

``Window`` 保留 ``_on_paint`` / ``request_repaint_from`` /
``request_layout_from`` / ``_layer_dirty_reports`` 等入口（薄委托），
帧调度标志与脏标记仍存放在窗口上（组件通过 ``Window`` 读写）。
"""

import time
from typing import TYPE_CHECKING, Any, List, Optional

from ..core import Color, Rect
from ..core.logger import logger
from ..platform import BASE_LAYER
from .core import BoxConstraints, Component
from .overlay import BaseLayer, OverlayLayer

if TYPE_CHECKING:
    from .window import Window


class WindowRenderPipeline:
    """帧绘制与脏区归因（持有窗口引用；不拥有渲染器生命周期）"""

    def __init__(self, window: "Window"):
        self._window = window

    # ==================== 视觉组脏区归因 ====================

    def renderer_supports_layers(self) -> bool:
        """渲染器是否支持分层合成（可选能力，默认 False）"""
        return bool(getattr(self._window.renderer, "supports_layers", False))

    def layer_dirty_reports(self, component: Component) -> List[tuple]:
        """归因组件所属视觉组并给出保守脏区提示

        归因规则（O1.5）：
        - 组件归属距其**根宿主**最近的命名层 ``OverlayLayer``（一个层一个视觉组）；
          嵌套宿主的层不是独立视觉组（随外层 base 一起绘制）→ 继续上溯归因到
          ``BASE_LAYER``；
        - 层已无活动条目（release 保留的隐藏实例）时该层不在本帧视觉组集合中，
          返回空列表（无组可标脏）
        - 没有浮层祖先 → BASE_LAYER（内容区统一绘制）
        - ``Window`` 自身 → BASE_LAYER

        脏区 = 组件在所属层表面内的绘制范围（组件到层根的 offset 链 +
        ``paint_bounds()``，逻辑像素）。**仅为提示**：合并、裁剪、部分更新
        （表面 updateRect）与整组退化判定全部由渲染器统一处理。以下情况
        无法可靠计算，提示为 None（整组）：
        - 路径上存在绘制期变换（``_allows_subtree_culling=False``，如 Transform）
        - 绘制范围为空（尚未布局等）

        契约：提示范围必须是**保守**的——重绘方的绘制必须覆盖本次变化影响
        的全部区域；无法保证时由容器层回退整组。
        """
        window = self._window
        manager = window.overlay_manager
        root_layers = set(manager.layers)
        token: Any = BASE_LAYER
        rect: Optional[Rect] = None
        reliable = True
        origin_x = 0.0
        origin_y = 0.0
        node: Optional[Component] = component
        while node is not None and node is not window:
            if not getattr(node, "_allows_subtree_culling", True):
                reliable = False
            # 层绘制链：token.paint 平移 token.offset，其后逐级累加子组件 offset
            origin_x += node.offset_x
            origin_y += node.offset_y
            if isinstance(node, OverlayLayer) and node in root_layers:
                token = node
                break
            if isinstance(node, BaseLayer):
                token = BASE_LAYER
                break
            node = node.parent

        if isinstance(token, OverlayLayer) and not manager.is_layer_active(token):
            return []

        if reliable:
            try:
                bx, by, bw, bh = component.paint_bounds()
            except Exception:
                bw = bh = 0.0
            if bw > 0 and bh > 0:
                rect = Rect(origin_x + bx, origin_y + by, bw, bh)
        return [(token, rect)]

    # ==================== 失效入口 ====================

    def request_repaint_from(self, component: Component) -> None:
        """组件级重绘请求入口（Component.request_repaint 的统一落点）

        分层渲染器启用时，先把脏标记归因到组件所属视觉组并上报渲染器，
        再触发窗口异步重绘；单层渲染器仅做后者（与原行为完全一致）。

        绘制周期内调用（_painting=True）时挂起到 _pending_repaint，
        避免重复 invalidate 导致紧循环（WM_PAINT 不断产生）；
        脏标记已上报渲染器，由 finally 补帧机制接力绘制。
        """
        window = self._window
        if self.renderer_supports_layers():
            renderer = window.renderer
            hwnd = window.hwnd
            for token, rect in self.layer_dirty_reports(component):
                renderer.mark_layer_dirty(hwnd, token, rect)
        if window._painting:
            window._pending_repaint = True
            return
        # 仅请求重绘，不设置 _needs_layout，避免不必要的布局计算
        window.invalidate()

    def request_layout_from(self, component: Component) -> None:
        """组件级重布局请求入口（Component.request_layout 的统一落点）

        语义与 request_repaint_from 相同，额外标记整窗布局脏（_needs_layout），
        布局帧由帧首全量重绘所有视觉组承载（布局可能移动任意组的内容），
        因此脏区提示为整组（None）。
        """
        window = self._window
        if self.renderer_supports_layers():
            renderer = window.renderer
            hwnd = window.hwnd
            for token, _rect in self.layer_dirty_reports(component):
                renderer.mark_layer_dirty(hwnd, token, None)
        if window._painting:
            window._pending_repaint = True
            window._pending_needs_layout = True
            return
        window._needs_layout = True
        window.invalidate()

    # ==================== 帧循环挂起/恢复 ====================

    def suspend_frame_loop(self) -> None:
        """挂起帧循环（最小化时调用）：停止动画帧定时器，不再调度新帧

        动画状态保留在 AnimationManager 中；恢复（``resume_frame_loop``）时
        若仍有活跃动画，帧循环重新调度。
        """
        window = self._window
        window._animations_paused = True
        window._frame_scheduled = False
        if window._platform_window is not None:
            window._platform_window.stop_animation_timer()

    def resume_frame_loop(self) -> None:
        """恢复帧循环（最小化恢复/最大化时调用）：有活跃动画且无在途帧时重新调度"""
        window = self._window
        was_paused = window._animations_paused
        window._animations_paused = False
        if not was_paused:
            return
        if (
            window._platform_window is not None
            and window.animation_manager.has_active_animations()
            and not window._frame_scheduled
        ):
            window._frame_scheduled = True
            window._platform_window.schedule_repaint()

    # ==================== 帧绘制 ====================

    def on_paint(self, hwnd) -> None:
        """绘制事件 - Flutter 风格帧调度 + 布局系统

        帧阶段（参考 Flutter SchedulerBinding）：
        1. TRANSIENT  — 动画 ticker 更新（pre-frame）
        2. PERSISTENT — 布局 + 绘制（build/layout/paint）
        3. POST_FRAME — 帧后回调（测量、清理）

        性能说明：time.perf_counter 与 timings/render_times 收集仅在
        _enable_perf_stats=True 时进行，避免每帧 8+ 次 perf_counter 调用
        和字典操作的热点开销。
        """
        window = self._window
        if window._painting:
            return
        window._painting = True

        enable_perf = window._enable_perf_stats
        frame_start = time.perf_counter() if enable_perf else 0.0
        timings: dict = {} if enable_perf else None  # type: ignore[assignment]
        render_times: dict = {} if enable_perf else None  # type: ignore[assignment]
        render_count = 0

        try:
            # ── TRANSIENT 阶段：动画 ticker 更新 ──────────────
            # 注意：这里的 perf_counter 用于动画 delta 计算，不能用 perf_stats 开关门控
            now = time.perf_counter()
            last = window.animation_manager._last_frame_time
            delta = now - last if last > 0 else 0.016
            window.animation_manager._last_frame_time = now

            # TRANSIENT 阶段：执行 transient 回调。
            # AnimationManager 已注册为 transient callback（对齐 Flutter TickerProvider），
            # 其 _process_frame 由 handle_begin_frame → _on_transient_tick 间接调用，
            # 不再在此直接调用 animation_manager._process_frame。
            window.scheduler.handle_begin_frame(delta)
            has_active_animations = (
                hasattr(window, "animation_manager")
                and window.animation_manager.has_active_animations()
            )

            # ── PERSISTENT 阶段：布局 + 绘制 ──────────────────
            window.scheduler.set_persistent_phase()

            # ✅ DPI/主题/缩放变化：清理文本测量缓存（下一帧布局基于新尺寸重测）
            if window._force_remeasure:
                window._force_remeasure = False
                window._clear_measure_caches()

            if enable_perf:
                t0 = time.perf_counter()
            client_rect = window.renderer.get_client_rect(hwnd)
            dpi_scale = window._platform_window.get_dpi_scale() if window._platform_window is not None else 1.0
            current_scale = window._scale_factor
            total_scale = dpi_scale * current_scale

            logical_width = int(client_rect.width / total_scale)
            logical_height = int(client_rect.height / total_scale)

            size_changed = window.width != logical_width or window.height != logical_height
            old_width, old_height = window.width, window.height

            if size_changed:
                window._skip_window_resize = True
                window.width = logical_width
                window.height = logical_height
                window._skip_window_resize = False

                # ✅ 窗口尺寸变化，需要重新布局
                window._needs_layout = True

                # ✅ 通知组件层窗口尺寸变化
                window._notify_resize(int(old_width), int(old_height), int(logical_width), int(logical_height))

            if enable_perf:
                timings["get_window_size"] = (time.perf_counter() - t0) * 1000
                t0 = time.perf_counter()
            if self.renderer_supports_layers():
                # ✅ 分层渲染：仅重绘脏层，干净层保留表面内容由合成器复用
                render_count = self.paint_layers(hwnd, enable_perf, timings, render_times)
            else:
                # 单层渲染：整窗绘制到单一渲染目标（原行为）
                render_count = self.paint_single_layer(hwnd, enable_perf, timings, render_times)

            if has_active_animations and not window._animations_paused:
                if not window._frame_scheduled:
                    window._frame_scheduled = True
                    if window._platform_window is not None:
                        window._platform_window.schedule_repaint()
            else:
                window._frame_scheduled = False
                if window._platform_window is not None:
                    window._platform_window.stop_animation_timer()

            if enable_perf:
                frame_total = (time.perf_counter() - frame_start) * 1000
                timings["total"] = frame_total

                perf_stats = getattr(window, "perf_stats", None)
                if perf_stats is not None:
                    perf_stats.record_render_frame(
                        frame_total, timings, render_times if render_count > 0 else None
                    )
                    perf_stats.print_frame_report(timings, render_times if render_count > 0 else None)

            # ── POST_FRAME 阶段：帧后回调 ────────────────────
            window.scheduler.handle_end_frame()
        finally:
            window._painting = False
            window._paint_clip_size = None
            if window._pending_needs_layout:
                window._needs_layout = True
                window._pending_needs_layout = False
            if window._pending_repaint:
                window._pending_repaint = False
                # 动画帧循环中（_frame_scheduled=True）：下一帧已由 schedule_repaint 的
                # WM_TIMER 排定，此处再立即 invalidate 会形成"渲染完立即下一帧"的
                # 双通道自激循环——帧间隔坍缩为渲染耗时，导致 CPU 100% 与界面卡顿。
                # 动画结束帧（stop_animation_timer 后 _frame_scheduled=False）与
                # 非动画场景照常 invalidate，保证终值/交互变更能渲染。
                if not window._frame_scheduled and window._platform_window is not None:
                    window._platform_window.invalidate_rect()

    def paint_single_layer(self, hwnd, enable_perf: bool, timings, render_times) -> int:
        """单层渲染路径（renderer.supports_layers=False）

        内容区（BaseLayer）+ 全部浮层层按栈序绘制到单一渲染目标，整窗重绘。
        返回绘制的一级组件数量（perf 统计用）。
        """
        window = self._window
        render_count = 0
        if enable_perf:
            t0 = time.perf_counter()
        context = window.renderer.begin_paint(hwnd)
        if enable_perf:
            timings["begin_paint"] = (time.perf_counter() - t0) * 1000

        try:
            if enable_perf:
                t0 = time.perf_counter()
            # 背景色：使用缓存的 Color 对象，避免每帧 from_hex + from_rgb 构造
            context.clear(window._get_bg_color())
            if enable_perf:
                timings["clear_background"] = (time.perf_counter() - t0) * 1000

            # ✅ 仅在布局脏标记为 True 时执行布局计算
            # request_layout() 会设置 _needs_layout=True
            # request_repaint() 仅触发重绘，不设置此标记
            if window._needs_layout:
                if enable_perf:
                    t0 = time.perf_counter()
                window_constraints = BoxConstraints.tight(window.width, window.height)
                window.layout(window_constraints)
                window._needs_layout = False
                if enable_perf:
                    timings["layout"] = (time.perf_counter() - t0) * 1000

                # 布局后强制遍历整棵树，确保深层子组件的绝对坐标同步更新。
                # 布局过程中 set_bounds_internal 的 dirty 标记无法覆盖所有情况
                # （例如子组件 offset 未变但父组件位置变化），必须强制遍历。
                window.update_absolute_position(force=True)
            elif enable_perf:
                timings["layout"] = 0.0

            if enable_perf:
                t0 = time.perf_counter()
            # 视口剔除：声明窗口可见区（逻辑像素），paint 中跳过完全在区外的组件
            window._paint_clip_size = (window.width, window.height)

            # OverlayManager 自己按「BaseLayer → 浮层栈序」绘制
            for child in window._children:
                if not child.visible:
                    continue
                if enable_perf:
                    comp_type = type(child).__name__
                    comp_start = time.perf_counter()
                child.paint(context)
                if enable_perf:
                    comp_time = (time.perf_counter() - comp_start) * 1000
                    if comp_type not in render_times:
                        render_times[comp_type] = {"count": 0, "total": 0.0}
                    render_times[comp_type]["count"] += 1
                    render_times[comp_type]["total"] += comp_time

                render_count += 1

            if enable_perf:
                timings["render_components"] = (time.perf_counter() - t0) * 1000
                timings["render_count"] = render_count
        except Exception as e:
            logger.error("Render exception: %s", e, exc_info=True)
            try:
                context.clear(window._get_bg_color())
            except Exception:
                logger.error("[Window] 渲染异常后恢复背景失败", exc_info=True)
        finally:
            if enable_perf:
                t0 = time.perf_counter()
            window.renderer.end_paint(hwnd, context)
            if enable_perf:
                timings["end_paint"] = (time.perf_counter() - t0) * 1000
        return render_count

    def paint_layers(self, hwnd, enable_perf: bool, timings, render_times) -> int:
        """分层渲染路径（renderer.supports_layers=True 时启用）

        窗口层职责：布局（整窗语义）、视觉组列表声明（自底向上）、逐组绘制
        循环、清屏色选择。视觉组的表面生命周期 / 脏状态 / 重绘调度全部由
        渲染器（平台层）内部管理——本方法只按渲染器的 should_paint 判定
        跳过干净组。返回实际绘制的组件数量（perf 统计用）。
        """
        window = self._window
        renderer = window.renderer

        # ✅ 布局与单层路径同语义：request_layout() 设置 _needs_layout
        layout_ran = False
        if window._needs_layout:
            if enable_perf:
                t0 = time.perf_counter()
            window_constraints = BoxConstraints.tight(window.width, window.height)
            window.layout(window_constraints)
            window._needs_layout = False
            if enable_perf:
                timings["layout"] = (time.perf_counter() - t0) * 1000

            # 布局后强制遍历整棵树，确保深层子组件的绝对坐标同步更新。
            # 计时口径与单层路径一致：遍历不计入 layout stage（否则
            # 全量绝对坐标遍历会污染布局统计，树越大偏差越大）。
            window.update_absolute_position(force=True)
            layout_ran = True
        elif enable_perf:
            timings["layout"] = 0.0

        # 布局可能移动任意视觉组的内容 → 全量重绘（由渲染器统一标记）
        if layout_ran:
            renderer.mark_all_layers_dirty(hwnd)

        # BASE_LAYER + 栈内每个条目一层（自底向上）；出栈保留的隐藏层不声明，
        # 其表面由渲染器回收（再次 push 时重建）
        visual_layers = window.overlay_manager.visual_layers()

        # 声明本帧视觉组：渲染器内部 diff 组集合/顺序并快照脏状态
        renderer.begin_layered_frame(hwnd, [token for token, _layer in visual_layers])

        # 视口剔除：声明窗口可见区（逻辑像素），paint 中跳过完全在区外的组件
        window._paint_clip_size = (window.width, window.height)
        bg_color = window._get_bg_color()
        painted = 0
        if enable_perf:
            t0 = time.perf_counter()
            timings["begin_paint"] = 0.0
            timings["clear_background"] = 0.0

        # base 组：窗口背景色
        base_layer = visual_layers[0][1]
        painted += self._paint_one_layer(
            hwnd, BASE_LAYER, [base_layer], bg_color, enable_perf, render_times
        )
        for token, layer in visual_layers[1:]:
            # 不可见浮层默认跳过（表面保留复用）；但渲染器判定该组仍有待重绘时
            # 必须绘制一次——淡出完成帧的 listener 标脏时 visible 已转为 False，
            # 该帧正是清空表面的收尾帧，跳过会在合成结果中残留半透明的"幽灵"。
            if not layer.visible and not renderer.should_paint_layer(hwnd, token):
                continue
            # 浮层表面：透明底（alpha 合成依赖预乘透明，渲染器负责格式匹配）
            painted += self._paint_one_layer(
                hwnd, token, [layer], Color(0, 0, 0, 0), enable_perf, render_times
            )

        if enable_perf:
            timings["render_components"] = (time.perf_counter() - t0) * 1000
            timings["render_count"] = painted
            t0 = time.perf_counter()
        try:
            renderer.end_layered_frame(hwnd)
        finally:
            if enable_perf:
                timings["end_paint"] = (time.perf_counter() - t0) * 1000
        return painted

    def _paint_one_layer(
        self, hwnd, layer_token, children, clear_color, enable_perf, render_times
    ) -> int:
        """绘制单个视觉组（渲染器判定为干净时跳过）。

        异常隔离在本组内：单组失败不影响其他组；end_paint_layer 兜底回收。
        返回该组绘制的组件数量。
        """
        renderer = self._window.renderer
        if not renderer.should_paint_layer(hwnd, layer_token):
            return 0

        painted = 0
        context = None
        try:
            context = renderer.begin_paint_layer(hwnd, layer_token)
            context.clear(clear_color)
            for child in children:
                if enable_perf:
                    comp_type = type(child).__name__
                    comp_start = time.perf_counter()
                child.paint(context)
                if enable_perf:
                    comp_time = (time.perf_counter() - comp_start) * 1000
                    if comp_type not in render_times:
                        render_times[comp_type] = {"count": 0, "total": 0.0}
                    render_times[comp_type]["count"] += 1
                    render_times[comp_type]["total"] += comp_time
                painted += 1
        except Exception as e:
            logger.error("Render exception (layer %s): %s", layer_token, e, exc_info=True)
            if context is not None:
                try:
                    context.clear(clear_color)
                except Exception:
                    logger.error("[Window] 渲染异常后恢复层背景失败", exc_info=True)
        finally:
            if context is not None:
                try:
                    renderer.end_paint_layer(hwnd, layer_token, context)
                except Exception as e:
                    logger.error(
                        "[Window] end_paint_layer failed (layer %s): %s", layer_token, e, exc_info=True
                    )
        return painted


__all__ = ["WindowRenderPipeline"]
