# Button 组件使用指南

## 概述

Button 是 Tiny GUI 中最常用的交互组件之一，支持多种样式、状态和响应式特性。

## 基础用法

```python
from tiny_gui.ui import Button

# 创建普通按钮
btn = Button(text="点击我", type="primary")

# 带点击事件
btn = Button(
    text="提交",
    type="success",
    on_click=lambda: print("按钮被点击")
)
```

## 参数说明

### 基本参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `text` | `str` 或 `ReactiveValue` | `"Button"` | 按钮文本（支持响应式） |
| `type` | `str` | `"default"` | 按钮类型：`default`, `primary`, `success`, `warning`, `danger`, `info` |
| `on_click` | `Callable` | `None` | 点击回调函数 |
| `enabled` | `bool` 或 `ReactiveValue` | `True` | 是否启用（**支持响应式**） |

### 样式参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `height` | `int` | `40` | 按钮高度（逻辑像素） |
| `padding_x` | `int` | `20` | 左右内边距 |
| `font_size` | `int` | `14` | 字体大小 |
| `border_radius` | `int` | `4` | 圆角半径 |

## 启用/禁用状态

### 静态禁用

```python
# 创建时禁用
disabled_btn = Button(
    text="不可点击",
    type="primary",
    enabled=False
)
```

### 动态切换

```python
# 运行时修改状态
btn.enabled = False  # 禁用
btn.enabled = True   # 启用
```

### 响应式禁用 ⭐

Button 的 `enabled` 参数支持响应式 Signal，可以自动根据状态变化更新 UI：

```python
from tiny_gui.core.reactive_enhanced import Signal
from tiny_gui.ui import Button, Column, Text

# 创建响应式信号
is_form_valid = Signal(False)

# 创建响应式按钮
submit_btn = Button(
    text="提交表单",
    type="primary",
    enabled=is_form_valid,  # ✅ 使用 Signal
    on_click=lambda: print("表单提交！")
)

# 当表单验证通过时，按钮自动启用
def validate_form():
    # ... 验证逻辑
    is_form_valid.value = True  # ✅ 按钮自动变为启用状态

# 在某个地方调用验证
validate_form()
```

#### 响应式优势

1. **自动更新**：Signal 值变化时，按钮自动更新启用状态和视觉效果
2. **声明式编程**：无需手动调用 `btn.enabled = xxx`
3. **状态同步**：多个组件可以共享同一个 Signal，保持状态一致

#### 完整示例

```python
from tiny_gui.ui import Button, Window, Column, Text, Input
from tiny_gui.core.reactive_enhanced import Signal

# 创建响应式状态
username = Signal("")
is_submit_enabled = Signal(False)

def on_username_change(value):
    """用户名变化时检查是否启用提交按钮"""
    is_submit_enabled.value = len(value.strip()) >= 3

# UI 组件
username_input = Input(
    placeholder="请输入用户名（至少3个字符）",
    value=username,
    on_change=on_username_change
)

submit_button = Button(
    text="提交",
    type="primary",
    enabled=is_submit_enabled,  # ✅ 响应式控制
    on_click=lambda: print(f"提交用户: {username.value}")
)

status_text = Text(
    text="按钮已禁用",
    type="danger"
)

# 监听状态变化
is_submit_enabled.subscribe(lambda v: setattr(status_text, 'text', 
    "按钮已启用 ✓" if v else "按钮已禁用"))

# 创建窗口
ui = Column(
    children=[
        Text(text="响应式表单", font_size=20, bold=True),
        username_input,
        submit_button,
        status_text,
    ],
    spacing=15,
    padding=40
)

window = Window(title="响应式按钮示例", width=500, height=300, child=ui)
window.run()
```

## 按钮类型

```python
# 默认按钮
Button(text="Default", type="default")

# 主要按钮
Button(text="Primary", type="primary")

# 成功按钮
Button(text="Success", type="success")

# 警告按钮
Button(text="Warning", type="warning")

# 危险按钮
Button(text="Danger", type="danger")

# 信息按钮
Button(text="Info", type="info")
```

## 自定义样式

```python
# 大按钮
Button(
    text="大按钮",
    type="primary",
    height=50,
    font_size=18,
    padding_x=30
)

# 小按钮
Button(
    text="小按钮",
    type="default",
    height=30,
    font_size=12,
    padding_x=15
)

# 圆角按钮
Button(
    text="圆角按钮",
    type="success",
    border_radius=20
)
```

## 响应式文本

Button 的 `text` 参数也支持响应式：

```python
from tiny_gui.core.reactive_enhanced import Signal

counter = Signal(0)

# 按钮文本会随 counter 自动更新
counter_btn = Button(
    text=counter,  # ✅ 响应式文本
    type="primary",
    on_click=lambda: counter.set(counter.value + 1)
)
```

## 最佳实践

### 1. 表单提交按钮

```python
# 使用响应式控制提交按钮状态
form_data = {...}
is_form_complete = Signal(False)

def check_form():
    is_form_complete.value = all(form_data.values())

submit_btn = Button(
    text="提交",
    type="primary",
    enabled=is_form_complete,
    on_click=submit_form
)
```

### 2. 异步操作按钮

```python
# 防止重复提交
is_loading = Signal(False)

async def handle_submit():
    is_loading.value = True
    try:
        await api_call()
    finally:
        is_loading.value = False

submit_btn = Button(
    text="提交",
    type="primary",
    enabled=~is_loading,  # 加载时禁用
    on_click=handle_submit
)
```

### 3. 权限控制

```python
# 根据用户权限控制按钮
user_role = Signal("guest")

can_edit = Signal(False)
user_role.subscribe(lambda role: can_edit.set(role in ["admin", "editor"]))

edit_btn = Button(
    text="编辑",
    type="primary",
    enabled=can_edit,
    on_click=open_editor
)
```

## 注意事项

1. **禁用状态的视觉反馈**：禁用的按钮会显示为灰色，无法响应鼠标事件
2. **响应式性能**：避免频繁修改 Signal 值，可能导致不必要的重绘
3. **状态清理**：从启用变为禁用时，会自动清除 hover 和 pressed 状态
4. **兼容性**：`enabled` 参数同时支持布尔值和 ReactiveValue，向后兼容

## 相关组件

- [Input](./input.md) - 输入框组件
- [Switch](./switch.md) - 开关组件
- [Checkbox](./checkbox.md) - 复选框组件

## 示例代码

查看完整示例：
- [test_button_enabled.py](../../tests/test_button_enabled.py) - 基础 enabled 测试
- [test_button_enabled_reactive.py](../../tests/test_button_enabled_reactive.py) - 响应式 enabled 测试
- [demo_router.py](../../examples/demo_router.py) - 路由系统中的实际应用
