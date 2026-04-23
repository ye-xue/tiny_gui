# 设计令牌统一访问接口

## 概述

所有设计令牌现在都使用统一的属性访问接口，无论动态令牌（如颜色，支持主题切换）还是静态令牌（如字体大小、间距等）。

## 统一接口

### 1. 动态令牌 - 颜色系统

颜色令牌支持主题切换，会根据当前主题（浅色/深色）自动返回对应的颜色值。

```python
from tiny_gui.theme import DesignTokens

# ✅ 统一属性访问 - 有IDE智能提示
primary_color = DesignTokens.colors.primary      # 主色
success_color = DesignTokens.colors.success      # 成功色
warning_color = DesignTokens.colors.warning      # 警告色
danger_color = DesignTokens.colors.danger        # 危险色
info_color = DesignTokens.colors.info            # 信息色

# 文本颜色
text_primary = DesignTokens.colors.text_primary      # 主要文本
text_regular = DesignTokens.colors.text_regular      # 常规文本
text_secondary = DesignTokens.colors.text_secondary  # 次要文本

# 背景颜色
bg_white = DesignTokens.colors.bg_white    # 白色背景
bg_page = DesignTokens.colors.bg_page      # 页面背景

# 边框颜色
border_base = DesignTokens.colors.border_base      # 基础边框
border_light = DesignTokens.colors.border_light    # 浅色边框

# 状态背景色（用于Tag等组件）
success_bg = DesignTokens.colors.success_bg  # 成功背景
warning_bg = DesignTokens.colors.warning_bg  # 警告背景
danger_bg = DesignTokens.colors.danger_bg    # 危险背景

# 工具方法
rgb_tuple = DesignTokens.colors.to_rgb('#409EFF')  # 转换为RGB元组
```

**特点：**
- ✅ 支持主题切换（浅色/深色）
- ✅ IDE智能提示
- ✅ 类型安全
- ❌ 不能使用 `getattr()` 动态访问（已优化为映射字典）

### 2. 静态令牌 - 固定值

静态令牌是固定的设计常量，不随主题变化。

#### 字体系统 (typography)

```python
from tiny_gui.theme import DesignTokens

# 字体大小
font_xs = DesignTokens.typography.FONT_SIZE_XS     # 12px
font_sm = DesignTokens.typography.FONT_SIZE_SM     # 13px
font_base = DesignTokens.typography.FONT_SIZE_BASE # 14px
font_md = DesignTokens.typography.FONT_SIZE_MD     # 16px
font_lg = DesignTokens.typography.FONT_SIZE_LG     # 18px
font_xl = DesignTokens.typography.FONT_SIZE_XL     # 20px
font_2xl = DesignTokens.typography.FONT_SIZE_2XL   # 24px

# 字重
weight_normal = DesignTokens.typography.FONT_WEIGHT_NORMAL  # 400
weight_bold = DesignTokens.typography.FONT_WEIGHT_BOLD      # 700

# 行高
line_height_base = DesignTokens.typography.LINE_HEIGHT_BASE  # 1.5
```

#### 间距系统 (spacing)

```python
from tiny_gui.theme import DesignTokens

# 基础间距（4px网格）
spacing_0 = DesignTokens.spacing.SPACING_0   # 0px
spacing_1 = DesignTokens.spacing.SPACING_1   # 4px
spacing_2 = DesignTokens.spacing.SPACING_2   # 8px
spacing_3 = DesignTokens.spacing.SPACING_3   # 12px
spacing_4 = DesignTokens.spacing.SPACING_4   # 16px
spacing_5 = DesignTokens.spacing.SPACING_5   # 20px
spacing_6 = DesignTokens.spacing.SPACING_6   # 24px
spacing_8 = DesignTokens.spacing.SPACING_8   # 32px

# 语义化间距
spacing_xs = DesignTokens.spacing.SPACING_XS  # 4px
spacing_sm = DesignTokens.spacing.SPACING_SM  # 8px
spacing_md = DesignTokens.spacing.SPACING_MD  # 12px
spacing_lg = DesignTokens.spacing.SPACING_LG  # 16px
spacing_xl = DesignTokens.spacing.SPACING_XL  # 20px
```

#### 圆角系统 (border_radius)

```python
from tiny_gui.theme import DesignTokens

radius_none = DesignTokens.border_radius.RADIUS_NONE   # 0
radius_xs = DesignTokens.border_radius.RADIUS_XS       # 2
radius_sm = DesignTokens.border_radius.RADIUS_SM       # 4 (按钮、输入框)
radius_md = DesignTokens.border_radius.RADIUS_MD       # 8 (卡片)
radius_lg = DesignTokens.border_radius.RADIUS_LG       # 12
radius_xl = DesignTokens.border_radius.RADIUS_XL       # 16
radius_full = DesignTokens.border_radius.RADIUS_FULL   # 9999 (圆形)

# 语义化圆角
radius_button = DesignTokens.border_radius.RADIUS_BUTTON    # 4
radius_input = DesignTokens.border_radius.RADIUS_INPUT      # 4
radius_card = DesignTokens.border_radius.RADIUS_CARD        # 8
```

#### 尺寸系统 (size)

```python
from tiny_gui.theme import DesignTokens

# 组件高度
height_small = DesignTokens.size.HEIGHT_SMALL    # 24px
height_default = DesignTokens.size.HEIGHT_DEFAULT # 32px
height_large = DesignTokens.size.HEIGHT_LARGE     # 40px

# 头像尺寸
avatar_small = DesignTokens.size.AVATAR_SIZE_SMALL   # 30px
avatar_normal = DesignTokens.size.AVATAR_SIZE_NORMAL # 40px
avatar_large = DesignTokens.size.AVATAR_SIZE_LARGE   # 50px

# 图标尺寸
icon_small = DesignTokens.size.ICON_SIZE_SMALL     # 14px
icon_default = DesignTokens.size.ICON_SIZE_DEFAULT # 16px
icon_large = DesignTokens.size.ICON_SIZE_LARGE     # 18px
```

#### Z轴层级 (z_index)

```python
from tiny_gui.theme import DesignTokens

z_base = DesignTokens.z_index.Z_INDEX_BASE           # 2000
z_dropdown = DesignTokens.z_index.Z_INDEX_DROPDOWN   # 2100
z_modal = DesignTokens.z_index.Z_INDEX_MODAL         # 2400
z_tooltip = DesignTokens.z_index.Z_INDEX_TOOLTIP     # 2600
z_message = DesignTokens.z_index.Z_INDEX_MESSAGE     # 2900
```

## 使用示例

### 组件中使用设计令牌

```python
from tiny_gui.theme import DesignTokens
from tiny_gui.ui import Component, Button

class MyComponent(Component):
    def __init__(self):
        super().__init__()
        
        # ✅ 统一访问方式 - 所有令牌都是属性访问
        self.font_size = DesignTokens.typography.FONT_SIZE_BASE
        self.padding = DesignTokens.spacing.SPACING_4
        self.border_radius = DesignTokens.border_radius.RADIUS_SM
        self.height = DesignTokens.size.HEIGHT_LARGE
        
    def render(self, context):
        # 获取颜色（动态，支持主题切换）
        primary_color = DesignTokens.colors.primary
        text_color = DesignTokens.colors.text_primary
        
        # 获取固定值（静态）
        font_size = DesignTokens.typography.FONT_SIZE_BASE
        spacing = DesignTokens.spacing.SPACING_2
```

### 创建按钮样式映射

```python
# ✅ 推荐：使用映射字典，避免 getattr()
color_map = {
    'primary': DesignTokens.colors.primary,
    'success': DesignTokens.colors.success,
    'warning': DesignTokens.colors.warning,
    'danger': DesignTokens.colors.danger,
}

# 直接使用
button_color = color_map.get(button_type, DesignTokens.colors.primary)
```

## 优势

### 1. 统一接口

所有设计令牌都使用相同的属性访问方式：
```python
DesignTokens.colors.primary          # 动态令牌
DesignTokens.typography.FONT_SIZE_BASE  # 静态令牌
DesignTokens.spacing.SPACING_2          # 静态令牌
```

### 2. IDE智能提示

输入 `DesignTokens.colors.` 或 `DesignTokens.typography.` 后，IDE会自动列出所有可用属性。

### 3. 类型安全

拼写错误会在编码时发现：
```python
# ❌ 错误：IDE会提示属性不存在
DesignTokens.colors.primry

# ✅ 正确
DesignTokens.colors.primary
```

### 4. 主题支持

颜色令牌自动跟随主题切换：
```python
# 浅色主题
DesignTokens.colors.bg_white  # '#FFFFFF'

# 切换到深色主题
from tiny_gui.theme import ThemeManager
ThemeManager.set_theme('dark')

# 自动更新
DesignTokens.colors.bg_white  # '#141414'
```

## 迁移指南

如果你之前的代码使用了旧的访问方式，可以参考以下迁移示例：

### 旧方式（已废弃）

```python
# ❌ 字符串查找
from tiny_gui.theme import get_color
color = get_color('primary')

# ❌ 直接访问类
from tiny_gui.theme.tokens import TypographyTokens
font_size = TypographyTokens.FONT_SIZE_BASE
```

### 新方式（推荐）

```python
# ✅ 统一属性访问
from tiny_gui.theme import DesignTokens
color = DesignTokens.colors.primary
font_size = DesignTokens.typography.FONT_SIZE_BASE
```

## 注意事项

1. **不要使用 `getattr()`** - 对于动态令牌，应该使用映射字典而非 `getattr()`
2. **颜色是动态的** - `DesignTokens.colors.xxx` 每次访问都会从主题管理器获取最新值
3. **其他令牌是静态的** - `DesignTokens.typography.xxx` 等是固定值，不会变化
4. **IDE提示** - 确保你的IDE支持Python类型提示，以获得最佳的开发体验

## 完整属性列表

### colors (动态)
- primary, success, warning, danger, info
- text_primary, text_regular, text_secondary, text_placeholder
- bg_white, bg_page, bg_overlay
- border_base, border_light, border_lighter
- success_bg, warning_bg, danger_bg, info_bg
- white

### typography (静态)
- FONT_SIZE_XS, FONT_SIZE_SM, FONT_SIZE_BASE, FONT_SIZE_MD, FONT_SIZE_LG, FONT_SIZE_XL, FONT_SIZE_2XL
- FONT_WEIGHT_LIGHT, FONT_WEIGHT_NORMAL, FONT_WEIGHT_MEDIUM, FONT_WEIGHT_SEMIBOLD, FONT_WEIGHT_BOLD
- LINE_HEIGHT_TIGHT, LINE_HEIGHT_BASE, LINE_HEIGHT_RELAXED

### spacing (静态)
- SPACING_0, SPACING_1, SPACING_2, SPACING_3, SPACING_4, SPACING_5, SPACING_6, SPACING_8, SPACING_10, SPACING_12, SPACING_16
- SPACING_XS, SPACING_SM, SPACING_MD, SPACING_LG, SPACING_XL, SPACING_2XL, SPACING_3XL

### border_radius (静态)
- RADIUS_NONE, RADIUS_XS, RADIUS_SM, RADIUS_MD, RADIUS_LG, RADIUS_XL, RADIUS_FULL
- RADIUS_BUTTON, RADIUS_INPUT, RADIUS_CARD, RADIUS_BADGE, RADIUS_AVATAR

### size (静态)
- HEIGHT_SMALL, HEIGHT_DEFAULT, HEIGHT_LARGE
- AVATAR_SIZE_SMALL, AVATAR_SIZE_NORMAL, AVATAR_SIZE_LARGE
- ICON_SIZE_SMALL, ICON_SIZE_DEFAULT, ICON_SIZE_LARGE

### z_index (静态)
- Z_INDEX_BASE, Z_INDEX_DROPDOWN, Z_INDEX_STICKY, Z_INDEX_FIXED, Z_INDEX_MODAL
- Z_INDEX_POPOVER, Z_INDEX_TOOLTIP, Z_INDEX_NOTIFICATION, Z_INDEX_LOADING, Z_INDEX_MESSAGE
