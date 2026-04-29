# Tiny GUI 架构设计原则

本文档记录了 `tiny_gui` 的核心设计哲学与架构约束。所有新功能的开发与重构都应遵循以下原则。

## 1. 分层架构与职责分离 (Layered Architecture)

系统严格划分为三层，各层之间通过明确的接口交互：

| 层级 | 职责 | 示例模块 |
| :--- | :--- | :--- |
| **平台层 (Platform)** | **翻译与转发**。负责调用操作系统 API，将底层消息（如 Windows Message）转换为框架统一的 `Event` 对象，并分发给对应的 `Window`。**严禁包含任何 UI 业务逻辑。** | `windows_window_manager.py`, `rendering.py` |
| **窗口层 (Window)** | **调度与管理**。作为根组件，管理其内部的生命周期、渲染循环、焦点状态 (`FocusManager`) 和 Z轴顺序 (`ZIndexManager`)。它是 UI 逻辑的入口。 | `window.py` |
| **组件层 (Component)** | **自治与表现**。每个组件负责自身的布局计算、事件响应和视觉渲染。组件应尽可能保持无状态或状态内聚。 | `input.py`, `button.py`, `core.py` |

### 关键规则：
*   **平台层不感知焦点**：`PlatformWindowManager` 不知道谁是焦点，它只负责把键盘事件扔给 `Window`。
*   **窗口层统一管理**：`Window` 拥有独立的 `FocusManager` 实例，负责决定谁该接收键盘输入。
*   **平台层不遍历组件树**：严禁在平台层实现 `_find_focused_textfield()`、`_dispatch_timer_to_components()` 等递归查找函数。
*   **平台层不访问组件内部属性**：不要调用 `component._xxx` 或检查 `isinstance(component, Input)`。

### 已重构的违规点（v0.2.1）：

| 违规函数 | 重构方案 |
|---------|----------|
| `_find_focused_textfield()` | 删除，改为在 `Window` 中通过 `focus_manager.get_focused_component()` 获取 |
| `_dispatch_timer_to_components()` | 删除，改为 `Window.handle_timer_event()` 递归分发 |
| `_handle_mouse_tracking()` | 删除，改为 `Window.handle_mouse_tracking()` |
| 直接调用 `text_field._insert_char()` | 改为 `Input.handle_char_input()` → `Window.handle_char_input()` |
| 直接操作 IME 状态 | 改为 `Window.handle_ime_composition()` 等方法 |

## 2. 逻辑像素与 DPI 缩放 (Logical Pixels & DPI Scaling)

为了保证在不同分辨率屏幕下的显示一致性，框架全面采用**逻辑像素**体系：

*   **组件坐标**：所有组件的 `x, y, width, height` 均使用逻辑像素（浮点数）。
*   **窗口尺寸**：窗口创建时使用逻辑像素，平台层负责转换为物理像素。
*   **事件坐标**：平台层将物理像素坐标转换为逻辑像素后分发给组件。
*   **渲染转换**：渲染层在调用底层绘图 API 时，自动根据当前窗口的 DPI 缩放比例将逻辑像素转换为物理像素。
*   **禁止硬编码**：组件开发中严禁直接使用物理像素值进行布局计算。

### DPI 转换职责划分

| 层级 | 职责 | 示例 |
| :--- | :--- | :--- |
| **组件层** | 只使用逻辑像素 | `self.width = 100` |
| **窗口层** | 保持逻辑像素 | `window.width = 500` |
| **平台层** | 负责所有 DPI 转换 | 创建窗口、事件坐标、渲染 |

**关键规则**:
- ✅ 组件和窗口层永远不知道物理像素的存在
- ✅ 平台层是唯一的 DPI 转换点
- ✅ 避免在多处进行 DPI 转换导致的精度损失

### 已修复的 DPI 问题（v0.2.2）

| 问题 | 原因 | 修复方案 |
| :--- | :--- | :--- |
| **窗口尺寸不断增长** | `_on_paint` 中直接将物理像素赋值给逻辑像素变量 | 在 `Window._on_paint()` 中将 `get_client_rect()` 返回的物理像素转换为逻辑像素后再赋值 |
| **滚动条超出可视区域** | ListView 将滚动条放在内容右侧而非视口右侧 | 修改为 `viewport_width - scrollbar_width` |
| **布局约束传递错误** | Window 传递给子组件的约束值不正确 | 确保 `self.width/height` 始终为逻辑像素，布局时直接传递 |

## 3. 组件自治与生命周期 (Component Autonomy)

*   **自包含渲染**：组件的 `render` 方法应独立完成绘制，不依赖外部上下文的状态。
*   **生命周期钩子**：提供 `before_mount`, `on_mount`, `on_unmount` 等标准钩子，用于资源初始化与清理。
*   **事件冒泡**：事件从目标组件开始，沿 `parent` 链向上传播。组件可以通过 `event.stop_propagation()` 拦截事件。

## 4. 响应式数据驱动 (Reactive Data Flow)

*   **create_signal & create_computed**：推荐使用 `create_signal` 和 `create_computed` 管理组件状态。
*   **自动订阅**：组件通过 `create_effect` 订阅数据变化，当数据更新时自动触发 `mark_layout_dirty()` 和重绘。
*   **避免手动刷新**：尽量减少直接调用 `_trigger_repaint()`，优先通过响应式系统驱动 UI 更新。
*   **自动生命周期管理**：使用 `Component.create_effect()` 创建的副作用会自动绑定到组件生命周期，组件销毁时自动清理，无需手动管理订阅列表。

## 5. 主题与设计令牌 (Theming & Design Tokens)

*   **统一调色板**：所有颜色、间距、圆角必须通过 `DesignTokens` 获取，禁止在组件中硬编码十六进制颜色值。
*   **动态切换**：框架支持运行时切换主题（Light/Dark），组件应通过监听主题变更或引用 Token 自动适配。

## 6. 平台无关性目标 (Platform Agnostic Goal)

虽然目前主要实现为 Windows 平台，但架构设计需为跨平台预留空间：
*   **抽象接口**：平台功能（如窗口管理、渲染）必须通过 `IWindowManager`, `IGraphicsContext` 等接口定义。
*   **逻辑下沉**：复杂的 UI 交互逻辑（如输入法处理、拖拽选择）应尽量在组件层或窗口层实现，而非绑定在特定平台的消息处理中。

## 7. 定时器与动画 (Timers & Animation)

*   **跨平台实现**：使用 `threading.Timer` 实现，不依赖特定平台的 API。
*   **主线程调度**：通过 `set_scheduler()` 将回调调度到主线程执行，避免 UI 更新的线程安全问题。
*   **一次性定时器**：使用 `timer_manager.set_timer(callback, interval_ms)` 创建一次性定时器。
*   **重复定时器**：使用 `timer_manager.set_interval(callback, interval_ms)` 创建重复执行的定时器。

---

## 附录：焦点管理重构记录 (v0.2.0)

*   **变更前**：使用全局单例 `FocusManager`，平台层直接操作焦点状态。
*   **变更后**：每个 `Window` 实例拥有独立的 `FocusManager`。
*   **收益**：
    1.  解耦了平台层与 UI 逻辑。
    2.  为多窗口应用奠定了基础。
    3.  提高了单元测试的可执行性（可独立测试 Window 的焦点行为）。
