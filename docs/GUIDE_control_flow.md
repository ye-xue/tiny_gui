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

Tiny GUI 的控制流组件采用**直接实例化**的设计，而不是通过 `h()` 函数创建。

### 为什么不需要 h()？

```python
# ✅ 推荐：直接使用（不需要 h）
Show(_when=lambda: show_details(), children=[...])

# ⚠️ 也可以用 h，但不必要
h(Show, _when=lambda: show_details(), children=[...])
```

**原因：**

1. **内部管理响应式**：控制流组件通过 `create_effect` 自己订阅响应式状态
2. **参数不是响应式属性**：`_when`、`_each` 等是普通 callable，不会被 h 函数处理
3. **动态子组件管理**：组件自己负责添加/移除子组件，不依赖 h 的更新机制

---

## 🚀 快速开始

### 导入组件

```python
from tiny_gui.ui import Show, Switch, ForEach
from tiny_gui.core import create_signal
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
    each: Callable[[], List[Any]],           # 返回列表的函数
    render: Callable[[Any], Component],      # 渲染函数，将 item 转为组件
    key: Callable[[Any], Any] = None         # 可选，用于优化的 key 函数
)
```

### 示例

```python
from tiny_gui.ui import ForEach, Text, Button
from tiny_gui.core import create_signal

todos, set_todos = create_signal([
    {"id": 1, "text": "学习", "done": False},
    {"id": 2, "text": "编码", "done": True},
])

ForEach(
    each=lambda: todos(),
    key=lambda item: item['id'],
    render=lambda item: Text(
        text=f"{'✓' if item['done'] else '○'} {item['text']}"
    )
)
```

### 动态列表

```python
# 添加项目
set_todos(todos() + [{"id": 3, "text": "测试", "done": False}])

# 删除项目
set_todos([t for t in todos() if t['id'] != 2])

# ForEach 会自动更新 UI
```

---

## 💡 最佳实践

### 1. 直接使用，不用 h()

```python
# ✅ 推荐
Show(when=lambda: condition(), children=[...])

# ⚠️ 不必要
h(Show, when=lambda: condition(), children=[...])
```

### 2. 嵌套控制流

```python
# 可以嵌套使用
Show(
    when=lambda: show_list(),
    children=[
        ForEach(
            each=lambda: items(),
            render=lambda item: Text(text=item)
        )
    ]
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
    _each=lambda: filtered_items(),
    _render=lambda item: Text(text=item['name'])
)
```

### 4. 避免在 render 中执行副作用

```python
# ❌ 错误
ForEach(
    each=lambda: items(),
    render=lambda item: Text(text=process(item))  # 可能有副作用
)

# ✅ 正确
processed_items = create_computed(lambda: [
    process(item) for item in items()
])

ForEach(
    each=lambda: processed_items(),
    render=lambda item: Text(text=item)
)
```

### 5. 组件复用注意事项

控制流组件会深拷贝模板来创建子组件实例。如果子组件有复杂的状态，建议：

```python
# ✅ 推荐：在 render 函数中创建新实例
ForEach(
    each=lambda: items(),
    render=lambda item: MyComponent(data=item)  # 每次创建新实例
)

# ⚠️ 注意：不要复用同一个组件实例
shared_component = Text(text="共享")
ForEach(
    each=lambda: items(),
    render=lambda item: shared_component  # 所有项共享同一实例，可能有问题
)
```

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
Show(when=lambda: show_details(), children=[Text(text="详情")])
ForEach(each=lambda: items(), render=lambda item: Text(text=item))
```

---

## ⚠️ 常见问题

### Q: 为什么参数不用 `_` 前缀？

A: 因为控制流组件直接实例化使用，不需要 `h()` 包裹，所以不存在 "h 函数误判为响应式属性" 的问题。使用正常的参数名更优雅、更符合 Python 风格。

### Q: 可以混合使用 h() 和直接实例化吗？

A: 可以，但不推荐。建议统一使用直接实例化的方式。

```python
# 可以但不推荐
Column(
    children=[
        h(Text, text="标题"),
        Show(_when=lambda: cond(), children=[Text(text="详情")])
    ]
)
```

### Q: 性能如何？

A: 控制流组件使用 `create_effect` 进行细粒度更新，性能优于重建整个组件树。对于大型列表，未来可以添加虚拟滚动优化。

---

## 📚 总结

Tiny GUI 的控制流组件提供了声明式的条件渲染和列表渲染能力：

- **Show** - 条件渲染
- **Switch** - 多分支条件
- **ForEach** - 列表渲染

它们通过响应式系统自动追踪数据变化，无需手动调用 setState 或重建组件树。直接使用这些组件，享受简洁优雅的 API！
