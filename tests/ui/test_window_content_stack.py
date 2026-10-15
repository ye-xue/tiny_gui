"""Window 内容栈（ContentStack）集成测试

窗口全部内容注册在内容栈：基础内容 → 内容区（base，``add_child`` 注册）；
浮层组件（``_overlay_layer_name`` 声明）挂载时自注册到浮层区。
渲染/命中/归因顺序以栈为唯一权威；_children（组件树）负责挂载/布局/生命周期。

覆盖：
- 子组件与内容栈条目的同步不变量（add/insert/replace/remove/clear/swap）
- 浮层组件只注册浮层区（不重复；挂载前以内容区兜底、挂载后自愈）
- find_component_at 单一路径：内容区参与命中、浮层优先、opaque 拦截
- _layer_dirty_reports 最内层归因：内容区 → BASE_LAYER、浮层 → 自身；
  内容条目不因浮层子树被误标（Dialog→Modal 场景，保浮层隔离收益）
- 渲染分区：_content_components / _overlay_components（视觉组集合不变）
"""

from tiny_gui.platform.rendering import BASE_LAYER
from tiny_gui.ui import Container, Text, Window
from tiny_gui.ui.feedback._overlay_base import _OverlayComponentBase


class _FloatingPanel(_OverlayComponentBase):
    """测试浮层：声明 modal 语义层，挂载时自注册到浮层区"""

    _overlay_layer_name = "modal"


def _make_window():
    return Window(title="content-stack", width=400, height=300)


# ==================== 子组件与条目同步（不变量） ====================


class TestContentEntrySync:
    def test_add_child_registers_content_entry(self):
        win = _make_window()
        root = Text("root")
        win.add_child(root)
        entry = win.content_stack.get_entry(root)
        assert entry is not None
        assert entry.is_content is True
        assert entry.layer_name == "base"

    def test_child_argument_registers_content_entry(self):
        root = Text("root")
        win = Window(title="t", width=100, height=100, child=root)
        entry = win.content_stack.get_entry(root)
        assert entry is not None and entry.is_content is True

    def test_insert_child_preserves_order(self):
        win = _make_window()
        a, b, c = Text("a"), Text("b"), Text("c")
        win.add_child(a)
        win.add_child(c)
        win.insert_child(1, b)
        assert [e.component for e in win.content_stack.content_entries] == [a, b, c]

    def test_remove_child_pops_entry(self):
        win = _make_window()
        root = Text("root")
        win.add_child(root)
        win.remove_child(root)
        assert win.content_stack.get_entry(root) is None

    def test_remove_child_at_pops_entry(self):
        win = _make_window()
        root = Text("root")
        win.add_child(root)
        win.remove_child_at(0)
        assert win.content_stack.get_entry(root) is None

    def test_replace_child_keeps_position(self):
        win = _make_window()
        a, b, c = Text("a"), Text("b"), Text("c")
        win.add_child(a)
        win.add_child(b)
        win.add_child(c)
        new_b = Text("b2")
        win.replace_child(b, new_b)
        assert [e.component for e in win.content_stack.content_entries] == [a, new_b, c]
        assert win.content_stack.get_entry(b) is None

    def test_clear_children_clears_entries(self):
        win = _make_window()
        win.add_child(Text("a"))
        win.add_child(Text("b"))
        win.clear_children()
        assert win.content_stack.entry_count == 0

    def test_swap_children_swaps_entry_order(self):
        win = _make_window()
        a, b = Text("a"), Text("b")
        win.add_child(a)
        win.add_child(b)
        win.swap_children(0, 1)
        assert [e.component for e in win.content_stack.content_entries] == [b, a]

    def test_invariant_every_child_has_single_entry(self):
        """不变量：每个窗口子组件都有且仅有一个条目"""
        win = _make_window()
        win.add_child(Text("a"))
        win.add_child(_FloatingPanel())
        win.add_child(Text("c"))
        for child in win._children:
            assert win.content_stack.get_entry(child) is not None
        comps = [e.component for e in win.content_stack.entries]
        assert len(comps) == 3
        assert len({id(c) for c in comps}) == 3


# ==================== 浮层注册路由 ====================


class TestFloatingRegistration:
    def test_floating_child_registers_overlay_only(self, headless_runner):
        win = _make_window()
        headless_runner(win)
        panel = _FloatingPanel()
        win.add_child(panel)

        entry = win.content_stack.get_entry(panel)
        assert entry is not None and entry.is_content is False
        assert entry.layer_name == "modal"
        assert win.content_stack.content_entries == []
        assert panel in win._children

    def test_floating_added_before_mount_settles_after_mount(self, headless_runner):
        win = _make_window()
        panel = _FloatingPanel()
        win.add_child(panel)
        # 窗口未挂载：浮层尚未自注册，暂以内容区条目兜底
        assert win.content_stack.get_entry(panel) is not None

        headless_runner(win)  # 挂载 → 浮层自注册替换兜底条目

        entry = win.content_stack.get_entry(panel)
        assert entry is not None and entry.is_content is False
        assert entry.layer_name == "modal"
        assert win.content_stack.entry_count == 1

    def test_pushed_overlay_then_add_child_no_duplicate(self, headless_runner):
        """先 push 后 add_child：组件只保留一条条目"""
        win = _make_window()
        headless_runner(win)
        panel = Container(width=10, height=10)
        win.content_stack.push(panel, layer_name="tooltip")
        win.add_child(panel)

        entries = [e for e in win.content_stack.entries if e.component is panel]
        assert len(entries) == 1
        assert entries[0].is_content is False


# ==================== 命中测试（单一路径） ====================


class TestHitTest:
    def test_content_entry_participates(self, headless_runner):
        win = _make_window()
        root = Container(width=200, height=100, child=Text("root"))
        win.add_child(root)
        runner = headless_runner(win)
        runner.pump_frame()

        assert win.find_component_at(10, 10) is not win  # 命中内容区子树
        assert win.find_component_at(350, 250) is win  # 内容区外 → 窗口自身

    def test_overlay_priority_and_opaque_blocking(self, headless_runner):
        win = _make_window()
        root = Container(width=400, height=300)
        win.add_child(root)
        runner = headless_runner(win)
        runner.pump_frame()

        # 非 opaque 浮层：命中优先；未命中穿透到内容区
        tip = Container(width=50, height=50, child=Text("tip"))
        win.add_child(tip)
        win.content_stack.push(tip, layer_name="tooltip")
        win._needs_layout = True
        runner.pump_frame()
        assert win.find_component_at(10, 10) is not win
        assert win.find_component_at(100, 100) is not None  # 穿透命中 root

        # opaque 浮层未命中 → 阻止穿透（内容区不可命中）
        loader = Container(width=50, height=50)
        win.add_child(loader)
        win.content_stack.push(loader, layer_name="loading")
        win._needs_layout = True
        runner.pump_frame()
        assert win.find_component_at(100, 100) is None


# ==================== 视觉组归因（最内层条目） ====================


class TestDirtyAttribution:
    def test_content_component_maps_to_base_layer(self, headless_runner):
        text = Text("hello")
        win = Window(title="t", width=400, height=300, child=text)
        runner = headless_runner(win)
        runner.pump_frame()

        reports = win._layer_dirty_reports(text)
        assert len(reports) == 1
        token, rect = reports[0]
        assert token == BASE_LAYER
        assert rect is not None and rect.width > 0  # 已布局：脏区可靠

    def test_overlay_subtree_maps_to_own_group(self, headless_runner):
        win = _make_window()
        root = Container(width=400, height=300)
        win.add_child(root)
        runner = headless_runner(win)
        runner.pump_frame()

        panel = Container(width=50, height=50, child=Text("tip"))
        win.add_child(panel)
        win.content_stack.push(panel, layer_name="tooltip")
        win._needs_layout = True
        runner.pump_frame()

        inner = panel._children[0]
        reports = win._layer_dirty_reports(inner)
        assert len(reports) == 1
        assert reports[0][0] is panel  # 浮层独立视觉组

    def test_content_entry_not_marked_for_overlay_subtree(self, headless_runner):
        """Dialog→Modal 场景：浮层子树只归因浮层，内容条目不被误标脏。

        内容区条目（模拟 Dialog）位于浮层条目（模拟 Modal）祖先链上方；
        归因必须取最内层条目，否则浮层内动画会连带 BASE_LAYER 重绘，
        破坏分层隔离收益。
        """
        win = _make_window()
        dialog_like = Container(width=400, height=300)
        win.add_child(dialog_like)
        runner = headless_runner(win)
        runner.pump_frame()

        modal_like = Container(width=400, height=300, child=Text("m"))
        dialog_like.add_child(modal_like)  # 树内挂载在内容子树下
        win.content_stack.push(modal_like, layer_name="modal")
        win._needs_layout = True
        runner.pump_frame()

        inner = modal_like._children[0]
        reports = win._layer_dirty_reports(inner)
        tokens = [token for token, _rect in reports]
        assert tokens == [modal_like]
        assert BASE_LAYER not in tokens


# ==================== 渲染分区（视觉组集合不变） ====================


class TestRenderPartition:
    def test_content_and_overlay_split(self, headless_runner):
        win = _make_window()
        root = Text("root")
        win.add_child(root)
        runner = headless_runner(win)
        runner.pump_frame()

        panel = Container(width=10, height=10)
        win.add_child(panel)
        win.content_stack.push(panel, layer_name="tooltip")

        assert win._content_components() == [root]
        assert win._overlay_components() == [panel]

    def test_hidden_overlay_kept_for_surface_reuse(self, headless_runner):
        win = _make_window()
        win.add_child(Text("root"))
        runner = headless_runner(win)
        runner.pump_frame()

        panel = Container(width=10, height=10)
        win.add_child(panel)
        win.content_stack.push(panel, layer_name="tooltip")
        panel.visible = False

        assert win._overlay_components() == [panel]

    def test_hidden_content_filtered(self, headless_runner):
        win = _make_window()
        root = Text("root")
        win.add_child(root)
        runner = headless_runner(win)
        runner.pump_frame()

        root.visible = False
        assert win._content_components() == []


# ==================== 生命周期 ====================


class _MountTracker(_OverlayComponentBase):
    """记录 mount/unmount 次数的浮层（stack-only 条目生命周期）"""

    _overlay_layer_name = "tooltip"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.mount_calls = 0
        self.unmount_calls = 0

    def on_mount(self):
        self.mount_calls += 1
        super().on_mount()

    def on_unmount(self):
        self.unmount_calls += 1
        super().on_unmount()


class TestLifecycle:
    def test_detached_stack_entry_unmounted_on_window_unmount(self):
        win = _make_window()
        tracker = _MountTracker()
        win.content_stack.push(tracker, layer_name="tooltip")
        assert tracker.mount_calls == 1

        win.unmount()
        assert tracker.unmount_calls == 1

    def test_content_child_unmounted_via_tree(self, headless_runner):
        win = _make_window()
        root = Text("root")
        win.add_child(root)
        headless_runner(win)
        assert root._is_mounted is True

        win.unmount()
        assert root._is_mounted is False
        # 内容条目保留（与 _children 镜像）：重新挂载后可继续使用
        assert win.content_stack.get_entry(root) is not None

    def test_close_clears_content_stack(self, headless_runner):
        win = _make_window()
        win.add_child(Text("root"))
        runner = headless_runner(win)
        runner.pump_frame()

        win.close()
        assert win.content_stack.entry_count == 0
