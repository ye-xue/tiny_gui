"""展示组件 P2 残余回归：Card / Progress / Badge / Avatar / Empty / Tag。

覆盖审计项：
- F-DA-20 Card loading 改为 Skeleton 占位（尺寸不变、内容不可点击 / hover）；
- F-DA-21 Progress font_size 参与布局（invalidates=layout）；
- F-DA-22 Progress indeterminate stop() 兜底 / reduced·off 状态复位；
- F-DA-23 Badge 状态文案通道、自定义色对比度文字色、processing 时长 token 化；
- F-DA-24 Badge 几何 token + dot / count 垂直基准统一 + bg_container 描边环；
- F-DA-25 Avatar 自定义像素尺寸字号缩放 + 占位图形（无 src / 图片不可用）；
- F-DA-27 Empty 默认矢量图形（非 Emoji、可主题染色、尺寸走 empty_metrics）；
- F-DA-29 Tag / Card 手型光标 + disabled 视觉。
"""

import pytest

from tiny_gui.core import Color
from tiny_gui.platform.window import CursorType
from tiny_gui.theme import SeedTokens, Theme, theme_manager
from tiny_gui.ui import (
    Avatar,
    Badge,
    BoxConstraints,
    Button,
    Card,
    Empty,
    Progress,
    Tag,
    Text,
    Window,
)
from tiny_gui.ui._metrics import empty_metrics
from tiny_gui.ui.display.empty import _EmptyGraphic
from tiny_gui.ui.enums import BadgeStatus
from tiny_gui.ui.feedback.skeleton import Skeleton
from tiny_gui.ui.motion import motion_duration, reset_motion_state, set_motion_tier

from ._spy_context import SpyContext


@pytest.fixture(autouse=True)
def _reset_motion():
    reset_motion_state()
    yield
    reset_motion_state()


def _mount(headless_runner, child, width=520, height=360):
    win = Window(title="t", width=width, height=height, child=child)
    runner = headless_runner(win)
    runner.pump_frame()
    return win, runner


def _render(component) -> SpyContext:
    ctx = SpyContext()
    component.render(ctx)
    return ctx


def _calls(ctx: SpyContext, method: str):
    return [c for c in ctx.calls if c["method"] == method]


def _absolute_center(component):
    x, y = component.get_absolute_position()
    return int(x + component.width / 2), int(y + component.height / 2)


# ==================== F-DA-20 Card loading ====================


class TestCardLoadingSkeleton:
    def test_loading_shows_skeleton_keeps_size_and_blocks_clicks(self, headless_runner):
        clicks = []
        content = Button(text="操作", on_click=lambda e: clicks.append(e))
        card = Card(title="标题", child=content, hoverable=True)
        _win, runner = _mount(headless_runner, card)

        size_before = (card.width, card.height)
        card.loading = True
        runner.pump_frame()
        try:
            assert isinstance(card._loading_view, Skeleton)
            assert card._loading_view.loading is True
            # 保持尺寸（真实内容仍在布局中）
            assert (card.width, card.height) == size_before
            assert content.width > 0
            # 占位层绘制了骨架块
            assert card._loading_view._blocks
            # 内容不接收 hover
            ax, ay = _absolute_center(content)
            runner.move_mouse(ax, ay)
            assert card._hovered is False
            # 内容不接收点击
            runner.click(ax, ay)
            assert clicks == []

            card.loading = False
            runner.pump_frame()
            assert card._loading_overlay is not None
            assert card._loading_overlay.visible is False
            ax, ay = _absolute_center(content)
            runner.click(ax, ay)
            assert len(clicks) == 1
        finally:
            runner.teardown()


# ==================== F-DA-21 / F-DA-22 Progress ====================


class TestProgressLayoutAndIndeterminate:
    def test_font_size_participates_in_layout(self):
        descriptor = Progress.__dict__["font_size"]
        assert descriptor._invalidates == "layout"

    def test_runtime_font_size_relayouts(self, headless_runner):
        progress = Progress(percent=40, show_info=True)
        _win, runner = _mount(headless_runner, progress)
        try:
            height_before = progress.height
            progress.font_size = 40
            runner.pump_frame()
            assert progress.effective_font_size == 40
            assert progress.height > height_before
        finally:
            runner.teardown()

    def test_indeterminate_stop_resets_state(self, headless_runner):
        progress = Progress(indeterminate=True)
        win, runner = _mount(headless_runner, progress)
        try:
            assert progress._animation_active is True
            assert win.animation_manager.has_active_animations() is True
            progress.stop()
            assert progress._animation_active is False
            assert win.animation_manager.has_active_animations() is False
        finally:
            runner.teardown()

    def test_runtime_motion_off_resets_indeterminate(self, headless_runner):
        progress = Progress(indeterminate=True)
        win, runner = _mount(headless_runner, progress)
        try:
            assert progress._animation_active is True
            set_motion_tier("off")
            assert progress._animation_active is False
            assert win.animation_manager.has_active_animations() is False
        finally:
            runner.teardown()
            set_motion_tier(None)


# ==================== F-DA-23 / F-DA-24 Badge ====================


class TestBadgeStatusAndContrast:
    def test_status_without_text_renders_default_label(self, headless_runner):
        badge = Badge(status="success")
        _win, runner = _mount(headless_runner, badge)
        try:
            ctx = runner.pump_frame()
            assert badge._effective_status_text() == "成功"
            assert "成功" in ctx.texts()
            width_with_text = badge.width

            badge.show_status_text = False
            ctx = runner.pump_frame()
            assert badge._effective_status_text() == ""
            assert "成功" not in ctx.texts()
            assert badge.width < width_with_text
        finally:
            runner.teardown()

    def test_status_custom_text_wins(self):
        badge = Badge(status="error", text="故障")
        assert badge._effective_status_text() == "故障"
        assert Badge(status="processing")._effective_status_text() == "处理中"
        assert Badge(status="default")._effective_status_text() == "默认"
        assert Badge(status="warning")._effective_status_text() == "警告"
        assert Badge(status=BadgeStatus.ERROR).status is BadgeStatus.ERROR

    @staticmethod
    def _count_text_color(**kwargs) -> Color:
        badge = Badge(count=5, **kwargs)
        badge.layout(BoxConstraints.tight(24, 24))
        ctx = _render(badge)
        text_calls = _calls(ctx, "draw_text")
        assert text_calls
        return text_calls[-1]["color"]

    def test_custom_color_text_uses_contrast_color(self):
        theme = theme_manager.current_theme
        dark = self._count_text_color(color=Color.from_hex("#112233"))
        light = self._count_text_color(color=Color.from_hex("#FFF7E6"))
        default = self._count_text_color()
        assert dark == theme.white
        assert light == theme.text
        assert default == theme.white
        assert dark != light


class TestBadgeGeometry:
    def test_dot_and_count_share_vertical_baseline(self):
        theme = theme_manager.current_theme
        count = Badge(count=8)
        count.layout(BoxConstraints.tight(24, 24))
        count_ctx = _render(count)
        count_ellipse = _calls(count_ctx, "draw_ellipse")[-1]["rect"]
        count_center_y = count_ellipse.y + count_ellipse.height / 2

        dot = Badge(dot=True)
        dot.layout(BoxConstraints.tight(24, 24))
        dot_ctx = _render(dot)
        dot_ellipse = _calls(dot_ctx, "draw_ellipse")[-1]["rect"]
        dot_center_y = dot_ellipse.y + dot_ellipse.height / 2

        assert count_center_y == pytest.approx(dot_center_y)
        # 偏移量来自主题 spacing token（spacing_xxs / 2），非字面量
        assert count_center_y == pytest.approx(float(theme.spacing_xxs // 2))
        assert count._badge_inset == theme.spacing_xxs // 2

    def test_count_and_dot_have_bg_container_ring(self):
        theme = theme_manager.current_theme
        for badge, count in ((Badge(count=8), 1), (Badge(dot=True), 1)):
            badge.layout(BoxConstraints.tight(24, 24))
            ctx = _render(badge)
            ellipses = _calls(ctx, "draw_ellipse")
            assert len(ellipses) == count
            assert ellipses[0]["border"] == theme.bg_container


class TestBadgeProcessingMotionToken:
    def test_processing_cycle_uses_motion_duration_token(self, headless_runner):
        badge = Badge(status="processing")
        _win, runner = _mount(headless_runner, badge)
        try:
            assert badge._processing_active is True
            expected = motion_duration("slow") * 4
            assert expected > 0.0
            assert badge._processing_ctrl.duration == pytest.approx(expected)
        finally:
            runner.teardown()
            set_motion_tier(None)

    def test_reduced_motion_keeps_processing_static(self, headless_runner):
        set_motion_tier("reduced")
        badge = Badge(status="processing")
        win, runner = _mount(headless_runner, badge)
        try:
            runner.pump_frame()
            assert badge._processing_active is False
            assert win.animation_manager.has_active_animations() is False
        finally:
            runner.teardown()
            set_motion_tier(None)


# ==================== F-DA-25 Avatar ====================


class TestAvatarFontAndPlaceholder:
    def test_custom_pixel_size_scales_font_with_clamp(self):
        theme = theme_manager.current_theme
        tiny = Avatar(size=16)
        medium = Avatar(size=32)
        huge = Avatar(size=128)
        assert tiny.effective_font_size == theme.font_size_xs
        assert medium.effective_font_size == theme.font_size_base
        assert huge.effective_font_size == theme.font_size_xxl
        assert tiny.effective_font_size < medium.effective_font_size < huge.effective_font_size
        # 显式 font_size 优先
        assert Avatar(size=128, font_size=12).effective_font_size == 12

    def test_no_src_draws_placeholder_graphic(self):
        avatar = Avatar()
        avatar.layout(BoxConstraints.tight(32, 32))
        ctx = _render(avatar)
        ellipses = _calls(ctx, "draw_ellipse")
        assert ellipses, "无 src / 无文字时应绘制人形占位图形"
        assert ellipses[0]["fill"] == avatar.effective_text_color
        # 背景仍然绘制（不留空白）
        rects = _calls(ctx, "draw_rectangle")
        assert any(rect["fill"] == avatar.effective_color for rect in rects)

    def test_missing_src_falls_back_to_placeholder(self):
        avatar = Avatar(text="张", src="definitely_missing_avatar.png")
        avatar.layout(BoxConstraints.tight(32, 32))
        ctx = _render(avatar)
        assert not _calls(ctx, "draw_image")
        assert "张" in ctx.texts()

    def test_invalid_image_bytes_falls_back_to_placeholder(self):
        avatar = Avatar(text="李", src=b"not-an-image")
        avatar.layout(BoxConstraints.tight(32, 32))
        ctx = _render(avatar)
        assert not _calls(ctx, "draw_image")
        assert "李" in ctx.texts()


# ==================== F-DA-27 Empty 默认图形 ====================


class TestEmptyVectorGraphic:
    def test_default_image_is_themable_vector(self):
        empty = Empty()
        empty.layout(BoxConstraints(0, 400, 0, 300))
        image = empty._image_widget
        assert isinstance(image, _EmptyGraphic)
        assert image.size == float(empty_metrics()["icon_size"])

        theme = theme_manager.current_theme
        ctx = _render(empty)
        assert "📭" not in ctx.texts(), "默认图形不再是 Emoji"
        rects = _calls(ctx, "draw_rectangle")
        assert any(
            rect["fill"] == theme.fill_quaternary and rect["border"] == theme.border_secondary
            for rect in rects
        )
        ellipses = _calls(ctx, "draw_ellipse")
        assert ellipses and ellipses[0]["fill"] == theme.text_quaternary

    def test_graphic_follows_theme_tokens(self):
        original = theme_manager.current_theme.name
        name = "_p2_residuals_empty"
        theme_manager.register(
            Theme(SeedTokens(name=name, is_dark=True, color_bg_base="#101010", color_text_base="#FFFFFF"))
        )
        try:
            theme_manager.set_theme(name)
            theme = theme_manager.current_theme
            empty = Empty()
            empty.layout(BoxConstraints(0, 400, 0, 300))
            ctx = _render(empty)
            rects = _calls(ctx, "draw_rectangle")
            fills = [rect["fill"] for rect in rects]
            assert theme.fill_quaternary in fills
        finally:
            theme_manager.set_theme(original)


# ==================== F-DA-29 Tag / Card affordance + disabled ====================


class TestTagAffordance:
    def test_interactive_tag_sets_hand_cursor(self, headless_runner):
        tag = Tag(text="可关闭", closable=True)
        _win, runner = _mount(headless_runner, tag)
        try:
            ax, ay = _absolute_center(tag)
            runner.move_mouse(ax, ay)
            assert runner.headless_window.cursor == CursorType.HAND
        finally:
            runner.teardown()

    def test_disabled_tag_visual_and_cursor(self, headless_runner):
        theme = theme_manager.current_theme
        tag = Tag(text="标签", disabled=True)
        tag.layout(BoxConstraints.tight(80, 24))
        ctx = _render(tag)
        rects = _calls(ctx, "draw_rectangle")
        assert any(
            rect["fill"] == theme.fill_quaternary and rect["border"] == theme.border_disabled
            for rect in rects
        )
        assert _calls(ctx, "draw_text")[-1]["color"] == theme.text_disabled

        _win, runner = _mount(headless_runner, tag)
        try:
            ax, ay = _absolute_center(tag)
            runner.move_mouse(ax, ay)
            assert runner.headless_window.cursor == CursorType.NO
            assert tag._hovered is False
        finally:
            runner.teardown()


class TestCardAffordance:
    def test_hoverable_card_sets_hand_cursor(self, headless_runner):
        card = Card(child=Text("内容"), hoverable=True)
        _win, runner = _mount(headless_runner, card)
        try:
            runner.move_mouse(100, 100)
            assert runner.headless_window.cursor == CursorType.HAND
        finally:
            runner.teardown()

    def test_disabled_card_visual_cursor_and_no_content_click(self, headless_runner):
        clicks = []
        theme = theme_manager.current_theme
        content = Button(text="操作", on_click=lambda e: clicks.append(e))
        card = Card(child=content, hoverable=True, disabled=True)
        _win, runner = _mount(headless_runner, card)
        try:
            ax, ay = _absolute_center(content)
            runner.move_mouse(ax, ay)
            assert runner.headless_window.cursor == CursorType.NO
            assert card._hovered is False
            runner.click(ax, ay)
            assert clicks == []

            ctx = SpyContext()
            card.render(ctx)
            rects = _calls(ctx, "draw_rectangle")
            assert any(rect["fill"] == theme.fill_quaternary for rect in rects)
            assert any(rect["border"] == theme.border_disabled for rect in rects)
        finally:
            runner.teardown()
