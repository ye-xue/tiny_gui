"""
展示组件模块
包含所有用于数据展示的UI组件（不包括表单组件和导航组件）
"""

from .animated_builder import AnimatedBuilder
from .avatar import Avatar
from .badge import Badge
from .button import Button
from .card import Card
from .carousel import Carousel
from .collapse import Collapse, CollapseItem
from .compositing import ClipRect, Opacity, Transform
from .divider import Divider
from .icon import Icon
from .icons import *  # noqa: F401 F403
from .icons import __all__ as _icon_names
from .image import Image
from .implicit_animations import (
    AnimatedAlign,
    AnimatedContainer,
    AnimatedOpacity,
    AnimatedPadding,
    AnimatedPositioned,
    AnimatedRotation,
    AnimatedScale,
)
from .progress import Progress
from .svg import Svg
from .tag import Tag
from .text import Text
from .timeline import Timeline, TimelineItem
from .transition import FadeTransition, ScaleTransition, SlideTransition
from .tree import Tree, TreeNode
from .virtual_table import TableColumn, VirtualTable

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
