"""测试 OverlayStack / OverlayEntry - Flutter 风格的浮层管理系统"""

import pytest

from tiny_gui.core.overlay import OverlayEntry, OverlayStack


class _FakeComponent:
    """测试用假组件"""

    def __init__(self, name: str, visible: bool = True):
        self.name = name
        self.visible = visible
        self.offset_x = 0
        self.offset_y = 0
        self.width = 100
        self.height = 100

    def find_component_at(self, x, y):
        if 0 <= x <= self.width and 0 <= y <= self.height:
            return self
        return None

    def __repr__(self):
        return f"Fake({self.name})"


class _MountableFake(_FakeComponent):
    """带 mount/unmount 记录的假组件（生命周期契约测试用）"""

    def __init__(self, name: str, visible: bool = True):
        super().__init__(name, visible)
        self._is_mounted = False
        self.mount_calls = 0
        self.unmount_calls = 0

    def mount(self):
        if not self._is_mounted:
            self.mount_calls += 1
            self._is_mounted = True

    def unmount(self):
        if self._is_mounted:
            self.unmount_calls += 1
            self._is_mounted = False


# ==================== OverlayEntry ====================


class TestOverlayEntry:
    def test_default_opaque_false(self):
        entry = OverlayEntry(component=_FakeComponent("a"))
        assert entry.opaque is False

    def test_opaque_explicit(self):
        entry = OverlayEntry(component=_FakeComponent("a"), opaque=True)
        assert entry.opaque is True

    def test_layer_name_infers_opaque_modal(self):
        entry = OverlayEntry(component=_FakeComponent("modal"), layer_name="modal")
        assert entry.opaque is True

    def test_layer_name_infers_opaque_tooltip(self):
        entry = OverlayEntry(component=_FakeComponent("tooltip"), layer_name="tooltip")
        assert entry.opaque is False

    def test_layer_name_infers_opaque_loading(self):
        entry = OverlayEntry(component=_FakeComponent("loading"), layer_name="loading")
        assert entry.opaque is True

    def test_layer_name_infers_opaque_fullscreen(self):
        entry = OverlayEntry(component=_FakeComponent("fullscreen"), layer_name="fullscreen")
        assert entry.opaque is True

    def test_opaque_overrides_layer_name(self):
        entry = OverlayEntry(component=_FakeComponent("a"), layer_name="modal", opaque=False)
        assert entry.opaque is False

    def test_unknown_layer_name_raises(self):
        with pytest.raises(ValueError, match="Unknown layer_name 'unknown'"):
            OverlayEntry(component=_FakeComponent("a"), layer_name="unknown")

    def test_not_mounted_by_default(self):
        entry = OverlayEntry(component=_FakeComponent("a"))
        assert entry.mounted is False

    def test_remove_unmounted_raises(self):
        entry = OverlayEntry(component=_FakeComponent("a"))
        with pytest.raises(RuntimeError):
            entry.remove()


# ==================== OverlayStack ====================


class TestOverlayStack:
    def test_empty_stack(self):
        stack = OverlayStack()
        assert stack.entry_count == 0
        assert stack.get_render_list() == []

    def test_insert_appends(self):
        stack = OverlayStack()
        a = OverlayEntry(component=_FakeComponent("a"))
        b = OverlayEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b)
        assert stack.get_render_list() == [a.component, b.component]

    def test_insert_at_index(self):
        stack = OverlayStack()
        a = OverlayEntry(component=_FakeComponent("a"))
        b = OverlayEntry(component=_FakeComponent("b"))
        c = OverlayEntry(component=_FakeComponent("c"))
        stack.insert(a)
        stack.insert(c)
        stack.insert(b, index=1)
        assert stack.get_render_list() == [a.component, b.component, c.component]

    def test_remove(self):
        stack = OverlayStack()
        a = OverlayEntry(component=_FakeComponent("a"))
        stack.insert(a)
        stack.remove(a)
        assert stack.entry_count == 0
        assert a.mounted is False

    def test_remove_not_found_raises(self):
        stack = OverlayStack()
        a = OverlayEntry(component=_FakeComponent("a"))
        with pytest.raises(RuntimeError):
            stack.remove(a)

    def test_remove_component(self):
        stack = OverlayStack()
        comp = _FakeComponent("a")
        entry = OverlayEntry(component=comp)
        stack.insert(entry)
        stack.remove_component(comp)
        assert stack.entry_count == 0

    def test_get_entry(self):
        stack = OverlayStack()
        comp = _FakeComponent("a")
        entry = OverlayEntry(component=comp)
        stack.insert(entry)
        assert stack.get_entry(comp) is entry

    def test_get_entry_not_found(self):
        stack = OverlayStack()
        assert stack.get_entry(_FakeComponent("a")) is None

    def test_move_to_front(self):
        stack = OverlayStack()
        a = OverlayEntry(component=_FakeComponent("a"))
        b = OverlayEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b)
        stack.move_to_front(a.component)
        assert stack.get_render_list() == [b.component, a.component]

    def test_move_to_back(self):
        stack = OverlayStack()
        a = OverlayEntry(component=_FakeComponent("a"))
        b = OverlayEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b)
        stack.move_to_back(b.component)
        assert stack.get_render_list() == [b.component, a.component]

    def test_clear(self):
        stack = OverlayStack()
        stack.insert(OverlayEntry(component=_FakeComponent("a")))
        stack.insert(OverlayEntry(component=_FakeComponent("b")))
        stack.clear()
        assert stack.entry_count == 0

    def test_re_insert_same_entry(self):
        stack = OverlayStack()
        a = OverlayEntry(component=_FakeComponent("a"))
        b = OverlayEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b)
        stack.insert(a)
        assert stack.entry_count == 2
        assert stack.get_render_list() == [b.component, a.component]

    def test_insert_above(self):
        stack = OverlayStack()
        a = OverlayEntry(component=_FakeComponent("a"))
        b = OverlayEntry(component=_FakeComponent("b"))
        c = OverlayEntry(component=_FakeComponent("c"))
        stack.insert(a)
        stack.insert(c)
        stack.insert_above(b, below_entry=a)
        assert stack.get_render_list() == [a.component, b.component, c.component]

    def test_insert_below(self):
        stack = OverlayStack()
        a = OverlayEntry(component=_FakeComponent("a"))
        b = OverlayEntry(component=_FakeComponent("b"))
        c = OverlayEntry(component=_FakeComponent("c"))
        stack.insert(a)
        stack.insert(c)
        stack.insert_below(b, above_entry=c)
        assert stack.get_render_list() == [a.component, b.component, c.component]


class TestOverlayLifecycle:
    """入栈即挂载 / 出栈不卸载：浮层实例跨开关复用安全，窗口销毁时统一卸载"""

    def test_insert_mounts_component(self):
        stack = OverlayStack()
        comp = _MountableFake("a")
        stack.insert(OverlayEntry(component=comp))
        assert comp._is_mounted is True
        assert comp.mount_calls == 1

    def test_push_mounts_component(self):
        stack = OverlayStack()
        comp = _MountableFake("a")
        stack.push(comp, layer_name="dropdown")
        assert comp._is_mounted is True

    def test_insert_above_below_mount_component(self):
        stack = OverlayStack()
        a = OverlayEntry(component=_MountableFake("a"))
        c = OverlayEntry(component=_MountableFake("c"))
        b = _MountableFake("b")
        stack.insert(a)
        stack.insert(c)
        stack.insert_above(OverlayEntry(component=b), below_entry=a)
        assert b._is_mounted is True

        d = _MountableFake("d")
        stack.insert_below(OverlayEntry(component=d), above_entry=c)
        assert d._is_mounted is True

    def test_pop_does_not_unmount(self):
        stack = OverlayStack()
        comp = _MountableFake("a")
        stack.push(comp, layer_name="dropdown")
        stack.pop(comp)
        assert comp._is_mounted is True
        assert comp.unmount_calls == 0

    def test_remove_does_not_unmount(self):
        stack = OverlayStack()
        comp = _MountableFake("a")
        entry = OverlayEntry(component=comp)
        stack.insert(entry)
        stack.remove(entry)
        assert comp._is_mounted is True
        assert comp.unmount_calls == 0

    def test_clear_does_not_unmount(self):
        stack = OverlayStack()
        comp = _MountableFake("a")
        stack.push(comp)
        stack.clear()
        assert comp._is_mounted is True

    def test_repush_after_pop_reuses_instance(self):
        stack = OverlayStack()
        comp = _MountableFake("a")
        stack.push(comp)
        stack.pop(comp)
        stack.push(comp)
        assert stack.entry_count == 1
        assert comp.mount_calls == 1  # mount 幂等：复用实例不重复挂载


# ==================== Opaque 拦截 ====================


class TestOpaqueBlocking:
    def test_find_component_at_top_layer_hit(self):
        stack = OverlayStack()
        top = OverlayEntry(component=_FakeComponent("top"), opaque=False)
        stack.insert(top)
        result = stack.find_component_at(50, 50, lambda c, x, y: c.find_component_at(x, y))
        assert result is top.component

    def test_find_component_at_penetrates_non_opaque(self):
        stack = OverlayStack()
        bottom = OverlayEntry(component=_FakeComponent("bottom"), opaque=False)
        top = OverlayEntry(component=_FakeComponent("top"), opaque=False)
        stack.insert(bottom)
        stack.insert(top)
        result = stack.find_component_at(50, 50, lambda c, x, y: None if c.name == "top" else c.find_component_at(x, y))
        assert result is bottom.component

    def test_find_component_at_blocked_by_opaque(self):
        stack = OverlayStack()
        bottom = OverlayEntry(component=_FakeComponent("bottom"), opaque=False)
        top = OverlayEntry(component=_FakeComponent("top"), opaque=True)
        stack.insert(bottom)
        stack.insert(top)
        result = stack.find_component_at(50, 50, lambda c, x, y: None if c.name == "top" else c.find_component_at(x, y))
        assert result is None

    def test_find_component_at_opaque_hit(self):
        stack = OverlayStack()
        top = OverlayEntry(component=_FakeComponent("top"), opaque=True)
        stack.insert(top)
        result = stack.find_component_at(50, 50, lambda c, x, y: c.find_component_at(x, y))
        assert result is top.component

    def test_is_blocked_by_opaque(self):
        stack = OverlayStack()
        bottom = OverlayEntry(component=_FakeComponent("bottom"), opaque=False)
        modal = OverlayEntry(component=_FakeComponent("modal"), opaque=True, layer_name="modal")
        stack.insert(bottom)
        stack.insert(modal)
        assert stack.is_blocked_by_opaque(bottom.component) is True
        assert stack.is_blocked_by_opaque(modal.component) is False

    def test_is_not_blocked_by_non_opaque(self):
        stack = OverlayStack()
        bottom = OverlayEntry(component=_FakeComponent("bottom"), opaque=False)
        tooltip = OverlayEntry(component=_FakeComponent("tooltip"), opaque=False, layer_name="tooltip")
        stack.insert(bottom)
        stack.insert(tooltip)
        assert stack.is_blocked_by_opaque(bottom.component) is False

    def test_modal_blocks_background(self):
        stack = OverlayStack()
        bg = OverlayEntry(component=_FakeComponent("bg"), opaque=False)
        modal = OverlayEntry(component=_FakeComponent("modal"), opaque=True, layer_name="modal")
        stack.insert(bg)
        stack.insert(modal)
        result = stack.find_component_at(50, 50, lambda c, x, y: c.find_component_at(x, y))
        assert result is modal.component
        result = stack.find_component_at(-1, -1, lambda c, x, y: c.find_component_at(x, y))
        assert result is None

    def test_tooltip_does_not_block_background(self):
        stack = OverlayStack()
        bg = OverlayEntry(component=_FakeComponent("bg"), opaque=False)
        tooltip = OverlayEntry(component=_FakeComponent("tooltip"), opaque=False, layer_name="tooltip")
        stack.insert(bg)
        stack.insert(tooltip)
        result = stack.find_component_at(
            50, 50, lambda c, x, y: None if c.name == "tooltip" else c.find_component_at(x, y)
        )
        assert result is bg.component

    def test_invisible_entry_skipped(self):
        stack = OverlayStack()
        invisible_comp = _FakeComponent("invisible", visible=False)
        bottom = OverlayEntry(component=_FakeComponent("bottom"), opaque=False)
        top = OverlayEntry(component=invisible_comp, opaque=True)
        stack.insert(bottom)
        stack.insert(top)
        result = stack.find_component_at(50, 50, lambda c, x, y: c.find_component_at(x, y))
        assert result is bottom.component

    def test_multiple_opaque_layers(self):
        stack = OverlayStack()
        bg = OverlayEntry(component=_FakeComponent("bg"), opaque=False)
        modal1 = OverlayEntry(component=_FakeComponent("modal1"), opaque=True)
        modal2 = OverlayEntry(component=_FakeComponent("modal2"), opaque=True)
        stack.insert(bg)
        stack.insert(modal1)
        stack.insert(modal2)
        result = stack.find_component_at(50, 50, lambda c, x, y: c.find_component_at(x, y))
        assert result is modal2.component
        result = stack.find_component_at(-1, -1, lambda c, x, y: c.find_component_at(x, y))
        assert result is None


# ==================== OverlayStack push/pop 便捷方法 ====================


class TestOverlayStackPushPop:
    def test_push_creates_entry(self):
        stack = OverlayStack()
        comp = _FakeComponent("modal")
        stack.push(comp, layer_name="modal")
        entry = stack.get_entry(comp)
        assert entry is not None
        assert entry.opaque is True
        assert entry.layer_name == "modal"

    def test_pop_removes_entry(self):
        stack = OverlayStack()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        stack.pop(comp)
        assert stack.get_entry(comp) is None
        assert stack.entry_count == 0

    def test_push_get_render_list(self):
        stack = OverlayStack()
        a = _FakeComponent("a")
        b = _FakeComponent("b")
        stack.push(a, layer_name="dropdown")
        stack.push(b, layer_name="modal")
        render_list = stack.get_render_list()
        assert a in render_list
        assert b in render_list

    def test_contains(self):
        stack = OverlayStack()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        assert stack.contains(comp) is True
        stack.pop(comp)
        assert stack.contains(comp) is False

    def test_is_blocked_by_opaque(self):
        stack = OverlayStack()
        bg = _FakeComponent("bg")
        modal = _FakeComponent("modal")
        stack.push(bg, layer_name="base")
        stack.push(modal, layer_name="modal")
        assert stack.is_blocked_by_opaque(bg) is True
        assert stack.is_blocked_by_opaque(modal) is False

    def test_move_to_front(self):
        stack = OverlayStack()
        a = _FakeComponent("a")
        b = _FakeComponent("b")
        stack.push(a, layer_name="tooltip")
        stack.push(b, layer_name="tooltip")
        assert stack.get_render_list()[-1] is b
        stack.move_to_front(a)
        assert stack.get_render_list()[-1] is a

    def test_move_to_back(self):
        stack = OverlayStack()
        a = _FakeComponent("a")
        b = _FakeComponent("b")
        stack.push(a, layer_name="tooltip")
        stack.push(b, layer_name="tooltip")
        stack.move_to_back(b)
        assert stack.get_render_list()[0] is b

    def test_clear(self):
        stack = OverlayStack()
        stack.push(_FakeComponent("a"), layer_name="modal")
        stack.push(_FakeComponent("b"), layer_name="tooltip")
        stack.clear()
        assert stack.entry_count == 0
        assert stack.get_render_list() == []

    def test_entry_count(self):
        stack = OverlayStack()
        assert stack.entry_count == 0
        stack.push(_FakeComponent("a"), layer_name="modal")
        assert stack.entry_count == 1
        stack.push(_FakeComponent("b"), layer_name="tooltip")
        assert stack.entry_count == 2

    def test_entries_property(self):
        stack = OverlayStack()
        stack.push(_FakeComponent("a"), layer_name="modal")
        stack.push(_FakeComponent("b"), layer_name="tooltip")
        assert len(stack.entries) == 2

    def test_push_with_explicit_opaque(self):
        stack = OverlayStack()
        comp = _FakeComponent("custom")
        stack.push(comp, layer_name="tooltip", opaque=True)
        entry = stack.get_entry(comp)
        assert entry.opaque is True

    def test_pop_nonexistent_no_error(self):
        stack = OverlayStack()
        stack.pop(_FakeComponent("nonexistent"))

    def test_push_same_component_replaces(self):
        stack = OverlayStack()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        stack.push(comp, layer_name="modal")
        entry = stack.get_entry(comp)
        assert entry.layer_name == "modal"
        assert stack.entry_count == 1
