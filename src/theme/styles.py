"""
主题样式配置 - 基于设计令牌系统
Element Plus风格设计规范

本文件已完全重构为基于 Design Tokens 的样式系统。
所有组件都应直接使用 DesignTokens 和 get_color()。
"""

# 导入设计令牌
from .tokens import (
    DesignTokens,
    ColorTokens,
    TypographyTokens,
    SpacingTokens,
    BorderRadiusTokens,
    ShadowTokens,
    AnimationTokens,
    SizeTokens,
)


class ThemeColors:
    """主题颜色定义 - 按状态组织"""
    
    # ==================== Primary (主要) ====================
    PRIMARY = '#409EFF'
    PRIMARY_PRESSED = '#3388DD'
    PRIMARY_HOVER = '#66B1FF'
    PRIMARY_SUPPL = '#66B1FF'
    
    # ==================== Success (成功) ====================
    SUCCESS = '#67C23A'
    SUCCESS_PRESSED = '#55AA2B'
    SUCCESS_HOVER = '#87CE5D'
    SUCCESS_SUPPL = '#87CE5D'
    
    # ==================== Warning (警告) ====================
    WARNING = '#E6A23C'
    WARNING_PRESSED = '#CF8C2B'
    WARNING_HOVER = '#EEB154'
    WARNING_SUPPL = '#EEB154'
    
    # ==================== Danger/Error (危险/错误) ====================
    DANGER = '#F56C6C'
    DANGER_PRESSED = '#E65454'
    DANGER_HOVER = '#F78A8A'
    DANGER_SUPPL = '#F78A8A'
    
    # ==================== Info (信息) ====================
    INFO = '#909399'
    INFO_PRESSED = '#7A7D83'
    INFO_HOVER = '#A6A9AE'
    INFO_SUPPL = '#A6A9AE'
    
    # ==================== Default (默认) ====================
    DEFAULT_BG = '#FFFFFF'
    DEFAULT_PRESSED = '#DCDFE6'
    DEFAULT_HOVER = '#F5F7FA'
    DEFAULT_BORDER = '#DCDFE6'
    
    # ==================== 中性色 ====================
    WHITE = '#FFFFFF'
    BLACK = '#000000'
    
    # ==================== 文本颜色 ====================
    TEXT_PRIMARY = '#303133'
    TEXT_REGULAR = '#606266'
    TEXT_SECONDARY = '#A0A2A9'
    TEXT_PLACEHOLDER = '#C0C4CC'
    
    # ==================== 边框颜色 ====================
    BORDER_BASE = '#DCDFE6'
    BORDER_LIGHT = '#E4E7ED'
    BORDER_LIGHTER = '#ECEFF5'
    BORDER_EXTRA_LIGHT = '#F2F3F5'
    
    # ==================== 背景色 ====================
    BG_WHITE = '#FFFFFF'
    BG_PAGE = '#F2F3F5'
    
    @staticmethod
    def to_rgb(color) -> tuple:
        """颜色值转 RGB 元组（支持十六进制字符串和 RGB 元组）
        
        Args:
            color: 十六进制字符串（如 '#409EFF'）或 RGB 元组（如 (64, 158, 255)）
        
        Returns:
            RGB 元组 (r, g, b)
        """
        # 如果已经是元组，直接返回
        if isinstance(color, tuple):
            return color
        
        # 如果是十六进制字符串，转换为 RGB
        if isinstance(color, str):
            hex_color = color.lstrip('#')
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
        # 其他类型，尝试转换
        raise ValueError(f"Unsupported color format: {color}")
    
    @staticmethod
    def hex_to_rgb(hex_color: str) -> tuple:
        """十六进制颜色转 RGB 元组（向后兼容）"""
        return ThemeColors.to_rgb(hex_color)
    
    @staticmethod
    def rgb_to_bgr(rgb: tuple) -> int:
        """RGB转BGR格式（Windows GDI需要）"""
        r, g, b = rgb
        return (b << 16) | (g << 8) | r


class ThemeSizes:
    """尺寸规范"""
    
    # 按钮尺寸
    BUTTON_HEIGHT = 40  # 进一步增加高度以确保文本完整显示
    BUTTON_PADDING_X = 20
    BUTTON_FONT_SIZE = 14
    BUTTON_BORDER_RADIUS = 4
    
    # 文本尺寸
    TEXT_SIZE_SMALL = 12
    TEXT_SIZE_NORMAL = 14
    TEXT_SIZE_MEDIUM = 16
    TEXT_SIZE_LARGE = 18
    TEXT_SIZE_HUGE = 24
    
    # 标签尺寸
    TAG_HEIGHT = 24
    TAG_PADDING_X = 10
    TAG_BORDER_RADIUS = 12
    TAG_FONT_SIZE = 12
    
    # 徽章尺寸
    BADGE_SIZE = 20
    BADGE_DOT_SIZE = 10
    BADGE_FONT_SIZE = 12
    BADGE_BORDER_RADIUS = 10
    
    # 头像尺寸
    AVATAR_SIZE_SMALL = 30
    AVATAR_SIZE_NORMAL = 40
    AVATAR_SIZE_LARGE = 50
    AVATAR_FONT_SIZE_RATIO = 0.5  # 字体大小相对于头像大小的比例
    AVATAR_BORDER_WIDTH = 1
    
    # 布局间距
    SPACING_SMALL = 5
    SPACING_NORMAL = 10
    SPACING_MEDIUM = 15
    SPACING_LARGE = 20
    SPACING_HUGE = 30
    
    # 内边距
    PADDING_SMALL = 5
    PADDING_NORMAL = 10
    PADDING_MEDIUM = 15
    PADDING_LARGE = 20
    
    # 加载动画
    LOADING_SPINNER_SIZE = 30
    LOADING_FONT_SIZE = 14
    
    # 文本输入框尺寸
    TEXTFIELD_HEIGHT = 40  # 固定高度，确保文本完整显示
    TEXTFIELD_FONT_SIZE = 14  # 字体大小
    TEXTFIELD_PADDING_X = 20  # 左右内边距
    TEXTFIELD_PADDING_Y = 5  # 上下内边距（总高度 = 字体大小 + 2 * 上下内边距）
    TEXTFIELD_BORDER_RADIUS = 4  # 圆角半径
    
    # 进度条尺寸
    PROGRESS_HEIGHT = 10  # 进度条高度
    PROGRESS_BORDER_RADIUS = 5  # 进度条圆角半径
    
    # 滑块尺寸
    SLIDER_TRACK_HEIGHT = 6  # 轨道高度
    SLIDER_THUMB_SIZE = 16  # 滑块大小
    
    # 开关尺寸
    SWITCH_WIDTH = 50  # 开关宽度
    SWITCH_HEIGHT = 24  # 开关高度
    SWITCH_THUMB_SIZE = 20  # 滑块大小
    
    # 复选框尺寸
    CHECKBOX_BOX_SIZE = 18  # 复选框大小
    CHECKBOX_BORDER_WIDTH = 1  # 边框宽度
    
    # 单选按钮尺寸
    RADIO_OUTER_SIZE = 18  # 外圈大小
    RADIO_INNER_SIZE = 10  # 内圈大小
    
    # 分割线尺寸
    DIVIDER_LINE_WIDTH = 1  # 线条宽度
    DIVIDER_MARGIN_VERTICAL = 16  # 垂直间距
    DIVIDER_MARGIN_HORIZONTAL = 12  # 水平间距
    
    @staticmethod
    def scale(value: int, dpi_scale: float = 1.0) -> int:
        """
        根据 DPI 缩放比例调整尺寸
        
        Args:
            value: 原始尺寸值
            dpi_scale: DPI 缩放比例（1.0 = 96 DPI, 1.25 = 120 DPI, 等）
        
        Returns:
            缩放后的尺寸值
        """
        return int(value * dpi_scale)


class ButtonStyles:
    """按钮样式配置 - 按主题色组织"""
    
    # ==================== Primary (主要按钮) ====================
    PRIMARY = {
        'color': ThemeColors.PRIMARY,
        'color_pressed': ThemeColors.PRIMARY_PRESSED,
        'color_hover': ThemeColors.PRIMARY_HOVER,
        'text': ThemeColors.WHITE,
        'border': ThemeColors.PRIMARY,
    }
    
    # ==================== Success (成功按钮) ====================
    SUCCESS = {
        'color': ThemeColors.SUCCESS,
        'color_pressed': ThemeColors.SUCCESS_PRESSED,
        'color_hover': ThemeColors.SUCCESS_HOVER,
        'text': ThemeColors.WHITE,
        'border': ThemeColors.SUCCESS,
    }
    
    # ==================== Warning (警告按钮) ====================
    WARNING = {
        'color': ThemeColors.WARNING,
        'color_pressed': ThemeColors.WARNING_PRESSED,
        'color_hover': ThemeColors.WARNING_HOVER,
        'text': ThemeColors.WHITE,
        'border': ThemeColors.WARNING,
    }
    
    # ==================== Danger (危险按钮) ====================
    DANGER = {
        'color': ThemeColors.DANGER,
        'color_pressed': ThemeColors.DANGER_PRESSED,
        'color_hover': ThemeColors.DANGER_HOVER,
        'text': ThemeColors.WHITE,
        'border': ThemeColors.DANGER,
    }
    
    # ==================== Info (信息按钮) ====================
    INFO = {
        'color': ThemeColors.INFO,
        'color_pressed': ThemeColors.INFO_PRESSED,
        'color_hover': ThemeColors.INFO_HOVER,
        'text': ThemeColors.WHITE,
        'border': ThemeColors.INFO,
    }
    
    # ==================== Default (默认按钮) ====================
    DEFAULT = {
        'color': ThemeColors.DEFAULT_BG,
        'color_pressed': ThemeColors.DEFAULT_PRESSED,
        'color_hover': ThemeColors.DEFAULT_HOVER,
        'text': ThemeColors.TEXT_REGULAR,
        'border': ThemeColors.DEFAULT_BORDER,
    }
    
    # ==================== Plain Styles (朴素按钮) ====================
    PLAIN_STYLES = {
        'primary': {
            'color': ThemeColors.WHITE,
            'color_pressed': ThemeColors.PRIMARY_PRESSED,
            'color_hover': ThemeColors.PRIMARY_HOVER,
            'text': ThemeColors.PRIMARY,
            'border': ThemeColors.PRIMARY,
        },
        'success': {
            'color': ThemeColors.WHITE,
            'color_pressed': ThemeColors.SUCCESS_PRESSED,
            'color_hover': ThemeColors.SUCCESS_HOVER,
            'text': ThemeColors.SUCCESS,
            'border': ThemeColors.SUCCESS,
        },
        'warning': {
            'color': ThemeColors.WHITE,
            'color_pressed': ThemeColors.WARNING_PRESSED,
            'color_hover': ThemeColors.WARNING_HOVER,
            'text': ThemeColors.WARNING,
            'border': ThemeColors.WARNING,
        },
        'danger': {
            'color': ThemeColors.WHITE,
            'color_pressed': ThemeColors.DANGER_PRESSED,
            'color_hover': ThemeColors.DANGER_HOVER,
            'text': ThemeColors.DANGER,
            'border': ThemeColors.DANGER,
        },
        'info': {
            'color': ThemeColors.WHITE,
            'color_pressed': ThemeColors.INFO_PRESSED,
            'color_hover': ThemeColors.INFO_HOVER,
            'text': ThemeColors.INFO,
            'border': ThemeColors.INFO,
        },
        'default': {
            'color': ThemeColors.WHITE,
            'color_pressed': ThemeColors.DEFAULT_PRESSED,
            'color_hover': ThemeColors.DEFAULT_HOVER,
            'text': ThemeColors.TEXT_REGULAR,
            'border': ThemeColors.DEFAULT_BORDER,
        },
    }


class TextStyles:
    """文本样式配置"""
    
    # 文本颜色映射
    COLORS = {
        'default': ThemeColors.TEXT_REGULAR,
        'primary': ThemeColors.PRIMARY,
        'success': ThemeColors.SUCCESS,
        'warning': ThemeColors.WARNING,
        'danger': ThemeColors.DANGER,
        'info': ThemeColors.INFO,
    }
    
    # 字体配置
    FONT_FAMILY = "Microsoft YaHei"  # 微软雅黑
    FONT_WEIGHT_NORMAL = 400
    FONT_WEIGHT_BOLD = 700


class TagStyles:
    """标签样式配置"""
    
    # 标签颜色映射（浅色背景 + 深色文字）
    STYLES = {
        'default': {
            'bg': '#F5F7FA',
            'text': ThemeColors.TEXT_SECONDARY,
        },
        'primary': {
            'bg': '#ECF5FF',
            'text': ThemeColors.PRIMARY,
        },
        'success': {
            'bg': '#F0F9EB',
            'text': ThemeColors.SUCCESS,
        },
        'warning': {
            'bg': '#FDF6EC',
            'text': ThemeColors.WARNING,
        },
        'danger': {
            'bg': '#FEF0F0',
            'text': ThemeColors.DANGER,
        },
        'info': {
            'bg': '#F4F4F5',
            'text': ThemeColors.INFO,
        },
    }


class BadgeStyles:
    """徽章样式配置"""
    
    # 徽章颜色映射
    COLORS = {
        'primary': ThemeColors.PRIMARY,
        'success': ThemeColors.SUCCESS,
        'warning': ThemeColors.WARNING,
        'danger': ThemeColors.DANGER,
        'info': ThemeColors.INFO,
    }
    
    # 默认最大值
    DEFAULT_MAX_VALUE = 99


class LoadingStyles:
    """加载组件样式配置"""
    
    # 遮罩背景色（半透明白色）
    MASK_BG = ThemeColors.WHITE
    
    # 加载图标颜色
    SPINNER_COLOR = ThemeColors.PRIMARY
    
    # 加载文本颜色
    TEXT_COLOR = ThemeColors.PRIMARY
    
    # 文本内容
    DEFAULT_TEXT = "加载中..."


class AvatarStyles:
    """头像组件样式配置"""
    
    # 默认背景色
    BG_DEFAULT = ThemeColors.INFO
    
    # 文字颜色
    TEXT_COLOR = ThemeColors.WHITE
    
    # 边框颜色
    BORDER_COLOR = ThemeColors.BORDER_BASE
    
    # 尺寸
    SIZE_SMALL = 32
    SIZE_NORMAL = 40
    SIZE_LARGE = 56
    
    # 字体大小
    FONT_SIZE_SMALL = 14
    FONT_SIZE_NORMAL = 18
    FONT_SIZE_LARGE = 24


class DividerStyles:
    """分割线组件样式配置"""
    
    # 线条颜色
    LINE_COLOR = ThemeColors.BORDER_BASE
    
    # 文字颜色
    TEXT_COLOR = ThemeColors.TEXT_SECONDARY
    
    # 线条宽度
    LINE_WIDTH = 1
    
    # 间距
    MARGIN_VERTICAL = 16
    MARGIN_HORIZONTAL = 16


class ProgressStyles:
    """进度条组件样式配置"""
    
    # 轨道背景色
    TRACK_BG = ThemeColors.BORDER_LIGHTER
    
    # 进度条颜色
    BAR_COLORS = {
        'primary': ThemeColors.PRIMARY,
        'success': ThemeColors.SUCCESS,
        'warning': ThemeColors.WARNING,
        'danger': ThemeColors.DANGER,
        'info': ThemeColors.INFO,
    }
    
    # 文字颜色
    TEXT_COLOR = ThemeColors.TEXT_REGULAR
    
    # 高度
    HEIGHT_NORMAL = 12
    HEIGHT_SMALL = 6
    
    # 圆角
    BORDER_RADIUS = 6


class SliderStyles:
    """滑块组件样式配置"""
    
    # 轨道颜色
    TRACK_BG = ThemeColors.BORDER_LIGHT
    TRACK_ACTIVE = ThemeColors.PRIMARY
    
    # 滑块颜色
    THUMB_COLOR = ThemeColors.WHITE
    THUMB_BORDER = ThemeColors.PRIMARY
    THUMB_HOVER = ThemeColors.PRIMARY_HOVER
    
    # 尺寸
    TRACK_HEIGHT = 4
    THUMB_SIZE = 16
    
    # 标记颜色
    MARK_COLOR = ThemeColors.TEXT_SECONDARY


class SwitchStyles:
    """开关组件样式配置"""
    
    # 开启状态
    ON_BG = ThemeColors.PRIMARY
    ON_THUMB = ThemeColors.WHITE
    
    # 关闭状态
    OFF_BG = ThemeColors.BORDER_BASE
    OFF_THUMB = ThemeColors.WHITE
    
    # 尺寸
    WIDTH = 50
    HEIGHT = 26
    THUMB_SIZE = 22


class CheckboxStyles:
    """复选框组件样式配置"""
    
    # 未选中
    UNCHECKED_BG = ThemeColors.WHITE
    UNCHECKED_BORDER = ThemeColors.BORDER_BASE
    
    # 选中
    CHECKED_BG = ThemeColors.PRIMARY
    CHECKED_BORDER = ThemeColors.PRIMARY
    CHECKED_ICON = ThemeColors.WHITE
    
    # 禁用
    DISABLED_BG = ThemeColors.BORDER_EXTRA_LIGHT
    DISABLED_BORDER = ThemeColors.BORDER_LIGHT
    DISABLED_ICON = ThemeColors.TEXT_PLACEHOLDER
    
    # 尺寸
    BOX_SIZE = 16
    
    # 文字间距
    LABEL_SPACING = 8


class RadioStyles:
    """单选框组件样式配置"""
    
    # 未选中
    UNCHECKED_BG = ThemeColors.WHITE
    UNCHECKED_BORDER = ThemeColors.BORDER_BASE
    
    # 选中
    CHECKED_BORDER = ThemeColors.PRIMARY
    CHECKED_DOT = ThemeColors.PRIMARY
    
    # 禁用
    DISABLED_BG = ThemeColors.BORDER_EXTRA_LIGHT
    DISABLED_BORDER = ThemeColors.BORDER_LIGHT
    DISABLED_DOT = ThemeColors.TEXT_PLACEHOLDER
    
    # 尺寸
    OUTER_SIZE = 16
    INNER_SIZE = 8
    
    # 文字间距
    LABEL_SPACING = 8


class TextFieldStyles:
    """文本输入框样式配置"""
    
    # 边框颜色
    BORDER_DEFAULT = ThemeColors.BORDER_BASE  # '#DCDFE6'
    BORDER_FOCUSED = ThemeColors.PRIMARY      # '#409EFF'
    
    # 背景颜色
    BG_DEFAULT = '#F5F7FA'   # 默认背景（浅灰）
    BG_FOCUSED = ThemeColors.WHITE  # 聚焦时背景（白色）
    
    # 文本颜色
    TEXT_COLOR = ThemeColors.TEXT_PRIMARY  # '#303133'
    
    # 占位符颜色
    PLACEHOLDER_COLOR = ThemeColors.TEXT_PLACEHOLDER  # '#C0C4CC'
    
    # 光标颜色
    CURSOR_COLOR = ThemeColors.PRIMARY  # '#409EFF'
    
    # 选中文本背景色（半透明蓝色）
    SELECTION_BG = (64, 158, 255, 100)  # RGBA


class ShadowStyles:
    """阴影样式配置（预留）"""
    
    # 阴影层级
    SHADOW_LIGHT = {
        'offset_x': 0,
        'offset_y': 2,
        'blur': 4,
        'color': (0, 0, 0, 30),  # RGBA
    }
    
    SHADOW_MEDIUM = {
        'offset_x': 0,
        'offset_y': 4,
        'blur': 8,
        'color': (0, 0, 0, 40),
    }
    
    SHADOW_HEAVY = {
        'offset_x': 0,
        'offset_y': 8,
        'blur': 16,
        'color': (0, 0, 0, 50),
    }


class ThemeConfig:
    """全局主题配置管理器"""
    
    def __init__(self):
        self.colors = ThemeColors()
        self.sizes = ThemeSizes()
        self.button_styles = ButtonStyles()
        self.text_styles = TextStyles()
        self.tag_styles = TagStyles()
        self.badge_styles = BadgeStyles()
        self.loading_styles = LoadingStyles()
        self.avatar_styles = AvatarStyles()
        self.divider_styles = DividerStyles()
        self.progress_styles = ProgressStyles()
        self.slider_styles = SliderStyles()
        self.switch_styles = SwitchStyles()
        self.checkbox_styles = CheckboxStyles()
        self.radio_styles = RadioStyles()
        self.textfield_styles = TextFieldStyles()
        self.shadow_styles = ShadowStyles()
    
    def get_button_style(self, button_type: str, plain: bool = False) -> dict:
        """获取按钮样式
        
        Args:
            button_type: 按钮类型 (default/primary/success/warning/danger/info)
            plain: 是否为朴素按钮
        
        Returns:
            样式字典 {'color': hex, 'color_pressed': hex, 'color_hover': hex, 'text': hex, 'border': hex}
        """
        if plain:
            return self.button_styles.PLAIN_STYLES.get(
                button_type, 
                self.button_styles.PLAIN_STYLES['default']
            )
        else:
            style_map = {
                'default': self.button_styles.DEFAULT,
                'primary': self.button_styles.PRIMARY,
                'success': self.button_styles.SUCCESS,
                'warning': self.button_styles.WARNING,
                'danger': self.button_styles.DANGER,
                'info': self.button_styles.INFO,
            }
            return style_map.get(button_type, self.button_styles.DEFAULT)
    
    def get_text_color(self, text_type: str) -> tuple:
        """获取文本颜色"""
        return self.text_styles.COLORS.get(
            text_type, 
            ThemeColors.TEXT_PRIMARY
        )
    
    def get_tag_style(self, tag_type: str) -> dict:
        """获取标签样式"""
        return self.tag_styles.STYLES.get(
            tag_type,
            self.tag_styles.STYLES['default']
        )
    
    def get_badge_color(self, badge_type: str) -> tuple:
        """获取徽章颜色"""
        return self.badge_styles.COLORS.get(
            badge_type,
            ThemeColors.DANGER
        )
    
    def get_progress_color(self, progress_type: str) -> tuple:
        """获取进度条颜色"""
        # 使用按钮颜色作为进度条颜色
        button_style = getattr(self.button_styles, progress_type.upper(), None)
        if button_style:
            return button_style.get('color', ThemeColors.PRIMARY)
        return ThemeColors.PRIMARY


# 创建全局主题实例
theme = ThemeConfig()
