# TODO

> 基线：commit `d4203fe`（0.8.0；ruff 0 / mypy 0（205 文件）/ pytest 5816 passed, 18 skipped）
> 来源：2026-10-29 全项目 Code Simplifier 审查 + 逐项复核；行号锚定 `d4203fe`，实施时以当前代码为准。
> 规则：每步完成即跑三条门禁；批次结束提交一次并从本文件删除该批次（归档到提交信息）。

## 门禁

```bash
uv run ruff check src tests examples
uv run mypy src
uv run pytest
# 涉及 D2D / 窗口消息的步骤，另跑 Windows 真后端（7 用例）
uv run pytest --windows-gui
```

---

## 批次 2 · P3 行为风险修复

- [ ] **S2.1 TimerManager 单调度器字段**
  - `core/timer_manager.py`：`set_scheduler` 只保存一个 `_scheduler` + `_scheduler_accepts_priority: bool`；删除 `_scheduler_with_priority`
  - `clear_scheduler()` 必须同时复位优先级能力，避免“已清除但定时器仍被调度”
  - `tests/core/test_timer_manager.py:138` 补断言；`test_timer_priority.py` 保持通过
  - 验收：timer 相关 pytest

- [ ] **S2.2 D2D `measure_text` 一次到位**
  - `platform/windows/d2d_renderer_impl.py:443-525` 删除重复测量实现（~85 行），改为持有缓存的测量专用 `D2DGraphicsContext(None, ...)` 并委托 `measure_text`（对齐 `HeadlessRenderer` 模式）
  - 共享 `_measure_cache` / `_shared_text_formats` 行为保持不变；字重统一走 `_DWRITE_WEIGHT_MAP`，消除“300 测量成 300、绘制成 400”的不一致
  - 验收：mypy；headless 全量；`--windows-gui`；手动跑 `examples/platform/demo_window.py` 与含粗体/细体文本的 demo；记录无法自动覆盖的点

---

## 批次 3 · P2 结构性重构（按价值/风险排序）

- [ ] **S3.1 Effects 继承基类**
  - `effects/{opacity,clip_rect,transform}.py` 改为继承 `_SingleChildEffectBase`，删除重复的 `get_preferred_size`/`layout`/`_child` 挂接；`Transform` 保留 `_allows_subtree_culling = False`
  - 验收：effects pytest

- [ ] **S3.2 ControlFlow 去重**
  - `_destroy_child` 在 show/dynamic/switch/provider/error_boundary 各一份 → 上移 `_SingleChildControlFlow`
  - “建子树 owner → `_run_builder` → 失败回滚 → TypeError 判定”块（show/dynamic/switch/for_each/index/provider）合并为 `_build_single_child(builder, *args)`；ErrorBoundary 保留边界变体
  - 验收：control_flow + reactive pytest

- [ ] **S3.3 `_flex_container` 清理**
  - 非 flex 子组件与“无界主轴下的 flex 子组件”布局体合并；`final_main = main_max` + `if …: pass` 分支改为循环后统一计算
  - 验收：layouts pytest

- [ ] **S3.4 Wrap 轴抽象合并（中风险）**
  - `ui/layouts/wrap.py:111-570` 横/纵两套实现（`_layout_*`、`_split_*`、`_layout_flex_*`、`_calc_total_*`、`_position_*`）合并为单管线 + main/cross 抽象
  - 保留既有漂移语义修正：`_layout_flex_in_cols:500` 的 `child_w=100` 回退与横向 `alloc_w` 对齐（先补测试锁定当前行为，再决定统一值）
  - 验收：wrap/layout pytest；视觉对比 demo

- [ ] **S3.5 Layouts 对齐逻辑统一**
  - `layouts/{container,stack,grid_view}.py` 的 3/9 点对齐数学抽为共享 `align_offset(...)`；Grid 的 `layout`/`_virtual_cell_x` 单一来源
  - 验收：布局 pytest

- [ ] **S3.6 Chart 命中与绘图准备合并**
  - `_hit_test_line/_radar/_scatter/_bubble` → `_hit_test_nearest(points, label_for_item)`；`_hit_test_polar` 内联到 dispatch
  - `_render_scatter`/`_render_bubble` 共用 `_prepare_xy_plot()`；删除 21 处 `hasattr(context, "measure_text")` 回退（确认测试桩实现该接口后）
  - 验收：chart pytest

- [ ] **S3.7 Select / Picker 共享 trigger 与生命周期**
  - `form/select.py:748` 与 `form/_picker_base.py:340` 的 trigger 构建、`adopt/release` 主题监听双份合并
  - Select 悬停只同步颜色/文本，不重建整树
  - 验收：form pytest

- [ ] **S3.8 Feedback 类型表与图标缓存**
  - message/notification/dialog 的 type→icon / type→语义色三份合并，统一走 `_semantic_colors.resolve_type_color`
  - Notification 在 append 时缓存 parts/icon，不在 render 每帧重建
  - 验收：feedback pytest

- [ ] **S3.9 Services 共享懒视图与自动关闭定时器**
  - `services/{message,notification}.py` 的 `_ensure_view` / `_start_timer` / `_stop_timer` 上移 `OverlayService`（或共享 mixin）；`loading._ensure_view(blocking)` 保持独立
  - 验收：services pytest

- [ ] **S3.10 Store 去重**
  - `__delitem__` 改为“守卫 + `with batch(): self._delete_key(key)`”，保留 `KeyError`/`IndexError` 语义
  - 删除 `_reconcile_value` 的 `old is new` 死分支（`_safe_equal` 已做恒等短路）
  - `_diff_apply` / `_reconcile_apply_inner` 仅提取共享 dict/list 遍历骨架，保留 reconcile 的 key 对齐重排与 root 替换
  - 验收：store/reactivity pytest

- [ ] **S3.11 Reactive 去重**
  - 提取 `Owner._track(fn)`（clear → compute → 失败回滚），删除 memo/effect 尾部可证明 no-op 的两个依赖循环
  - 验收：reactive + control_flow pytest；重点跑批处理/异常回滚用例

- [ ] **S3.12 Animation 清理**
  - `AnimationController` / `CurvedAnimation` / `Animation` 三份 `add_listener/remove_listener/通知` 合并为 mixin
  - 删除 `FlippedTweenSequence` 的未读字段与重复校验
  - 验收：animation pytest

- [ ] **S3.13 Core 小项**
  - `events.py` 8 个不可变类抽 `_Immutable` 基类（保留各 `__slots__`）
  - `router.py`：`_add_route_from_config` 复用 `_normalize_child`；`push`/`replace` 共用 `_navigate`
  - 删除单调用包装：`binding._get_original_setter`、`reactive._flush_batch`、`animation._ensure_running`、`background` 三个 deliver/log 闭包工厂
  - `graphics.to_tuple`（仅测试引用）改测试用 `to_rgb` 后删除
  - 验收：core pytest

- [ ] **S3.14 Theme 语义色块循环**
  - success/warning/info 三段逐字相同 → `_assign_semantic(prefix, palette)`；primary/error 保持显式
  - 验收：theme pytest

- [ ] **S3.15 Form / Display 小项**
  - `input.py`：`text_color_name` 字符串往返改为直接传 `Color`；`_draw_word_limit` 复用 `_word_limit_width()`
  - `svg.py`：属性解析复用 `_get_attr`、`<path>` 与形状样式块合并、去掉函数内 `import math as _math`
  - `transfer.py`：面板/滚动条几何抽 `_panel_geometry()`，删除 `:229` 死表达式
  - 验收：form/display pytest

- [ ] **S3.16 Platform 清理**
  - `d2d_renderer_impl.py begin_paint`：context bundle 改 `context_kwargs` 字典 + `_abort_paint()`（已存在缩进/漏参漂移）
  - 鼠标事件转换 `_mouse_input` / `_wheel_input`；`_handle_special_message` 拆分 `_on_paint/_on_frame_timer/_on_dpi_changed/_on_ime_message`；WM_DESTROY 清理归位并修正 docstring
  - tray/hotkeys/wake 三个手搭 `WNDCLASSEXW` 合并为 `window_manager.create_message_window(...)`
  - `MINMAXINFO`/`COMPOSITIONFORM`/`CANDIDATEFORM` 提升到模块级；删除 `DCompRenderer.get_performance_stats` 重复覆写；`_dpi_scale` 文档修正
  - 验收：platform conformance + `--windows-gui`

- [ ] **S3.17 Window 层小项**
  - `ui/window_pipeline.py:317-331` vs `385-400` 布局块抽 `_ensure_layout(timings, enable_perf)`（分层路径需返回值）
  - `ui/core.py:1362-1440` 13 个 convenience handler 改为单表驱动
  - 验收：window/theme pytest

---

## 审查中已排除的误报（不要重复提出）

- `chart._hit_test_polar` 仍被 `:351` 调用，不是死代码，仅可内联
- `select.py` / `_picker_base.py` 的 `overlay_placement` / `overlay_dismiss_on_outside_click` 被 `adopt(...)` 读取，非未用声明
- `Tooltip._measure_text_width` 被 `:422`/`:433` 调用，保留
- `hit_test` 等价覆写实际为 16 处（原报告 10 处）
