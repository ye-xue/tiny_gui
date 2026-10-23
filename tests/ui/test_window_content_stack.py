"""Window 浮层宿主（OverlayHost / C 方案）集成测试

模型：
- ``Window._children == [OverlayManager]``（管理器是唯一直接子组件）；
- 内容组件挂在 ``manager.base_layer``（BaseLayer）下；
- 每个浮层条目由 ``OverlayManager`` 持有独立 ``OverlayLayer``，组件是层的子组件；
- ``ContentStack`` 只记录浮层顺序/barrier；``push`` 建层并挂载，``pop`` 隐藏保留，
  ``dispose`` 卸载层子树并移除。

覆盖：
- 内容区：add/insert/remove/replace/clear/swap 只操作 BaseLayer 组件树
- 浮层：入栈即建层挂载、参与布局、命中优先、barrier 拦截
- 生命周期：pop 隐藏不卸载、dispose 卸载、窗口卸载统一清理
- 视觉组归因：内容 → BASE_LAYER、浮层子树 → 该条目的 OverlayLayer
- 渲染分区：内容区 / 浮层区（视觉组集合不变）
"""

from tiny_gui.platform.rendering import BASE_LAYER
from tiny_gui.ui import Container, OverlayHandle, OverlayHost, Text, Window
from tiny_gui.ui.feedback._overlay_base import _OverlayComponentBase
from tiny_gui.ui.overlay import BaseLayer, OverlayLayer, OverlayManager


class _FloatingPanel(_OverlayComponentBase):
    """测试浮层：声明 modal 语义层，挂载时自注册到浮层栈"""

    _overlay_layer_name = "modal"


def _make_window():
    return Window(title="content-stack", width=400, height=300)


# ==================== 管理器是窗口唯一直接子组件 ====================


class TestManagerRoot:
    def test_window_implements_overlay_host_protocol(self):
        win = _make_window()
        assert isinstance(win, OverlayHost)

    def test_window_has_single_manager_child(self):
        win = _make_window()
        manager = win.overlay_manager
        assert isinstance(manager, OverlayManager)
        assert win._children == [manager]
        assert manager.parent is win
        assert manager.stack is win.content_stack

    def test_manager_owns_base_layer(self):
        win = _make_window()
        manager = win.overlay_manager
        assert isinstance(manager.base_layer, BaseLayer)
        assert manager.base_layer.parent is manager
        assert manager.base_layer in manager._children


# ==================== 内容区：BaseLayer 组件树是唯一权威 ====================


class TestContentTree:
    def test_add_child_does_not_create_stack_entry(self):
        win = _make_window()
        manager = win.overlay_manager
        root = Text("root")
        win.add_child(root)
        assert win.content_stack.get_entry(root) is None
        assert win.content_stack.entry_count == 0
        assert manager.content_components() == [root]
        assert root.parent is manager.base_layer

    def test_child_argument_is_content_child(self):
        root = Text("root")
        win = Window(title="t", width=100, height=100, child=root)
        manager = win.overlay_manager
        assert win.content_stack.get_entry(root) is None
        assert manager.content_components() == [root]
        assert root.parent is manager.base_layer

    def test_insert_child_preserves_content_order(self):
        win = _make_window()
        a, b, c = Text("a"), Text("b"), Text("c")
        win.add_child(a)
        win.add_child(c)
        win.insert_child(1, b)
        assert win.overlay_manager.content_components() == [a, b, c]

    def test_insert_child_skips_overlay_children(self, headless_runner):
        win = _make_window()
        a, b = Text("a"), Text("b")
        win.add_child(a)
        win.add_child(b)
        runner = headless_runner(win)
        runner.pump_frame()

        overlay = Container(width=10, height=10)
        win.content_stack.push(overlay, layer_name="tooltip")
        c = Text("c")
        win.insert_child(1, c)
        assert win.overlay_manager.content_components() == [a, c, b]
        assert win.overlay_manager.is_overlay_component(overlay)

    def test_remove_child_disposes_overlay(self):
        win = _make_window()
        overlay = Container(width=10, height=10)
        win.content_stack.push(overlay, layer_name="tooltip")
        assert win.content_stack.contains(overlay)

        win.remove_child(overlay)
        assert not win.content_stack.contains(overlay)
        assert win.overlay_manager.is_overlay_component(overlay) is False
        assert overlay.parent is None

    def test_clear_children_clears_stack_and_tree(self):
        win = _make_window()
        manager = win.overlay_manager
        win.add_child(Text("a"))
        overlay = Container(width=10, height=10)
        win.content_stack.push(overlay, layer_name="tooltip")
        win.clear_children()
        assert win.children == []
        assert manager.content_components() == []
        assert manager.active_overlay_components() == []
        assert win.content_stack.entry_count == 0

    def test_swap_children_only_affects_content(self):
        win = _make_window()
        a, b = Text("a"), Text("b")
        win.add_child(a)
        win.add_child(b)
        win.swap_children(0, 1)
        assert win.overlay_manager.content_components() == [b, a]


# ==================== 浮层：入栈即建层挂载 ====================


class TestOverlayAsTreeChild:
    def test_push_adds_overlay_to_manager_tree(self, headless_runner):
        win = _make_window()
        manager = win.overlay_manager
        win.add_child(Container(width=400, height=300))
        runner = headless_runner(win)
        runner.pump_frame()

        panel = Container(width=50, height=50, child=Text("tip"))
        win.content_stack.push(panel, layer_name="tooltip")

        layer = manager.layer_for(panel)
        assert isinstance(layer, OverlayLayer)
        assert panel.parent is layer
        assert layer.child is panel
        assert layer.parent is manager
        assert layer in manager._children
        assert win._children == [manager]
        assert win.content_stack.contains(panel)
        assert manager.active_overlay_components() == [panel]
        assert manager.content_components() != [panel]

    def test_overlay_layer_is_tight_to_window(self, headless_runner):
        win = _make_window()
        manager = win.overlay_manager
        runner = headless_runner(win)
        runner.pump_frame()

        panel = Container(width=50, height=40)
        win.content_stack.push(panel, layer_name="tooltip")
        runner.pump_frame()

        layer = manager.layer_for(panel)
        assert (layer.width, layer.height) == (win.width, win.height)
        assert (layer.offset_x, layer.offset_y) == (0, 0)
        # 层内组件 loose 布局并落在 (0, 0)：坐标系与重构前一致
        assert (panel.width, panel.height) == (50, 40)
        assert (panel.offset_x, panel.offset_y) == (0, 0)

    def test_floating_child_self_registers_on_mount(self, headless_runner):
        win = _make_window()
        manager = win.overlay_manager
        runner = headless_runner(win)
        runner.pump_frame()

        panel = _FloatingPanel()
        win.add_child(panel)
        runner.pump_frame()

        entry = win.content_stack.get_entry(panel)
        assert entry is not None and entry.layer_name == "modal"
        assert panel.parent is manager.layer_for(panel)
        assert manager.content_components() == []
        assert manager.active_overlay_components() == [panel]

    def test_nested_component_promoted_to_overlay_is_reparented(self, headless_runner):
        """普通组件经 push 提升为浮层：从旧父组件摘下，避免内容区二次绘制。"""
        win = _make_window()
        manager = win.overlay_manager
        root = Container(width=400, height=300)
        panel = Container(width=50, height=50)
        root.add_child(panel)
        win.add_child(root)
        runner = headless_runner(win)
        runner.pump_frame()
        assert panel in root._children

        win.content_stack.push(panel, layer_name="tooltip")
        assert panel.parent is manager.layer_for(panel)
        assert panel not in root._children
        assert manager.active_overlay_components() == [panel]

    def test_repush_reuses_hidden_layer(self, headless_runner):
        win = _make_window()
        manager = win.overlay_manager
        runner = headless_runner(win)
        runner.pump_frame()

        panel = Container(width=10, height=10)
        win.content_stack.push(panel, layer_name="tooltip")
        layer = manager.layer_for(panel)
        win.content_stack.pop(panel)
        assert panel.parent is layer  # 层保留，实例可复用
        assert manager.is_overlay_component(panel)
        assert panel.visible is False

        win.content_stack.push(panel, layer_name="popover")
        assert manager.layer_for(panel) is layer
        assert panel.visible is True
        assert win.content_stack.entry_count == 1
        assert win.content_stack.get_entry(panel).layer_name == "popover"

    def test_dispose_removes_overlay_layer(self, headless_runner):
        win = _make_window()
        manager = win.overlay_manager
        runner = headless_runner(win)
        runner.pump_frame()

        panel = Container(width=10, height=10)
        win.content_stack.push(panel, layer_name="tooltip")
        layer = manager.layer_for(panel)
        win.content_stack.dispose(panel)

        assert manager.layer_for(panel) is None
        assert manager.is_overlay_component(panel) is False
        assert layer not in manager._children
        assert panel not in layer._children
        assert panel.parent is None
        assert panel._is_mounted is False
        assert win.content_stack.entry_count == 0

    def test_show_overlay_handle(self, headless_runner):
        win = _make_window()
        manager = win.overlay_manager
        runner = headless_runner(win)
        runner.pump_frame()

        panel = Container(width=10, height=10)
        handle = win.show_overlay(panel, layer="tooltip")
        assert isinstance(handle, OverlayHandle)
        assert handle.is_open is True
        assert win.overlays == (panel,)

        handle.close()
        assert handle.is_open is False
        assert panel.visible is False
        assert manager.is_overlay_component(panel) is True

        handle.dispose()
        assert manager.is_overlay_component(panel) is False
        assert panel.parent is None


# ==================== 命中测试 ====================


class TestHitTest:
    def test_content_tree_hit(self, headless_runner):
        win = _make_window()
        root = Container(width=200, height=100, child=Text("root"))
        win.add_child(root)
        runner = headless_runner(win)
        runner.pump_frame()

        assert win.find_component_at(10, 10) is not win
        assert win.find_component_at(350, 250) is win

    def test_overlay_priority_and_barrier(self, headless_runner):
        win = _make_window()
        root = Container(width=400, height=300)
        win.add_child(root)
        runner = headless_runner(win)
        runner.pump_frame()

        # 非 barrier 浮层：命中优先；未命中穿透到内容区
        tip = Container(width=50, height=50, child=Text("tip"))
        win.content_stack.push(tip, layer_name="tooltip")
        win._needs_layout = True
        runner.pump_frame()
        assert win.find_component_at(10, 10) is not win
        assert win.find_component_at(100, 100) is not None

        # barrier 浮层未命中 → 阻止穿透（内容区不可命中）
        loader = Container(width=50, height=50)
        win.content_stack.push(loader, layer_name="loading")
        win._needs_layout = True
        runner.pump_frame()
        assert win.find_component_at(100, 100) is None

    def test_focus_blocked_by_barrier(self, headless_runner):
        win = _make_window()
        root = Container(width=400, height=300)
        win.add_child(root)
        runner = headless_runner(win)
        runner.pump_frame()

        assert win.content_stack.is_blocked_by_opaque(root) is False
        modal = Container(width=10, height=10, child=Text("inside"))
        win.content_stack.push(modal, layer_name="modal")
        assert win.content_stack.is_blocked_by_opaque(root) is True
        # 浮层子树内的组件属于该浮层，不被浮层自身的 barrier 挡住
        assert win.content_stack.is_blocked_by_opaque(modal._children[0]) is False


# ==================== 视觉组归因 ====================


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
        assert rect is not None and rect.width > 0

    def test_overlay_subtree_maps_to_own_layer(self, headless_runner):
        win = _make_window()
        manager = win.overlay_manager
        root = Container(width=400, height=300)
        win.add_child(root)
        runner = headless_runner(win)
        runner.pump_frame()

        panel = Container(width=50, height=50, child=Text("tip"))
        win.content_stack.push(panel, layer_name="tooltip")
        win._needs_layout = True
        runner.pump_frame()

        layer = manager.layer_for(panel)
        inner = panel._children[0]
        reports = win._layer_dirty_reports(inner)
        assert len(reports) == 1
        assert reports[0][0] is layer

    def test_content_component_not_marked_for_overlay_subtree(self, headless_runner):
        """树内后代浮层：只归因该浮层的 OverlayLayer，不误标 BASE_LAYER。"""
        win = _make_window()
        manager = win.overlay_manager
        content = Container(width=400, height=300)
        win.add_child(content)
        runner = headless_runner(win)
        runner.pump_frame()

        modal_like = Container(width=400, height=300, child=Text("m"))
        content.add_child(modal_like)
        win.content_stack.push(modal_like, layer_name="modal")
        win._needs_layout = True
        runner.pump_frame()

        layer = manager.layer_for(modal_like)
        inner = modal_like._children[0]
        tokens = [token for token, _rect in win._layer_dirty_reports(inner)]
        assert tokens == [layer]
        assert BASE_LAYER not in tokens


# ==================== 渲染分区 ====================


class TestRenderPartition:
    def test_content_and_overlay_split(self, headless_runner):
        win = _make_window()
        manager = win.overlay_manager
        root = Text("root")
        win.add_child(root)
        runner = headless_runner(win)
        runner.pump_frame()

        panel = Container(width=10, height=10)
        win.content_stack.push(panel, layer_name="tooltip")

        assert manager.content_components() == [root]
        assert manager.active_overlay_components() == [panel]
        assert win.children == [root, panel]

    def test_hidden_overlay_kept_for_surface_reuse(self, headless_runner):
        win = _make_window()
        manager = win.overlay_manager
        win.add_child(Text("root"))
        runner = headless_runner(win)
        runner.pump_frame()

        panel = Container(width=10, height=10)
        win.content_stack.push(panel, layer_name="tooltip")
        panel.visible = False

        # 仍在栈中（参与顺序/命中协议，但渲染与布局跳过）
        assert manager.active_overlay_components() == [panel]

    def test_hidden_content_kept_in_manager_tree(self, headless_runner):
        win = _make_window()
        manager = win.overlay_manager
        root = Text("root")
        win.add_child(root)
        headless_runner(win).pump_frame()

        root.visible = False
        # 管理器保留实例（重新显示可复用），布局/绘制按 visible 跳过
        assert manager.content_components() == [root]
        assert win.children == [root]


# ==================== 生命周期 ====================


class _MountTracker(_OverlayComponentBase):
    """记录 mount/unmount 次数的浮层"""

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
    def test_pop_then_window_unmount_still_unmounts(self, headless_runner):
        win = _make_window()
        runner = headless_runner(win)
        runner.pump_frame()

        tracker = _MountTracker()
        win.content_stack.push(tracker, layer_name="tooltip")
        assert tracker.mount_calls == 1
        win.content_stack.pop(tracker)
        assert tracker.visible is False

        win.unmount()
        assert tracker.unmount_calls == 1

    def test_push_before_window_mount_then_unmount(self):
        win = _make_window()
        tracker = _MountTracker()
        win.content_stack.push(tracker, layer_name="tooltip")
        assert tracker.mount_calls == 1

        win.unmount()
        assert tracker.unmount_calls == 1

    def test_dispose_unmounts_immediately(self, headless_runner):
        win = _make_window()
        runner = headless_runner(win)
        runner.pump_frame()

        tracker = _MountTracker()
        win.content_stack.push(tracker, layer_name="tooltip")
        win.content_stack.dispose(tracker)
        assert tracker.unmount_calls == 1
        assert tracker.parent is None

    def test_window_unmount_unmounts_content_tree(self, headless_runner):
        win = _make_window()
        root = Text("root")
        win.add_child(root)
        headless_runner(win)
        assert root._is_mounted is True

        win.unmount()
        assert root._is_mounted is False

    def test_close_clears_content_stack(self, headless_runner):
        win = _make_window()
        win.add_child(Text("root"))
        runner = headless_runner(win)
        runner.pump_frame()

        win.close()
        assert win.content_stack.entry_count == 0
