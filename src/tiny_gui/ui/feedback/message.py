"""
Message - 消息提示组件
轻量级的全局反馈，自动消失
支持多消息同时显示，新消息排列在旧消息下面
每个消息可独立设置销毁时间和关闭按钮
"""

from typing import Optional, List
from ..core import Component, BoxConstraints
from ...theme import DesignTokens
from ...core import ZIndexManager


class Message(Component):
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
    
    def __init__(
        self,
        duration: int = 3000,
        position: str = "top",  # top, bottom
        max_count: int = 5,  # 最大同时显示的消息数量，0表示无限制
        spacing: int = 10,  # 消息之间的间距
        closable: bool = False,  # 是否显示关闭按钮（默认配置）
        # 基类参数
        renderer=None,
        padding: int = 10
    ):
        super().__init__(renderer=renderer, padding=padding, spacing=spacing)
        
        self.duration = duration
        self.position = position
        self.max_count = max_count
        self.message_spacing = spacing  # 消息之间的垂直间距
        self.default_closable = closable  # 默认是否显示关闭按钮
        
        # 当前显示的消息列表（按显示顺序）
        self.active_messages: List[dict] = []
        
        # 等待队列
        self.pending_messages: List[dict] = []
        
        # 缓存消息组件列表
        self._cached_message_components: List[Component] = []
        
        # ✅ 定时器ID计数器（确保每个定时器ID唯一）
        self._timer_id_counter = 0
        
        # ✅ 消息ID计数器（用于唯一标识每条消息）
        self._message_id_counter = 0
        
        # Z轴管理器
        self.zindex_manager = ZIndexManager()
        
        # 注册到Z轴管理器
        self.zindex_manager.register_component(self, layer_name='message')
    
    def show(self, content: str, type: str = "info", duration: int = None, closable: bool = None) -> int:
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
        # 生成唯一消息ID
        self._message_id_counter += 1
        message_id = self._message_id_counter
        
        msg = {
            "id": message_id,
            "content": content,
            "type": type,
            "duration": duration if duration is not None else self.duration,
            "closable": closable if closable is not None else self.default_closable,
            "timer_id": None,
            "hwnd": None
        }
        
        # max_count=0 表示无限制，直接显示
        # max_count>0 时检查是否达到上限
        if self.max_count == 0 or len(self.active_messages) < self.max_count:
            self.active_messages.append(msg)
            self._create_message_components()
            self.mark_layout_dirty()
            self._start_auto_close_timer(msg)
        else:
            # 否则加入等待队列
            self.pending_messages.append(msg)
        
        return message_id
    
    def close(self, message_id: int):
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
    
    def success(self, content: str, duration: int = None, closable: bool = None) -> int:
        """
        显示成功消息
        
        Args:
            content: 消息内容
            duration: 显示时长（毫秒）
            closable: 是否显示关闭按钮
            
        Returns:
            消息ID
        """
        return self.show(content, type="success", duration=duration, closable=closable)
    
    def warning(self, content: str, duration: int = None, closable: bool = None) -> int:
        """
        显示警告消息
        
        Args:
            content: 消息内容
            duration: 显示时长（毫秒）
            closable: 是否显示关闭按钮
            
        Returns:
            消息ID
        """
        return self.show(content, type="warning", duration=duration, closable=closable)
    
    def error(self, content: str, duration: int = None, closable: bool = None) -> int:
        """
        显示错误消息
        
        Args:
            content: 消息内容
            duration: 显示时长（毫秒）
            closable: 是否显示关闭按钮
            
        Returns:
            消息ID
        """
        return self.show(content, type="error", duration=duration, closable=closable)
    
    def info(self, content: str, duration: int = None, closable: bool = None) -> int:
        """
        显示信息消息
        
        Args:
            content: 消息内容
            duration: 显示时长（毫秒）
            closable: 是否显示关闭按钮
            
        Returns:
            消息ID
        """
        return self.show(content, type="info", duration=duration, closable=closable)
    
    def _show_next(self):
        """显示下一条消息"""
        if not self.messages:
            self.current_message = None
            self._cached_message_component = None
            self._stop_auto_close_timer()
            self.mark_layout_dirty()
            return
        
        self.current_message = self.messages.pop(0)
        
        # 创建消息组件并缓存
        self._create_message_component()
        self.mark_layout_dirty()
        
        # 启动自动关闭定时器
        self._start_auto_close_timer()
    
    def _start_auto_close_timer(self, msg: dict):
        """为指定消息启动自动关闭定时器"""
        # ✅ 从根窗口获取定时器管理器
        window = self.get_root_window()
        if not window or not hasattr(window, 'timer_manager'):
            print("[Message] Warning: No timer manager found in root window")
            return
        
        timer_manager = window.timer_manager
        
        # ✅ 使用窗口级别的定时器管理器
        def on_timeout():
            self._close_message(msg)
        
        timer_id = timer_manager.set_timer(on_timeout, msg["duration"])
        msg["timer_id"] = timer_id
    
    def _stop_auto_close_timer(self, msg: dict):
        """停止指定消息的自动关闭定时器"""
        # ✅ 从根窗口获取定时器管理器
        window = self.get_root_window()
        if window and hasattr(window, 'timer_manager') and msg["timer_id"]:
            window.timer_manager.kill_timer(msg["timer_id"])
            msg["timer_id"] = None
    
    def _close_message(self, msg: dict):
        """关闭指定消息"""
        self._stop_auto_close_timer(msg)
            
        if msg in self.active_messages:
            self.active_messages.remove(msg)
            self._create_message_components()
            self.mark_layout_dirty()
            self._trigger_repaint()  # ✅ 触发重绘
                
            # 如果有等待的消息，显示下一条
            # max_count=0 时无限制，不需要检查
            if self.pending_messages and (self.max_count == 0 or len(self.active_messages) < self.max_count):
                next_msg = self.pending_messages.pop(0)
                self.active_messages.append(next_msg)
                self._create_message_components()
                self.mark_layout_dirty()
                self._trigger_repaint()  # ✅ 触发重绘
                self._start_auto_close_timer(next_msg)
    
    def _get_parent_window_hwnd(self):
        """从父组件链获取窗口句柄"""
        parent = self.parent
        while parent:
            if hasattr(parent, 'hwnd') and parent.hwnd:
                return parent.hwnd
            parent = getattr(parent, 'parent', None)
        return None
    
    def _handle_close_click(self, msg: dict):
        """处理关闭按钮点击事件"""
        self._close_message(msg)
    
    def _create_message_components(self):
        """创建所有消息组件"""
        from ..layouts import Row, SizedBox
        from ..display import Text, Button
        
        self._cached_message_components = []
        
        # 根据类型选择图标
        icons = {
            "success": "✅",
            "warning": "⚠️",
            "error": "❌",
            "info": "ℹ️"
        }
        
        # 消息类型到Text组件type参数的映射
        type_mapping = {
            "success": "success",
            "warning": "warning",
            "error": "danger",
            "info": "info"
        }
        
        for msg in self.active_messages:
            msg_type = msg["type"]
            icon = icons.get(msg_type, "ℹ️")
            text_type = type_mapping.get(msg_type, "info")
            
            # ✅ 使用主题令牌定义字体大小和间距
            icon_font_size = DesignTokens.typography.FONT_SIZE_LG  # 18px
            content_font_size = DesignTokens.typography.FONT_SIZE_BASE  # 14px
            icon_spacing = DesignTokens.spacing.SPACING_1  # 8px
            
            # 构建消息内容行
            children = [
                Text(text=icon, font_size=icon_font_size, type=text_type),
                SizedBox(width=icon_spacing),
                Text(text=msg["content"], font_size=content_font_size, type=text_type)
            ]
            
            # 如果消息可关闭，添加关闭按钮
            if msg.get("closable", False):
                children.extend([
                    SizedBox(width=DesignTokens.spacing.SPACING_2),  # 16px间距
                    Button(
                        text="×",
                        on_click=lambda m=msg: self._handle_close_click(m)
                    )
                ])
            
            message_component = Row(
                children=children,
                spacing=0
            )
            
            self._cached_message_components.append(message_component)
    
    @property
    def children(self) -> List[Component]:
        """返回所有消息组件"""
        return self._cached_message_components
    
    @children.setter
    def children(self, value):
        """禁止直接设置"""
        pass
    
    def get_preferred_size(self, constraints: BoxConstraints = None) -> tuple:
        """计算首选尺寸"""
        if not self.active_messages:
            return (0, 0)
        
        if not self._children:
            return (0, 0)
        
        # 找到最宽的消息
        max_width = 0
        total_height = 0
        
        for child in self._children:
            pref_w, pref_h = child.get_preferred_size()
            max_width = max(max_width, pref_w)
            total_height += pref_h
        
        # 加上消息之间的间距
        if len(self._children) > 1:
            total_height += self.message_spacing * (len(self._children) - 1)
        
        return (max_width, total_height)
    
    def layout(self, constraints: BoxConstraints) -> tuple:
        """布局所有子组件"""
        if not self._children:
            return (0, 0)
        
        # ✅ 使用主题令牌定义消息位置和内边距
        message_padding = DesignTokens.spacing.SPACING_3  # 12px（每条消息的内边距）
        top_offset = DesignTokens.spacing.SPACING_5  # 20px（距离顶部的偏移）
        
        current_y = top_offset
        max_width = 0
        total_height = 0
        
        for i, child in enumerate(self._children):
            # ✅ 先获取子组件的首选尺寸（不传约束，避免被撑大）
            pref_width, pref_height = child.get_preferred_size()
            
            # ✅ 用首选尺寸创建约束，防止子组件填满窗口
            child_constraints = BoxConstraints(
                min_width=pref_width,
                max_width=pref_width,
                min_height=pref_height,
                max_height=pref_height
            )
            
            # 布局子组件
            child.layout(child_constraints)
            child.width = pref_width
            child.height = pref_height
            
            # 水平居中放置
            child.x = (constraints.max_width - pref_width) // 2
            child.y = current_y
            
            max_width = max(max_width, pref_width)
            total_height += pref_height
            
            # 下一条消息的Y坐标（当前消息高度 + 内边距*2 + 消息间距）
            current_y += pref_height + message_padding * 2 + self.message_spacing
        
        # 减去最后一条消息多余的间距
        if len(self._children) > 0:
            current_y -= self.message_spacing
        
        # ✅ 消息组件只占自身内容大小，不占满整个窗口
        self.width = max_width + message_padding * 2
        self.height = current_y - top_offset
        
        return (self.width, self.height)
    
    def render(self, context):
        """渲染所有消息"""
        if not self._children:
            return
        
        from ...platform.rendering import Rect, Color
        
        # ✅ 使用主题令牌定义内边距和圆角
        padding = DesignTokens.spacing.SPACING_3  # 12px
        border_radius = DesignTokens.border_radius.RADIUS_MESSAGE  # 8px
        
        for i, child in enumerate(self._children):
            msg = self.active_messages[i]
            msg_type = msg["type"]
            
            # ✅ 从主题令牌获取消息类型对应的颜色
            color_map = {
                "success": (DesignTokens.colors.success_bg, DesignTokens.colors.success),
                "warning": (DesignTokens.colors.warning_bg, DesignTokens.colors.warning),
                "error":   (DesignTokens.colors.danger_bg, DesignTokens.colors.danger),
                "info":    (DesignTokens.colors.info_bg, DesignTokens.colors.info),
            }
            
            bg_color_hex, border_color_hex = color_map.get(msg_type, color_map["info"])
            
            bg_rect = Rect(
                child.x - padding,
                child.y - padding,
                child.width + padding * 2,
                child.height + padding * 2
            )
            
            # 绘制背景（使用主题颜色和圆角）
            bg_rgb = DesignTokens.colors.to_rgb(bg_color_hex)
            bg_color = Color.from_tuple(bg_rgb)
            context.draw_rectangle(bg_rect, fill_color=bg_color, radius=border_radius)
            
            # 绘制边框（使用主题颜色和圆角）
            border_rgb = DesignTokens.colors.to_rgb(border_color_hex)
            border_color = Color.from_tuple(border_rgb)
            context.draw_rectangle(bg_rect, border_color=border_color, border_width=1, radius=border_radius)
            
            # 渲染内容
            child.render(context)
    
    def find_component_at(self, x: int, y: int) -> Optional['Component']:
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
        
        # 确保布局已更新
        if self._children and hasattr(self, 'layout'):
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
        for child in reversed(self.all_children):
            if not child.visible:
                continue
            
            # 转换坐标到子组件的局部坐标系
            child_x = x - child.x
            child_y = y - child.y
            result = child.find_component_at(child_x, child_y)
            if result:
                return result
        
        # 子组件都没匹配，返回None（不返回self，让事件穿透到下层）
        return None
    
    def hit_test(self, x: float, y: float) -> Optional['Component']:
        """
        消息组件的命中测试
        
        Message组件是透明容器，不阻挡任何事件。
        让子组件自己处理hit_test。
        """
        return None
    
    def get_window_manager(self):
        """从父组件链获取窗口管理器"""
        parent = self.parent
        while parent:
            if hasattr(parent, 'wm'):
                return parent.wm
            parent = getattr(parent, 'parent', None)
        return None
