# Z轴管理系统使用指南

## 概述

Z轴管理系统用于控制组件的堆叠顺序，确保不同层级的UI元素正确显示。系统基于主题中的Z-Index令牌，提供统一的层级管理。

## 核心概念

### Z-Index层级结构

```
Z_INDEX_BASE (2000)         - 基础层级
Z_INDEX_DROPDOWN (2100)     - 下拉菜单
Z_INDEX_STICKY (2200)       - 吸顶元素
Z_INDEX_FIXED (2300)        - 固定定位
Z_INDEX_MODAL (2400)        - 模态框
Z_INDEX_POPOVER (2500)      - 气泡卡片
Z_INDEX_TOOLTIP (2600)      - 文字提示
Z_INDEX_NOTIFICATION (2700) - 通知
Z_INDEX_LOADING (2800)      - 加载遮罩
Z_INDEX_MESSAGE (2900)      - 消息提示
```

**原则：** Z-Index值越大，组件越靠上（最后渲染）。

## 使用方法

### 1. 自动注册（推荐）

Window组件会自动将带有`zindex_manager`属性的子组件注册到Z轴管理器：

```python
from tiny_gui.ui import Window
from tiny_gui.ui.feedback import Message, Notification

# 创建窗口
window = Window(title="示例", width=800, height=600)

# 创建反馈组件（自带Z轴管理）
message = Message()
notification = Notification()

# 添加到窗口（自动注册到Z轴）
window.add_child(message)
window.add_child(notification)

# 渲染时会按Z-Index排序：Message(2900) > Notification(2700)
```

### 2. 手动注册

对于自定义组件，可以手动注册到Z轴管理器：

```python
from tiny_gui.core import ZIndexManager
from tiny_gui.theme.tokens import ZIndexTokens

# 获取窗口的Z轴管理器
zmanager = window.zindex_manager

# 注册组件到指定层级
custom_component = MyComponent()
zmanager.register_component(custom_component, z_index=ZIndexTokens.Z_INDEX_MODAL)

# 或使用层级名称
zmanager.register_component(custom_component, layer_name='modal')
```

### 3. 动态调整层级

```python
# 将组件移到同层级的最前面（最后渲染）
zmanager.move_to_front(component)

# 将组件移到同层级的最后面（最先渲染）
zmanager.move_to_back(component)

# 获取组件的Z-Index
z_index = zmanager.get_z_index(component)

# 取消注册
zmanager.unregister_component(component)
```

## Message组件的多消息支持

Message组件现在支持同时显示多条消息，新消息排列在旧消息下面：

```python
from tiny_gui.ui.feedback import Message

# 创建消息组件（最多同时显示5条）
message = Message(max_count=5, spacing=10)

# 快速显示多条消息
message.success("第一条消息")
message.warning("第二条消息")
message.error("第三条消息")
message.info("第四条消息")

# 效果：
# ✅ 第一条消息 (y=20)
# ⚠️ 第二条消息 (y=104)
# ❌ 第三条消息 (y=188)
# ℹ️ 第四条消息 (y=272)

# 当第一条消息消失后，后面的消息会自动上移
```

### 消息队列机制

- **active_messages**: 当前显示的消息列表（最多max_count条）
- **pending_messages**: 等待显示的消息队列
- 当active_messages满时，新消息加入pending队列
- 当某条消息关闭时，从pending队列取出一条显示

## 最佳实践

### 1. 使用主题令牌

始终使用主题中定义的Z-Index令牌，不要硬编码数值：

```python
# ✅ 正确
from tiny_gui.theme.tokens import ZIndexTokens
z_index = ZIndexTokens.Z_INDEX_MESSAGE

# ❌ 错误
z_index = 2900  # 硬编码
```

### 2. 合理的层级分配

根据组件的功能选择合适的层级：

```python
# 对话框 - 模态层级
dialog_zindex = ZIndexTokens.Z_INDEX_MODAL

# 工具提示 - 提示层级
tooltip_zindex = ZIndexTokens.Z_INDEX_TOOLTIP

# 加载遮罩 - 最高层级之一
loading_zindex = ZIndexTokens.Z_INDEX_LOADING
```

### 3. 避免层级冲突

同一层级的组件按添加顺序渲染，后添加的在上层。如果需要精确控制，使用`move_to_front()`或`move_to_back()`。

## 架构优势

1. **统一管理**: 所有组件的层级由ZIndexManager集中管理
2. **主题驱动**: 使用主题令牌，保持设计一致性
3. **自动排序**: Window渲染时自动按Z-Index排序
4. **灵活扩展**: 可以轻松添加新的层级或调整现有层级
5. **多消息支持**: Message等组件可以优雅地处理多个实例

## 示例代码

完整示例请参考 `tests/test_feedback_components.py`

```python
from tiny_gui.ui import Window, Column, Button, Text
from tiny_gui.ui.feedback import Message, Notification, Dialog

# 创建窗口和反馈组件
window = Window(title="Z轴示例", width=800, height=600)
message = Message(max_count=3)
notification = Notification(max_count=3)
dialog = Dialog(title="提示", content="这是一个对话框")

# 构建UI
content = Column(children=[
    Text(text="Z轴管理示例"),
    Button(text="显示消息", on_click=lambda: message.success("操作成功")),
    Button(text="显示通知", on_click=lambda: notification.info("通知", "这是一条通知")),
    Button(text="显示对话框", on_click=dialog.show),
])

# 添加所有组件到窗口（自动注册Z轴）
window.add_child(content)
window.add_child(message)      # Z=2900
window.add_child(notification) # Z=2700
window.add_child(dialog)       # Z=2400

# 运行
window.run()
```

渲染顺序（从下到上）：
1. content (基础层级)
2. dialog (2400)
3. notification (2700)
4. message (2900) - 最顶层
