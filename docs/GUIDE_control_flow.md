# Tiny GUI 控制流组件使用指南

## 📋 目录

- [设计理念](#设计理念)
- [快速开始](#快速开始)
- [Show 组件](#show-组件)
- [Switch 组件](#switch-组件)
- [ForEach 组件](#foreach-组件)
- [最佳实践](#最佳实践)

---

## 🎯 设计理念

Tiny GUI 的控制流组件采用**直接实例化**的设计。

### 使用方式

```python
# ✅ 推荐：直接实例化
Show(when=show_flag, builder=lambda: Text(text="内容"))
```

**原因：**

1. **内部管理响应式**：控制流组件通过 `_wrap_property_setter` 自动绑定 Signal/Computed/ReactiveList
2. **参数直接接受响应式值**：`when`、`each` 直接传 Signal getter 或 `create_reactive_list` 返回值，组件属性走基类自动绑定管道
3. **动态子组件管理**：组件自己负责添加/移除子组件，不依赖外部更新机制

---

## 🚀 快速开始

### 导入组件

```python
from tiny_gui.ui import Show, ForEach
from tiny_gui.core import create_signal, create_reactive_list
```

### 基本用法

```python
show_details, set_show = create_signal(False)

window = Window(
    title="示例",
    width=400,
    height=300,
    children=[
        Column(
            children=[
                # 直接使用控制流组件
                Show(
                    _when=lambda: show_details(),
                    children=[Text(text="详情")]
                ),
                
                Button(
                    text="切换",
                    on_click=lambda: set_show(not show_details())
                )
            ]
        )
    ]
)
```

---

## 🎭 Show 组件

条件渲染组件，类似 Vue 的 `v-if`。

### API

```python
Show(
    when: Callable[[], bool],  # 条件函数
    children: List[Component]   # 条件为 true 时显示的子组件
)
```

### 示例

```python
from tiny_gui.ui import Show, Text, Button
from tiny_gui.core import create_signal

is_logged_in, set_login = create_signal(False)

# 条件显示
Show(
    when=lambda: is_logged_in(),
    children=[
        Text(text="欢迎回来！"),
        Button(text="退出", on_click=lambda: set_login(False))
    ]
)
```

### 与 Python 原生 if 对比

```python
# ❌ 不推荐：不会自动更新
*[Text(text="详情")] if show_details() else []

# ✅ 推荐：自动响应式更新
Show(
    when=lambda: show_details(),
    children=[Text(text="详情")]
)
```

---

## 🔄 Switch 组件

多分支条件渲染，类似 Vue 的 `v-if/v-elif/v-else`。

### API

```python
Switch(
    cases: List[Tuple[Callable[[], bool], List[Component]]]
)
```

每个 case 是一个元组：`(condition_callable, children_list)`
- `condition_callable` 返回 bool，为 None 表示 else 分支
- `children_list` 是该分支的子组件列表

### 示例

```python
from tiny_gui.ui import Switch, Text
from tiny_gui.core import create_signal

status, set_status = create_signal("loading")

Switch(
    cases=[
        (lambda: status() == "loading", [
            Text(text="加载中...")
        ]),
        (lambda: status() == "success", [
            Text(text="加载成功")
        ]),
        (lambda: status() == "error", [
            Text(text="加载失败")
        ]),
        (None, [  # else 分支
            Text(text="未知状态")
        ])
    ]
)
```

---

## 📋 ForEach 组件

列表渲染组件，类似 Vue 的 `v-for`。

### API

```python
ForEach(
    each: List | Signal | ReactiveList,      # 列表数据源
    builder: Callable[[Any, int], Component], # 渲染函数：item → 组件（可选第二参数 index）
    key: Callable[[Any], Any] = None,          # 可选，key 生成函数，用于复用优化
)
```

### 数据源

`each` 支持三种数据源：

| 数据源 | 说明 |
|:---|:---|
| 普通列表 | `each=["A", "B"]`，静态渲染 |
| Signal/Computed getter | `each=items`（`create_signal` 返回的 getter），需手动构造新列表触发更新 |
| **ReactiveList（推荐）** | `each=todos`（`create_reactive_list` 返回值），命令式增删改自动触发更新 |

### 示例

```python
from tiny_gui.ui import ForEach, Text, Button
from tiny_gui.core import create_reactive_list

todos = create_reactive_list([
    {"id": 1, "text": "学习", "done": False},
    {"id": 2, "text": "编码", "done": True},
])

ForEach(
    each=todos,  # 直接绑定响应式列表
    key=lambda item: item['id'],
    builder=lambda item, index: Text(
        text=f"{index + 1}. {'✓' if item['done'] else '○'} {item['text']}"
    )
)
```

### 动态更新（命令式 API，与 Python list 一致）

```python
# 追加
todos.append({"id": 3, "text": "测试", "done": False})

# 移除
todos.remove(todo)

# 单项更新（下标赋值）
todos[todos.index(todo)] = {**todo, "done": True}

# 其他 list 方法同样可用：insert / pop / clear / extend / sort / reverse
# ForEach 会自动更新 UI
```

> 若使用 Signal 数据源，则需不可变更新（构造新列表后 `set_items(...)`）。

### 空状态占位（使用 Show 组件）

ForEach 只负责列表渲染，空列表占位推荐用 Show 组件控制：

```python
from tiny_gui.ui import Show
from tiny_gui.core import create_computed

is_empty = create_computed(lambda: len(todos) == 0)

Column(
    children=[
        ForEach(
            each=todos,
            builder=lambda item: Text(text=item['text']),
        ),
        Show(
            when=is_empty,
            builder=lambda: Text(text="暂无数据", type="info"),
        ),
    ]
)
```

列表为空时 Show 显示占位组件，非空时自动隐藏。

### key 与复用

`key` 函数帮助 ForEach 识别列表项（类似 Vue 的 `:key`）：

- key 相同、item 引用未变且 index 未变 → 复用子组件，保留状态
- key 相同但 item 是新对象（数据已更新）→ 重新调用 builder 替换该项
- builder 使用 index 且列表移动导致 index 变化 → 重建该项，保证序号正确
- key 新增/移除 → 创建/卸载子组件

---

## 💡 最佳实践

### 1. 直接实例化控制流组件

```python
# ✅ 推荐：直接实例化
Show(when=show_flag, builder=lambda: Text(text="内容"))
ForEach(each=todos, builder=lambda item: Text(text=item))
```

### 2. 嵌套控制流

```python
# 可以嵌套使用
Show(
    when=show_flag,
    builder=lambda: ForEach(
        each=todos,
        builder=lambda item: Text(text=item)
    )
)
```

### 3. 配合 create_computed 使用

```python
from tiny_gui.core import create_computed

# 计算过滤后的列表
filtered_items = create_computed(lambda: [
    item for item in items() if item['visible']
])

ForEach(
    each=filtered_items,
    builder=lambda item: Text(text=item['name'])
)
```

### 4. 避免在 builder 中执行副作用

```python
# ❌ 错误
ForEach(
    each=items,
    builder=lambda item: Text(text=process(item))  # 可能有副作用
)

# ✅ 正确
processed_items = create_computed(lambda: [
    process(item) for item in items()
])

ForEach(
    each=processed_items,
    builder=lambda item: Text(text=item)
)
```

### 5. 组件复用注意事项

ForEach 根据 `key` + 引用相等性决定复用或重建子组件。列表项更新时：

```python
# ✅ 推荐：更新 item 时返回新对象（不可变更新），ForEach 自动重渲染该项
todos[todos.index(todo)] = {**todo, "done": True}

# ⚠️ 注意：不要复用同一个组件实例
shared_component = Text(text="共享")
ForEach(
    each=items,
    builder=lambda item: shared_component  # 所有项共享同一实例，可能有问题
)
```

### 6. 使用 index 时的注意事项

```python
# ✅ 显示序号、交替背景色等场景
ForEach(
    each=items,
    builder=lambda item, index: Text(text=f"{index + 1}. {item}")
)
```

注意：`on_click` 等闭包中若捕获 `index`，删除中间项后索引会漂移。推荐用 item 引用定位（如 `lambda: todos.remove(item)`），或通过 `key` 函数保持稳定。ForEach 会在列表移动时自动重建依赖 index 的项，保证序号渲染正确。

---

## 🔍 与其他方式对比

### vs Python 原生控制流

```python
# Python 原生（静态，不会自动更新）
children = [
    Text(text="详情") if show_details() else None
]

# Show 组件（动态，自动更新）
Show(
    when=lambda: show_details(),
    children=[Text(text="详情")]
)
```

### vs Flutter

```dart
// Flutter
if (showDetails) Text('详情')
for (var item in items) Text(item)
```

```python
# Tiny GUI
Show(when=show_flag, builder=lambda: Text(text="详情"))
ForEach(each=todos, builder=lambda item: Text(text=item))
```

---

## ⚠️ 常见问题

### Q: 为什么 `render` 参数改名成了 `builder`？

A: 组件的 `render(context)` 是框架渲染方法（绘制入口），旧参数名 `render` 与其同名冲突，导致该 property 失效（运行时修改不生效）。`builder` 与 Show/Match 组件统一，语义为"构造子组件"（Flutter `ListView.builder` 风格）。

### Q: 性能如何？

A: 控制流组件基于响应式系统细粒度更新，ForEach 通过 key + 引用相等性复用子组件，仅重建变化项，性能优于重建整个组件树。对于大型列表，未来可以添加虚拟滚动优化。

---

## 📚 总结

Tiny GUI 的控制流组件提供了声明式的条件渲染和列表渲染能力：

- **Show** - 条件渲染
- **Match** - 多分支条件
- **ForEach** - 列表渲染（配合 `create_reactive_list` 命令式增删改）

它们通过响应式系统自动追踪数据变化，无需手动调用 setState 或重建组件树。直接使用这些组件，享受简洁优雅的 API！
