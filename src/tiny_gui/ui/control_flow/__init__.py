"""
控制流组件模块
提供响应式控制流组件，类似 Vue 的 v-if/v-for

设计统一采用 builder 模式（构造函数回调），等价于 Vue 的插槽语义：
- Show / Switch / For / Index / Dynamic / Suspense / ErrorBoundary 通过 builder
  回调构造子组件（对应 Vue 的默认插槽 / 作用域插槽）
- Portal 把子树挂载到浮层栈（脱离正常布局树）

包含：
- Show: 条件渲染组件（类似 v-if），builder 模式
- Switch: 多分支条件渲染组件（类似 v-if/v-elif/v-else），配合 Match 描述符
- Match: Switch 的分支描述符（数据类，非组件）
- For: 列表渲染组件（类似 v-for，keyed 复用），builder 模式
- Index: 按索引复用的列表渲染组件（Solid Index 语义）
- Dynamic: 类型响应式切换组件（Component 类/工厂切换重建）
- Portal: 浮层挂载组件（渲染进窗口内容栈 ContentStack 的浮层区）
- Suspense: 异步数据边界（pending resource → fallback）
- ErrorBoundary: 错误边界（子树异常 → fallback，支持 reset 恢复）
- Provider: 上下文提供组件（create_context / use_context 的注入点）

注意：Visible / Disabled 已迁移至 tiny_gui.ui.effects 模块，
它们是"效果包装组件"（始终持有子组件，仅修改渲染/行为），
而非控制流（决定子组件是否创建/销毁）。
"""

from .dynamic import Dynamic
from .error_boundary import ErrorBoundary
from .for_each import For
from .index import Index
from .match import Match
from .portal import Portal
from .provider import Provider
from .show import Show
from .suspense import Suspense
from .switch import Switch

__all__ = [
    "Show",
    "Switch",
    "Match",
    "For",
    "Index",
    "Dynamic",
    "Portal",
    "Suspense",
    "ErrorBoundary",
    "Provider",
]
