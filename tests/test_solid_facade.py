"""tiny_gui.solid 门面测试

覆盖：门面导出完整性（对照清单）/ 导入不产生循环依赖（子进程冒烟）/
render() 参数校验。
"""

import os
import subprocess
import sys

import pytest


def test_facade_imports_all_expected_names():
    """门面导出对照清单：响应式原语 / store / resource / 组件范式 / 控制流 / widget"""
    import tiny_gui.solid as solid

    expected_core = [
        "create_signal",
        "create_memo",
        "create_effect",
        "create_root",
        "on_cleanup",
        "on",
        "batch",
        "untrack",
        "is_reactive",
        "create_store",
        "produce",
        "reconcile",
        "unwrap",
        "create_resource",
        "create_selector",
        "create_context",
        "use_context",
        "run_in_background",
        "BackgroundTask",
    ]
    expected_control_flow = [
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
    expected_component = ["component", "FunctionComponent", "Props", "render"]

    missing = [
        name
        for name in expected_core + expected_control_flow + expected_component
        if not hasattr(solid, name)
    ]
    assert missing == [], f"门面缺少导出: {missing}"

    for name in expected_core + expected_control_flow + expected_component:
        assert name in solid.__all__, f"{name} 不在 __all__ 中"


def test_facade_covers_all_ui_widgets():
    """widget 与 Window 全量 re-export（ui.__all__ 是子集）"""
    import tiny_gui.solid as solid
    import tiny_gui.ui as ui

    missing = sorted(set(ui.__all__) - set(solid.__all__))
    assert missing == [], f"门面未覆盖 ui 导出: {missing}"

    for name in ("Window", "Component", "Text", "Button", "Row", "Column", "Input", "ListView"):
        assert hasattr(solid, name), f"缺少常用组件 {name}"


def test_facade_switch_is_control_flow():
    """门面 Switch 是控制流组件（表单开关需从 tiny_gui.ui 导入）"""
    import tiny_gui.solid as solid
    import tiny_gui.ui as ui

    assert solid.Switch is not ui.Switch
    assert solid.Switch.__module__.endswith("control_flow.switch")
    assert ui.Switch.__module__.endswith("form.switch")


def test_facade_import_in_subprocess_has_no_cycle():
    """子进程 import 冒烟：门面导入不产生循环依赖"""
    env = dict(os.environ)
    result = subprocess.run(
        [sys.executable, "-c", "import tiny_gui.solid; print('ok')"],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "ok" in result.stdout


def test_render_validates_root():
    """render 的 root 必须是 Component 或无参工厂（校验先于 Window 创建）"""
    import tiny_gui.solid as solid

    with pytest.raises(TypeError, match="render"):
        solid.render("not a component")  # type: ignore[arg-type]

    def bad_factory():
        return "not a component"

    with pytest.raises(TypeError, match="render"):
        solid.render(bad_factory)


def test_facade_demo_style_usage():
    """门面 API 组合冒烟（函数组件 + memo + For + Show 构造，不启动窗口）"""
    from tiny_gui.solid import (
        For,
        Row,
        Show,
        Text,
        component,
        create_memo,
        create_signal,
    )

    @component
    def Item(props):
        return Text(text=props.text)

    items, set_items = create_signal(["A", "B"])
    is_empty = create_memo(lambda: len(items()) == 0)

    root = Row(
        children=[
            For(each=items, builder=lambda item: Item(text=item)),
            Show(when=is_empty, builder=lambda: Text(text="空")),
        ]
    )
    root.mount()
    assert len(root._children[0].children) == 2

    set_items([])
    assert len(root._children[0].children) == 0
    assert root._children[1]._current_children[0].text == "空"
