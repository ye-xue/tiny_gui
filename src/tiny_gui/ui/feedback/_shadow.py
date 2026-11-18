"""浮层圆角软阴影。

阴影由 8 层同心圆角矩形叠出（避免径向渐变在宽扁卡片边缘形成硬色带）。逐帧
重建这 8 个圆角几何并填充是通知/消息动画的主要开销之一（6 张卡片展开时约占
单帧绘制时间的 56%），而阴影外观只取决于卡片尺寸、圆角与主题阴影令牌。

因此这里走 ``IGraphicsContext.create_bitmap_cache``：首次按当前尺寸离屏栅格化
一次，后续帧直接 blit。缓存不可用（headless / 离屏渲染失败）时回退到逐层直接
绘制，行为与旧实现一致。
"""

from ...core import Rect
from ...platform.hints import bitmap_cache_enabled
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager

_LAYERS = 8
_CACHE_TAG = "elevated-shadow"


def paint_elevated_shadow(context: IGraphicsContext, rect: Rect, radius: float) -> None:
    theme = theme_manager.current_theme
    color = theme.shadow_secondary_color
    blur = max(0.0, float(theme.shadow_secondary_blur))
    offset_y = float(theme.shadow_secondary_offset_y)
    if blur <= 0 or color.a <= 0:
        return

    layer_color = color.with_alpha(max(1, int(round(color.a / _LAYERS))))

    def _draw_layers(ctx, card_x: float, card_y: float) -> None:
        """以 (card_x, card_y) 为卡片左上角逐层绘制阴影（离屏/回退共用）"""
        for i in range(_LAYERS, 0, -1):
            ratio = i / _LAYERS
            grow = blur * ratio
            ctx.draw_rectangle(
                Rect(
                    card_x - grow,
                    card_y - grow + offset_y * ratio,
                    rect.width + grow * 2,
                    rect.height + grow * 2,
                ),
                fill_color=layer_color,
                radius=radius + grow,
            )

    if not bitmap_cache_enabled():
        _draw_layers(context, rect.x, rect.y)
        return

    # 阴影覆盖区域：各层最大外扩 blur，整体下移 offset_y
    dest = Rect(
        rect.x - blur,
        rect.y - blur + offset_y,
        rect.width + blur * 2,
        rect.height + blur * 2,
    )
    cache_id = (
        _CACHE_TAG,
        round(dest.width, 2),
        round(dest.height, 2),
        round(radius, 2),
        round(blur, 2),
        round(offset_y, 2),
        color.r,
        color.g,
        color.b,
        color.a,
        round(getattr(context, "cache_scale", 1.0), 3),
    )

    draw_cached = getattr(context, "draw_bitmap_cache", None)
    if callable(draw_cached) and draw_cached(cache_id, dest):
        return

    create_cached = getattr(context, "create_bitmap_cache", None)
    if callable(create_cached):
        # 离屏位图的原点 = 卡片左上角左移 blur、上移 blur - offset_y
        def _draw_offscreen(ctx) -> None:
            _draw_layers(ctx, blur, blur - offset_y)

        if create_cached(cache_id, dest.width, dest.height, _draw_offscreen):
            if callable(draw_cached) and draw_cached(cache_id, dest):
                return
    # 回退：逐层直接绘制（headless / 位图缓存不可用）
    _draw_layers(context, rect.x, rect.y)
