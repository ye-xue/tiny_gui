# h 函数使用指南

## 🎯 概述

`h` 函数是 Tiny GUI 提供的声明式 UI 构建工具，支持**混合使用**普通组件和响应式组件。

### 核心特性

1. **自动识别响应式属性**：检测 getter 函数并建立订阅
2. **支持普通组件对象**：children 可以直接传入普通组件实例
3. **细粒度更新**：只更新变化的组件
4. **灵活的使用方式**：可以全部用 h，也可以只在需要的地方用 h
5. **组件自治原则**：h 函数不依赖具体组件的实现细节，通过统一的 `on_property_update` 钩子处理属性更新

---

## 🏗️ 架构设计

### 组件基类提供统一接口

Tiny GUI 采用**组件自治**的设计原则：

```python
# Component 基类提供 on_property_update 方法
class Component:
    def on_property_update(self, prop_name: str, old_value: Any, new_value: Any):
        """
        属性更新时调用（可选重写）
        
        默认实现：标记布局为脏并触发重绘
        """
        if hasattr(self, 'mark_layout_dirty'):
            self.mark_layout_dirty()
        
        if hasattr(self, '_trigger_repaint'):
            self._trigger_repaint()
```

### Text 组件的特殊处理

Text 组件重写了 `on_property_update` 来处理缓存清理：

```python
class Text(Component):
    def on_property_update(self, prop_name: str, old_value: Any, new_value: Any):
        # 如果是 text 属性变化，清除测量缓存
        if prop_name == 'text':
            self._measured_size = None
            self._lines = []
        
        # 调用父类的默认实现
        super().on_property_update(prop_name, old_value, new_value)
```

### h 函数的职责

h 函数只需要调用统一的接口，不需要知道具体组件的实现：

```python
def _update_component_prop(instance, prop_name, getter):
    new_value = getter()
    old_value = getattr(instance, prop_name, None)
    
    if new_value == old_value:
        return
    
    # 更新属性
    setattr(instance, prop_name, new_value)
    
    # ✅ 调用组件的属性更新钩子（由组件自己决定如何处理）
    if hasattr(instance, 'on_property_update'):
        instance.on_property_update(prop_name, old_value, new_value)
```

### 架构优势

1. **✅ 解耦**：h 函数不依赖具体组件的实现细节
2. **✅ 可扩展**：新组件只需重写 `on_property_update` 即可支持响应式
3. **✅ 单一职责**：每个组件自己管理自己的更新逻辑
4. **✅ 开闭原则**：对扩展开放，对修改关闭

---

## 📚 基本用法

### 方式 1: 全部使用 h 函数

```python
from tiny_gui import h
from tiny_gui.core import create_signal
from tiny_gui.ui import Window, Column, Text, Button

count, set_count = create_signal(0)

window = h(Window,
    title="Counter",
    width=400,
    height=300,
    children=[
        h(Column,
            padding=20,
            children=[
                h(Text, text=count),  # ✅ 响应式
                h(Button, 
                    text="+1",
                    on_click=lambda: set_count(count() + 1)
                )
            ]
        )
    ]
)

window.run()
```

### 方式 2: 混合使用（推荐）⭐

```python
from tiny_gui import h
from tiny_gui.core import create_signal
from tiny_gui.ui import Window, Column, Text, Button

count, set_count = create_signal(0)

window = h(Window,
    title="Counter",
    width=400,
    height=300,
    children=[
        # ✅ 直接使用普通 Column 组件
        Column(
            padding=20,
            children=[
                # ✅ 普通文本不需要 h
                Text(text="计数器"),
                
                # ✅ 只有需要响应式的才用 h
                h(Text, text=count),
                
                # ✅ 普通按钮不需要 h
                Button(
                    text="+1",
                    on_click=lambda: set_count(count() + 1)
                )
            ]
        )
    ]
)

window.run()
```

### 方式 3: 最小化 h 使用

```python
from tiny_gui import h
from tiny_gui.core import create_signal
from tiny_gui.ui import Window, Column, Text, Button

count, set_count = create_signal(0)

window = h(Window,
    title="Counter",
    width=400,
    height=300,
    children=[
        Column(
            padding=20,
            children=[
                Text(text="计数器"),
                
                # ✅ 只对响应式属性用 h
                h(Text, text=count),
                
                Button(text="+1", on_click=lambda: set_count(count() + 1))
            ]
        )
    ]
)

window.run()
```

---

## 💡 最佳实践

### 什么时候用 h 函数？

✅ **需要用 h 的情况**：
- 组件有响应式属性（getter 函数）
- 需要自动订阅数据变化

❌ **不需要用 h 的情况**：
- 组件所有属性都是静态值
- 组件没有响应式数据

### 示例对比

```python
# ❌ 不推荐：不必要的 h 调用
h(Column,
    children=[
        h(Text, text="Hello"),  # 静态文本，不需要 h
        h(SizedBox, height=10),  # 静态尺寸，不需要 h
        h(Button, text="Click"),  # 静态按钮，不需要 h
    ]
)

# ✅ 推荐：只在需要的地方用 h
Column(
    children=[
        Text(text="Hello"),  # 静态文本
        SizedBox(height=10),  # 静态尺寸
        h(Text, text=count),  # ✅ 响应式文本，需要 h
        Button(text="Click"),  # 静态按钮
    ]
)
```

---

## 🔧 工作原理

### h 函数的处理流程

1. **检测属性类型**：
   - 如果是 callable 且不是事件处理器 → 响应式属性
   - 其他情况 → 普通属性

2. **创建组件实例**：
   - 先用普通值创建组件
   - 为每个响应式属性创建 effect 订阅

3. **处理 children**：
   - 如果是 Component 实例 → 直接添加
   - 如果是 h() 返回的组件 → 直接添加
   - 支持嵌套列表

### 响应式更新机制

```python
# 当 count 变化时：
set_count(10)

# h 函数创建的 effect 会自动执行：
# 1. 获取新值：new_value = count()  # 10
# 2. 更新组件属性：text_component.text = 10
# 3. 清除测量缓存（Text 组件）
# 4. 标记布局为脏
# 5. 触发重绘
```

---

## 📝 完整示例

查看 `examples/demo_h_mixed.py` 了解三种不同的使用方式。

运行示例：
```bash
python examples/demo_h_mixed.py
```

---

## ⚠️ 注意事项

1. **事件处理器不会被当作响应式**：`on_click`、`on_change` 等以 `on_` 开头的属性会被正确识别为事件处理器

2. **Text 组件的特殊处理**：当 text 属性更新时，会自动清除测量缓存以确保正确重新布局

3. **性能考虑**：只在真正需要响应式的地方使用 h，避免不必要的订阅开销

4. **类型安全**：h 函数会保持完整的类型提示，IDE 可以提供智能补全
