"""数据组件空 / 加载 / 错误三态共享视图与绘制（GUIDE_design §3.4）。

Chart / Table / Transfer / Select / TreeSelect 等数据驱动组件在无数据、加载中、
加载失败时必须给出明确状态（审计 P0：F-CHART-01 / F-TB-01..03 / F-TR-01 /
F-SEL-01）。本模块是这些组件共用的唯一三态实现，避免每个组件自定义一套文案、
字阶与图标：

- ``create_empty_view``：空态视图（``Empty``）——说明「为什么空」，可选下一步操作；
- ``create_loading_view``：加载态（``Spin`` 居中，保持容器尺寸，不产生布局跳动）；
- ``create_error_view``：错误态（``Alert`` + 重试按钮，错误不只靠颜色表达）；
- ``draw_empty_state``：绘制型空态（自绘面板用），与 ``Empty`` 同一字阶 / 色板 /
  图标度量。

视觉值只读当前主题 token 与 ``empty_metrics()``（AGENTS §6 / §17），禁止硬编码
颜色 / 字号 / 间距。
"""

from typing import TYPE_CHECKING, Optional

from ..core.graphics import Font, Rect
from ..theme import theme_manager
from ._metrics import empty_metrics
from .core import Component

if TYPE_CHECKING:
    from ..platform.rendering import IGraphicsContext

#: 默认空态主文案（对齐 antd emptyText）
EMPTY_DESCRIPTION = "暂无数据"

#: 默认空态图形（对齐 Empty 默认 image）
EMPTY_IMAGE = "📭"


def create_empty_view(
    description: str = EMPTY_DESCRIPTION,
    details: Optional[str] = None,
    image: Optional[str] = EMPTY_IMAGE,
    extra: Optional[Component] = None,
) -> Component:
    """创建标准空态视图（``Empty`` 的统一构造出口）。

    Args:
        description: 主文案（「为什么空」）。
        details: 次级说明（可选「下一步」）。
        image: 图形（emoji / 文本 / Component）；None 表示不显示图形。
        extra: 下一步操作组件（如「新建」「刷新」按钮）。

    Returns:
        可直接挂到组件树上的 ``Empty`` 实例。
    """
    from .display.empty import Empty

    children = [extra] if extra is not None else None
    return Empty(description=description, details=details, image=image, children=children)


def create_loading_view(tip: str = "", size: Optional[int] = None) -> Component:
    """创建加载态视图：``Spin`` 在可用区域内居中，保持容器尺寸稳定。

    Args:
        tip: 加载提示文本（空串只有指示器）。
        size: 指示器尺寸；None 使用 ``loading_metrics()`` 默认值。
    """
    from .feedback.loading import Spin
    from .layouts.center import Center

    return Center(child=Spin(size=size, tip=tip))


def create_error_view(
    title: str,
    description: str = "",
    on_retry: Optional[object] = None,
    retry_text: str = "重试",
) -> Component:
    """创建错误态视图：``Alert``（错误语义色 + 图标通道）+ 可选重试按钮。

    Args:
        title: 错误主文案（发生了什么）。
        description: 错误说明（为什么 / 下一步），可为空。
        on_retry: 重试回调（便捷事件回调接收原生 ``Event``）；None 不显示重试按钮。
        retry_text: 重试按钮文案。
    """
    from .display.button import Button
    from .feedback.alert import Alert
    from .layouts.center import Center

    action: Optional[Component] = None
    if on_retry is not None:
        action = Button(text=retry_text, on_click=on_retry)  # type: ignore[arg-type]
    alert = Alert(title=title, description=description, type="error", action=action)
    return Center(child=alert)


def draw_empty_state(
    context: "IGraphicsContext",
    rect: Rect,
    description: str = EMPTY_DESCRIPTION,
    details: Optional[str] = None,
    image: Optional[str] = EMPTY_IMAGE,
) -> None:
    """在给定矩形内居中绘制标准空态（自绘面板用）。

    与 ``Empty`` 使用同一套视觉：图形 ``text_quaternary`` + ``empty_metrics()["icon_size"]``、
    主文案 ``font_size_lg`` / ``text_secondary``、次级说明 ``font_size_sm`` /
    ``text_tertiary``，间距取主题 ``spacing_xs``。调用方负责裁剪（该方法不改变裁剪栈）。

    Args:
        context: 图形上下文。
        rect: 可用区域（局部坐标）。
        description: 主文案。
        details: 次级说明（None 不绘制）。
        image: 图形 glyph；None 不绘制。
    """
    theme = theme_manager.current_theme
    gap = float(theme.spacing_xs)
    icon_size = float(empty_metrics()["icon_size"])
    description_font = Font(size=theme.font_size_lg, weight=400)
    details_font = Font(size=theme.font_size_sm, weight=400)

    desc_w, desc_h = context.measure_text(description, description_font)
    details_w, details_h = context.measure_text(details, details_font) if details else (0.0, 0.0)

    total_h = (icon_size + gap if image else 0.0) + desc_h
    if details:
        total_h += gap + details_h

    center_x = rect.x + rect.width / 2.0
    y = rect.y + max(0.0, (rect.height - total_h) / 2.0)

    if image:
        icon_font = Font(size=int(icon_size), weight=400)
        icon_w, icon_h = context.measure_text(image, icon_font)
        context.draw_text(image, Rect(center_x - icon_w / 2.0, y, icon_w, icon_h), icon_font, theme.text_quaternary)
        y += icon_size + gap

    context.draw_text(
        description,
        Rect(center_x - desc_w / 2.0, y, desc_w, desc_h),
        description_font,
        theme.text_secondary,
    )
    y += desc_h

    if details:
        y += gap
        context.draw_text(
            details,
            Rect(center_x - details_w / 2.0, y, details_w, details_h),
            details_font,
            theme.text_tertiary,
        )


__all__ = [
    "EMPTY_DESCRIPTION",
    "EMPTY_IMAGE",
    "create_empty_view",
    "create_loading_view",
    "create_error_view",
    "draw_empty_state",
]
