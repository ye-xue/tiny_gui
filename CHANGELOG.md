# Changelog

## v0.6.0 - 响应式列表与渲染流程重构

> ⚠️ **破坏性变更**：Match/Show 改为仅支持 builder 模式（延迟创建）；窗口事件分发与渲染坐标体系调整，依赖旧内部 API 的代码需适配。

- **响应式列表**：新增 `create_reactive_list` 响应式数据源，ForEach 与 VirtualTable 统一对外接口
  - ForEach 直接响应 list 的增删改操作（`append`/`remove`/下标赋值/`clear`，类似 Vue 的 v-for）
  - VirtualTable 数据修改统一走响应式 list 接口，自动增量刷新；整表替换用 `records = new_list`
- **响应式系统重构**：批处理、所有者树、安全性
- **Window 重构**：事件/平台/框架逻辑集中到 Window，重新设计事件分发、鼠标跟踪、点击合成与输入法路由；窗口句柄与渲染职责收敛
- **渲染流程重构**：组件全面改为局部坐标 (0,0) 渲染，引入宽度/高度与懒加载绝对位置缓存，支持效果组件叠加
- **效果组件**：新增 `effects/` 分类（Opacity、Transform、ClipRect、ClipPath、Shadow、Border、Background、Visible、Disabled），调整 Transform/ClipPath 构造函数
- **控制流组件**：Match/Show 改为 builder 模式（延迟创建）；ForEach 重构对齐 v-for 语义
- **多色渐变**：Container 支持多色渐变颜色列表
- **图表拆分**：Chart 拆分公共/渲染 mixin，调整测量 API
- **修复**：Text 多码点（emoji 序列）选择错误、调整窗口大小时 d2d 后端异常、虚拟表格多项问题、条件组件隐藏后仍参与布局、事件传播相关问题
- **其他**：`run_in_background` 默认使用单窗口 event_loop；全屏示例改为响应式

## v0.5.1 - 顶层导出白名单瘦身

> ⚠️ **破坏性变更**：顶层 `tiny_gui` 的导出从 256 个收缩为精选白名单（27 个），其余功能请从对应子模块导入。

- **顶层导出瘦身**：`src/tiny_gui/__init__.py` 不再聚合各子模块的全部 `__all__`，改为显式白名单
  - 保留：响应式 API（`create_signal`/`create_computed`/`create_effect`）、后台任务（`run_in_background`/`BackgroundTask`/`TaskPriority`）、路由（`Router`/`RouterView`）及常用组件（`Window`/`Component`/`Column`/`Row`/`Container`/`Stack`/`Center`/`Padding`/`SizedBox`/`Expanded`/`ListView`/`Text`/`Button`/`Input`/`Checkbox`/`Dialog`/`Message`/`Show`/`ForEach`）
  - 迁移：完整组件与枚举 → `tiny_gui.ui`；主题令牌 → `tiny_gui.theme`；事件/动画/Overlay/定时器等核心功能 → `tiny_gui.core`；平台抽象 → `tiny_gui.platform`
- **修复 demo_timer_api.py**：顶层不提供 `timer_manager` 全局单例，示例改为通过 `window.timer_manager` 访问
- **修复 demo_lifecycle.py / demo_virtual_table.py / 相关测试**：非白名单名字改用子模块导入
- **README 补充「导入约定」小节**：明确各导入入口与白名单规则；生命周期示例改用 `window.timer_manager`

## v0.4.2 - 颜色系统统一与规范补全

- **Color 类统一**：颜色转换逻辑统一到 `platform/rendering.Color`，`DesignTokens` 只定义颜色值不负责转换
  - `Color.from_hex` 增强：支持 `#RGB`/`#RRGGBB`/`#RRGGBBAA`/`rgb()`/`rgba()`/元组输入
  - 新增 `Color.to_rgb()`/`to_hex()`/`lighten()`/`darken()`/`with_alpha()` 方法
  - `ColorTokens.to_rgb`/`DesignTokens.hex_to_rgb`/`ColorAccessor.to_rgb`/`get_lighter_color`/`get_darker_color` 全部委托 `Color`
  - 消除 `ColorTween._parse_color`、`implicit_animations` 内联解析等重复实现
- **§17 effective_xxx 出口补全**：Button/Avatar/Progress/Tag 样式参数默认 `None`，补全 `effective_xxx` property（用户值优先于默认值），render/layout 统一读取 effective_xxx
- **§19 icon.py 布局修复**：Svg 子组件改用 `set_bounds_internal`（含居中偏移），不再手动设置 `offset_x/offset_y/x/y`
- **§6 硬编码颜色清理**：tag/alert 的 `_TYPE_COLOR_MAP` 改用 DesignTokens；新增 `ColorTokens.BLACK`/`RATE_COLOR` 令牌（modal/rate）
- **日志规范化**：9 处 `print + traceback` 改为 `logger`；5 处静默吞异常补充 `logger.warning`；删除未使用 import
- **测试清理**：删除使用过时 API 的 `test_feedback_components.py`（已被专门测试覆盖），移除 `pyproject.toml` 的 `--ignore`

## v0.4.1 - 组件增强与路由调整

- **路由系统**：倾向 Vue 风格，添加声明式使用方式及示例
- **SVG 组件**：独立出 `Svg` 组件，完善 SVG 解析（正确解析 Ghostscript Tiger）
- **快捷键**：支持键盘与鼠标配合（如 Ctrl+左键点击）
- **组件修复**：Carousel 白屏、Menu 子目录文字、Drawer 显示、Row 布局、GridView 等
- **DatePicker**：添加切换年功能
- **Tooltip/Chart**：Tooltip 支持独立使用，Chart 集成 Tooltip 显示

## v0.4.0 - 布局与交互完善

- **RadioGroup**：使用 RadioGroup 控制整个单选的互斥
- **滚动条**：调整默认滑块大小
- **Tag**：移除高度参数，统一使用设计令牌
- **文本光标**：宽度调整为 2，修复选择多行文本末尾时抖动
- **Column/Row**：补充布局测试，修复 Row 布局错误
- **示例完善**：各布局参数演示（Padding/SizedBox/Align/Checkbox 等）

## v0.3.0 - 帧调度重构

- **变更前**：`schedule_repaint` 使用 `PostMessage` 发送自定义消息，动画帧与用户事件在消息队列中竞争，导致界面卡死
- **变更后**：采用 Flutter VSync 驱动模型，使用 `SetTimer` + `WM_TIMER` 模拟 VSync
- **收益**：
  1. 动画不再阻塞用户交互（`WM_TIMER` 最低优先级）
  2. 帧率自动适配显示器刷新率（60Hz/120Hz/144Hz）
  3. One-shot 定时器防止帧堆积
  4. `_frame_scheduled` 标志防止重复调度

## v0.2.0 - 焦点管理重构

- **变更前**：使用全局单例 `FocusManager`，平台层直接操作焦点状态
- **变更后**：每个 `Window` 实例拥有独立的 `FocusManager`
- **收益**：
  1. 解耦了平台层与 UI 逻辑
  2. 为窗口级状态隔离奠定了基础
  3. 提高了单元测试的可执行性（可独立测试 Window 的焦点行为）
