"""
Loading - 加载组件
Element Plus风格的加载动画
"""

from typing import List, Optional, Tuple, Any
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...theme import DesignTokens, get_color
from ...core.reactive import ReactiveValue


class Loading(Component):
    """加载组件 - Element Plus风格（带动画）"""
    
    def __init__(
        self, 
        loading: Any = False, 
        text: str = "加载中...", 
        children: list = None,
        # ✅ 所有主题参数都可以自定义
        spinner_size: int = None,
        font_size: int = None,
        # 基类参数
        renderer=None,
        padding: int = 10,
        spacing: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        self.loading = loading
        self.loading_text = text
        self.children_list = children or []
        self.animation_frame = 0  # 动画帧计数
        self._timer_id = None  # 定时器ID
        self._hwnd = None  # 窗口句柄
        self._animation_active = False  # 动画是否激活
        
        # ✅ 使用传入参数或主题默认值（逻辑像素）
        self.spinner_size = spinner_size if spinner_size is not None else 30
        self.font_size = font_size if font_size is not None else DesignTokens.typography.FONT_SIZE_BASE
        
        # 订阅响应式数据
        if isinstance(loading, ReactiveValue):
            self.subscribe_reactive(loading, lambda v: setattr(self, 'loading', v))
    
    def start_animation(self, hwnd):
        """启动动画定时器"""
        if self._timer_id is None and hwnd:
            wm = self.get_window_manager()
            if wm and hasattr(wm, 'set_timer'):
                # 设置定时器，每17毫秒触发一次（约60fps）
                # ✅ 使用对象ID的低16位作为定时器ID（避免溢出）
                timer_id = id(self) & 0xFFFF
                self._timer_id = wm.set_timer(hwnd, timer_id, 17)
                self._hwnd = hwnd
                self._animation_active = True
    
    def _ensure_animation_started(self):
        """确保动画已启动（自动获取窗口句柄）"""
        if not self._animation_active:
            # 尝试从父组件链获取窗口句柄
            hwnd = self._get_parent_window_hwnd()
            if hwnd:
                self.start_animation(hwnd)
    
    def stop_animation(self):
        """停止动画定时器"""
        if self._timer_id and self._hwnd:
            wm = self.get_window_manager()
            if wm and hasattr(wm, 'kill_timer'):
                wm.kill_timer(self._hwnd, self._timer_id)
                self._timer_id = None
                self._hwnd = None
                self._animation_active = False
    
    def _get_parent_window_hwnd(self):
        """从父组件链获取窗口句柄"""
        parent = self.parent
        while parent:
            if hasattr(parent, 'hwnd') and parent.hwnd:
                return parent.hwnd
            parent = getattr(parent, 'parent', None)
        return None
    
    def _trigger_repaint(self):
        """触发窗口重绘（不重新计算布局）"""
        # ✅ 使用渲染器的抽象接口，不直接调用平台API
        hwnd = self._get_parent_window_hwnd()
        if hwnd and self.renderer:
            self.renderer.invalidate(hwnd, None)
    
    def update_animation(self):
        """更新动画帧"""
        self.animation_frame = (self.animation_frame + 1) % 360  # 0-359度
    
    def on_timer(self, timer_id: int):
        """✅ 组件自己的定时器回调（由Window转发）"""
        if timer_id == self._timer_id:
            # 更新动画帧
            self.update_animation()
            # ✅ 触发窗口重绘（不重新计算布局）
            self._trigger_repaint()
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """加载组件首选大小"""
        if self.children_list:
            max_width = 0
            total_height = 0
            for child in self.children_list:
                w, h = child.get_preferred_size()
                max_width = max(max_width, w)
                total_height += h
            return (max_width + 20, total_height + 60)
        return (200, 100)
    
    def render(self, context: IGraphicsContext):
        """渲染加载组件"""
        is_loading = self.loading.value if isinstance(self.loading, ReactiveValue) else self.loading
        
        # ✅ 如果需要加载且动画未启动，自动启动
        if is_loading and not self._animation_active:
            self._ensure_animation_started()
        
        # 如果不需要加载但动画在运行，停止它
        if not is_loading and self._animation_active:
            self.stop_animation()
        
        # 渲染子组件
        if self.children_list:
            current_y = self.y + 10
            for child in self.children_list:
                child.set_bounds(self.x + 10, current_y, 
                               self.width - 20, child.get_preferred_size()[1])
                child.render(context)
                current_y += child.get_preferred_size()[1] + 10
        
        if is_loading:
            # ✅ Loading 遮罩始终使用白色（不随主题变化）
            overlay_color = '#FFFFFF'  # 固定白色遮罩
            spinner_color = get_color('primary')    # 加载图标颜色（随主题）
            text_color_hex = get_color('primary')   # 加载文本颜色（随主题）
            
            # 绘制遮罩（使用不透明白色，因为GDI不支持透明度）
            rect = Rect(self.x, self.y, self.width, self.height)
            overlay_color_rgb = DesignTokens.colors.to_rgb(overlay_color)
            # GDI CreateSolidBrush 不支持透明度，所以使用完全不透明
            overlay_color_obj = Color.from_tuple(overlay_color_rgb)
            context.draw_rectangle(rect, fill_color=overlay_color_obj)
            
            # 绘制旋转的加载圆圈
            center_x = self.x + self.width // 2
            center_y = self.y + self.height // 2
            
            circle_rect = Rect(
                center_x - self.spinner_size // 2,
                center_y - self.spinner_size // 2,
                self.spinner_size,
                self.spinner_size
            )
            spinner_color_rgb = DesignTokens.colors.to_rgb(spinner_color)
            spinner_color_obj = Color.from_tuple(spinner_color_rgb)
            
            # 根据动画帧计算旋转角度
            rotation_angle = self.animation_frame
            context.draw_arc(
                circle_rect,
                start_angle=rotation_angle,
                sweep_angle=270,
                color=spinner_color_obj,
                width=3
            )
            
            # ✅ 绘制加载文本（动态获取主题颜色）
            loading_text = getattr(self, 'loading_text', '加载中...')
            font = Font(size=self.font_size, weight=400)
            
            # ✅ 测量文本高度，计算垂直居中位置
            if hasattr(context, 'measure_text'):
                text_width, text_height = context.measure_text(str(loading_text), font)
                text_x = self.x + (self.width - text_width) / 2
                text_y = center_y + 25 + (30 - text_height) / 2
            else:
                # 降级方案：估算
                text_width = len(str(loading_text)) * 10
                text_height = self.font_size
                text_x = self.x + (self.width - text_width) / 2
                text_y = center_y + 25 + (30 - text_height) / 2
            
            text_rect = Rect(text_x, text_y, text_width, text_height)
            text_color_rgb = DesignTokens.colors.to_rgb(text_color_hex)
            text_color_obj = Color.from_tuple(text_color_rgb)
            context.draw_text(
                str(loading_text),
                text_rect,
                font,
                text_color_obj
            )
