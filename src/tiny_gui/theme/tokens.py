"""
设计令牌系统 - Design Tokens
基于 Element Plus 设计规范的完整设计令牌体系

设计令牌是设计系统的最小单位，用于确保设计的一致性和可维护性。
参考：https://element-plus.org/zh-CN/guide/design.html
"""

from typing import Tuple
from enum import Enum


# ==================== 组件类型枚举 (Component Type Enum) ====================

class ComponentType(Enum):
    """
    组件类型枚举 - 用于按钮、标签等组件的类型定义
    
    用于限制类型名称，避免拼写错误，并提供更好的类型提示。
    
    使用示例：
        from tiny_gui.theme.tokens import ComponentType
        from tiny_gui.ui import Button
        
        # ✅ 推荐方式：直接使用 Enum（函数签名直接接收 ComponentType）
        Button(text="确认", type=ComponentType.PRIMARY)
        Button(text="取消", type=ComponentType.DEFAULT)
        
        # 类型比较（直接使用 Enum，不需要 .value）
        if button_type == ComponentType.DANGER:
            print("这是危险操作按钮")
        
        # 内部存储的也是 Enum，方便比较和判断
        btn = Button(text="测试", type=ComponentType.SUCCESS)
        if btn.button_type == ComponentType.SUCCESS:
            print("匹配成功")
    """
    DEFAULT = 'default'   # 默认类型
    PRIMARY = 'primary'   # 主要类型
    SUCCESS = 'success'   # 成功类型
    WARNING = 'warning'   # 警告类型
    DANGER = 'danger'     # 危险类型
    INFO = 'info'         # 信息类型


# ==================== 组件尺寸枚举 (Component Size Enum) ====================

class ComponentSize(Enum):
    """
    组件尺寸枚举 - 用于按钮、输入框等组件的尺寸定义
    
    用于限制尺寸名称，避免拼写错误，并提供更好的类型提示。
    
    使用示例：
        from tiny_gui.theme.tokens import ComponentSize
        from tiny_gui.ui import Button
        
        # ✅ 推荐方式：直接使用 Enum
        Button(text="小按钮", size=ComponentSize.SMALL)
        Button(text="默认按钮", size=ComponentSize.DEFAULT)
        Button(text="大按钮", size=ComponentSize.LARGE)
        
        # 尺寸比较
        if button_size == ComponentSize.LARGE:
            print("这是大尺寸按钮")
    """
    SMALL = 'small'     # 小尺寸
    DEFAULT = 'default' # 默认尺寸
    LARGE = 'large'     # 大尺寸


# ==================== 颜色系统 (Color System) ====================

class ColorTokens:
    """
    颜色令牌 - 按功能分类
    
    Element Plus 使用 HSL 色彩模型，通过调整色相、饱和度、亮度来生成配色方案。
    """
    
    # ==================== 品牌色 (Brand Colors) ====================
    # 主色调：蓝色系
    BLUE_50 = '#ECF5FF'   # 最浅
    BLUE_100 = '#D9ECFF'
    BLUE_200 = '#C6E2FF'
    BLUE_300 = '#B3D8FF'
    BLUE_400 = '#A0CFFF'
    BLUE_500 = '#409EFF'  # 主色
    BLUE_600 = '#337ECC'
    BLUE_700 = '#265F99'
    BLUE_800 = '#1A4066'
    BLUE_900 = '#0D2033'  # 最深
    
    # 绿色系
    GREEN_50 = '#F0F9EB'
    GREEN_500 = '#67C23A'  # 成功
    
    # 橙色系
    ORANGE_50 = '#FDF6EC'
    ORANGE_500 = '#E6A23C' # 警告
    
    # 红色系
    RED_50 = '#FEF0F0'
    RED_500 = '#F56C6C'    # 危险
    
    # 灰色系
    GRAY_50 = '#F4F4F5'
    GRAY_500 = '#909399'   # 信息
    
    # ==================== 中性色 (Neutral Colors) ====================
    # 文本色
    TEXT_PRIMARY = '#303133'    # 主要文本
    TEXT_REGULAR = '#606266'    # 常规文本
    TEXT_SECONDARY = '#909399'  # 次要文本
    TEXT_PLACEHOLDER = '#C0C4CC' # 占位符文本
    TEXT_DISABLED = '#DCDFE6'   # 禁用文本
    
    # 边框色
    BORDER_BASE = '#DCDFE6'
    BORDER_LIGHT = '#E4E7ED'
    BORDER_LIGHTER = '#EBEEF5'
    BORDER_EXTRA_LIGHT = '#F2F6FC'
    
    # 背景色
    BG_WHITE = '#FFFFFF'
    BG_PAGE = '#F5F7FA'
    BG_OVERLAY = '#F2F3F5'
    
    # 填充色
    FILL_BASE = '#F0F2F5'
    FILL_LIGHT = '#F5F7FA'
    FILL_LIGHTER = '#FAFAFA'
    FILL_DARK = '#DCDFE6'
    
    # 选择背景色
    SELECTION_BG = '#409EFF'  # 选择背景色（蓝色）
    SELECTION_BG_ALPHA = 80   # 选择背景透明度
    
    # ==================== 状态色 (State Colors) ====================
    # 成功状态
    SUCCESS_COLOR = '#67C23A'
    SUCCESS_BG = '#F0F9EB'
    SUCCESS_BORDER = '#E1F3D8'
    
    # 警告状态
    WARNING_COLOR = '#E6A23C'
    WARNING_BG = '#FDF6EC'
    WARNING_BORDER = '#FAECD8'
    
    # 危险状态
    DANGER_COLOR = '#F56C6C'
    DANGER_BG = '#FEF0F0'
    DANGER_BORDER = '#FDE2E2'
    
    # 信息状态
    INFO_COLOR = '#909399'
    INFO_BG = '#F4F4F5'
    INFO_BORDER = '#E9E9EB'
    
    # ==================== 遮罩色 (Overlay Colors) ====================
    MASK_EXTRA_LIGHT = 'rgba(255, 255, 255, 0.3)'
    MASK_LIGHT = 'rgba(255, 255, 255, 0.5)'
    MASK_MEDIUM = 'rgba(255, 255, 255, 0.7)'
    MASK_HEAVY = 'rgba(255, 255, 255, 0.9)'
    
    # 深色遮罩
    MASK_DARK_LIGHT = 'rgba(0, 0, 0, 0.3)'
    MASK_DARK_MEDIUM = 'rgba(0, 0, 0, 0.5)'
    MASK_DARK_HEAVY = 'rgba(0, 0, 0, 0.7)'
    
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
        if isinstance(color, str) and color.startswith('#'):
            color = color.lstrip('#')
            if len(color) == 3:
                color = ''.join([c*2 for c in color])
            r = int(color[0:2], 16)
            g = int(color[2:4], 16)
            b = int(color[4:6], 16)
            return (r, g, b)
        
        raise ValueError(f"Unsupported color format: {color}")


# ==================== 字体系统 (Typography System) ====================

class TypographyTokens:
    """
    字体令牌 - 定义字体家族、大小、行高、字重等
    
    Element Plus 使用系统字体栈，优先使用各平台的默认字体。
    """
    
    # ==================== 字体家族 (Font Family) ====================
    FONT_FAMILY_BASE = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", "Noto Color Emoji"'
    FONT_FAMILY_CODE = 'SFMono-Regular, Consolas, "Liberation Mono", Menlo, Courier, monospace'
    
    # 中文优化
    FONT_FAMILY_CN = '"Microsoft YaHei", "PingFang SC", "Hiragino Sans GB", "WenQuanYi Micro Hei", sans-serif'
    
    # ==================== 字体大小 (Font Size) ====================
    FONT_SIZE_XS = 12   # 超小
    FONT_SIZE_SM = 13   # 小
    FONT_SIZE_BASE = 14 # 基础
    FONT_SIZE_MD = 16   # 中等
    FONT_SIZE_LG = 18   # 大
    FONT_SIZE_XL = 20   # 超大
    FONT_SIZE_2XL = 24  # 标题
    FONT_SIZE_3XL = 30  # 大标题
    FONT_SIZE_4XL = 36  # 特大标题
    
    # ==================== 字重 (Font Weight) ====================
    FONT_WEIGHT_LIGHT = 300
    FONT_WEIGHT_NORMAL = 400
    FONT_WEIGHT_MEDIUM = 500
    FONT_WEIGHT_SEMIBOLD = 600
    FONT_WEIGHT_BOLD = 700
    
    # ==================== 行高 (Line Height) ====================
    LINE_HEIGHT_TIGHT = 1.25   # 紧凑
    LINE_HEIGHT_BASE = 1.5     # 基础
    LINE_HEIGHT_RELAXED = 1.75 # 宽松
    
    # ==================== 字间距 (Letter Spacing) ====================
    LETTER_SPACING_TIGHT = '-0.025em'
    LETTER_SPACING_BASE = '0'
    LETTER_SPACING_WIDE = '0.025em'


# ==================== 间距系统 (Spacing System) ====================

class SpacingTokens:
    """
    间距令牌 - 基于 4px 网格系统
    
    Element Plus 使用 4px 作为基础单位，所有间距都是 4 的倍数。
    """
    
    # 基础间距（4px 网格）
    SPACING_0 = 0
    SPACING_1 = 4    # xs
    SPACING_2 = 8    # sm
    SPACING_3 = 12   # md
    SPACING_4 = 16   # lg
    SPACING_5 = 20   # xl
    SPACING_6 = 24   # 2xl
    SPACING_8 = 32   # 3xl
    SPACING_10 = 40  # 4xl
    SPACING_12 = 48  # 5xl
    SPACING_16 = 64  # 6xl
    
    # 语义化间距
    SPACING_XS = SPACING_1
    SPACING_SM = SPACING_2
    SPACING_MD = SPACING_3
    SPACING_LG = SPACING_4
    SPACING_XL = SPACING_5
    SPACING_2XL = SPACING_6
    SPACING_3XL = SPACING_8
    
    # 内边距预设
    PADDING_XS = SPACING_1
    PADDING_SM = SPACING_2
    PADDING_MD = SPACING_3
    PADDING_LG = SPACING_4
    PADDING_XL = SPACING_5
    
    # 外边距预设
    MARGIN_XS = SPACING_1
    MARGIN_SM = SPACING_2
    MARGIN_MD = SPACING_3
    MARGIN_LG = SPACING_4
    MARGIN_XL = SPACING_5


# ==================== 圆角系统 (Border Radius System) ====================

class BorderRadiusTokens:
    """
    圆角令牌 - 定义组件的圆角大小
    
    Element Plus 使用统一的圆角规范，确保视觉一致性。
    """
    
    RADIUS_NONE = 0      # 无圆角
    RADIUS_XS = 2        # 超小圆角
    RADIUS_SM = 4        # 小圆角（按钮、输入框）
    RADIUS_MD = 8        # 中等圆角（卡片）
    RADIUS_LG = 12       # 大圆角
    RADIUS_XL = 16       # 超大圆角
    RADIUS_FULL = 9999   # 完全圆形（徽章、头像）
    
    # 语义化圆角
    RADIUS_BUTTON = RADIUS_SM
    RADIUS_INPUT = RADIUS_SM
    RADIUS_CARD = RADIUS_MD
    RADIUS_BADGE = RADIUS_FULL
    RADIUS_AVATAR = RADIUS_FULL
    RADIUS_MESSAGE = RADIUS_MD  # 消息提示圆角


# ==================== 阴影系统 (Shadow System) ====================

class ShadowTokens:
    """
    阴影令牌 - 定义不同层级的阴影效果
    
    Element Plus 提供三个层级的阴影，用于区分组件的层级关系。
    """
    
    # 轻量阴影（悬浮效果）
    SHADOW_LIGHT = {
        'offset_x': 0,
        'offset_y': 2,
        'blur': 4,
        'spread': 0,
        'color': 'rgba(0, 0, 0, 0.12)',
    }
    
    # 中等阴影（下拉菜单、弹出框）
    SHADOW_MEDIUM = {
        'offset_x': 0,
        'offset_y': 4,
        'blur': 8,
        'spread': 0,
        'color': 'rgba(0, 0, 0, 0.16)',
    }
    
    # 重量阴影（模态框、通知）
    SHADOW_HEAVY = {
        'offset_x': 0,
        'offset_y': 8,
        'blur': 16,
        'spread': 0,
        'color': 'rgba(0, 0, 0, 0.20)',
    }
    
    # CSS 格式
    SHADOW_LIGHT_CSS = '0 2px 4px rgba(0, 0, 0, 0.12)'
    SHADOW_MEDIUM_CSS = '0 4px 8px rgba(0, 0, 0, 0.16)'
    SHADOW_HEAVY_CSS = '0 8px 16px rgba(0, 0, 0, 0.20)'


# ==================== 动画系统 (Animation System) ====================

class AnimationTokens:
    """
    动画令牌 - 定义过渡时间和缓动函数
    
    Element Plus 使用统一的动画时长和缓动函数，确保交互流畅。
    """
    
    # 动画时长
    DURATION_FAST = 100     # 快速（微交互）
    DURATION_BASE = 200     # 基础（按钮、链接）
    DURATION_SLOW = 300     # 慢速（展开、折叠）
    DURATION_SLOWER = 400   # 更慢（页面切换）
    
    # 语义化时长
    DURATION_HOVER = DURATION_FAST    # 悬停
    DURATION_CLICK = DURATION_BASE    # 点击
    DURATION_EXPAND = DURATION_SLOW   # 展开
    DURATION_FADE = DURATION_SLOW     # 淡入淡出
    
    # 缓动函数
    EASING_LINEAR = 'linear'
    EASING_EASE = 'ease'
    EASING_EASE_IN = 'ease-in'
    EASING_EASE_OUT = 'ease-out'
    EASING_EASE_IN_OUT = 'ease-in-out'
    
    # Element Plus 推荐缓动
    EASING_DEFAULT = 'cubic-bezier(0.4, 0, 0.2, 1)'
    EASING_ENTER = 'cubic-bezier(0, 0, 0.2, 1)'
    EASING_LEAVE = 'cubic-bezier(0.4, 0, 1, 1)'


# ==================== 断点系统 (Breakpoint System) ====================

class BreakpointTokens:
    """
    断点令牌 - 响应式设计的屏幕宽度断点
    
    Element Plus 提供五个标准断点，用于响应式布局。
    """
    
    BREAKPOINT_XS = 0       # 超小屏幕（手机）
    BREAKPOINT_SM = 768     # 小屏幕（平板竖屏）
    BREAKPOINT_MD = 992     # 中等屏幕（平板横屏）
    BREAKPOINT_LG = 1200    # 大屏幕（桌面）
    BREAKPOINT_XL = 1920    # 超大屏幕（大桌面）
    
    # 语义化断点
    BREAKPOINT_MOBILE = BREAKPOINT_XS
    BREAKPOINT_TABLET_PORTRAIT = BREAKPOINT_SM
    BREAKPOINT_TABLET_LANDSCAPE = BREAKPOINT_MD
    BREAKPOINT_DESKTOP = BREAKPOINT_LG
    BREAKPOINT_LARGE_DESKTOP = BREAKPOINT_XL


# ==================== Z-Index 系统 (Z-Index System) ====================

class ZIndexTokens:
    """
    Z-Index 令牌 - 定义组件的堆叠顺序
    
    Element Plus 使用 2000 作为基础值，每增加一个层级加 100。
    """
    
    Z_INDEX_BASE = 2000         # 基础层级
    Z_INDEX_DROPDOWN = 2100     # 下拉菜单
    Z_INDEX_STICKY = 2200       # 吸顶元素
    Z_INDEX_FIXED = 2300        # 固定定位
    Z_INDEX_MODAL = 2400        # 模态框
    Z_INDEX_POPOVER = 2500      # 气泡卡片
    Z_INDEX_TOOLTIP = 2600      # 文字提示
    Z_INDEX_NOTIFICATION = 2700 # 通知
    Z_INDEX_LOADING = 2800      # 加载遮罩
    Z_INDEX_MESSAGE = 2900      # 消息提示


# ==================== 尺寸系统 (Size System) ====================

class SizeTokens:
    """
    尺寸令牌 - 定义组件的标准尺寸
    
    Element Plus 提供四种标准尺寸，所有组件都应遵循这个规范。
    """
    
    # 组件尺寸
    SIZE_SMALL = 'small'
    SIZE_DEFAULT = 'default'
    SIZE_LARGE = 'large'
    
    # 高度规范
    HEIGHT_SMALL = 24
    HEIGHT_DEFAULT = 32
    HEIGHT_LARGE = 40
    
    # 图标尺寸
    ICON_SIZE_SMALL = 14
    ICON_SIZE_DEFAULT = 16
    ICON_SIZE_LARGE = 18
    
    # Badge徽章尺寸
    BADGE_DOT_SIZE = 10  # 点状徽章大小
    
    # Avatar头像尺寸
    AVATAR_SIZE_SMALL = 30
    AVATAR_SIZE_NORMAL = 40
    AVATAR_SIZE_LARGE = 50
    AVATAR_FONT_SIZE_RATIO = 0.5  # 字体大小相对于头像大小的比例
    AVATAR_BORDER_WIDTH = 1


# ==================== 动态颜色访问器 ====================


class ColorAccessor:
    """
    颜色访问器 - 显式声明所有颜色属性
    
    根据当前主题自动返回对应的颜色值，支持浅色/深色主题切换。
    所有属性都显式声明，IDE和AI可以完整识别。
    
    使用示例：
        primary = DesignTokens.colors.primary
        text_color = DesignTokens.colors.text_primary
        rgb = DesignTokens.colors.to_rgb('#409EFF')
        lighter = DesignTokens.colors.get_lighter_color(primary)  # 获取变亮版本
        darker = DesignTokens.colors.get_darker_color(primary)    # 获取变暗版本
    """
    
    # ==================== 颜色变化因子 (Color Variation Factors) ====================
    # 用于生成颜色的变亮/变暗版本，确保全局一致性
    HOVER_LIGHTEN_FACTOR = 1.1          # 悬停状态 - 变亮 10%
    PRESSED_DARKEN_FACTOR = 0.8         # 按下状态 - 变暗 20%
    
    def _get_color(self, name: str) -> str:
        """内部方法：从主题管理器获取颜色"""
        from .manager import theme_manager
        return theme_manager.get_color(name)
    
    # ==================== 品牌色 ====================
    @property
    def primary(self) -> str:
        """主色"""
        return self._get_color('primary')
    
    @property
    def success(self) -> str:
        """成功色"""
        return self._get_color('success')
    
    @property
    def warning(self) -> str:
        """警告色"""
        return self._get_color('warning')
    
    @property
    def danger(self) -> str:
        """危险色"""
        return self._get_color('danger')
    
    @property
    def info(self) -> str:
        """信息色"""
        return self._get_color('info')
    
    # ==================== 文本色 ====================
    @property
    def text_primary(self) -> str:
        """主要文本颜色"""
        return self._get_color('text_primary')
    
    @property
    def text_regular(self) -> str:
        """常规文本颜色"""
        return self._get_color('text_regular')
    
    @property
    def text_secondary(self) -> str:
        """次要文本颜色"""
        return self._get_color('text_secondary')
    
    @property
    def text_placeholder(self) -> str:
        """占位符文本颜色"""
        return self._get_color('text_placeholder')
    
    # ==================== 背景色 ====================
    @property
    def bg_white(self) -> str:
        """白色背景"""
        return self._get_color('bg_white')
    
    @property
    def bg_page(self) -> str:
        """页面背景"""
        return self._get_color('bg_page')
    
    @property
    def bg_overlay(self) -> str:
        """遮罩背景"""
        return self._get_color('bg_overlay')
    
    # ==================== 边框色 ====================
    @property
    def border_base(self) -> str:
        """基础边框颜色"""
        return self._get_color('border_base')
    
    @property
    def border_light(self) -> str:
        """浅色边框"""
        return self._get_color('border_light')
    
    @property
    def border_lighter(self) -> str:
        """更浅的边框"""
        return self._get_color('border_lighter')
    
    # ==================== 状态背景色 ====================
    @property
    def success_bg(self) -> str:
        """成功状态背景"""
        return ColorTokens.SUCCESS_BG
    
    @property
    def warning_bg(self) -> str:
        """警告状态背景"""
        return ColorTokens.WARNING_BG
    
    @property
    def danger_bg(self) -> str:
        """危险状态背景"""
        return ColorTokens.DANGER_BG
    
    @property
    def info_bg(self) -> str:
        """信息状态背景"""
        return ColorTokens.INFO_BG
    
    # ==================== 选择色 ====================
    @property
    def selection_bg(self) -> str:
        """文本选择背景色"""
        return ColorTokens.SELECTION_BG
    
    @property
    def selection_bg_alpha(self) -> int:
        """文本选择背景透明度"""
        return ColorTokens.SELECTION_BG_ALPHA
    
    # ==================== 其他 ====================
    @property
    def white(self) -> str:
        """纯白色（固定值）"""
        return ColorTokens.BG_WHITE
    
    # ==================== 工具方法 ====================
    def to_rgb(self, color) -> tuple:
        """
        颜色值转 RGB 元组
        
        Args:
            color: 十六进制字符串（如 '#409EFF'）或 RGB 元组
        
        Returns:
            RGB 元组 (r, g, b)
        """
        return ColorTokens.to_rgb(color)
    
    def get_lighter_color(self, color_hex: str, factor: float = None) -> str:
        """
        获取颜色的变亮版本（用于悬停状态等）
        
        Args:
            color_hex: 十六进制颜色值
            factor: 变亮因子（>1），默认使用 HOVER_LIGHTEN_FACTOR
        
        Returns:
            浅色版本的十六进制颜色值
        """
        if factor is None:
            factor = self.HOVER_LIGHTEN_FACTOR
        base_rgb = self.to_rgb(color_hex)
        lighter_rgb = tuple(min(int(c * factor), 255) for c in base_rgb)
        return f'#{lighter_rgb[0]:02x}{lighter_rgb[1]:02x}{lighter_rgb[2]:02x}'
    
    def get_darker_color(self, color_hex: str, factor: float = None) -> str:
        """
        获取颜色的变暗版本（用于按下状态等）
        
        Args:
            color_hex: 十六进制颜色值
            factor: 变暗因子（0-1），默认使用 PRESSED_DARKEN_FACTOR
        
        Returns:
            深色版本的十六进制颜色值
        """
        if factor is None:
            factor = self.PRESSED_DARKEN_FACTOR
        base_rgb = self.to_rgb(color_hex)
        darker_rgb = tuple(int(c * factor) for c in base_rgb)
        return f'#{darker_rgb[0]:02x}{darker_rgb[1]:02x}{darker_rgb[2]:02x}'

# ==================== 设计令牌导出 ====================

# 为每个令牌系统创建显式访问器类（AI友好）

class TypographyAccessor:
    """字体系统访问器 - 显式声明所有属性"""
    pass
    
    # 字体大小
    @property
    def FONT_SIZE_XS(self) -> int: return TypographyTokens.FONT_SIZE_XS
    @property
    def FONT_SIZE_SM(self) -> int: return TypographyTokens.FONT_SIZE_SM
    @property
    def FONT_SIZE_BASE(self) -> int: return TypographyTokens.FONT_SIZE_BASE
    @property
    def FONT_SIZE_MD(self) -> int: return TypographyTokens.FONT_SIZE_MD
    @property
    def FONT_SIZE_LG(self) -> int: return TypographyTokens.FONT_SIZE_LG
    @property
    def FONT_SIZE_XL(self) -> int: return TypographyTokens.FONT_SIZE_XL
    @property
    def FONT_SIZE_2XL(self) -> int: return TypographyTokens.FONT_SIZE_2XL
    @property
    def FONT_SIZE_3XL(self) -> int: return TypographyTokens.FONT_SIZE_3XL
    @property
    def FONT_SIZE_4XL(self) -> int: return TypographyTokens.FONT_SIZE_4XL
    
    # 字重
    @property
    def FONT_WEIGHT_LIGHT(self) -> int: return TypographyTokens.FONT_WEIGHT_LIGHT
    @property
    def FONT_WEIGHT_NORMAL(self) -> int: return TypographyTokens.FONT_WEIGHT_NORMAL
    @property
    def FONT_WEIGHT_MEDIUM(self) -> int: return TypographyTokens.FONT_WEIGHT_MEDIUM
    @property
    def FONT_WEIGHT_SEMIBOLD(self) -> int: return TypographyTokens.FONT_WEIGHT_SEMIBOLD
    @property
    def FONT_WEIGHT_BOLD(self) -> int: return TypographyTokens.FONT_WEIGHT_BOLD
    
    # 行高
    @property
    def LINE_HEIGHT_TIGHT(self) -> float: return TypographyTokens.LINE_HEIGHT_TIGHT
    @property
    def LINE_HEIGHT_BASE(self) -> float: return TypographyTokens.LINE_HEIGHT_BASE
    @property
    def LINE_HEIGHT_RELAXED(self) -> float: return TypographyTokens.LINE_HEIGHT_RELAXED


class SpacingAccessor:
    """间距系统访问器 - 显式声明所有属性"""
    pass
    
    # 基础间距
    @property
    def SPACING_0(self) -> int: return SpacingTokens.SPACING_0
    @property
    def SPACING_1(self) -> int: return SpacingTokens.SPACING_1
    @property
    def SPACING_2(self) -> int: return SpacingTokens.SPACING_2
    @property
    def SPACING_3(self) -> int: return SpacingTokens.SPACING_3
    @property
    def SPACING_4(self) -> int: return SpacingTokens.SPACING_4
    @property
    def SPACING_5(self) -> int: return SpacingTokens.SPACING_5
    @property
    def SPACING_6(self) -> int: return SpacingTokens.SPACING_6
    @property
    def SPACING_8(self) -> int: return SpacingTokens.SPACING_8
    @property
    def SPACING_10(self) -> int: return SpacingTokens.SPACING_10
    @property
    def SPACING_12(self) -> int: return SpacingTokens.SPACING_12
    @property
    def SPACING_16(self) -> int: return SpacingTokens.SPACING_16
    
    # 语义化间距
    @property
    def SPACING_XS(self) -> int: return SpacingTokens.SPACING_XS
    @property
    def SPACING_SM(self) -> int: return SpacingTokens.SPACING_SM
    @property
    def SPACING_MD(self) -> int: return SpacingTokens.SPACING_MD
    @property
    def SPACING_LG(self) -> int: return SpacingTokens.SPACING_LG
    @property
    def SPACING_XL(self) -> int: return SpacingTokens.SPACING_XL
    @property
    def SPACING_2XL(self) -> int: return SpacingTokens.SPACING_2XL
    @property
    def SPACING_3XL(self) -> int: return SpacingTokens.SPACING_3XL


class BorderRadiusAccessor:
    """圆角系统访问器 - 显式声明所有属性"""
    pass
    
    @property
    def RADIUS_NONE(self) -> int: return BorderRadiusTokens.RADIUS_NONE
    @property
    def RADIUS_XS(self) -> int: return BorderRadiusTokens.RADIUS_XS
    @property
    def RADIUS_SM(self) -> int: return BorderRadiusTokens.RADIUS_SM
    @property
    def RADIUS_MD(self) -> int: return BorderRadiusTokens.RADIUS_MD
    @property
    def RADIUS_LG(self) -> int: return BorderRadiusTokens.RADIUS_LG
    @property
    def RADIUS_XL(self) -> int: return BorderRadiusTokens.RADIUS_XL
    @property
    def RADIUS_FULL(self) -> int: return BorderRadiusTokens.RADIUS_FULL
    
    # 语义化圆角
    @property
    def RADIUS_BUTTON(self) -> int: return BorderRadiusTokens.RADIUS_BUTTON
    @property
    def RADIUS_INPUT(self) -> int: return BorderRadiusTokens.RADIUS_INPUT
    @property
    def RADIUS_CARD(self) -> int: return BorderRadiusTokens.RADIUS_CARD
    @property
    def RADIUS_BADGE(self) -> int: return BorderRadiusTokens.RADIUS_BADGE
    @property
    def RADIUS_AVATAR(self) -> int: return BorderRadiusTokens.RADIUS_AVATAR
    @property
    def RADIUS_MESSAGE(self) -> int: return BorderRadiusTokens.RADIUS_MESSAGE


class SizeAccessor:
    """尺寸系统访问器 - 显式声明所有属性"""
    pass
    
    # 组件高度
    @property
    def HEIGHT_SMALL(self) -> int: return SizeTokens.HEIGHT_SMALL
    @property
    def HEIGHT_DEFAULT(self) -> int: return SizeTokens.HEIGHT_DEFAULT
    @property
    def HEIGHT_LARGE(self) -> int: return SizeTokens.HEIGHT_LARGE
    
    # 头像尺寸
    @property
    def AVATAR_SIZE_SMALL(self) -> int: return SizeTokens.AVATAR_SIZE_SMALL
    @property
    def AVATAR_SIZE_NORMAL(self) -> int: return SizeTokens.AVATAR_SIZE_NORMAL
    @property
    def AVATAR_SIZE_LARGE(self) -> int: return SizeTokens.AVATAR_SIZE_LARGE
    @property
    def AVATAR_FONT_SIZE_RATIO(self) -> float: return SizeTokens.AVATAR_FONT_SIZE_RATIO
    @property
    def AVATAR_BORDER_WIDTH(self) -> int: return SizeTokens.AVATAR_BORDER_WIDTH
    
    # 图标尺寸
    @property
    def ICON_SIZE_SMALL(self) -> int: return SizeTokens.ICON_SIZE_SMALL
    @property
    def ICON_SIZE_DEFAULT(self) -> int: return SizeTokens.ICON_SIZE_DEFAULT
    @property
    def ICON_SIZE_LARGE(self) -> int: return SizeTokens.ICON_SIZE_LARGE
    
    # Badge徽章尺寸
    @property
    def BADGE_DOT_SIZE(self) -> int: return SizeTokens.BADGE_DOT_SIZE


class ZIndexAccessor:
    """Z轴层级访问器 - 显式声明所有属性"""
    pass
    
    @property
    def Z_INDEX_BASE(self) -> int: return ZIndexTokens.Z_INDEX_BASE
    @property
    def Z_INDEX_DROPDOWN(self) -> int: return ZIndexTokens.Z_INDEX_DROPDOWN
    @property
    def Z_INDEX_STICKY(self) -> int: return ZIndexTokens.Z_INDEX_STICKY
    @property
    def Z_INDEX_FIXED(self) -> int: return ZIndexTokens.Z_INDEX_FIXED
    @property
    def Z_INDEX_MODAL(self) -> int: return ZIndexTokens.Z_INDEX_MODAL
    @property
    def Z_INDEX_POPOVER(self) -> int: return ZIndexTokens.Z_INDEX_POPOVER
    @property
    def Z_INDEX_TOOLTIP(self) -> int: return ZIndexTokens.Z_INDEX_TOOLTIP
    @property
    def Z_INDEX_NOTIFICATION(self) -> int: return ZIndexTokens.Z_INDEX_NOTIFICATION
    @property
    def Z_INDEX_LOADING(self) -> int: return ZIndexTokens.Z_INDEX_LOADING
    @property
    def Z_INDEX_MESSAGE(self) -> int: return ZIndexTokens.Z_INDEX_MESSAGE


class ShadowAccessor:
    """阴影系统访问器 - 显式声明所有属性"""
    pass
    
    # 阴影配置（字典）
    @property
    def SHADOW_LIGHT(self) -> dict: return ShadowTokens.SHADOW_LIGHT
    @property
    def SHADOW_MEDIUM(self) -> dict: return ShadowTokens.SHADOW_MEDIUM
    @property
    def SHADOW_HEAVY(self) -> dict: return ShadowTokens.SHADOW_HEAVY
    
    # CSS格式字符串
    @property
    def SHADOW_LIGHT_CSS(self) -> str: return ShadowTokens.SHADOW_LIGHT_CSS
    @property
    def SHADOW_MEDIUM_CSS(self) -> str: return ShadowTokens.SHADOW_MEDIUM_CSS
    @property
    def SHADOW_HEAVY_CSS(self) -> str: return ShadowTokens.SHADOW_HEAVY_CSS


class AnimationAccessor:
    """动画系统访问器 - 显式声明所有属性"""
    pass
    
    # 动画时长（毫秒）
    @property
    def DURATION_FAST(self) -> int: return AnimationTokens.DURATION_FAST
    @property
    def DURATION_BASE(self) -> int: return AnimationTokens.DURATION_BASE
    @property
    def DURATION_SLOW(self) -> int: return AnimationTokens.DURATION_SLOW
    @property
    def DURATION_SLOWER(self) -> int: return AnimationTokens.DURATION_SLOWER
    
    # 语义化时长
    @property
    def DURATION_HOVER(self) -> int: return AnimationTokens.DURATION_HOVER
    @property
    def DURATION_CLICK(self) -> int: return AnimationTokens.DURATION_CLICK
    @property
    def DURATION_EXPAND(self) -> int: return AnimationTokens.DURATION_EXPAND
    @property
    def DURATION_FADE(self) -> int: return AnimationTokens.DURATION_FADE
    
    # 缓动函数
    @property
    def EASING_LINEAR(self) -> str: return AnimationTokens.EASING_LINEAR
    @property
    def EASING_EASE(self) -> str: return AnimationTokens.EASING_EASE
    @property
    def EASING_EASE_IN(self) -> str: return AnimationTokens.EASING_EASE_IN
    @property
    def EASING_EASE_OUT(self) -> str: return AnimationTokens.EASING_EASE_OUT
    @property
    def EASING_EASE_IN_OUT(self) -> str: return AnimationTokens.EASING_EASE_IN_OUT
    
    # Element Plus推荐缓动
    @property
    def EASING_DEFAULT(self) -> str: return AnimationTokens.EASING_DEFAULT
    @property
    def EASING_ENTER(self) -> str: return AnimationTokens.EASING_ENTER
    @property
    def EASING_LEAVE(self) -> str: return AnimationTokens.EASING_LEAVE


class BreakpointAccessor:
    """断点系统访问器 - 显式声明所有属性"""
    pass
    
    # 标准断点
    @property
    def BREAKPOINT_XS(self) -> int: return BreakpointTokens.BREAKPOINT_XS
    @property
    def BREAKPOINT_SM(self) -> int: return BreakpointTokens.BREAKPOINT_SM
    @property
    def BREAKPOINT_MD(self) -> int: return BreakpointTokens.BREAKPOINT_MD
    @property
    def BREAKPOINT_LG(self) -> int: return BreakpointTokens.BREAKPOINT_LG
    @property
    def BREAKPOINT_XL(self) -> int: return BreakpointTokens.BREAKPOINT_XL
    
    # 语义化断点
    @property
    def BREAKPOINT_MOBILE(self) -> int: return BreakpointTokens.BREAKPOINT_MOBILE
    @property
    def BREAKPOINT_TABLET_PORTRAIT(self) -> int: return BreakpointTokens.BREAKPOINT_TABLET_PORTRAIT
    @property
    def BREAKPOINT_TABLET_LANDSCAPE(self) -> int: return BreakpointTokens.BREAKPOINT_TABLET_LANDSCAPE
    @property
    def BREAKPOINT_DESKTOP(self) -> int: return BreakpointTokens.BREAKPOINT_DESKTOP
    @property
    def BREAKPOINT_LARGE_DESKTOP(self) -> int: return BreakpointTokens.BREAKPOINT_LARGE_DESKTOP


class DesignTokens:
    """
    设计令牌总集合
    
    提供统一的访问接口，方便在组件中使用设计令牌。
    所有属性都显式声明，支持IDE智能提示和AI静态分析。
    
    使用示例：
        # 动态令牌（支持主题切换）
        color = DesignTokens.colors.primary
        
        # 静态令牌（固定值）
        font_size = DesignTokens.typography.FONT_SIZE_BASE
        spacing = DesignTokens.spacing.SPACING_2
    """
    
    # 动态令牌 - 支持主题切换
    colors = ColorAccessor()  # 颜色访问器
    
    # 静态令牌 - 固定值（显式访问器）
    typography = TypographyAccessor()  # 字体系统
    spacing = SpacingAccessor()  # 间距系统
    border_radius = BorderRadiusAccessor()  # 圆角系统
    size = SizeAccessor()  # 尺寸系统
    z_index = ZIndexAccessor()  # Z轴层级
    shadow = ShadowAccessor()  # 阴影系统
    animation = AnimationAccessor()  # 动画系统
    breakpoint = BreakpointAccessor()  # 断点系统
