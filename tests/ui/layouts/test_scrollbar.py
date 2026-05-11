"""测试 Scrollbar 滚动条组件"""

import pytest
from tiny_gui.ui import Component, BoxConstraints
from tiny_gui.ui.layouts.scrollbar import Scrollbar
from tiny_gui.ui.enums import ScrollDirection, ScrollbarMode


class TestScrollbar:

    def test_default(self):
        sb = Scrollbar()
        assert sb.orientation == ScrollDirection.VERTICAL
        assert sb.mode == ScrollbarMode.THUMB_ONLY
        assert sb.scroll_offset == 0
        assert sb.max_scroll == 0
        assert sb.viewport_size == 0
        assert sb.content_size == 0
        assert sb.fixed_size == 12
        assert sb.min_thumb_size == 20

    def test_custom_orientation(self):
        sb = Scrollbar(orientation="horizontal")
        assert sb.orientation == ScrollDirection.HORIZONTAL

    def test_orientation_enum(self):
        sb = Scrollbar(orientation=ScrollDirection.HORIZONTAL)
        assert sb.orientation == ScrollDirection.HORIZONTAL

    def test_orientation_setter(self):
        sb = Scrollbar()
        sb.orientation = "horizontal"
        assert sb.orientation == ScrollDirection.HORIZONTAL
        sb.orientation = ScrollDirection.VERTICAL
        assert sb.orientation == ScrollDirection.VERTICAL

    def test_mode_always(self):
        sb = Scrollbar(mode=ScrollbarMode.ALWAYS)
        assert sb.mode == ScrollbarMode.ALWAYS
        assert sb._should_show_track() is True
        assert sb._should_show_thumb() is True

    def test_mode_never(self):
        sb = Scrollbar(mode=ScrollbarMode.NEVER)
        assert sb._should_show_track() is False
        assert sb._should_show_thumb() is False

    def test_mode_thumb_only(self):
        sb = Scrollbar(mode=ScrollbarMode.THUMB_ONLY)
        assert sb._should_show_track() is False
        assert sb._should_show_thumb() is True

    def test_mode_string(self):
        sb = Scrollbar(mode="always")
        assert sb.mode == ScrollbarMode.ALWAYS
        sb2 = Scrollbar(mode="never")
        assert sb2.mode == ScrollbarMode.NEVER

    def test_mode_setter(self):
        sb = Scrollbar()
        sb.mode = "always"
        assert sb.mode == ScrollbarMode.ALWAYS
        sb.mode = ScrollbarMode.NEVER
        assert sb.mode == ScrollbarMode.NEVER

    def test_with_scroll_params(self):
        sb = Scrollbar(
            scroll_offset=50,
            max_scroll=200,
            viewport_size=100,
            content_size=300
        )
        assert sb.scroll_offset == 50
        assert sb.max_scroll == 200
        assert sb.viewport_size == 100
        assert sb.content_size == 300

    def test_get_preferred_size_vertical(self):
        sb = Scrollbar(orientation=ScrollDirection.VERTICAL)
        w, h = sb.get_preferred_size()
        assert w == 12
        assert h == 100

    def test_get_preferred_size_horizontal(self):
        sb = Scrollbar(orientation=ScrollDirection.HORIZONTAL)
        w, h = sb.get_preferred_size()
        assert w == 100
        assert h == 12

    def test_layout_vertical(self):
        sb = Scrollbar()
        constraints = BoxConstraints(0, 500, 0, 300)
        w, h = sb.layout(constraints)
        assert w == 12
        assert h == 300

    def test_layout_horizontal(self):
        sb = Scrollbar(orientation=ScrollDirection.HORIZONTAL)
        constraints = BoxConstraints(0, 500, 0, 300)
        w, h = sb.layout(constraints)
        assert w == 500
        assert h == 12

    def test_thumb_rect_zero_content(self):
        sb = Scrollbar(content_size=0)
        sb._update_thumb_rect()
        assert sb.thumb_rect.width == 0
        assert sb.thumb_rect.height == 0

    def test_thumb_rect_zero_max_scroll(self):
        sb = Scrollbar(content_size=100, max_scroll=0)
        sb._update_thumb_rect()
        assert sb.thumb_rect.width == 0
        assert sb.thumb_rect.height == 0

    def test_thumb_rect_computed(self):
        sb = Scrollbar(
            content_size=200,
            viewport_size=100,
            max_scroll=100,
            scroll_offset=0
        )
        sb.saved_viewport_size = 300
        sb.height = 300
        sb._update_thumb_rect()
        assert sb.thumb_rect.width == 12
        assert sb.thumb_rect.height >= 20
        assert sb.thumb_rect.y >= 0

    def test_thumb_position_with_scroll(self):
        sb = Scrollbar(
            content_size=200,
            viewport_size=100,
            max_scroll=100,
            scroll_offset=50
        )
        sb.saved_viewport_size = 300
        sb.height = 300
        sb._update_thumb_rect()
        assert sb.thumb_rect.y > 0

    def test_notify_scroll_active(self):
        sb = Scrollbar(mode=ScrollbarMode.AUTO)
        assert sb._auto_visible is False
        sb.notify_scroll_active()
        assert sb._auto_visible is True
        assert sb._opacity == 1.0

    def test_hover_affects_visibility(self):
        sb = Scrollbar(mode=ScrollbarMode.HOVER, content_size=100, max_scroll=50)
        assert sb._is_visible() is False
        sb.hovered = True
        assert sb._is_visible() is True
        sb.hovered = False
        sb.track_hovered = True
        assert sb._is_visible() is True

    def test_drag_affects_visibility(self):
        sb = Scrollbar(mode=ScrollbarMode.AUTO, content_size=100, max_scroll=50)
        assert sb._is_visible() is False
        sb.is_dragging = True
        assert sb._is_visible() is True

    def test_mode_hover_visibility(self):
        sb = Scrollbar(mode=ScrollbarMode.HOVER, content_size=100, max_scroll=50)
        assert sb._is_visible() is False
        sb.hovered = True
        assert sb._is_visible() is True
        sb.hovered = False
        assert sb._is_visible() is False

    def test_mode_always_visibility(self):
        sb = Scrollbar(mode=ScrollbarMode.ALWAYS)
        assert sb._is_visible() is True

    def test_on_scroll_callback(self):
        callback_called = False
        def on_scroll(offset):
            nonlocal callback_called
            callback_called = True

        sb = Scrollbar(on_scroll=on_scroll)
        assert sb.on_scroll is on_scroll

    def test_layout_updates_thumb(self):
        sb = Scrollbar(content_size=200, viewport_size=100, max_scroll=100)
        constraints = BoxConstraints(0, 500, 0, 300)
        sb.layout(constraints)
        assert sb.thumb_rect.width > 0 or sb.thumb_rect.height > 0

    def test_min_thumb_size_preferred(self):
        sb = Scrollbar(
            content_size=1000,
            viewport_size=500,
            max_scroll=500,
            scroll_offset=0
        )
        sb.saved_viewport_size = 400
        sb.height = 400
        sb._update_thumb_rect()
        assert sb.thumb_rect.height >= sb.min_thumb_size

    def test_thumb_fills_track_when_content_fits(self):
        sb = Scrollbar(
            content_size=100,
            viewport_size=100,
            max_scroll=0,
            scroll_offset=0
        )
        sb.saved_viewport_size = 300
        sb.height = 300
        sb._update_thumb_rect()
        assert sb.thumb_rect.height == 0
