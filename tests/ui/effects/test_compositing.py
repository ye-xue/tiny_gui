"""测试合成层静态修饰组件"""

from tiny_gui.ui.core import BoxConstraints, Component
from tiny_gui.ui.effects import ClipRect, Opacity, Transform


class _MockChild(Component):
    def __init__(self, preferred_w=50, preferred_h=50):
        super().__init__()
        self._pref_w = preferred_w
        self._pref_h = preferred_h
        self.render_calls = 0
        self.render_ctx = None

    def get_preferred_size(self):
        return (self._pref_w, self._pref_h)

    def layout(self, constraints: BoxConstraints):
        self._intrinsic_size = constraints.constrain(self._pref_w, self._pref_h)
        self.width, self.height = self._intrinsic_size
        return self._intrinsic_size

    def render(self, ctx, bg_rect=None):
        self.render_calls += 1
        self.render_ctx = ctx


class _MockGraphicsContext:
    def __init__(self):
        self.operations = []
        self._saved = 0
        self._restored = 0
        self._opacity = 1.0

    def save(self):
        self.operations.append("save")
        self._saved += 1

    def restore(self):
        self.operations.append("restore")
        self._restored += 1

    def set_opacity(self, value):
        self.operations.append(("set_opacity", value))
        self._opacity = value

    def translate(self, dx, dy):
        self.operations.append(("translate", dx, dy))

    def rotate(self, angle, cx, cy):
        self.operations.append(("rotate", angle, cx, cy))

    def scale(self, sx, sy):
        self.operations.append(("scale", sx, sy))

    def save_clip(self):
        self.operations.append("save_clip")

    def clip_rect(self, x, y, w, h):
        self.operations.append(("clip_rect", x, y, w, h))

    def restore_clip(self):
        self.operations.append("restore_clip")


class TestOpacity:
    def test_default_state(self):
        op = Opacity()
        assert op.opacity == 1.0
        assert op._child is None

    def test_custom_opacity(self):
        op = Opacity(opacity=0.5)
        assert op.opacity == 0.5

    def test_opacity_clamped_low(self):
        op = Opacity(opacity=-0.5)
        assert op.opacity == 0.0

    def test_opacity_clamped_high(self):
        op = Opacity(opacity=2.0)
        assert op.opacity == 1.0

    def test_has_child(self):
        child = _MockChild()
        op = Opacity(opacity=0.5, child=child)
        assert op._child is child
        assert child.parent is op

    def test_get_preferred_size_from_child(self):
        child = _MockChild(120, 80)
        op = Opacity(opacity=0.5, child=child)
        assert op.get_preferred_size() == (120, 80)

    def test_get_preferred_size_no_child(self):
        op = Opacity(opacity=0.5)
        assert op.get_preferred_size() == (0, 0)

    def test_layout_constrains_child(self):
        child = _MockChild(100, 60)
        op = Opacity(opacity=0.5, child=child)
        constraints = BoxConstraints(min_width=0, max_width=200, min_height=0, max_height=200)
        op.layout(constraints)
        assert child.width == 100
        assert child.height == 60

    def test_render_no_child(self):
        op = Opacity(opacity=0.5)
        ctx = _MockGraphicsContext()
        op.render(ctx)

    def test_render_opacity_zero_skips_child(self):
        child = _MockChild()
        op = Opacity(opacity=0.0, child=child)
        ctx = _MockGraphicsContext()
        op.render(ctx)
        assert child.render_calls == 0

    def test_render_opacity_one_passthrough(self):
        child = _MockChild()
        op = Opacity(opacity=1.0, child=child)
        ctx = _MockGraphicsContext()
        op.render(ctx)
        assert child.render_calls == 1
        assert "save" not in ctx.operations

    def test_render_opacity_partial(self):
        child = _MockChild()
        op = Opacity(opacity=0.4, child=child)
        ctx = _MockGraphicsContext()
        op.render(ctx)
        assert child.render_calls == 1
        assert ctx.operations[:2] == ["save", ("set_opacity", 0.4)]
        assert ctx.operations[-1] == "restore"


class TestTransform:
    def test_default_state(self):
        tr = Transform()
        assert tr.dx == 0.0
        assert tr.dy == 0.0
        assert tr.rotation == 0.0
        assert tr.scale_x == 1.0
        assert tr.scale_y == 1.0
        assert tr._child is None

    def test_custom_params(self):
        tr = Transform(dx=10, dy=20, rotation=45, scale_x=1.5, scale_y=2.0)
        assert tr.dx == 10
        assert tr.dy == 20
        assert tr.rotation == 45
        assert tr.scale_x == 1.5
        assert tr.scale_y == 2.0

    def test_has_child(self):
        child = _MockChild()
        tr = Transform(dx=5, dy=5, child=child)
        assert tr._child is child
        assert child.parent is tr

    def test_get_preferred_size_from_child(self):
        child = _MockChild(200, 100)
        tr = Transform(child=child)
        assert tr.get_preferred_size() == (200, 100)

    def test_get_preferred_size_no_child(self):
        tr = Transform()
        assert tr.get_preferred_size() == (0, 0)

    def test_layout_constrains_child(self):
        child = _MockChild(150, 90)
        tr = Transform(child=child)
        constraints = BoxConstraints(min_width=0, max_width=300, min_height=0, max_height=300)
        tr.layout(constraints)
        assert child.width == 150
        assert child.height == 90

    def test_render_no_child(self):
        tr = Transform(dx=10, dy=10)
        ctx = _MockGraphicsContext()
        tr.render(ctx)

    def test_render_translate_only(self):
        child = _MockChild()
        tr = Transform(dx=15, dy=25, child=child)
        tr._intrinsic_size = (50, 50)
        ctx = _MockGraphicsContext()
        tr.render(ctx)
        assert child.render_calls == 1
        assert ("translate", 15, 25) in ctx.operations

    def test_render_rotate_only(self):
        child = _MockChild()
        tr = Transform(rotation=90, child=child)
        tr._intrinsic_size = (100, 60)
        ctx = _MockGraphicsContext()
        tr.render(ctx)
        assert child.render_calls == 1
        assert any(op[0] == "rotate" for op in ctx.operations)

    def test_render_rotate_center_at_origin_when_unpositioned(self):
        # 未定位时（self.x=self.y=0），旋转中心 = 本地中心 (w/2, h/2)
        child = _MockChild()
        tr = Transform(rotation=45, child=child)
        tr._intrinsic_size = (100, 60)
        ctx = _MockGraphicsContext()
        tr.render(ctx)
        rotate_ops = [op for op in ctx.operations if op[0] == "rotate"]
        assert len(rotate_ops) == 1
        assert rotate_ops[0] == ("rotate", 45, 50, 30)

    def test_render_rotate_center_uses_window_position(self):
        # 关键回归：子组件以绝对窗口坐标绘制，旋转中心必须用窗口坐标，
        # 即 (self.x + w/2, self.y + h/2)，否则枢轴会落在窗口左上角附近
        child = _MockChild()
        tr = Transform(rotation=30, child=child)
        tr._intrinsic_size = (110, 44)
        tr.x = 250
        tr.y = 300
        ctx = _MockGraphicsContext()
        tr.render(ctx)
        rotate_ops = [op for op in ctx.operations if op[0] == "rotate"]
        assert len(rotate_ops) == 1
        # 中心 = (250 + 55, 300 + 22)
        assert rotate_ops[0] == ("rotate", 30, 305, 322)

    def test_render_scale_only(self):
        child = _MockChild()
        tr = Transform(scale_x=1.5, scale_y=2.0, child=child)
        tr._intrinsic_size = (50, 50)
        ctx = _MockGraphicsContext()
        tr.render(ctx)
        assert child.render_calls == 1
        assert ("scale", 1.5, 2.0) in ctx.operations

    def test_render_scale_center_uses_window_position(self):
        # 缩放同样需围绕组件窗口坐标中心，否则会以窗口原点为枢轴飞出
        child = _MockChild()
        tr = Transform(scale_x=1.3, scale_y=1.3, child=child)
        tr._intrinsic_size = (110, 44)
        tr.x = 250
        tr.y = 300
        ctx = _MockGraphicsContext()
        tr.render(ctx)
        ops = ctx.operations
        # 期望序列：translate(cx,cy) → scale → translate(-cx,-cy)
        # cx = 250 + 55 = 305, cy = 300 + 22 = 322
        assert ("translate", 305, 322) in ops
        assert ("scale", 1.3, 1.3) in ops
        assert ("translate", -305, -322) in ops
        scale_idx = ops.index(("scale", 1.3, 1.3))
        assert ops[scale_idx - 1] == ("translate", 305, 322)
        assert ops[scale_idx + 1] == ("translate", -305, -322)

    def test_render_combined_transform(self):
        child = _MockChild()
        tr = Transform(dx=10, dy=20, rotation=30, scale_x=1.2, scale_y=1.2, child=child)
        tr._intrinsic_size = (100, 100)
        ctx = _MockGraphicsContext()
        tr.render(ctx)
        assert child.render_calls == 1
        assert ctx.operations[0] == "save"
        assert ctx.operations[-1] == "restore"

    def test_render_no_transform_passthrough(self):
        child = _MockChild()
        tr = Transform(child=child)
        tr._intrinsic_size = (50, 50)
        ctx = _MockGraphicsContext()
        tr.render(ctx)
        assert child.render_calls == 1
        assert ctx.operations == ["save", "restore"]


class TestClipRect:
    def test_default_state(self):
        cr = ClipRect()
        assert cr._child is None

    def test_has_child(self):
        child = _MockChild()
        cr = ClipRect(child=child)
        assert cr._child is child
        assert child.parent is cr

    def test_get_preferred_size_from_child(self):
        child = _MockChild(300, 200)
        cr = ClipRect(child=child)
        assert cr.get_preferred_size() == (300, 200)

    def test_get_preferred_size_no_child(self):
        cr = ClipRect()
        assert cr.get_preferred_size() == (0, 0)

    def test_layout_constrains_child(self):
        child = _MockChild(200, 120)
        cr = ClipRect(child=child)
        constraints = BoxConstraints(min_width=0, max_width=400, min_height=0, max_height=400)
        cr.layout(constraints)
        assert child.width == 200
        assert child.height == 120

    def test_render_no_child(self):
        cr = ClipRect()
        ctx = _MockGraphicsContext()
        cr.render(ctx)

    def test_render_clips_and_renders_child(self):
        child = _MockChild()
        cr = ClipRect(child=child)
        cr.x, cr.y = 0, 0
        cr.width, cr.height = 100, 60
        cr._intrinsic_size = (100, 60)
        ctx = _MockGraphicsContext()
        cr.render(ctx)
        assert child.render_calls == 1
        assert ctx.operations[0] == "save_clip"
        assert ctx.operations[1] == ("clip_rect", 0, 0, 100, 60)
        assert ctx.operations[-1] == "restore_clip"
