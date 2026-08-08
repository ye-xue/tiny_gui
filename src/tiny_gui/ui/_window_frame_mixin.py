"""Window 帧循环 mixin（阶段3.1 拆分）。

layout / 重绘调度 / 定时器分发 / 背景色缓存。
"""

import time
from typing import Tuple

from ..core import Color
from ..core.logger import logger
from ..theme import DesignTokens
from .core import BoxConstraints


class _WindowFrameMixin:
    """帧循环：要求宿主提供 scheduler / animation_manager / perf_stats 等状态。"""

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
            """
            Window 布局方法

            Window 作为根组件，其尺寸由操作系统决定（窗口大小）。
            这个方法主要用于：
            1. 确保 Window 的尺寸符合约束
            2. 为子组件创建约束并布局它们
            3. 返回 Window 的实际尺寸

            注意：
            - Window 的 width/height 通常由窗口管理器设置
            - 在实际渲染时，_on_paint() 会直接调用子组件的 layout()
            - 这个方法提供了一个标准的布局入口，符合 Flutter 风格
            """
            # Window 的尺寸通常已经由窗口管理器设置
            # 这里只需要确保它符合约束
            self.width = min(self.width, constraints.max_width)
            self.height = min(self.height, constraints.max_height)

            # 如果有子组件，为它们创建约束并布局
            if self._children:
                # 为子组件创建约束（使用 Window 的完整尺寸）
                child_constraints = BoxConstraints(min_width=0, max_width=self.width, min_height=0, max_height=self.height)

                # 布局所有直接子组件
                for child in self._children:
                    if child.visible:
                        # 递归布局：constraints go down, sizes go up
                        child_w, child_h = child.layout(child_constraints)
                        # 设置子组件位置为 (0, 0)
                        child.set_bounds_internal(0, 0, child_w, child_h)

            return (self.width, self.height)

    def _notify_resize(self, old_width: int, old_height: int, new_width: int, new_height: int):
            """通知组件层窗口尺寸变化

            当窗口尺寸发生变化时：
            1. 调用 Window 自身的 on_resize 回调
            2. 递归通知所有子组件（调用 on_window_resize 钩子）
            3. 更新 MediaQueryData（如果已初始化）
            """
            # 1. 调用 Window 级别的 on_resize 回调
            if self.on_resize:
                try:
                    self.on_resize(new_width, new_height, old_width, old_height)
                except Exception as e:
                    logger.error("[Window] on_resize callback error: %s", e)

            # 2. 递归通知所有子组件
            def _notify_component(comp):
                if hasattr(comp, "on_window_resize") and callable(comp.on_window_resize):
                    try:
                        comp.on_window_resize(new_width, new_height, old_width, old_height)
                    except Exception as e:
                        logger.error("[Window] on_window_resize error in %s: %s", type(comp).__name__, e)
                for child in getattr(comp, "all_children", comp._children):
                    _notify_component(child)

            for child in self._children:
                _notify_component(child)

            # 3. 更新 MediaQueryData
            if hasattr(self, "_media_query_data") and self._media_query_data is not None:
                self._media_query_data.update(new_width, new_height)

    def _get_bg_color(self) -> Color:
            """获取背景色 Color 对象（按 Color 相等性缓存，主题切换时自动失效）"""
            # ✅ DesignTokens.colors.bg_white 已是 Color 实例，无需 Color.from_hex 转换
            bg_color = DesignTokens.colors.bg_white
            if self._cached_bg_color_source != bg_color:
                self._cached_bg_color_source = bg_color
                self._cached_bg_color = bg_color
            return self._cached_bg_color

    def _on_paint(self, hwnd):
            """
            绘制事件 - Flutter 风格帧调度 + 布局系统

            帧阶段（参考 Flutter SchedulerBinding）：
            1. TRANSIENT  — 动画 ticker 更新（pre-frame）
            2. PERSISTENT — 布局 + 绘制（build/layout/paint）
            3. POST_FRAME — 帧后回调（测量、清理）

            性能说明：time.perf_counter 与 timings/render_times 收集仅在
            _enable_perf_stats=True 时进行，避免每帧 8+ 次 perf_counter 调用
            和字典操作的热点开销。
            """

            if getattr(self, "_painting", False):
                return
            self._painting = True

            enable_perf = self._enable_perf_stats
            frame_start = time.perf_counter() if enable_perf else 0.0
            timings: dict = {} if enable_perf else None
            render_times: dict = {} if enable_perf else None
            render_count = 0

            try:
                # ── TRANSIENT 阶段：动画 ticker 更新 ──────────────
                # 注意：这里的 perf_counter 用于动画 delta 计算，不能用 perf_stats 开关门控
                now = time.perf_counter()
                last = self.animation_manager._last_frame_time
                delta = now - last if last > 0 else 0.016
                self.animation_manager._last_frame_time = now

                # TRANSIENT 阶段：执行 transient 回调。
                # AnimationManager 已注册为 transient callback（对齐 Flutter TickerProvider），
                # 其 _process_frame 由 handle_begin_frame → _on_transient_tick 间接调用，
                # 不再在此直接调用 animation_manager._process_frame。
                self.scheduler.handle_begin_frame(delta)
                has_active_animations = (
                    hasattr(self, "animation_manager")
                    and self.animation_manager.has_active_animations()
                )

                # ── PERSISTENT 阶段：布局 + 绘制 ──────────────────
                self.scheduler.set_persistent_phase()

                if enable_perf:
                    t0 = time.perf_counter()
                client_rect = self.renderer.get_client_rect(hwnd)
                dpi_scale = self._platform_window.get_dpi_scale() if self._platform_window is not None else 1.0
                current_scale = getattr(self, "_scale_factor", 1.0)
                total_scale = dpi_scale * current_scale

                logical_width = int(client_rect.width / total_scale)
                logical_height = int(client_rect.height / total_scale)

                size_changed = self.width != logical_width or self.height != logical_height
                old_width, old_height = self.width, self.height

                if size_changed:
                    self._skip_window_resize = True
                    self.width = logical_width
                    self.height = logical_height
                    self._skip_window_resize = False

                    # ✅ 窗口尺寸变化，需要重新布局
                    self._needs_layout = True

                    # ✅ 通知组件层窗口尺寸变化
                    self._notify_resize(old_width, old_height, logical_width, logical_height)

                if enable_perf:
                    timings["get_window_size"] = (time.perf_counter() - t0) * 1000
                    t0 = time.perf_counter()
                context = self.renderer.begin_paint(hwnd)
                if enable_perf:
                    timings["begin_paint"] = (time.perf_counter() - t0) * 1000

                try:
                    if enable_perf:
                        t0 = time.perf_counter()
                    # 背景色：使用缓存的 Color 对象，避免每帧 from_hex + from_rgb 构造
                    context.clear(self._get_bg_color())
                    if enable_perf:
                        timings["clear_background"] = (time.perf_counter() - t0) * 1000

                    # ✅ 仅在布局脏标记为 True 时执行布局计算
                    # request_layout() 会设置 _needs_layout=True
                    # request_repaint() 仅触发重绘，不设置此标记
                    if self._needs_layout:
                        if enable_perf:
                            t0 = time.perf_counter()
                        window_constraints = BoxConstraints.tight(self.width, self.height)
                        self.layout(window_constraints)
                        self._needs_layout = False
                        if enable_perf:
                            timings["layout"] = (time.perf_counter() - t0) * 1000

                        # 布局后强制遍历整棵树，确保深层子组件的绝对坐标同步更新。
                        # 布局过程中 set_bounds_internal 的 dirty 标记无法覆盖所有情况
                        # （例如子组件 offset 未变但父组件位置变化），必须强制遍历。
                        self.update_absolute_position(force=True)
                    elif enable_perf:
                        timings["layout"] = 0.0

                    if enable_perf:
                        t0 = time.perf_counter()
                    # Flutter Overlay 风格：渲染顺序 = 普通子组件 + OverlayStack 栈顺序
                    overlay_components = set(self.overlay_stack.get_render_list())
                    unregistered_children = [
                        child for child in self._children if child.visible and child not in overlay_components
                    ]
                    overlay_render_list = self.overlay_stack.get_render_list()
                    render_list = unregistered_children + overlay_render_list

                    for child in render_list:
                        if child.visible:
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
                        total_render_time = (time.perf_counter() - t0) * 1000
                        timings["render_components"] = total_render_time
                        timings["render_count"] = render_count
                except Exception as e:
                    logger.error("Render exception: %s", e, exc_info=True)
                    try:
                        context.clear(self._get_bg_color())
                    except Exception:
                        logger.error("[Window] 渲染异常后恢复背景失败", exc_info=True)
                finally:
                    if enable_perf:
                        t0 = time.perf_counter()
                    self.renderer.end_paint(hwnd, context)
                    if enable_perf:
                        timings["end_paint"] = (time.perf_counter() - t0) * 1000

                if has_active_animations:
                    if not self._frame_scheduled:
                        self._frame_scheduled = True
                        if self._platform_window is not None:
                            self._platform_window.schedule_repaint()
                else:
                    self._frame_scheduled = False
                    if self._platform_window is not None:
                        self._platform_window.stop_animation_timer()

                if enable_perf:
                    frame_total = (time.perf_counter() - frame_start) * 1000
                    timings["total"] = frame_total
                    self._last_frame_render_time = frame_total

                    if hasattr(self, "perf_stats"):
                        self.perf_stats.record_render_frame(
                            frame_total, timings, render_times if render_count > 0 else None
                        )
                        self.perf_stats.print_frame_report(timings, render_times if render_count > 0 else None)

                # ── POST_FRAME 阶段：帧后回调 ────────────────────
                self.scheduler.handle_end_frame()
            finally:
                self._painting = False
                if self._pending_needs_layout:
                    self._needs_layout = True
                    self._pending_needs_layout = False
                if self._pending_repaint:
                    self._pending_repaint = False
                    if self._platform_window is not None:
                        self._platform_window.invalidate_rect()

    def _on_timer(self, timer_id: int):
            """✅ 定时器事件处理 - 转发给组件自己处理"""

            # 递归查找并通知有定时器的组件
            def notify_components(comp):
                # 调用组件的 on_timer 方法
                if hasattr(comp, "on_timer"):
                    comp.on_timer(timer_id)

                # 递归处理子组件
                for c in getattr(comp, "children", []):
                    notify_components(c)
                for c in getattr(comp, "children_list", []):
                    notify_components(c)

            for child in self._children:
                if child.visible:
                    notify_components(child)
