"""Ant Design 24 栅格（``Row`` / ``Col``）。

语义边界：span / offset / gutter / wrap / 响应式断点；不提供百分比、margin、
``order``、``stretch`` 等 CSS 布局能力。

与 Ant Design v6 的差异（0.12 冻结）：

- gutter 直接作为列间 / 行间间距实现，行两端不内缩（AntD 用负 margin + Col padding）。
- 响应式断点按视口宽度（``MediaQuery``）选择；无窗口上下文时回退约束宽度。
- ``gutter`` 支持断点字典（``{"md": 16, "lg": (24, 8)}``）：取当前断点及更小断点中
  最近的定义；当前断点无可匹配项时为 0。
- 无限宽约束无法解析 24 等分时，span 退化为内容宽度并记 debug 日志。
- ``align="stretch"``、百分比宽高、margin、order、z-index、float、CSS flex 简写
  未实现；越界参数在公开边界抛 ``ValueError``。
"""

import math
from typing import Dict, List, Optional, Tuple, Union, cast

from ...core.logger import logger
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import CrossAxisAlignment, MainAxisAlignment
from ..media_query import MediaQuery
from .primitives import normalize_align, normalize_justify

__all__ = ["Col", "Row", "resolve_breakpoint"]

_BREAKPOINT_ORDER = ("xs", "sm", "md", "lg", "xl", "xxl")
_GRID_COLUMNS = 24


def resolve_breakpoint(width: float) -> str:
    """按 AntD 栅格断点返回当前档位（xs/sm/md/lg/xl/xxl）。"""
    theme = theme_manager.current_theme
    if width >= theme.grid_breakpoint_xxl:
        return "xxl"
    if width >= theme.grid_breakpoint_xl:
        return "xl"
    if width >= theme.grid_breakpoint_lg:
        return "lg"
    if width >= theme.grid_breakpoint_md:
        return "md"
    if width >= theme.grid_breakpoint_sm:
        return "sm"
    return "xs"


def _check_grid_int(name: str, value) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= _GRID_COLUMNS:
        raise ValueError(f"{name} 只接受 0..24 的整数，收到 {value!r}")
    return cast(int, value)


def _normalize_gutter(value) -> Tuple[int, int]:
    def _px(name: str, item) -> int:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise ValueError(f"Row.gutter {name}只接受非负有限值，收到 {item!r}")
        if not math.isfinite(item) or item < 0:
            raise ValueError(f"Row.gutter {name}只接受非负有限值，收到 {item!r}")
        return int(item)

    if isinstance(value, (tuple, list)):
        if len(value) != 2:
            raise ValueError(f"Row.gutter 只接受非负数或 (horizontal, vertical)，收到 {value!r}")
        return _px("水平分量", value[0]), _px("垂直分量", value[1])
    px = _px("", value)
    return px, px


def _normalize_gutter_spec(
    value,
) -> Union[Tuple[int, int], Dict[str, Tuple[int, int]]]:
    """规范 gutter：标量 / (h, v) / 断点字典 → 像素元组或断点映射。"""
    if isinstance(value, dict):
        if not value:
            raise ValueError("Row.gutter 断点字典至少需要一个断点")
        unknown = set(value) - set(_BREAKPOINT_ORDER)
        if unknown:
            pretty = ", ".join(sorted(str(key) for key in unknown))
            raise ValueError(f"Row.gutter 不支持的断点 {pretty}；可用: {', '.join(_BREAKPOINT_ORDER)}")
        return {name: _normalize_gutter(item) for name, item in value.items()}
    return _normalize_gutter(value)


def _normalize_responsive(name: str, value) -> Optional[Union[int, Dict[str, int]]]:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(
            f"Col.{name} 只接受 0..24 的整数或 {{'span': ..., 'offset': ...}}，收到 {value!r}"
        )
    if isinstance(value, int):
        return _check_grid_int(name, value)
    if isinstance(value, dict):
        unsupported = set(value) - {"span", "offset"}
        if unsupported:
            raise ValueError(f"Col.{name} 只支持 span / offset，收到未支持的键 {sorted(unsupported)!r}")
        span = value.get("span")
        offset = value.get("offset")
        if span is None and offset is None:
            raise ValueError(f"Col.{name} 的响应式字典至少要提供 span 或 offset")
        normalized: Dict[str, int] = {}
        if span is not None:
            normalized["span"] = _check_grid_int(f"{name}.span", span)
        if offset is not None:
            normalized["offset"] = _check_grid_int(f"{name}.offset", offset)
        return normalized
    raise ValueError(
        f"Col.{name} 只接受 0..24 的整数或 {{'span': ..., 'offset': ...}}，收到 {value!r}"
    )


class Col(Component):
    """24 栅格列。

    用法::

        Col(span=12, child=Text(text="左"))
        Col(span=8, offset=8, child=Text(text="右"))
        Col(xs=24, md=12, lg=8, child=Text(text="响应式"))

    契约（AntD v6）：

    - ``span`` 默认 24，``offset`` 默认 0；取值 0..24，越界抛 ``ValueError``。
    - ``span + offset > 24`` 时 span 截断到剩余栅格。
    - 响应式取值可为整数（span）或 ``{"span": 12, "offset": 0}``；只支持这两个键。
    - 当前断点未定义时回退到更小的已定义断点（AntD 的 min-width 语义），
      仍无定义则使用 ``span`` / ``offset``。
    """

    def __init__(
        self,
        child: Optional[Component] = None,
        span: int = 24,
        offset: int = 0,
        xs: Union[int, Dict[str, int], None] = None,
        sm: Union[int, Dict[str, int], None] = None,
        md: Union[int, Dict[str, int], None] = None,
        lg: Union[int, Dict[str, int], None] = None,
        xl: Union[int, Dict[str, int], None] = None,
        xxl: Union[int, Dict[str, int], None] = None,
        key=None,
    ):
        super().__init__(key=key)
        self.span = span
        self.offset = offset
        self.xs = xs
        self.sm = sm
        self.md = md
        self.lg = lg
        self.xl = xl
        self.xxl = xxl
        if child is not None:
            self.add_child(child)

    # ==================== 配置 ====================

    @property
    def span(self) -> int:
        return cast(int, self.__dict__.get("_span", 24))

    @span.setter
    def span(self, value: int):
        converted = _check_grid_int("Col.span", value)
        if self.span == converted:
            return
        self._span = converted
        self.request_layout()

    @property
    def offset(self) -> int:
        return cast(int, self.__dict__.get("_offset", 0))

    @offset.setter
    def offset(self, value: int):
        converted = _check_grid_int("Col.offset", value)
        if self.offset == converted:
            return
        self._offset = converted
        self.request_layout()

    @property
    def xs(self) -> Optional[Union[int, Dict[str, int]]]:
        return self.__dict__.get("_xs")

    @xs.setter
    def xs(self, value):
        converted = _normalize_responsive("xs", value)
        if self.xs == converted:
            return
        self._xs = converted
        self.request_layout()

    @property
    def sm(self) -> Optional[Union[int, Dict[str, int]]]:
        return self.__dict__.get("_sm")

    @sm.setter
    def sm(self, value):
        converted = _normalize_responsive("sm", value)
        if self.sm == converted:
            return
        self._sm = converted
        self.request_layout()

    @property
    def md(self) -> Optional[Union[int, Dict[str, int]]]:
        return self.__dict__.get("_md")

    @md.setter
    def md(self, value):
        converted = _normalize_responsive("md", value)
        if self.md == converted:
            return
        self._md = converted
        self.request_layout()

    @property
    def lg(self) -> Optional[Union[int, Dict[str, int]]]:
        return self.__dict__.get("_lg")

    @lg.setter
    def lg(self, value):
        converted = _normalize_responsive("lg", value)
        if self.lg == converted:
            return
        self._lg = converted
        self.request_layout()

    @property
    def xl(self) -> Optional[Union[int, Dict[str, int]]]:
        return self.__dict__.get("_xl")

    @xl.setter
    def xl(self, value):
        converted = _normalize_responsive("xl", value)
        if self.xl == converted:
            return
        self._xl = converted
        self.request_layout()

    @property
    def xxl(self) -> Optional[Union[int, Dict[str, int]]]:
        return self.__dict__.get("_xxl")

    @xxl.setter
    def xxl(self, value):
        converted = _normalize_responsive("xxl", value)
        if self.xxl == converted:
            return
        self._xxl = converted
        self.request_layout()

    def _responsive_value(self, breakpoint: str) -> Tuple[Optional[int], Optional[int]]:
        index = _BREAKPOINT_ORDER.index(breakpoint)
        for name in reversed(_BREAKPOINT_ORDER[: index + 1]):
            value = getattr(self, name)
            if value is None:
                continue
            if isinstance(value, dict):
                span = value.get("span")
                offset = value.get("offset")
                return (
                    _check_grid_int(f"{name}.span", span) if span is not None else None,
                    _check_grid_int(f"{name}.offset", offset) if offset is not None else None,
                )
            return _check_grid_int(name, value), None
        return (None, None)

    def get_preferred_size(self) -> Tuple[float, float]:
        children = [c for c in self._children if c.visible]
        if not children:
            return (0.0, 0.0)
        width = 0.0
        height = 0.0
        for child in children:
            w, h = child.get_preferred_size()
            width = max(width, w)
            height += h
        return (width, height)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        children = [c for c in self._children if c.visible]
        if not children:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)

        total_height = 0.0
        max_width = 0.0
        for child in children:
            remaining = constraints.max_height - total_height
            if not math.isfinite(remaining):
                remaining = float("inf")
            remaining = max(0.0, remaining)
            w, h = child.layout(
                BoxConstraints(constraints.min_width, constraints.max_width, 0, remaining)
            )
            child.set_bounds_internal(0, total_height, w, h)
            total_height += h
            max_width = max(max_width, w)

        width = constraints.max_width if constraints.has_tight_width else max_width
        self.width, self.height = constraints.constrain(width, total_height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            child.paint(context)


class Row(Component):
    """24 栅格行（Ant Design ``Row``）。

    - ``gutter``：非负数（横纵相同）｜ ``(horizontal, vertical)`` ｜
      断点字典 ``{"xs": 8, "md": (16, 12)}``（按当前断点取最近定义）
    - ``justify``：start / end / center / space-between / space-around / space-evenly
    - ``align``：top / middle / bottom（``stretch`` 未支持，抛 ``ValueError``）
    - ``wrap``：默认 True；放不下 24 栅格时换行
    - 断点按视口宽度选择；无窗口上下文时回退到约束宽度
    - 无限宽约束下 span 退化为内容宽度并记 debug 日志（不做百分比解析）

    与 AntD 的差异：gutter 直接作为条目间距，行两端不内缩；其余不承诺
    百分比宽高、margin、order、z-index、float、CSS flex 简写。
    """

    def __init__(
        self,
        children: Optional[List[Component]] = None,
        gutter: Union[int, float, Tuple[int, int], Dict[str, Union[int, float, Tuple[int, int]]]] = 0,
        justify: Union[MainAxisAlignment, str] = "start",
        align: Union[CrossAxisAlignment, str] = "top",
        wrap: bool = True,
        child: Optional[Component] = None,
        key=None,
    ):
        super().__init__(key=key)
        # 手写 property 的相等守卫依赖这些字段（§11）：super 之后、setter 之前初始化
        self._gutter_spec: Union[Tuple[int, int], Dict[str, Tuple[int, int]]] = (0, 0)
        self._justify = MainAxisAlignment.START
        self._align = CrossAxisAlignment.START
        self._infinite_width_logged = False

        self.gutter = cast(Union[Tuple[int, int], Dict[str, Tuple[int, int]]], gutter)
        self.justify = cast(MainAxisAlignment, justify)
        self.align = cast(CrossAxisAlignment, align)
        self.wrap = wrap

        for c in children or []:
            self.add_child(c)
        if child is not None:
            self.add_child(child)

    # ==================== 配置 ====================

    @property
    def gutter(self) -> Union[Tuple[int, int], Dict[str, Tuple[int, int]]]:
        """gutter 规范：像素元组或断点 → 像素元组映射（只读归一化结果）。"""
        return self._gutter_spec

    @gutter.setter
    def gutter(self, value):
        converted = _normalize_gutter_spec(value)
        if self._gutter_spec == converted:
            return
        self._gutter_spec = converted
        self.request_layout()

    def _resolved_gutter(self, breakpoint: str) -> Tuple[int, int]:
        """当前断点的 (horizontal, vertical)：取最近定义，未命中为 0。"""
        spec = self._gutter_spec
        if not isinstance(spec, dict):
            return spec
        index = _BREAKPOINT_ORDER.index(breakpoint)
        for name in reversed(_BREAKPOINT_ORDER[: index + 1]):
            if name in spec:
                return spec[name]
        return (0, 0)

    @property
    def justify(self) -> MainAxisAlignment:
        return self._justify

    @justify.setter
    def justify(self, value: Union[MainAxisAlignment, str]):
        converted = normalize_justify(self, value)
        if self._justify == converted:
            return
        self._justify = converted
        self.request_layout()

    @property
    def align(self) -> CrossAxisAlignment:
        return self._align

    @align.setter
    def align(self, value: Union[CrossAxisAlignment, str]):
        converted = normalize_align(self, value)
        if converted == CrossAxisAlignment.STRETCH:
            raise ValueError("Row.align='stretch' 暂不支持；请使用 top / middle / bottom")
        if self._align == converted:
            return
        self._align = converted
        self.request_layout()

    @property
    def wrap(self) -> bool:
        return cast(bool, self.__dict__.get("_wrap", True))

    @wrap.setter
    def wrap(self, value: bool):
        if not isinstance(value, bool):
            raise ValueError(f"Row.wrap 只接受布尔值，收到 {value!r}")
        if self.wrap == value:
            return
        self._wrap = value
        self.request_layout()

    # ==================== 布局 ====================

    def get_preferred_size(self) -> Tuple[float, float]:
        children = [c for c in self._children if c.visible]
        if not children:
            return (0.0, 0.0)
        gutter, _ = self._resolved_gutter(self._current_breakpoint())
        width = sum(c.get_preferred_size()[0] for c in children) + gutter * (len(children) - 1)
        height = max(c.get_preferred_size()[1] for c in children)
        return (width, height)

    def _current_breakpoint(self) -> str:
        """当前断点：视口优先，无窗口上下文回退 xs（布局阶段用约束宽度）。"""
        viewport_width = MediaQuery.of(self).width
        return resolve_breakpoint(float(viewport_width)) if viewport_width > 0 else "xs"

    def _resolve_items(self, width: float, breakpoint: str) -> List[Tuple[Component, int, int]]:
        items: List[Tuple[Component, int, int]] = []
        for child in self._children:
            if not child.visible:
                continue
            if isinstance(child, Col):
                responsive_span, responsive_offset = child._responsive_value(breakpoint)
                span = responsive_span if responsive_span is not None else child.span
                offset = responsive_offset if responsive_offset is not None else child.offset
            else:
                span, offset = _GRID_COLUMNS, 0
            span = max(0, min(_GRID_COLUMNS, int(span)))
            offset = max(0, min(_GRID_COLUMNS, int(offset)))
            if span + offset > _GRID_COLUMNS:
                span = _GRID_COLUMNS - offset
            items.append((child, span, offset))
        return items

    def _split_lines(self, items: List[Tuple[Component, int, int]]) -> List[List[Tuple[Component, int, int]]]:
        lines: List[List[Tuple[Component, int, int]]] = []
        current: List[Tuple[Component, int, int]] = []
        used = 0
        for item in items:
            occupied = item[1] + item[2]
            if current and used + occupied > _GRID_COLUMNS:
                lines.append(current)
                current = []
                used = 0
            current.append(item)
            used += occupied
        if current:
            lines.append(current)
        return lines

    def _justify_offsets(self, free: float, count: int) -> Tuple[float, float]:
        if self._justify == MainAxisAlignment.END:
            return free, 0.0
        if self._justify == MainAxisAlignment.CENTER:
            return free / 2, 0.0
        if self._justify == MainAxisAlignment.SPACE_BETWEEN:
            return 0.0, free / (count - 1) if count > 1 else 0.0
        if self._justify == MainAxisAlignment.SPACE_AROUND:
            extra = free / count if count else 0.0
            return extra / 2, extra
        if self._justify == MainAxisAlignment.SPACE_EVENLY:
            extra = free / (count + 1) if count else 0.0
            return extra, extra
        return 0.0, 0.0

    def _layout_line(
        self,
        line: List[Tuple[Component, int, int]],
        width: float,
        y: float,
        constraints: BoxConstraints,
        horizontal_gutter: float,
    ) -> float:
        count = len(line)
        usable = max(0.0, width - horizontal_gutter * (count - 1))
        unit = usable / _GRID_COLUMNS
        widths = [unit * span for _, span, _ in line]
        offsets = [unit * offset for _, _, offset in line]
        content_width = sum(widths) + sum(offsets) + horizontal_gutter * (count - 1)
        free = max(0.0, width - content_width)
        line_start, extra_gap = self._justify_offsets(free, count)

        remaining_height = constraints.max_height - y
        if not math.isfinite(remaining_height):
            remaining_height = float("inf")
        remaining_height = max(0.0, remaining_height)

        heights: List[float] = []
        child_widths: List[float] = []
        xs: List[float] = []
        x = line_start
        for index, (child, _, _) in enumerate(line):
            x += offsets[index]
            child_width, child_height = child.layout(
                BoxConstraints(widths[index], widths[index], 0, remaining_height)
            )
            heights.append(child_height)
            child_widths.append(child_width)
            xs.append(x)
            x += widths[index] + horizontal_gutter + extra_gap

        line_height = max(heights) if heights else 0.0
        for index, (child, _, _) in enumerate(line):
            child_height = heights[index]
            if self._align == CrossAxisAlignment.CENTER:
                cross_offset = (line_height - child_height) / 2
            elif self._align == CrossAxisAlignment.END:
                cross_offset = line_height - child_height
            else:
                cross_offset = 0.0
            child.set_bounds_internal(xs[index], y + cross_offset, child_widths[index], child_height)
        return line_height

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        children = [c for c in self._children if c.visible]
        if not children:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)

        if math.isfinite(constraints.max_width):
            width = constraints.max_width
        else:
            width = sum(c.get_preferred_size()[0] for c in children)
            if not math.isfinite(width):
                width = 0.0
            if not self._infinite_width_logged:
                logger.debug("Row 在无限宽约束下无法解析 24 栅格，span 退化为内容宽度")
                self._infinite_width_logged = True
        width = max(0.0, width)

        viewport_width = MediaQuery.of(self).width
        breakpoint_width = float(viewport_width) if viewport_width > 0 else width
        breakpoint = resolve_breakpoint(breakpoint_width)
        horizontal_gutter, vertical_gutter = self._resolved_gutter(breakpoint)
        items = self._resolve_items(width, breakpoint)
        lines = self._split_lines(items) if self.wrap else [items]

        y = 0.0
        for line in lines:
            line_height = self._layout_line(line, width, y, constraints, horizontal_gutter)
            y += line_height + vertical_gutter
        total_height = max(0.0, y - vertical_gutter) if lines else 0.0

        self.width, self.height = constraints.constrain(width, total_height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        for child in self._children:
            child.paint(context)
