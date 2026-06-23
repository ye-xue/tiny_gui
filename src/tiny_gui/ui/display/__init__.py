"""
展示组件模块
包含所有用于数据展示的UI组件（不包括表单组件和导航组件）
"""

from .button import Button
from .text import Text
from .divider import Divider
from .progress import Progress
from .image import Image
from .icon import Icon
from .svg import Svg
from .icons import *  # noqa: F401 F403
from .icons import __all__ as _icon_names
from .tag import Tag
from .badge import Badge
from .avatar import Avatar
from .card import Card
from .collapse import Collapse, CollapseItem
from .virtual_table import TableColumn
from .timeline import Timeline, TimelineItem
from .tree import Tree, TreeNode
from .carousel import Carousel
from .transition import FadeTransition, ScaleTransition, SlideTransition
from .animated_builder import AnimatedBuilder
from .compositing import Opacity, Transform, ClipRect
from .implicit_animations import (
    AnimatedOpacity,
    AnimatedPositioned,
    AnimatedScale,
    AnimatedContainer,
    AnimatedAlign,
    AnimatedPadding,
    AnimatedRotation,
)
from .virtual_table import VirtualTable

__all__ = [
    "Button",
    "Text",
    "Divider",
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
    "FadeTransition",
    "ScaleTransition",
    "SlideTransition",
    "AnimatedBuilder",
    "Opacity",
    "Transform",
    "ClipRect",
    "AnimatedOpacity",
    "AnimatedPositioned",
    "AnimatedScale",
    "AnimatedContainer",
    "AnimatedAlign",
    "AnimatedPadding",
    "AnimatedRotation",
    "VirtualTable",
] + list(_icon_names)
