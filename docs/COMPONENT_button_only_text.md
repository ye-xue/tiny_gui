# Button 纯文本按钮功能说明

## 概述

Button 组件新增了 `only_text` 参数，用于创建纯文本按钮（Text Button）。纯文本按钮在正常状态下无边框、无背景，仅在悬停和按下时显示轻微的背景色提示。

## 使用方法

### 基本用法

```python
from tiny_gui.ui import Button

# 创建纯文本按钮
button = Button(
    text="点击我",
    type="primary",
    only_text=True,  # 启用纯文本模式
    on_click=lambda: print("按钮被点击")
)
```

### 不同类型的纯文本按钮

```python
# Primary 类型
Button(text="主要操作", type="primary", only_text=True)

# Success 类型
Button(text="成功", type="success", only_text=True)

# Warning 类型
Button(text="警告", type="warning", only_text=True)

# Danger 类型
Button(text="危险", type="danger", only_text=True)

# Info 类型
Button(text="信息", type="info", only_text=True)
```

### 与普通按钮对比

```python
from tiny_gui.ui import Row, SizedBox

Row(
    children=[
        # 普通按钮：有背景和边框
        Button(text="普通按钮", type="primary"),
        
        SizedBox(width=20),
        
        # 纯文本按钮：无边框、无背景
        Button(text="纯文本按钮", type="primary", only_text=True),
    ]
)
```

## 视觉效果

### 正常状态
- **无边框**
- **无背景**
- 仅显示文字，文字颜色为按钮类型的主题色

### 悬停状态
- 显示极浅的背景色（约10%透明度效果）
- 文字颜色保持为主题色
- 仍然无边框

### 按下状态
- 显示稍深的背景色（约20%透明度效果）
- 文字颜色保持为主题色
- 仍然无边框

### 禁用状态
- 灰色文字（使用 `text_placeholder` 颜色）
- 无背景
- 无边框

## 适用场景

1. **工具栏按钮**：多个操作按钮并排显示，减少视觉干扰
   ```python
   Row(
       children=[
           Button(text="保存", type="primary", only_text=True),
           Button(text="编辑", type="primary", only_text=True),
           Button(text="删除", type="danger", only_text=True),
       ]
   )
   ```

2. **次要操作**：与主要按钮配合使用，突出主次关系
   ```python
   Row(
       children=[
           Button(text="确认", type="primary"),  # 主要操作
           SizedBox(width=10),
           Button(text="取消", type="default", only_text=True),  # 次要操作
       ]
   )
   ```

3. **链接式按钮**：类似超链接的交互效果
   ```python
   Button(text="查看更多", type="primary", only_text=True)
   ```

4. **表格操作列**：每行数据的操作按钮
   ```python
   Row(
       children=[
           Button(text="编辑", type="primary", only_text=True),
           Button(text="删除", type="danger", only_text=True),
       ]
   )
   ```

## 完整示例

```python
from tiny_gui.ui import Window, Column, Row, Text, Button, Padding, SizedBox

def create_window():
    content = Column(
        children=[
            Text(text="纯文本按钮示例", font_size=20, bold=True),
            SizedBox(height=20),
            
            # 工具栏示例
            Text(text="工具栏：", font_size=14),
            Row(
                children=[
                    Button(text="新建", type="primary", only_text=True),
                    Button(text="打开", type="primary", only_text=True),
                    Button(text="保存", type="primary", only_text=True),
                    SizedBox(width=20),
                    Button(text="删除", type="danger", only_text=True),
                ]
            ),
            
            SizedBox(height=20),
            
            # 对话框按钮示例
            Text(text="对话框按钮：", font_size=14),
            Row(
                children=[
                    Button(text="确认", type="primary"),
                    SizedBox(width=10),
                    Button(text="取消", type="default", only_text=True),
                ]
            ),
        ],
        spacing=10
    )
    
    window = Window(
        title="纯文本按钮示例",
        width=600,
        height=400,
        child=Padding(padding=20, child=content)
    )
    
    return window

if __name__ == "__main__":
    window = create_window()
    window.run()
```

## 技术实现

- **参数名**：`only_text` (bool)
- **默认值**：`False`（保持向后兼容）
- **渲染逻辑**：
  - 正常状态：不绘制背景和边框
  - 悬停状态：绘制极浅色背景（10%透明度效果）
  - 按下状态：绘制稍深色背景（20%透明度效果）
  - 禁用状态：灰色文字，无背景无边框

## 注意事项

1. 纯文本按钮仍然会响应鼠标事件（悬停、点击）
2. 支持所有按钮类型（primary, success, warning, danger, info）
3. 支持响应式的 `enabled` 属性
4. 与其他按钮可以混合使用，形成视觉层次
