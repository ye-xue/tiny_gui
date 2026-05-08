"""
性能统计工具 - 收集和分析各阶段的性能数据
"""

import time
from typing import Dict, List, Optional
from collections import defaultdict


class PerfStats:
    """性能统计数据收集器"""
    
    def __init__(self, print_interval: int = 20):
        # 渲染统计
        self.render_stats = {
            'frame_count': 0,
            'total_time': 0.0,
            'min_time': float('inf'),
            'max_time': 0.0,
            'stages': defaultdict(lambda: {'total': 0.0, 'count': 0, 'min': float('inf'), 'max': 0.0})
        }
        
        # 布局统计
        self.layout_stats = {
            'layout_count': 0,
            'total_time': 0.0,
            'min_time': float('inf'),
            'max_time': 0.0,
            'components_layouted': 0
        }
        
        # 事件处理统计
        self.event_stats = {
            'event_count': 0,
            'total_time': 0.0,
            'by_type': defaultdict(lambda: {'count': 0, 'total_time': 0.0})
        }
        
        # 动画统计
        self.animation_stats = {
            'frame_count': 0,
            'total_time': 0.0,
            'active_animations': 0
        }
        
        # 组件渲染统计（按类型）
        self._component_stats = defaultdict(lambda: {'count': 0, 'total': 0.0})
        
        # 帧统计输出控制
        self._print_interval = print_interval
        self._frame_count = 0
    
    def record_render_frame(self, frame_time: float, stages: Dict[str, float],
                            component_times: Optional[Dict[str, Dict]] = None):
        """记录一帧渲染数据"""
        self.render_stats['frame_count'] += 1
        self.render_stats['total_time'] += frame_time
        self.render_stats['min_time'] = min(self.render_stats['min_time'], frame_time)
        self.render_stats['max_time'] = max(self.render_stats['max_time'], frame_time)
        
        for stage_name, stage_time in stages.items():
            stage = self.render_stats['stages'][stage_name]
            stage['total'] += stage_time
            stage['count'] += 1
            stage['min'] = min(stage['min'], stage_time)
            stage['max'] = max(stage['max'], stage_time)
        
        if component_times:
            for comp_type, stats in component_times.items():
                s = self._component_stats[comp_type]
                s['count'] += stats['count']
                s['total'] += stats['total']
    
    def record_layout(self, layout_time: float, component_count: int = 1):
        """记录布局计算数据"""
        self.layout_stats['layout_count'] += 1
        self.layout_stats['total_time'] += layout_time
        self.layout_stats['min_time'] = min(self.layout_stats['min_time'], layout_time)
        self.layout_stats['max_time'] = max(self.layout_stats['max_time'], layout_time)
        self.layout_stats['components_layouted'] += component_count
    
    def record_event(self, event_type: str, handle_time: float):
        """记录事件处理数据"""
        self.event_stats['event_count'] += 1
        self.event_stats['total_time'] += handle_time
        
        event_type_stats = self.event_stats['by_type'][event_type]
        event_type_stats['count'] += 1
        event_type_stats['total_time'] += handle_time
    
    def record_animation_frame(self, frame_time: float, active_count: int):
        """记录动画更新数据"""
        self.animation_stats['frame_count'] += 1
        self.animation_stats['total_time'] += frame_time
        self.animation_stats['active_animations'] = active_count

    def print_frame_report(self, timings: Dict[str, float],
                           component_times: Optional[Dict[str, Dict]] = None):
        """打印当前帧的性能报告（按 print_interval 频率输出，防止刷屏）

        Args:
            timings: 当前帧各阶段耗时
            component_times: 各组件类型的渲染统计
        """
        self._frame_count += 1
        if self._frame_count % self._print_interval != 0:
            return

        render_count = timings.get('render_count', 0)
        print(f"\n{'='*60}")
        print(f"📊 渲染性能分析 (Frame #{self._frame_count})")
        print(f"{'='*60}")
        print(f"  获取窗口尺寸:       {timings.get('get_window_size', 0):7.2f}ms")
        print(f"  开始绘制:           {timings.get('begin_paint', 0):7.2f}ms")
        print(f"  清空背景:           {timings.get('clear_background', 0):7.2f}ms")
        print(f"  布局计算:           {timings.get('layout', 0):7.2f}ms")
        print(f"  渲染组件({render_count:3d}个):    {timings.get('render_components', 0):7.2f}ms")
        print(f"  结束绘制:           {timings.get('end_paint', 0):7.2f}ms")
        print(f"  {'─'*50}")
        print(f"  总耗时:             {timings.get('total', 0):7.2f}ms")
        print(f"  理论FPS:            {1000/max(timings.get('total', 1), 0.01):7.1f}")
        print(f"{'='*60}")

        if component_times:
            print(f"\n  📦 组件渲染详情 ({render_count}个组件):")
            for comp_type, stats in sorted(component_times.items(), key=lambda x: x[1]['total'], reverse=True):
                avg = stats['total'] / stats['count'] if stats['count'] > 0 else 0
                print(f"    {comp_type:20s}: count={stats['count']:3d}, "
                      f"total={stats['total']:7.2f}ms, avg={avg:6.2f}ms")

    def get_render_summary(self) -> Dict:
        """获取渲染性能摘要"""
        if self.render_stats['frame_count'] == 0:
            return {}
        
        avg_time = self.render_stats['total_time'] / self.render_stats['frame_count']
        fps = 1000.0 / avg_time if avg_time > 0 else 0
        
        return {
            'frames': self.render_stats['frame_count'],
            'avg_frame_time': avg_time,
            'min_frame_time': self.render_stats['min_time'],
            'max_frame_time': self.render_stats['max_time'],
            'fps': fps,
            'stages': {
                name: {
                    'avg': stats['total'] / stats['count'] if stats['count'] > 0 else 0,
                    'min': stats['min'],
                    'max': stats['max'],
                    'total': stats['total']
                }
                for name, stats in self.render_stats['stages'].items()
            }
        }
    
    def get_layout_summary(self) -> Dict:
        """获取布局性能摘要"""
        if self.layout_stats['layout_count'] == 0:
            return {}
        
        avg_time = self.layout_stats['total_time'] / self.layout_stats['layout_count']
        
        return {
            'layout_count': self.layout_stats['layout_count'],
            'avg_layout_time': avg_time,
            'min_layout_time': self.layout_stats['min_time'],
            'max_layout_time': self.layout_stats['max_time'],
            'total_layout_time': self.layout_stats['total_time'],
            'components_layouted': self.layout_stats['components_layouted']
        }
    
    def get_event_summary(self) -> Dict:
        """获取事件处理性能摘要"""
        if self.event_stats['event_count'] == 0:
            return {}
        
        avg_time = self.event_stats['total_time'] / self.event_stats['event_count']
        
        return {
            'event_count': self.event_stats['event_count'],
            'avg_event_time': avg_time,
            'total_event_time': self.event_stats['total_time'],
            'by_type': {
                event_type: {
                    'count': stats['count'],
                    'avg_time': stats['total_time'] / stats['count'] if stats['count'] > 0 else 0,
                    'total_time': stats['total_time']
                }
                for event_type, stats in self.event_stats['by_type'].items()
            }
        }
    
    def get_animation_summary(self) -> Dict:
        """获取动画性能摘要"""
        if self.animation_stats['frame_count'] == 0:
            return {}
        
        avg_time = self.animation_stats['total_time'] / self.animation_stats['frame_count']
        
        return {
            'animation_frames': self.animation_stats['frame_count'],
            'avg_update_time': avg_time,
            'total_animation_time': self.animation_stats['total_time'],
            'current_active': self.animation_stats['active_animations']
        }
    
    def print_full_report(self):
        """打印完整的性能报告"""
        print("\n" + "=" * 70)
        print("📊 完整性能分析报告")
        print("=" * 70)
        
        # 渲染性能
        render_summary = self.get_render_summary()
        if render_summary:
            print(f"\n🎨 渲染性能:")
            print(f"  总帧数:              {render_summary['frames']:8d}")
            print(f"  平均帧时间:          {render_summary['avg_frame_time']:7.2f}ms")
            print(f"  最小帧时间:          {render_summary['min_frame_time']:7.2f}ms")
            print(f"  最大帧时间:          {render_summary['max_frame_time']:7.2f}ms")
            print(f"  平均FPS:             {render_summary['fps']:7.1f}")
            
            if render_summary.get('stages'):
                print(f"\n  各阶段耗时:")
                for stage_name, stage_stats in render_summary['stages'].items():
                    print(f"    {stage_name:20s}: avg={stage_stats['avg']:6.2f}ms, "
                          f"min={stage_stats['min']:6.2f}ms, max={stage_stats['max']:6.2f}ms")
            
            if self._component_stats:
                print(f"\n  组件渲染累计:")
                for comp_type, stats in sorted(self._component_stats.items(),
                                               key=lambda x: x[1]['total'], reverse=True):
                    avg = stats['total'] / stats['count'] if stats['count'] > 0 else 0
                    print(f"    {comp_type:20s}: count={stats['count']:5d}, "
                          f"total={stats['total']:8.2f}ms, avg={avg:6.2f}ms")
        
        # 布局性能
        layout_summary = self.get_layout_summary()
        if layout_summary:
            print(f"\n📐 布局性能:")
            print(f"  布局次数:            {layout_summary['layout_count']:8d}")
            print(f"  平均布局时间:        {layout_summary['avg_layout_time']:7.2f}ms")
            print(f"  最小布局时间:        {layout_summary['min_layout_time']:7.2f}ms")
            print(f"  最大布局时间:        {layout_summary['max_layout_time']:7.2f}ms")
            print(f"  总布局时间:          {layout_summary['total_layout_time']:7.2f}ms")
            print(f"  布局组件数:          {layout_summary['components_layouted']:8d}")
        
        # 事件处理性能
        event_summary = self.get_event_summary()
        if event_summary:
            print(f"\n⚡ 事件处理性能:")
            print(f"  事件总数:            {event_summary['event_count']:8d}")
            print(f"  平均事件时间:        {event_summary['avg_event_time']:7.2f}ms")
            print(f"  总事件时间:          {event_summary['total_event_time']:7.2f}ms")
            
            if event_summary.get('by_type'):
                print(f"\n  按事件类型:")
                for event_type, type_stats in sorted(event_summary['by_type'].items(), 
                                                     key=lambda x: x[1]['total_time'], reverse=True):
                    print(f"    {event_type:20s}: count={type_stats['count']:4d}, "
                          f"avg={type_stats['avg_time']:6.2f}ms, total={type_stats['total_time']:7.2f}ms")
        
        # 动画性能
        anim_summary = self.get_animation_summary()
        if anim_summary:
            print(f"\n🎬 动画性能:")
            print(f"  动画帧数:            {anim_summary['animation_frames']:8d}")
            print(f"  平均更新时间:        {anim_summary['avg_update_time']:7.2f}ms")
            print(f"  总动画时间:          {anim_summary['total_animation_time']:7.2f}ms")
            print(f"  当前活跃动画:        {anim_summary['current_active']:8d}")
        
        print("\n" + "=" * 70)
    
    def reset(self):
        """重置所有统计数据"""
        self._component_stats.clear()
        self._frame_count = 0
        self.render_stats['stages'].clear()
        self.event_stats['by_type'].clear()
        self.render_stats['frame_count'] = 0
        self.render_stats['total_time'] = 0.0
        self.render_stats['min_time'] = float('inf')
        self.render_stats['max_time'] = 0.0
        self.layout_stats['layout_count'] = 0
        self.layout_stats['total_time'] = 0.0
        self.layout_stats['min_time'] = float('inf')
        self.layout_stats['max_time'] = 0.0
        self.layout_stats['components_layouted'] = 0
        self.event_stats['event_count'] = 0
        self.event_stats['total_time'] = 0.0
        self.animation_stats['frame_count'] = 0
        self.animation_stats['total_time'] = 0.0
        self.animation_stats['active_animations'] = 0


# 全局性能统计实例（每个窗口可以有自己独立的实例）
_global_perf_stats = PerfStats()


def get_perf_stats() -> PerfStats:
    """获取全局性能统计实例"""
    return _global_perf_stats
