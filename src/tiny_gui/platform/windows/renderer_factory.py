"""Windows 渲染器工厂（延迟加载 D2D）

``platform/__init__.py`` 通过 ``PlatformRenderer`` 别名指向本工厂，供 UI 层
``Window`` 构造时调用。延迟到首次实例化才导入 D2D 渲染器，允许用户在
``import tiny_gui`` 后、创建 Window 前进行配置。
"""


class WindowsRendererFactory:
    """延迟加载的渲染器代理

    在首次实例化时才加载 Direct2D 渲染器并检查可用性。
    """

    def __new__(cls, *args, **kwargs):
        from .d2d_renderer import DIRECT2D_AVAILABLE, D2DRenderer

        if not DIRECT2D_AVAILABLE:
            raise RuntimeError(
                "Direct2D is not available on this system. "
                "tiny_gui requires Direct2D (Windows 7+ with Platform Update)."
            )
        return D2DRenderer(*args, **kwargs)
