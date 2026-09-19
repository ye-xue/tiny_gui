"""跨后端接口一致性测试矩阵

同一组接口契约断言参数化跑两套后端实现：
- ``headless``：纯 Python 桩，任何平台可运行
- ``d2d``：Windows Direct2D（仅在 win32 且 DIRECT2D_AVAILABLE 时参与）

D2D 上下文使用 ``render_target=None`` 的合法构造（COM 资源无法在无窗口环境创建），
所有绘制方法在此状态下必须安全 no-op（与接口的防御性契约一致）。
"""
