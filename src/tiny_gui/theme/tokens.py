"""
设计令牌系统 - Design Tokens
基于 Element Plus 设计规范的完整设计令牌体系

设计令牌是设计系统的最小单位，用于确保设计的一致性和可维护性。
参考：https://element-plus.org/zh-CN/guide/design.html
"""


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


# ==================== 设计令牌导出 ====================

class DesignTokens:
    """
    设计令牌总集合
    
    提供统一的访问接口，方便在组件中使用设计令牌。
    """
    
    colors = ColorTokens()
    typography = TypographyTokens()
    spacing = SpacingTokens()
    border_radius = BorderRadiusTokens()
    shadow = ShadowTokens()
    animation = AnimationTokens()
    breakpoint = BreakpointTokens()
    z_index = ZIndexTokens()
    size = SizeTokens()
    
    @staticmethod
    def get_color(color_name: str) -> str:
        """
        获取颜色令牌
        
        Args:
            color_name: 颜色名称，如 'BLUE_500', 'TEXT_PRIMARY'
        
        Returns:
            颜色值（十六进制字符串）
        """
        return getattr(ColorTokens, color_name, None)
    
    @staticmethod
    def get_spacing(spacing_name: str) -> int:
        """
        获取间距令牌
        
        Args:
            spacing_name: 间距名称，如 'SPACING_MD', 'PADDING_LG'
        
        Returns:
            间距值（像素）
        """
        return getattr(SpacingTokens, spacing_name, None)
    
    @staticmethod
    def get_font_size(size_name: str) -> int:
        """
        获取字体大小令牌
        
        Args:
            size_name: 字体大小名称，如 'FONT_SIZE_BASE', 'FONT_SIZE_LG'
        
        Returns:
            字体大小（像素）
        """
        return getattr(TypographyTokens, size_name, None)
