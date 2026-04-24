"""
鼠标光标类型定义
"""
from enum import Enum


class CursorType(Enum):
    """鼠标光标类型枚举
    
    用于在组件中设置不同的鼠标光标形状，提升用户体验。
    """
    
    # 基本光标
    ARROW = "arrow"           # 箭头（默认）
    IBEAM = "ibeam"           # 文本输入（I型光标）
    HAND = "hand"             # 手型（链接/按钮）
    WAIT = "wait"             # 等待（沙漏/转圈）
    CROSS = "cross"           # 十字光标
    NO = "no"                 # 禁止（圆圈斜杠）
    
    # 调整大小光标
    SIZE_NS = "size_ns"       # 南北调整大小（垂直）
    SIZE_WE = "size_we"       # 东西调整大小（水平）
    SIZE_NWSE = "size_nwse"   # 西北-东南调整大小（对角线）
    SIZE_NESW = "size_nesw"   # 东北-西南调整大小（对角线）
    
    # 移动光标
    MOVE = "move"             # 移动（四向箭头）
    
    def __str__(self):
        return self.value
