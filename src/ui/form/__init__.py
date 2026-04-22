"""
表单组件模块
包含所有用于数据输入的表单组件
"""

from .input import Input, TextField  # TextField是Input的别名，用于向后兼容
from .checkbox import Checkbox
from .radio import Radio
from .slider import Slider
from .switch import Switch

__all__ = [
    'Input',
    'TextField',  # 向后兼容
    'Checkbox',
    'Radio',
    'Slider',
    'Switch',
]
