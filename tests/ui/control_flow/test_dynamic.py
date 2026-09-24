"""Dynamic 组件测试

覆盖：类型响应式切换（卸载旧树/构建新树）/ props 变化重建 /
props 内响应式 getter 透传 / component=None 隐藏 / 类型校验。
"""

import pytest

from tiny_gui import create_memo, create_signal
from tiny_gui.ui import Button, Text, component
from tiny_gui.ui.control_flow import Dynamic


def test_dynamic_switch_component_class():
    """component 响应式 getter 变化：卸载旧子树、构建新子树"""
    mode, set_mode = create_signal("text")
    comp = create_memo(lambda: Text if mode() == "text" else Button)

    d = Dynamic(component=comp, props={"text": "hello"})
    d.mount()
    assert isinstance(d._current_children[0], Text)

    old = d._current_children[0]
    set_mode("button")

    assert isinstance(d._current_children[0], Button)
    assert d._current_children[0] is not old, "类型切换应重建子树"
    assert old._is_mounted is False, "旧子树应卸载"
    assert d._current_children[0].text == "hello"


def test_dynamic_props_change_rebuilds():
    """props dict 变化：重建子树并应用新参数"""
    d = Dynamic(component=Text, props={"text": "A"})
    d.mount()
    assert d._current_children[0].text == "A"

    d.props = {"text": "B"}
    assert d._current_children[0].text == "B"


def test_dynamic_props_reactive_getter_binding():
    """props 内响应式 getter 由目标组件自动绑定：值更新不重建子树"""
    label, set_label = create_signal("A")
    d = Dynamic(component=Text, props={"text": label})
    d.mount()
    child = d._current_children[0]

    set_label("B")
    assert d._current_children[0] is child, "getter 透传不应重建子树"
    assert child.text == "B"


def test_dynamic_component_none_hides():
    """component=None：整体隐藏；赋值为类后恢复显示"""
    d = Dynamic(component=None)
    d.mount()
    assert d.visible is False
    assert d._current_children == []

    d.props = {"text": "x"}
    d.component = Text
    assert d.visible is True
    assert d._current_children[0].text == "x"


def test_dynamic_runtime_switch_to_none():
    """运行期切换 component → None：销毁子树并隐藏"""
    d = Dynamic(component=Text, props={"text": "x"})
    d.mount()
    old = d._current_children[0]

    d.component = None
    assert d.visible is False
    assert old._is_mounted is False


def test_dynamic_with_function_component_factory():
    """component 可为 @component 工厂"""

    @component
    def Label(props):
        return Text(text=f"label:{props.label}")

    d = Dynamic(component=Label, props={"label": "x"})
    d.mount()
    fc = d._current_children[0]
    assert fc._current_children[0].text == "label:x"


def test_dynamic_invalid_component_type():
    """component 非可调用：抛 TypeError"""
    d = Dynamic(component="Text")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="component"):
        d.mount()


def test_dynamic_factory_must_return_component():
    """component 构造结果非 Component：抛 ValueError"""
    d = Dynamic(component=lambda **kwargs: "not a component")
    with pytest.raises(ValueError, match="Component"):
        d.mount()


def test_dynamic_layout_passthrough():
    """layout 透传约束给当前子树"""
    from tiny_gui.ui import BoxConstraints

    d = Dynamic(component=Text, props={"text": "content"})
    d.mount()
    w, h = d.layout(BoxConstraints(0, 500, 0, 500))
    assert w > 0 and h > 0


def test_dynamic_unmount_cleans_subtree():
    """unmount 销毁当前子树"""
    d = Dynamic(component=Text, props={"text": "x"})
    d.mount()
    child = d._current_children[0]

    d.unmount()
    assert child._is_mounted is False
    assert d._current_children == []
