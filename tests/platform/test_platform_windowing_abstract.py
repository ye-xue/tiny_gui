"""测试平台抽象层扩展接口

覆盖 Phase 1 抽象层新增的数据类与抽象方法：
- MonitorInfo / WindowState 数据类字段
- IWindowManager 的 13 个新抽象方法（确保具体平台实现必须实现）
- 抽象方法签名（通过 ABCMeta 强制：未实现完整抽象方法的子类无法实例化）
"""

import inspect
from dataclasses import fields as dataclass_fields
from typing import Any, List, Optional

import pytest

from tiny_gui.core import Rect
from tiny_gui.platform import IWindowManager, MonitorInfo, WindowState
from tiny_gui.platform.windowing import IWindowManager as IWM


# ==================== MonitorInfo 数据类 ====================


def test_monitor_info_is_dataclass():
    """MonitorInfo 应为 dataclass（自动生成 __init__/__eq__）"""
    assert hasattr(MonitorInfo, "__dataclass_fields__")


def test_monitor_info_required_fields():
    """MonitorInfo 必须包含以下必需字段"""
    field_names = {f.name for f in dataclass_fields(MonitorInfo)}
    required = {
        "handle",
        "name",
        "is_primary",
        "work_rect",
        "monitor_rect",
    }
    assert required.issubset(field_names), f"missing: {required - field_names}"


def test_monitor_info_optional_fields_with_defaults():
    """dpi_scale 与 refresh_rate 应有默认值"""
    field_defaults = {
        f.name: f.default for f in dataclass_fields(MonitorInfo) if f.default is not inspect.Parameter.empty
    }
    assert "dpi_scale" in field_defaults
    assert "refresh_rate" in field_defaults


def test_monitor_info_construction():
    rect = Rect(0, 0, 1920, 1080)
    info = MonitorInfo(
        handle=0xDEADBEEF,
        name=r"\\.\DISPLAY1",
        is_primary=True,
        work_rect=rect,
        monitor_rect=rect,
    )
    assert info.handle == 0xDEADBEEF
    assert info.name == r"\\.\DISPLAY1"
    assert info.is_primary is True
    assert info.work_rect is rect
    assert info.monitor_rect is rect
    # 默认值
    assert info.dpi_scale == 1.0
    assert info.refresh_rate == 60


def test_monitor_info_equality():
    """dataclass 自动生成 __eq__"""
    r1 = Rect(0, 0, 1920, 1080)
    r2 = Rect(0, 0, 1920, 1080)
    a = MonitorInfo(1, "X", True, r1, r1)
    b = MonitorInfo(1, "X", True, r2, r2)
    assert a == b


# ==================== WindowState 数据类 ====================


def test_window_state_is_dataclass():
    assert hasattr(WindowState, "__dataclass_fields__")


def test_window_state_fields():
    """WindowState 必须包含持久化窗口状态所需的字段"""
    field_names = {f.name for f in dataclass_fields(WindowState)}
    # 关键字段必须在
    assert "show_state" in field_names or "show_cmd" in field_names, (
        f"WindowState should have a show state field, got: {field_names}"
    )


def test_window_state_construction_minimal():
    """WindowState 应支持构造：必填 x,y,width,height + 默认 show_state=1, flags=0"""
    ws = WindowState(x=100, y=50, width=800, height=600)
    assert ws.x == 100
    assert ws.y == 50
    assert ws.width == 800
    assert ws.height == 600
    # 默认值（SW_RESTORE=1）
    assert ws.show_state == 1
    assert ws.flags == 0


def test_window_state_construction_with_show_state():
    """show_state 字段应支持显式传入"""
    ws = WindowState(x=0, y=0, width=100, height=100, show_state=3)  # SW_MAXIMIZE=3
    assert ws.show_state == 3


# ==================== IWindowManager 抽象方法存在性 ====================


def _abstract_method_names(cls) -> set:
    """收集所有 @abstractmethod 装饰的方法名"""
    result = set()
    for name, val in vars(cls).items():
        if callable(val) and getattr(val, "__isabstractmethod__", False):
            result.add(name)
    # 父类的抽象方法也会被继承
    for base in cls.__mro__[1:]:
        if hasattr(base, "__abstractmethods__"):
            result |= set(getattr(base, "__abstractmethods__", set()))
    return result


def test_iwindow_manager_is_abstract():
    """IWindowManager 不能直接实例化"""
    with pytest.raises(TypeError):
        IWM()


def test_iwindow_manager_has_monitor_enumeration_methods():
    abs_methods = _abstract_method_names(IWM)
    for name in ["get_monitors", "get_monitor_info", "get_window_monitor", "move_window_to_monitor"]:
        assert name in abs_methods, f"missing abstract method: {name}"


def test_iwindow_manager_has_drag_methods():
    abs_methods = _abstract_method_names(IWM)
    for name in ["start_window_drag", "set_drag_region", "clear_drag_region"]:
        assert name in abs_methods, f"missing abstract method: {name}"


def test_iwindow_manager_has_window_state_persistence_methods():
    abs_methods = _abstract_method_names(IWM)
    for name in ["save_window_state", "restore_window_state"]:
        assert name in abs_methods, f"missing abstract method: {name}"


def test_iwindow_manager_has_cursor_methods():
    abs_methods = _abstract_method_names(IWM)
    for name in ["set_cursor_position", "set_cursor_visible", "clip_cursor"]:
        assert name in abs_methods, f"missing abstract method: {name}"


def test_iwindow_manager_has_enable_file_drop_method():
    abs_methods = _abstract_method_names(IWM)
    assert "enable_file_drop" in abs_methods


def test_incomplete_concrete_implementation_cannot_instantiate():
    """未实现所有抽象方法的子类不能实例化"""

    class PartialImpl(IWM):
        # 仅实现部分方法
        def get_monitors(self):
            return []

    with pytest.raises(TypeError):
        PartialImpl()


def test_complete_concrete_implementation_can_instantiate():
    """实现全部抽象方法的子类可以实例化

    ABCMeta 在类创建时计算 __abstractmethods__，事后 setattr 不会更新该集合。
    因此用 namespace dict 在类创建时一并定义所有方法。
    """

    namespace = {name: lambda self, *a, **kw: None for name in IWM.__abstractmethods__}
    FullImpl = type("FullImpl", (IWM,), namespace)
    impl = FullImpl()
    assert impl is not None
