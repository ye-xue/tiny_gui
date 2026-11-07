"""
展示组件模块
包含所有用于数据展示的UI组件（不包括表单组件和导航组件）
"""

from . import icons as icons  # 暴露 tiny_gui.ui.display.icons；图标统一从该子模块导入
from .animated_props import AnimatedProps
from .avatar import Avatar
from .badge import Badge
from .button import Button
from .card import Card
from .carousel import Carousel
from .collapse import Collapse, CollapseItem
from .divider import Divider
from .empty import EmptyState
from .icon import Icon
from .image import Image
from .progress import Progress
from .svg import Svg
from .tag import Tag
from .text import Text
from .timeline import Timeline, TimelineItem
from .tree import Tree, TreeNode
from .virtual_table import TableColumn, VirtualTable

__all__ = [
    "Button",
    "Text",
    "Divider",
    "EmptyState",
    "Progress",
    "Image",
    "Icon",
    "Svg",
    "Tag",
    "Badge",
    "Avatar",
    "Card",
    "Collapse",
    "CollapseItem",
    "TableColumn",
    "Timeline",
    "TimelineItem",
    "Tree",
    "TreeNode",
    "Carousel",
    "AnimatedProps",
    "VirtualTable",
]
