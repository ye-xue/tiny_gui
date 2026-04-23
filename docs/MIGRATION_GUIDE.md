# ReactiveValue 迁移到 Signal 指南

## ⚠️ 重要通知

`ReactiveValue` 已废弃，请使用 `Signal` 替代。

**废弃原因：**
- Signal提供更好的类型安全（泛型支持）
- Signal返回取消订阅函数，更易管理
- Signal与Computed/Effect集成更好
- 统一的API设计

---

## 🔄 快速迁移

### 1. 更新导入

```python
# ❌ 旧代码
from tiny_gui.core.reactive import ReactiveValue

# ✅ 新代码
from tiny_gui.core import Signal
```

### 2. 创建响应式状态

```python
# ❌ 旧代码
count = ReactiveValue(0)  # Any类型，IDE无法推断

# ✅ 新代码
count = Signal[int](0)    # int类型，IDE有完整提示
name = Signal[str]("Alice")
items = Signal[list]([])
```

### 3. 订阅变化

```python
# ❌ 旧代码
def on_change(v):
    print(v)

count.subscribe(on_change)
# 需要手动保存callback引用以便取消订阅
count.unsubscribe(on_change)

# ✅ 新代码
unsubscribe = count.subscribe(lambda v: print(v))
# 直接调用返回的函数即可取消订阅
unsubscribe()
```

### 4. 在组件中使用

```python
# ❌ 旧代码
from tiny_gui.core.reactive import ReactiveValue

class MyComponent(Component):
    def __init__(self):
        super().__init__()
        self.count = ReactiveValue(0)
        
        def on_change(v):
            self.update_display()
        
        self.count.subscribe(on_change)
        self._reactive_callbacks.append((self.count, on_change))
    
    def cleanup(self):
        for signal, callback in self._reactive_callbacks:
            signal.unsubscribe(callback)

# ✅ 新代码
from tiny_gui.core import Signal

class MyComponent(Component):
    def __init__(self):
        super().__init__()
        self.count = Signal[int](0)
        
        # subscribe_reactive自动处理订阅和清理
        self.subscribe_reactive(self.count, lambda v: self.update_display())
    
    def cleanup(self):
        super().cleanup()  # 自动取消所有订阅
```

---

## 📊 功能对比

| 特性 | ReactiveValue | Signal | 优势 |
|------|--------------|--------|------|
| 类型安全 | ❌ Any类型 | ✅ 泛型支持 | IDE完整提示 |
| 取消订阅 | ❌ 需保存callback | ✅ 返回函数 | 更简洁 |
| Computed集成 | ⚠️ 手动同步 | ✅ 自动追踪 | 无需维护 |
| Effect支持 | ❌ 无 | ✅ 自动追踪 | 副作用管理 |
| 批量更新 | ❌ 无 | ✅ StateManager | 性能优化 |

---

## 🎯 常见场景迁移

### 场景1: 简单计数器

```python
# ❌ 旧代码
from tiny_gui.core.reactive import ReactiveValue

count = ReactiveValue(0)

def increment():
    count.value += 1

count.subscribe(lambda v: print(f"Count: {v}"))

# ✅ 新代码
from tiny_gui.core import Signal

count = Signal[int](0)

def increment():
    count.value += 1

unsubscribe = count.subscribe(lambda v: print(f"Count: {v}"))
```

### 场景2: 派生状态

```python
# ❌ 旧代码
from tiny_gui.core.reactive import ReactiveValue

count = ReactiveValue(0)
double_count = ReactiveValue(0)

def sync_double(v):
    double_count.value = v * 2

count.subscribe(sync_double)

# ✅ 新代码
from tiny_gui.core import Signal, Computed

count = Signal[int](0)
double_count = Computed(lambda: count.value * 2)
# 自动同步，无需手动维护
```

### 场景3: 列表过滤

```python
# ❌ 旧代码
from tiny_gui.core.reactive import ReactiveValue

items = ReactiveValue([1, 2, 3, 4, 5])
filtered_items = ReactiveValue([])

def filter_items(v):
    filtered_items.value = [x for x in v if x > 2]

items.subscribe(filter_items)
filter_items(items.value)  # 手动初始化

# ✅ 新代码
from tiny_gui.core import Signal, Computed

items = Signal[list]([1, 2, 3, 4, 5])
filtered_items = Computed(lambda: [x for x in items.value if x > 2])
# 自动计算，无需手动初始化
```

### 场景4: 表单验证

```python
# ❌ 旧代码
from tiny_gui.core.reactive import ReactiveValue

username = ReactiveValue("")
email = ReactiveValue("")
is_valid = ReactiveValue(False)

def validate():
    is_valid.value = (
        len(username.value) > 0 and 
        "@" in email.value
    )

username.subscribe(validate)
email.subscribe(validate)
validate()  # 手动初始化

# ✅ 新代码
from tiny_gui.core import Signal, Computed

username = Signal[str]("")
email = Signal[str]("")
is_valid = Computed(lambda: (
    len(username.value) > 0 and 
    "@" in email.value
))
# 自动验证，无需手动初始化
```

### 场景5: API调用

```python
# ❌ 旧代码
from tiny_gui.core.reactive import ReactiveValue

search_query = ReactiveValue("")
results = ReactiveValue([])

def fetch_data():
    if search_query.value:
        results.value = api_call(search_query.value)

search_query.subscribe(fetch_data)

# ✅ 新代码
from tiny_gui.core import Signal, effect

search_query = Signal[str]("")
results = Signal[list]([])

effect(lambda: (
    results.value := api_call(search_query.value)
    if search_query.value else None
))
# 自动追踪依赖
```

---

## 🔧 高级功能

### 使用Computed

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

### 使用Effect

```python
from tiny_gui.core import Signal, effect

count = Signal[int](0)

# 当count变化时自动执行
cleanup = effect(lambda: print(f"Count changed to: {count.value}"))
# 立即执行一次，输出: Count changed to: 0

count.value = 1  # 输出: Count changed to: 1
count.value = 2  # 输出: Count changed to: 2

# 停止监听
cleanup()
count.value = 3  # 不再输出
```

### 使用StateManager

```python
from tiny_gui.core import Signal, Computed, StateManager

class CounterState(StateManager):
    def __init__(self):
        super().__init__()
        self.count = Signal[int](0)
        self.name = Signal[str]("Counter")
        self.double_count = Computed(lambda: self.count.value * 2)

state = CounterState()

# 批量更新
with state.batch():
    state.count.value = 10
    state.name.value = "Updated"
# 只触发一次通知，而不是两次
```

---

## ⚡ 迁移步骤

### Step 1: 全局搜索替换

```bash
# 查找所有ReactiveValue的使用
grep -r "ReactiveValue" src/ tests/ examples/

# 替换导入语句
# from tiny_gui.core.reactive import ReactiveValue
# ↓
# from tiny_gui.core import Signal
```

### Step 2: 更新类型注解

```python
# ❌ 旧代码
count: ReactiveValue = ReactiveValue(0)

# ✅ 新代码
count: Signal[int] = Signal[int](0)
```

### Step 3: 更新订阅逻辑

```python
# ❌ 旧代码
count.subscribe(callback)
# ... later ...
count.unsubscribe(callback)

# ✅ 新代码
unsubscribe = count.subscribe(callback)
# ... later ...
unsubscribe()
```

### Step 4: 引入Computed

```python
# ❌ 旧代码：手动同步
count = ReactiveValue(0)
double = ReactiveValue(0)

def sync(v):
    double.value = v * 2
count.subscribe(sync)

# ✅ 新代码：自动计算
count = Signal[int](0)
double = Computed(lambda: count.value * 2)
```

### Step 5: 运行测试

```bash
# 确保所有测试通过
python tests/test_reactive_enhanced.py
```

---

## 📝 注意事项

### 1. 类型注解是可选的

```python
# 这些都可以
count = Signal(0)              # 推断为 Signal[int]
count = Signal[int](0)         # 显式指定类型
count: Signal[int] = Signal(0) # 完整的类型注解
```

### 2. Computed是懒加载的

```python
count = Signal[int](0)
double = Computed(lambda: count.value * 2)

# Computed不会立即计算，只在首次访问或依赖变化时计算
print(double.value)  # 首次访问，执行计算
print(double.value)  # 使用缓存，不重复计算
```

### 3. Effect会立即执行一次

```python
count = Signal[int](0)

# effect会立即执行一次，然后每次依赖变化时执行
cleanup = effect(lambda: print(count.value))
# 输出: 0（立即执行）

count.value = 1
# 输出: 1（依赖变化）
```

### 4. StateManager的batch是上下文管理器

```python
state = CounterState()

# ✅ 正确用法
with state.batch():
    state.count.value = 10
    state.name.value = "Updated"

# ❌ 错误用法
state.batch(lambda: ...)  # batch不是方法，是上下文管理器
```

---

## 🆘 常见问题

### Q: 为什么废弃ReactiveValue？

A: Signal提供更好的类型安全、更简洁的API、更好的Computed/Effect集成。

### Q: ReactiveValue还能用吗？

A: `reactive.py`模块仍然可用，但会发出DeprecationWarning。建议尽快迁移到Signal。

### Q: 迁移成本高吗？

A: 很低。主要改动：
1. 替换导入语句
2. 添加类型注解（可选）
3. 利用subscribe返回值

### Q: 性能有提升吗？

A: 是的。Signal + Computed的依赖追踪更精确，避免了不必要的重计算。

### Q: 如何调试Signal？

```python
count = Signal[int](0)
count.subscribe(lambda v: print(f"[DEBUG] count = {v}"))
```

---

## 📚 更多信息

- [响应式系统使用指南](reactive_guide.md)
- [快速参考卡片](REACTIVE_CHEATSHEET.md)
- [实施总结](IMPLEMENTATION_SUMMARY.md)

---

**迁移完成时间估计：**
- 小型项目（<10个文件）：30分钟
- 中型项目（10-50个文件）：2小时
- 大型项目（>50个文件）：1天

开始迁移吧！🚀
