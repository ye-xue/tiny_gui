"""
Loading - 加载组件
Element Plus风格的加载动画
"""

from typing import List, Optional, Tuple, Any
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...theme import DesignTokens


class Loading(Component):
    """加载组件 - Element Plus风格（带动画）"""
    
    # ✅ 响应式属性：loading
    @property
    def loading(self):
        return self._loading
    
    @loading.setter
    def loading(self, value):
        self._loading = value
        # 根据 loading 状态启动/停止动画
        if value:
            self.start_animation()
        else:
            self.stop_animation()
        self._trigger_repaint()
    
    # ✅ 响应式属性：loading_text
    @property
    def loading_text(self):
        return self._loading_text
    
    @loading_text.setter
    def loading_text(self, value):
        self._loading_text = value
        self._trigger_repaint()
    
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
        
        # ✅ 直接设置私有属性
        self._loading = loading
        self._loading_text = text
        self.children_list = children or []
        self.animation_frame = 0  # 动画帧计数
        self._timer_id = None  # 定时器ID
        self._animation_active = False  # 动画是否激活
        self._refresh_rate = 60  # 默认刷新率（Hz）
        self._frame_interval = 17  # 默认帧间隔（ms），约60fps
        
        # ✅ 使用传入参数或主题默认值（逻辑像素）
        self.spinner_size = spinner_size if spinner_size is not None else 30
        self.font_size = font_size if font_size is not None else DesignTokens.typography.FONT_SIZE_BASE
        
        # ✅ 延迟启动动画：在 on_mount 时检查并启动
        # 这样可以确保组件已经完全初始化并挂载到窗口树中
    
    def on_mount(self):
        """组件挂载时，如果需要加载则自动启动动画"""
        # ✅ 处理 loading 可能是 Signal getter 的情况
        loading_value = self._loading() if callable(self._loading) else self._loading
        if loading_value:
            self.start_animation()
    
    def on_unmount(self):
        """组件卸载时，自动停止动画"""
        self.stop_animation()
    
    def start_animation(self, hwnd=None):
        """启动动画定时器（根据屏幕刷新率自动调整）"""
        if self._timer_id is None:
            from ...core import timer_manager
            
            # ✅ 获取窗口句柄
            if hwnd is None:
                hwnd = self._get_parent_window_hwnd()
            
            # ✅ 根据屏幕刷新率计算帧间隔
            if hwnd:
                try:
                    # 从父组件链获取窗口管理器
                    parent = self.parent
                    while parent and not hasattr(parent, 'wm'):
                        parent = getattr(parent, 'parent', None)
                    
                    if parent and hasattr(parent, 'wm'):
                        # 获取当前窗口的刷新率
                        self._refresh_rate = parent.wm.get_refresh_rate(hwnd)
                        # 计算帧间隔（毫秒）：1000ms / 刷新率
                        self._frame_interval = max(8, int(1000 / self._refresh_rate))
                except Exception as e:
                    print(f"[Loading] 获取刷新率失败，使用默认值: {e}")
                    self._refresh_rate = 60
                    self._frame_interval = 17
            
            # ✅ 使用跨平台定时器管理器，根据刷新率动态调整
            def on_tick():
                self.update_animation()
                self._trigger_repaint()
                # 如果动画仍然活跃，设置下一个定时器
                if self._animation_active:
                    self.start_animation()
            
            self._timer_id = timer_manager.set_timer(on_tick, self._frame_interval)
            self._animation_active = True
    
    def _ensure_animation_started(self):
        """确保动画已启动（自动获取窗口句柄）"""
        if not self._animation_active:
            self.start_animation()
    
    def stop_animation(self):
        """停止动画定时器"""
        if self._timer_id:
            from ...core import timer_manager
            
            timer_manager.kill_timer(self._timer_id)
            self._timer_id = None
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
    
    def get_preferred_size(self) -> Tuple[int, int]:
        """加载组件首选大小"""
        if self.children_list:
            max_width = 0
            total_height = 0
            for child in self.children_list:
                w, h = child.get_preferred_size()
                max_width = max(max_width, w)
                total_height += h
            return (max_width + 20, total_height + 100)
        return (300, 150)
    
    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """布局 Loading 组件"""
        # 获取首选大小
        pref_width, pref_height = self.get_preferred_size()
        
        # 根据约束调整尺寸
        final_width = max(constraints.min_width, min(pref_width, constraints.max_width))
        final_height = max(constraints.min_height, min(pref_height, constraints.max_height))
        
        # 设置自身边界
        self.set_bounds(
            self.x if hasattr(self, 'x') else 0,
            self.y if hasattr(self, 'y') else 0,
            final_width,
            final_height
        )
        
        return (final_width, final_height)
    
    def render(self, context: IGraphicsContext):
        """渲染加载组件"""
        # ✅ 处理 loading 可能是 Signal getter 的情况
        is_loading = self._loading() if callable(self._loading) else self._loading
        
        # 渲染子组件（当不在加载状态时）
        if not is_loading and self.children_list:
            current_y = self.y + 10
            for child in self.children_list:
                child.set_bounds(self.x + 10, current_y, 
                               self.width - 20, child.get_preferred_size()[1])
                child.render(context)
                current_y += child.get_preferred_size()[1] + 10
        
        if is_loading:
            # ✅ Loading 遮罩始终使用白色（不随主题变化）
            overlay_color = '#FFFFFF'  # 强制白色遮罩
            spinner_color = DesignTokens.colors.primary    # 加载图标颜色（随主题）
            text_color_hex = DesignTokens.colors.primary   # 加载文本颜色（随主题）
            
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
