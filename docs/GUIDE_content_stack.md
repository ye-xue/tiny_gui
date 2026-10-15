# 窗口内容栈（Z 轴管理器）使用指南

## 概述

窗口内容栈（`ContentStack`，`window.content_stack`）是窗口**全部内容**的 Z 轴管理器：基础内容与浮层统一注册为栈内条目（`ContentEntry`），栈顺序即渲染顺序、命中顺序与视觉组归因的唯一权威。

> 命名说明：原 `OverlayStack` / `OverlayEntry` / `overlay_stack` 已全面更名为 `ContentStack` / `ContentEntry` / `content_stack`——它管理的是窗口全部内容，浮层只是其中的浮层区。

## 核心概念

### 窗口内容模型（内容区 + 浮层区）

```
ContentStack（窗口内容栈）
├── 浮层区（overlay，在上；按 push/insert 顺序）
│     modal / popover / tooltip / notification / loading / message / fullscreen …
└── 内容区（base，恒在最底；按注册顺序）
      应用根组件 / Drawer / 其他 window.add_child 的内容
```

- **内容区（base）**：窗口基础内容；由 `window.add_child()` / `insert_child()` / `replace_child()` 自动注册（`layer_name="base"`）；恒位于浮层区之下、恒为非 opaque；挂载时序由组件树统一管理
- **浮层区（overlay）**：Modal、Tooltip、Popover、Dropdown 等浮层；浮层组件挂载时自动注册（`_overlay_layer_name` 声明），也可 `push()` / `insert()` 手动推入；入栈即挂载

**不变量：**

1. 每个窗口子组件有且仅有一条条目（`Window` 的 add/insert/replace/remove/clear/swap 自动维护同步）
2. 内容区条目恒在浮层区之下：`insert` / `push` / `move_to_front` / `move_to_back` / `reorder` 均按条目所属分区归一化位置
3. 渲染分区由 Window 派生：内容区 → `BASE_LAYER`；每个浮层条目 → 独立视觉组（行为与视觉组机制见 `docs/GUIDE_rendering.md` / AGENTS §7）

### 栈模型规则

与传统的 Z-Index 数值管理不同，内容栈采用**栈顺序**决定层级：

- **栈顺序 = 渲染顺序**：后入栈的内容渲染在上面
- **opaque 标志控制事件穿透**：`opaque=True` 的浮层阻止事件到达下层
- **语义层级名称**：`layer_name` 自动推断 `opaque` 默认值（`base` = 内容区）

### 语义层级

```
layer_name       opaque 默认值    说明
────────────────────────────────────────────
base             False           内容区（窗口基础内容，恒在浮层区之下）
dropdown         False           下拉菜单
sticky           False           吸顶元素
fixed            False           固定定位
modal            True            模态框（阻止事件穿透）
popover          False           气泡卡片
tooltip          False           文字提示
notification     False           通知
loading          True            加载遮罩（阻止事件穿透）
message          False           消息提示
fullscreen       True            全屏覆盖（阻止事件穿透）
```

**原则：** `opaque=True` 的浮层会阻止事件穿透到下层，适用于模态框、加载遮罩等需要独占交互的场景。

## 使用方法

### 1. 基础内容（内容区，自动注册）

```python
from tiny_gui.ui import Window, Column, Text

window = Window(title="示例", width=800, height=600)

# add_child 自动注册内容区条目（layer_name="base"），无需任何额外操作
window.add_child(Column(children=[Text(text="应用内容")]))
```

### 2. 浮层自动注册（推荐）

反馈组件（Modal、Tooltip、Popover、Message、Notification 等）挂载时自动注册到浮层区：

```python
from tiny_gui.ui import Window
from tiny_gui.ui.feedback import Message, Notification

# 创建窗口
window = Window(title="示例", width=800, height=600)

# 创建反馈组件（挂载时自动注册到浮层区）
message = Message()
notification = Notification()

# 添加到窗口
window.add_child(message)
window.add_child(notification)

# 渲染时按栈顺序排列，后添加的在上面
```

### 3. 手动推入浮层区

对于自定义浮层组件，可以直接操作内容栈：

```python
from tiny_gui.core import ContentEntry, ContentStack

# 获取窗口内容栈
content_stack = window.content_stack

# 方式一：使用 push 便捷方法
custom_component = MyComponent()
content_stack.push(custom_component, layer_name='modal')

# 方式二：创建 ContentEntry 再插入
entry = ContentEntry(component=custom_component, layer_name='modal')
content_stack.insert(entry)
```

> 内容区一般不直接操作：`window.add_child()` 已自动注册（需要精确位置时可用 `window.insert_child(index, child)`）。

### 4. 浮层生命周期

浮层组件通常不在 Window 的 `_children` 组件树中（Modal 等双注册组件除外），内容栈采用以下生命周期契约：

- **入栈即挂载**：`push()` / `insert()` 会对浮层组件做幂等 `mount()`。
  未挂载组件的 `request_repaint()` / `request_layout()` 会被挂载守卫吞掉，
  浮层内容不会刷新（典型症状：浮层内 Input 光标不闪烁、输入不实时显示），
  入栈挂载保证浮层内部组件的重绘请求正常生效。
  内容区条目例外：其组件在组件树中，挂载时序由组件树统一管理
  （`add_content` 不触发提前挂载）。
- **出栈不卸载**：`pop()` / `remove()` 只出栈，不调用 `unmount()`。
  浮层实例通常跨开关复用（Select 下拉、Menu 子菜单、Tooltip 等），
  而 `unmount()` 会终止响应式绑定（不可恢复，见 `Component.unmount` 文档）。
  浮层内组件的定时器应由组件自身在隐藏时停止（如 Input 失焦停光标闪烁）。
- **动态子组件自动挂载**：给已挂载组件 `add_child()` 的新子组件会自动挂载，
  因此浮层内重建子树（如 Select 过滤后的选项面板）无需手动 `mount()`。
- **窗口销毁统一卸载**：`Window.unmount()` 会卸载栈内**非树**浮层组件
  （stack-only 条目，如 Select 下拉、Tooltip 气泡）；树内组件（含 Modal 等
  双注册浮层）由组件树卸载路径统一处理，闭合生命周期。

**销毁权归属（出栈 ≠ 销毁）：** `pop()` / `remove()` 只管理层叠与命中，
不拥有组件销毁权。需要销毁时的标准路径：

- **Window 树中的浮层**（Modal/Dialog/Message 等）：`window.remove_child(comp)`
  自动触发 `unmount()`；命令式浮层由 `schedule_overlay_destroy()` 延迟销毁
  （见 `ui/feedback/_overlay_base.py`）
- **直推浮层区的浮层**：宿主显式 `pop()` 后调用 `component.unmount()`，
  且仅当组件实例确认不再复用时才可执行（`unmount` 为终态，绑定不可恢复）

因此内容栈**不提供** `pop(..., unmount=True)` 之类的隐式卸载参数：

- `mount()` 幂等无害，`unmount()` 是终态破坏操作，二者不对称，布尔开关会
  掩盖误用风险（复用实例被卸载后静默失效）
- Modal 等组件同时注册在栈与 Window 组件树中，卸载必须走树
  （`Window.remove_child`），否则会留下"树中仍存在但已卸载"的不一致状态

> 约定：隐藏浮层应使用 `pop()` + 组件自身的显示状态，不要对同一实例反复
> `mount()` / `unmount()`；只有组件真正销毁时才调用 `unmount()`。

### 5. 动态调整层级

```python
# 将组件移到所属分区的顶部（浮层 → 栈顶；内容 → 内容区最上）
content_stack.move_to_front(component)

# 将组件移到所属分区的底部（浮层 → 浮层区最底；内容 → 内容区最下）
content_stack.move_to_back(component)

# 将组件移到指定位置（按分区归一化，内容区恒在浮层区之下）
content_stack.reorder(component, new_index=0)

# 从栈中移除组件
content_stack.pop(component)
```

### 6. 事件命中测试

内容栈提供从顶层到底层的事件命中测试（含内容区条目），遇到 `opaque=True` 的浮层停止穿透：

```python
# 命中测试：返回命中的组件，或 None
hit_component = content_stack.hit_test(x, y, component_hit_test_fn)

# 检查组件是否被 opaque 浮层遮挡
is_blocked = content_stack.is_blocked_by_opaque(component)
```

## Message 组件的多消息支持

Message 组件支持同时显示多条消息，新消息排列在旧消息下面：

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

- **active_messages**: 当前显示的消息列表（最多 max_count 条）
- **pending_messages**: 等待显示的消息队列
- 当 active_messages 满时，新消息加入 pending 队列
- 当某条消息关闭时，从 pending 队列取出一条显示

## 最佳实践

### 1. 使用语义层级名称

始终使用语义层级名称，让系统自动推断 opaque 值：

```python
# ✅ 正确：使用 layer_name，自动推断 opaque
content_stack.push(component, layer_name='modal')     # opaque=True
content_stack.push(component, layer_name='tooltip')    # opaque=False

# ❌ 避免：硬编码 opaque 值
content_stack.push(component, opaque=True)  # 除非有特殊需求
```

### 2. 合理的层级分配

根据组件的功能选择合适的层级名称：

```python
# 对话框 - 模态层级（opaque=True，阻止交互穿透）
content_stack.push(dialog, layer_name='modal')

# 工具提示 - 提示层级（opaque=False，不阻止交互）
content_stack.push(tooltip, layer_name='tooltip')

# 加载遮罩 - 加载层级（opaque=True，阻止交互穿透）
content_stack.push(loading, layer_name='loading')
```

### 3. 避免层级冲突

同一层级的组件按添加顺序渲染，后添加的在上层。如果需要精确控制，使用 `move_to_front()` 或 `move_to_back()`。

### 4. 基础内容走 Window API

基础内容不要直推内容栈：`window.add_child()` / `insert_child()` / `replace_child()` / `remove_child()` 会同步维护条目与组件树（不变量：每个子组件恰有一条条目）。

## 架构优势

1. **统一内容模型**: 窗口全部内容（基础内容 + 浮层）通过内容栈统一管理，渲染顺序即栈顺序
2. **事件穿透控制**: opaque 标志精确控制事件是否穿透到下层
3. **语义层级**: 使用 layer_name 自动推断行为，减少手动配置
4. **分层渲染友好**: 内容区条目归入 base 视觉组、浮层条目天然独立成组（DirectComposition 浮层隔离）
5. **多消息支持**: Message 等组件可以优雅地处理多个实例

## 示例代码

完整示例与测试请参考：

- `tests/core/test_overlay.py`（内容栈分区 / opaque 拦截 / 生命周期）
- `tests/core/test_overlay_multi_panel.py`（多浮层并发/状态隔离）
- `tests/ui/test_window_content_stack.py`（窗口内容栈集成：注册同步不变量 / 命中 / 归因）

各反馈组件示例见 `examples/feedback/`。

```python
from tiny_gui.ui import Window, Column, Button, Text
from tiny_gui.ui.feedback import Message, Notification, Dialog

# 创建窗口和反馈组件
window = Window(title="内容栈示例", width=800, height=600)
message = Message(max_count=3)
notification = Notification(max_count=3)
dialog = Dialog(title="提示", content="这是一个对话框")

# 构建UI
content = Column(children=[
    Text(text="窗口内容栈示例"),
    Button(text="显示消息", on_click=lambda: message.success("操作成功")),
    Button(text="显示通知", on_click=lambda: notification.info("通知", "这是一条通知")),
    Button(text="显示对话框", on_click=dialog.show),
])

# 添加所有组件到窗口（基础内容 → 内容区；浮层 → 挂载自动注册浮层区）
window.add_child(content)
window.add_child(message)
window.add_child(notification)
window.add_child(dialog)

# 运行
window.run()
```

渲染顺序（从底到顶，按内容栈顺序）：
1. content（内容区 base）
2. dialog（modal 层级，opaque=True）
3. notification（notification 层级）
4. message（message 层级）- 最顶层

## 命令式浮层（Naive UI useDialog 风格）

除了"预先创建 + add_child + show()"的声明式用法，Dialog 和 Modal 还支持**命令式 API**：
一行命令直接弹出，无需预先创建/挂载/持有组件，关闭后延迟自动销毁。

### Dialog 命令类方法

```python
from tiny_gui.ui.feedback import Dialog

# 一行命令弹出（自动解析当前窗口 → 创建 → 挂载 → 注册浮层区 → 显示）
Dialog.info("提示", "这是一条信息")
Dialog.success("成功", "操作已完成！")
Dialog.warning("警告", "请注意风险！")
Dialog.error("错误", "操作失败，请重试！")

# 确认框（带确认/取消回调）
Dialog.confirm(
    "确认删除",
    "确定要删除这条记录吗？",
    on_confirm=lambda: print("已确认"),
    on_cancel=lambda: print("已取消"),
)

# 自定义内容（等同 Naive UI 的 dialog.create）
Dialog.create(child=MyFormPanel(), title="自定义对话框")

# 测试/嵌入式场景可显式指定目标窗口（框架当前为单窗口架构）
Dialog.info("提示", "内容", window=win)
```

### show_modal 裸模态

无对话框外壳（标题栏/按钮）的纯模态遮罩，内容完全由 child 决定：

```python
from tiny_gui.ui.feedback import show_modal

modal = show_modal(child=my_panel, close_on_click=True)
# 关闭：点击遮罩（close_on_click=True）或 modal.hide()
```

### 生命周期与自动销毁

1. 调用命令时自动完成：解析窗口（单窗口架构 O(1)）→ 创建实例 →
   `add_child` + `mount()`（内部 Modal 注册到浮层区 modal 层，opaque）→ `show()`
2. 所有关闭路径（确认/取消/ESC/遮罩点击/手动 hide）都会触发用户 `on_close` 回调
3. 关闭后延迟 350ms（覆盖 Modal 0.25s 淡出动画）自动从窗口卸载销毁，
   回调经 `timer_manager` → `event_loop` 投递主线程执行
4. 延迟期间重新 `show()` 会取消销毁——实例在销毁前可复用；
   销毁后响应式绑定不可恢复（见 `Component.unmount` 文档），请勿复用已销毁实例

命令式 API 与声明式用法完全兼容，可按场景自由选择。
