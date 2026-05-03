# 事件循环优先级功能指南

## 概述

统一时间循环管理器现已支持任务优先级功能，参考 Flutter SchedulerBinding 的优先级设计。通过优先级机制，可以确保关键任务（如用户交互）优先执行，而低优先级任务（如后台数据加载）在系统空闲时执行。

## 优先级级别

系统定义了5个优先级级别（从高到低）：

| 优先级 | 值 | 说明 | 使用场景 |
|--------|-----|------|----------|
| `IMMEDIATE` | 0 | 立即执行，最高优先级 | 紧急错误处理、关键系统事件 |
| `HIGH` | 1 | 高优先级 | 用户交互事件（触摸、点击、滚动等） |
| `NORMAL` | 2 | 普通优先级（默认） | 一般UI更新、动画帧 |
| `LOW` | 3 | 低优先级 | 后台任务、数据预加载 |
| `IDLE` | 4 | 空闲优先级，最低 | 日志记录、非关键清理任务 |

**数值越小，优先级越高。**

## 基本用法

### 1. 提交带优先级的任务

```python
from tiny_gui.core import event_loop, TaskPriority

# 高优先级任务 - 用户点击
event_loop.post_event(
    lambda: handle_user_click(),
    priority=TaskPriority.HIGH
)

# 普通优先级任务（默认）
event_loop.post_event(
    lambda: update_ui()
)

# 低优先级任务 - 后台加载
event_loop.post_event(
    lambda: preload_data(),
    priority=TaskPriority.LOW
)
```

### 2. 定时器中使用优先级

```python
from tiny_gui.core import timer_manager, TaskPriority

# 高优先级定时器
timer_manager.set_timer(
    callback=lambda: update_animation(),
    interval_ms=16,  # ~60fps
    priority=TaskPriority.HIGH
)

# 低优先级重复定时器
timer_manager.set_interval(
    callback=lambda: check_for_updates(),
    interval_ms=5000,
    priority=TaskPriority.LOW
)
```

## 执行规则

### 1. 优先级排序

高优先级任务总是先于低优先级任务执行：

```python
# 提交顺序：LOW -> NORMAL -> HIGH
event_loop.post_event(lambda: print("LOW"), TaskPriority.LOW)
event_loop.post_event(lambda: print("NORMAL"), TaskPriority.NORMAL)
event_loop.post_event(lambda: print("HIGH"), TaskPriority.HIGH)

# 执行顺序：HIGH -> NORMAL -> LOW
event_loop.process_events()
# 输出:
# HIGH
# NORMAL
# LOW
```

### 2. 同优先级 FIFO

相同优先级的任务按照先进先出（FIFO）顺序执行：

```python
# 提交三个相同优先级的任务
event_loop.post_event(lambda: print(1), TaskPriority.NORMAL)
event_loop.post_event(lambda: print(2), TaskPriority.NORMAL)
event_loop.post_event(lambda: print(3), TaskPriority.NORMAL)

# 执行顺序保持提交顺序
event_loop.process_events()
# 输出:
# 1
# 2
# 3
```

### 3. 混合优先级和FIFO

```python
event_loop.post_event(lambda: print("N1"), TaskPriority.NORMAL)
event_loop.post_event(lambda: print("H1"), TaskPriority.HIGH)
event_loop.post_event(lambda: print("N2"), TaskPriority.NORMAL)
event_loop.post_event(lambda: print("H2"), TaskPriority.HIGH)
event_loop.post_event(lambda: print("I1"), TaskPriority.IMMEDIATE)

event_loop.process_events()
# 输出:
# I1        (IMMEDIATE 最先)
# H1, H2    (HIGH 按FIFO)
# N1, N2    (NORMAL 按FIFO)
```

## 实际应用场景

### 场景1：优化用户交互响应

```python
class Button(Component):
    def on_click(self, event):
        # 用户点击事件使用高优先级，确保快速响应
        event_loop.post_event(
            lambda: self.handle_click(),
            priority=TaskPriority.HIGH
        )
```

### 场景2：后台数据预加载

```python
class DataList(Component):
    def on_mount(self):
        # 初始数据加载使用普通优先级
        event_loop.post_event(
            lambda: self.load_initial_data(),
            priority=TaskPriority.NORMAL
        )
        
        # 更多数据预加载使用低优先级，不影响当前交互
        event_loop.post_event(
            lambda: self.preload_more_data(),
            priority=TaskPriority.LOW
        )
```

### 场景3：动画和渲染

```python
class Animation(Component):
    def start_animation(self):
        # 动画更新使用高优先级，保证流畅
        self.timer_id = timer_manager.set_interval(
            callback=lambda: self.update_animation_frame(),
            interval_ms=16,  # 60fps
            priority=TaskPriority.HIGH
        )
```

### 场景4：日志和监控

```python
class AppMonitor(Component):
    def log_performance(self):
        # 性能日志使用空闲优先级，不影响主流程
        event_loop.post_event(
            lambda: self.collect_metrics(),
            priority=TaskPriority.IDLE
        )
```

## 统计和调试

可以使用 `get_stats()` 方法查看队列中各优先级的任务分布：

```python
stats = event_loop.get_stats()
print(f"队列大小: {stats['queue_size']}")
print(f"优先级分布: {stats['priority_distribution']}")
# 输出示例:
# 队列大小: 10
# 优先级分布: {'HIGH': 3, 'NORMAL': 5, 'LOW': 2}
```

## 性能考虑

1. **避免滥用高优先级**：只有真正紧急的任务才应使用 `IMMEDIATE` 或 `HIGH` 优先级
2. **合理使用低优先级**：后台任务、预加载等应使用 `LOW` 或 `IDLE` 优先级
3. **默认优先级足够**：大多数UI更新使用默认的 `NORMAL` 优先级即可
4. **监控队列长度**：定期检查 `get_stats()` 确保队列不会无限增长

## 与 Flutter 的对比

| 特性 | Flutter | tiny_gui |
|------|---------|----------|
| 最高优先级 | immediate | IMMEDIATE (0) |
| 用户交互 | touch | HIGH (1) |
| 动画/渲染 | animation | NORMAL (2) |
| 后台任务 | - | LOW (3) |
| 空闲任务 | idle | IDLE (4) |
| 实现方式 | HeapPriorityQueue | heapq (最小堆) |
| FIFO保证 | ✓ | ✓ |

## 最佳实践

1. **用户交互优先**：所有用户输入相关的事件都应使用 `HIGH` 优先级
2. **动画流畅性**：动画更新建议使用 `HIGH` 或 `NORMAL` 优先级
3. **后台任务降级**：非关键任务使用 `LOW` 或 `IDLE` 优先级
4. **紧急情况慎用**：`IMMEDIATE` 仅用于真正的紧急情况
5. **保持一致性**：在项目中建立统一的优先级使用规范

## 示例代码

完整示例请参考：
- `examples/demo_event_priority.py` - 优先级功能演示
- `tests/test_event_loop_priority.py` - 优先级测试用例
- `tests/test_timer_priority.py` - 定时器优先级测试
