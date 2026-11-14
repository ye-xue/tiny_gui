"""Space 间距容器（Ant Design ``Space``）。

水平/垂直排列子组件并统一间距；``wrap=True`` 时水平方向自动换行。
内部复用 HBox / VBox / Wrap，Space 本身只负责根容器重建与布局代理。

- ``size`` 接受 ``small`` / ``middle`` / ``medium`` / ``large`` 或整数（middle 与
  medium 等价，AntD 6 仍用 middle）。
- ``align="baseline"`` 按首行文本基线对齐（水平非换行模式）；无文本时回退
  start 并记 debug 日志。
- ``separator`` 接受组件或字符串，插入相邻子项之间。
"""

from typing import List, Optional, Tuple, Union

from ...core.logger import logger
from ...platform.rendering import IGraphicsContext
from ..core import BoxConstraints, Component
from ..enums import ComponentSize, CrossAxisAlignment
from .primitives import HBox, VBox
from .wrap import Wrap

__all__ = ["Space"]

_SPACE_SIZES = {
    ComponentSize.SMALL: 8,
    ComponentSize.MEDIUM: 16,
    ComponentSize.LARGE: 24,
}

_SIZE_ALIASES = {
    "small": ComponentSize.SMALL,
    "middle": ComponentSize.MEDIUM,
    "medium": ComponentSize.MEDIUM,
    "large": ComponentSize.LARGE,
}

# Windows 字体近似：基线位于行高的 ~80% 处
_BASELINE_RATIO = 0.8


def _parse_size(value: Union[int, ComponentSize, str]) -> Union[int, ComponentSize]:
    if isinstance(value, ComponentSize):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in _SIZE_ALIASES:
            return _SIZE_ALIASES[normalized]
        if normalized.isdigit():
            return max(0, int(normalized))
        raise ValueError(f"Space.size 只接受 small/middle/medium/large 或非负整数，收到 {value!r}")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Space.size 只接受 small/middle/medium/large 或非负整数，收到 {value!r}")
    return max(0, int(value))


def _find_text(component: Component) -> Optional[Component]:
    """返回子树中第一个可见 Text（懒导入避免 layouts ↔ display 循环依赖）。"""
    from ..display.text import Text

    if isinstance(component, Text):
        return component
    for child in component.children:
        if not child.visible:
            continue
        found = _find_text(child)
        if found is not None:
            return found
    return None


class _SeparatorProxy(Component):
    """在每个间隔位置绘制同一个分隔组件的代理。

    组件实例不能同时挂载到多个父节点；多个间隔共享同一 separator 组件时，
    用独立代理占位与测量，绘制时直接调用源组件 ``render``（局部坐标）。
    """

    def __init__(self, source: Component):
        super().__init__()
        self._source = source

    def get_preferred_size(self) -> Tuple[float, float]:
        return self._source.get_preferred_size()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        width, height = self._source.layout(constraints)
        self.width, self.height = constraints.constrain(width, height)
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._source.visible:
            self._source.render(context)


class Space(Component):
    """间距容器。

    用法::

        Space(children=[Button(text="取消"), Button(text="确定")], size="small")
        Space(direction="vertical", size=12, children=[...])
        Space(wrap=True, size="medium", children=[...])
    """

    def __init__(
        self,
        children: Optional[List[Component]] = None,
        direction: str = "horizontal",
        size: Union[int, ComponentSize, str] = ComponentSize.SMALL,
        wrap: bool = False,
        align: Union[CrossAxisAlignment, str] = "start",
        padding: int = 0,
        separator: Optional[Union[Component, str]] = None,
        key=None,
    ):
        """
        Args:
            children: 子组件列表
            direction: 排列方向（horizontal / vertical）
            size: 间距（整数像素或 small / middle / medium / large：8 / 16 / 16 / 24）
            wrap: 水平方向是否自动换行
            align: 交叉轴对齐（start / center / end / stretch / baseline）
            padding: 内边距
            separator: 相邻子项之间的分隔（组件或字符串；None 不分隔）
        """
        super().__init__(key=key)
        self._direction = "vertical" if str(direction).strip().lower() in ("vertical", "v") else "horizontal"
        self._size: Union[int, ComponentSize] = _parse_size(size)
        self._wrap = bool(wrap)
        # align setter 的相等守卫读取这些字段（super 后、赋值前初始化）
        self._align = CrossAxisAlignment.START
        self._baseline = False
        self._padding = int(padding)
        self._separator: Optional[Union[Component, str]] = None
        self._space_items: List[Component] = list(children or [])
        self._root: Optional[Component] = None
        self._building = False
        # 直接解析参数（不触发中途重建），构造末尾统一重建根容器
        self._baseline, self._align = self._normalize_align(align)
        if separator is not None and not isinstance(separator, (Component, str)):
            raise ValueError(f"Space.separator 只接受 Component / str / None，收到 {type(separator).__name__}")
        self._separator = separator
        self._rebuild()

    # ==================== 配置 ====================

    def _normalize_align(self, value: Union[CrossAxisAlignment, str]) -> Tuple[bool, CrossAxisAlignment]:
        if isinstance(value, str) and value.strip().lower() == "baseline":
            return True, CrossAxisAlignment.START
        return False, self.convert_enum(value, CrossAxisAlignment)

    @property
    def direction(self) -> str:
        return self._direction

    @direction.setter
    def direction(self, value: str):
        normalized = "vertical" if str(value).strip().lower() in ("vertical", "v") else "horizontal"
        if self._direction == normalized:
            return
        self._direction = normalized
        self._rebuild()

    @property
    def size(self) -> Union[int, ComponentSize]:
        return self._size

    @size.setter
    def size(self, value: Union[int, ComponentSize, str]):
        normalized = _parse_size(value)
        if self._size == normalized:
            return
        self._size = normalized
        self._rebuild()

    @property
    def wrap(self) -> bool:
        return self._wrap

    @wrap.setter
    def wrap(self, value: bool):
        value = bool(value)
        if self._wrap == value:
            return
        self._wrap = value
        self._rebuild()

    @property
    def align(self) -> Union[CrossAxisAlignment, str]:
        """交叉轴对齐；``"baseline"`` 表示按首行文本基线对齐。"""
        return "baseline" if self._baseline else self._align

    @align.setter
    def align(self, value: Union[CrossAxisAlignment, str]):
        baseline, converted = self._normalize_align(value)
        if self._baseline == baseline and self._align == converted:
            return
        self._baseline = baseline
        self._align = converted
        self._rebuild()

    @property
    def separator(self) -> Optional[Union[Component, str]]:
        """相邻子项之间的分隔（组件或字符串）。"""
        return self._separator

    @separator.setter
    def separator(self, value: Optional[Union[Component, str]]):
        if value is not None and not isinstance(value, (Component, str)):
            raise ValueError(f"Space.separator 只接受 Component / str / None，收到 {type(value).__name__}")
        if self._separator is value:
            return
        self._separator = value
        self._rebuild()

    @property
    def items(self) -> List[Component]:
        """Space 管理的子组件（只读副本，不含 separator）。"""
        return list(self._space_items)

    # ==================== 根容器 ====================

    def _spacing_px(self) -> int:
        if isinstance(self._size, ComponentSize):
            return _SPACE_SIZES[self._size]
        return int(self._size)

    def _build_root_align(self):
        """根容器交叉轴对齐：baseline 由 Space 布局后再校正，根用 start。"""
        return CrossAxisAlignment.START if self._baseline else self._align

    def _make_separator(self) -> Component:
        if isinstance(self._separator, Component):
            return _SeparatorProxy(self._separator)
        from ..display.text import Text

        return Text(text=str(self._separator))

    def _content_children(self) -> List[Component]:
        """用户子项 + 相邻分隔组件（不含用户列表本身）。"""
        contents: List[Component] = []
        for index, item in enumerate(self._space_items):
            if index > 0 and self._separator is not None:
                contents.append(self._make_separator())
            contents.append(item)
        return contents

    def _rebuild(self) -> None:
        if self._building:
            return
        self._building = True
        try:
            old_root = self._root
            if old_root is not None:
                for item in list(old_root.children):
                    old_root.detach_child(item)
            gap = self._spacing_px()
            contents = self._content_children()
            if self._direction == "vertical":
                root: Component = VBox(
                    children=contents,
                    spacing=gap,
                    padding=self._padding,
                    main_axis_size="min",
                    cross_axis_align=self._build_root_align(),
                )
            elif self._wrap:
                root = Wrap(
                    children=contents,
                    spacing=gap,
                    run_spacing=gap,
                    cross_axis_align="start",
                )
            else:
                root = HBox(
                    children=contents,
                    spacing=gap,
                    padding=self._padding,
                    main_axis_size="min",
                    cross_axis_align=self._build_root_align(),
                )
            self._root = root
            if old_root is None:
                super().add_child(root)
            elif old_root in self._children:
                super().replace_child(old_root, root)
            else:
                super().add_child(root)
        finally:
            self._building = False
        self.request_layout()

    def add_child(self, child: Component):
        """向 Space 追加子组件（触发根容器重建）。"""
        if self._building or child is self._root:
            super().add_child(child)
            return
        self._space_items.append(child)
        self._rebuild()

    # ==================== 基线对齐 ====================

    @staticmethod
    def _baseline_of(component: Component) -> Optional[float]:
        """组件首行文本基线（窗口绝对 y）；无文本返回 None。"""
        text = _find_text(component)
        if text is None:
            return None
        line_heights = getattr(text, "_line_heights", None) or []
        line_height = (
            float(line_heights[0])
            if line_heights
            else float(getattr(text, "effective_font_size", 0) + 8)
        )
        _, abs_y = text.get_absolute_position()
        return abs_y + line_height * _BASELINE_RATIO

    def _apply_baseline(self):
        root = self._root
        if root is None:
            return
        children = [c for c in root.children if c.visible]
        if not children:
            return
        baselines = [self._baseline_of(child) for child in children]
        if all(b is None for b in baselines):
            logger.debug("Space.align='baseline' 未找到文本基线，回退 start 对齐")
            return
        resolved: List[float] = []
        for child, baseline in zip(children, baselines):
            if baseline is None:
                _, abs_y = child.get_absolute_position()
                baseline = abs_y + child.height
            resolved.append(baseline)
        target = max(resolved)
        for child, baseline in zip(children, resolved):
            delta = target - baseline
            if delta:
                child.set_bounds_internal(
                    child.offset_x, child.offset_y + delta, child.width, child.height
                )

    # ==================== 布局 / 绘制 ====================

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._root is None:
            return (0.0, 0.0)
        return self._root.get_preferred_size()

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if self._root is None:
            return (0.0, 0.0)
        width, height = self._root.layout(constraints)
        self._root.set_bounds_internal(0, 0, width, height)
        self.width, self.height = constraints.constrain(width, height)
        if self._baseline and self._direction == "horizontal" and not self._wrap:
            self._apply_baseline()
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._root is not None:
            self._root.paint(context)
