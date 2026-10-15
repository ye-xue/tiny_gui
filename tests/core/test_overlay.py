"""测试 ContentStack / ContentEntry - 窗口内容栈（内容区 + 浮层区）"""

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


# ==================== ContentEntry ====================


class TestContentEntry:
    def test_default_opaque_false(self):
        entry = ContentEntry(component=_FakeComponent("a"))
        assert entry.opaque is False

    def test_opaque_explicit(self):
        entry = ContentEntry(component=_FakeComponent("a"), opaque=True)
        assert entry.opaque is True

    def test_layer_name_infers_opaque_modal(self):
        entry = ContentEntry(component=_FakeComponent("modal"), layer_name="modal")
        assert entry.opaque is True

    def test_layer_name_infers_opaque_tooltip(self):
        entry = ContentEntry(component=_FakeComponent("tooltip"), layer_name="tooltip")
        assert entry.opaque is False

    def test_layer_name_infers_opaque_loading(self):
        entry = ContentEntry(component=_FakeComponent("loading"), layer_name="loading")
        assert entry.opaque is True

    def test_layer_name_infers_opaque_fullscreen(self):
        entry = ContentEntry(component=_FakeComponent("fullscreen"), layer_name="fullscreen")
        assert entry.opaque is True

    def test_opaque_overrides_layer_name(self):
        entry = ContentEntry(component=_FakeComponent("a"), layer_name="modal", opaque=False)
        assert entry.opaque is False

    def test_unknown_layer_name_raises(self):
        with pytest.raises(ValueError, match="Unknown layer_name 'unknown'"):
            ContentEntry(component=_FakeComponent("a"), layer_name="unknown")

    def test_not_mounted_by_default(self):
        entry = ContentEntry(component=_FakeComponent("a"))
        assert entry.mounted is False

    def test_remove_unmounted_raises(self):
        entry = ContentEntry(component=_FakeComponent("a"))
        with pytest.raises(RuntimeError):
            entry.remove()


# ==================== ContentStack ====================


class TestContentStack:
    def test_empty_stack(self):
        stack = ContentStack()
        assert stack.entry_count == 0
        assert stack.get_render_list() == []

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

    def test_remove(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        stack.insert(a)
        stack.remove(a)
        assert stack.entry_count == 0
        assert a.mounted is False

    def test_remove_not_found_raises(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        with pytest.raises(RuntimeError):
            stack.remove(a)

    def test_remove_component(self):
        stack = ContentStack()
        comp = _FakeComponent("a")
        entry = ContentEntry(component=comp)
        stack.insert(entry)
        stack.remove_component(comp)
        assert stack.entry_count == 0

    def test_get_entry(self):
        stack = ContentStack()
        comp = _FakeComponent("a")
        entry = ContentEntry(component=comp)
        stack.insert(entry)
        assert stack.get_entry(comp) is entry

    def test_get_entry_not_found(self):
        stack = ContentStack()
        assert stack.get_entry(_FakeComponent("a")) is None

    def test_move_to_front(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        b = ContentEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b)
        stack.move_to_front(a.component)
        assert stack.get_render_list() == [b.component, a.component]

    def test_move_to_back(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        b = ContentEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b)
        stack.move_to_back(b.component)
        assert stack.get_render_list() == [b.component, a.component]

    def test_clear(self):
        stack = ContentStack()
        stack.insert(ContentEntry(component=_FakeComponent("a")))
        stack.insert(ContentEntry(component=_FakeComponent("b")))
        stack.clear()
        assert stack.entry_count == 0

    def test_re_insert_same_entry(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        b = ContentEntry(component=_FakeComponent("b"))
        stack.insert(a)
        stack.insert(b)
        stack.insert(a)
        assert stack.entry_count == 2
        assert stack.get_render_list() == [b.component, a.component]

    def test_insert_above(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        b = ContentEntry(component=_FakeComponent("b"))
        c = ContentEntry(component=_FakeComponent("c"))
        stack.insert(a)
        stack.insert(c)
        stack.insert_above(b, below_entry=a)
        assert stack.get_render_list() == [a.component, b.component, c.component]

    def test_insert_below(self):
        stack = ContentStack()
        a = ContentEntry(component=_FakeComponent("a"))
        b = ContentEntry(component=_FakeComponent("b"))
        c = ContentEntry(component=_FakeComponent("c"))
        stack.insert(a)
        stack.insert(c)
        stack.insert_below(b, above_entry=c)
        assert stack.get_render_list() == [a.component, b.component, c.component]


class TestOverlayLifecycle:
    """入栈即挂载 / 出栈不卸载：浮层实例跨开关复用安全，窗口销毁时统一卸载"""

    def test_insert_mounts_component(self):
        stack = ContentStack()
        comp = _MountableFake("a")
        stack.insert(ContentEntry(component=comp))
        assert comp._is_mounted is True
        assert comp.mount_calls == 1

    def test_push_mounts_component(self):
        stack = ContentStack()
        comp = _MountableFake("a")
        stack.push(comp, layer_name="dropdown")
        assert comp._is_mounted is True

    def test_insert_above_below_mount_component(self):
        stack = ContentStack()
        a = ContentEntry(component=_MountableFake("a"))
        c = ContentEntry(component=_MountableFake("c"))
        b = _MountableFake("b")
        stack.insert(a)
        stack.insert(c)
        stack.insert_above(ContentEntry(component=b), below_entry=a)
        assert b._is_mounted is True

        d = _MountableFake("d")
        stack.insert_below(ContentEntry(component=d), above_entry=c)
        assert d._is_mounted is True

    def test_pop_does_not_unmount(self):
        stack = ContentStack()
        comp = _MountableFake("a")
        stack.push(comp, layer_name="dropdown")
        stack.pop(comp)
        assert comp._is_mounted is True
        assert comp.unmount_calls == 0

    def test_remove_does_not_unmount(self):
        stack = ContentStack()
        comp = _MountableFake("a")
        entry = ContentEntry(component=comp)
        stack.insert(entry)
        stack.remove(entry)
        assert comp._is_mounted is True
        assert comp.unmount_calls == 0

    def test_clear_does_not_unmount(self):
        stack = ContentStack()
        comp = _MountableFake("a")
        stack.push(comp)
        stack.clear()
        assert comp._is_mounted is True

    def test_repush_after_pop_reuses_instance(self):
        stack = ContentStack()
        comp = _MountableFake("a")
        stack.push(comp)
        stack.pop(comp)
        stack.push(comp)
        assert stack.entry_count == 1
        assert comp.mount_calls == 1  # mount 幂等：复用实例不重复挂载


# ==================== Opaque 拦截 ====================


class TestOpaqueBlocking:
    def test_find_component_at_top_layer_hit(self):
        stack = ContentStack()
        top = ContentEntry(component=_FakeComponent("top"), opaque=False)
        stack.insert(top)
        result = stack.find_component_at(50, 50, lambda c, x, y: c.find_component_at(x, y))
        assert result is top.component

    def test_find_component_at_penetrates_non_opaque(self):
        stack = ContentStack()
        bottom = ContentEntry(component=_FakeComponent("bottom"), opaque=False)
        top = ContentEntry(component=_FakeComponent("top"), opaque=False)
        stack.insert(bottom)
        stack.insert(top)
        result = stack.find_component_at(50, 50, lambda c, x, y: None if c.name == "top" else c.find_component_at(x, y))
        assert result is bottom.component

    def test_find_component_at_blocked_by_opaque(self):
        stack = ContentStack()
        bottom = ContentEntry(component=_FakeComponent("bottom"), opaque=False)
        top = ContentEntry(component=_FakeComponent("top"), opaque=True)
        stack.insert(bottom)
        stack.insert(top)
        result = stack.find_component_at(50, 50, lambda c, x, y: None if c.name == "top" else c.find_component_at(x, y))
        assert result is None

    def test_find_component_at_opaque_hit(self):
        stack = ContentStack()
        top = ContentEntry(component=_FakeComponent("top"), opaque=True)
        stack.insert(top)
        result = stack.find_component_at(50, 50, lambda c, x, y: c.find_component_at(x, y))
        assert result is top.component

    def test_is_blocked_by_opaque(self):
        stack = ContentStack()
        bottom = ContentEntry(component=_FakeComponent("bottom"), opaque=False)
        modal = ContentEntry(component=_FakeComponent("modal"), opaque=True, layer_name="modal")
        stack.insert(bottom)
        stack.insert(modal)
        assert stack.is_blocked_by_opaque(bottom.component) is True
        assert stack.is_blocked_by_opaque(modal.component) is False

    def test_is_not_blocked_by_non_opaque(self):
        stack = ContentStack()
        bottom = ContentEntry(component=_FakeComponent("bottom"), opaque=False)
        tooltip = ContentEntry(component=_FakeComponent("tooltip"), opaque=False, layer_name="tooltip")
        stack.insert(bottom)
        stack.insert(tooltip)
        assert stack.is_blocked_by_opaque(bottom.component) is False

    def test_modal_blocks_background(self):
        stack = ContentStack()
        bg = ContentEntry(component=_FakeComponent("bg"), opaque=False)
        modal = ContentEntry(component=_FakeComponent("modal"), opaque=True, layer_name="modal")
        stack.insert(bg)
        stack.insert(modal)
        result = stack.find_component_at(50, 50, lambda c, x, y: c.find_component_at(x, y))
        assert result is modal.component
        result = stack.find_component_at(-1, -1, lambda c, x, y: c.find_component_at(x, y))
        assert result is None

    def test_tooltip_does_not_block_background(self):
        stack = ContentStack()
        bg = ContentEntry(component=_FakeComponent("bg"), opaque=False)
        tooltip = ContentEntry(component=_FakeComponent("tooltip"), opaque=False, layer_name="tooltip")
        stack.insert(bg)
        stack.insert(tooltip)
        result = stack.find_component_at(
            50, 50, lambda c, x, y: None if c.name == "tooltip" else c.find_component_at(x, y)
        )
        assert result is bg.component

    def test_invisible_entry_skipped(self):
        stack = ContentStack()
        invisible_comp = _FakeComponent("invisible", visible=False)
        bottom = ContentEntry(component=_FakeComponent("bottom"), opaque=False)
        top = ContentEntry(component=invisible_comp, opaque=True)
        stack.insert(bottom)
        stack.insert(top)
        result = stack.find_component_at(50, 50, lambda c, x, y: c.find_component_at(x, y))
        assert result is bottom.component

    def test_multiple_opaque_layers(self):
        stack = ContentStack()
        bg = ContentEntry(component=_FakeComponent("bg"), opaque=False)
        modal1 = ContentEntry(component=_FakeComponent("modal1"), opaque=True)
        modal2 = ContentEntry(component=_FakeComponent("modal2"), opaque=True)
        stack.insert(bg)
        stack.insert(modal1)
        stack.insert(modal2)
        result = stack.find_component_at(50, 50, lambda c, x, y: c.find_component_at(x, y))
        assert result is modal2.component
        result = stack.find_component_at(-1, -1, lambda c, x, y: c.find_component_at(x, y))
        assert result is None


# ==================== ContentStack push/pop 便捷方法 ====================


class TestContentStackPushPop:
    def test_push_creates_entry(self):
        stack = ContentStack()
        comp = _FakeComponent("modal")
        stack.push(comp, layer_name="modal")
        entry = stack.get_entry(comp)
        assert entry is not None
        assert entry.opaque is True
        assert entry.layer_name == "modal"

    def test_pop_removes_entry(self):
        stack = ContentStack()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        stack.pop(comp)
        assert stack.get_entry(comp) is None
        assert stack.entry_count == 0

    def test_push_get_render_list(self):
        stack = ContentStack()
        a = _FakeComponent("a")
        b = _FakeComponent("b")
        stack.push(a, layer_name="dropdown")
        stack.push(b, layer_name="modal")
        render_list = stack.get_render_list()
        assert a in render_list
        assert b in render_list

    def test_contains(self):
        stack = ContentStack()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        assert stack.contains(comp) is True
        stack.pop(comp)
        assert stack.contains(comp) is False

    def test_is_blocked_by_opaque(self):
        stack = ContentStack()
        bg = _FakeComponent("bg")
        modal = _FakeComponent("modal")
        stack.push(bg, layer_name="base")
        stack.push(modal, layer_name="modal")
        assert stack.is_blocked_by_opaque(bg) is True
        assert stack.is_blocked_by_opaque(modal) is False

    def test_move_to_front(self):
        stack = ContentStack()
        a = _FakeComponent("a")
        b = _FakeComponent("b")
        stack.push(a, layer_name="tooltip")
        stack.push(b, layer_name="tooltip")
        assert stack.get_render_list()[-1] is b
        stack.move_to_front(a)
        assert stack.get_render_list()[-1] is a

    def test_move_to_back(self):
        stack = ContentStack()
        a = _FakeComponent("a")
        b = _FakeComponent("b")
        stack.push(a, layer_name="tooltip")
        stack.push(b, layer_name="tooltip")
        stack.move_to_back(b)
        assert stack.get_render_list()[0] is b

    def test_clear(self):
        stack = ContentStack()
        stack.push(_FakeComponent("a"), layer_name="modal")
        stack.push(_FakeComponent("b"), layer_name="tooltip")
        stack.clear()
        assert stack.entry_count == 0
        assert stack.get_render_list() == []

    def test_entry_count(self):
        stack = ContentStack()
        assert stack.entry_count == 0
        stack.push(_FakeComponent("a"), layer_name="modal")
        assert stack.entry_count == 1
        stack.push(_FakeComponent("b"), layer_name="tooltip")
        assert stack.entry_count == 2

    def test_entries_property(self):
        stack = ContentStack()
        stack.push(_FakeComponent("a"), layer_name="modal")
        stack.push(_FakeComponent("b"), layer_name="tooltip")
        assert len(stack.entries) == 2

    def test_push_with_explicit_opaque(self):
        stack = ContentStack()
        comp = _FakeComponent("custom")
        stack.push(comp, layer_name="tooltip", opaque=True)
        entry = stack.get_entry(comp)
        assert entry.opaque is True

    def test_pop_nonexistent_no_error(self):
        stack = ContentStack()
        stack.pop(_FakeComponent("nonexistent"))

    def test_push_same_component_replaces(self):
        stack = ContentStack()
        comp = _FakeComponent("a")
        stack.push(comp, layer_name="tooltip")
        stack.push(comp, layer_name="modal")
        entry = stack.get_entry(comp)
        assert entry.layer_name == "modal"
        assert stack.entry_count == 1


# ==================== 内容区（base 分区） ====================


class TestContentRegion:
    """窗口内容区：base 条目恒在浮层区之下，插入/重排按分区归一化"""

    def test_add_content_creates_base_entry(self):
        stack = ContentStack()
        comp = _FakeComponent("root")
        stack.add_content(comp)
        entry = stack.get_entry(comp)
        assert entry is not None
        assert entry.is_content is True
        assert entry.layer_name == "base"
        assert entry.opaque is False

    def test_entry_is_content_property(self):
        assert ContentEntry(component=_FakeComponent("a"), layer_name="base").is_content is True
        assert ContentEntry(component=_FakeComponent("a"), layer_name="modal").is_content is False
        assert ContentEntry(component=_FakeComponent("a")).is_content is False

    def test_base_entry_opaque_forced_false(self):
        """内容区条目恒为非 opaque（即使显式传 True）"""
        entry = ContentEntry(component=_FakeComponent("a"), layer_name="base", opaque=True)
        assert entry.opaque is False

    def test_content_stays_below_overlays(self):
        stack = ContentStack()
        overlay = _FakeComponent("modal")
        stack.push(overlay, layer_name="modal")
        root = _FakeComponent("root")
        stack.add_content(root)
        assert stack.get_render_list() == [root, overlay]

    def test_add_content_inserts_at_content_tail(self):
        stack = ContentStack()
        a, b, c = _FakeComponent("a"), _FakeComponent("b"), _FakeComponent("c")
        modal = _FakeComponent("modal")
        stack.add_content(a)
        stack.add_content(c)
        stack.push(modal, layer_name="modal")
        stack.add_content(b, index=1)
        assert [e.component for e in stack.content_entries] == [a, b, c]
        assert stack.get_render_list() == [a, b, c, modal]

    def test_add_content_index_clamped_to_content_region(self):
        stack = ContentStack()
        a = _FakeComponent("a")
        modal = _FakeComponent("modal")
        stack.add_content(a)
        stack.push(modal, layer_name="modal")
        b = _FakeComponent("b")
        stack.add_content(b, index=99)  # 越界 → 内容区尾部
        assert [e.component for e in stack.content_entries] == [a, b]
        assert stack.get_render_list() == [a, b, modal]

    def test_push_base_layer_goes_to_content_region(self):
        stack = ContentStack()
        modal = _FakeComponent("modal")
        stack.push(modal, layer_name="modal")
        root = _FakeComponent("root")
        stack.push(root, layer_name="base")
        assert stack.get_entry(root).is_content is True
        assert stack.get_render_list() == [root, modal]

    def test_insert_overlay_clamped_above_content(self):
        stack = ContentStack()
        root = _FakeComponent("root")
        stack.add_content(root)
        other = _FakeComponent("other")
        stack.insert(ContentEntry(component=other, layer_name="tooltip"), index=0)
        assert stack.get_render_list() == [root, other]

    def test_insert_below_overlay_clamps_to_content_tail(self):
        stack = ContentStack()
        root = _FakeComponent("root")
        stack.add_content(root)
        overlay = _FakeComponent("overlay")
        stack.push(overlay, layer_name="tooltip")
        below = _FakeComponent("below")
        stack.insert_below(
            ContentEntry(component=below, layer_name="base"),
            above_entry=stack.get_entry(overlay),
        )
        assert [e.component for e in stack.content_entries] == [root, below]
        assert stack.get_render_list()[0] is root

    def test_move_to_back_clamps_to_region(self):
        """浮层移到"最后"= 浮层区底部，不会沉到内容区之下"""
        stack = ContentStack()
        root = _FakeComponent("root")
        stack.add_content(root)
        a, b = _FakeComponent("a"), _FakeComponent("b")
        stack.push(a, layer_name="tooltip")
        stack.push(b, layer_name="tooltip")
        stack.move_to_back(b)
        assert stack.get_render_list() == [root, b, a]

    def test_move_to_front_content_stays_in_content_region(self):
        stack = ContentStack()
        a, b = _FakeComponent("a"), _FakeComponent("b")
        modal = _FakeComponent("modal")
        stack.add_content(a)
        stack.add_content(b)
        stack.push(modal, layer_name="modal")
        stack.move_to_front(a)
        assert [e.component for e in stack.content_entries] == [b, a]
        assert stack.get_render_list() == [b, a, modal]

    def test_reorder_content_clamped(self):
        stack = ContentStack()
        a = _FakeComponent("a")
        modal = _FakeComponent("modal")
        stack.add_content(a)
        stack.push(modal, layer_name="modal")
        stack.reorder(a, new_index=5)
        assert [e.component for e in stack.content_entries] == [a]
        assert stack.get_render_list() == [a, modal]

    def test_content_and_overlay_entries_properties(self):
        stack = ContentStack()
        root = _FakeComponent("root")
        modal = _FakeComponent("modal")
        stack.add_content(root)
        stack.push(modal, layer_name="modal")
        assert [e.component for e in stack.content_entries] == [root]
        assert [e.component for e in stack.overlay_entries] == [modal]

    def test_pop_and_contains_cover_content(self):
        stack = ContentStack()
        root = _FakeComponent("root")
        stack.add_content(root)
        assert stack.contains(root) is True
        stack.pop(root)
        assert stack.contains(root) is False
        assert stack.entry_count == 0

    def test_add_content_replaces_existing_entry(self):
        """push 后再 add_content：条目从浮层区移入内容区（同组件单条目）"""
        stack = ContentStack()
        comp = _FakeComponent("comp")
        stack.push(comp, layer_name="modal")
        stack.add_content(comp)
        assert stack.entry_count == 1
        assert stack.get_entry(comp).is_content is True

    def test_is_blocked_by_opaque_for_content_component(self):
        stack = ContentStack()
        root = _FakeComponent("root")
        stack.add_content(root)
        assert stack.is_blocked_by_opaque(root) is False
        stack.push(_FakeComponent("modal"), layer_name="modal")
        assert stack.is_blocked_by_opaque(root) is True

    def test_hit_test_prioritizes_overlay_and_opaque_blocks_content(self):
        stack = ContentStack()
        root = _FakeComponent("root", visible=True)
        stack.add_content(root)

        def find_fn(comp, x, y):
            return comp.find_component_at(x, y)

        # 无浮层：命中内容区
        assert stack.find_component_at(50, 50, find_fn) is root

        # 非 opaque 浮层：命中优先；未命中 → 穿透到内容区
        tip = _FakeComponent("tip", visible=True)
        tip.width = tip.height = 10
        stack.push(tip, layer_name="tooltip")
        assert stack.find_component_at(5, 5, find_fn) is tip
        assert stack.find_component_at(50, 50, find_fn) is root

        # opaque 浮层未命中 → 阻止穿透（内容区不可命中）
        modal = _FakeComponent("modal", visible=True)
        modal.width = modal.height = 10
        stack.push(modal, layer_name="modal")
        assert stack.find_component_at(5, 5, find_fn) is modal
        assert stack.find_component_at(50, 50, find_fn) is None
