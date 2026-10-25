"""Portal 组件测试

覆盖：采用/释放、child 切换重建、layer 切换、销毁权归组件树、
Window 卸载统一清理。
"""

import pytest

from tiny_gui.ui import BoxConstraints, Text, Window
from tiny_gui.ui.control_flow import Portal


def _make_window():
    # Window 构造即注册 current_window（无需启动平台窗口）
    return Window(title="portal-test", width=400, height=300)


def test_portal_mount_adopts_child():
    """mount 采用：child 进入命名层并以浮层身份挂载"""
    window = _make_window()
    child = Text(text="overlay-content")
    portal = Portal(child=child, layer="modal")
    window.add_child(portal)
    portal.mount()

    assert window.overlay_host.contains(child)
    entry = window.overlay_host.get_entry(child)
    assert entry is not None and entry.layer_name == "modal"
    assert child._is_mounted is True, "采用即挂载（Overlay 契约）"


def test_portal_unmount_pops_and_destroys_child():
    """unmount 出栈并销毁 child（销毁权随组件树）"""
    window = _make_window()
    child = Text(text="overlay")
    portal = Portal(child=child)
    window.add_child(portal)
    portal.mount()
    assert window.overlay_host.contains(child)

    portal.unmount()
    assert not window.overlay_host.contains(child)
    assert child._is_mounted is False, "unmount 应销毁 child"


def test_portal_remount_pushes_again():
    """重新挂载：child 再次入栈"""
    window = _make_window()
    child = Text(text="overlay")
    portal = Portal(child=child)
    window.add_child(portal)
    portal.mount()
    portal.unmount()

    portal.mount()
    assert window.overlay_host.contains(child)
    assert child._is_mounted is True


def test_portal_child_swap_rebuilds():
    """child 切换：旧 child 出栈销毁，新 child 入栈"""
    window = _make_window()
    old = Text(text="old")
    portal = Portal(child=old)
    window.add_child(portal)
    portal.mount()

    new = Text(text="new")
    portal.child = new

    assert not window.overlay_host.contains(old)
    assert old._is_mounted is False
    assert window.overlay_host.contains(new)
    assert new._is_mounted is True


def test_portal_layer_switch_reuses_child():
    """layer 切换：出栈后重新入栈，child 不销毁"""
    window = _make_window()
    child = Text(text="overlay")
    portal = Portal(child=child, layer="dropdown")
    window.add_child(portal)
    portal.mount()

    portal.layer = "tooltip"
    assert window.overlay_host.contains(child)
    entry = window.overlay_host.get_entry(child)
    assert entry is not None and entry.layer_name == "tooltip"
    assert child._is_mounted is True, "layer 切换不应销毁 child"


def test_portal_child_must_be_component():
    """child 非 Component：mount 时抛 TypeError"""
    window = _make_window()
    portal = Portal(child="not a component")
    window.add_child(portal)
    with pytest.raises(TypeError, match="child"):
        portal.mount()


def test_portal_does_not_participate_in_layout():
    """Portal 自身不参与布局/绘制（尺寸 0×0）"""
    window = _make_window()
    portal = Portal(child=Text(text="overlay"))
    window.add_child(portal)
    portal.mount()

    w, h = portal.layout(BoxConstraints(0, 400, 0, 300))
    assert (w, h) == (0, 0)


def test_window_unmount_clears_overlay():
    """Window 卸载统一清理栈内组件（Portal child 不残留）"""
    window = _make_window()
    child = Text(text="overlay")
    portal = Portal(child=child)
    window.add_child(portal)
    window.mount()  # 挂载整棵树：Portal 入栈
    assert window.overlay_host.contains(child)

    window.unmount()
    assert not window.overlay_host.contains(child)
    assert child._is_mounted is False
