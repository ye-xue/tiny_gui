"""Portal / Overlay 等价性（O4.4）

- ``Portal`` 是 ``Overlay`` 的 0.7 兼容别名（实现/生命周期/context 一致）；
- child/layer 变化重入，无手工 ``content_stack.push`` 与 ``_pushed`` 状态机；
- context 作用域保留在调用方。
"""

from tiny_gui.core import create_context, use_context
from tiny_gui.ui import Column, Container, Overlay, Provider, Text, Window
from tiny_gui.ui.control_flow import Portal

CTX = create_context("default")


class _ContextProbe(Container):
    def __init__(self, **kwargs):
        super().__init__(width=20, height=20, **kwargs)
        self.ctx_value = None

    def on_mount(self):
        super().on_mount()
        self.ctx_value = use_context(CTX)


def _make_window(headless_runner, content=None):
    win = Window(title="portal-overlay", width=300, height=200, child=content)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


class TestEquivalence:
    def test_portal_is_overlay_subclass(self):
        assert issubclass(Portal, Overlay)

    def test_portal_and_overlay_use_same_host_adoption(self, headless_runner):
        portal_child = Container(width=20, height=20)
        overlay_child = Container(width=20, height=20)
        portal = Portal(child=portal_child, layer="tooltip")
        overlay = Overlay(layer="popover", child=overlay_child)
        win, runner = _make_window(headless_runner, Column(children=[portal, overlay]))
        runner.pump_frame()

        assert win.overlay_host.layer_for(portal_child).name == "tooltip"
        assert win.overlay_host.layer_for(overlay_child).name == "popover"
        assert portal._pushed is True
        assert portal_child.logical_parent is portal
        assert overlay_child.logical_parent is overlay

    def test_no_manual_content_stack_push(self, headless_runner, monkeypatch):
        """Portal 源码不再直接操作 ContentStack（走宿主 adopt）。"""
        import inspect

        from tiny_gui.ui.control_flow import portal as portal_module

        source = inspect.getsource(portal_module)
        assert "ContentStack" not in source  # 不直接依赖条目账本类型

        portal = Portal(child=Container(width=20, height=20), layer="modal")
        win, runner = _make_window(headless_runner, Column(children=[portal]))
        runner.pump_frame()

        child = portal.child
        assert child is not None
        assert win.overlay_host.is_overlay_component(child) is True
        assert portal._pushed is True


class TestReconfiguration:
    def test_layer_change_reuses_child(self, headless_runner):
        child = Container(width=20, height=20)
        portal = Portal(child=child, layer="dropdown")
        win, runner = _make_window(headless_runner, Column(children=[portal]))
        runner.pump_frame()

        portal.layer = "tooltip"
        runner.pump_frame()

        assert win.overlay_host.layer_for(child).name == "tooltip"
        assert win.content_stack.contains(child) is True

    def test_child_change_disposes_old_adopts_new(self, headless_runner):
        old = Container(width=20, height=20)
        portal = Portal(child=old, layer="tooltip")
        win, runner = _make_window(headless_runner, Column(children=[portal]))
        runner.pump_frame()

        new = Container(width=20, height=20)
        portal.child = new
        runner.pump_frame()

        assert win.overlay_host.layer_for(old) is None
        assert win.overlay_host.layer_for(new).name == "tooltip"

    def test_remount_readopts_same_child(self, headless_runner):
        child = Container(width=20, height=20)
        portal = Portal(child=child, layer="tooltip")
        win, runner = _make_window(headless_runner, Column(children=[portal]))
        runner.pump_frame()

        portal.unmount()
        assert portal._pushed is False
        portal.mount()
        runner.pump_frame()

        assert portal._pushed is True
        assert win.overlay_host.is_overlay_component(child) is True


class TestContext:
    def test_child_reads_provider_in_caller_scope(self, headless_runner):
        probe = _ContextProbe()
        portal = Portal(child=probe, layer="tooltip")
        page = Column(children=[Text("page"), portal])
        provider = Provider(context=CTX, value="from-page", child=lambda: page)
        _win, runner = _make_window(headless_runner, provider)
        runner.pump_frame()

        assert probe.ctx_value == "from-page"
