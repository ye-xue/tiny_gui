"""
ListView 布局组件 - 基于设计令牌系统
"""

from typing import List, Optional, Tuple
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext
from ...theme import DesignTokens


class ListView(Component):
    """列表布局（Flutter ListView）

    可滚动的列表容器，子组件按垂直方向排列。

    Args:
        children: 子组件列表
        spacing: 子组件间距
        padding: 内边距
        scroll_direction: 滚动方向 ('vertical' 或 'horizontal')
        physics: 滚动物理效果 ('clamping' - 到边界停止)
        show_scrollbar: 是否显示滚动条

    Example:
        ListView(
            Button(text="Item 1"),
            Button(text="Item 2"),
            Button(text="Item 3"),
            spacing=5,
            padding=10,
            show_scrollbar=True
        )
    """

    def __init__(self, spacing: int = 0, padding: int = 0,
                 scroll_direction: str = 'vertical', physics: str = 'clamping',
                 show_scrollbar: bool = True,
                 child: Component = None,
                 children: List[Component] = None):
        """
        Args:
            spacing: 子组件间距
            padding: 内边距
            scroll_direction: 滚动方向 ('vertical' 或 'horizontal')
            physics: 滚动物理效果 ('clamping' - 到边界停止)
            child: 单个子组件
            children: 子组件列表
        """
        super().__init__()
        self.spacing = spacing
        self.padding = padding
        self.scroll_direction = scroll_direction
        self.physics = physics
        self.show_scrollbar = show_scrollbar

        # 滚动状态
        self.scroll_offset = 0  # 滚动偏移量
        self.max_scroll = 0     # 最大滚动值
        self._content_size = 0  # 内容总大小

        # 滚动条组件
        self.scrollbar = None
        if show_scrollbar:
            from ..scrollbar import Scrollbar
            self.scrollbar = Scrollbar(
                orientation=scroll_direction,
                on_scroll=self._on_scrollbar_scroll
            )
            self.add_child(self.scrollbar)

        # 支持单组件和多组件
        if child is not None:
            self.add_child(child)
        elif children:
            for c in children:
                self.add_child(c)

    def get_preferred_size(self) -> Tuple[int, int]:
        """计算列表的首选大小"""
        if not self._children:
            return (100, 50)

        if self.scroll_direction == 'vertical':
            # 垂直列表：宽度取最大，高度累加
            max_width = 0
            total_height = 0
            for child in self._children:
                w, h = child.get_preferred_size()
                max_width = max(max_width, w)
                total_height += h + self.spacing
            total_height += self.padding * 2 - self.spacing
            return (max_width + self.padding * 2, total_height)
        else:
            # 水平列表：高度取最大，宽度累加
            max_height = 0
            total_width = 0
            for child in self._children:
                w, h = child.get_preferred_size()
                total_width += w + self.spacing
                max_height = max(max_height, h)
            total_width += self.padding * 2 - self.spacing
            return (total_width, max_height + self.padding * 2)

    def layout(self, constraints: BoxConstraints) -> Tuple[int, int]:
        """ListView 布局"""
        if not self._children:
            result = constraints.constrain(0, 0)
            return result

        if self.scroll_direction == 'vertical':
            # 垂直列表布局（类似 Column）
            current_y = self.padding
            max_child_width = 0

            # ✅ 计算可用宽度：使用父容器的实际宽度，减去padding和滚动条
            # constraints.max_width 已经是逻辑像素
            scrollbar_width = 0
            if self.show_scrollbar and self.scrollbar:
                # ✅ 使用 fixed_size 而不是 width，因为此时滚动条还未layout
                scrollbar_width = self.scrollbar.fixed_size

            # 可用宽度 = 总宽度 - 左右padding - 滚动条宽度
            available_width = max(
                0, constraints.max_width - 2 * self.padding - scrollbar_width)

            for child in self._children:
                # 子组件不受高度限制，可以超出可视区域
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=max(0, available_width),
                    min_height=0,
                    max_height=float('inf')  # 不限制高度
                )

                child_width, child_height = child.layout(child_constraints)

                # 【关键】确保尺寸不是 inf
                if child_width == float('inf'):
                    child_width = int(constraints.max_width - 2 * self.padding)
                if child_height == float('inf'):
                    child_height = 100  # 默认高度

                # 位置考虑滚动偏移
                child.set_bounds_internal(
                    self.padding, current_y - self.scroll_offset, child_width, child_height)

                max_child_width = max(max_child_width, child_width)
                current_y += child_height + self.spacing

            total_height = current_y - self.spacing + self.padding
            total_width = max_child_width + 2 * self.padding + scrollbar_width

            # ✅ 计算最大滚动值
            self._content_size = total_height
            # 视口高度应该是约束的最大高度（如果有的话），否则使用内容高度
            if constraints.max_height != float('inf'):
                viewport_height = int(constraints.max_height)
            else:
                viewport_height = total_height
            
            # ✅ 计算视口宽度（无论是否有滚动条）
            if constraints.max_width != float('inf'):
                viewport_width = int(constraints.max_width)
            else:
                viewport_width = int(max_child_width + 2 * self.padding)

            self.max_scroll = max(0, total_height - viewport_height)

            # 限制滚动范围
            if self.physics == 'clamping':
                self.scroll_offset = max(
                    0, min(self.scroll_offset, self.max_scroll))

            # 更新滚动条状态
            if self.show_scrollbar and self.scrollbar:
                self.scrollbar.update_scroll_state(
                    self.scroll_offset,
                    self.max_scroll,
                    viewport_height,
                    total_height
                )
                # ✅ 布局滚动条（放在视口右侧，而不是内容右侧）
                # 滚动条应该在视口的右边缘
                scrollbar_x = viewport_width - scrollbar_width
                self.scrollbar.set_bounds_internal(
                    scrollbar_x, 0, scrollbar_width, viewport_height)

            result = constraints.constrain(viewport_width, viewport_height)
            return result
        else:
            # 水平列表布局（类似 Row）
            current_x = self.padding
            max_child_height = 0
            
            # ✅ 如果有滚动条，预留滚动条的空间
            scrollbar_reserve_height = 0
            if self.show_scrollbar and self.scrollbar:
                scrollbar_reserve_height = self.scrollbar.fixed_size

            for child in self._children:
                child_constraints = BoxConstraints(
                    min_width=0,
                    max_width=float('inf'),  # 不限制宽度
                    min_height=0,
                    max_height=constraints.max_height - 2 * self.padding - scrollbar_reserve_height
                )

                child_width, child_height = child.layout(child_constraints)

                # 【关键】确保尺寸不是 inf
                if child_width == float('inf'):
                    child_width = 100  # 默认宽度
                if child_height == float('inf'):
                    child_height = int(
                        constraints.max_height - 2 * self.padding)

                child.set_bounds_internal(
                    current_x - self.scroll_offset, self.padding, child_width, child_height)

                max_child_height = max(max_child_height, child_height)
                current_x += child_width + self.spacing

            total_width = current_x - self.spacing + self.padding
            total_height = max_child_height + 2 * self.padding

            # 计算最大滚动值
            self._content_size = total_width
            viewport_width = constraints.max_width if constraints.max_width != float(
                'inf') else total_width
            self.max_scroll = max(0, total_width - viewport_width)

            # 限制滚动范围
            if self.physics == 'clamping':
                self.scroll_offset = max(
                    0, min(self.scroll_offset, self.max_scroll))

            # ✅ 更新滚动条状态（水平方向）
            if self.show_scrollbar and self.scrollbar:
                self.scrollbar.update_scroll_state(
                    self.scroll_offset,
                    self.max_scroll,
                    viewport_width,
                    total_width
                )
                # ✅ 布局滚动条（放在视口底部，而不是内容底部）
                # 视口高度 = constraints.max_height（如果有限制），否则使用内容高度
                if constraints.max_height != float('inf'):
                    viewport_height = int(constraints.max_height)
                else:
                    viewport_height = int(max_child_height + 2 * self.padding)
                
                scrollbar_height = self.scrollbar.height
                # 滚动条应该在视口的底边缘
                scrollbar_y = viewport_height - scrollbar_height
                self.scrollbar.set_bounds_internal(
                    0, scrollbar_y, viewport_width, scrollbar_height)
                
                # ✅ 将滚动条高度计入总高度
                total_height += scrollbar_height

            result = constraints.constrain(viewport_width, total_height)
            return result

    def _handle_mouse_wheel(self, event):
        """处理鼠标滚轮事件"""
        if hasattr(event, 'mouse') and event.mouse:
            # ✅ 根据 ListView 的滚动方向，只响应相应的滚轮事件
            if self.scroll_direction == 'vertical':
                # 垂直滚动条：只响应垂直滚轮
                delta = event.mouse.wheel_delta if hasattr(
                    event.mouse, 'wheel_delta') else 0
            else:
                # ✅ 水平滚动条：只响应水平滚轮
                delta = event.mouse.wheel_delta_horizontal if hasattr(
                    event.mouse, 'wheel_delta_horizontal') else 0

            if delta != 0:
                # ✅ 将Windows的wheel_delta转换为滚动距离
                # wheel_delta: 120 = 一个刻度
                # 我们希望一个刻度滚动约40像素
                # 120 -> 40, 240 -> 80, etc.
                scroll_distance = int(delta / 120 * 40)

                # ✅ 根据滚动方向调整偏移量
                if self.scroll_direction == 'vertical':
                    # 垂直滚动：向上滚动（delta > 0）减小offset，内容向下移动
                    self.scroll_offset -= scroll_distance
                else:
                    # ✅ 水平滚动：向右滚动（delta > 0）增加offset，内容向左移动
                    self.scroll_offset += scroll_distance

                # 限制滚动范围
                if self.physics == 'clamping':
                    self.scroll_offset = max(
                        0, min(self.scroll_offset, self.max_scroll))

                # 更新滚动条状态
                if self.show_scrollbar and self.scrollbar:
                    viewport_size = self.height if self.scroll_direction == 'vertical' else self.width
                    self.scrollbar.update_scroll_state(
                        self.scroll_offset,
                        self.max_scroll,
                        viewport_size,
                        self._content_size
                    )

                # 标记布局需要重新计算
                # print(f"[LISTVIEW WHEEL] After update: offset={self.scroll_offset}, max_scroll={self.max_scroll}")
                self.mark_layout_dirty()

                # 触发重绘
                # print(f"[LISTVIEW WHEEL] Calling _trigger_repaint()")
                self._trigger_repaint()

                # ✅ 阻止事件冒泡，防止父级ListView也响应滚轮事件
                event.stop_propagation()
                return True  # ✅ 返回True表示已处理事件

        return False  # ✅ 如果没有处理，返回False

    def _on_scrollbar_scroll(self, offset: int):
        """滚动条滚动回调"""
        # print(f"[LISTVIEW SCROLLBAR] Callback called, new_offset={offset}")
        self.scroll_offset = offset
        self.mark_layout_dirty()
        self._trigger_repaint()

    def _trigger_repaint(self):
        """触发窗口重绘"""
        window = self.get_root_window()
        if window and hasattr(window, 'wm') and window.hwnd:
            window.wm.invalidate_rect(window.hwnd)

    def render(self, context: IGraphicsContext):
        """渲染所有子组件（带裁剪）"""
        # ✅ 布局由flush_layout_updates()统一管理，在渲染前自动处理
        
        # ✅ 设置裁剪区域（使用绝对坐标）
        context.save_clip()
        context.clip_rect(
            self._absolute_x,
            self._absolute_y,
            self.width,
            self.height
        )

        for child in self._children:
            if child.visible and child != self.scrollbar:  # 跳过滚动条，稍后单独渲染
                # ✅ child.y 已经是考虑了 scroll_offset 的相对位置
                # 直接加上 ListView 的绝对位置即可
                orig_x, orig_y = child.x, child.y
                child.x = self.x + orig_x
                child.y = self.y + orig_y

                # 检查是否在可视区域内（使用绝对坐标）
                child_abs_y = child.y
                child_abs_x = child.x

                # 简单的可见性检查
                if self.scroll_direction == 'vertical':
                    # ✅ 使用_absolute_y而不是.y，因为child_abs_y是绝对坐标
                    if child_abs_y + child.height < self._absolute_y or child_abs_y > self._absolute_y + self.height:
                        child.x, child.y = orig_x, orig_y
                        continue  # 跳过不可见的子组件
                else:
                    # ✅ 使用_absolute_x而不是.x，因为child_abs_x是绝对坐标
                    if child_abs_x + child.width < self._absolute_x or child_abs_x > self._absolute_x + self.width:
                        child.x, child.y = orig_x, orig_y
                        continue

                child.render(context)
                child.x, child.y = orig_x, orig_y

        # ✅ 恢复裁剪区域
        context.restore_clip()

        # 渲染滚动条（在裁剪区域外）
        if self.show_scrollbar and self.scrollbar and self.scrollbar.visible:
            orig_x, orig_y = self.scrollbar.x, self.scrollbar.y
            self.scrollbar.x = self.x + orig_x
            self.scrollbar.y = self.y + orig_y
            self.scrollbar.render(context)
            self.scrollbar.x, self.scrollbar.y = orig_x, orig_y

    def handle_event(self, event) -> bool:
        """处理事件 - 主要处理滚轮事件，其他事件由 Window 自动分发给子组件"""
        from ...platform.events import EventType, MouseEventType

        # ✅ 检查是否是鼠标事件
        if not isinstance(event, MouseEventType):
            return False

        # ✅ 获取鼠标数据
        mouse_data = event.get_data()
        if not mouse_data:
            return False

        # ✅ 处理滚轮事件（ListView 特有的功能）
        # 滚轮事件需要在捕获阶段或目标阶段处理，确保 ListView 能响应滚轮
        if event.type == EventType.MOUSE_WHEEL:
            # ✅ 使用 hit_test 检查是否在 ListView 范围内
            # 这样即使鼠标在子组件上，只要子组件在 ListView 内，就能处理
            if self.hit_test(mouse_data.x, mouse_data.y):
                return self._handle_mouse_wheel(event)
            return False

        # ✅ 其他事件（点击、移动等）先尝试让滚动条处理
        # 如果滚动条存在且正在拖拽，或者鼠标在滚动条上，则优先处理滚动条事件
        if self.show_scrollbar and self.scrollbar:
            # ✅ 关键修复：在事件处理前，确保滚动条的绝对坐标是正确的
            # 因为 render 时设置的绝对坐标在渲染后被恢复了
            orig_abs_x = self.scrollbar._absolute_x
            orig_abs_y = self.scrollbar._absolute_y
            self.scrollbar._absolute_x = self._absolute_x + self.scrollbar.x
            self.scrollbar._absolute_y = self._absolute_y + self.scrollbar.y
            self.scrollbar._absolute_dirty = False
            
            # 如果滚动条正在拖拽，无论鼠标在哪里都要处理
            if self.scrollbar.is_dragging:
                result = self.scrollbar.handle_event(event)
                # 恢复原始值
                self.scrollbar._absolute_x = orig_abs_x
                self.scrollbar._absolute_y = orig_abs_y
                if result:
                    return True
            
            # 否则检查鼠标是否在滚动条上
            if self.scrollbar.hit_test(mouse_data.x, mouse_data.y):
                result = self.scrollbar.handle_event(event)
                # 恢复原始值
                self.scrollbar._absolute_x = orig_abs_x
                self.scrollbar._absolute_y = orig_abs_y
                if result:
                    return True
            
            # 恢复原始值
            self.scrollbar._absolute_x = orig_abs_x
            self.scrollbar._absolute_y = orig_abs_y

        # ✅ 其他事件（点击、移动等）由 Window 自动分发给子组件
        # Window.find_component_at 已经找到了最深层的子组件
        # Window.handle_event 会直接调用该子组件的 handle_event
        # 所以这里不需要再手动遍历子组件

        return False
