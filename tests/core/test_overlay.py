"""测试私有浮层条目账本（只管理浮层顺序 / barrier 元数据）

内容区归窗口组件树管理；本文件只验证条目账本的元数据、顺序、命中与 barrier。
宿主协调（挂载/隐藏/销毁）见 ``tests/ui/overlay/test_host_window_integration.py``。
"""

import pytest

from tiny_gui.core._overlay_ledger import _OverlayLedger, _OverlayLedgerEntry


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


# ==================== _OverlayLedgerEntry ====================


class Test_OverlayLedgerEntry:
    def test_default_barrier_false(self):
        entry = _OverlayLedgerEntry(component=_FakeComponent("a"))
        assert entry.barrier is False
        assert entry.opaque is False

    def test_barrier_explicit(self):
        entry = _OverlayLedgerEntry(component=_FakeComponent("a"), barrier=True)
        assert entry.barrier is True
        assert entry.opaque is True

    def test_opaque_alias(self):
        entry = _OverlayLedgerEntry(component=_FakeComponent("a"), opaque=True)
        assert entry.barrier is True
        entry.opaque = False
        assert entry.barrier is False

    def test_layer_name_infers_barrier_modal(self):
        entry = _OverlayLedgerEntry(component=_FakeComponent("modal"), layer_name="modal")
        assert entry.barrier is True

    def test_layer_name_infers_barrier_tooltip(self):
        entry = _OverlayLedgerEntry(component=_FakeComponent("tooltip"), layer_name="tooltip")
        assert entry.barrier is False

    def test_layer_name_infers_barrier_loading(self):
        entry = _OverlayLedgerEntry(component=_FakeComponent("loading"), layer_name="loading")
        assert entry.barrier is True

    def test_layer_name_infers_barrier_fullscreen(self):
        entry = _OverlayLedgerEntry(component=_FakeComponent("fullscreen"), layer_name="fullscreen")
        assert entry.barrier is True

    def test_barrier_overrides_layer_name(self):
        entry = _OverlayLedgerEntry(component=_FakeComponent("a"), layer_name="modal", barrier=False)
        assert entry.barrier is False

    def test_unknown_layer_name_raises(self):
        with pytest.raises(ValueError, match="Unknown layer_name 'unknown'"):
            _OverlayLedgerEntry(component=_FakeComponent("a"), layer_name="unknown")

    def test_base_layer_is_rejected(self):
        """内容区不再是浮层层级：base 属于组件树，不应进入浮层栈"""
        with pytest.raises(ValueError, match="base"):
            _OverlayLedgerEntry(component=_FakeComponent("a"), layer_name="base")

    def test_conflicting_opaque_and_barrier_raises(self):
        with pytest.raises(ValueError, match="aliases"):
            _OverlayLedgerEntry(component=_FakeComponent("a"), opaque=True, barrier=False)

    def test_not_mounted_by_default(self):
        entry = _OverlayLedgerEntry(component=_FakeComponent("a"))
        assert entry.mounted is False

    def test_remove_unmounted_raises(self):
        entry = _OverlayLedgerEntry(component=_FakeComponent("a"))
        with pytest.raises(RuntimeError):
            entry.remove()


# ==================== _OverlayLedger：顺序 ====================


class Test_OverlayLedgerOrder:
    def test_empty_stack(self):
        stack = _OverlayLedger()
        assert stack.entry_count == 0
        assert stack.get_render_list() == []
        assert stack.entries == []

    def test_insert_appends(self):
        stack = _OverlayLedger()
        a = _OverlayLedgerEntry(component=_FakeComponent("a"))
        b = _OverlayLedgerEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b)
        assert stack.get_render_list() == [a.component, b.component]

    def test_insert_at_index(self):
        stack = _OverlayLedger()
        a = _OverlayLedgerEntry(component=_FakeComponent("a"))
        b = _OverlayLedgerEntry(component=_FakeComponent("b"))
        c = _OverlayLedgerEntry(component=_FakeComponent("c"))
        stack.insert(a)
        stack.insert(c)
        stack.insert(b, index=1)
        assert stack.get_render_list() == [a.component, b.component, c.component]

    def test_insert_index_clamped(self):
        stack = _OverlayLedger()
        a = _OverlayLedgerEntry(component=_FakeComponent("a"))
        b = _OverlayLedgerEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b, index=99)
        assert stack.get_render_list() == [a.component, b.component]

    def test_insert_above_below(self):
        stack = _OverlayLedger()
        a = _OverlayLedgerEntry(component=_FakeComponent("a"))
        c = _OverlayLedgerEntry(component=_FakeComponent("c"))
        stack.insert(a)
        stack.insert(c)
        b = _OverlayLedgerEntry(component=_FakeComponent("b"))
        stack.insert_below(b, above_entry=c)
        assert stack.get_render_list() == [a.component, b.component, c.component]
        d = _OverlayLedgerEntry(component=_FakeComponent("d"))
        stack.insert_above(d, below_entry=a)
        assert stack.get_render_list() == [a.component, d.component, b.component, c.component]

    def test_reinsert_same_entry_moves_it(self):
        stack = _OverlayLedger()
        a = _OverlayLedgerEntry(component=_FakeComponent("a"))
        b = _OverlayLedgerEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b)
        stack.insert(a)
        assert stack.get_render_list() == [b.component, a.component]

    def test_entry_mounted_to_another_stack_raises(self):
        s1, s2 = _OverlayLedger(), _OverlayLedger()
        entry = _OverlayLedgerEntry(component=_FakeComponent("a"))
        s1.insert(entry)
        with pytest.raises(RuntimeError, match="another stack"):
            s2.insert(entry)

    def test_entry_remove(self):
        stack = _OverlayLedger()
        entry = _OverlayLedgerEntry(component=_FakeComponent("a"))
        stack.insert(entry)
        entry.remove()
        assert stack.entry_count == 0
        assert entry.mounted is False

    def test_remove_missing_raises(self):
        stack = _OverlayLedger()
        entry = _OverlayLedgerEntry(component=_FakeComponent("a"))
        with pytest.raises(RuntimeError, match="not found"):
            stack.remove(entry)

    def test_version_bumps_on_structure_change(self):
        stack = _OverlayLedger()
        v0 = stack.version
        a = _FakeComponent("a")
        stack.push(a, layer_name="tooltip")
        v1 = stack.version
        assert v1 > v0
        stack.move_to_front(a)
        assert stack.version > v1

    def test_entries_are_copies(self):
        stack = _OverlayLedger()
        stack.push(_FakeComponent("a"), layer_name="tooltip")
        stack.entries.clear()
        assert stack.entry_count == 1


# ==================== _OverlayLedger：push/pop ====================


class Test_OverlayLedgerPushPop:
    def test_push_infers_barrier(self):
        stack = _OverlayLedger()
        modal = _FakeComponent("modal")
        stack.push(modal, layer_name="modal")
        assert stack.get_entry(modal).barrier is True

    def test_push_with_explicit_barrier(self):
        stack = _OverlayLedger()
        comp = _FakeComponent("custom")
        stack.push(comp, layer_name="tooltip", barrier=True)
        assert stack.get_entry(comp).barrier is True

    def test_push_same_component_replaces(self):
        stack = _OverlayLedger()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        stack.push(comp, layer_name="modal")
        entry = stack.get_entry(comp)
        assert entry.layer_name == "modal"
        assert stack.entry_count == 1

    def test_pop_removes_and_contains_false(self):
        stack = _OverlayLedger()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        assert stack.contains(comp) is True
        stack.pop(comp)
        assert stack.contains(comp) is False
        assert stack.entry_count == 0

    def test_pop_nonexistent_no_error(self):
        stack = _OverlayLedger()
        stack.pop(_FakeComponent("nonexistent"))

    def test_dispose_removes_without_host(self):
        stack = _OverlayLedger()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        stack.dispose(comp)
        assert stack.contains(comp) is False

    def test_remove_component(self):
        stack = _OverlayLedger()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        stack.remove_component(comp)
        assert stack.contains(comp) is False

    def test_remove_component_missing_raises(self):
        stack = _OverlayLedger()
        with pytest.raises(RuntimeError, match="not found"):
            stack.remove_component(_FakeComponent("a"))

    def test_clear(self):
        stack = _OverlayLedger()
        stack.push(_FakeComponent("a"), layer_name="tooltip")
        stack.push(_FakeComponent("b"), layer_name="tooltip")
        stack.clear()
        assert stack.entry_count == 0

    def test_overlay_entries_alias(self):
        stack = _OverlayLedger()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        assert [e.component for e in stack.overlay_entries] == [comp]



# ==================== _OverlayLedger：重排 ====================


class Test_OverlayLedgerReorder:
    def test_move_to_front(self):
        stack = _OverlayLedger()
        a, b, c = _FakeComponent("a"), _FakeComponent("b"), _FakeComponent("c")
        for comp in (a, b, c):
            stack.push(comp, layer_name="tooltip")
        stack.move_to_front(a)
        assert stack.get_render_list() == [b, c, a]

    def test_move_to_back(self):
        stack = _OverlayLedger()
        a, b, c = _FakeComponent("a"), _FakeComponent("b"), _FakeComponent("c")
        for comp in (a, b, c):
            stack.push(comp, layer_name="tooltip")
        stack.move_to_back(c)
        assert stack.get_render_list() == [c, a, b]

    def test_reorder(self):
        stack = _OverlayLedger()
        a, b, c = _FakeComponent("a"), _FakeComponent("b"), _FakeComponent("c")
        for comp in (a, b, c):
            stack.push(comp, layer_name="tooltip")
        stack.reorder(a, 2)
        assert stack.get_render_list() == [b, c, a]

    def test_move_missing_no_error(self):
        stack = _OverlayLedger()
        stack.move_to_front(_FakeComponent("missing"))
        assert stack.entry_count == 0


# ==================== _OverlayLedger：遮挡查询 ====================


class Test_OverlayLedgerBarrier:
    def test_is_blocked_by_barrier(self):
        stack = _OverlayLedger()
        bottom = _FakeComponent("bottom")
        modal = _FakeComponent("modal")
        stack.push(bottom, layer_name="tooltip")
        assert stack.is_blocked_by_opaque(bottom) is False
        stack.push(modal, layer_name="modal")
        assert stack.is_blocked_by_opaque(bottom) is True
        assert stack.is_blocked_by_opaque(modal) is False

    def test_content_component_blocked_by_any_barrier(self):
        stack = _OverlayLedger()
        content = _FakeComponent("content")
        assert stack.is_blocked_by_opaque(content) is False
        hidden_modal = _FakeComponent("modal", visible=False)
        stack.push(hidden_modal, layer_name="modal")
        assert stack.is_blocked_by_opaque(content) is False, "不可见 barrier 不拦截"
        visible_modal = _FakeComponent("modal2")
        stack.push(visible_modal, layer_name="modal")
        assert stack.is_blocked_by_opaque(content) is True
