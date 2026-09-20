"""视口剔除（viewport culling）与 paint_bounds 测试。

覆盖：
- 窗口外的叶子组件不绘制；窗口内正常绘制
- 剔除保守余量内（紧贴边界外）仍绘制
- 容器始终递归（子组件可溢出父容器边界）
- Transform 平移进视口的子树不被误剔除
- paint_bounds 默认值；Shadow / Transform / Badge 的溢出扩展
- Window 在绘制期间设置可见区、帧结束后清理
"""

import pytest

from tiny_gui.ui import Badge, Column, Container, SizedBox, Text, Transform, Window
from tiny_gui.ui.effects import Shadow


class TestLeafCulling:
    def test_off_screen_leaf_not_painted(self, headless_runner):
        win = Window(
            title="T",
            width=200,
            height=100,
            child=Column(
                children=[
                    Text(text="visible-leaf"),
                    SizedBox(height=500),
                    Text(text="offscreen-leaf"),
                ]
            ),
        )
        runner = headless_runner(win)
        ctx = runner.pump_frame()

        assert "visible-leaf" in ctx.texts()
        assert "offscreen-leaf" not in ctx.texts()

    def test_leaf_within_margin_still_painted(self, headless_runner):
        # y = 140，窗口高 100，超出但在 64px 保守余量内 → 仍绘制
        win = Window(
            title="T",
            width=200,
            height=100,
            child=Column(children=[SizedBox(height=140), Text(text="margin-leaf")]),
        )
        runner = headless_runner(win)
        ctx = runner.pump_frame()

        assert "margin-leaf" in ctx.texts()

    def test_tall_column_culls_off_screen_rows(self, headless_runner):
        win = Window(
            title="T",
            width=200,
            height=100,
            child=Column(children=[Text(text=f"row{i}") for i in range(50)]),
        )
        runner = headless_runner(win)
        ctx = runner.pump_frame()

        drawn = ctx.texts()
        assert "row0" in drawn
        assert "row49" not in drawn
        assert len(drawn) <= 12  # 视口 + 余量内，远少于 50

    def test_container_off_screen_still_recurses_to_transformed_child(self, headless_runner):
        # Container 布局位置在窗口下方，但 Transform 将子树平移回视口内：
        # 叶子按布局坐标本应被剔除，祖先 Transform 的 _allows_subtree_culling=False 兜底
        win = Window(
            title="T",
            width=200,
            height=100,
            child=Column(
                children=[
                    SizedBox(height=2000),
                    Transform(dy=-1960, child=Container(child=Text(text="transformed-visible"))),
                ]
            ),
        )
        runner = headless_runner(win)
        ctx = runner.pump_frame()

        assert "transformed-visible" in ctx.texts()


class TestClipLifecycle:
    def test_window_sets_clip_during_paint_and_clears_after(self, headless_runner):
        observed = {}

        class _Probe(Text):
            def render(self, context):
                window = self.get_root_window()
                observed["clip"] = getattr(window, "_paint_clip_size", None)
                super().render(context)

        probe = _Probe(text="probe")
        win = Window(title="T", width=200, height=100, child=probe)
        runner = headless_runner(win)

        assert win._paint_clip_size is None  # 绘制前未设置
        runner.pump_frame()
        assert observed["clip"] == (200, 100)  # 绘制期间为窗口逻辑尺寸
        assert win._paint_clip_size is None  # 帧结束后清理


class TestPaintBounds:
    def test_default_paint_bounds_is_layout_rect(self):
        text = Text(text="x")
        text.width, text.height = 10.0, 20.0
        assert text.paint_bounds() == (0.0, 0.0, 10.0, 20.0)

    def test_shadow_expands_bounds(self):
        shadow = Shadow(offset_x=4, offset_y=6, blur_radius=8, child=Text(text="x"))
        shadow.width, shadow.height = 50.0, 30.0

        x0, y0, w, h = shadow.paint_bounds()
        assert x0 == -4.0  # min(0, offset_x - blur)
        assert y0 == -2.0  # min(0, offset_y - blur)
        assert w == pytest.approx(66.0)  # max(50, 4+50+8) - (-4)
        assert h == pytest.approx(46.0)  # max(30, 6+30+8) - (-2)

    def test_transform_pure_translation_is_exact(self):
        transform = Transform(dx=5, dy=-3, child=Text(text="x"))
        transform.width, transform.height = 40.0, 20.0
        assert transform.paint_bounds() == (5.0, -3.0, 40.0, 20.0)

    def test_transform_rotation_is_conservative(self):
        transform = Transform(rotation=45, child=Text(text="x"))
        transform.width, transform.height = 30.0, 40.0

        x0, y0, w, h = transform.paint_bounds()
        assert w == h  # 保守外接圆包围盒
        assert w > 40.0  # 不小于原尺寸
        assert x0 < 0.0 and y0 < 0.0

    def test_badge_numeric_expands_up_and_right(self):
        badge = Badge(value=5)
        badge.width, badge.height = 24.0, 24.0

        x0, y0, w, h = badge.paint_bounds()
        assert y0 < 0.0  # 角标向上溢出
        assert x0 >= 0.0
        assert x0 + w > 24.0  # 向右溢出

    def test_badge_dot_stays_within_bounds(self):
        badge = Badge(value=0, dot=True)
        badge.width, badge.height = 24.0, 24.0
        assert badge.paint_bounds() == (0.0, 0.0, 24.0, 24.0)

    def test_shadow_and_transform_disable_subtree_culling(self):
        assert Shadow(child=Text(text="x"))._allows_subtree_culling  # 阴影不改变子树坐标
        assert not Transform(child=Text(text="x"))._allows_subtree_culling
