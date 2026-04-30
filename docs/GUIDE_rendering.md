# Tiny GUI 渲染流程文档

## 概述

Tiny GUI 采用**批量化 + 帧同步**的渲染架构，确保高效的 UI 更新和流畅的用户体验。本文档详细描述了从数据变化到屏幕显示的完整流程。

---

## 核心设计理念

### 1. 批量化更新（Batch Updates）
- **避免重复计算**：多个属性变化合并为一次布局计算
- **避免重复渲染**：多次重绘请求合并为一次实际绘制
- **帧级一致性**：所有更新在同一帧内完成，保证 UI 状态一致

### 2. 延迟求值（Lazy Evaluation）
- **按需测量**：只在需要时进行文本测量和布局计算
- **缓存优化**：测量结果缓存，避免重复计算
- **脏标记系统**：只处理发生变化的组件

### 3. 帧同步渲染（Frame-Synchronized Rendering）
- **Windows 消息驱动**：利用 WM_PAINT 消息自然形成帧边界
- **布局 → 渲染顺序**：先完成所有布局计算，再进行渲染
- **双缓冲技术**：内存 DC 绘制，BitBlt 一次性复制到屏幕

---

## 完整渲染流程

### 阶段一：数据变化触发（用户交互）

```
用户点击按钮 / create_signal 值变化
    ↓
响应式系统检测到变化
    ↓
create_effect 回调执行
    ↓
调用 setattr(instance, prop_name, new_value)
    ↓
触发 @property.setter
```

**关键代码位置：**
- `src/tiny_gui/core/reactive.py` - SignalNode.set_value() 和 EffectNode.execute()
- `src/tiny_gui/ui/core.py` - Component._auto_subscribe_reactive_props()

---

### 阶段二：属性更新与脏标记

#### 2.1 Text 组件的 text setter

```python
@text.setter
def text(self, value):
    self._text = value
    # ✅ 清除测量缓存和分行缓存，确保下次重新测量
    self._measured_size = None
    self._lines = []
    self.mark_layout_dirty()
    # self._trigger_repaint()  # 已注释，由 mark_layout_dirty 间接触发
```

**为什么要清除缓存？**
- `_measured_size`：缓存的文本尺寸，text 变化后必须重新测量
- `_lines`：缓存的分行结果，text 变化后必须重新分行
- 如果不清除，render 时会使用旧缓存，导致界面不更新

#### 2.2 标记布局为脏

```python
def mark_layout_dirty(self):
    """标记布局为脏（需要重新计算）- 延迟到下一帧批量处理"""
    if not self._layout_dirty:
        self._layout_dirty = True
        # 添加到全局脏组件集合
        Component._dirty_components.add(self)
        
        # 递归标记所有父组件
        if self.parent:
            self.parent.mark_layout_dirty()
```

**关键点：**
- 只添加一次到 `_dirty_components`（通过 `if not self._layout_dirty` 判断）
- 递归标记父组件，确保父容器也能重新布局
- **不立即重绘**，只是标记状态

#### 2.3 触发重绘调度（可选）

```python
def _trigger_repaint(self):
    """触发窗口重绘 - 使用渲染器抽象接口
    
    ✅ 优化：不立即重绘，而是标记窗口为脏，在下一帧统一处理
    这样可以避免一帧内多次重绘，提高性能
    """
    window = self.get_root_window()
    if window and hasattr(window, 'wm') and window.hwnd:
        hwnd = window.hwnd
        
        # ✅ 如果这个窗口已经调度了重绘，直接返回（避免重复调用）
        if hwnd in Component._repaint_scheduled:
            return
        
        # 将窗口添加到脏窗口集合
        Component._dirty_windows.add(window)
        Component._repaint_scheduled.add(hwnd)
        
        # ✅ 调度布局更新（如果还没有调度）
        if not Component._layout_update_scheduled:
            Component._layout_update_scheduled = True
        
        # 请求 Windows 发送 WM_PAINT 消息
        # Windows 会自动合并多个 invalidate_rect 调用，在消息队列空闲时处理
        window.wm.invalidate_rect(hwnd)
```

**防重复调度机制：**
- `_repaint_scheduled` 集合记录已调度的窗口
- 同一窗口在一帧内只会调用一次 `invalidate_rect`
- 即使 100 个组件同时更新，也只触发一次 WM_PAINT

---

### 阶段三：Windows 消息循环等待

```
invalidate_rect 调用后
    ↓
Windows 将窗口区域标记为"无效"
    ↓
继续处理其他消息（鼠标、键盘等）
    ↓
【消息队列空闲时】
    ↓
Windows 发送 WM_PAINT 消息
    ↓
Window._on_paint 被调用
```

**Windows 的优化：**
- 多次 `invalidate_rect` 会被合并为一个大的无效区域
- 只有在消息队列空闲时才发送 WM_PAINT
- 这天然形成了**帧边界**

---

### 阶段四：帧开始 - 测量阶段

```python
def _on_paint(self, hwnd):
    """绘制事件（Flutter 风格布局 + 帧批量更新）"""
    from .core import Component
    
    # 获取客户区矩形
    client_rect = self.renderer.get_client_rect(hwnd)
    
    # 设置窗口大小（如果变化了，标记布局为脏）
    if self.width != client_rect.width or self.height != client_rect.height:
        self.width = client_rect.width
        self.height = client_rect.height
        for child in self.children:
            child.mark_layout_dirty()
    
    # 使用平台渲染器开始绘制
    context = self.renderer.begin_paint(hwnd)
    
    try:
        # ✅ 清空背景（使用主题背景色）
        from ..theme.tokens import DesignTokens
        bg_color_rgb = DesignTokens.colors.to_rgb(self.background_color)
        context.clear(Color.from_rgb(*bg_color_rgb))
        
        # 【关键】先测量文本，再计算布局
        # ✅ 检查是否有脏组件需要重新测量（递归检查所有组件）
        def has_dirty_components(comp):
            if hasattr(comp, '_layout_dirty') and comp._layout_dirty:
                return True
            for child in getattr(comp, 'children', []):
                if has_dirty_components(child):
                    return True
            for child in getattr(comp, 'children_list', []):
                if has_dirty_components(child):
                    return True
            return False
        
        needs_remeasure = not hasattr(self, '_text_measured') or any(
            has_dirty_components(child) for child in self.children
        )
        
        if needs_remeasure:
            def measure_components(comp):
                # 调用组件的测量方法（如果有的话）
                if hasattr(comp, 'measure_with_context'):
                    comp.measure_with_context(context)  # ← 关键：传入 context
                
                # 递归测量子组件
                for c in getattr(comp, 'children', []):
                    measure_components(c)
                for c in getattr(comp, 'children_list', []):
                    measure_components(c)
            
            for child in self.children:
                measure_components(child)
            
            self._text_measured = True
```

**Text 组件的测量逻辑：**

```python
def measure_with_context(self, context: 'IGraphicsContext') -> Tuple[float, float]:
    """使用图形上下文精确测量文本大小（支持多行）"""
    if self._measured_size:
        return self._measured_size  # 使用缓存
    
    if not hasattr(context, 'measure_text'):
        return self.get_preferred_size()
    
    text_str = str(self.text)
    font = Font(size=self.font_size, weight=700 if self.bold else 400)
    
    # 计算最大可用宽度
    padding_x = 10
    padding_y = 4
    
    if self.max_width is not None:
        max_content_width = self.max_width - padding_x * 2
    elif self.width > 0:
        max_content_width = self.width - padding_x * 2
    else:
        max_content_width = float('inf')
    
    # ✅ 如果需要换行且有宽度限制，进行分行处理
    if self.wrap and max_content_width != float('inf'):
        self._lines = self._wrap_text(text_str, context, max_content_width)
        
        # 测量每一行的宽度，取最大值
        max_line_width = 0
        line_height = 0
        for line in self._lines:
            if line:
                line_width, h = context.measure_text(line, font)
                max_line_width = max(max_line_width, line_width)
                line_height = h
            else:
                line_height = self.font_size + 8
        
        total_width = max_line_width + padding_x * 2
        total_height = sum(
            (context.measure_text(line, font)[1] if line else self.font_size + 8)
            for line in self._lines
        ) + padding_y * 2
    else:
        # 不换行或无宽度限制，单行显示
        self._lines = [text_str]
        measured_width, measured_height = context.measure_text(text_str, font)
        total_width = measured_width + padding_x * 2
        total_height = measured_height + padding_y * 2
    
    self._measured_size = (total_width, total_height)
    return self._measured_size
```

**测量的关键点：**
1. **传入正确的 context**：Window 在 begin_paint 后获得有效的图形上下文
2. **更新 _lines 缓存**：根据新的 text 重新分行
3. **更新 _measured_size 缓存**：保存测量结果供 layout 使用
4. **递归测量**：确保所有子组件都被测量

---

### 阶段五：帧中 - 布局阶段

```python
        # 【关键】保存 Window 的正确尺寸，防止被布局系统覆盖
        window_width = self.width
        window_height = self.height
        
        # 批量更新所有脏组件的布局（在文本测量之后）
        Component.flush_layout_updates()
        
        # 【关键】恢复 Window 的正确尺寸
        self.width = window_width
        self.height = window_height
        
        # ✅ 更新所有组件的绝对坐标缓存（在布局完成后）
        self.update_absolute_position()
```

**批量布局更新：**

```python
@classmethod
def flush_layout_updates(cls):
    """批量更新所有脏组件的布局
    
    这个方法应该在每个绘制帧开始时调用，一次性处理所有布局变化。
    这样可以避免在同一帧内多次重复计算布局。
    """
    if not cls._dirty_components:
        return
    
    # 复制并清空脏组件集合
    dirty = cls._dirty_components.copy()
    cls._dirty_components.clear()
    
    # 按层级排序（先更新父组件，再更新子组件）
    sorted_components = sorted(
        dirty, key=lambda c: cls._get_component_depth(c))
    
    # 批量更新布局
    for component in sorted_components:
        if component._layout_dirty and hasattr(component, 'layout'):
            # 【关键】使用宽松约束，但如果组件尺寸为0，使用无限扩展约束
            if component.width == 0 and component.height == 0:
                constraints = BoxConstraints.expand()
            else:
                constraints = BoxConstraints.loose(
                    component.width, component.height)
            
            width, height = component.layout(constraints)
            component.width = width
            component.height = height
            component._layout_dirty = False
```

**Text 组件的 layout：**

```python
def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
    """重写布局方法，使用精确测量而不是估算"""
    # ✅ 如果已经测量过，直接使用缓存值
    if self._measured_size:
        measured_width, measured_height = self._measured_size
    else:
        # 如果没有测量过，使用估算值（Window 会在渲染前调用 measure_with_context）
        measured_width, measured_height = self.get_preferred_size()
    
    # 根据约束调整尺寸
    final_width = min(measured_width, constraints.max_width) if constraints.max_width != float('inf') else measured_width
    final_height = measured_height
    
    # 确保不超过约束
    if constraints.min_width != float('inf'):
        final_width = max(final_width, constraints.min_width)
    if constraints.max_width != float('inf'):
        final_width = min(final_width, constraints.max_width)
    
    self.width = final_width
    self.height = final_height
    
    self._layout_done = True
    return (self.width, self.height)
```

**布局的关键点：**
1. **使用测量缓存**：`_measured_size` 已经在测量阶段更新
2. **应用约束**：尊重父容器传递的布局约束
3. **按层级排序**：先布局父组件，再布局子组件
4. **清除脏标记**：`_layout_dirty = False`

---

### 阶段六：帧末 - 渲染阶段

```python
        # Flutter 风格布局流程：
        # 【注意】布局已经在 flush_layout_updates() 中批量处理
        # 这里只需要确保根组件的位置正确
        for child in self.children:
            if child.visible:
                # ✅ Window 应该给child传递逻辑像素约束
                dpi_scale = self.wm.get_dpi_scale(self.hwnd) if hasattr(self, 'wm') and self.hwnd else 1.0
                
                # 将物理像素转换为逻辑像素
                logical_width = int(self.width / dpi_scale)
                logical_height = int(self.height / dpi_scale)
                
                # 创建约束
                constraints = BoxConstraints(
                    min_width=logical_width,
                    max_width=logical_width,
                    min_height=logical_height,
                    max_height=logical_height
                )
                
                # 如果child有layout方法，调用它来计算布局和滚动
                if hasattr(child, 'layout'):
                    width, height = child.layout(constraints)
                    child.width = width
                    child.height = height
                
                # Window 设置根组件的位置为 (0, 0)
                child.set_bounds(0, 0, width, height)
                
                # 递归渲染子组件
                self._render_component(child, context)
```

**递归渲染：**

```python
def _render_component(self, component: Component, context: IGraphicsContext):
    """递归渲染组件及其子组件"""
    if not component.visible:
        return
    
    # 保存当前状态
    context.save()
    
    try:
        # 应用变换（平移、缩放等）
        if hasattr(component, '_absolute_x') and hasattr(component, '_absolute_y'):
            context.translate(component._absolute_x, component._absolute_y)
        
        # 裁剪到组件边界
        clip_rect = Rect(0, 0, component.width, component.height)
        context.clip_rect(clip_rect)
        
        # 调用组件的 render 方法
        component.render(context)
        
        # 递归渲染子组件
        for child in getattr(component, 'children', []):
            self._render_component(child, context)
        for child in getattr(component, 'children_list', []):
            self._render_component(child, context)
    
    finally:
        # 恢复状态
        context.restore()
```

**Text 组件的 render：**

```python
def render(self, context: IGraphicsContext):
    """渲染文本（支持选择高亮和多行）- 绘制参数由渲染层自动缩放"""
    text_str = str(self.text)
    
    # 根据 text_type 参数获取对应的颜色
    color_map = {
        ComponentType.DEFAULT: DesignTokens.colors.text_regular,
        ComponentType.PRIMARY: DesignTokens.colors.primary,
        ComponentType.SUCCESS: DesignTokens.colors.success,
        ComponentType.WARNING: DesignTokens.colors.warning,
        ComponentType.DANGER: DesignTokens.colors.danger,
        ComponentType.INFO: DesignTokens.colors.info,
    }
    color_hex = color_map.get(self.type, DesignTokens.colors.text_regular)
    
    # ✅ 直接使用逻辑像素，渲染层自动缩放
    font = Font(size=self.font_size, weight=700 if self.bold else 400)
    color_rgb = DesignTokens.colors.to_rgb(color_hex)
    color_obj = Color.from_tuple(color_rgb)
    
    padding_x = 10
    padding_y = 4
    
    # ✅ 如果有选择，先绘制选中区域的背景
    if self.has_selection() and self.selectable:
        start = min(self.selection_start, self.selection_end)
        end = max(self.selection_start, self.selection_end)
        
        # 多行选择支持：计算每个字符的位置
        char_positions = []
        current_y = self.y + padding_y
        char_index = 0
        
        for line_idx, line in enumerate(self._lines):
            if line:
                line_width, line_height = context.measure_text(line, font)
                
                for i, char in enumerate(line):
                    char_before = line[:i]
                    char_width, _ = context.measure_text(char, font)
                    char_start_x, _ = context.measure_text(char_before, font)
                    
                    char_positions.append({
                        'index': char_index,
                        'x': self.x + padding_x + char_start_x,
                        'y': current_y,
                        'width': char_width,
                        'height': line_height
                    })
                    char_index += 1
            else:
                line_height = self.font_size + 8
            
            current_y += line_height
        
        # 找到选中的字符并绘制背景
        for pos in char_positions:
            if start <= pos['index'] < end:
                sel_rect = Rect(pos['x'], pos['y'], pos['width'], pos['height'])
                sel_color = Color.from_tuple(DesignTokens.colors.to_rgb(DesignTokens.colors.primary))
                sel_color = Color(sel_color.r, sel_color.g, sel_color.b, 80)
                context.draw_rectangle(sel_rect, fill_color=sel_color)
    
    # ✅ 渲染多行文本
    current_y = self.y + padding_y
    for line in self._lines:  # ← 使用更新后的 _lines
        if line:
            line_rect = Rect(self.x + padding_x, current_y,
                           self.width - padding_x * 2, self.height)
            
            context.draw_text(line, line_rect, font, color_obj)
            
            _, line_height = context.measure_text(line, font)
        else:
            line_height = self.font_size + 8
        
        current_y += line_height
```

**渲染的关键点：**
1. **使用最新的 _lines**：在测量阶段已更新
2. **逻辑像素**：组件使用逻辑像素，渲染层自动缩放到物理像素
3. **状态保存/恢复**：使用 context.save()/restore() 保证隔离性
4. **递归渲染**：深度优先遍历组件树

---

### 阶段七：双缓冲提交

```python
    finally:
        # 结束绘制
        self.renderer.end_paint(hwnd, context)
        
        # ✅ 清除重绘调度标记（允许下次重绘）
        from .core import Component
        if hwnd in Component._repaint_scheduled:
            Component._repaint_scheduled.discard(hwnd)
        # 重置布局调度标记
        Component._layout_update_scheduled = False
```

**end_paint 实现（Windows）：**

```python
def end_paint(self, window_handle, context: IGraphicsContext):
    """结束绘制（双缓冲，将内存DC复制到屏幕DC）"""
    if window_handle in self._paint_structs:
        ps = self._paint_structs.pop(window_handle)
        
        # 获取客户区大小
        client_rect = wintypes.RECT()
        user32.GetClientRect(window_handle, byref(client_rect))
        width = int(client_rect.right - client_rect.left)
        height = int(client_rect.bottom - client_rect.top)
        
        # 确保宽度和高度为正数
        if width <= 0 or height <= 0:
            user32.EndPaint(window_handle, byref(ps))
            return
        
        # 将内存DC的内容复制到屏幕DC（双缓冲的关键）
        if window_handle in self._memory_dc:
            result = gdi32.BitBlt(
                ctypes.c_void_p(ps.hdc),                      # 目标DC（屏幕）
                ctypes.c_int(0),                              # 目标X
                ctypes.c_int(0),                              # 目标Y
                ctypes.c_int(width),                          # 宽度
                ctypes.c_int(height),                         # 高度
                ctypes.c_void_p(self._memory_dc[window_handle]),  # 源DC（内存）
                ctypes.c_int(0),                              # 源X
                ctypes.c_int(0),                              # 源Y
                0x00CC0020                                    # SRCCOPY
            )
        
        user32.EndPaint(window_handle, byref(ps))
```

**双缓冲的优势：**
1. **消除闪烁**：先在内存 DC 绘制，再一次性复制到屏幕
2. **原子更新**：用户看到的是完整的帧，不会出现中间状态
3. **性能优化**：减少屏幕刷新次数

---

## 全局状态管理

### Component 类级别变量

```python
class Component:
    # 全局脏组件集合（用于批量更新）
    _dirty_components = set()
    _layout_update_scheduled = False
    
    # ✅ 全局需要重绘的窗口集合（用于批量重绘）
    _dirty_windows = set()
    
    # ✅ 重绘调度标记（防止重复调度）
    _repaint_scheduled = set()  # 存储已经调度重绘的窗口 hwnd
```

### 状态生命周期

```
帧开始（WM_PAINT 到达）
    ↓
_dirty_components: 包含所有标记为脏的组件
_repaint_scheduled: 包含需要重绘的窗口 hwnd
    ↓
flush_layout_updates() 执行
    ↓
_dirty_components.clear()  # 清空
    ↓
渲染完成
    ↓
_repaint_scheduled.discard(hwnd)  # 清除当前窗口
_layout_update_scheduled = False  # 重置标记
    ↓
帧结束，准备下一帧
```

---

## 性能优化总结

### 1. 批量化
- ✅ 多个属性变化 → 一次布局计算
- ✅ 多个重绘请求 → 一次 WM_PAINT
- ✅ 多个窗口更新 → 分别调度，互不干扰

### 2. 缓存策略
- ✅ `_measured_size`：缓存文本测量结果
- ✅ `_lines`：缓存分行结果
- ✅ 属性变化时清除缓存，确保数据一致性

### 3. 懒加载
- ✅ 只在需要时测量（has_dirty_components 检查）
- ✅ 只在需要时布局（_layout_dirty 标记）
- ✅ 只在需要时渲染（visible 检查）

### 4. 防重复
- ✅ `_repaint_scheduled`：防止同一窗口重复调度
- ✅ `_layout_update_scheduled`：防止重复标记
- ✅ `if not self._layout_dirty`：防止重复添加到脏集合

---

## 与其他框架对比

| 特性 | Flutter | React | Tiny GUI |
|------|---------|-------|----------|
| **更新触发** | setState | useState/setProps | create_signal setter |
| **批量化** | ✅ Microtask 合并 | ✅ Concurrent Mode | ✅ _repaint_scheduled |
| **脏检查** | ✅ MarkNeedsPaint | ✅ Fiber Tree | ✅ _dirty_components |
| **布局系统** | ✅ Constraint-based | ✅ CSS/Flexbox | ✅ BoxConstraints |
| **渲染时机** | ✅ VSync | ✅ requestAnimationFrame | ✅ WM_PAINT |
| **双缓冲** | ✅ Skia Layer | ✅ Virtual DOM | ✅ Memory DC |
| **缓存策略** | ✅ RenderObject | ✅ Memoization | ✅ _measured_size |

---

## 常见问题与解决方案

### Q1: 为什么 text 更新了但界面没变化？

**原因：** `_measured_size` 和 `_lines` 缓存未清除

**解决：** 在 text setter 中清除缓存
```python
@text.setter
def text(self, value):
    self._text = value
    self._measured_size = None  # ← 清除尺寸缓存
    self._lines = []            # ← 清除分行缓存
    self.mark_layout_dirty()
```

### Q2: 为什么 layout 中不能调用 measure_with_context？

**原因：** layout 方法只接收 `constraints`，没有 `context` 参数

**解决：** 
- Window 在渲染前统一调用 `measure_with_context(context)`
- layout 中使用缓存的 `_measured_size`

### Q3: 如何避免一帧内多次重绘？

**解决：** 使用 `_repaint_scheduled` 防重复
```python
def _trigger_repaint(self):
    hwnd = window.hwnd
    if hwnd in Component._repaint_scheduled:
        return  # ← 已调度，跳过
    Component._repaint_scheduled.add(hwnd)
    window.wm.invalidate_rect(hwnd)
```

### Q4: 布局和渲染的顺序重要吗？

**重要！** 必须先布局后渲染：
1. 布局确定组件的位置和大小
2. 渲染使用这些信息进行绘制
3. 如果顺序颠倒，会使用旧的布局信息

### Q5: 如何获取屏幕刷新率用于动画优化？

**解决：** 使用 `get_refresh_rate()` 方法

```python
from tiny_gui.platform import PlatformWindowManager

# 创建窗口管理器
wm = PlatformWindowManager()

# 获取主显示器刷新率
refresh_rate = wm.get_refresh_rate()
print(f"刷新率: {refresh_rate} Hz")  # 例如: 60 Hz

# 或者获取特定窗口所在显示器的刷新率
hwnd = wm.create_window("Test", 800, 600)
refresh_rate = wm.get_refresh_rate(hwnd)

# 根据刷新率计算动画帧间隔
frame_interval_ms = 1000 / refresh_rate  # 例如: 16.67 ms (60Hz)
fps = refresh_rate  # 例如: 60 FPS
```

**应用场景：**
- **动画系统**：根据刷新率调整动画更新频率
- **性能优化**：高刷新率显示器可以使用更高的帧率
- **多显示器支持**：不同显示器可能有不同的刷新率
- **节能模式**：低刷新率时降低动画复杂度

### Q6: Loading 组件如何实现刷新率自适应？

Loading 组件已经内置了刷新率自适应功能，会自动根据显示器刷新率调整动画更新频率。

**工作原理：**

1. **自动检测刷新率**：
   ```python
   def start_animation(self, hwnd=None):
       # 获取窗口句柄
       if hwnd is None:
           hwnd = self._get_parent_window_hwnd()
       
       # 从父组件链获取窗口管理器
       parent = self.parent
       while parent and not hasattr(parent, 'wm'):
           parent = getattr(parent, 'parent', None)
       
       if parent and hasattr(parent, 'wm'):
           # 获取当前窗口的刷新率
           self._refresh_rate = parent.wm.get_refresh_rate(hwnd)
           # 计算帧间隔（毫秒）：1000ms / 刷新率
           self._frame_interval = max(8, int(1000 / self._refresh_rate))
   ```

2. **动态调整定时器**：
   ```python
   # 使用计算出的帧间隔设置定时器
   self._timer_id = timer_manager.set_timer(on_tick, self._frame_interval)
   ```

3. **不同刷新率的帧间隔**：
   - 60 Hz → 16 ms (约 60 FPS)
   - 120 Hz → 8 ms (约 120 FPS)
   - 144 Hz → 6 ms (约 144 FPS)
   - 最低限制：8 ms（防止过高频率）

**优势：**
- ✅ **流畅性**：在高刷新率显示器上提供更流畅的动画
- ✅ **性能**：在低刷新率显示器上避免不必要的计算
- ✅ **自动化**：无需手动配置，自动适配
- ✅ **跨平台**：基于抽象接口，易于扩展到其他平台

**使用示例：**
```python
from tiny_gui import Loading

# Loading 组件会自动检测刷新率并调整动画
loading = Loading(
    loading=True,
    text="加载中...",
    spinner_size=40
)

# 无需额外配置，动画会自动根据显示器刷新率优化
```

---

## 调试技巧

### 1. 追踪属性更新

在 setter 中添加日志：
```python
@text.setter
def text(self, value):
    print(f"[Text.text.setter] {self._text} -> {value}")
    self._text = value
    self._measured_size = None
    self._lines = []
    self.mark_layout_dirty()
```

### 2. 监控布局更新

在 flush_layout_updates 中添加日志：
```python
@classmethod
def flush_layout_updates(cls):
    if cls._dirty_components:
        print(f"[LAYOUT] 更新 {len(cls._dirty_components)} 个脏组件")
    # ...
```

### 3. 检查渲染调用

在 render 方法中添加日志：
```python
def render(self, context: IGraphicsContext):
    print(f"[RENDER] {type(self).__name__} at ({self.x}, {self.y})")
    # ...
```

---

## 未来优化方向

### 1. 增量渲染
- 只重绘发生变化的区域（invalidation rect）
- 使用脏矩形算法优化 BitBlt

### 2. 虚拟列表
- 只渲染可见区域的组件
- 适用于长列表场景

### 3. WebGPU 后端
- 替代 GDI，使用硬件加速
- 支持更复杂的图形效果

### 4. 动画系统
- 基于帧的动画插值
- 60fps 流畅动画

### 5. 刷新率自适应
- ✅ 已实现 `get_refresh_rate()` 方法
- 根据显示器刷新率调整动画帧率
- 支持多显示器不同刷新率
- ✅ Loading 组件已集成刷新率自适应功能

---

## 总结

Tiny GUI 的渲染流程遵循现代 UI 框架的最佳实践：

1. **响应式驱动**：create_signal → create_effect → 属性更新
2. **批量化处理**：脏标记集合 + 防重复调度
3. **帧同步**：WM_PAINT 作为帧边界
4. **测量-布局-渲染**：严格的三阶段流程
5. **双缓冲**：消除闪烁，保证原子更新

这种架构确保了：
- ✅ **高性能**：避免不必要的计算和绘制
- ✅ **一致性**：所有更新在同一帧内完成
- ✅ **可维护性**：清晰的职责分离
- ✅ **可扩展性**：易于添加新组件和优化策略

---

**文档版本：** v1.0  
**最后更新：** 2026-04-28  
**作者：** Tiny GUI Team
