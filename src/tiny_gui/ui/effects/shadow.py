"""
Shadow 阴影包装组件

在子组件后方绘制矩形阴影，再渲染子组件。

阴影令牌**按档成组**读取（``light`` / ``medium`` / ``secondary``）：颜色、
下移偏移、模糊半径必须来自同一档（GUIDE_design §2.4 / AGENTS §6），禁止跨档
拼装（审计 F-GT-05 / F-PRIM-04）。

用法：
    Shadow(child=card)                       # light 档（默认，color/offset_y/blur 同档）
    Shadow(shadow="medium", child=card)      # 语义档位切换
    Shadow(child=card, blur_radius=6)        # 高级覆盖：只覆盖模糊半径，其余仍取 light 档
"""

from typing import Dict, Optional, Tuple

from ...core import Color, Rect
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..attributes import reactive_attr
from ..core import Component
from ._base import _SingleChildEffectBase

#: 阴影档位 → (颜色 token, 下移偏移 token, 模糊半径 token)。同档成组读取。
_SHADOW_TIERS: Dict[str, Tuple[str, str, str]] = {
    "light": ("shadow_light_color", "shadow_light_offset_y", "shadow_light_blur"),
    "medium": ("shadow_medium_color", "shadow_medium_offset_y", "shadow_medium_blur"),
    "secondary": (
        "shadow_secondary_color",
        "shadow_secondary_offset_y",
        "shadow_secondary_blur",
    ),
}


class Shadow(_SingleChildEffectBase):
    """
    阴影包装组件

    在子组件矩形位置后方绘制阴影（支持偏移与模糊半径），
    阴影绘制不受组件自身边界裁剪，可超出到外部。

    阴影的 ``color`` / ``offset_y`` / ``blur_radius`` 默认**成组**取自
    ``shadow`` 档位令牌（light / medium / secondary），不再跨档拼装。

    用法：
        Shadow(child=card)                   # light 档
        Shadow(shadow="secondary", child=card)
        Shadow(child=card, color=Color(0, 0, 0, 40))  # 高级覆盖：只改颜色

    Args:
        child: 子组件
        shadow: 阴影档位 ``"light"`` / ``"medium"`` / ``"secondary"``（默认 light）
        color: **高级覆盖**——阴影颜色；None 时取档位颜色令牌（主题切换安全）
        offset_x: **高级覆盖**——阴影水平偏移（默认 0，主题无横向 offset token）
        offset_y: **高级覆盖**——阴影垂直偏移；None 时取档位偏移令牌
        blur_radius: **高级覆盖**——阴影模糊半径；None 时取档位模糊令牌

    注意：显式覆盖项与档位令牌可能来自不同档（“高级覆盖”由调用方负责一致性）；
    未覆盖的项始终与 ``shadow`` 档位保持一致。
    """

    # ── 声明式属性（reactive_attr）──
    shadow_color: Optional[Color] = reactive_attr(default=None, invalidates="repaint")
    shadow_offset_x: Optional[float] = reactive_attr(default=None, invalidates="repaint")
    shadow_offset_y: Optional[float] = reactive_attr(default=None, invalidates="repaint")
    blur_radius: Optional[float] = reactive_attr(default=None, invalidates="repaint")

    def __init__(
        self,
        child: Optional[Component] = None,
        shadow: str = "light",
        color: Optional[Color] = None,
        offset_x: Optional[float] = None,
        offset_y: Optional[float] = None,
        blur_radius: Optional[float] = None,
        **kwargs,
    ):
        """
        Args:
            child: 子组件
            shadow: 阴影档位 ``"light"`` / ``"medium"`` / ``"secondary"``（默认 light）
            color: 高级覆盖——阴影颜色（None 取档位颜色；支持 Signal/Memo getter）
            offset_x: 高级覆盖——阴影水平偏移（支持 Signal/Memo getter）
            offset_y: 高级覆盖——阴影垂直偏移（None 取档位偏移；支持 Signal/Memo getter）
            blur_radius: 高级覆盖——阴影模糊半径（None 取档位模糊；支持 Signal/Memo getter）
        """
        super().__init__(child=child, **kwargs)
        # 手写 property 的私有字段先于 setter 初始化（相等守卫会读取）
        self._shadow: str = "light"
        self.shadow = shadow
        self.shadow_color = color
        self.shadow_offset_x = offset_x
        self.shadow_offset_y = offset_y
        self.blur_radius = blur_radius

    @property
    def shadow(self) -> str:
        """阴影语义档位（``"light"`` / ``"medium"`` / ``"secondary"``）。"""
        return self._shadow

    @shadow.setter
    def shadow(self, value: str):
        normalized = str(value).lower()
        if normalized not in _SHADOW_TIERS:
            raise ValueError(
                f"未知阴影档位 {value!r}，可用: {sorted(_SHADOW_TIERS)}"
            )
        if self._shadow == normalized:
            return
        self._shadow = normalized
        self.request_repaint()

    def _tier_tokens(self) -> Tuple[Color, float, float]:
        """读取当前档位的 ``(color, offset_y, blur)``——同档成组，禁止跨档。"""
        color_name, offset_name, blur_name = _SHADOW_TIERS[self._shadow]
        theme = theme_manager.current_theme
        return (
            getattr(theme, color_name),
            float(getattr(theme, offset_name)),
            max(0.0, float(getattr(theme, blur_name))),
        )

    @property
    def effective_shadow_color(self) -> Color:
        """最终生效的阴影颜色（未覆盖时取当前档位颜色令牌）。"""
        if self.shadow_color is not None:
            return self.shadow_color
        return self._tier_tokens()[0]

    @property
    def effective_blur_radius(self) -> float:
        """最终模糊半径（未覆盖时取当前档位模糊令牌）。"""
        if self.blur_radius is not None:
            return float(self.blur_radius)
        return self._tier_tokens()[2]

    @property
    def effective_offset_x(self) -> float:
        """最终水平偏移（未覆盖时 0，主题无横向 offset token）。"""
        return 0.0 if self.shadow_offset_x is None else float(self.shadow_offset_x)

    @property
    def effective_offset_y(self) -> float:
        """最终垂直偏移（未覆盖时取当前档位偏移令牌）。"""
        if self.shadow_offset_y is not None:
            return float(self.shadow_offset_y)
        return self._tier_tokens()[1]

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        """绘制边界：布局矩形 ∪ 阴影矩形（offset ± blur），供视口剔除使用。"""
        blur = max(0.0, self.effective_blur_radius)
        ox = self.effective_offset_x
        oy = self.effective_offset_y
        x0 = min(0.0, ox - blur)
        y0 = min(0.0, oy - blur)
        x1 = max(self.width, ox + self.width + blur)
        y1 = max(self.height, oy + self.height + blur)
        return (x0, y0, x1 - x0, y1 - y0)

    def render(self, ctx: IGraphicsContext):
        if not self._child:
            return

        shadow_rect = Rect(0, 0, self.width, self.height)
        ctx.draw_shadow(
            shadow_rect,
            self.effective_shadow_color,
            self.effective_offset_x,
            self.effective_offset_y,
            self.effective_blur_radius,
        )
        self._child.paint(ctx)
