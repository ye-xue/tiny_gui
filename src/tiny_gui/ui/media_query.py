"""
MediaQuery 上下文感知机制（Flutter MediaQuery）

提供窗口尺寸、DPI 等信息的全局访问，组件可通过 MediaQuery.of() 获取。

使用方式：
    # 在组件中获取 MediaQuery 数据
    data = MediaQuery.of(self)
    if data.width < 768:
        # 移动端布局
        ...

    # 使用 LayoutBuilder 根据约束条件构建不同布局
    LayoutBuilder(
        builder=lambda constraints: (
            Row(children=[...]) if constraints.max_width >= 768
            else Column(children=[...])
        )
    )
"""

from typing import Optional, Callable, Tuple
from .core import Component, BoxConstraints
from ..platform.rendering import IGraphicsContext
from ..theme.tokens import BreakpointTokens


class MediaQueryData:
    """媒体查询数据（不可变快照）

    存储当前窗口的尺寸、DPI 等信息。
    当窗口尺寸变化时，Window 会调用 update() 更新数据。
    """

    __slots__ = ('_width', '_height', '_dpi_scale', '_breakpoint')

    def __init__(self, width: int = 0, height: int = 0, dpi_scale: float = 1.0):
        self._width = width
        self._height = height
        self._dpi_scale = dpi_scale
        self._breakpoint = self._calc_breakpoint(width)

    def update(self, width: int, height: int, dpi_scale: Optional[float] = None):
        """更新尺寸数据（由 Window._notify_resize 调用）"""
        self._width = width
        self._height = height
        if dpi_scale is not None:
            self._dpi_scale = dpi_scale
        self._breakpoint = self._calc_breakpoint(width)

    @property
    def width(self) -> int:
        """窗口逻辑宽度"""
        return self._width

    @property
    def height(self) -> int:
        """窗口逻辑高度"""
        return self._height

    @property
    def dpi_scale(self) -> float:
        """DPI 缩放因子"""
        return self._dpi_scale

    @property
    def breakpoint(self) -> str:
        """当前断点名称"""
        return self._breakpoint

    @property
    def is_mobile(self) -> bool:
        """是否为移动端尺寸（< 768px）"""
        return self._width < BreakpointTokens.BREAKPOINT_SM

    @property
    def is_tablet(self) -> bool:
        """是否为平板尺寸（768px ~ 992px）"""
        return BreakpointTokens.BREAKPOINT_SM <= self._width < BreakpointTokens.BREAKPOINT_MD

    @property
    def is_desktop(self) -> bool:
        """是否为桌面尺寸（>= 992px）"""
        return self._width >= BreakpointTokens.BREAKPOINT_MD

    @property
    def is_large_desktop(self) -> bool:
        """是否为大桌面尺寸（>= 1200px）"""
        return self._width >= BreakpointTokens.BREAKPOINT_LG

    @staticmethod
    def _calc_breakpoint(width: int) -> str:
        """根据宽度计算断点名称"""
        if width >= BreakpointTokens.BREAKPOINT_XL:
            return 'xl'
        elif width >= BreakpointTokens.BREAKPOINT_LG:
            return 'lg'
        elif width >= BreakpointTokens.BREAKPOINT_MD:
            return 'md'
        elif width >= BreakpointTokens.BREAKPOINT_SM:
            return 'sm'
        else:
            return 'xs'

    def __repr__(self):
        return (f"MediaQueryData(width={self._width}, height={self._height}, "
                f"dpi_scale={self._dpi_scale}, breakpoint='{self._breakpoint}')")


class MediaQuery:
    """媒体查询访问器（静态工具类，类似 Flutter 的 MediaQuery.of()）

    通过组件树向上查找 Window，获取 MediaQueryData。

    用法：
        data = MediaQuery.of(component)
        print(data.width, data.height, data.breakpoint)
        if data.is_mobile:
            ...
    """

    @staticmethod
    def of(component: Component) -> MediaQueryData:
        """获取组件所属窗口的 MediaQueryData

        Args:
            component: 任意组件实例

        Returns:
            MediaQueryData 实例

        Raises:
            RuntimeError: 如果组件不在窗口树中或窗口未初始化 MediaQuery
        """
        window = component.get_root_window()
        if window is None:
            return MediaQueryData()

        if not hasattr(window, '_media_query_data') or window._media_query_data is None:
            # 懒初始化
            window._media_query_data = MediaQueryData(
                width=window.width,
                height=window.height,
            )

        return window._media_query_data


class LayoutBuilder(Component):
    """布局构建器（Flutter LayoutBuilder）

    根据父组件传递的约束条件动态构建子组件。
    当约束变化时（如窗口 resize），自动重建子组件。

    Args:
        builder: 构建函数，接收 BoxConstraints 返回 Component
            builder(constraints) -> Component

    Example:
        LayoutBuilder(
            builder=lambda constraints: (
                Row(children=[nav, Expanded(child=content)])
                if constraints.max_width >= 768
                else Column(children=[nav, content])
            )
        )
    """

    def __init__(self, builder: Callable[[BoxConstraints], Component] = None, key=None):
        super().__init__(key=key)
        self._builder = builder
        self._last_constraints = None
        self._built_child = None

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._built_child:
            return self._built_child.get_preferred_size()
        return (100, 50)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        if not self._builder:
            self.width, self.height = constraints.constrain(0, 0)
            return (self.width, self.height)

        # 检查约束是否变化，变化时重建子组件
        constraints_key = (constraints.min_width, constraints.max_width,
                          constraints.min_height, constraints.max_height)

        if constraints_key != self._last_constraints:
            self._last_constraints = constraints_key

            # 移除旧子组件
            if self._built_child is not None:
                old_child = self._built_child
                if old_child in self._children:
                    self.remove_child(old_child)

            # 构建新子组件
            self._built_child = self._builder(constraints)
            if self._built_child:
                self.add_child(self._built_child)

        # 布局子组件
        if self._built_child:
            child_w, child_h = self._built_child.layout(constraints)
            self._built_child.set_bounds_internal(0, 0, child_w, child_h)
            self.width, self.height = constraints.constrain(child_w, child_h)
        else:
            self.width, self.height = constraints.constrain(0, 0)

        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._built_child and self._built_child.visible:
            orig_x, orig_y = self._built_child.x, self._built_child.y
            self._built_child._absolute_x = self._absolute_x + orig_x
            self._built_child._absolute_y = self._absolute_y + orig_y
            self._built_child._absolute_dirty = False
            self._built_child.x = self._built_child._absolute_x
            self._built_child.y = self._built_child._absolute_y
            self._built_child.render(context)
            self._built_child.x = orig_x
            self._built_child.y = orig_y
