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
- `src/tiny_gui/ui/core.py` - `_wrap_property_setter`（属性 setter 自动包装与响应式绑定）

---

### 阶段二：属性更新与脏标记

#### 2.1 Text 组件的 text setter

```python
@text.setter
def text(self, value):
    if self._text != value:
        self._text = value
        # ✅ 清除测量缓存和分行缓存，确保下次重新测量
        self._measured_size = None
        self._lines = []
        self.request_layout()   # 布局属性变化 → 标记重新布局
```

**为什么要清除缓存？**
- `_measured_size`：缓存的文本尺寸，text 变化后必须重新测量
- `_lines`：缓存的分行结果，text 变化后必须重新分行
- 如果不清除，render 时会使用旧缓存，导致界面不更新

#### 2.2 请求布局 / 请求重绘

框架提供两个失效入口（对齐 Flutter 的 `markNeedsLayout` / `markNeedsPaint`）：

```python
class Component:
    def request_layout(self):
        """布局属性变化：标记窗口 _needs_layout，同时请求重绘。"""
        if not getattr(self, "_is_mounted", False):
            return
        if (window := self.get_root_window()) and getattr(window, "hwnd", None):
            window._needs_layout = True
            window.invalidate()

    def request_repaint(self):
        """视觉状态变化（颜色、hover 等）：仅请求重绘，跳过布局计算。"""
        if not getattr(self, "_is_mounted", False):
            return
        if (window := self.get_root_window()) and getattr(window, "hwnd", None):
            window.invalidate()
```

**关键点：**
- **未挂载组件为 no-op**：`_is_mounted` 守卫使 `__init__` 阶段调用天然安全
- **窗口级布尔标记**：`_needs_layout` 是一个布尔值，下一帧 `_on_paint` 检查标记后从根组件单次遍历布局（无脏集合遍历）
- **绘制中调用被推迟**：若在 `_on_paint` 期间（`_painting=True`）调用，标记 `_pending_repaint` / `_pending_needs_layout`，帧末统一消费，避免 WM_PAINT 紧循环
- **不立即重绘**：`request_*` 只通过 `Window.invalidate()` → `IRenderer.invalidate()` 异步请求，帧调度统一由 SetTimer→WM_TIMER→WM_PAINT 链路负责

#### 2.3 帧内合并

- 同一帧内任意多个组件调用 `request_repaint()`，最终只触发一次 WM_PAINT（Windows 自动合并无效区域）
- `request_layout()` 同时置位 `_needs_layout`，下一帧布局阶段从根组件单次遍历（Flutter 风格约束驱动布局）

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
        self._needs_layout = True
    
    # 使用平台渲染器开始绘制
    context = self.renderer.begin_paint(hwnd)
    
    try:
        # ✅ 清空背景（theme token 已是 Color 实例，无需 rgb 转换）
        from ..theme import theme_manager
        context.clear(theme_manager.current_theme.bg_container)
        
        # 【关键】布局+测量由 layout() 统一完成
        # 组件在 layout() 中通过 renderer.measure_text() 进行精确测量
        # 无需额外的预测量步骤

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
        # 如果没有测量过，使用估算值作为回退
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
                child.set_bounds_internal(0, 0, width, height)
                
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
    
    finally:
        # 恢复状态
        context.restore()
```

**Text 组件的 render：**

```python
def render(self, context: IGraphicsContext):
    """渲染文本（支持选择高亮和多行）- 绘制参数由渲染层自动缩放"""
    text_str = str(self.text)
    
    # 根据 text_type 参数获取对应的颜色（theme token 已是 Color 实例）
    from ...theme import theme_manager
    t = theme_manager.current_theme
    color_map = {
        ComponentType.DEFAULT: t.text_secondary,
        ComponentType.PRIMARY: t.primary,
        ComponentType.SUCCESS: t.success,
        ComponentType.WARNING: t.warning,
        ComponentType.ERROR: t.error,
        ComponentType.INFO: t.info,
    }
    color_obj = color_map.get(self.type, t.text_secondary)
    
    # ✅ 直接使用逻辑像素，渲染层自动缩放
    font = Font(size=self.font_size, weight=700 if self.bold else 400)
    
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
                sel_color = theme_manager.current_theme.primary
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
    if self._text != value:
        self._text = value
        self._measured_size = None  # ← 清除尺寸缓存
        self._lines = []            # ← 清除分行缓存
        self.request_layout()
```

### Q2: layout 中如何进行文本精确测量？

**解决：** 
- 组件在 `layout()` 中通过 `window.renderer.measure_text()` 进行精确测量
- 测量结果缓存在 `_measured_size` 中供渲染使用

### Q3: 如何避免一帧内多次重绘？

**解决：** 失效请求只做标记，帧调度统一由 Window 负责
```python
# Component.request_repaint()（简化）
def request_repaint(self):
    if not getattr(self, "_is_mounted", False):
        return
    if (window := self.get_root_window()) and getattr(window, "hwnd", None):
        if getattr(window, "_painting", False):
            window._pending_repaint = True   # 绘制中：帧末统一处理
            return
        window.invalidate()                  # 异步请求，Windows 合并无效区域
```

- 任意多次 `request_repaint()` 最终只产生一次 WM_PAINT
- 每帧的重绘调度由 `Window` 的 `_frame_scheduled` 守卫防重复（VSync 驱动模型）
- 绘制周期内的调用记入 `_pending_repaint`，由 `_on_paint` 帧末消费，避免 WM_PAINT 紧循环

### Q4: 布局和渲染的顺序重要吗？

**重要！** 必须先布局后渲染：
1. 布局确定组件的位置和大小
2. 渲染使用这些信息进行绘制
3. 如果顺序颠倒，会使用旧的布局信息

### Q5: 如何获取屏幕刷新率用于动画优化？

**解决：** 使用窗口/系统的刷新率查询接口

```python
from tiny_gui.ui import Window
from tiny_gui.platform import get_system

# 窗口所在显示器的刷新率（IWindow.get_refresh_rate）
win = Window(title="Test", width=800, height=600)
refresh_rate = win.get_refresh_rate()
print(f"刷新率: {refresh_rate} Hz")  # 例如: 60 Hz

# 多显示器场景：进程级枚举显示器（ISystem.get_monitors，含 refresh_rate 字段）
for monitor in get_system().get_monitors():
    print(monitor.name, monitor.refresh_rate)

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
from tiny_gui.ui import Loading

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

在 setter 中添加日志（统一使用 `core.logger`，禁止 `print`）：
```python
from ...core.logger import logger

@text.setter
def text(self, value):
    if self._text != value:
        logger.debug("[Text.text] %r -> %r", self._text, value)
        self._text = value
        self._measured_size = None
        self._lines = []
        self.request_layout()
```

### 2. 监控布局更新

在 `Window._on_paint` 的布局阶段加日志（见 `ui/window.py` 的 perf 统计分支）：
```python
if self._needs_layout:
    logger.debug("[LAYOUT] relayout from root")
    self.layout(BoxConstraints.tight(self.width, self.height))
    self._needs_layout = False
```

### 3. 检查渲染调用

在 render 方法中添加日志：
```python
def render(self, context: IGraphicsContext):
    logger.debug("[RENDER] %s at (%.1f, %.1f)", type(self).__name__, self.offset_x, self.offset_y)
    # ...
```

> **提示**：临时排查可使用 `TINY_GUI_BACKEND=headless` + `HeadlessRunner.pump_frame()`，
> 直接断言 `ctx.texts()` / `ctx.rects()` / `ctx.method_count(...)`，无需启动真实窗口。

---

## 现状与扩展方向

### 已实现

- ✅ **Direct2D 硬件加速渲染**（Windows 7+，DC Render Target + GDI 互操作）
- ✅ **Headless 测试后端**（`TINY_GUI_BACKEND=headless`，同接口契约参数化测试）
- ✅ **局部重绘**（`IRenderer.invalidate(rect)`，异步帧调度合并无效区域）
- ✅ **虚拟列表**（ListView / GridView `item_extent` 虚拟化，P1-1）
- ✅ **动画系统**（VSync 驱动帧调度 + 隐式动画 `AnimatedProps`，见 `GUIDE_animation.md`）
- ✅ **刷新率自适应**（`get_refresh_rate()`，60/120/144Hz）
- ✅ **图像多格式解码**（WIC：PNG/JPEG/BMP/GIF/TIFF）与图像缓存
- ✅ **文本装饰线**（`Font.underline` / `Font.strikeout`）

### 待扩展

- ❌ **macOS / Linux 后端**（实现 `ISystem` / `IWindow` / `IRenderer` 并接入一致性矩阵）
- ❌ **混合模式 / 真高斯模糊**（当前阴影、发光、毛玻璃为径向渐近似）
- ❌ **离屏渲染 / 像素读回**（截图、导出等场景）
- ❌ **图像源矩形 / 九宫格**（`draw_image` 目前只能整图缩放）

> 渲染接口的完整能力矩阵与已知限制见 [RENDERING_QUICK_REFERENCE.md](RENDERING_QUICK_REFERENCE.md)。

---

## 总结

Tiny GUI 的渲染流程遵循现代 UI 框架的最佳实践：

1. **响应式驱动**：create_signal → create_effect → 属性更新
2. **失效合并**：窗口级脏标记 + 帧调度防重复
3. **帧同步**：WM_TIMER（VSync）→ WM_PAINT 作为帧边界
4. **测量-布局-渲染**：严格的三阶段流程（Flutter 风格单次约束布局）
5. **双缓冲**：消除闪烁，保证原子更新

这种架构确保了：
- ✅ **高性能**：避免不必要的计算和绘制
- ✅ **一致性**：所有更新在同一帧内完成
- ✅ **可维护性**：清晰的职责分离
- ✅ **可扩展性**：抽象接口 + 一致性矩阵，易于添加新后端与组件

---

**文档版本：** v2.0  
**最后更新：** 2026-09-19  
**作者：** Tiny GUI Team
