"""Tooltip / Popover 共享锚定气泡基座（B4）

两者触发方式（hover / click）与内容样式不同，但气泡共性完全一致：

- 持有锚点组件，按 owner 的 ``_make_placement()`` 构造放置描述；
- ``on_overlay_side_resolved`` 记录翻转/夹取后的实际方向并重绘；
- 箭头尖端 ``_arrow_tip_local``（指向锚点朝向面板一侧的边中点）；
- ``paint_bounds`` 声明箭头/阴影的绘制溢出；
- 纯展示浮层不参与命中（``find_component_at`` 返回 None）；
- 圆角面板 + 箭头轮廓由 ``build_bubble_path`` 统一构建。

``build_bubble_path`` 的 ``clamp_tip`` 保留两种既有行为：Tooltip 把箭头基座
夹到气泡边内；Popover 保留原始尖端（配阴影底衬）。
"""

from typing import TYPE_CHECKING, List, Protocol, Tuple, Union

from ...core import Rect
from ...platform.rendering import IGraphicsContext
from ..overlay.component import OverlayComponent
from ..overlay.placement import OverlayPlacement, OverlaySide, anchor_edge_point

if TYPE_CHECKING:  # pragma: no cover - 仅类型检查
    from ...platform.rendering import Path


class _BubbleOwner(Protocol):
    """气泡持有的锚点组件契约（Tooltip / Popover 共同实现）。"""

    ARROW_SIZE: int

    @property
    def placement(self) -> OverlaySide: ...

    def _make_placement(self) -> OverlayPlacement: ...


class _AnchoredBubbleBase(OverlayComponent):
    """锚定气泡基类：放置描述 / 解析方向 / 箭头尖端 / 溢出边界 / 命中透明。"""

    # 由宿主显式 adopt/release（不使用基类默认层）
    default_layer = None
    overlay_placement: OverlayPlacement

    def __init__(self, owner: _BubbleOwner):
        super().__init__()
        self._owner = owner
        self._resolved_side = owner.placement
        self.overlay_placement = owner._make_placement()

    def on_overlay_side_resolved(self, side: OverlaySide):
        if side != self._resolved_side:
            self._resolved_side = side
            self.request_repaint()

    def _arrow_tip_local(self) -> Tuple[float, float]:
        """箭头尖端在气泡局部坐标中的位置（指向锚点最近边的中点）。"""
        rect = self.overlay_placement.anchor_rect()
        if rect is None:
            return (self.width / 2.0, self.height / 2.0)
        bx, by = self.get_absolute_position()
        tip_x, tip_y = anchor_edge_point(rect, self._resolved_side)
        return (tip_x - bx, tip_y - by)

    def paint_bounds(self) -> Tuple[float, float, float, float]:
        tip_x, tip_y = self._arrow_tip_local()
        arrow = float(self._owner.ARROW_SIZE)
        left = min(0.0, tip_x - arrow)
        top = min(0.0, tip_y - arrow)
        right = max(self.width, tip_x + arrow)
        bottom = max(self.height, tip_y + arrow)
        return (left, top, right - left, bottom - top)

    def find_component_at(self, x: float, y: float):
        # 纯展示浮层不参与命中（触发组件的动作由 Tooltip / Popover 自身处理）
        return None


def outward_offset(side: Union[OverlaySide, str], gap: float) -> Tuple[float, float]:
    """主轴外扩 ``gap``、交叉轴不动的放置 offset。

    ``OverlayPlacement.offset`` 的 ``(dx, dy)`` 语义随方向变化：上下方向的
    主轴是 dy，左右方向的主轴是 dx。气泡类浮层只有「离锚点多远」一个意图，
    交叉轴由 ``cross_axis_align="center"`` 负责，故统一由此函数折算。
    """
    if OverlaySide.coerce(side) in (OverlaySide.LEFT, OverlaySide.RIGHT):
        return (float(gap), 0.0)
    return (0.0, float(gap))


def wrap_text(text: str, max_width: float, font_size: float) -> List[str]:
    """按最大宽度逐字符换行（中文 = font_size，其余 = font_size * 0.6）。"""
    lines = []
    current_line = ""
    current_width = 0.0

    for ch in text:
        is_chinese = "\u4e00" <= ch <= "\u9fff"
        char_width = font_size if is_chinese else font_size * 0.6

        if current_width + char_width > max_width and current_line:
            lines.append(current_line)
            current_line = ch
            current_width = char_width
        else:
            current_line += ch
            current_width += char_width

    if current_line:
        lines.append(current_line)
    return lines if lines else [""]


def build_bubble_path(
    context: IGraphicsContext,
    *,
    width: float,
    height: float,
    tip_x: float,
    tip_y: float,
    side: OverlaySide,
    arrow_size: float,
    radius: float,
    clamp_tip: bool = False,
) -> "Path":
    """构建「圆角面板 + 单侧箭头」轮廓（局部坐标，原点 (0, 0)）。

    ``clamp_tip=True`` 时把箭头基座夹在面板边内（Tooltip）；
    ``False`` 时保留原始尖端坐标（Popover）。
    """
    if clamp_tip:
        if side in (OverlaySide.TOP, OverlaySide.BOTTOM):
            tip_x = max(arrow_size, min(tip_x, width - arrow_size))
        else:
            tip_y = max(arrow_size, min(tip_y, height - arrow_size))

    doubled = radius * 2
    path = context.create_path()

    if side == OverlaySide.TOP:
        path.move_to(tip_x - arrow_size, height)
        path.line_to(tip_x, tip_y)
        path.line_to(tip_x + arrow_size, height)
        path.line_to(width - radius, height)
        path.arc_to(Rect(width - doubled, height - doubled, doubled, doubled), 90, -90)
        path.line_to(width, radius)
        path.arc_to(Rect(width - doubled, 0, doubled, doubled), 0, -90)
        path.line_to(radius, 0)
        path.arc_to(Rect(0, 0, doubled, doubled), 270, -90)
        path.line_to(0, height - radius)
        path.arc_to(Rect(0, height - doubled, doubled, doubled), 180, -90)
        path.line_to(tip_x - arrow_size, height)
    elif side == OverlaySide.BOTTOM:
        path.move_to(tip_x - arrow_size, 0)
        path.line_to(tip_x, tip_y)
        path.line_to(tip_x + arrow_size, 0)
        path.line_to(width - radius, 0)
        path.arc_to(Rect(width - doubled, 0, doubled, doubled), 270, 90)
        path.line_to(width, height - radius)
        path.arc_to(Rect(width - doubled, height - doubled, doubled, doubled), 0, 90)
        path.line_to(radius, height)
        path.arc_to(Rect(0, height - doubled, doubled, doubled), 90, 90)
        path.line_to(0, radius)
        path.arc_to(Rect(0, 0, doubled, doubled), 180, 90)
        path.line_to(tip_x - arrow_size, 0)
    elif side == OverlaySide.LEFT:
        path.move_to(width, tip_y - arrow_size)
        path.line_to(tip_x, tip_y)
        path.line_to(width, tip_y + arrow_size)
        path.line_to(width, height - radius)
        path.arc_to(Rect(width - doubled, height - doubled, doubled, doubled), 0, 90)
        path.line_to(radius, height)
        path.arc_to(Rect(0, height - doubled, doubled, doubled), 90, 90)
        path.line_to(0, radius)
        path.arc_to(Rect(0, 0, doubled, doubled), 180, 90)
        path.line_to(width - radius, 0)
        path.arc_to(Rect(width - doubled, 0, doubled, doubled), 270, 90)
        path.line_to(width, tip_y - arrow_size)
    else:  # RIGHT
        path.move_to(0, tip_y - arrow_size)
        path.line_to(tip_x, tip_y)
        path.line_to(0, tip_y + arrow_size)
        path.line_to(0, height - radius)
        path.arc_to(Rect(0, height - doubled, doubled, doubled), 180, -90)
        path.line_to(width - radius, height)
        path.arc_to(Rect(width - doubled, height - doubled, doubled, doubled), 90, -90)
        path.line_to(width, radius)
        path.arc_to(Rect(width - doubled, 0, doubled, doubled), 0, -90)
        path.line_to(radius, 0)
        path.arc_to(Rect(0, 0, doubled, doubled), 270, -90)
        path.line_to(0, tip_y - arrow_size)

    path.close()
    return path


__all__ = [
    "build_bubble_path",
    "outward_offset",
    "wrap_text",
    "_AnchoredBubbleBase",
    "_BubbleOwner",
]
