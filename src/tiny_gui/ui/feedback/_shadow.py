"""浮层圆角软阴影。"""

from ...core import Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager

_LAYERS = 8


def paint_elevated_shadow(context: IGraphicsContext, rect: Rect, radius: float) -> None:
    theme = theme_manager.current_theme
    color = theme.shadow_secondary_color
    blur = float(theme.shadow_secondary_blur)
    offset_y = float(theme.shadow_secondary_offset_y)
    if blur <= 0 or color.a <= 0:
        return

    # 同心圆角层避免径向渐变在宽扁卡片边缘形成硬色带。
    layer_color = color.with_alpha(max(1, int(round(color.a / _LAYERS))))
    for i in range(_LAYERS, 0, -1):
        ratio = i / _LAYERS
        grow = blur * ratio
        context.draw_rectangle(
            Rect(
                rect.x - grow,
                rect.y - grow + offset_y * ratio,
                rect.width + grow * 2,
                rect.height + grow * 2,
            ),
            fill_color=layer_color,
            radius=radius + grow,
        )
