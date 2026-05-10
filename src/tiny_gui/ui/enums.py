"""
UI 组件枚举定义
统一存放所有组件的类型安全枚举参数，支持 IDE 自动补全
所有枚举值使用 Python snake_case 风格

使用方式：
    直接传 Enum（推荐）：
        Button(text="确认", type=ComponentType.PRIMARY)
        Column(main_axis_align=MainAxisAlignment.CENTER)
    传字符串（自动转换）：
        Button(text="确认", type="primary")
        Column(main_axis_align='center')
"""

from enum import Enum


# ==================== 组件类型枚举 ====================

class ComponentType(Enum):
    """组件类型枚举 - 用于按钮、标签等组件的类型定义"""
    DEFAULT = 'default'
    PRIMARY = 'primary'
    SUCCESS = 'success'
    WARNING = 'warning'
    DANGER = 'danger'
    INFO = 'info'


# ==================== 组件尺寸枚举 ====================

class ComponentSize(Enum):
    """组件尺寸枚举 - 用于按钮、输入框等组件的尺寸定义"""
    SMALL = 'small'
    DEFAULT = 'default'
    LARGE = 'large'


# ==================== 分割线方向枚举 ====================

class DividerDirection(Enum):
    """分割线方向枚举 - 用于 Divider 组件的方向定义"""
    HORIZONTAL = 'horizontal'
    VERTICAL = 'vertical'


# ==================== 消息类型枚举 ====================

class MessageType(Enum):
    """消息类型枚举 - 用于 Message 组件的类型定义"""
    SUCCESS = 'success'
    WARNING = 'warning'
    ERROR = 'error'
    INFO = 'info'


# ==================== 消息位置枚举 ====================

class MessagePosition(Enum):
    """消息位置枚举 - 用于 Message 组件的位置定义"""
    TOP = 'top'
    BOTTOM = 'bottom'


# ==================== 输入类型枚举 ====================

class InputType(Enum):
    """输入类型枚举 - 用于 Input 组件的类型定义"""
    TEXT = 'text'
    PASSWORD = 'password'
    TEXTAREA = 'textarea'


# ==================== 布局相关枚举 ====================

class MainAxisAlignment(Enum):
    """主轴对齐方式 - Row(水平) / Column(垂直)"""
    START = 'start'
    CENTER = 'center'
    END = 'end'
    SPACE_BETWEEN = 'space_between'
    SPACE_AROUND = 'space_around'
    SPACE_EVENLY = 'space_evenly'


class CrossAxisAlignment(Enum):
    """交叉轴对齐方式 - Row(垂直) / Column(水平)"""
    START = 'start'
    CENTER = 'center'
    END = 'end'
    STRETCH = 'stretch'


class MainAxisSize(Enum):
    """主轴尺寸策略"""
    MIN = 'min'
    MAX = 'max'


class StackFit(Enum):
    """Stack 子组件尺寸策略"""
    LOOSE = 'loose'
    EXPAND = 'expand'


class StackAlignment(Enum):
    """Stack 非定位子组件对齐方式"""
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
    """Wrap 主轴对齐方式"""
    START = 'start'
    CENTER = 'center'
    END = 'end'
    SPACE_BETWEEN = 'space_between'
    SPACE_AROUND = 'space_around'
    SPACE_EVENLY = 'space_evenly'


class FlexFit(Enum):
    """Flexible 适应方式"""
    LOOSE = 'loose'
    FILL = 'fill'


class ContainerAlignment(Enum):
    """Container 子组件对齐方式"""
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
    """滚动方向"""
    VERTICAL = 'vertical'
    HORIZONTAL = 'horizontal'


class ScrollPhysics(Enum):
    """滚动物理效果"""
    CLAMPING = 'clamping'


class ScrollbarMode(Enum):
    """滚动条显示模式"""
    ALWAYS = 'always'
    AUTO = 'auto'
    HOVER = 'hover'
    THUMB_ONLY = 'thumb_only'
    NEVER = 'never'


# ==================== 对话框相关枚举 ====================

class DialogType(Enum):
    """对话框类型枚举"""
    INFO = 'info'
    SUCCESS = 'success'
    WARNING = 'warning'
    ERROR = 'error'
    CONFIRM = 'confirm'


# ==================== 复选框/单选框/开关相关枚举 ====================

class CheckState(Enum):
    """复选框状态枚举"""
    UNCHECKED = 'unchecked'
    CHECKED = 'checked'
    INDETERMINATE = 'indeterminate'


# ==================== 下拉选择相关枚举 ====================

class SelectSize(Enum):
    """下拉选择框尺寸"""
    SMALL = 'small'
    DEFAULT = 'default'
    LARGE = 'large'


# ==================== 滑块相关枚举 ====================

class SliderStyle(Enum):
    """滑块样式"""
    DEFAULT = 'default'
    BAR = 'bar'
