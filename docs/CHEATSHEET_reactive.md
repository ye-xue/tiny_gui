# 响应式系统快速参考

## 🚀 快速开始

```python
from tiny_gui.core import Signal, Computed, effect, StateManager
```

---

## 📦 Signal - 响应式状态

### 创建
```python
count = Signal[int](0)
name = Signal[str]("Alice")
items = Signal[list]([])
```

### 访问和修改
```python
print(count.value)    # 读取
count.value = 10      # 写入，自动通知
```

### 订阅
```python
unsubscribe = count.subscribe(lambda v: print(v))
count.value = 5       # 输出: 5
unsubscribe()         # 取消订阅
```

---

## 🧮 Computed - 计算属性

### 基本用法
```python
count = Signal[int](0)
double = Computed(lambda: count.value * 2)

print(double.value)   # 0
count.value = 5
print(double.value)   # 10（自动更新）
```

### 链式依赖
```python
a = Signal[int](1)
b = Computed(lambda: a.value * 2)
c = Computed(lambda: b.value * 2)

a.value = 3
print(c.value)        # 12（自动更新）
```

---

## ⚡ Effect - 副作用

### 基本用法
```python
count = Signal[int](0)

cleanup = effect(lambda: print(f"Count: {count.value}"))
# 立即执行，输出: Count: 0

count.value = 1       # 输出: Count: 1
cleanup()             # 停止监听
```

---

## 🗂️ StateManager - 状态管理

### 定义
```python
class CounterState(StateManager):
    def __init__(self):
        super().__init__()
        self.count = Signal(0)
        self.name = Signal("Counter")
        self.double = Computed(lambda: self.count.value * 2)
```

### 使用
```python
state = CounterState()
state.count.value = 10
print(state.double.value)  # 20
```

### 批量更新
```python
with state.batch():
    state.count.value = 10
    state.name.value = "Updated"
# 只触发一次通知
```

---

## 🔧 在组件中使用

```python
from tiny_gui.ui import Component

class MyComponent(Component):
    def __init__(self):
        super().__init__()
        self.count = Signal[int](0)
        
        # 订阅信号，自动标记布局脏
        self.subscribe_reactive(self.count, lambda v: self.update())
    
    def update(self):
        print(f"Count: {self.count.value}")
        self.mark_layout_dirty()
        self._trigger_repaint()
    
    def cleanup(self):
        super().cleanup()  # 自动取消所有订阅
```

---

## 💡 最佳实践

### ✅ 应该做

```python
# 1. 使用明确的类型
count = Signal[int](0)

# 2. 保存unsubscribe函数
unsubscribe = signal.subscribe(callback)

# 3. 用Computed处理派生状态
total = Computed(lambda: sum(items.value))

# 4. 用Effect处理副作用
effect(lambda: save_to_storage(data.value))

# 5. 批量更新相关状态
with state.batch():
    state.a.value = 1
    state.b.value = 2
```

### ❌ 不应该做

```python
# 1. 避免Any类型
data = Signal(None)  # ❌

# 2. 不要忘记取消订阅
signal.subscribe(callback)  # ❌ 内存泄漏风险

# 3. 不要在Computed中产生副作用
bad = Computed(lambda: api_call())  # ❌

# 4. 不要手动同步派生状态
count.subscribe(lambda v: double.value = v * 2)  # ❌
```

---

## 🔄 迁移指南

### ReactiveValue → Signal

```python
# 旧代码
from tiny_gui.core.reactive import ReactiveValue
count = ReactiveValue(0)
count.subscribe(callback)
count.unsubscribe(callback)

# 新代码
from tiny_gui.core import Signal
count = Signal[int](0)
unsubscribe = count.subscribe(callback)
unsubscribe()
```

### 手动同步 → Computed

```python
# 旧代码
count = ReactiveValue(0)
double = ReactiveValue(0)

def sync(v):
    double.value = v * 2
count.subscribe(sync)

# 新代码
count = Signal[int](0)
double = Computed(lambda: count.value * 2)
```

---

## 🎯 常见场景

### 计数器
```python
count = Signal[int](0)
double = Computed(lambda: count.value * 2)
is_even = Computed(lambda: count.value % 2 == 0)

count.value += 1  # 自动更新double和is_even
```

### 表单验证
```python
username = Signal[str]("")
email = Signal[str]("")

is_valid = Computed(lambda: (
    len(username.value) > 0 and 
    "@" in email.value
))

effect(lambda: submit_button.enabled = is_valid.value)
```

### 列表过滤
```python
items = Signal[list]([])
filter_text = Signal[str]("")

filtered = Computed(lambda: [
    item for item in items.value 
    if filter_text.value.lower() in item.lower()
])
```

### API调用
```python
search_query = Signal[str]("")
results = Signal[list]([])
loading = Signal[bool](False)

effect(lambda: fetch_data(search_query.value))
```

---

## 🐛 调试技巧

### 打印变化
```python
count = Signal[int](0)
count.subscribe(lambda v: print(f"[DEBUG] count = {v}"))
```

### 检查依赖
```python
computed = Computed(lambda: a.value + b.value)
print(computed._dependencies)   # 依赖哪些Signal
print(computed._dependents)     # 哪些Computed依赖它
print(computed._dirty)          # 是否为脏
```

### 性能分析
```python
import time

expensive = Computed(lambda: heavy_calculation())

start = time.time()
print(expensive.value)  # 第一次：执行计算
print(time.time() - start)

start = time.time()
print(expensive.value)  # 第二次：使用缓存
print(time.time() - start)
```

---

## 📚 更多信息

- 完整文档: `docs/reactive_guide.md`
- 改进方案: `docs/reactive_improvement.md`
- 实施总结: `docs/IMPLEMENTATION_SUMMARY.md`
- 测试文件: `tests/test_reactive_enhanced.py`

---

## ⚡ 速查表

| 功能 | API | 用途 |
|------|-----|------|
| 响应式状态 | `Signal[T](value)` | 存储可变状态 |
| 计算属性 | `Computed(fn)` | 派生状态 |
| 副作用 | `effect(fn)` | 外部同步 |
| 状态管理 | `StateManager` | 组织相关状态 |
| 批量更新 | `with state.batch()` | 合并更新 |
| 订阅 | `signal.subscribe(cb)` | 监听变化 |
| 取消订阅 | `unsubscribe()` | 清理资源 |
| 组件集成 | `self.subscribe_reactive()` | UI响应式 |

---

**提示**: 将此文件加入书签，随时查阅！🔖
