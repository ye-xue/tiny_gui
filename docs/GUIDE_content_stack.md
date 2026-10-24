# 窗口浮层宿主（OverlayHost / C 方案）使用指南

## 概述

`Window` 是平台与框架根：持有 `hwnd`、渲染器、事件循环、`FocusManager`、
`TimerManager`、`AnimationManager` 与主题监听。**窗口内容不再直接挂在
`Window` 下**，而是统一挂到唯一的内容根组件 `OverlayManager`：

- `Window._children == [OverlayManager]`；
- 内容区组件挂在 `OverlayManager` 的 `BaseLayer` 下；
- 每个入栈浮层条目（`ContentEntry`）对应一个独立的 `OverlayLayer`，
  浮层组件是该 layer 的唯一 child；
- `ContentStack`（`window.content_stack`）仍是**纯模型**：只记录浮层顺序、
  barrier（是否拦截下层交互）、owner 与锚定放置描述（`placement`），宿主由
  `OverlayManager` 实现；布局、命中、绘制顺序均不在 core 层。

`Window` 继续结构化实现 `ui/overlay_host.py` 中的 `OverlayHost` 协议
（`show_overlay` / `hide_overlay` / `dispose_overlay` / `overlays`），作为
对外公开入口；内部把布局、绘制、命中、层级管理委托给 `OverlayManager`。

```text
Window（框架根：平台窗口 / 事件 / 焦点 / 渲染器 / 定时器 / 动画）
└── OverlayManager（内容根，tight = 窗口尺寸）
    ├── BaseLayer（tight = 窗口，多子组件）
    │   ├── page / content ...
    └── OverlayLayer(entry#1)（tight = 窗口，单子组件）
        └── overlay component
    └── OverlayLayer(entry#2)
        └── overlay component
```

## 内容模型

- **内容区**：普通页面/组件，通过 `window.add_child()` 添加，最终落在
  `BaseLayer`（树序）；
- **浮层**：Modal、Tooltip、Popover、Dropdown 等，通过 `window.show_overlay()`
  （或 `window.content_stack.push()` / `Portal`）入栈，每个条目获得一个
  `OverlayLayer`；
- **绘制/命中顺序**：`BaseLayer`（树序）→ 浮层（栈序，从底到顶）；
- **层顺序**：z 序 = `ContentStack.entries` 顺序，`move_to_front/back/reorder`
  只调整栈序（不移动 layer 组件对象）；
- **兼容视图**：`window.children` 返回“内容组件 + 栈内浮层组件”的扁平列表
  （旧语义）；`window.overlay_manager` 可直接查询 `base_layer` / `layer_for()`。

## 快速开始

### 1. 普通内容

```python
from tiny_gui.ui import Window, Column, Text

window = Window(title="示例", width=800, height=600)
window.add_child(Column(children=[Text(text="应用内容")]))
# 等价于 window.overlay_manager.base_layer.add_child(...)
```

### 2. 命令式浮层（推荐）

```python
from tiny_gui.ui import Window, Button, Text

window = Window(title="示例", width=800, height=600)

panel = Text(text="浮层内容")
handle = window.show_overlay(panel, layer="modal", barrier=True)

handle.close()     # 隐藏，实例与 layer 保留，可再次 show（表面由渲染器回收后重建）
handle.dispose()   # 销毁：移除 layer 并卸载子树
```

`show_overlay` 返回 `OverlayHandle`：

| 成员 | 说明 |
|:---|:---|
| `handle.component` | 浮层组件 |
| `handle.is_open` | 当前是否在栈中（参与绘制/命中） |
| `handle.close()` | 出栈并隐藏（实例与 layer 保留；渲染器表面回收后重建） |
| `handle.dispose()` | 出栈、移除 layer 并卸载子树 |

### 3. 声明式浮层（Portal）

`Portal` 把 child 交给窗口浮层宿主，并跟随 Portal 自身的组件树生命周期：

```python
from tiny_gui.ui.control_flow import Portal

Portal(child=MyPanel(), layer="popover")
```

- Portal 挂载 → child 入栈，创建 `OverlayLayer` 并挂到 `OverlayManager`；
- Portal 卸载 → child 出栈、销毁 layer 并卸载；
- Portal 自身尺寸 0×0，不参与布局/绘制；
- 入栈时组件在调用方 Context 作用域内挂载（Provider 值不丢失）。

### 4. 底层 API（高级）

```python
window.content_stack.push(component, layer_name="tooltip", barrier=False)
window.content_stack.pop(component)       # 隐藏（不销毁，layer 保留）
window.content_stack.dispose(component)   # 销毁（移除 layer 并卸载）
```

一般不直接使用；优先 `show_overlay` / 组件自带 API（`Dialog.info`、
`Message.success`、`Tooltip`、`Select` 等）。

## 语义层级与 barrier

`layer_name` 决定默认 barrier（仅语义标签，不参与 z 序）：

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

## 布局与约束

`OverlayManager` 与每个 layer 都有明确的约束契约：

| 组件 | 约束 | 定位 |
|:---|:---|:---|
| `OverlayManager` | tight = 窗口尺寸 | `(0, 0)`（Window 设置） |
| `BaseLayer` / `OverlayLayer` | tight = 窗口尺寸 | `(0, 0)` |
| 内容子组件（BaseLayer 下） | loose = 窗口尺寸 | `(0, 0)` |
| 非锚定浮层组件（OverlayLayer 唯一 child） | loose = 窗口尺寸 | `(0, 0)` |
| 锚定浮层组件（`entry.placement` 非空） | loose = 窗口可用区域；`match_anchor_width` 时 tight 宽度 | 每次布局按锚点重新解析 |

- 浮层拿到窗口约束后自行决定尺寸（Modal/Fullscreen 使用
  `constraints.max_width/max_height`）；
- **锚定浮层**：面板尺寸由内容 + 约束决定（不得读取 root 尺寸写死），
  位置由 `OverlayPlacement` 统一解析（四方向 / 翻转 / 夹取 / resize 跟随）；
- 窗口 resize / 页面滚动 / DPI 变化后，下一次布局重新计算锚点矩形并落位，
  组件无需手工 `_layout_panel()`；
- 窗口 resize 时整棵 manager 子树重新布局，隐藏的保留 layer 跳过；
- 出栈保留的隐藏 layer 不声明为本帧视觉组（表面由渲染器回收）；栈内浮层
  若可见性变为 False 但渲染器仍有待重绘标记，会绘制一次收尾帧清空表面。

## 锚定浮层（OverlayPlacement）

`ui/overlay/placement.py` 提供共享的放置协议，Select / Menu / Picker /
Tooltip / Popover 全部使用同一套定位逻辑：

```python
from tiny_gui.ui.overlay import OverlayPlacement, OverlaySide

placement = OverlayPlacement(
    anchor=trigger,                 # 锚点组件（每次布局重算窗口矩形）
    preferred_side=OverlaySide.BOTTOM,
    offset=(0, 4),                  # 沿放置方向外扩 + 交叉轴平移
    match_anchor_width=False,       # 与锚点等宽（Select 下拉）
    flip=True,                      # 空间不足时翻转到反向
    clamp=True,                     # 超出窗口时夹取（保留 margin）
    cross_axis_align="start",       # start / center / end（Tooltip/Popover 用 center）
    anchor_rect_provider=None,      # 自定义锚点矩形（Tooltip 手动定位的点锚点）
)
window.show_overlay(panel, layer="dropdown", placement=placement)
```

- 组件可实现 `on_overlay_side_resolved(side)` 获知翻转后的实际方向
  （气泡类浮层据此绘制箭头）；`OverlayLayer.resolved_side` 同时记录该值；
- 锚定条目的命中被裁剪到面板实际矩形（组件自身无法扩大命中区）；
- `entry.dismiss_on_outside_click=True` 时，宿主在 MOUSE_DOWN 目标解析前调用
  组件的 `_on_overlay_outside_press(x, y)` 并消费事件（点击外部关闭），
  不再依赖全屏 `hit_test=True`。

```python
# 下拉 / 气泡类浮层的典型声明（见 _OverlayComponentBase）
class MyPanel(_OverlayComponentBase):
    _overlay_layer_name = None
    overlay_placement = OverlayPlacement(anchor=trigger, preferred_side="bottom")
    overlay_dismiss_on_outside_click = True
```


## 生命周期

| 操作 | 树结构 | 挂载状态 | 可再次显示 |
|:---|:---|:---|:---|
| `push` / `show_overlay` | 创建（或复用）`OverlayLayer` 并挂到 manager | 组件挂载 | — |
| `pop` / `handle.close()` | layer 保留，`visible=False` | 保持挂载 | ✅ |
| `dispose` / `handle.dispose()` | 移除 layer | `unmount()` 整层子树 | ❌ |
| 窗口 `unmount()` / `close()` | 全树卸载（含隐藏层） | `unmount()` | — |

- **入栈即建层**：浮层组件若尚未挂载，会在调用方 Context 作用域内
  `mount()`，然后由新建的 `OverlayLayer` 持有并加入 manager 子树；
- **出栈不销毁**：`pop` 隐藏组件并保留 layer，适合 Select/Tooltip 等
  频繁开关的浮层；
- **销毁走 dispose**：`dispose` 移除 layer、卸载子树并断开父链；
- **Dialog 是控制器**：`Dialog` 自身是 0×0 组件，真正入栈的是内部 `Modal`
  （拥有独立 `OverlayLayer`）；Dialog 卸载时 dispose Modal；
- **窗口销毁**：`OverlayManager.on_unmount` 清理层元数据与栈，组件树统一
  卸载（含隐藏浮层），不存在“栈外组件”。

## 命中与焦点

```
OverlayManager.find_component_at(x, y, fallback=window)
  1. 栈序自顶向下：可见浮层命中 → 返回组件（锚定条目裁剪到面板矩形）
  2. 浮层未命中且 barrier=True → 返回 None（阻断，不落到内容区）
  3. 未命中继续下一个浮层 → BaseLayer 子组件逆序
  4. 都未命中 → 返回 fallback（Window）
```

- `BaseLayer` / `OverlayLayer` 对命中透明：`hit_test` 恒 False，
  `find_component_at` 只返回 child 结果；
- **点击外部关闭**：`OverlayManager.handle_overlay_outside_press(x, y)` 在
  MOUSE_DOWN 目标解析前自顶向下检查；面板外且条目声明
  `dismiss_on_outside_click` 时调用组件钩子并消费事件（barrier 条目不触发）；
- `FocusManager.request_focus()` 复用 `content_stack.is_blocked_by_opaque()`：
  内容组件在存在可见 barrier 浮层时拒绝获得焦点；
- 浮层组件只受其**上方 layer** 的 barrier 影响，不会被自身 barrier 遮挡。

## 视觉组归因（分层渲染）

- `BaseLayer` 子树 → `BASE_LAYER`；
- `OverlayLayer` 子树 → 该 layer 自身（`OverlayLayer.visual_token`）；
- 已出栈保留的 layer 不在本帧视觉组集合中，脏区提示返回空列表；
- layer 与 child 均在 `(0, 0)`，**不再需要任何绝对坐标修正**
  （旧 `_paint_overlay_component` 路径已删除）；
- 视觉组集合 = `[(BASE_LAYER, base)] + [(layer, layer) ...]`（栈序），
  由 `OverlayManager.visual_layers()` 声明，渲染器负责脏状态与表面生命周期。

## 从 B 方案迁移

| B 方案 | C 方案 |
|:---|:---|
| `Window._children` 同时装内容与浮层 | `Window._children == [OverlayManager]` |
| 内容直接挂 `Window` | 内容挂 `BaseLayer` |
| 浮层直接挂 `Window` | 每个 entry 一个 `OverlayLayer` |
| `Window.layout/find_component_at` 手工遍历浮层栈 | `OverlayManager` 统一 layout / hit |
| 浮层绘制按绝对坐标修正 | layer 与 child 都在 `(0, 0)`，无修正 |
| 视觉组 token = 浮层组件 | token = `OverlayLayer` |
| Dialog→Modal 虚拟子组件 + 手工父链 | Dialog 0×0 控制器，Modal 是普通 entry/layer |
| 栈拥有 / 树拥有双轨生命周期 | manager 拥有 layer 子树，统一挂载/卸载 |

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

- `tests/core/test_overlay.py`（浮层栈元数据/顺序/遮挡查询）
- `tests/core/test_overlay_multi_panel.py`（多浮层并发）
- `tests/ui/overlay/test_overlay_manager.py`（manager/layer 模型：约束 /
  z 序 / barrier 三态 / 焦点遮挡 / 隐藏复用 / 卸载 / Dialog / detach_child）
- `tests/ui/overlay/test_overlay_placement.py`（锚定协议：四方向 / 翻转 /
  夹取 / 交叉轴对齐 / 点锚点 / 命中裁剪 / 外点关闭）
- `tests/ui/test_window_content_stack.py`（窗口 OverlayHost 集成：内容树 /
  入栈即建层 / 布局 / 命中 / 归因 / 生命周期）
- `tests/ui/test_window_layers.py`（分层渲染视觉组与脏区归因）
