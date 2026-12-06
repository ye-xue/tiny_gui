# 迁移到 0.20：动效体系与 Menu 交互对齐

> 适用范围：0.19.x → 0.20.0。0.20 以新增能力为主；需要改代码的公开 API 变化只有
> `Menu.on_click` 载荷，动效默认开启属于行为变化，可按需关闭。

## 1. `Menu.on_click`：原生 `Event` → `info` 字典

0.19 及以前，`Menu(on_click=...)` 走基类便捷事件转发，回调收到原生 `Event`。
0.20 对齐 antd `Menu.onClick`，改为菜单项点击业务回调，载荷为 `info` 字典。

**语义也变了，不只是载荷**：0.19 的 `on_click` 是**组件级点击**——点击菜单栏空白、
分割线、子菜单标题都会触发；0.20 只在**菜单项被激活**时触发。反过来，键盘 `Enter`
与外点协议路径现在也会触发（此时 `info["event"]` 是 `KeyInputEvent` 或 `None`）。
选型依据（项身份三种流派与跨框架对照）见
[GUIDE_event.md §列表型组件的项身份与回调载荷](GUIDE_event.md#列表型组件的项身份与回调载荷)。

```python
# 0.19：原生事件
Menu(items=..., on_click=lambda event: print(event.local_x))

# 0.20：info 载荷
def handle_click(info):
    print(info["key"], info["key_path"])
    event = info["event"]        # 原始事件仍可从 info 取

Menu(items=..., on_click=handle_click)
```

- `info` 字段：`key` / `item` / `key_path` / `event` / `domEvent`；`on_select` /
  `on_deselect` 的 `info` 另带 `selected_keys`。
- 需要原生鼠标事件时，显式注册组件事件（三阶段事件流不受影响）：

```python
from tiny_gui.core import EventType

menu.on(EventType.MOUSE_CLICK, lambda event: print(event.local_x, event.local_y))
```

## 2. `MenuMode.VERTICAL` 恢复

0.11 曾把 vertical 迁移为 inline + `open_keys=[]`；0.20 按 antd 语义恢复
`MenuMode.VERTICAL`：纵向菜单，子菜单以右侧浮层打开，不内联撑高。原 inline 用法不变。

```python
Menu(items=..., mode="vertical")   # 子菜单右侧浮层
Menu(items=..., mode="inline")     # 内联展开（保持原行为）
```

## 3. Menu 弹层视觉与交互变化

- 弹层去掉投影，改为 1px 描边；长列表在面板内滚动。
- 子菜单浮层默认 hover 触发（`trigger_submenu_action="hover"`，antd 默认）；
  需要点击触发时传 `trigger_submenu_action="click"`。
- 水平栏空间不足时，溢出项收进 `…` 子菜单（`overflowed_indicator` 可改文案）。

## 4. 动效默认开启

0.20 起组件动效默认按 `full` 档运行，并尊重系统 reduced-motion 设置。若应用需要关闭动效：

```python
from tiny_gui.ui import MotionTier, set_motion_tier

set_motion_tier(MotionTier.OFF)      # 进程内全局关闭（含加载指示器）
set_motion_tier(MotionTier.REDUCED)  # 降级：关闭过渡 / 入场 / 离场与装饰循环
```

**`reduced` 与 `off` 的区别**：`reduced` 只关闭**装饰动效**（过渡 / 入场 / 离场 /
波纹），**不确定态加载指示器（loading 三件套 / Progress indeterminate / Skeleton）
继续播放**——停转会让用户分不清"加载中"与"卡死"，这也是 antd v6（Spin 未接入
`genNoMotionStyle`）与 Flutter（`AnimationBehavior.preserve`）的做法。需要连指示器
一起停（低端机 / 远程桌面 / 测试）请用 `off`。

对应的判定入口：装饰动效用 `should_animate()`，状态反馈循环用
`should_animate_status()`（后者仅在 `off` 返回 False）。

也可在启动前设置环境变量 `TINY_GUI_MOTION=off`（或 `reduced`），或用
`SeedTokens(motion=False)` 让主题默认降级为 `reduced`。详见
[GUIDE_animation.md §8](GUIDE_animation.md#8-全局动效策略与-motion-token-消费审计批次-0-底座)。
