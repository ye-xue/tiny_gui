# 响应式系统使用指南

## 📚 目录

- [快速开始](#快速开始)
- [create_signal - SolidJS 风格的响应式原语](#create_signal---solidjs-风格的响应式原语)
- [create_computed - 自动计算派生状态](#create_computed---自动计算派生状态)
- [create_effect - 副作用管理](#create_effect---副作用管理)
- [最佳实践](#最佳实践)
- [迁移指南](#迁移指南)

---

## 快速开始

### 安装（无需额外安装）

新的响应式系统已经集成到框架中，直接使用即可：

```python
from tiny_gui.core import create_signal, create_computed, create_effect
```

### 基础示例

```python
from tiny_gui.core import create_signal, create_computed

# 创建响应式状态
count, set_count = create_signal(0)
double_count = create_computed(lambda: count() * 2)

# 修改值，自动通知
set_count(10)
print(count())  # 输出: 10
print(double_count())  # 输出: 20
```

---

## create_signal - SolidJS 风格的响应式原语

### 基本用法

```python
from tiny_gui.core import create_signal

# ✅ 创建信号，返回 (getter, setter) 元组
count, set_count = create_signal(0)
name, set_name = create_signal("Alice")
items, set_items = create_signal([])

# 访问值（通过函数调用）
print(count())  # IDE 知道这是 int 类型

# 修改值
set_count(10)

# 使用 updater 函数
set_count(lambda c: c + 1)
```

### 在组件中使用

```python
from tiny_gui.ui import Component
from tiny_gui.core import create_signal, create_effect

class CounterComponent(Component):
    def __init__(self):
        super().__init__()
        self.count, self.set_count = create_signal(0)
        
        # 订阅信号变化，自动标记布局为脏
        self._effect_cleanup = create_effect(lambda: self.update_display())
    
    def update_display(self):
        print(f"Count updated: {self.count()}")
        self.mark_layout_dirty()
        self._trigger_repaint()
    
    def cleanup(self):
        # 清理由 create_effect 创建的副作用
        if hasattr(self, '_effect_cleanup'):
            self._effect_cleanup()
        super().cleanup()
```

---

## create_computed - 自动计算派生状态

### 基本用法

```python
from tiny_gui.core import create_signal, create_computed

# 基础信号
first_name, set_first_name = create_signal("John")
last_name, set_last_name = create_signal("Doe")

# 计算属性 - 自动追踪依赖
full_name = create_computed(lambda: f"{first_name()} {last_name()}")

print(full_name())  # "John Doe"

# 修改依赖，自动重新计算
set_first_name("Jane")
print(full_name())  # "Jane Doe"（自动更新）
```

### 链式依赖

```python
count, set_count = create_signal(1)
double = create_computed(lambda: count() * 2)
quadruple = create_computed(lambda: double() * 2)

print(quadruple())  # 4

set_count(3)
print(double())     # 6（自动更新）
print(quadruple())  # 12（自动更新）
```

### 性能优化

create_computed 具有**懒加载**和**缓存**特性：

```python
expensive_computation = create_computed(lambda: heavy_calculation())

# 只在首次访问或依赖变化时计算
print(expensive_computation())  # 执行计算
print(expensive_computation())  # 使用缓存，不重复计算
```

---

## create_effect - 副作用管理

### 基本用法

```python
from tiny_gui.core import create_signal, create_effect

count, set_count = create_signal(0)

# 当 count 变化时自动执行
cleanup = create_effect(lambda: print(f"Count is now: {count()}"))
# 立即执行一次，输出: Count is now: 0

set_count(1)  # 输出: Count is now: 1
set_count(2)  # 输出: Count is now: 2

# 停止监听
cleanup()
set_count(3)  # 不再输出
```

### 实际应用场景

```python
# 场景1: 日志记录
user_name, set_user_name = create_signal("Guest")
create_effect(lambda: log_to_file(f"User changed to: {user_name()}"))

# 场景2: 同步到本地存储
settings, set_settings = create_signal({})
create_effect(lambda: save_to_localstorage(settings()))

# 场景3: API调用
search_query, set_search_query = create_signal("")
create_effect(lambda: fetch_results(search_query()) if search_query() else None)
```

---

## 最佳实践

### 1. 何时使用 create_signal？

✅ **应该使用 create_signal：**
- 需要响应式更新的独立状态
- 需要在多个组件间共享的状态
- 需要追踪变化的状态

❌ **不应该使用 create_signal：**
- 不会变化的常量
- 只在局部使用的临时变量
- 不需要响应式的配置项

### 2. 何时使用 create_computed？

✅ **应该使用 create_computed：**
- 基于其他信号计算的派生状态
- 计算成本较高的值（有缓存）
- 需要自动同步的关联数据

❌ **不应该使用 create_computed：**
- 简单的属性访问（直接用 signal）
- 有副作用的操作（用 create_effect）

### 3. 何时使用 create_effect？

✅ **应该使用 create_effect：**
- 需要同步到外部系统（API、localStorage）
- 需要记录日志或埋点
- 需要触发非UI的副作用

❌ **不应该使用 create_effect：**
- 只是更新UI（用 computed + 订阅）
- 纯计算逻辑（用 computed）

### 4. 命名规范

```python
# ✅ 好的命名
user_name, set_user_name = create_signal("")
is_loading, set_loading = create_signal(False)
user_list, set_user_list = create_signal([])

full_name = create_computed(lambda: f"{first_name()} {last_name()}")
is_valid = create_computed(lambda: len(user_name()) > 0)

# ❌ 不好的命名
data, set_data = create_signal("")  # 不明确
flag, set_flag = create_signal(False)  # 不明确
result = create_computed(...)  # 不明确
```

### 5. 避免常见陷阱

```python
# ❌ 陷阱1: 在 computed 中产生副作用
bad_computed = create_computed(lambda: api_call())  # 不要这样做！

# ✅ 正确: 用 effect 处理副作用
good_signal, set_good_signal = create_signal("")
create_effect(lambda: api_call(good_signal()))

# ❌ 陷阱2: 忘记清理 effect 导致内存泄漏
create_effect(lambda: do_something())
# 需要在组件销毁时清理

# ✅ 正确: 保存清理函数并在 cleanup 中调用
self._effect_cleanup = create_effect(lambda: do_something())

def cleanup(self):
    if hasattr(self, '_effect_cleanup'):
        self._effect_cleanup()
    super().cleanup()
```

---

## 迁移指南

### 从旧 Signal 类迁移到 create_signal

#### 旧代码

```python
from tiny_gui.core import Signal

count = Signal[int](0)  # Any类型

def on_change(v):
    print(v)

unsubscribe = count.subscribe(on_change)
# 需要手动取消订阅
unsubscribe()
```

#### 新代码

```python
from tiny_gui.core import create_signal

count, set_count = create_signal(0)  # ✅ 函数式 API

# 使用 create_effect 替代 subscribe
cleanup = create_effect(lambda: print(count()))
# ✅ 返回清理函数
cleanup()
```

### 迁移步骤

1. **替换导入**
   ```python
   # 旧
   from tiny_gui.core import Signal
   
   # 新
   from tiny_gui.core import create_signal, create_computed, create_effect
   ```

2. **改用函数式 API**
   ```python
   # 旧
   count = Signal[int](0)
   count.value = 10
   print(count.value)
   
   # 新
   count, set_count = create_signal(0)
   set_count(10)
   print(count())
   ```

3. **利用返回值**
   ```python
   # 旧
   unsubscribe = count.subscribe(callback)
   unsubscribe()
   
   # 新
   cleanup = create_effect(lambda: callback(count()))
   cleanup()
   ```

4. **引入 create_computed**
   ```python
   # 旧
   count = Signal[int](0)
   double = Signal[int](0)
   
   def sync_double(v):
       double.value = v * 2
   
   count.subscribe(sync_double)
   
   # 新
   count, set_count = create_signal(0)
   double = create_computed(lambda: count() * 2)  # 自动同步
   ```

### 向后兼容

旧的 `Signal` 类已不再推荐使用，请使用新的 `create_signal` API。

---

## 响应式列表

列表型数据推荐使用 `create_reactive_list`：命令式增删改（接口与 Python list 一致），自动触发 UI 更新，无需手动构造新列表。

```python
from tiny_gui.core import create_reactive_list
from tiny_gui.ui import ForEach, Text

todos = create_reactive_list([{"id": 1, "text": "学习", "done": False}])

# ✅ 命令式增删改，自动触发 ForEach 更新
todos.append({"id": 2, "text": "编码", "done": False})
todos.remove(todo)
todos[todos.index(todo)] = {**todo, "done": True}   # 单项更新
todos.clear()

# ✅ 可调用（返回当前列表快照），读取接口在 Computed/Effect 中自动追踪依赖
active_count = create_computed(lambda: sum(1 for t in todos if t["done"]))
print(len(todos), todos[0])

# ✅ 直接绑定 ForEach
ForEach(each=todos, builder=lambda item: Text(text=item["text"]))
```

> 对比 `create_signal`：`set_todos(todos() + [new_todo])`（构造新列表）vs `todos.append(new_todo)`（命令式）。二者底层一致（都是替换为新列表对象），ReactiveList 只是把"构造新列表"封装进方法内部。

---

## 完整示例

### 待办事项应用

```python
from tiny_gui.core import create_signal, create_computed, create_effect
from tiny_gui.ui import Window, Column, Row, Button, Text

class TodoItem:
    def __init__(self, text: str):
        self.text = text
        self.completed, self.set_completed = create_signal(False)

# 创建状态
todos, set_todos = create_signal([])
filter_type, set_filter_type = create_signal("all")  # all, active, completed

# 计算属性
active_count = create_computed(
    lambda: sum(1 for t in todos() if not t.completed())
)

filtered_todos = create_computed(lambda: _get_filtered())

def _get_filtered():
    if filter_type() == "active":
        return [t for t in todos() if not t.completed()]
    elif filter_type() == "completed":
        return [t for t in todos() if t.completed()]
    return todos()

def add_todo(text: str):
    new_todo = TodoItem(text)
    set_todos(todos() + [new_todo])

def toggle_todo(todo: TodoItem):
    todo.set_completed(not todo.completed())

# 添加一些待办
add_todo("学习响应式系统")
add_todo("编写文档")
add_todo("测试功能")

# 监听变化
create_effect(lambda: print(f"Active todos: {active_count()}"))

print(f"Total: {len(todos())}")
print(f"Active: {active_count()}")
print(f"Filtered: {len(filtered_todos())}")
```

---

## 常见问题

### Q: create_signal 和旧的 Signal 类有什么区别？

A: `create_signal` 是 SolidJS 风格的函数式 API，主要改进：
- 返回 (getter, setter) 元组，更符合函数式编程风格
- 通过函数调用访问值，自动追踪依赖
- 与 create_computed/create_effect 集成更好
- 更清晰的依赖关系

### Q: create_computed 什么时候重新计算？

A: create_computed 采用**懒加载**策略：
1. 首次访问时计算
2. 依赖的信号/computed 变化时标记为脏
3. 下次访问时如果为脏则重新计算

这样可以避免不必要的计算。

### Q: 如何调试响应式系统？

A: 可以使用以下方法：

```python
# 1. 打印 signal 的值
count, set_count = create_signal(0)
create_effect(lambda: print(f"[DEBUG] count = {count()}"))

# 2. 检查 computed 是否被标记为脏
computed_node = create_computed(lambda: count() * 2)
# 注意：computed 节点内部状态不直接暴露
```

### Q: 性能如何？

A: 新的响应式系统经过优化：
- create_computed 有缓存，避免重复计算
- 依赖追踪精确，只更新必要的部分
- 细粒度更新，减少不必要的重绘

对于大多数应用，性能完全足够。如果遇到性能问题，可以考虑：
1. 合理拆分状态
2. 避免在 computed 中执行昂贵操作
3. 使用 create_effect 时注意清理

---

## 总结

新的响应式系统提供了：

✅ **SolidJS 风格** - 函数式 API  
✅ **自动计算** - create_computed 派生状态  
✅ **副作用管理** - create_effect 自动追踪  
✅ **性能优化** - 懒加载 + 依赖追踪  
✅ **清晰语义** - getter/setter 分离  

开始使用吧！🚀
