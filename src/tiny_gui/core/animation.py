import logging

logger = logging.getLogger('tiny_gui')
"""
动画管理器 - 统一管理窗口内所有组件的动画
与渲染帧同步，支持跳帧优化
每个窗口有独立的AnimationManager实例
"""

import time
from typing import List, Callable, Optional, Any


class AnimationFrame:
    """动画帧数据"""
    def __init__(self, timestamp: float, delta_time: float):
        self.timestamp = timestamp  # 当前时间戳
        self.delta_time = delta_time  # 距离上一帧的时间（秒）


class Animatable:
    """可动画对象接口"""
    
    def on_animation_frame(self, frame: AnimationFrame):
        """
        在每一帧被调用，更新动画状态
        
        Args:
            frame: 动画帧数据
        """
        pass
    
    def is_animation_active(self) -> bool:
        """检查动画是否活跃"""
        return False


class AnimationManager:
    """
    窗口级动画管理器
    
    特性：
    - 与渲染帧同步，避免不必要的更新
    - 支持跳帧优化：如果渲染过载，累积 delta 而非丢弃
    - 统一管理窗口内所有类型的动画（Spinner、过渡动画等）
    - 自动清理已完成的动画
    - 窗口关闭时自动停止所有动画
    """
    
    def __init__(self, window=None):
        self._window = window
        self._animatables: List[Animatable] = []
        self._target_fps = 60
        self._frame_interval = 1.0 / self._target_fps
        self._last_frame_time = 0.0
        self._is_running = False
        self._timer_id = None
        self._accumulated_delta = 0.0
        self._max_delta_per_frame = 1.0 / 30  # 单帧最大 delta，防止大跳跃
    
    def set_window(self, window):
        """设置关联的窗口"""
        self._window = window
    
    def register(self, animatable: Animatable):
        """
        注册一个可动画对象（窗口未准备好时也可安全调用）
        
        Args:
            animatable: 实现了Animatable接口的对象
        """
        if animatable not in self._animatables:
            self._animatables.append(animatable)
            if self._window and hasattr(self._window, 'timer_manager'):
                self._ensure_running()
    
    def register_pending(self, animatable: Animatable):
        """
        预注册一个可动画对象（register 的别名，向后兼容）
        """
        self.register(animatable)
    
    def unregister(self, animatable: Animatable):
        """
        注销一个可动画对象
        
        Args:
            animatable: 要注销的对象
        """
        if animatable in self._animatables:
            self._animatables.remove(animatable)
            
            # 如果没有活跃的动画了，停止定时器
            if not self._animatables and self._is_running:
                self.stop()
    
    def _ensure_running(self):
        """确保动画循环正在运行"""
        if not self._is_running:
            self.start()
    
    def start(self):
        """启动动画循环"""
        if self._is_running:
            return
        
        if not self._window or not hasattr(self._window, 'timer_manager'):
            return
        
        self._is_running = True
        self._last_frame_time = time.perf_counter()
        self._accumulated_delta = 0.0
        
        timer_manager = self._window.timer_manager
        
        def on_frame():
            self._process_frame()
            
            if self._animatables and self._is_running:
                current_time = time.perf_counter()
                elapsed = current_time - self._last_frame_time
                
                if elapsed >= self._frame_interval:
                    self._timer_id = timer_manager.set_timer(on_frame, 1)
                else:
                    wait_time = max(1, int((self._frame_interval - elapsed) * 1000))
                    self._timer_id = timer_manager.set_timer(on_frame, wait_time)
            else:
                self._is_running = False
                self._timer_id = None
        
        self._timer_id = timer_manager.set_timer(on_frame, 1)
    
    def stop(self):
        """停止动画循环"""
        self._is_running = False
        
        if self._timer_id and self._window:
            self._window.timer_manager.kill_timer(self._timer_id)
            self._timer_id = None
    
    def cleanup(self):
        """清理所有动画（窗口关闭时调用）"""
        self.stop()
        self._animatables.clear()
    
    def _process_frame(self):
        """处理一帧动画"""
        anim_start = time.perf_counter()
        
        current_time = time.perf_counter()
        delta_time = current_time - self._last_frame_time
        self._last_frame_time = current_time
        
        self._accumulated_delta += delta_time
        
        render_overloaded = (
            self._window
            and hasattr(self._window, '_last_frame_render_time')
            and self._window._last_frame_render_time > self._frame_interval * 1000
        )
        
        if render_overloaded:
            if self._accumulated_delta < self._frame_interval:
                return
        else:
            if self._accumulated_delta < self._frame_interval * 0.5:
                return
        
        applied_delta = min(self._accumulated_delta, self._max_delta_per_frame)
        self._accumulated_delta = 0.0
        
        frame = AnimationFrame(
            timestamp=current_time,
            delta_time=applied_delta
        )
        
        active_animatables = [a for a in self._animatables if a.is_animation_active()]
        
        for animatable in active_animatables:
            try:
                animatable.on_animation_frame(frame)
            except Exception as e:
                logger.error("[AnimationManager] Error updating animation: %s", e)
        
        self._animatables = [a for a in self._animatables if a.is_animation_active()]
        
        anim_time = (time.perf_counter() - anim_start) * 1000
        if self._window and hasattr(self._window, 'perf_stats'):
            self._window.perf_stats.record_animation_frame(anim_time, len(active_animatables))
        
        if not self._animatables:
            self.stop()
    
    def set_target_fps(self, fps: int):
        """
        设置目标帧率
        
        Args:
            fps: 目标帧率（建议30-60）
        """
        if fps <= 0:
            raise ValueError("FPS must be positive")
        
        self._target_fps = fps
        self._frame_interval = 1.0 / fps
        self._max_delta_per_frame = 1.0 / max(fps / 2, 15)
    
    def get_active_count(self) -> int:
        """获取当前活跃的动画数量"""
        return len([a for a in self._animatables if a.is_animation_active()])
    
    def has_active_animations(self) -> bool:
        """检查是否有活跃的动画"""
        return any(a.is_animation_active() for a in self._animatables)
