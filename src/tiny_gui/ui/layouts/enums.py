"""
布局组件枚举定义
提供类型安全的布局参数，支持 IDE 自动补全
所有枚举值使用 Python snake_case 风格

使用方式：
    直接传 Enum（推荐）：
        Column(main_axis_align=MainAxisAlignment.CENTER)
    传字符串（自动转换）：
        Column(main_axis_align='center')
"""

from enum import Enum


class MainAxisAlignment(Enum):
    """主轴对齐方式 - Row(水平) / Column(垂直)
    
    start:        起始对齐
    center:       居中对齐
    end:          末尾对齐
    space_between: 两端对齐，子组件之间等距
    space_around:  每个子组件两侧等距
    space_evenly:  子组件之间及两端等距
    """
    START = 'start'
    CENTER = 'center'
    END = 'end'
    SPACE_BETWEEN = 'space_between'
    SPACE_AROUND = 'space_around'
    SPACE_EVENLY = 'space_evenly'


class CrossAxisAlignment(Enum):
    """交叉轴对齐方式 - Row(垂直) / Column(水平)
    
    start:    起始对齐
    center:   居中对齐
    end:      末尾对齐
    stretch:  拉伸填满
    """
    START = 'start'
    CENTER = 'center'
    END = 'end'
    STRETCH = 'stretch'


class MainAxisSize(Enum):
    """主轴尺寸策略
    
    min:  主轴尺寸适应内容（收缩）
    max:  主轴尺寸填满父容器（扩张）
    """
    MIN = 'min'
    MAX = 'max'


class StackFit(Enum):
    """Stack 子组件尺寸策略
    
    loose:  子组件保持自身尺寸
    expand: 子组件填满 Stack
    """
    LOOSE = 'loose'
    EXPAND = 'expand'


class StackAlignment(Enum):
    """Stack 非定位子组件对齐方式
    
    top_left:      左上
    top_center:    上中
    top_right:     右上
    center_left:   左中
    center:        中心
    center_right:  右中
    bottom_left:   左下
    bottom_center: 下中
    bottom_right:  右下
    """
    TOP_LEFT = 'top_left'
    TOP_CENTER = 'top_center'
    TOP_RIGHT = 'top_right'
    CENTER_LEFT = 'center_left'
    CENTER = 'center'
    CENTER_RIGHT = 'center_right'
    BOTTOM_LEFT = 'bottom_left'
    BOTTOM_CENTER = 'bottom_center'
    BOTTOM_RIGHT = 'bottom_right'


class WrapAlignment(Enum):
    """Wrap 主轴对齐方式
    
    start:         起始对齐
    center:        居中对齐
    end:           末尾对齐
    space_between: 两端对齐
    space_around:  两侧等距
    space_evenly:  均匀分布
    """
    START = 'start'
    CENTER = 'center'
    END = 'end'
    SPACE_BETWEEN = 'space_between'
    SPACE_AROUND = 'space_around'
    SPACE_EVENLY = 'space_evenly'


class FlexFit(Enum):
    """Flexible 适应方式
    
    loose: 子组件在分配空间内保持自身尺寸
    fill:  子组件强制填满分配空间
    """
    LOOSE = 'loose'
    FILL = 'fill'


class ContainerAlignment(Enum):
    """Container 子组件对齐方式
    
    top_left:      左上
    top_center:    上中（默认）
    top_right:     右上
    center_left:   左中
    center:        中心
    center_right:  右中
    bottom_left:   左下
    bottom_center: 下中
    bottom_right:  右下
    """
    TOP_LEFT = 'top_left'
    TOP_CENTER = 'top_center'
    TOP_RIGHT = 'top_right'
    CENTER_LEFT = 'center_left'
    CENTER = 'center'
    CENTER_RIGHT = 'center_right'
    BOTTOM_LEFT = 'bottom_left'
    BOTTOM_CENTER = 'bottom_center'
    BOTTOM_RIGHT = 'bottom_right'


class ScrollDirection(Enum):
    """滚动方向
    
    vertical:   垂直滚动
    horizontal: 水平滚动
    """
    VERTICAL = 'vertical'
    HORIZONTAL = 'horizontal'


class ScrollPhysics(Enum):
    """滚动物理效果
    
    clamping: 到边界停止
    """
    CLAMPING = 'clamping'
