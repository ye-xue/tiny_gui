# ADR 0004：浮层的顺序权威——树内层节点，而非绘制阶段

- 状态：提案（待维护者确认）
- 日期：2026-10-25
- 关系：延续 [ADR 0002](0002-overlay-consolidation.md)，修订其「决策二」的落点：
  浮层顺序/元数据的权威从 `ContentStack._entries` 移到窗口组件树中的层节点。
  不改变 `Window.show_overlay` / `OverlayHandle` / `Portal` / `_OverlayComponentBase`
  的公开语义。
- 影响面：`core/content_stack.py`、`ui/overlay/overlay_manager.py`、`ui/window.py`、
  `ui/window_pipeline.py`、`ui/window_events.py`、`core/focus_manager.py`、
  各弹层消费者（Dialog / Select / Menu / Picker / Tooltip / Popover / Portal / 基类）、
  `tests/core/test_overlay*.py`、`tests/ui/overlay/*`、`tests/ui/test_window_content_stack.py`

## 结论（TL;DR）

1. **「组件树作为唯一权威」应该做，且是本 ADR 的目标**；但落点不是把浮层降级成绘制阶段的效果，
   而是让 `OverlayLayer` 本身成为浮层条目：z 序 = `OverlayManager._children` 顺序，
   barrier / owner / placement 挂在层节点上。`ContentStack` 退化为兼容 facade。
2. **「浮层作为渲染的功能」只在限定意义上成立**：可变的是**渲染目标**——嵌入场景层、
   独立 surface、独立原生窗口，由后端能力决定（Qt `Popup.Item/Window/Native`、Slint
   `TopLevel/ChildWindow` 都是如此）；不变的是条目顺序、宿主关系与命中规则。
   浮层同时改变布局约束、命中顺序、焦点遮挡和生命周期，这四件事不能只靠绘制解决。
3. 调研的 16 个框架/机制中，除 egui / ImGui 这类**没有 retained 树**的立即模式库外，
   浮层都由一个**宿主结构**决定顺序：树内层/宿主 widget（Qt Quick、Kivy、LVGL、
   Avalonia `OverlayPopupHost`、Bevy `GlobalZIndex`、Flutter `Overlay`）、
   独立 window/island（WPF、WinUI、Compose、Avalonia `PopupRoot`、
   Qt `Popup.Window/Native`、Slint `TopLevel`）、或独立 DOM 宿主树（React、Vue）。
   没有一个是纯绘制阶段。Web top layer 是唯一接近「纯渲染」的机制，
   但浏览器为此维护了 UA 管理的 top-layer 有序集合，并附带 containing block、inert、focus 行为——
   不是「只是画在上面」。Kivy（`Window` 子序 = 绘制/touch 优先级）与 LVGL（重挂到 top layer）
   是最接近本 ADR 目标态的两个先例。
4. **不采用**「浮层保留在声明父下、仅在 paint 时提升到窗口坐标」的方案（下称 R 方案，Render-only）。
   它要求 tiny_gui 在 core 里拆开 `parent` 的布局/绘制/命中/生命周期四重语义，
   属于比现状更大的重构，而不是简化。

## 1. 问题：当前并不是「树唯一」

v0.7.0 的 C 方案（OverlayHost）已经把浮层从「栈外组件」变成窗口树中的真实组件：

```text
Window
└── OverlayManager                 tight = 窗口；_children = [BaseLayer] + 全部层
    ├── BaseLayer                  内容区（树序）
    ├── OverlayLayer(entry#1)      单个条目；child = 浮层组件
    └── OverlayLayer(entry#2)
```

挂载/卸载、定时器、焦点、视觉组归因、owner 级联都沿树工作，这部分已经是「树唯一」。
真正的双权威在**顺序与条目元数据**：

| 状态 | 位置 | ADR 0002 的定位 | 实际后果 |
|:---|:---|:---|:---|
| `ContentStack._entries` | `core/content_stack.py` | 唯一权威（顺序/barrier/owner/placement） | 绘制/命中/焦点都读它，不读树 |
| `OverlayManager._layers` | `ui/overlay/overlay_manager.py` | 派生索引 | 需要与 `_entries` 手工保持一致 |
| `OverlayManager._children` | 组件树 | **明确无业务含义**（ADR 0002 不变量 4） | 树序不能表达 z 序 |
| `ContentStack._owners` | `core/content_stack.py` | owner 元数据的保留视图 | 与 `parent` 形成两套所有权 |
| `ContentStack._host_added` | `core/content_stack.py` | 「层子树由宿主拥有」集合 | 可由层是否在树中派生 |
| `ContentStack._attaching` | `core/content_stack.py` | mount 期重入保护 | 来自「先 mount 后建层」的顺序 |

代码中的直接证据：

- `OverlayManager` 的注释写着「绘制/命中按 `stack.entries` 顺序，与 `_children` 顺序解耦」
  （`overlay_manager.py`）。
- `_attach_overlay_entry` 把 `entry.placement` 同步到 `layer.placement`，
  注释明确「条目为权威，层只是派生引用」。
- `_OverlayComponentBase._register_overlay` 在 mount 期用 `self.parent` 捕获 owner，
  随后宿主把组件移入 `OverlayLayer`——这是「逻辑父在提升前抓取」的隐式协议。
- ADR 0002 自己列出 5 份状态（另有 `_attaching` 重入集合），并承认只有 `_entries` 权威；
  其余靠不变量和测试兜底。

所以问题不是「浮层不在树里」，而是**树只承载结构，不承载顺序与条目语义**。
用户提出的「树唯一」命中了这个缺口；「浮层只是渲染」则把缺口换了个位置，没有消除。

## 2. 两个命题要分开

| 命题 | 判断 | 理由 |
|:---|:---|:---|
| **P1：组件树是浮层结构与顺序的唯一权威** | **应该** | 顺序/barrier/owner/placement 都是树节点的属性；树序天然表达 z 序；可删掉 4 份派生状态 |
| **P2：浮层是纯渲染功能（不进布局/命中/生命周期）** | **不应该**（对 retained 树框架） | 浮层改变约束（窗口级 loose、锚定落位）、命中顺序（top-most first、barrier）、焦点遮挡、生命周期（声明者卸载即销毁）。绘制只是第五件事 |

把 P1 做成 P2，等于要求「浮层在树里、但布局/命中/焦点按另一套规则」。
这正是 CSS `position: fixed` + top layer 的模型，而浏览器为此维护了独立的 render tree
与 top layer 集合；tiny_gui 没有这层基础设施。

### 2.1 组件既在树中、又需要浮层：声明父 vs 宿主父

用户场景：Message / Dialog 这类组件平时作为子组件写在页面里，显示时必须浮在窗口上。
仓库里已经是这样用的：

- `examples/feedback/demo_message.py`：`window.add_child(msg)`；
- `examples/core/demo_router_overlay_owner.py`：`Notification` 作为 `Shell` 的子组件，
  靠 owner 跨路由存活；
- `examples/feedback/demo_dialog.py`：`window.add_child(dialog)` 之后 `dialog.show()`。

所以「浮层组件是树子节点」和「浮层显示在窗口层」并不矛盾，前提是区分两个关系：

| 关系 | 字段 | 谁用 | 含义 |
|:---|:---|:---|:---|
| **声明/所有权** | `owner`（目标态 `logical_parent`） | context、生命周期、owner 级联、devtools | 谁声明了它；页面卸载时销毁谁 |
| **宿主/渲染** | `parent` | layout、paint、hit-test、focus | 它被谁布局/绘制/命中 |

当前实现把声明关系放在 `ContentEntry.owner` / `ContentStack._owners`，只在销毁时使用；
`parent` 在提升后指向 `OverlayLayer`。因此「树」实际上只剩宿主关系，声明关系是隐式的——
这正是「组件树不像唯一结构」的来源。

现有四种机制并存，是这种感觉的直接原因：

| 机制 | 例子 | 声明节点 | 视觉节点 | 问题 |
|:---|:---|:---|:---|:---|
| 自注册 | Modal / Fullscreen / Message / Notification | 组件自身 | 组件自身（被提升） | 类属性决定身份；mount 即建层（即使从不显示） |
| 控制器 + 视图 | Dialog → Modal | Dialog（0×0） | Modal（被 push） | 两个组件；owner 手工传递 |
| 显式 push | Select / Menu / Picker / Tooltip / Popover | 触发器（不声明浮层） | 打开时 push | 生命周期/关闭逻辑分散在各组件 |
| Portal | `Portal(child=...)` | Portal（0×0） | child（被提升） | 与自注册重复；context 需 `_run_builder` |

结论：问题不是「树不能有浮层」，而是**树必须同时表达声明关系和宿主关系，并且只有一套所有权**。
推荐把 `owner` 升级为显式的 `logical_parent`，并让浮层放置成为**每实例策略**，
而不是只由类属性决定。

| 组件类别 | 例子 | 建议 |
|:---|:---|:---|
| 普通内容 | Text / Button / Column | 纯 inline |
| 覆盖层视觉 | Modal / Fullscreen | 默认 overlay，可被 `Portal` 或显式 push 提升 |
| 覆盖层控制器 | Dialog | 控制器 inline（0×0）+ 视图 overlay（保持现状，文档化） |
| 反馈管理器 | Message / Notification | 管理器：放进树 = 选定 owner 作用域；全局用则挂 Window/shell。不要把同一个类同时当 inline visual 和 global service |
| 锚定弹层 | Select / Menu / Picker / Tooltip / Popover | 显式 open + placement，不要求出现在声明树中 |

## 3. 其他 GUI 库怎么处理

调研以官方文档为准；「结构」「z 序」「跨树保留」三列是判断的关键。

| 框架 | 声明/逻辑树 | 宿主/渲染树 | z 序权威 | 浮层节点在哪 | 跨树保留什么 |
|:---|:---|:---|:---|:---|:---|
| **React** `createPortal` | React 组件树 | DOM | DOM 位置 + CSS stacking | 目标 DOM 节点 | context、事件冒泡、错误边界（按 React 树） |
| **Vue 3** `<Teleport>` | 组件树（逻辑层级不变） | DOM | 目标容器中的 DOM 顺序 | 目标 DOM 节点 | provide/inject、props、emit |
| **Flutter** `Overlay` / `OverlayEntry` | Widget/Element 树 | `Overlay` 的 Stack render object | `OverlayState` 的 entry 列表 | entry 子树挂在 `Overlay` 下 | 默认不保留声明者 context；`showDialog` 手动 capture 主题；`OverlayPortal` 保留 InheritedWidget 与「不晚于声明者销毁」 |
| **Qt Quick** `Popup` | QML 对象树 | scene graph / overlay item | overlay 子序 + `z` | `contentItem` 在显示时被重挂到窗口 overlay | 属性继承走 **parent window** 而非 visual parent；`x/y` 相对声明父 |
| **Web top layer** (`dialog.showModal()` / `popover`) | DOM 树 | UA 管理的 top layer | top layer 插入顺序（最后在上） | **仍在 DOM 原位**，只提升盒子 | 事件路径、表单归属、ARIA 关系不变；附带 inert / focus / light dismiss |
| **egui** `Area` | 无 retained 树（每帧重建） | layer 栈 | `Order` / layer + 层内顺序 | Area 按 Id 存在 Memory，绘制在 layer | `accessibility_parent`：弹层在无障碍树上挂到打开它的控件下，而不是树的根 |
| **Dear ImGui** | 无 retained 树 | `g.Windows` 窗口列表 | 窗口列表序（back-to-front）+ focus 提升 | 每个 window/popup 都是顶层窗口 | 无父子树；popup 栈（`OpenPopupStack`）单独保留 |
| **Bevy UI** | ECS 层级（`Node` 实体） | `UiStack`（每帧重建） | `ZIndex`（同级）+ `GlobalZIndex`（提升为栈根） | 普通节点，常为无父根或 `GlobalZIndex` 节点 | 子树随提升保持连续（stacking context）；picking 用 `should_block_lower` |
| **Slint** | 编译后的组件树 | 后端决定：独立 OS 窗口或嵌入 child window | 后端 / 声明顺序 | `PopupWindow` 声明在组件内，但作用域独立 | 外部不可访问 popup 内容；非模态，close-policy 控制关闭 |
| **Kivy** | retained widget 树 | `Window` 的子节点 | **Window 子节点顺序** | `ModalView.open()` 把 view 加到 `Window`（不在调用者子树内） | 生命周期手动；遮罩靠覆盖 + 消费 touch，不是模态标志 |
| **LVGL** | retained object 树 | 屏幕的四个 layer 对象 | 固定层序（bottom < screen < top < sys）+ 层内子序 | `lv_obj_set_parent(obj, lv_layer_top())` **重挂到层对象** | 层本身在对象树里；top/system 默认可点击穿透，设为 clickable 即吸收点击 |
| **WPF** `Popup` | 逻辑树（Popup 留在 logical tree） | 独立 Win32 popup 窗口（`PopupRoot` / `HwndSource`） | OS 窗口 z 序 | `Popup.Child` 不在父窗口 visual tree | DataContext / 资源仍沿逻辑树；airspace 限制（不能与 WPF 视觉交错） |
| **WinUI 3** `Popup` / `Flyout` | XAML 逻辑树 | 独立 popup root；桌面端由 `ContentIsland` + `DesktopChildSiteBridge` 承载 | popup root 在 `XamlRoot` 内容之上；独立输入焦点 | `Popup.Child` 在页面 visual tree 之外 | `XamlRoot` 绑定唯一 visual root；跨 island 需 bridge |
| **Compose** `Dialog` / `Popup` | composition（Dialog 内容是调用者的 subcomposition） | 独立 window：`Dialog` 是 `android.app.Dialog`，`Popup` 是 `WindowManager` 中的 `PopupLayout` | 窗口级 z / input，由 `WindowManager` 排序 | 内容不在调用者 view 树中 | CompositionLocal 经子组合传播；focus / back 独立处理 |
| **Avalonia** `Popup` | 逻辑树 | 两种宿主：`PopupRoot`（独立 `TopLevel`）或 `OverlayPopupHost`（父窗口 `OverlayLayer`） | 独立窗口 → OS；嵌入 → `OverlayLayer` 的可视顺序 | 不在普通 children 中 | Popup 拥有 host；`OverlayLayer` 在内容之上命中 |
| **SwiftUI** | View 树 | 表现层（`.sheet`/`.popover`）或布局内 `.overlay`/`ZStack` | 表现层拥有 dimming/dismiss/hit；`zIndex` 只排同级 | `.overlay` 是布局内前置；presentation 在视图布局之外 | 环境值传入 presented content；`.sheet` 在 compact 下自适应全屏 |

补充事实（来自官方文档）：

- **Flutter**：`OverlayEntry` 的 builder「把 widget 子树构建为目标 `Overlay` 的子节点」，
  因此拿不到声明者的 `InheritedWidget`；`OverlayPortal` 改为「把 overlay child 构建为自身的子 widget」，
  以保证继承上下文和「overlay child 不会晚于 `OverlayPortal` 销毁」，代价是实现更复杂
  （global key reparenting）。`opaque` 条目会让下方条目默认不构建，除非 `maintainState`。
- **React**：portal「只改变 DOM 节点的物理位置」，其他一切仍按 React 树——
  「child 能访问父树提供的 context，事件按 React 树冒泡」。React 不提供 z 序模型。
- **Vue**：Teleport「只改变渲染后的 DOM 结构，不影响逻辑层级」。
- **Qt Quick**：Popup 的 `contentItem` 在显示时被自动挂到窗口 overlay；
  属性继承「通过 parent window，而不是 object/visual parent」；
  官方明确记录了提升的代价：对声明树施加的 `scale` 不会作用到浮层，
  需要把同样的 scale 施加到 `Overlay.overlay`。
- **Web**：top layer 是「完全由 UA 管理的有序集合」，元素「不按文档位置正常布局，
  而是像根元素的兄弟一样生成盒子」；祖先的 `overflow`/`transform`/`z-index` 不能裁剪或遮挡它，
  但 `display:none` 的祖先仍会抑制它。`dialog.showModal()` 让文档其余部分 inert；
  `popover` 则始终非模态。只提升盒子，不移动节点。
- **egui**：没有 retained 树，Area 通过 `Order`/`LayerId` 决定层；
  但即使如此，仍提供 `accessibility_parent` 把弹层挂回打开它的控件，
  避免无障碍树里「浮在根上」。`interactable(false)` 让点击穿透。
- **Dear ImGui**：没有组件树；`g.Windows` 保持 back-to-front 顺序，`FocusWindow()` 把窗口提到最前，
  popup 恒在普通窗口之上；`g.HoveredWindow` 每帧 front-to-back 解析，
  modal popup 会阻止其后的窗口被 hover/focus。`SetNextWindowPos` 只定位，不改 z 序。
- **Bevy UI**：retained ECS 层级；`ZIndex` 只排序同级兄弟，`GlobalZIndex` 把节点提升为 stack root
  并让子树保持连续（等价于 stacking context）；`ui_stack_system` 每帧重建 `UiStack`，
  渲染与 picking 都消费它；picking 反向遍历，遇到 `should_block_lower` 即停。
- **Slint**：`PopupWindow` 声明在组件内，但形成独立作用域（外部不可访问其内容）；
  `PopupWindowLocation` 由后端选择 `TopLevel(WindowAdapter)`（真实 OS 窗口）或
  `ChildWindow(LogicalPoint)`（嵌入场景），非模态，`close-policy` 控制关闭。
- **Kivy**：`ModalView.open()` 把 view 加到 `Window`，因此它不是打开它的按钮的子节点；
  **Window 的子节点顺序同时决定绘制与 touch 优先级**；`auto_dismiss` 处理外点/Esc；
  模态感来自「覆盖全窗 + 消费 touch」，不是模态标志。
- **LVGL**：layer 是 display 拥有的永久 screen 对象（bottom / screen / top / sys），
  **层本身就在对象树里**，`lv_obj_set_parent(obj, lv_layer_top())` 是重挂而非只改绘制；
  顺序 = 固定层序 + 层内子序；top/system 默认可穿透，设为 clickable 即吸收全部点击。
- **Qt 的列表只是 bookkeeping**：`QQuickOverlay` 维护 `allPopups` / `allDrawers` /
  `mouseGrabberPopup`，但这些只用于事件路由与 dimmer 几何；
  `stackingOrderPopups()` 读的是 `paintOrderChildItems()`——**层叠顺序以 overlay 的子序为准**。
  Qt Widgets 则相反：`QDialog` / `QMenu` 都是独立原生顶层窗口，z 序由窗口管理器决定。
- **WPF**：`Popup.Child` 渲染到独立 Win32 顶层窗口（`PopupRoot` / `HwndSource`）；
  `Popup` 对象本身仍在 logical tree，DataContext/资源照常流动，但 child 不在父窗口 visual tree。
  代价是 airspace（不能与 WPF 视觉交错）与 `RenderTargetBitmap` 捕获不到。
  `AdornerLayer` 是树内真实 visual 节点（默认窗口模板的最后子节点），adorners 在内容之上
  按添加顺序绘制/命中，但仍低于 popup 窗口。
- **WinUI 3**：`Popup.Child` 在页面 visual tree 之外，由独立 popup root 承载；
  `XamlRoot` 把 popup/flyout 绑定到唯一 visual root；桌面端 out-of-tree XAML 用
  `ContentIsland` + `DesktopChildSiteBridge` 实现，独立窗口也意味着独立输入焦点。
- **Compose**：`Dialog` 是真实 `android.app.Dialog` 窗口 + `ComposeView`，
  内容是调用者的 **subcomposition**（CompositionLocal 会传播）；
  `Popup` 是 `WindowManager` 中的 `PopupLayout`；两者都由窗口级 z/input 排序，
  没有全局 overlay 栈。
- **Avalonia**：`Popup` 通过 `IPopupHost` 呈现——桌面端 `PopupRoot` 是独立 `TopLevel`，
  或 `OverlayPopupHost` 嵌入父窗口的 `OverlayLayer`；后者随窗口裁剪、不能越出 OS 窗口，
  前者是独立窗口（airspace）。
- **SwiftUI**：`.sheet` / `.popover` 是 presentation，内容在视图布局之外，由表现层拥有
  dimming/dismiss/hit；`.overlay` 是布局内的隐式 `ZStack`，`zIndex` 只排同级、不能跨容器。
  `.sheet` 在 compact 环境会自适应成全屏。

### 3.1 从调研得到的七条规律

1. **两套关系，而非一套**：声明/逻辑关系负责 context、所有权、事件；宿主/渲染关系负责布局、绘制、
   命中顺序。保留 retained 树的框架都保留了这个区分，没有一个把浮层完全折叠进绘制阶段。
2. **z 序总是宿主/渲染树上的有序集合**：retained 树用「根/层的子节点顺序」表达
   （Kivy 的 Window 子序、LVGL 的层内子序、Bevy 的 `GlobalZIndex` 栈根、QML overlay 子序、
   Flutter entry 列表）；立即模式用显式列表（ImGui `g.Windows`、egui layer）。
   即使 CSS top layer 也是 UA 维护的有序集合，而不是「绘制时随便排」。
3. **barrier 是层的命中规则，不是绘制效果**：Bevy `should_block_lower`、LVGL clickable layer、
   ImGui modal popup、Flutter `ModalBarrier`、Web 的 inert，都是「命中/焦点在这一层停止」，
   与「画在最后」是两件事。tiny_gui 的 `barrier` 三态命中与之同构。
4. **提升必须补回跨树语义**：context/属性继承（React、Vue、Qt window、Flutter OverlayPortal）、
   生命周期所有权（Flutter OverlayPortal、React 卸载语义）、锚点相对声明父（Qt Popup）、
   无障碍父级（egui）。这些都不是绘制阶段能提供的。
5. **渲染目标是后端选择**：Qt `Popup.Item` / `Popup.Window` / `Popup.Native`、
   Slint `TopLevel` / `ChildWindow` 都表明——同一个浮层模型可以嵌入场景层，也可以变成独立窗口，
   由后端/平台能力决定。**这才是「浮层作为渲染」的正确落点**：可变的是渲染目标，
   不变的是条目顺序与宿主关系。tiny_gui 的 `OverlayLayer` 就是那个渲染目标（DComp visual group）。
6. **只有无 retained 树的立即模式才能把浮层只当 layer**：egui/ImGui 没有树，所以 layer 就是模型；
   即便它们也要额外维护 `accessibility_parent` 或 popup 栈。一旦有 retained 树，
   布局约束和命中顺序就必须跟着宿主树走。
7. **宿主有三种形态，但都存在**：树内层/宿主 widget（Qt Quick / Kivy / LVGL /
   Avalonia overlay host / Bevy `GlobalZIndex` / Flutter `Overlay`）、
   独立 window/island（WPF / WinUI / Compose / Avalonia `PopupRoot` /
   Qt `Popup.Window` / Slint `TopLevel`）、独立 DOM 宿主树（React / Vue）。
   选择取决于平台是否支持多窗口、是否需要逃离窗口裁剪/airspace，不改变
   「有一个宿主结构拥有 z 序与 hit 规则」这一事实。**列表可以存在，但只能有一份顺序**：
   Qt 的 `allPopups` 不定义顺序，`stackingOrderPopups()` 读 `paintOrderChildItems()`；
   Flutter 的 entry 列表与 `Overlay` 的 Stack 子序一一对应。两者都不是「列表一套、树一套」。
   L 方案正是这个方向：`ContentStack.entries` 可以作为兼容视图存在，但顺序由树的子序决定。

### 3.2 barrier 的实现形态

barrier 是「浮层不是纯渲染」的最直接证据：它必须参与命中/焦点，而不只是绘制。

| 形态 | 代表 | barrier 存在哪 | 表现 |
|:---|:---|:---|:---|
| 条目属性 + 命中三态 | tiny_gui | `ContentEntry.barrier`（目标态 `layer.barrier`） | 未命中且 barrier → 返回 `None`，不落到内容区 |
| 遮罩 widget | Flutter | `ModalBarrier` 是 entry 中的真实 widget | 占满全屏、吸收点击、可 `dismissible` |
| inert / 焦点限制 | Web `dialog.showModal()` | UA 状态，没有 barrier 节点 | 文档其余部分 inert，焦点不能离开 dialog |
| 层的命中开关 | Bevy / LVGL / ImGui | `should_block_lower` / clickable layer / modal popup | 命中遍历在该层停止 |
| 全屏遮罩 item | Qt / Kivy | overlay 的 modal 标志或全屏 item | 拦截事件、可选 dim |

tiny_gui 的 barrier 是「条目属性 + 命中三态」，最接近 Bevy/LVGL；
它不需要额外节点，因此把 barrier 挂在层节点上（L 方案）比引入遮罩组件更贴合现有模型。

## 4. 方案对比

标签说明：A = 现状；L = Layer-as-entry（层即条目）；R = Render-only（纯渲染）；
D = Dual-parent（逻辑/渲染双父）。「C」在本仓库已指 v0.7.0 的 OverlayHost 方案；
「B」在 ADR 0002 中指 `Window._children` 混装内容与浮层的旧方案。本文都不复用这两个字母。

### A. 现状（`ContentStack` 为顺序权威）

- 优点：已稳定；DComp 视觉组、焦点遮挡、锚定布局都有测试。
- 缺点：5 份状态 + 重入集合；树序无意义；owner 与 parent 两套所有权；`_attaching`/回滚/双销毁窗口等
  都是双权威的补丁。
- 结论：不作为目标态，但**公开 API 与不变量要保留**，迁移期间不能破坏行为。

### L. 层即条目（Layer-as-entry，推荐）

```text
OverlayManager._children = [BaseLayer, OverlayLayer(active), OverlayLayer(inactive), ...]
                                   ↑ index 0        ↑ z 序 = active 层在 children 中的顺序
```

- `OverlayLayer` 持有 `ContentEntry`（component / barrier / layer_name / owner / placement /
  dismiss_on_outside_click）与 `active` 标志；`active=False` 表示「已出栈但保留层与实例」。
- 删除 `_layers`（`component.parent` 就是层）、`_host_added`（层在 children 中即宿主拥有）、
  `_owners`（`layer.entry.owner`）、`_attaching`（先建层再 mount，重入 push 直接命中 parent 层）。
- `ContentStack` 变成 facade：`entries` 由 active 层投影，`push/pop/dispose` 转调 manager。
- 优点：顺序/元数据只有一份；`move_to_front` = 移动子节点；树的 `_children` 顺序获得业务含义；
  可删掉 ADR 0002 的至少 2 条不变量（`_layers` 一致性、`_children` 无业务含义）和约 200–300 行状态代码。
- 渲染边界不变：渲染器仍只消费 `layer.visual_token`；barrier / owner / placement
  不进入渲染器，分层职责不变。
- 代价：`ContentStack` 独立使用（无宿主）的测试要改为 manager fixture；索引需要在
  「栈索引」与「children 索引」间映射；`OverlayManager.add_child` 需要限制为层节点。
- 风险：中低；可双写过渡。

> **回应「Flutter 也保留 entry 列表」**：Flutter 的 `Overlay` 用 entry 列表构建 Stack 子节点，
> 列表顺序与 render object 子序是同一条；tiny_gui 的问题是 `_entries` 与 `_children`
> 互不相干。L 不是消灭条目，而是让树序就是条目序。

### R. 纯渲染提升（Render-only，不推荐）

浮层组件保留在声明父下，布局/绘制/命中在窗口层另行处理：

- 布局：浮层必须拿到窗口约束、脱离父容器裁剪、按窗口坐标落位——`layout()` 的
  「constraints go down」链条被打破。
- 绘制：`Component.paint` 沿父链 `translate(offset)`；祖先的滚动偏移/Transform 会污染浮层，
  必须跳过子树、改用窗口坐标重画。
- 命中：`find_component_at` 沿父链递归；必须维护一份「top layer 顺序」并优先命中，
  这份顺序最终还是要存起来。
- 生命周期：声明父卸载时浮层要级联销毁；如果仍在父的 `_children` 中，天然跟随，
  但「已弹出、父仍存活」与「父已卸载、浮层还在动画」需要额外规则。
- core 成本：`parent` 目前同时服务 `get_absolute_position`、`paint`、`find_component_at`、
  `update_absolute_position`、`unmount`、`get_root_window`、视口剔除、视觉组归因、
  滚动偏移。拆成 logical/layout/paint 三个父关系是 core 级重构。
- 结论：不做。它把复杂度从 `ui/overlay/` 搬进 `ui/core.py`，且无法消除「top layer 有序集合」。

### D. 完整 logical/render 双父模型（未来方向）

显式区分 `logical_parent`（context/所有权/事件）与 `render_parent`（布局/绘制/命中），
是 R 的前置条件，也是 React/Flutter OverlayPortal 的模型。
tiny_gui 现在用 `owner` + mount 期 context 捕获近似了 D 的一半。
本 ADR 只实施 D 的最小部分（把 `owner` 显式化为 `logical_parent`，并让声明关系可用于
context/所有权/只读遍历），不实施完整的 layout/paint 双父。

## 5. 决策

1. **采纳 P1**：目标态为 L。`OverlayLayer` 即条目，z 序 = `OverlayManager._children` 顺序；
   barrier / owner / placement / dismiss 挂在层节点；`ContentStack` 退化为 facade，
   保留公开 API 与兼容别名。
2. **拒绝把 P2 作为整体架构，但采纳其「渲染目标可替换」的部分**：浮层不是纯渲染；
   保留 `OverlayLayer` 作为**渲染单元**（DComp visual group / 独立 surface / 脏区单元），
   它对应 Qt 的 `Popup.Item` 与 Slint 的 `ChildWindow`——同一个条目模型可以落到不同渲染目标，
   但顺序、barrier、owner 仍由树节点承载。这是「浮层作为渲染」的正确落点。
3. **保留并显式化逻辑父/宿主父分离**：`parent` = 宿主父（布局/绘制/命中）；
   `owner` 升级为 `logical_parent` = 声明父（context/生命周期/所有权）。
   一个组件可以同时是声明树中的子节点与宿主层中的视觉节点；`logical_children` 是只读视图，
   不参与布局/绘制/命中，也不重复挂载/卸载。
4. **浮层放置是每实例策略**：`inline` / `overlay`（可用 `Portal` 显式表达），
   类属性只提供默认值；`_OverlayComponentBase`、`Portal`、`Window.show_overlay`
   统一走 `OverlayHost.adopt / release / dispose`，不保留四套入口。
5. **延迟 adopt**：首次 `show()` / `open=True` 时才建层；声明但从未显示的组件不占层。
   出栈保留与 `dispose` 语义不变。
6. **不实施 R**。若未来出现以下任一条件，再单独立 ADR：
   - 第二个真实渲染后端要求独立 render tree；
   - 多窗口 / 跨窗口浮层；
   - 需要对浮层做与内容区不同的布局算法（不只是 placement）。
7. **迁移节奏**：本 ADR 只定方向与不变量；实施拆成可回滚的小步（见 §7），
   每步保持 `uv run ruff check` / `uv run mypy src` / `uv run pytest` 全绿。

## 6. 目标态不变量

1. `OverlayManager._children[0] is BaseLayer`；其余子节点必须是 `OverlayLayer`。
2. **z 序 = `_children` 中 active 层的顺序**；绘制、命中、视觉组声明、焦点遮挡都只读这一顺序。
3. 每个浮层组件至多属于一个层；`active` 层的 `child` 不为 None。
4. 条目元数据只存在于 `layer.entry`；不存在 `_layers` / `_host_added` / `_owners` 并行表。
5. `component.parent` 是宿主父（content 父或 `OverlayLayer`）；`layer.entry.owner` /
   `component.logical_parent` 是声明父。
6. 出栈保留的层 `active=False` 且 `visible=False`；不参与布局/绘制/命中/视觉组，但可再次入栈复用。
7. 入栈顺序：先创建/复用层并挂到 manager，再 `mount()` 组件；`on_mount` 自注册时
   `component.parent` 已是层，重入 `push` 只更新条目元数据，不创建第二个层。
8. 布局契约不变：manager/layer tight = 窗口；非锚定 child loose 窗口 + `(0,0)`；
   锚定 child 由 `OverlayPlacement` 落位；隐藏层跳过。
9. 命中三态不变：命中浮层 → 组件；barrier 未命中 → `None`；其余 → BaseLayer → fallback。
10. 焦点遮挡不变：内容组件看所有 active 可见 barrier；浮层组件只看其上方 active 层的 barrier。
11. **两个关系只各走各的**：context/所有权/级联只沿 `logical_parent`；
    布局/绘制/命中/焦点只沿 `parent`。任何代码不得混用两者。
12. `logical_children` 是只读投影，不得驱动 `mount` / `unmount` / `layout` / `paint`；
    避免同一次卸载沿两条链各走一遍。

## 7. 迁移步骤（若批准）

| 步骤 | 改动 | 验证 |
|:---|:---|:---|
| 0 | 补 characterization 测试：顺序/重排、pop 复用、owner 级联、barrier 焦点、脏区归因、重入 mount | 现有行为锁定 |
| 1 | `OverlayLayer` 增加 `entry` / `active`；`_attach_overlay_entry` 改为「先建层 → attach → mount」 | 重入/回滚用例通过 |
| 2 | `push/pop/dispose` 双写：同时维护 `_entries` 与 `_children` 顺序，断言两者一致 | 全量 pytest；不一致即暴露 |
| 3 | 读路径切到 children 顺序：`visual_layers` / `find_component_at` / `handle_overlay_outside_press` / `is_blocked_by_opaque` / `layer_dirty_reports` | 顺序/焦点/命中/脏区测试 |
| 4 | 删除 `_layers` / `_host_added` / `_owners` / `_attaching`；`entries` 改为投影 | 相关单测改写 |
| 5 | `ContentStack` 降为 facade（保留 `push/pop/dispose/entries/owner_of/is_blocked_by_opaque/contains`），标记旧入口 deprecated | 兼容测试 |
| 6 | 更新 ADR 0002 不变量 4、`GUIDE_content_stack.md`、`GUIDE_rendering.md` 的视觉组说明 | 文档一致性 |

回滚策略：步骤 2 的双写是安全网；步骤 3 可按读路径逐个切；步骤 4 前 `ContentStack`
仍可独立工作。任一步失败可停在「双写但读旧路径」的状态。

宿主关系部分（可与顺序部分独立实施）：

| 步骤 | 改动 | 验证 |
|:---|:---|:---|
| H1 | `ContentEntry.owner` 暴露为 `logical_parent`；`Component.logical_parent` 只读属性；`logical_children` 只读投影 | context / owner 级联 / devtools 视图用例 |
| H2 | 统一 `OverlayHost.adopt / release / dispose`；`_OverlayComponentBase`、`Portal`、`show_overlay` 全部委托 | Portal / 基类 / show_overlay 行为不变 |
| H3 | 延迟 adopt：首次 `show()` / `open=True` 建层；声明未显示不占层 | 现有「mount 即注册」用例改写，确认无泄漏 |

## 8. 风险与缓解

| 风险 | 缓解 |
|:---|:---|
| `ContentStack` 是 `core` 公开导出，外部可能直接构造 | facade 保留构造参数与常用方法；无宿主时抛明确错误或退化只读；0.x 兼容说明 |
| 栈索引 vs children 索引（含 inactive 层）映射错误 | 显式 `_active_index_to_child_index()` + 单测覆盖插入/重排/隐藏层交错 |
| `on_mount` 自注册重入 | 先挂层再 mount；重入只更新 entry；用现有 `test_reentrant_registration_*` 锁定 |
| 直接 `overlay.unmount()` 留下 inactive 层 | `Component.unmount` 检测 parent 为 `OverlayLayer` 时通知 manager 摘层；补测试 |
| `OverlayManager.add_child` 被外部误用 | 覆写并只接受 `OverlayLayer`；内容走 `add_content` |
| 性能（扫描 children 代替 dict） | 层数量通常 < 10；O(n) 扫描可接受；若成热点再加索引缓存（派生，不权威） |
| owner 级联重入 | 沿用 ADR 0002 的快照 + 幂等门；测试已有 |
| `logical_children` 被误用驱动 layout/mount/unmount | 只读投影 + 文档禁止 + 断言/单测：布局与生命周期只走 `parent` / owner 级联 |
| 延迟 adopt 增加首次 show 延迟 | DComp 表面本就按需创建；测量首帧，必要时对高频浮层预创建（保留层） |

## 9. 明确不做的事

- 不把 Modal/Dialog/Drawer 改成「内容区普通组件 + paint 时置顶」。
- 不删除 `OverlayLayer`（它是布局盒 + 视觉组 token，删了会把 placement/tight 约束推给每个弹层）。
- 不新增第三套父子关系（`parent` / `owner` 之外）。
- 不在本 ADR 内改 `ContentStack` 的公开签名；facade 只做转发与投影。
- 不把 `OverlayManager` 合并回 `Window`（ADR 0002 已论证 Window 会重新变胖）。

## 参考

**本仓库**

- [ADR 0002：浮层职责与入口收敛](0002-overlay-consolidation.md)
- [ADR 0003：渲染器接口](0003-renderer-interface.md)
- [浮层宿主指南](../GUIDE_content_stack.md)
- [分层渲染](../GUIDE_rendering.md)
- `core/content_stack.py`、`ui/overlay/overlay_manager.py`、`ui/feedback/_overlay_base.py`

**外部**

- React `createPortal`：<https://react.dev/reference/react-dom/createPortal>
- Vue `<Teleport>`：<https://vuejs.org/guide/built-ins/teleport.html>
- Flutter `OverlayEntry` / `OverlayPortal`：
  <https://api.flutter.dev/flutter/widgets/OverlayEntry-class.html>、
  <https://api.flutter.dev/flutter/widgets/OverlayPortal-class.html>
- Qt Quick `Popup`：<https://doc.qt.io/qt-6/qml-qtquick-controls-popup.html>
- CSS Position 4 top layer：<https://drafts.csswg.org/css-position-4/#top-layer>
- `<dialog>.showModal()`：<https://developer.mozilla.org/en-US/docs/Web/API/HTMLDialogElement/showModal>
- Popover API：<https://developer.mozilla.org/en-US/docs/Web/API/Popover_API>
- egui `Area`：<https://docs.rs/egui/latest/egui/containers/struct.Area.html>
- Dear ImGui：<https://github.com/ocornut/imgui>
- Bevy UI `ZIndex` / `GlobalZIndex` / `UiStack`：
  <https://docs.rs/bevy_ui/latest/bevy_ui/struct.ZIndex.html>、
  <https://docs.rs/bevy_ui/latest/bevy_ui/struct.GlobalZIndex.html>、
  <https://docs.rs/bevy_ui/latest/bevy_ui/struct.UiStack.html>
- Slint `PopupWindow`：<https://docs.slint.dev/latest/docs/slint/reference/window/popupwindow/>
- Kivy `ModalView`：<https://kivy.org/doc/stable/api-kivy.uix.modalview.html>
- LVGL screen layers：<https://lvgl.io/docs/open/main-modules/display/screen_layers>
- Qt Quick `Overlay`：<https://doc.qt.io/qt-6/qml-qtquick-controls-overlay.html>
- WPF `Popup` overview：<https://learn.microsoft.com/en-us/dotnet/desktop/wpf/controls/popup-overview>
- WPF adorners：<https://learn.microsoft.com/en-us/dotnet/desktop/wpf/advanced/adorner-overview>
- WinUI `Popup`：<https://learn.microsoft.com/en-us/windows/windows-app-sdk/api/winrt/microsoft.ui.xaml.controls.primitives.popup>
- WinUI `XamlRoot`：<https://learn.microsoft.com/en-us/windows/windows-app-sdk/api/winrt/microsoft.ui.xaml.xamlroot>
- Compose `Dialog` / `Popup`：<https://developer.android.com/reference/kotlin/androidx/compose/ui/window/package-summary>
- Avalonia `OverlayLayer`：<https://docs.avaloniaui.net/api/avalonia/controls/primitives/overlaylayer>
- Avalonia `OverlayPopupHost`：<https://docs.avaloniaui.net/api/avalonia/controls/primitives/overlaypopuphost>
- SwiftUI `overlay(alignment:content:)`：<https://developer.apple.com/documentation/swiftui/view/overlay(alignment:content:)>
- SwiftUI `zIndex`：<https://developer.apple.com/documentation/swiftui/view/zindex(_:)>
