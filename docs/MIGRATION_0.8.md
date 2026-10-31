# 迁移到 0.8（浮层模型）

> 目标版本：**tiny_gui 0.8.0**。本文覆盖 0.7 → 0.8 的**破坏性变更**与逐项替换方式。
> 设计依据：[ADR 0004](adr/0004-overlay-order-authority.md)；API 指南：
> [GUIDE_overlay.md](GUIDE_overlay.md)。

## 1. 一句话变化

0.7：`Window` → `OverlayManager`（管理器）→ `ContentStack`（条目账本）→ 每个条目一个
`OverlayLayer`，业务代码通过 `push/pop` 操作账本。

0.8：`Window` → **`OverlayHost` 组件** → `BaseLayer` + **命名语义层**；业务代码只声明
`layer=`（或调用 `window.show_overlay`），由宿主 `adopt / release / dispose`。

**z 序唯一来源**：条目插入序（后 adopt / show / 服务新增条目在上）；层名只提供
`barrier` / `focus_trap` / 布局预设（ADR 0005，2026-10-31 起；不再由层顺序决定）。

## 2. 破坏性变更清单

| 0.7 | 0.8 | 说明 |
|:---|:---|:---|
| `tiny_gui.core.ContentStack` / `ContentEntry` | **删除** | `from tiny_gui.core import ContentStack` 会 `ImportError` |
| `tiny_gui.core.content_stack` 模块 | **删除** | 条目元数据内聚到宿主私有实现 |
| `tiny_gui.ui.OverlayManager` | **删除** | 宿主即 `OverlayHost` 组件 |
| `ui/overlay_host.py`（Protocol） | **删除** | `tiny_gui.ui.OverlayHost` 现在是组件类 |
| `window.content_stack` | **删除** | 查询用 `window.overlay_host.get_entry(...)` / `contains(...)` |
| `window.overlay_manager` | **删除** | 用 `window.overlay_host` |
| `window.hide_overlay()` / `dispose_overlay()` | **删除** | 用 `window.overlay_host.release()` / `dispose()` |
| `_OverlayComponentBase` | `OverlayComponent` | 公开基类：显隐语义 + `default_layer` |
| `_overlay_layer_name` 类属性 | `default_layer` / `layer=` | 不再有"类属性决定浮层身份" |
| `_apply_overlay_visibility` | `_set_overlay_visible` | 宿主驱动显隐的唯一入口（框架内部） |
| `Portal` | **删除** | 用 `Overlay(child=..., layer="modal")`（Overlay 默认 `layer=None`，必须显式写层） |
| `Dialog` 控制器 + 内部 `Modal` | **单组件** `Dialog` | 自身即 `modal` 层条目，`open=` 声明式 |
| `Message` / `Notification` 手动塞进树 | `window.message` / `window.notification` 服务 | 组件仍可用于自定义嵌入，但全局反馈用服务 |
| `window.children`（内容 + 浮层混合） | **仅内容区子组件** | 浮层用 `window.overlays` |

## 3. 浮层：从入栈到声明

### 3.1 声明式（推荐）

```python
# 0.7：类属性自注册 + 手动入栈
class MyPanel(_OverlayComponentBase):
    _overlay_layer_name = "modal"

panel = MyPanel()
window.add_child(panel)
window.content_stack.push(panel, layer_name="modal", owner=page)

# 0.8：普通组件 + layer=
class MyPanel(OverlayComponent):
    default_layer = "modal"          # 或构造参数 layer="modal"

panel = MyPanel()
page.add_child(panel)                # 声明在页面里（或直接 show() 免挂树）
panel.show()                         # 首次 show() 惰性 adopt
```

`default_layer=None` 表示内联渲染（不进入浮层层）。显式 `layer=None` 可让任何
`OverlayComponent` 内联。

### 3.2 命令式

```python
# 0.7
window.content_stack.push(panel, layer_name="tooltip", owner=window, placement=p)
window.content_stack.pop(panel)
window.content_stack.dispose(panel)

# 0.8
handle = window.show_overlay(panel, layer="tooltip", owner=window, placement=p)
handle.close()        # = host.release(panel)：隐藏，层保留可复用
handle.dispose()      # = host.dispose(panel)：摘层卸载（终态）
```

### 3.3 条目查询

```python
# 0.7
window.content_stack.contains(panel)
entry = window.content_stack.get_entry(panel)
window.content_stack.entries
window.content_stack.entry_count

# 0.8（B5 起条目查询面收敛）
window.overlay_host.contains(panel)       # 是否活动条目
window.overlay_host.layer_for(panel)      # 所在命名层
window.overlays                           # 元组，按 z 序的活动浮层组件（最常用）
```

> 条目账本（`entries` / `entry_count` / `get_entry` / `get_render_list`）与
> `content_components` / `visual_layers` 已下沉为宿主内部查询（下划线方法），
> 供框架与白盒测试使用；业务代码用 `window.overlays`、`layer_for`、`contains`
> 与 `OverlayHandle`。

## 4. `Portal` → `Overlay`（0.8 已删除 Portal）

```python
# 0.7
Portal(child=panel, layer="modal")

# 0.8（Portal 已删除；Overlay 默认 layer=None，需显式写层）
Overlay(child=panel, layer="modal")
```

`tiny_gui.Portal` / `tiny_gui.ui.Portal` / `tiny_gui.ui.control_flow.Portal` 均已删除；
`Portal._pushed` / `_push()` / `_pop()` 兼容方法随之移除。

## 5. `Dialog`：控制器 → 单组件

```python
# 0.7：Dialog 是 0×0 控制器，内部 Modal 入栈；需要 add_child + 内部 _modal
dialog = Dialog(title="提示", content="内容")
window.add_child(dialog)
dialog.show()

# 0.8：Dialog 自身是 modal 层条目
dialog = Dialog(title="提示", content="内容")   # layer 默认 "modal"
dialog.show()                                  # 无需 add_child

# 声明式
Dialog(layer="modal", open=show_signal, title="提示", content="内容")

# 内联（无遮罩）
Dialog(layer=None, title="内联", content="内容")
```

回调 / ESC / 遮罩点击 / 主题重建保持不变；命令式入口改用窗口服务
（`window.dialog.*` / `window.modal.show`，见「浮层」章节）。
`dialog._modal` 已删除：相关断言改为 `window.overlay_host.layer_for(dialog)`。

## 6. `Message` / `Notification` → 窗口服务

```python
# 0.7：手动创建组件并入栈
msg = Message()
window.add_child(msg)
msg.success("保存成功")

notif = Notification()
window.add_child(notif)
notif.add_item(NotificationItem(title="完成", message="..."))

# 0.8：服务（免挂树、窗口级、跨页面）
window.message.success("保存成功")
window.message.error("失败", duration=5)
window.notification.notify(title="完成", body="...")
```

新增服务：`window.loading.show()/hide()`（引用计数，默认阻塞交互，`blocking=False` 放行）、
`window.dialog.confirm/info/alert`（返回 `OverlayHandle`，回调式）。
服务是 **window 级**；页面级浮层用 `owner=page`，页面卸载即销毁。
可复用组件内部不要调用 `get_current_window().message`。

`window.message` / `window.notification` 的 `duration` 统一为**秒**，`0` 表示
不自动关闭（0.7 `Message` 组件的毫秒值需除以 1000）。`window.message.close(id 或
MessageItem)` 关闭指定消息（返回是否命中），`close_message(id)` 是等价的兼容入口；
`message.show(..., on_close=...)` 在条目真正移除后回调一次。

C1b 起 `Message` 组件是纯视图（`append_item` / `remove_item` / `clear` / `items`）：
`show / success / warning / error / info / close / close_message / max_count / duration /
default_closable` 全部由 `window.message` 提供。直接使用视图时自行创建条目：

```python
from tiny_gui.ui import Message, MessageItem

view = Message()
view.append_item(MessageItem("保存成功", type="success"))
view.remove_item(view.items[0])      # 立即移除（无退出动画）
```

C1c 起 `Notification` 同样退化为视图：`max_count` 与自动关闭定时器由
`window.notification` 持有；直接使用视图时 `add_item` 不会自动关闭或裁剪上限：

```python
window.notification.max_count = 3
window.notification.notify(title="完成", body="...", duration=3.0)
```

## 7. `OverlayComponent` 基类

```python
from tiny_gui.ui import OverlayComponent

class MyPanel(OverlayComponent):
    default_layer = "popover"

    def _on_show(self): ...
    def _on_hide(self): ...
```

- 提供 `show/hide` 与声明式 `open`；出层用 `OverlayHandle.close()`（release）。
  `close/toggle/is_open` 已删除：改用 `hide()` / `visible`；组件的 `Message.close(id)`
  已删除，服务侧用 `window.message.close(id)` / `close_message(id)`；
- 放置身份只由 `default_layer` / `layer=` 决定；
- 不再负责排序 / 布局 / 命中（由宿主与层负责）；
- `Modal` / `Fullscreen` 仍是组件；`Drawer` 默认内联（`default_layer=None`）。

## 8. Tooltip / Popover / Select / Menu / Picker

- 内部气泡/面板改为宿主 `adopt/release`，业务代码无需感知；
- `Tooltip.open` / `Popover.open` 新增声明式开关；
- 行为（锚点跟随、翻转/夹取、外点关闭、键盘、过滤框、多级菜单 z 序）保持；
- 不再需要手工 `owner` / 注册浮层。

## 9. 视觉组 / 渲染

- 内容区视觉组仍是 `BASE_LAYER`；
- 每个**可见条目**一个视觉组 token（token = 条目根组件自身；ADR 0005）；
- 隐藏 / release 条目不声明 token，表面由渲染器回收；嵌套宿主条目归 `BASE_LAYER`；
- 宿主查询：用户面用 `window.overlays` / `contains` / `layer_for`；视觉组为内部
  `window.overlay_host._visual_layers()`。

## 10. 迁移检查表

- [ ] 全局搜索并删除：`ContentStack`、`ContentEntry`、`OverlayManager`、
      `content_stack`、`overlay_manager`、`_overlay_layer_name`、
      `_OverlayComponentBase`、`hide_overlay`、`dispose_overlay`。
- [ ] 浮层组件继承 `OverlayComponent` 并声明 `default_layer`（或用 `layer=`）。
- [ ] 手工 `push/pop` 改为 `show_overlay` / `handle.close()` / `handle.dispose()`。
- [ ] `add_child(dialog)` / `dialog._modal` 改为直接 `show()` / 宿主查询。
- [ ] 全局消息/通知/loading/确认框改用 `window.*` 服务。
- [ ] 依赖 `window.children` 含浮层的代码改用 `window.overlays`。
- [ ] 自定义浮层若需要点击外部关闭，声明 `dismiss_on_outside_click=True`（或
      在组件内重写 `_on_overlay_outside_press`）。

## 11. 已知差异

| 场景 | 0.7 | 0.8 |
|:---|:---|:---|
| 跨层的入栈先后 | 后入栈者在上 | **后显示者在上**（条目插入序；层只提供预设，ADR 0005） |
| `window.children` | 内容 + 活动浮层 | 仅内容区（浮层用 `overlays`） |
| `Dialog.visible` | 代理内部 Modal | 动画代理（退出动画期间仍为 True） |
| `Message.show()` | 添加一条消息 | 0.8 收敛后移除；用 `window.message.show(...)` 或视图 `append_item` |
| 未挂载浮层 `show()` | 静默只切可见性 | 同（挂载后首次布局再 adopt） |

## 12. 0.8 收敛补充（架构去重）

> 本轮在 0.8 内完成，不升版本号；逐项记录见 CHANGELOG「0.8 架构收敛」。

| 旧 | 新 | 类型 |
|:---|:---|:---|
| `Portal` | `Overlay(child=..., layer="modal")`（旧名删除；Overlay 默认 `layer=None`，须显式写层） | 删除 |
| `ui/feedback/_overlay_base.py`（私有导入路径） | `ui/overlay/component.py`（公共面 `from tiny_gui.ui import OverlayComponent` 不变） | 内部迁移（旧路径已移除） |
| `TooltipPosition` / `PopoverPosition` | `OverlaySide`（旧名成为类型别名，成员值不变） | 别名 |
| `MessageType` / `DialogType` | `ComponentType`（别名；遍历会看到 `DEFAULT/PRIMARY/CONFIRM` 等额外成员） | 别名 |
| `Dialog(width=...)` | `Dialog(dialog_width=...)`（旧参数抛 `TypeError`） | 删除参数 |
| `Message.spacing` / `Message.closable`（属性） | `message_spacing` / `default_closable`（构造参数不变） | 改名 |
| `from tiny_gui.ui.display import Home` | `from tiny_gui.ui.display.icons import Home`（或 `display.icons.Home`） | 收窄 |
| `Event.get_data()` | `event.mouse/key/window/focus/scroll/drop/dpi/monitor`；`CustomEvent.custom_data` | 删除 |
| `from tiny_gui.core import *` 中的内部机械 | 显式路径导入（`__all__` 只列用户原语；模块属性保留） | 收窄 |
| `from tiny_gui.theme import alpha/mix` | `Color.with_alpha` / `Color.mix` | 收窄 |
| `OverlayComponent.close()` / `toggle()` / `is_open()` | `hide()` / `visible`（出层用 `handle.close()`） | 删除 |
| `Message.close(id)` / `window.message.close(id)` | `window.message.close(id 或 MessageItem)` / `close_message(id)` | 服务入口 |
| `OverlayHandle.is_open`（是否在栈中） | `is_open`（可见）/ `is_adopted`（仍在宿主层内） | 语义修正 |
| `Dialog.info(...)` / `show_modal(...)`（命令式） | 0.8 移除；改用 `window.dialog.*` / `window.modal.show(...)` 返回 `OverlayHandle`（组件用 `handle.component`） | 删除 |
| `host.entries / entry_count / get_entry / get_render_list` | `window.overlays` / `host.layer_for` / `host.contains`；调试用内部 `_get_entry` / `_entry_count` | 收窄 |
| `host.content_components / visual_layers` | 内部 `_content_components` / `_visual_layers`（框架与白盒测试使用） | 收窄 |
| `layer="dropdown"` / `"fixed"` / `"sticky"` | `layer="popover"`（旧名仍可作输入别名，解析到同一层；`layer_for().name` 返回 `popover`，不再有独立 band） | 别名 |
| `Message.active_messages` / `pending_messages` 元素（dict） | `MessageItem`（属性访问 `item.content` / `item.id` / `item.timer_id`） | 半公开调试面 |
| `Message.show/success/...`（组件方法） | `window.message.show/success/...`；视图用 `append_item(MessageItem(...))` | 删除 |
| `Message.max_count/duration/default_closable`（组件配置） | `window.message.max_count/duration/default_closable` | 迁移 |
| `Notification(max_count=...)`（组件配置） | `window.notification.max_count = ...` | 迁移 |
| 直接 `Notification().add_item(...)` 的自动关闭 / 上限 | `window.notification.add_item(...)`（视图 `add_item` 不再调度定时器或裁剪） | 迁移 |
| `NotificationItem` 定义位置（`feedback/notification.py`） | `feedback/_items.py`（`from tiny_gui.ui.feedback.notification import NotificationItem` 不变） | 内部迁移 |
