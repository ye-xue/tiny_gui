"""OverlayManager / BaseLayer / OverlayLayer 单元测试

覆盖 C 方案核心不变量：
- manager 是 Window 唯一直接子组件，自身与层均 tight 窗口；
- 层内子组件收到 loose 窗口约束并定位 (0, 0)；
- 每 entry 一层，视觉组 / 绘制 / 命中顺序 = 栈序；
- barrier 三态命中与按 layer index 的焦点遮挡；
- 隐藏层复用、窗口 resize 重布局、全树卸载；
- Dialog→Modal 单层单绘。
"""

from tiny_gui.platform.rendering import BASE_LAYER
from tiny_gui.ui import BoxConstraints, Component, Container, Text, Window


class _Probe(Component):
    """记录收到的约束与实际绘制次数的最小叶子组件。"""

    def __init__(self, preferred=(10, 10), **kwargs):
        super().__init__(**kwargs)
        self._preferred = preferred
        self.constraints = []
        self.paint_count = 0
        self.unmount_count = 0

    def layout(self, constraints: BoxConstraints):
        self.constraints.append(
            (
                constraints.min_width,
                constraints.max_width,
                constraints.min_height,
                constraints.max_height,
            )
        )
        self.width, self.height = constraints.constrain(*self._preferred)
        return (self.width, self.height)

    def render(self, context):
        self.paint_count += 1

    def on_unmount(self):
        self.unmount_count += 1


def _make_window(headless_runner, width=320, height=240):
    win = Window(title="manager", width=width, height=height)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


class TestManagerConstraints:
    def test_manager_and_layers_are_tight_to_window(self, headless_runner):
        win, runner = _make_window(headless_runner)
        manager = win.overlay_manager
        assert win._children == [manager]

        content = _Probe()
        win.add_child(content)
        panel = _Probe()
        win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()

        for node in (manager, manager.base_layer, manager.layer_for(panel)):
            assert (node.width, node.height) == (win.width, win.height)
            assert (node.offset_x, node.offset_y) == (0, 0)

    def test_layer_children_receive_loose_window_constraints(self, headless_runner):
        win, runner = _make_window(headless_runner)
        content = _Probe(preferred=(50, 40))
        win.add_child(content)
        panel = _Probe(preferred=(60, 30))
        win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()

        for probe in (content, panel):
            min_w, max_w, min_h, max_h = probe.constraints[-1]
            assert (min_w, min_h) == (0, 0)
            assert (max_w, max_h) == (win.width, win.height)
            assert (probe.offset_x, probe.offset_y) == (0, 0)

    def test_resize_relayouts_all_layers(self, headless_runner):
        win, runner = _make_window(headless_runner)
        manager = win.overlay_manager
        content = _Probe()
        win.add_child(content)
        panel = _Probe()
        win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()

        runner.resize(500, 400)
        runner.pump_frame()

        assert (manager.width, manager.height) == (500, 400)
        assert (manager.base_layer.width, manager.base_layer.height) == (500, 400)
        layer = manager.layer_for(panel)
        assert (layer.width, layer.height) == (500, 400)
        for probe in (content, panel):
            _min_w, max_w, _min_h, max_h = probe.constraints[-1]
            assert (max_w, max_h) == (500, 400)


class TestLayerOrder:
    def test_visual_layers_follow_push_order(self, headless_runner):
        win, runner = _make_window(headless_runner)
        manager = win.overlay_manager

        first = _Probe()
        second = _Probe()
        win.show_overlay(first, layer="tooltip")
        win.show_overlay(second, layer="tooltip")
        runner.pump_frame()

        tokens = [token for token, _layer in manager.visual_layers()]
        assert tokens[0] == BASE_LAYER
        assert tokens[1:] == [manager.layer_for(first), manager.layer_for(second)]

    def test_z_order_follows_stack_after_reorder(self, headless_runner):
        win, runner = _make_window(headless_runner)
        manager = win.overlay_manager
        content = _Probe()
        win.add_child(content)
        first = _Probe()
        second = _Probe()
        win.show_overlay(first, layer="tooltip")
        win.show_overlay(second, layer="tooltip")
        runner.pump_frame()

        # 覆盖层从上到下命中的是栈顶组件
        assert win.find_component_at(5, 5) is second
        win.content_stack.move_to_front(first)
        assert win.find_component_at(5, 5) is first
        # 层序 = 栈序（从底到顶）
        assert [t for t, _l in manager.visual_layers()][1:] == [
            manager.layer_for(second),
            manager.layer_for(first),
        ]


class TestHitTriState:
    def test_barrier_blocks_penetration(self, headless_runner):
        win, runner = _make_window(headless_runner)
        content = Container(width=320, height=240)
        win.add_child(content)
        panel = Container(width=100, height=100)
        win.show_overlay(panel, layer="modal")
        runner.pump_frame()

        # 命中浮层 → 返回组件
        assert win.find_component_at(10, 10) is panel
        # barrier 未命中 → 阻断（None）
        assert win.find_component_at(200, 200) is None

    def test_non_barrier_miss_falls_through_to_content(self, headless_runner):
        win, runner = _make_window(headless_runner)
        content = Container(width=320, height=240)
        win.add_child(content)
        panel = Container(width=100, height=100)
        win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()

        assert win.find_component_at(10, 10) is panel
        assert win.find_component_at(200, 200) is content

    def test_everything_missed_returns_window_fallback(self, headless_runner):
        win, _runner = _make_window(headless_runner)
        assert win.find_component_at(10, 10) is win


class TestFocusBlockingByLayerIndex:
    def test_content_blocked_by_any_visible_barrier(self, headless_runner):
        win, runner = _make_window(headless_runner)
        content = Text("content")
        win.add_child(content)
        modal = Container(width=50, height=50)
        win.show_overlay(modal, layer="modal")
        runner.pump_frame()

        assert win.content_stack.is_blocked_by_opaque(content) is True
        # 浮层自身不被自己的 barrier 遮挡
        assert win.content_stack.is_blocked_by_opaque(modal) is False

    def test_overlay_blocked_only_by_layers_above(self, headless_runner):
        win, _runner = _make_window(headless_runner)
        content = Text("content")
        win.add_child(content)
        lower = Container(width=50, height=50)
        middle = Container(width=50, height=50)
        upper = Container(width=50, height=50)
        win.show_overlay(lower, layer="tooltip")
        win.show_overlay(middle, layer="tooltip")
        win.show_overlay(upper, layer="modal")

        assert win.content_stack.is_blocked_by_opaque(lower) is True
        assert win.content_stack.is_blocked_by_opaque(middle) is True
        assert win.content_stack.is_blocked_by_opaque(upper) is False


class TestHiddenLayerLifecycle:
    def test_pop_hides_and_repush_reuses_same_layer(self, headless_runner):
        win, runner = _make_window(headless_runner)
        manager = win.overlay_manager
        panel = _Probe()
        win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()
        layer = manager.layer_for(panel)
        assert layer.child is panel

        win.hide_overlay(panel)
        runner.pump_frame()
        assert panel.visible is False
        assert manager.layer_for(panel) is layer
        assert manager.visual_layers() == [(BASE_LAYER, manager.base_layer)]

        win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()
        assert manager.layer_for(panel) is layer
        assert panel.visible is True

    def test_window_unmount_unmounts_hidden_layers(self, headless_runner):
        win, runner = _make_window(headless_runner)
        content = _Probe()
        win.add_child(content)
        panel = _Probe()
        win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()

        win.hide_overlay(panel)
        assert panel.visible is False

        win.unmount()
        assert content.unmount_count == 1
        assert panel.unmount_count == 1
        assert win.content_stack.entry_count == 0


class TestDialogModalSingleLayer:
    def test_dialog_modal_has_exactly_one_layer(self, headless_runner):
        from tiny_gui.ui import Dialog

        win, runner = _make_window(headless_runner)
        dialog = Dialog.info("提示", "内容")
        runner.pump_frame()

        manager = win.overlay_manager
        modal = dialog._modal
        assert manager.layer_for(modal) is not None
        layers = [layer for _token, layer in manager.visual_layers()]
        assert layers.count(manager.layer_for(modal)) == 1
        # Dialog 控制器自身是 0×0 内容组件，不承载 Modal
        assert manager.layer_for(dialog) is None

        dialog.hide()
        runner.pump_frame()
        # 隐藏但保留层（可再次显示）
        assert manager.layer_for(modal) is not None
