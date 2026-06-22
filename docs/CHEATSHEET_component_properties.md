# 组件核心属性速查表

## 🎯 快速开始

```python
from tiny_gui import Button

# 最简单的用法
button = Button(
    text="点击我",
    id="my_button",           # 标识
    opacity=0.8,              # 透明度
    tooltip="这是一个按钮",    # 提示
    on_click=lambda: print("clicked")  # 事件
)
```

---

## 📋 属性分类速查

### 🔖 标识（2个）
```python
id="unique_id"                # 唯一标识
name="ComponentName"          # 调试名称
```

### 🎨 样式（4个）
```python
opacity=0.5                   # 透明度 0.0-1.0
rotation=1.57                 # 旋转（弧度）π/2 = 90°
scale_x=1.5                   # X轴缩放
scale_y=1.5                   # Y轴缩放
```

### ♿ 辅助（3个）
```python
tooltip="提示信息"             # 悬停提示
tab_index=1                   # Tab顺序
accessible_label="朗读文本"    # 无障碍标签
```

### 📐 布局（4个）
```python
min_width=100                 # 最小宽度
max_width=500                 # 最大宽度
min_height=50                 # 最小高度
max_height=300                # 最大高度
```

### 📚 浮层（1个）
```python
layer_name='modal'           # 浮层语义层级（自动推断 opaque）
```

### 💾 数据（1个）
```python
data={"key": "value"}         # 自定义数据字典
```

### ⚡ 事件（7个）
```python
on_click=lambda: ...          # 点击
on_hover_enter=lambda: ...    # 鼠标进入
on_hover_leave=lambda: ...    # 鼠标离开
on_focus=lambda: ...          # 获得焦点
on_blur=lambda: ...           # 失去焦点
on_key_down=lambda e: ...     # 按键按下
on_key_up=lambda e: ...       # 按键释放
```

---

## 🔥 常用组合

### 1. 标准按钮
```python
Button(
    text="提交",
    id="submit_btn",
    type="primary",
    on_click=handle_submit
)
```

### 2. 帮助按钮
```python
Button(
    text="?",
    tooltip="点击查看帮助",
    accessible_label="帮助按钮",
    size="small"
)
```

### 3. 半透明遮罩
```python
Container(
    opacity=0.5,
    layer_name='modal',
    children=[...]
)
```

### 4. 带数据的列表项
```python
ListItem(
    text=item["name"],
    data={"id": item["id"], "type": item["type"]},
    on_click=lambda: handle_item(item.data["id"])
)
```

### 5. 响应式透明度
```python
from tiny_gui.core.reactive import create_signal, create_effect

opacity_sig = create_signal(1.0)
button = Button(text="淡入淡出", opacity=opacity_sig.get())

create_effect(lambda: setattr(button, 'opacity', opacity_sig.get()))
```

---

## ⚠️ 注意事项

### ✅ 已完全支持
- `id`, `name` - 元数据存储
- `data` - 自定义数据
- `on_*` - 事件回调（需组件实现）
- `layer_name` - 浮层语义层级

### 🚧 部分支持
- `opacity` - 需要渲染器实现
- `tooltip` - 需要 Window 层实现
- `tab_index` - 需要焦点管理器实现

### 🔮 计划中
- `rotation` - 变换矩阵支持
- `scale_x/scale_y` - 变换矩阵支持
- `accessible_label` - 屏幕阅读器集成
- `min/max_*` - 布局约束集成

---

## 🔍 查找组件

```python
def find_by_id(component: Component, target_id: str) -> Optional[Component]:
    """递归查找组件"""
    if component.id == target_id:
        return component
    for child in component.children:
        result = find_by_id(child, target_id)
        if result:
            return result
    return None

# 使用
button = find_by_id(window, "submit_btn")
```

---

## 📊 优先级规则

1. **响应式绑定** > 静态值
2. **layout() 计算** > min/max 约束  
3. **BoxConstraints** > 组件属性

---

## 💡 最佳实践

### ✅ 推荐
```python
# 使用 id 便于测试
button = Button(id="submit_btn", ...)

# 使用 data 存储上下文
button.data = {"user_id": 123}

# 使用 on_click 简化代码
Button(on_click=lambda: print("clicked"))
```

### ❌ 避免
```python
# 不要过度嵌套 data
button.data = {"a": {"b": {"c": "deep"}}}  # ❌

# 不要硬编码魔法数字
button.layer_name = 'unknown_level'  # ❌

# 不要忘记清理
button.on_click = lambda: ...  # ✅ 自动管理
```

---

## 📖 更多信息

- 完整文档：`docs/GUIDE_component_properties.md`
- 示例代码：`examples/demo_component_properties.py`
- 单元测试：`tests/test_component_properties.py`
- 更新总结：`docs/UPDATE_component_properties_summary.md`
