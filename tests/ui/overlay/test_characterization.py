"""浮层行为基线（O0.2 characterization）

目的：在 O0–O4 的破坏性重构期间锁定**当前行为**，让每一步都能回答「行为没变」。
本文件只使用既有公开入口（``Window.show_overlay`` / ``hide_overlay`` /
``dispose_overlay`` / ``content_stack`` / ``overlay_manager``），**不改生产代码**。

行为 → 权威用例（前者为本文件，后者为已存在的用例）：

| 行为 | 用例 |
|:---|:---|
| z 序（入栈 / 重排） | ``TestOrderBaseline``、``test_overlay_manager.TestLayerOrder`` |
| barrier 三态命中 | ``test_overlay_manager.TestHitTriState`` |
| 焦点遮挡（按层序） | ``test_overlay_manager.TestFocusBlockingByLayerIndex``、``TestOrderBaseline`` |
| 点击外部关闭 | ``TestOutsideDismissBaseline``、``test_overlay_placement.TestOutsidePress`` |
| owner 级联销毁 | ``TestOwnerCascadeBaseline``、``tests/ui/test_overlay_owner_lifecycle.py`` |
| placement 四方向 / 翻转 / 夹取 | ``test_overlay_placement.TestResolvePosition`` / ``TestPlacementLayout`` |
| 出栈复用 / dispose | ``TestRetainedLayerBaseline``、``test_overlay_manager.TestHiddenLayerLifecycle`` |
| Message / Notification / Dialog 生命周期 | ``TestLifecycleBaseline``、``tests/ui/feedback/test_message.py`` 等 |
| DComp 视觉组与脏区归因 | ``tests/ui/test_window_layers.py``（类标记 characterization） |
| 声明即占层（现状） | ``TestDeclaredOverlayBaseline``（O1.3 改为惰性 adopt，此用例将翻转） |

O5 迁移约定：本文件用例断言的都是「语义」而非实现细节，迁移到新 API 时只替换
``content_stack`` / ``overlay_manager`` / ``show_overlay`` 等入口，不断言新行为。
"""

import pytest

from tiny_gui.core.events import EventType
from tiny_gui.platform.rendering import BASE_LAYER
from tiny_gui.ui import BoxConstraints, Column, Component, Container, Dialog, Message, Text, Window
from tiny_gui.ui.feedback._overlay_base import _OverlayComponentBase

pytestmark = pytest.mark.characterization


class _Probe(Component):
    """最小叶子：固定首选尺寸，记录绘制/卸载次数与外点关闭回调。"""

    def __init__(self, preferred=(100, 100), **kwargs):
        super().__init__(**kwargs)
        self._preferred = preferred
        self.paint_count = 0
        self.unmount_count = 0
        self.outside_presses = []

    def layout(self, constraints: BoxConstraints):
        self.width, self.height = constraints.constrain(*self._preferred)
        return (self.width, self.height)

    def render(self, context):
        self.paint_count += 1

    def on_unmount(self):
        self.unmount_count += 1

    def _on_overlay_outside_press(self, x, y):
        self.outside_presses.append((x, y))
        self.visible = False
        self.request_layout()


class _DeclaredPanel(_OverlayComponentBase):
    """声明式浮层：``default_layer`` 的 v0.7.0 等价物（类属性 + 挂载自注册）。"""

    _overlay_layer_name = "modal"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.visible = False


def _make_window(headless_runner, width=320, height=240):
    win = Window(title="characterization", width=width, height=height)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


def _layers_in_visual_order(win):
    """当前帧视觉组里的层（不含 BASE_LAYER），按 z 序（底 → 顶）。"""
    return [layer for token, layer in win.overlay_manager.visual_layers() if token is not BASE_LAYER]


# ==================== z 序 ====================


class TestOrderBaseline:
    def test_stack_order_is_visual_and_hit_order(self, headless_runner):
        win, runner = _make_window(headless_runner)
        first = _Probe()
        second = _Probe()
        win.show_overlay(first, layer="tooltip")
        win.show_overlay(second, layer="tooltip")
        runner.pump_frame()

        # 同一命名层：一个视觉组 token，层内子序 = 层内 z 序
        layer = win.overlay_manager.layer_for(first)
        assert win.overlay_manager.layer_for(second) is layer
        assert _layers_in_visual_order(win) == [layer]
        assert layer.children == [first, second]
        assert win.find_component_at(5, 5) is second
        assert win.overlays == (first, second)

        win.content_stack.move_to_front(first)
        assert layer.children == [second, first]
        assert win.find_component_at(5, 5) is first
        assert win.overlays == (second, first)

    def test_z_authority_is_host_layer_children(self, headless_runner):
        """**O1.2 基线**：z 序 = 宿主层顺序 + 层内子节点顺序。

        ``content_stack`` 仅作为过渡期元数据账本与层内排序输入；
        视觉顺序 / 命中顺序只读宿主树。
        """
        win, runner = _make_window(headless_runner)
        first = _Probe()
        second = _Probe()
        win.show_overlay(first, layer="tooltip")
        win.show_overlay(second, layer="tooltip")
        runner.pump_frame()

        manager = win.overlay_manager
        layer = manager.layer_for(first)
        band_order_before = [child.name for child in manager._children if hasattr(child, "name")]

        win.content_stack.move_to_front(first)

        entries = [entry.component for entry in win.content_stack.entries]
        assert entries == [second, first]
        # 层内子序跟随（z 序唯一来源 = 宿主树）
        assert layer.children == [second, first]
        # 命名层顺序（band）不因条目重排改变
        assert [child.name for child in manager._children if hasattr(child, "name")] == band_order_before


# ==================== 出栈复用 / dispose ====================


class TestRetainedLayerBaseline:
    def test_hide_retains_layer_and_reopen_reuses_it(self, headless_runner):
        win, runner = _make_window(headless_runner)
        panel = _Probe()
        win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()
        layer = win.overlay_manager.layer_for(panel)
        assert layer is not None and layer.child is panel

        win.overlay_host.release(panel)
        runner.pump_frame()

        # 出栈 = 隐藏并保留层与实例（不 unmount、不重建）
        assert panel.visible is False
        assert panel.unmount_count == 0
        assert win.overlay_manager.layer_for(panel) is layer
        assert win.overlays == ()

        win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()

        assert panel.visible is True
        assert win.overlay_manager.layer_for(panel) is layer
        assert win.overlays == (panel,)

    def test_hidden_layer_excluded_from_visuals_hit_and_focus(self, headless_runner):
        win, runner = _make_window(headless_runner)
        content = Text("content")
        win.add_child(content)
        modal = _Probe()
        win.show_overlay(modal, layer="modal")
        runner.pump_frame()

        assert win.content_stack.is_blocked_by_opaque(content) is True

        win.overlay_host.release(modal)
        runner.pump_frame()

        # 隐藏但保留的层不参与绘制/命中/焦点遮挡
        assert _layers_in_visual_order(win) == []
        assert win.find_component_at(5, 5) is not modal
        assert win.content_stack.is_blocked_by_opaque(content) is False

    def test_dispose_unmounts_and_removes_layer(self, headless_runner):
        win, runner = _make_window(headless_runner)
        panel = _Probe()
        win.show_overlay(panel, layer="tooltip")
        runner.pump_frame()

        win.overlay_host.dispose(panel)

        assert win.overlay_manager.layer_for(panel) is None
        assert win.content_stack.contains(panel) is False
        assert panel.unmount_count == 1
        assert panel._is_mounted is False
        assert panel.parent is None


# ==================== owner 级联 ====================


class TestOwnerCascadeBaseline:
    def test_owner_unmount_disposes_active_and_retained_overlays(self, headless_runner):
        win, runner = _make_window(headless_runner)
        page = Column(children=[Text("page")])
        win.add_child(page)
        runner.pump_frame()

        active = _DeclaredPanel()
        retained = _DeclaredPanel()
        page.add_child(active)
        page.add_child(retained)
        active.show()
        retained.show()
        win.overlay_host.release(retained)  # 出栈但保留层

        assert active.logical_parent is page
        assert win.content_stack.contains(active) is True
        assert win.content_stack.contains(retained) is False
        assert win.overlay_manager.layer_for(retained) is not None

        win.remove_child(page)  # 声明者卸载

        for panel in (active, retained):
            assert win.content_stack.contains(panel) is False
            assert win.overlay_manager.layer_for(panel) is None
            assert panel._is_mounted is False


# ==================== 惰性采用（O1.3） ====================


class TestDeclaredOverlayBaseline:
    def test_declared_but_hidden_overlay_does_not_occupy_layer(self, headless_runner):
        """O1.3：``_OverlayComponentBase`` 挂载不建层，首次 ``show()`` 才 adopt。

        声明但从未显示的浮层不占层、不参与栈/命中；show 后才出现在层内。
        """
        win, runner = _make_window(headless_runner)
        page = Column(children=[Text("page")])
        win.add_child(page)
        runner.pump_frame()

        panel = _DeclaredPanel()
        page.add_child(panel)  # 挂载（未 show）
        runner.pump_frame()

        assert panel.visible is False
        assert win.overlay_manager.layer_for(panel) is None
        assert win.content_stack.contains(panel) is False
        assert win.find_component_at(5, 5) is not panel

        panel.show()
        runner.pump_frame()

        layer = win.overlay_manager.layer_for(panel)
        assert layer is not None and layer.name == "modal"
        assert win.content_stack.contains(panel) is True
        assert win.find_component_at(5, 5) is panel


# ==================== 点击外部关闭 ====================


class TestOutsideDismissBaseline:
    def test_outside_press_consumed_and_component_notified(self, headless_runner):
        win, runner = _make_window(headless_runner)
        content = Container(width=320, height=240)
        content_events = []
        content.on(EventType.MOUSE_DOWN, lambda event: content_events.append("down"))
        win.add_child(content)
        panel = _Probe(preferred=(120, 80))
        win.show_overlay(panel, layer="tooltip", dismiss_on_outside_click=True)
        runner.pump_frame()

        runner.dispatch_mouse(EventType.MOUSE_DOWN, 200, 200)

        assert panel.outside_presses == [(200, 200)]
        assert panel.visible is False
        assert content_events == []  # 事件被消费，不落到内容区

    def test_inside_press_is_not_dismissed(self, headless_runner):
        win, runner = _make_window(headless_runner)
        content = Container(width=320, height=240)
        win.add_child(content)
        panel = _Probe(preferred=(120, 80))
        win.show_overlay(panel, layer="tooltip", dismiss_on_outside_click=True)
        runner.pump_frame()

        runner.dispatch_mouse(EventType.MOUSE_DOWN, 10, 10)

        assert panel.outside_presses == []
        assert panel.visible is True


# ==================== Message / Notification / Dialog 生命周期 ====================


class TestLifecycleBaseline:
    def test_message_show_queue_and_layer_lifecycle(self, headless_runner):
        win, runner = _make_window(headless_runner)
        message = Message(max_count=2, duration=10_000_000)
        win.add_child(message)
        runner.pump_frame()

        # 兼容行为（O1.3）：默认可见的容器型浮层随挂载采用（服务化在 O3.2）
        layer = win.overlay_manager.layer_for(message)
        assert layer is not None and layer.name == "message"

        first_id = message.show("第一条")
        message.show("第二条")
        third_id = message.show("第三条")
        runner.pump_frame()

        # 队列语义：max_count=2，第三条进入等待队列
        assert len(message.active_messages) == 2
        assert len(message.pending_messages) == 1
        assert message.pending_messages[0]["id"] == third_id
        assert win.content_stack.contains(message) is True

        message.close(first_id)
        message.hide()  # 宿主隐藏：层保留、实例复用
        runner.pump_frame()

        assert message.visible is False
        assert win.overlay_manager.layer_for(message) is layer
        # 组件级 hide 只切可见性，栈条目仍在（出栈请用 hide_overlay）
        assert win.overlays == (message,)
        assert win.find_component_at(5, 5) is win

    def test_dialog_info_uses_single_modal_layer_and_hide_retains_it(self, headless_runner):
        win, runner = _make_window(headless_runner)

        dialog = Dialog.info("提示", "内容")
        runner.pump_frame()

        modal = dialog._modal
        assert modal is not None
        layer = win.overlay_manager.layer_for(modal)
        assert layer is not None
        # Dialog 是 0×0 控制器，不承载浮层
        assert win.overlay_manager.layer_for(dialog) is None
        assert _layers_in_visual_order(win) == [layer]
        assert dialog.is_open() is True

        dialog.hide()
        runner.pump_frame()

        # 隐藏保留层与实例（可再次 show），不再参与命中
        assert win.overlay_manager.layer_for(modal) is layer
        assert win.overlays == (modal,)  # 组件级 hide 不改变栈成员
        assert win.find_component_at(5, 5) is not modal

        dialog.show()
        runner.pump_frame()
        assert win.overlay_manager.layer_for(modal) is layer
        assert win.find_component_at(5, 5) is modal
