# Windows 真实后端手动验证清单

> 对应 `TODO.md` T5.3「真实后端测试」。
> 最后校验：2026-10-25（tiny_gui 0.7.0，提交含 T5.3 测试）。
> 适用环境：Windows 10/11 交互式桌面（非服务会话）。CI / 远程终端默认只跑 headless。

## 1. 自动化部分（可重复执行）

```powershell
# 真实窗口生命周期 / DComp 分层 / 设备丢失注入 / DPI 事件 / 资源释放
$env:TINY_GUI_REAL_WINDOW_TESTS = "1"
.venv\Scripts\python -m pytest tests/platform/test_real_backend.py -q

# 既有真实窗口冒烟（IWindow 契约 + DComp 合成提交）
.venv\Scripts\python -m pytest tests/platform/conformance/test_window_contract.py tests/platform/test_dcomp_renderer.py -q
```

等价开关：`pytest --windows-gui`。未启用时这些用例显示为 skipped，不拉长 headless 回归。

自动化已覆盖：

| 场景 | 用例 |
|:---|:---|
| 创建 → 绘制 → resize → 最小化/恢复 → 关闭 → 重建 | `TestRealWindowLifecycle` |
| DComp 脏层局部重绘、浮层移除后组表面释放 | `TestRealLayeredRendering::test_dirty_overlay_repaints_only_its_layer` |
| DComp `Commit` 注入 `DXGI_ERROR_DEVICE_REMOVED` 后下一帧重建 | `TestRealLayeredRendering::test_device_lost_injection_recovers_next_frame` |
| `WM_DPICHANGED` 事件 → 重布局 → 逻辑尺寸按总缩放换算 | `TestRealDpiSwitch` |
| 窗口销毁后 HWND / 路由表 / 渲染器窗口资源 / 工厂引用计数 | `TestRealResourceLifecycle` |

以下场景依赖真实显示器/桌面/驱动，无法在 CI 自动化，按手动步骤验证。

## 2. 手动验证步骤

### M1. DComp 分层隔离（浮层动画不重绘 base 层）

1. 以 DComp 后端启动示例：`$env:TINY_GUI_RENDERER="dcomp"; .venv\Scripts\python examples\demo_complete.py`；
2. 打开任意浮层（Select / Menu / Dialog / Tooltip），让浮层内动画或输入光标持续闪烁；
3. 使用 GPUView / PresentMon 或渲染器调试日志确认：只有浮层视觉组产生表面更新，base 组提交次数不随浮层动画增长；
4. 关闭浮层：浮层表面释放，base 层内容完整、无残影。

预期：base 层画面稳定，无整窗闪烁；关闭浮层后无残留像素。

### M2. 设备丢失与自动恢复（真实 GPU 重置）

1. 启动示例并保持窗口可见，确认日志出现 `[DComp]` 初始化成功；
2. 按 `Win + Ctrl + Shift + B` 触发显示驱动重置（或使用显卡厂商工具触发 TDR）；
3. 观察窗口：应在 1–2 帧内整窗重绘恢复，内容不丢失；
4. 在 10 秒内重复 4 次以上：日志应出现 `Layered rendering disabled`，渲染器降级 D2D 单层；
5. 重启应用后分层能力恢复（降级只在进程内有效）。

预期：前 3 次自动恢复；超过 3 次降级为单层但画面仍可用；无崩溃、无卡死。

### M3. 逐显示器 DPI 切换（Per-Monitor DPI）

前置：两块缩放比例不同的显示器（例如 100% 与 150%）。

1. 将窗口从 100% 显示器拖到 150% 显示器；
2. 检查：布局尺寸按新 DPI 重算、文本清晰不模糊、边框/圆角不变形、鼠标命中位置偏移为 0；
3. 打开 Input，确认 IME 候选窗口与光标位置对齐（不偏移到屏幕左上角）；
4. 拖回原显示器，重复检查；
5. 切换系统缩放（设置 → 显示 → 缩放）后重启应用，确认首次布局正确。

预期：跨屏拖动无闪烁/错位；IME 候选框跟随光标。

### M4. 多显示器坐标与显示器切换

1. 将窗口拖到副屏（左右/上下排列各测一次）；
2. 触发 `on_monitor_changed`（示例中打印日志），确认 `monitor_id` 变化、工作区坐标正确；
3. 对副屏执行最大化和全屏，确认铺满目标显示器而非主屏；
4. 断开副屏（或切换投影模式），确认窗口回到可用工作区且未消失。

预期：显示器事件只触发一次；全屏/最大化目标正确。

### M5. 窗口生命周期与重建

1. 连续执行 20 次：启动示例 → 最小化 → 恢复 → 关闭；
2. 每次关闭后确认任务栏无残留窗口、托盘图标已移除、进程可正常退出；
3. 在 20 次循环中观察任务管理器：GDI 对象、USER 对象数量不持续增长；
4. 同一进程内关闭窗口后重新创建窗口（示例中的重建路径或测试 `TestRealWindowLifecycle`），确认新窗口可正常绘制。

预期：GDI/USER 对象在 ±10 范围内波动；无“僵尸窗口”。

### M6. D2D 回退路径视觉一致性

1. `$env:TINY_GUI_RENDERER="d2d"; .venv\Scripts\python examples\demo_complete.py`；
2. 对照 DComp 截图检查：文字、圆角、渐变、阴影、浮层层级一致；
3. 检查 resize 时无整窗闪白（D2D 单层整窗重绘属预期）。

预期：两种后端渲染结果一致；D2D 在 Win7 兼容路径可用。

### M7. 资源泄漏（渲染器 / COM）

1. 打开任务管理器 → 详细信息，添加“GPU 专用内存”“句柄数”“线程数”列；
2. 循环创建/关闭窗口 20 次（可用 `tests/platform/test_real_backend.py::TestRealResourceLifecycle` 作为最小复现）；
3. 记录关闭前后的 Direct2D 工厂引用计数（`d2d_renderer._d2d_factory_refcount`）与句柄数；
4. 预期：最后一个渲染器 `shutdown()` 后引用计数回到基线；句柄数不随循环线性增长。

## 3. 判定与记录

- 任一场景失败：记录 Windows 版本、显卡型号/驱动、DPI 布局、后端（`TINY_GUI_RENDERER`）、日志片段，并在 `TODO.md` 7 节证据索引补链接；
- 通过后在提交信息中注明“手动验证清单已执行（日期 / 环境）”；
- 本清单中的命令/类名可用 `grep` 在仓库中定位，文档更新时同步修改“最后校验”。
