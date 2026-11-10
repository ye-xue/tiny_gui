# TODO

> 来源：2026-11-10 全项目架构审查（锚定 commit 1dd40f8）。
> 规则：本文件只保留未完成项；每批完成并过门禁后删除对应条目。

## S4 结构收敛（剩余）

- [ ] S4.4 大文件拆分（均为单类 god file，需按文件独立批次 + 回归基线）：
  - [ ] `ui/form/input.py`（~2419 行）：IME / 剪贴板历史 / 光标选择三组方法抽 Mixin
  - [ ] `ui/display/virtual_table/render/render_mixin.py`（~1854 行）：表头 / 单元格 / 冻结区渲染分离
  - [ ] `ui/chart/chart.py`（~1479 行）：几何命中 / 系列绘制 / 轴与图例渲染分离
  - [ ] `ui/layouts/splitter.py`（~1395 行）：按类拆包（SplitterPanel / _SplitterBar / Splitter）
