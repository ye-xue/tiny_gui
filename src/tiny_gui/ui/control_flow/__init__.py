"""
控制流组件模块
提供响应式控制流组件，类似 Vue 的 v-if/v-for

设计统一采用 builder 模式（构造函数回调），等价于 Vue 的插槽语义：
- Show / Match / ForEach 通过 builder/render 回调构造子组件
  （对应 Vue 的默认插槽 / 作用域插槽）

包含：
- Show: 条件渲染组件（类似 v-if），builder 模式
- Match: 多分支条件渲染组件（类似 v-if/v-elif/v-else），builder 模式
- ForEach: 列表渲染组件（类似 v-for），builder 模式

注意：Visible / Disabled 已迁移至 tiny_gui.ui.effects 模块，
它们是"效果包装组件"（始终持有子组件，仅修改渲染/行为），
而非控制流（决定子组件是否创建/销毁）。
"""

from .for_each import ForEach
from .match import Match
from .show import Show

__all__ = [
    "Show",
    "Match",
    "ForEach",
]
