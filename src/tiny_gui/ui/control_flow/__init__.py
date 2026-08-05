"""
控制流组件模块
提供响应式控制流组件，类似 Vue 的 v-if/v-for

设计统一采用 builder 模式（构造函数回调），等价于 Vue 的插槽语义：
- Show / Match / ForEach 通过 builder/render 回调构造子组件
  （对应 Vue 的默认插槽 / 作用域插槽）
- Visible / Disabled 是包装组件，直接持有子组件实例以保留状态

包含：
- Show: 条件渲染组件（类似 v-if），builder 模式
- Match: 多分支条件渲染组件（类似 v-if/v-elif/v-else），builder 模式
- ForEach: 列表渲染组件（类似 v-for），render 回调
- Visible: 可见性控制组件（隐藏而非销毁），直接持有子组件
- Disabled: 禁用包装组件（灰色遮罩 + 禁止光标），直接持有子组件
"""

from .disabled import Disabled
from .for_each import ForEach
from .match import Match
from .show import Show
from .visible import Visible

__all__ = [
    "Show",
    "Match",
    "ForEach",
    "Visible",
    "Disabled",
]
