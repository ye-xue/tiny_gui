# 窗口浮层宿主（OverlayHost / B 方案）使用指南

## 概述

窗口的**全部内容**都是 `Window` 组件树中的真实子组件：

- **内容区**：普通页面/组件，通过 `window.add_child()` 添加，归组件树管理；
- **浮层**：Modal、Tooltip、Popover、Dropdown 等，通过 `window.show_overlay()`
  （或 `window.content_stack.push()`）加入窗口树，同样参与布局、挂载/卸载、
  resize 通知与事件注册。

`ContentStack`（`window.content_stack`）只做一件事：**记录浮层的顺序与
barrier（是否拦截下层交互）**。内容区不再注册为栈条目，也不存在“栈外组件”。

`Window` 结构化实现 `ui/overlay_host.py` 中的 `OverlayHost` 协议（`show_overlay`
/ `hide_overlay` / `dispose_overlay` / `overlays`），因此可以直接把窗口当作
浮层宿主使用；没有额外的 host 组件包裹层，避免多一层布局转发。

> 与旧模型的区别：旧版把窗口全部内容镜像进 `ContentStack`（内容区 + 浮层区），
> 浮层是栈外对象、需要宿主手工布局。B 方案把浮层还给组件树：`Window` 就是
> OverlayHost，浮层是窗口根下的有序子组件。

## 内容模型

```
Window（OverlayHost）
├── 内容区：window.add_child(page) 等普通子组件（树序）
└── 浮层：window.show_overlay(player, layer="modal") 等（栈序）
       ↑ 也是 Window._children 的成员，参与 layout / mount / unmount
```

- **绘制/命中顺序**：内容区（树序）→ 浮层（栈序，从底到顶）
- **布局**：`Window.layout()` 遍历全部子组件；浮层拿到窗口约束（通常
  `0..窗口尺寸`），自行决定尺寸/位置
- **生命周期**：挂载/卸载由组件树负责；`pop` 只隐藏，`dispose` 才销毁
- **barrier**：`True` 的浮层会拦截未命中的下层交互（模态遮罩语义）

## 快速开始

### 1. 普通内容

```python
from tiny_gui.ui import Window, Column, Text

window = Window(title="示例", width=800, height=600)
window.add_child(Column(children=[Text(text="应用内容")]))
```

### 2. 命令式浮层（推荐）

```python
from tiny_gui.ui import Window, Button, Text

window = Window(title="示例", width=800, height=600)

panel = Text(text="浮层内容")
handle = window.show_overlay(panel, layer="modal", barrier=True)

handle.close()     # 隐藏，实例保留，可再次 show
handle.dispose()   # 销毁：从窗口树移除并触发 unmount
```

`show_overlay` 返回 `OverlayHandle`：

| 成员 | 说明 |
|:---|:---|
| `handle.component` | 浮层组件 |
| `handle.is_open` | 当前是否在栈中（参与绘制/命中） |
| `handle.close()` | 出栈并隐藏（实例保留） |
| `handle.dispose()` | 出栈、从组件树移除并卸载 |

### 3. 声明式浮层（Portal）

`Portal` 把 child 交给窗口浮层宿主，并跟随 Portal 自身的组件树生命周期：

```python
from tiny_gui.ui.control_flow import Portal

Portal(child=MyPanel(), layer="popover")
```

- Portal 挂载 → child 入栈并挂到窗口树
- Portal 卸载 → child 出栈、从窗口树移除并卸载
- Portal 自身尺寸 0×0，不参与布局/绘制

### 4. 底层 API（高级）

```python
window.content_stack.push(component, layer_name="tooltip", barrier=False)
window.content_stack.pop(component)       # 隐藏（不销毁）
window.content_stack.dispose(component)   # 销毁
```

一般不直接使用；优先 `show_overlay` / 组件自带 API（`Dialog.info`、
`Message.success`、`Tooltip`、`Select` 等）。

## 语义层级与 barrier

`layer_name` 决定默认 barrier：

| layer_name | barrier | 典型用途 |
|:---|:---|:---|
| `dropdown` | False | 下拉菜单 |
| `sticky` / `fixed` | False | 吸顶/固定元素 |
| `modal` | True | 模态框 |
| `popover` | False | 气泡卡片 |
| `tooltip` | False | 文字提示 |
| `notification` | False | 通知 |
| `loading` | True | 加载遮罩 |
| `message` | False | 消息提示 |
| `fullscreen` | True | 全屏覆盖 |

- `barrier=True` 的浮层未命中时，下层内容不接收事件/焦点；
- 需要“局部拦截”时，应把浮层自身做成覆盖相应区域的组件；barrier 是
  **整层**语义（后续可由 `AbsorbPointer`/`ModalBarrier` 替代）；
- `opaque` 是 `barrier` 的兼容别名，新代码统一用 `barrier`。

## 布局与窗口 resize

浮层是窗口子组件，因此：

- 每帧布局由 `Window.layout()` 统一驱动，**不再需要宿主手工 `layout()`**；
- 窗口 resize 时浮层收到 `on_window_resize`，下一帧重新布局；
- 需要全窗尺寸的浮层（Modal/Fullscreen）在 `layout()` 中使用
  `constraints.max_width/max_height`；
- 纯绘制代理（如 Tooltip/Popover 的气泡绘制层）应重写
  `find_component_at()` 返回 `None`，避免抢占命中。

## 生命周期

| 操作 | 组件树 | 挂载状态 | 可再次显示 |
|:---|:---|:---|:---|
| `push` / `show_overlay` | 加入窗口树（若不在） | 挂载 | — |
| `pop` / `handle.close()` | 保留，`visible=False` | 保持挂载 | ✅ |
| `dispose` / `handle.dispose()` | 移除 | `unmount()` | ❌ |
| 窗口 `unmount()` / `close()` | 全树卸载 | `unmount()` | — |

- **入栈即入树**：浮层组件若尚无父组件，会被 `add_child` 到 Window 并挂载；
  若已由组件树拥有（如 Dialog 的 Modal），只记录层级，不改父链。
- **出栈不销毁**：`pop` 隐藏保留实例，适合 Select/Tooltip 等频繁开关的浮层。
- **销毁权归调用方/树**：`dispose` 只移除栈拥有的组件；树内组件由所有者
  （如 Dialog）负责卸载。
- **窗口销毁**：`Window.unmount()` 遍历整棵组件树，浮层（含隐藏的）一并卸载，
  不再需要“扫描栈内非树组件”的兜底路径。

## 命中与焦点

```
find_component_at(x, y)
  1. 浮层栈顶层 → 底层；barrier 未命中 → 返回 None
  2. 内容区子组件逆序
  3. 都未命中 → 返回 Window
```

- `FocusManager.request_focus()` 复用 `content_stack.is_blocked_by_opaque()`：
  内容组件在存在可见 barrier 浮层时拒绝获得焦点；
- 浮层自身之间的焦点不受下层 barrier 影响（按栈序判断）。

## 视觉组归因（分层渲染）

- 内容区组件 → `BASE_LAYER`；
- 浮层子树 → 距其最近的浮层祖先（浮层组件自身即 token）；
- 嵌套浮层：最内层给可靠脏区，其余整组标脏；
- 树内后代浮层（Dialog→Modal）绘制时按**绝对坐标**修正，避免相对父组件
  偏移被误用。

## 从旧内容栈迁移

| 旧 API | 新行为 |
|:---|:---|
| `window.add_child()` 自动注册 base 条目 | 只加组件树，不产生栈条目 |
| `content_stack.add_content()` | 已移除；内容直接 `add_child` |
| `content_stack.content_entries` | 恒为空（兼容属性，已废弃） |
| `push(..., layer_name="base")` | 抛 `ValueError`（base 属于组件树） |
| `ContentEntry.is_content` | 已移除 |
| 浮层 `pop` 后留在栈外、需手工布局 | 浮层是窗口子组件，自动布局/resize |
| 栈内非树浮层窗口销毁兜底 | 组件树统一卸载，无栈外组件 |

## 示例

完整可运行示例：[examples/feedback/demo_overlay_host.py](../examples/feedback/demo_overlay_host.py)
（自定义浮层 + `OverlayHandle` + barrier 差异 + Select 下拉共存）。

```python
from tiny_gui.ui import Window, Column, Button, Text
from tiny_gui.ui.feedback import Message, Dialog, Tooltip

window = Window(title="OverlayHost 示例", width=800, height=600)
window.add_child(Column(children=[
    Text(text="内容区"),
    Button(text="显示消息", on_click=lambda: Message.success("操作成功")),
    Button(text="显示对话框", on_click=lambda: Dialog.info("提示", "内容")),
    Tooltip(content="提示文字", child=Button(text="悬停")),
]))

# 自定义浮层
panel = Text(text="自定义浮层")
handle = window.show_overlay(panel, layer="modal", barrier=True)
handle.close()
```

## 相关测试

- `tests/core/test_overlay.py`（浮层栈元数据/顺序/命中/barrier）
- `tests/core/test_overlay_multi_panel.py`（多浮层并发）
- `tests/ui/test_window_content_stack.py`（窗口 OverlayHost 集成：内容树 /
  入栈即入树 / 布局 / 命中 / 归因 / 生命周期）
