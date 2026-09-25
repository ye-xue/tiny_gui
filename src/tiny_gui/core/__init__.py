"""
GUI框架核心模块
包含响应式系统、路由系统、焦点管理、Z轴管理、定时器管理、事件循环和动画管理
"""

from .animation import (
    Animatable,
    Animation,
    AnimationController,
    AnimationFrame,
    AnimationGroup,
    AnimationManager,
    ColorTween,
    CubicBezierCurve,
    Curve,
    CurvedAnimation,
    Curves,
    EaseInCurve,
    EaseInOutCurve,
    EaseOutCurve,
    FlippedTweenSequence,
    LinearCurve,
    ParallelAnimationGroup,
    SequentialAnimationGroup,
    Tween,
    TweenSequence,
)
from .background import BackgroundTask, run_in_background
from .binding import bind
from .context import Context, create_context, use_context
from .current_window import get_current_window, set_current_window
from .event_loop import EventLoop, PriorityTask, TaskPriority
from .events import (
    CustomEvent,
    DpiChangedEvent,
    DpiChangedInputEvent,
    DropFilesEvent,
    DropFilesInputEvent,
    Event,
    EventType,
    FocusEvent,
    FocusInputEvent,
    ImePurpose,
    KeyEvent,
    KeyInputEvent,
    MonitorChangedEvent,
    MonitorChangedInputEvent,
    MouseEvent,
    MouseInputEvent,
    PaintEvent,
    ScrollEvent,
    ScrollInputEvent,
    WindowEvent,
    WindowInputEvent,
)
from .focus_manager import FocusManager
from .graphics import DEFAULT_FALLBACK_FAMILIES, Color, Font, Rect
from .logger import logger
from .overlay import OverlayEntry, OverlayStack
from .perf_stats import PerfStats
from .reactive import (
    batch,
    create_effect,
    create_memo,
    create_root,
    create_signal,
    get_reactive_type,
    is_reactive,
    on,
    on_cleanup,
    untrack,
)
from .resource import Resource, ResourceControls, create_resource
from .router import RouteConfig, Router, RouteRecord
from .scheduler import SchedulerBinding, SchedulerPhase
from .selector import Selector, create_selector
from .store import (
    StoreNode,
    create_store,
    is_store,
    produce,
    reconcile,
    unwrap,
)
from .timer_manager import TimerManager

__all__ = [
    # ✅ 图形基础类型（平台无关的纯值类型，统一资源）
    "Rect",  # 矩形区域（浮点数）
    "Color",  # 颜色（框架颜色 API 的唯一权威定义）
    "Font",  # 字体
    "DEFAULT_FALLBACK_FAMILIES",  # 默认字体回退链
    # SolidJS 风格响应式系统
    "create_signal",  # 创建信号，返回 (getter, setter)
    "create_memo",  # 创建计算属性，返回 getter
    "create_effect",  # 创建副作用，返回 cleanup 函数
    "create_root",  # 在独立 owner 下执行，返回 disposer
    "on_cleanup",  # 注册清理函数到当前 owner（effect 重跑/owner dispose 时执行）
    # 批量更新
    "batch",  # 批量更新上下文管理器
    "untrack",  # 读取时不建立依赖追踪
    # ✅ 响应式判断工具
    "is_reactive",  # 判断是否是响应式 getter
    "get_reactive_type",  # 获取响应式类型 ('signal' 或 'memo')
    "on",  # 指定依赖的监听包装器（配合 create_effect / create_memo 使用）
    # ✅ 细粒度 store（SolidJS createStore）
    "create_store",  # 创建响应式 store，返回 (store, set_store)
    "produce",  # draft 突变包装（set_store(produce(fn))）
    "reconcile",  # 引用保留式整体替换包装（set_store(reconcile(data))）
    "unwrap",  # 返回 store 原始数据引用
    "is_store",  # store 类型守卫
    "StoreNode",  # store 代理类型（高级用法）
    # ✅ 异步资源（SolidJS createResource）
    "create_resource",  # 创建异步资源，返回 (resource, controls)
    "Resource",  # 资源句柄类型（可调用 + loading/error/latest）
    "ResourceControls",  # refetch / mutate / dispose 控制句柄
    # ✅ key 化选择（SolidJS createSelector）
    "create_selector",  # 创建 key 化选择器谓词（列表选中态 O(1) 更新）
    "Selector",  # 选择器类型（可调用谓词 + dispose）
    # ✅ 上下文注入（SolidJS createContext / useContext）
    "create_context",  # 创建上下文令牌（跨层级依赖注入）
    "use_context",  # 读取最近 Provider 注入值（setup 阶段调用）
    "Context",  # 上下文令牌类型
    # ✅ 数据绑定（桥接响应式数据与组件属性）
    "bind",  # 将 Signal/Memo 绑定到任意对象的属性
    # 路由系统
    "Router",
    "RouteConfig",
    "RouteRecord",
    # 焦点管理
    "FocusManager",
    # Overlay 浮层栈
    "OverlayEntry",
    "OverlayStack",
    # 定时器管理
    "TimerManager",
    # ✅ 事件循环（统一消息处理）
    "EventLoop",
    # ✅ 任务优先级
    "TaskPriority",  # 任务优先级枚举
    "PriorityTask",  # 带优先级的任务封装
    # ✅ 动画管理
    "AnimationManager",  # 动画管理器（窗口级别）
    "Animatable",  # 可动画对象接口
    "AnimationFrame",  # 动画帧数据
    "AnimationController",  # 动画控制器（forward/reverse/repeat）
    "CurvedAnimation",  # 缓动动画（对父级进度应用曲线）
    "Animation",  # 类型化动画值（Tween + 动画源 → 自动插值）
    "AnimationGroup",  # 动画组基类
    "ParallelAnimationGroup",  # 并行动画组
    "SequentialAnimationGroup",  # 顺序动画组
    # ✅ 缓动曲线
    "Curve",  # 缓动曲线基类
    "LinearCurve",  # 线性曲线
    "EaseInCurve",  # 缓入曲线
    "EaseOutCurve",  # 缓出曲线
    "EaseInOutCurve",  # 缓入缓出曲线
    "CubicBezierCurve",  # 三次贝塞尔曲线
    "Curves",  # 常用缓动曲线预设
    # ✅ 补间动画
    "Tween",  # 值补间（线性插值）
    "ColorTween",  # 颜色补间（RGB 插值）
    "TweenSequence",  # 多段补间串联（Flutter TweenSequence）
    "FlippedTweenSequence",  # 反向多段补间（Flutter FlippedTweenSequence）
    # ✅ 帧调度
    "SchedulerBinding",  # 帧调度绑定（Flutter SchedulerBinding）
    "SchedulerPhase",  # 帧阶段枚举（IDLE/TRANSIENT/PERSISTENT/POST_FRAME）
    # ✅ 性能统计
    "PerfStats",  # 性能统计数据收集器
    # ✅ 事件系统核心类型
    "EventType",  # 事件类型枚举
    "Event",  # 事件基类
    "MouseEvent",  # 鼠标事件数据
    "KeyEvent",  # 键盘事件数据
    "WindowEvent",  # 窗口事件数据
    "FocusEvent",  # 焦点事件数据
    "ScrollEvent",  # 滚动事件数据
    "MouseInputEvent",  # 鼠标事件
    "KeyInputEvent",  # 键盘事件
    "WindowInputEvent",  # 窗口事件
    "FocusInputEvent",  # 焦点事件
    "ScrollInputEvent",  # 滚动事件
    "DropFilesInputEvent",  # 文件拖放事件
    "DpiChangedInputEvent",  # DPI 变化事件
    "MonitorChangedInputEvent",  # 显示器变化事件
    "DropFilesEvent",  # 文件拖放事件数据
    "DpiChangedEvent",  # DPI 变化事件数据
    "MonitorChangedEvent",  # 显示器变化事件数据
    "PaintEvent",  # 绘制事件
    "CustomEvent",  # 自定义事件
    "ImePurpose",  # IME 输入目的枚举
    # ✅ 日志
    "logger",  # 统一日志实例
    # ✅ 后台任务
    "run_in_background",  # 在后台线程执行耗时函数，结果回主线程
    "BackgroundTask",  # 后台任务句柄（取消/状态查询）
    # ✅ 单窗口架构：当前窗口全局引用
    "set_current_window",  # 注册当前窗口实例（Window.__init__ 调用）
    "get_current_window",  # 获取当前窗口实例（O(1)）
]
