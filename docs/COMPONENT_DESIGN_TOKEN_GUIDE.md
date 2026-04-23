"""
组件设计令牌使用指南

当在 tokens.py 中找不到相关数据时的处理策略
"""

from tiny_gui.theme import DesignTokens


# ==================== 策略1：使用现有令牌组合 ====================

class Strategy1Example:
    """
    策略1：组合或计算现有令牌
    
    适用场景：
    - 需要的值是现有令牌的简单组合
    - 不需要在全局复用
    """
    
    def __init__(self):
        # 示例1：使用最接近的现有令牌
        self.button_height = DesignTokens.size.HEIGHT_LARGE  # 40px
        
        # 示例2：基于基础令牌计算
        self.custom_padding = DesignTokens.spacing.SPACING_4 * 1.5  # 24px
        
        # 示例3：组合多个令牌
        self.card_shadow_offset = DesignTokens.shadow.SHADOW_MEDIUM['offset_y']


# ==================== 策略2：添加新令牌到系统 ====================

"""
策略2：在 tokens.py 中添加新的令牌

适用场景：
- 该值在多个组件中使用
- 需要主题化支持
- 符合设计规范

步骤：
1. 在对应的 Token 类中添加常量
2. 创建显式访问器属性
3. 在组件中使用

示例（在 tokens.py 中）：

class SizeTokens:
    # ... 现有代码 ...
    
    # 新增令牌
    CARD_MIN_HEIGHT = 120
    CARD_MAX_WIDTH = 800

class SizeAccessor:
    @property
    def CARD_MIN_HEIGHT(self) -> int: 
        return SizeTokens.CARD_MIN_HEIGHT
    @property
    def CARD_MAX_WIDTH(self) -> int: 
        return SizeTokens.CARD_MAX_WIDTH

# 在组件中使用：
min_height = DesignTokens.size.CARD_MIN_HEIGHT
"""


# ==================== 策略3：组件级别常量 ====================

class Strategy3Example:
    """
    策略3：在组件内部定义常量
    
    适用场景：
    - 该值只在这个组件中使用
    - 不符合全局设计规范
    - 临时性或实验性的值
    """
    
    # 组件私有常量
    _SPECIAL_BORDER_RADIUS = 7
    _UNIQUE_SPACING = 13
    
    def __init__(self):
        # 大部分样式使用 DesignTokens
        self.padding = DesignTokens.spacing.SPACING_4
        self.font_size = DesignTokens.typography.FONT_SIZE_BASE
        
        # 特殊情况使用组件常量
        self.special_radius = self._SPECIAL_BORDER_RADIUS


# ==================== 策略4：参数覆盖 + 后备值 ====================

class Strategy4Example:
    """
    策略4：允许参数覆盖，提供多级后备
    
    适用场景：
    - 需要高度灵活性
    - 支持自定义主题
    - 向后兼容
    """
    
    def __init__(
        self,
        # 允许用户自定义
        custom_height: int = None,
        custom_color: str = None,
    ):
        # 优先级：用户参数 > DesignTokens > 硬编码后备
        self.height = custom_height if custom_height is not None else (
            DesignTokens.size.HEIGHT_LARGE  # 40px
        )
        
        # 对于颜色，可能需要特殊处理
        self.accent_color = custom_color if custom_color is not None else (
            DesignTokens.colors.primary  # '#409EFF'
        )


# ==================== 完整示例：卡片组件 ====================

class CardComponent:
    """
    卡片组件 - 展示所有策略的综合应用
    """
    
    # 策略3：组件级别常量（特殊需求）
    _HEADER_DIVIDER_THICKNESS = 2
    
    def __init__(
        self,
        # 策略4：允许参数覆盖
        min_height: int = None,
        max_width: int = None,
        shadow_level: str = None,
    ):
        # 策略1：使用现有令牌
        self.padding = DesignTokens.spacing.SPACING_4
        self.border_radius = DesignTokens.border_radius.RADIUS_CARD
        self.title_font_size = DesignTokens.typography.FONT_SIZE_LG
        
        # 策略2：如果令牌不存在，考虑添加到系统
        # 这里假设我们已经在 SizeTokens 中添加了这些
        try:
            self.min_height = min_height if min_height is not None else (
                DesignTokens.size.CARD_MIN_HEIGHT  # 需要先添加到 tokens.py
            )
        except AttributeError:
            # 后备：使用策略1的组合
            self.min_height = min_height if min_height is not None else (
                DesignTokens.size.HEIGHT_LARGE * 3  # 120px
            )
        
        # 策略4：带后备值的参数覆盖
        self.max_width = max_width if max_width is not None else 800
        
        # 策略1：使用现有阴影令牌
        shadow_map = {
            'light': DesignTokens.shadow.SHADOW_LIGHT,
            'medium': DesignTokens.shadow.SHADOW_MEDIUM,
            'heavy': DesignTokens.shadow.SHADOW_HEAVY,
        }
        self.shadow = shadow_map.get(
            shadow_level or 'medium',
            DesignTokens.shadow.SHADOW_MEDIUM
        )
        
        # 策略3：组件特殊常量
        self.divider_thickness = self._HEADER_DIVIDER_THICKNESS
    
    def render(self):
        """渲染时使用所有设计令牌"""
        # 所有样式都来自 DesignTokens 或组件常量
        pass


# ==================== 决策流程图 ====================

"""
当需要使用设计值时：

1. 这个值是否在其他地方也会用到？
   ├─ 是 → 策略2：添加到 tokens.py
   └─ 否 ↓

2. 这个值是否符合 Element Plus 设计规范？
   ├─ 是 → 策略2：添加到 tokens.py
   └─ 否 ↓

3. 这个值是否是现有令牌的简单组合？
   ├─ 是 → 策略1：组合现有令牌
   └─ 否 ↓

4. 这个值是否只在这个组件中使用？
   ├─ 是 → 策略3：组件级别常量
   └─ 否 ↓

5. 是否需要支持用户自定义？
   ├─ 是 → 策略4：参数覆盖 + 后备值
   └─ 否 → 策略1 或 策略3
"""


# ==================== 最佳实践总结 ====================

"""
✅ DO（推荐做法）：

1. 优先使用 DesignTokens
   - 确保视觉一致性
   - 支持主题切换
   - 便于维护

2. 为常用值添加令牌
   - 在 tokens.py 中定义
   - 创建显式访问器
   - 添加文档注释

3. 提供参数覆盖能力
   - 默认使用令牌
   - 允许用户自定义
   - 保持灵活性

4. 组件常量加下划线前缀
   - _SPECIAL_VALUE
   - 表明是内部使用
   - 避免命名冲突


❌ DON'T（避免做法）：

1. 不要硬编码魔法数字
   ❌ self.padding = 15
   ✅ self.padding = DesignTokens.spacing.SPACING_4

2. 不要直接修改令牌类
   ❌ TypographyTokens.FONT_SIZE_BASE = 16
   ✅ 在组件中使用参数覆盖

3. 不要在组件中定义全局通用的值
   ❌ class Button: GLOBAL_PADDING = 10
   ✅ 添加到 SpacingTokens

4. 不要忽略设计规范
   ❌ 随意使用非标准值
   ✅ 遵循 Element Plus 规范或使用参数覆盖
"""


if __name__ == "__main__":
    print("组件设计令牌使用指南")
    print("=" * 60)
    print("\n查看文件中的注释了解详细策略和示例")
