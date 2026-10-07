"""Window 分层渲染协作测试（层机制由渲染器统一管理）

验证「窗口层只做组件→视觉组归因与声明，渲染器（平台层）自管层机制」：
- supports_layers=False（默认单层渲染器）：零分层开销，行为与原路径一致
- supports_layers=True：
  * 帧首声明视觉组列表（自底向上 base + 浮层栈序），干净帧不绘制任何组
  * 浮层内组件 repaint 仅上报浮层 token；base 组件 repaint 仅上报 base
  * 布局帧由渲染器全量标记（mark_all_layers_dirty）
  * 结构变化（浮层增/删）由声明列表驱动渲染器收敛
  * 绘制期间（_painting）的请求挂起且脏标记仍上报渲染器
"""

from tiny_gui.platform.headless import HeadlessGraphicsContext, HeadlessRenderer
from tiny_gui.platform.rendering import BASE_LAYER
from tiny_gui.ui import Container, Text, Transform, Window


class LayeredHeadlessRenderer(HeadlessRenderer):
    """分层协议测试桩：模拟渲染器内部层管理（帧首 diff + 脏状态快照）"""

    supports_layers = True

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.declared_tokens = []  # 最近一次 begin_layered_frame 收到的 token 列表
        self.frames = []  # 每帧实际绘制的 token 列表
        self.present_count = 0
        self.dirty_marks = []  # mark_layer_dirty 调用记录 [(hwnd, token)]
        self.all_dirty_calls = 0
        self._known = set()
        self._pending = {}
        self._dirty = set()
        self._all_dirty = False
        self._frame_tokens = []
        self._layer_contexts = {}

    def mark_layer_dirty(self, window_handle, layer_token, rect=None):
        self.dirty_marks.append((window_handle, layer_token, rect))
        self._dirty.add(layer_token)

    def mark_all_layers_dirty(self, window_handle):
        self.all_dirty_calls += 1
        self._all_dirty = True

    def begin_layered_frame(self, window_handle, layer_tokens):
        tokens = list(layer_tokens)
        self.declared_tokens = tokens
        for token in tokens:
            if token not in self._known:
                self._pending[token] = True  # 新建组首绘
        self._known = set(tokens)
        for token in list(self._pending):
            if token not in self._known:
                del self._pending[token]  # 已移除组
        if self._all_dirty:
            for token in tokens:
                self._pending[token] = True
            self._all_dirty = False
        for token in self._dirty:
            if token in self._known:
                self._pending[token] = True
        self._dirty.clear()

    def should_paint_layer(self, window_handle, layer_token):
        return bool(self._pending.get(layer_token, False))

    def begin_paint_layer(self, window_handle, layer_token):
        self._frame_tokens.append(layer_token)
        context = self._layer_contexts.get(layer_token)
        if context is None:
            context = HeadlessGraphicsContext()
            self._layer_contexts[layer_token] = context
        context.reset()
        return context

    def end_paint_layer(self, window_handle, layer_token, context):
        self._pending[layer_token] = False

    def end_layered_frame(self, window_handle):
        self.present_count += 1
        self.frames.append(list(self._frame_tokens))
        self._frame_tokens = []

    def layer_context(self, layer_token) -> HeadlessGraphicsContext:
        return self._layer_contexts[layer_token]


def _make_layered_window(headless_runner):
    """构造带分层测试渲染器的 Window（含一个 base 子组件）。"""
    renderer = LayeredHeadlessRenderer(width=320, height=240)
    text = Text("hello")
    win = Window(title="layers", width=320, height=240, child=text, renderer=renderer)
    runner = headless_runner(win)
    return win, runner, renderer, text


def _add_overlay(win, runner, content_text):
    """向窗口添加一个 Modal 风格浮层（窗口子组件 + 栈注册），并驱动一帧布局。"""
    overlay = Container(child=Text(content_text), width=100, height=50)
    win.add_child(overlay)
    win.overlay_stack.push(overlay, layer_name="modal")
    win._needs_layout = True  # 真实场景由 show()/request_layout 触发
    runner.pump_frame()
    return overlay


class TestLayeredWindowRendering:
    def test_initial_frame_declares_and_paints_base(self, headless_runner):
        win, runner, renderer, _text = _make_layered_window(headless_runner)
        runner.pump_frame()

        assert renderer.declared_tokens == [BASE_LAYER]
        assert renderer.frames[-1] == [BASE_LAYER]
        assert renderer.present_count == 1
        assert "hello" in renderer.layer_context(BASE_LAYER).texts()

    def test_clean_frame_paints_nothing(self, headless_runner):
        _win, runner, renderer, _text = _make_layered_window(headless_runner)
        runner.pump_frame()
        runner.pump_frame()
        # 无任何变更：所有组干净，帧只做声明/提呈（干净组由合成器复用表面）
        assert renderer.frames[-1] == []
        assert renderer.present_count == 2

    def test_overlay_insert_declares_new_group(self, headless_runner):
        win, runner, renderer, _text = _make_layered_window(headless_runner)
        runner.pump_frame()

        overlay = _add_overlay(win, runner, "popup")

        # 声明列表含新浮层（自底向上：base 在前，栈序在后）
        assert renderer.declared_tokens == [BASE_LAYER, overlay]
        # 布局帧全量重绘：base + 浮层
        assert set(renderer.frames[-1]) == {BASE_LAYER, overlay}
        assert "popup" in renderer.layer_context(overlay).texts()

    def test_dirty_overlay_marks_and_paints_only_its_group(self, headless_runner):
        win, runner, renderer, _text = _make_layered_window(headless_runner)
        runner.pump_frame()
        overlay = _add_overlay(win, runner, "popup")

        renderer.frames.clear()
        overlay._children[0].request_repaint()

        # 归因到浮层 token 并上报渲染器（附带脏区提示）
        hwnd, token, rect = renderer.dirty_marks[-1]
        assert (hwnd, token) == (win.hwnd, overlay)
        assert rect is not None and rect.x == 0 and rect.y == 0 and rect.width > 0
        runner.pump_frame()
        assert renderer.frames[-1] == [overlay]  # base 未参与绘制

    def test_dirty_base_marks_and_paints_only_base(self, headless_runner):
        win, runner, renderer, text = _make_layered_window(headless_runner)
        runner.pump_frame()
        _add_overlay(win, runner, "popup")

        renderer.frames.clear()
        text.request_repaint()

        hwnd, token, rect = renderer.dirty_marks[-1]
        assert (hwnd, token) == (win.hwnd, BASE_LAYER)
        assert rect is not None and rect.width > 0 and rect.height > 0
        runner.pump_frame()
        assert renderer.frames[-1] == [BASE_LAYER]  # 浮层未参与绘制

    def test_layout_frame_marks_all_groups(self, headless_runner):
        win, runner, renderer, text = _make_layered_window(headless_runner)
        runner.pump_frame()
        overlay = _add_overlay(win, runner, "popup")

        renderer.frames.clear()
        all_dirty_before = renderer.all_dirty_calls
        text.text = "changed"

        runner.pump_frame()
        assert renderer.all_dirty_calls == all_dirty_before + 1
        assert set(renderer.frames[-1]) == {BASE_LAYER, overlay}

    def test_overlay_removal_converges_by_declaration(self, headless_runner):
        win, runner, renderer, _text = _make_layered_window(headless_runner)
        runner.pump_frame()
        overlay = _add_overlay(win, runner, "popup")
        overlay.request_repaint()

        win.overlay_stack.pop(overlay)
        renderer.frames.clear()
        runner.pump_frame()

        # 声明列表收敛为 [base]；被移除组不再绘制（base 干净 → 本帧不绘制任何组）
        assert renderer.declared_tokens == [BASE_LAYER]
        assert renderer.frames[-1] == []

    def test_repaint_during_paint_defers_and_reports(self, headless_runner):
        win, runner, renderer, text = _make_layered_window(headless_runner)
        runner.pump_frame()
        overlay = _add_overlay(win, runner, "popup")

        # 模拟绘制周期内请求：挂起补帧标记 + 脏标记仍上报渲染器
        win._painting = True
        try:
            overlay._children[0].request_repaint()
            text.request_repaint()
        finally:
            win._painting = False

        assert win._pending_repaint is True
        reported = [token for _hwnd, token, _rect in renderer.dirty_marks]
        assert overlay in reported and BASE_LAYER in reported

        runner.pump_frame()
        assert set(renderer.frames[-1]) == {BASE_LAYER, overlay}

    def test_repaint_reports_damage_rect(self, headless_runner):
        """组件 repaint 附带脏区提示（组件在层内的绘制范围，逻辑像素）"""
        _win, runner, renderer, text = _make_layered_window(headless_runner)
        runner.pump_frame()

        text.request_repaint()
        _hwnd, token, rect = renderer.dirty_marks[-1]
        assert token == BASE_LAYER
        assert rect is not None
        assert rect.x == 0 and rect.y == 0
        assert rect.width > 0 and rect.height > 0

    def test_layout_request_reports_full_layer(self, headless_runner):
        """布局请求可能移动任意内容：脏区提示为整组（None）"""
        _win, runner, renderer, text = _make_layered_window(headless_runner)
        runner.pump_frame()

        text.text = "changed"  # 触发 request_layout → 整组失效
        _hwnd, token, rect = renderer.dirty_marks[-1]
        assert token == BASE_LAYER
        assert rect is None

    def test_transform_ancestor_falls_back_to_full_layer(self, headless_runner):
        """路径上存在绘制期变换（Transform）时，布局坐标不可靠 → 整组"""
        renderer = LayeredHeadlessRenderer(width=320, height=240)
        inner = Text("wrapped")
        win = Window(
            title="layers", width=320, height=240, child=Transform(dx=5, dy=5, child=inner), renderer=renderer
        )
        runner = headless_runner(win)
        runner.pump_frame()

        inner.request_repaint()
        _hwnd, token, rect = renderer.dirty_marks[-1]
        assert token == BASE_LAYER
        assert rect is None


class TestSingleLayerZeroOverhead:
    def test_default_headless_renderer_has_no_layer_bookkeeping(self, headless_window):
        win, runner = headless_window
        runner.pump_frame()

        assert win.renderer.supports_layers is False
        assert not hasattr(win, "_dirty_layers")
        assert not hasattr(win.renderer, "dirty_marks")
