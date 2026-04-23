# 响应式系统使用指南

## 📚 目录

- [快速开始](#快速开始)
- [Signal - 类型安全的响应式原语](#signal---类型安全的响应式原语)
- [Computed - 自动计算派生状态](#computed---自动计算派生状态)
- [Effect - 副作用管理](#effect---副作用管理)
- [StateManager - 集中管理状态](#statemanager---集中管理状态)
- [批量更新](#批量更新)
- [最佳实践](#最佳实践)
- [迁移指南](#迁移指南)

---

## 快速开始

### 安装（无需额外安装）

新的响应式系统已经集成到框架中，直接使用即可：

```python
from tiny_gui.core import Signal, Computed, effect, StateManager
```

### 基础示例

```python
from tiny_gui.core import Signal, Computed

# 创建响应式状态
count = Signal[int](0)
double_count = Computed(lambda: count.value * 2)

# 订阅变化
count.subscribe(lambda v: print(f"Count changed to: {v}"))

# 修改值，自动通知
count.value = 10  # 输出: Count changed to: 10
print(double_count.value)  # 输出: 20
```

---

## Signal - 类型安全的响应式原语

### 基本用法

```python
from tiny_gui.core import Signal

# ✅ 明确的类型提示
count = Signal[int](0)
name = Signal[str]("Alice")
items = Signal[list]([])

# 访问值
print(count.value)  # IDE知道这是int类型

# 修改值
count.value = 10
```

### 订阅和取消订阅

```python
# 订阅变化
unsubscribe = count.subscribe(lambda v: print(f"New value: {v}"))

# 修改值会触发回调
count.value = 5  # 输出: New value: 5

# 随时取消订阅
unsubscribe()
count.value = 10  # 不会再触发回调
```

### 在组件中使用

```python
from tiny_gui.ui import Component

class CounterComponent(Component):
    def __init__(self):
        super().__init__()
        self.count = Signal[int](0)
        
        # 订阅信号变化，自动标记布局为脏
        self.subscribe_reactive(self.count, lambda v: self.update_display())
    
    def update_display(self):
        print(f"Count updated: {self.count.value}")
        self.mark_layout_dirty()
        self._trigger_repaint()
```

---

## Computed - 自动计算派生状态

### 基本用法

```python
from tiny_gui.core import Signal, Computed

# 基础信号
first_name = Signal[str]("John")
last_name = Signal[str]("Doe")

# 计算属性 - 自动追踪依赖
full_name = Computed(lambda: f"{first_name.value} {last_name.value}")

print(full_name.value)  # "John Doe"

# 修改依赖，自动重新计算
first_name.value = "Jane"
print(full_name.value)  # "Jane Doe"（自动更新）
```

### 链式依赖

```python
count = Signal[int](1)
double = Computed(lambda: count.value * 2)
quadruple = Computed(lambda: double.value * 2)

print(quadruple.value)  # 4

count.value = 3
print(double.value)     # 6（自动更新）
print(quadruple.value)  # 12（自动更新）
```

### 性能优化

Computed具有**懒加载**和**缓存**特性：

```python
expensive_computation = Computed(lambda: heavy_calculation())

# 只在首次访问或依赖变化时计算
print(expensive_computation.value)  # 执行计算
print(expensive_computation.value)  # 使用缓存，不重复计算
```

---

## Effect - 副作用管理

### 基本用法

```python
from tiny_gui.core import Signal, effect

count = Signal[int](0)

# 当count变化时自动执行
cleanup = effect(lambda: print(f"Count is now: {count.value}"))
# 立即执行一次，输出: Count is now: 0

count.value = 1  # 输出: Count is now: 1
count.value = 2  # 输出: Count is now: 2

# 停止监听
cleanup()
count.value = 3  # 不再输出
```

### 实际应用场景

```python
# 场景1: 日志记录
user_name = Signal[str]("Guest")
effect(lambda: log_to_file(f"User changed to: {user_name.value}"))

# 场景2: 同步到本地存储
settings = Signal[dict]({})
effect(lambda: save_to_localstorage(settings.value))

# 场景3: API调用
search_query = Signal[str]("")
effect(lambda: fetch_results(search_query.value) if search_query.value else None)
```

---

## StateManager - 集中管理状态

### 定义状态管理器

```python
from tiny_gui.core import Signal, Computed, StateManager

class CounterState(StateManager):
    def __init__(self):
        super().__init__()
        self.count = Signal[int](0)
        self.name = Signal[str]("Counter")
        
        # 计算属性
        self.double_count = Computed(lambda: self.count.value * 2)
        self.is_even = Computed(lambda: self.count.value % 2 == 0)
```

### 使用状态管理器

```python
# 创建实例
state = CounterState()

# 访问状态
print(state.count.value)        # 0
print(state.double_count.value) # 0
print(state.is_even.value)      # True

# 修改状态
state.count.value = 5
print(state.double_count.value) # 10（自动更新）
print(state.is_even.value)      # False（自动更新）
```

### 多个状态管理器

```python
class UserState(StateManager):
    def __init__(self):
        super().__init__()
        self.name = Signal[str]("")
        self.email = Signal[str]("")
        self.is_logged_in = Signal[bool](False)

class AppState(StateManager):
    def __init__(self):
        super().__init__()
        self.user = UserState()
        self.theme = Signal[str]("light")
        self.language = Signal[str]("zh-CN")

app = AppState()
app.user.name.value = "Alice"
app.theme.value = "dark"
```

---

## 批量更新

### 问题场景

```python
# ❌ 糟糕：每次修改都触发重绘
state.count.value = 10   # 触发重绘
state.name.value = "A"   # 又触发重绘
state.color.value = "red" # 再触发重绘
# 结果：同一帧内触发3次重绘！
```

### 解决方案

```python
# ✅ 优秀：批量更新，只触发一次重绘
with state.batch():
    state.count.value = 10
    state.name.value = "A"
    state.color.value = "red"
# 退出上下文时统一通知，只触发一次重绘
```

### 实际应用

```python
class FormState(StateManager):
    def __init__(self):
        super().__init__()
        self.username = Signal[str]("")
        self.email = Signal[str]("")
        self.password = Signal[str]("")

form = FormState()

# 重置表单
def reset_form():
    with form.batch():
        form.username.value = ""
        form.email.value = ""
        form.password.value = ""
    # 只触发一次UI更新
```

---

## 最佳实践

### 1. 何时使用Signal？

✅ **应该使用Signal：**
- 需要响应式更新的独立状态
- 需要在多个组件间共享的状态
- 需要追踪变化的状态

❌ **不应该使用Signal：**
- 不会变化的常量
- 只在局部使用的临时变量
- 不需要响应式的配置项

### 2. 何时使用Computed？

✅ **应该使用Computed：**
- 基于其他信号计算的派生状态
- 计算成本较高的值（有缓存）
- 需要自动同步的关联数据

❌ **不应该使用Computed：**
- 简单的属性访问（直接用Signal）
- 有副作用的操作（用effect）

### 3. 何时使用Effect？

✅ **应该使用Effect：**
- 需要同步到外部系统（API、localStorage）
- 需要记录日志或埋点
- 需要触发非UI的副作用

❌ **不应该使用Effect：**
- 只是更新UI（用Computed + 订阅）
- 纯计算逻辑（用Computed）

### 4. 命名规范

```python
# ✅ 好的命名
user_name = Signal[str]("")
is_loading = Signal[bool](False)
user_list = Signal[list]([])

full_name = Computed(lambda: f"{first_name.value} {last_name.value}")
is_valid = Computed(lambda: len(user_name.value) > 0)

# ❌ 不好的命名
data = Signal("")  # 不明确
flag = Signal(False)  # 不明确
result = Computed(...)  # 不明确
```

### 5. 避免常见陷阱

```python
# ❌ 陷阱1: 在Computed中产生副作用
bad_computed = Computed(lambda: api_call())  # 不要这样做！

# ✅ 正确: 用Effect处理副作用
good_signal = Signal[str]("")
effect(lambda: api_call(good_signal.value))

# ❌ 陷阱2: 忘记取消订阅导致内存泄漏
component.subscribe_reactive(signal, callback)
# 需要在组件销毁时清理

# ✅ 正确: 让Component.cleanup()自动处理
def cleanup(self):
    super().cleanup()  # 自动取消所有订阅
```

---

## 迁移指南

### 从ReactiveValue迁移到Signal

#### 旧代码

```python
from tiny_gui.core.reactive import ReactiveValue

count = ReactiveValue(0)  # Any类型

def on_change(v):
    print(v)

count.subscribe(on_change)
# 需要手动取消订阅
count.unsubscribe(on_change)
```

#### 新代码

```python
from tiny_gui.core import Signal

count = Signal[int](0)  # ✅ 明确的类型

unsubscribe = count.subscribe(lambda v: print(v))
# ✅ 返回取消订阅函数
unsubscribe()
```

### 迁移步骤

1. **替换导入**
   ```python
   # 旧
   from tiny_gui.core.reactive import ReactiveValue
   
   # 新
   from tiny_gui.core import Signal
   ```

2. **添加类型注解**
   ```python
   # 旧
   count = ReactiveValue(0)
   
   # 新
   count = Signal[int](0)
   ```

3. **利用返回值**
   ```python
   # 旧
   count.subscribe(callback)
   count.unsubscribe(callback)  # 需要保存callback引用
   
   # 新
   unsubscribe = count.subscribe(callback)
   unsubscribe()  # 更简洁
   ```

4. **引入Computed**
   ```python
   # 旧
   count = ReactiveValue(0)
   double = ReactiveValue(0)
   
   def sync_double(v):
       double.value = v * 2
   
   count.subscribe(sync_double)
   
   # 新
   count = Signal[int](0)
   double = Computed(lambda: count.value * 2)  # 自动同步
   ```

### 向后兼容

旧的`ReactiveValue`仍然可用，它是`Signal`的别名：

```python
from tiny_gui.core import ReactiveValue, Signal

# 两者完全等价
old_style = ReactiveValue(0)
new_style = Signal[int](0)

# 可以混合使用
```

---

## 完整示例

### 待办事项应用

```python
from tiny_gui.core import Signal, Computed, StateManager, effect
from tiny_gui.ui import Window, Column, Row, Button, Text

class TodoItem:
    def __init__(self, text: str):
        self.text = text
        self.completed = Signal[bool](False)

class TodoState(StateManager):
    def __init__(self):
        super().__init__()
        self.todos = Signal[list]([])
        self.filter = Signal[str]("all")  # all, active, completed
        
        # 计算属性
        self.active_count = Computed(
            lambda: sum(1 for t in self.todos.value if not t.completed.value)
        )
        
        self.filtered_todos = Computed(lambda: self._get_filtered())
    
    def _get_filtered(self):
        if self.filter.value == "active":
            return [t for t in self.todos.value if not t.completed.value]
        elif self.filter.value == "completed":
            return [t for t in self.todos.value if t.completed.value]
        return self.todos.value
    
    def add_todo(self, text: str):
        new_todo = TodoItem(text)
        with self.batch():
            self.todos.value = self.todos.value + [new_todo]
    
    def toggle_todo(self, todo: TodoItem):
        todo.completed.value = not todo.completed.value

# 创建状态
todo_state = TodoState()

# 添加一些待办
todo_state.add_todo("学习响应式系统")
todo_state.add_todo("编写文档")
todo_state.add_todo("测试功能")

# 监听变化
effect(lambda: print(f"Active todos: {todo_state.active_count.value}"))

print(f"Total: {len(todo_state.todos.value)}")
print(f"Active: {todo_state.active_count.value}")
print(f"Filtered: {len(todo_state.filtered_todos.value)}")
```

---

## 常见问题

### Q: Signal和ReactiveValue有什么区别？

A: `Signal`是`ReactiveValue`的增强版，主要改进：
- 更好的类型提示（泛型支持）
- 返回取消订阅函数
- 与Computed/Effect集成更好
- 支持依赖追踪

但两者完全兼容，`ReactiveValue = Signal`。

### Q: Computed什么时候重新计算？

A: Computed采用**懒加载**策略：
1. 首次访问时计算
2. 依赖的信号/Computed变化时标记为脏
3. 下次访问时如果为脏则重新计算

这样可以避免不必要的计算。

### Q: 如何调试响应式系统？

A: 可以使用以下方法：

```python
# 1. 打印Signal的值
count = Signal[int](0)
count.subscribe(lambda v: print(f"[DEBUG] count = {v}"))

# 2. 检查Computed是否被标记为脏
computed = Computed(lambda: count.value * 2)
print(computed._dirty)  # True/False

# 3. 查看依赖关系
print(computed._dependencies)  # 依赖哪些Signal
print(computed._dependents)    # 哪些Computed依赖它
```

### Q: 性能如何？

A: 新的响应式系统经过优化：
- Computed有缓存，避免重复计算
- 依赖追踪精确，只更新必要的部分
- 批量更新减少重绘次数

对于大多数应用，性能完全足够。如果遇到性能问题，可以考虑：
1. 使用批量更新
2. 避免在Computed中执行昂贵操作
3. 合理拆分状态管理器

---

## 总结

新的响应式系统提供了：

✅ **类型安全** - Signal泛型支持  
✅ **自动计算** - Computed派生状态  
✅ **副作用管理** - Effect自动追踪  
✅ **集中管理** - StateManager组织状态  
✅ **性能优化** - 批量更新 + 依赖追踪  
✅ **向后兼容** - 无缝迁移  

开始使用吧！🚀
