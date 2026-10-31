# 浮层宿主指南（已迁移）

> **本页已废弃（0.8 / O5）。** 旧版「浮层栈 + 管理器」模型已删除：
> `Window` 不再暴露栈/管理器只读入口，浮层改为「声明树 + 命名层 + 宿主组件」。

请改读：

- [GUIDE_overlay.md](GUIDE_overlay.md) —— 0.8 浮层 API（`OverlayHost` / `Overlay` /
  `layer=` / `placement=` / 句柄 / 服务）；
- [ADR 0004](adr/0004-overlay-order-authority.md) —— 宿主 / 声明关系与不变量；
- [ADR 0005](adr/0005-overlay-insertion-order.md) —— 当前 z 序语义（条目插入序 +
  每条目视觉组；层只有预设意义）；
- [MIGRATION_0.8.md](MIGRATION_0.8.md) —— 从旧栈 API 的迁移步骤（O5.4 定稿）。

## 一分钟对应关系

| 0.7 用法 | 0.8 用法 |
|:---|:---|
| 组件类属性声明浮层身份 | `layer=` / `default_layer`（Named Layer） |
| 手工入栈 / 出栈 | `OverlayHost.adopt` / `release` / `dispose`；或 `window.show_overlay` |
| 读取栈顺序 / 条目 | `window.overlays`、`host.layer_for()`；视觉组为内部 `host._visual_layers()` |
| 直接持有条目元数据 | 用户面用 `contains` / `layer_for` / 句柄；调试用内部 `_get_entry` |
