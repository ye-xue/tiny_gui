"""Loading 服务（O3.3）

``window.loading`` 是 per-window 全局 loading facade：

- ``show(text=None)`` / ``hide()``：**引用计数**（多次 show 需同样次数 hide）；
- 视图懒创建并采用到 ``"loading"`` 命名层（默认 band 在 ``modal`` 之下，
  需要全局阻塞时用 ``show(blocking=True)`` 或调整宿主层顺序）；
- 默认**不阻塞键盘/焦点**（遮罩仅视觉提示，命中穿透）；``blocking=True`` 时
  条目声明 barrier，命中/焦点随之拦截；
- 窗口销毁时自动清理视图与计数。

局部 loading 请直接用 ``Spinner`` / ``Loading`` 组件（内联），不要用本服务。
"""

from typing import TYPE_CHECKING, Optional

from ...core import Rect
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from .base import OverlayService

if TYPE_CHECKING:  # pragma: no cover
    from ...platform.rendering import IGraphicsContext

_SPINNER_SIZE = 32.0
_GAP = 8.0


class _LoadingView(Component):
    """全窗 loading 视图：半透明遮罩 + 居中 Spinner + 可选文本。

    主题色/字号在 render/layout 时动态读取（切主题无需重建）。
    """

    def __init__(self, text: Optional[str] = None, blocking: bool = False, **kwargs):
        super().__init__(**kwargs)
        from ..display import Text
        from ..feedback.loading import Spinner

        self._blocking = bool(blocking)
        self._spinner = Spinner(size=int(_SPINNER_SIZE))
        self._label = Text("")
        self.add_child(self._spinner)
        self.add_child(self._label)
        self.set_text(text)
        self.visible = False

    @property
    def blocking(self) -> bool:
        return self._blocking

    @property
    def text(self) -> str:
        return str(self._label.text)

    def set_text(self, text: Optional[str]) -> None:
        value = text or ""
        self._label.text = value
        self._label.visible = bool(value)
        self.request_layout()

    # ==================== 布局 / 绘制 / 命中 ====================

    def layout(self, constraints: BoxConstraints):
        self.width, self.height = constraints.constrain(
            constraints.max_width, constraints.max_height
        )
        width, height = self.width, self.height

        label = self._label
        label_w = label_h = 0.0
        if label.visible:
            label_w, label_h = label.layout(BoxConstraints.loose(width, height))

        block_h = _SPINNER_SIZE + ((_GAP + label_h) if label.visible else 0.0)
        top = max(0.0, (height - block_h) / 2.0)

        self._spinner.layout(BoxConstraints.loose(width, height))
        self._spinner.set_bounds_internal(
            max(0.0, (width - _SPINNER_SIZE) / 2.0), top, _SPINNER_SIZE, _SPINNER_SIZE
        )
        if label.visible:
            label.set_bounds_internal(
                max(0.0, (width - label_w) / 2.0),
                top + _SPINNER_SIZE + _GAP,
                label_w,
                label_h,
            )
        return (self.width, self.height)

    def render(self, context: "IGraphicsContext"):
        theme = theme_manager.current_theme
        mask = theme.bg_mask
        alpha = int(mask.a * 255)
        if not self._blocking:
            alpha = int(alpha * 0.7)  # 非阻塞：更轻的视觉提示
        context.draw_rectangle(
            Rect(0, 0, self.width, self.height), fill_color=mask.with_alpha(alpha)
        )
        for child in self._children:
            if child.visible:
                child.paint(context)

    def find_component_at(self, x: float, y: float) -> Optional[Component]:
        # 非阻塞：命中穿透（焦点/键盘不受影响）；阻塞时由宿主 barrier 统一拦截
        if not self._blocking:
            return None
        return super().find_component_at(x, y)


class LoadingService(OverlayService):
    """全局 loading 服务（引用计数 + 惰性视图）。"""

    default_layer = "loading"

    def __init__(self, window):
        super().__init__(window)
        self._count = 0
        self._view: Optional[_LoadingView] = None

    @property
    def count(self) -> int:
        return self._count

    @property
    def is_visible(self) -> bool:
        return self._count > 0

    @property
    def view(self) -> Optional[_LoadingView]:
        return self._view

    # ==================== API ====================

    def show(self, text: Optional[str] = None, *, blocking: Optional[bool] = None) -> "LoadingService":
        """显示 loading（引用计数 +1）；``text`` 更新标语。"""
        if self._disposed:
            raise RuntimeError("LoadingService is disposed; window is closing or closed")
        self._count += 1
        view = self._ensure_loading_view(blocking=blocking)
        if text is not None:
            view.set_text(text)
        self._apply_blocking(view, blocking)
        view.visible = True
        view.request_layout()
        return self

    def hide(self) -> None:
        """隐藏一次引用（计数归零时隐藏视图）。"""
        if self._count == 0:
            return
        self._count -= 1
        if self._count == 0 and self._view is not None:
            self._view.visible = False
            self._view.request_layout()

    # ==================== 内部 ====================

    def _ensure_loading_view(self, blocking: Optional[bool]) -> _LoadingView:
        """loading 视图独立于通用 ``_ensure_view``：首次采用时需带上 barrier。"""
        if self._view is None:
            view = _LoadingView(blocking=bool(blocking))
            self.adopt(
                view,
                layer=self.default_layer,
                barrier=bool(blocking),
            )
            self._view = view
        return self._view

    def _apply_blocking(self, view: _LoadingView, blocking: Optional[bool]) -> None:
        if blocking is None or blocking == view.blocking:
            return
        view._blocking = bool(blocking)
        self.adopt(
            view,
            layer=self.default_layer,
            barrier=bool(blocking),
        )

    def on_dispose(self) -> None:
        view = self._view
        self._count = 0
        if view is not None:
            self.dispose(view)
            self._view = None


__all__ = ["LoadingService"]
