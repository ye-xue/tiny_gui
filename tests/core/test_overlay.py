"""测试 ContentStack / ContentEntry —— 窗口浮层栈（只管理浮层顺序/barrier）

内容区归窗口组件树管理；本文件只验证浮层栈的元数据、顺序、命中与 barrier。
宿主协调（挂载/隐藏/销毁）见 ``tests/ui/test_window_content_stack.py``。
"""

import pytest

from tiny_gui.core.content_stack import ContentEntry, ContentStack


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


# ==================== ContentEntry ====================


class TestContentEntry:
    def test_default_barrier_false(self):
        entry = ContentEntry(component=_FakeComponent("a"))
        assert entry.barrier is False
        assert entry.opaque is False

    def test_barrier_explicit(self):
        entry = ContentEntry(component=_FakeComponent("a"), barrier=True)
        assert entry.barrier is True
        assert entry.opaque is True

    def test_opaque_alias(self):
        entry = ContentEntry(component=_FakeComponent("a"), opaque=True)
        assert entry.barrier is True
        entry.opaque = False
        assert entry.barrier is False

    def test_layer_name_infers_barrier_modal(self):
        entry = ContentEntry(component=_FakeComponent("modal"), layer_name="modal")
        assert entry.barrier is True

    def test_layer_name_infers_barrier_tooltip(self):
        entry = ContentEntry(component=_FakeComponent("tooltip"), layer_name="tooltip")
        assert entry.barrier is False

    def test_layer_name_infers_barrier_loading(self):
        entry = ContentEntry(component=_FakeComponent("loading"), layer_name="loading")
        assert entry.barrier is True

    def test_layer_name_infers_barrier_fullscreen(self):
        entry = ContentEntry(component=_FakeComponent("fullscreen"), layer_name="fullscreen")
        assert entry.barrier is True

    def test_barrier_overrides_layer_name(self):
        entry = ContentEntry(component=_FakeComponent("a"), layer_name="modal", barrier=False)
        assert entry.barrier is False

    def test_unknown_layer_name_raises(self):
        with pytest.raises(ValueError, match="Unknown layer_name 'unknown'"):
            ContentEntry(component=_FakeComponent("a"), layer_name="unknown")

    def test_base_layer_is_rejected(self):
        """内容区不再是浮层层级：base 属于组件树，不应进入浮层栈"""
        with pytest.raises(ValueError, match="base"):
            ContentEntry(component=_FakeComponent("a"), layer_name="base")

    def test_conflicting_opaque_and_barrier_raises(self):
        with pytest.raises(ValueError, match="aliases"):
            ContentEntry(component=_FakeComponent("a"), opaque=True, barrier=False)

    def test_not_mounted_by_default(self):
        entry = ContentEntry(component=_FakeComponent("a"))
        assert entry.mounted is False

    def test_remove_unmounted_raises(self):
        entry = ContentEntry(component=_FakeComponent("a"))
        with pytest.raises(RuntimeError):
            entry.remove()


# ==================== ContentStack：顺序 ====================


class TestContentStackOrder:
    def test_empty_stack(self):
        stack = ContentStack()
        assert stack.entry_count == 0
        assert stack.get_render_list() == []
        assert stack.entries == []

    def test_insert_appends(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        b = ContentEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b)
        assert stack.get_render_list() == [a.component, b.component]

    def test_insert_at_index(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        b = ContentEntry(component=_FakeComponent("b"))
        c = ContentEntry(component=_FakeComponent("c"))
        stack.insert(a)
        stack.insert(c)
        stack.insert(b, index=1)
        assert stack.get_render_list() == [a.component, b.component, c.component]

    def test_insert_index_clamped(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        b = ContentEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b, index=99)
        assert stack.get_render_list() == [a.component, b.component]

    def test_insert_above_below(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        c = ContentEntry(component=_FakeComponent("c"))
        stack.insert(a)
        stack.insert(c)
        b = ContentEntry(component=_FakeComponent("b"))
        stack.insert_below(b, above_entry=c)
        assert stack.get_render_list() == [a.component, b.component, c.component]
        d = ContentEntry(component=_FakeComponent("d"))
        stack.insert_above(d, below_entry=a)
        assert stack.get_render_list() == [a.component, d.component, b.component, c.component]

    def test_reinsert_same_entry_moves_it(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        b = ContentEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b)
        stack.insert(a)
        assert stack.get_render_list() == [b.component, a.component]

    def test_entry_mounted_to_another_stack_raises(self):
        s1, s2 = ContentStack(), ContentStack()
        entry = ContentEntry(component=_FakeComponent("a"))
        s1.insert(entry)
        with pytest.raises(RuntimeError, match="another stack"):
            s2.insert(entry)

    def test_entry_remove(self):
        stack = ContentStack()
        entry = ContentEntry(component=_FakeComponent("a"))
        stack.insert(entry)
        entry.remove()
        assert stack.entry_count == 0
        assert entry.mounted is False

    def test_remove_missing_raises(self):
        stack = ContentStack()
        entry = ContentEntry(component=_FakeComponent("a"))
        with pytest.raises(RuntimeError, match="not found"):
            stack.remove(entry)

    def test_version_bumps_on_structure_change(self):
        stack = ContentStack()
        v0 = stack.version
        a = _FakeComponent("a")
        stack.push(a, layer_name="tooltip")
        v1 = stack.version
        assert v1 > v0
        stack.move_to_front(a)
        assert stack.version > v1

    def test_entries_are_copies(self):
        stack = ContentStack()
        stack.push(_FakeComponent("a"), layer_name="tooltip")
        stack.entries.clear()
        assert stack.entry_count == 1


# ==================== ContentStack：push/pop ====================


class TestContentStackPushPop:
    def test_push_infers_barrier(self):
        stack = ContentStack()
        modal = _FakeComponent("modal")
        stack.push(modal, layer_name="modal")
        assert stack.get_entry(modal).barrier is True

    def test_push_with_explicit_barrier(self):
        stack = ContentStack()
        comp = _FakeComponent("custom")
        stack.push(comp, layer_name="tooltip", barrier=True)
        assert stack.get_entry(comp).barrier is True

    def test_push_same_component_replaces(self):
        stack = ContentStack()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        stack.push(comp, layer_name="modal")
        entry = stack.get_entry(comp)
        assert entry.layer_name == "modal"
        assert stack.entry_count == 1

    def test_pop_removes_and_contains_false(self):
        stack = ContentStack()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        assert stack.contains(comp) is True
        stack.pop(comp)
        assert stack.contains(comp) is False
        assert stack.entry_count == 0

    def test_pop_nonexistent_no_error(self):
        stack = ContentStack()
        stack.pop(_FakeComponent("nonexistent"))

    def test_dispose_removes_without_host(self):
        stack = ContentStack()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        stack.dispose(comp)
        assert stack.contains(comp) is False

    def test_remove_component(self):
        stack = ContentStack()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        stack.remove_component(comp)
        assert stack.contains(comp) is False

    def test_remove_component_missing_raises(self):
        stack = ContentStack()
        with pytest.raises(RuntimeError, match="not found"):
            stack.remove_component(_FakeComponent("a"))

    def test_clear(self):
        stack = ContentStack()
        stack.push(_FakeComponent("a"), layer_name="tooltip")
        stack.push(_FakeComponent("b"), layer_name="tooltip")
        stack.clear()
        assert stack.entry_count == 0

    def test_overlay_entries_alias(self):
        stack = ContentStack()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        assert [e.component for e in stack.overlay_entries] == [comp]

    def test_content_entries_is_empty_legacy_property(self):
        stack = ContentStack()
        stack.push(_FakeComponent("a"), layer_name="tooltip")
        assert stack.content_entries == []


# ==================== ContentStack：重排 ====================


class TestContentStackReorder:
    def test_move_to_front(self):
        stack = ContentStack()
        a, b, c = _FakeComponent("a"), _FakeComponent("b"), _FakeComponent("c")
        for comp in (a, b, c):
            stack.push(comp, layer_name="tooltip")
        stack.move_to_front(a)
        assert stack.get_render_list() == [b, c, a]

    def test_move_to_back(self):
        stack = ContentStack()
        a, b, c = _FakeComponent("a"), _FakeComponent("b"), _FakeComponent("c")
        for comp in (a, b, c):
            stack.push(comp, layer_name="tooltip")
        stack.move_to_back(c)
        assert stack.get_render_list() == [c, a, b]

    def test_reorder(self):
        stack = ContentStack()
        a, b, c = _FakeComponent("a"), _FakeComponent("b"), _FakeComponent("c")
        for comp in (a, b, c):
            stack.push(comp, layer_name="tooltip")
        stack.reorder(a, 2)
        assert stack.get_render_list() == [b, c, a]

    def test_move_missing_no_error(self):
        stack = ContentStack()
        stack.move_to_front(_FakeComponent("missing"))
        assert stack.entry_count == 0


# ==================== ContentStack：命中 / barrier ====================


class TestContentStackHitTest:
    def test_hit_test_top_down(self):
        stack = ContentStack()
        bottom = _FakeComponent("bottom")
        top = _FakeComponent("top")
        stack.push(bottom, layer_name="tooltip")
        stack.push(top, layer_name="tooltip")
        hit = stack.hit_test(10, 10, lambda comp, x, y: comp.find_component_at(x, y))
        assert hit is top

    def test_hit_test_barrier_stops_penetration(self):
        stack = ContentStack()
        bottom = _FakeComponent("bottom")
        modal = _FakeComponent("modal")
        stack.push(bottom, layer_name="tooltip")
        stack.push(modal, layer_name="modal")
        # 点在 modal 范围外：opaque 拦截，不应命中 bottom
        assert stack.hit_test(150, 150, lambda comp, x, y: comp.find_component_at(x, y)) is None

    def test_find_component_at_returns_child(self):
        stack = ContentStack()
        bottom = _FakeComponent("bottom")
        tip = _FakeComponent("tip")
        stack.push(bottom, layer_name="tooltip")
        stack.push(tip, layer_name="tooltip")
        found = stack.find_component_at(10, 10, lambda comp, x, y: comp.find_component_at(x, y))
        assert found is tip

    def test_hidden_entries_skipped(self):
        stack = ContentStack()
        hidden = _FakeComponent("hidden", visible=False)
        bottom = _FakeComponent("bottom")
        stack.push(bottom, layer_name="tooltip")
        stack.push(hidden, layer_name="tooltip")
        found = stack.find_component_at(10, 10, lambda comp, x, y: comp.find_component_at(x, y))
        assert found is bottom

    def test_is_blocked_by_barrier(self):
        stack = ContentStack()
        bottom = _FakeComponent("bottom")
        modal = _FakeComponent("modal")
        stack.push(bottom, layer_name="tooltip")
        assert stack.is_blocked_by_opaque(bottom) is False
        stack.push(modal, layer_name="modal")
        assert stack.is_blocked_by_opaque(bottom) is True
        assert stack.is_blocked_by_opaque(modal) is False

    def test_content_component_blocked_by_any_barrier(self):
        stack = ContentStack()
        content = _FakeComponent("content")
        assert stack.is_blocked_by_opaque(content) is False
        hidden_modal = _FakeComponent("modal", visible=False)
        stack.push(hidden_modal, layer_name="modal")
        assert stack.is_blocked_by_opaque(content) is False, "不可见 barrier 不拦截"
        visible_modal = _FakeComponent("modal2")
        stack.push(visible_modal, layer_name="modal")
        assert stack.is_blocked_by_opaque(content) is True
