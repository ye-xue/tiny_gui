from unittest.mock import MagicMock

import pytest

from tiny_gui.core.animation import AnimationFrame
from tiny_gui.ui import BoxConstraints, Collapse, Text
from tiny_gui.ui.display.collapse import CollapseItem


class _MockRoot:
    _is_window = True

    def __init__(self):
        self.animation_manager = MagicMock()
        self.timer_manager = MagicMock()
        self.focus_manager = MagicMock()
        self.wm = MagicMock()
        self.hwnd = 12345

    def __bool__(self):
        return True


class TestCollapseItem:
    def test_default(self):
        item = CollapseItem(title="标题")
        assert item.title == "标题"
        assert item.child is None
        assert item.disabled is False
        assert item.expanded is False

    def test_with_child(self):
        child = Text(text="内容")
        item = CollapseItem(title="标题", child=child)
        assert item.child is not None

    def test_disabled(self):
        item = CollapseItem(title="禁用", disabled=True)
        assert item.disabled is True


class TestCollapse:
    def test_default(self):
        c = Collapse()
        assert c.accordion is False
        assert c.items is None or c.items == []

    def test_with_items(self):
        items = [
            CollapseItem(title="项目1"),
            CollapseItem(title="项目2"),
        ]
        c = Collapse(items=items)
        assert len(c.items) == 2

    def test_accordion(self):
        c = Collapse(accordion=True)
        assert c.accordion is True

    def test_layout(self):
        items = [
            CollapseItem(title="项目1", child=Text(text="内容1")),
            CollapseItem(title="项目2", child=Text(text="内容2")),
        ]
        c = Collapse(items=items)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_empty(self):
        c = Collapse()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_toggle_without_window_snaps_progress(self):
        items = [CollapseItem(title="A", child=Text(text="内容"))]
        c = Collapse(items=items)
        item = items[0]
        assert item._progress == 0.0
        item.expanded = True
        c._start_toggle_anim()
        assert item._progress == 1.0

    def test_toggle_animates_progress_with_window(self):
        root = _MockRoot()
        items = [CollapseItem(title="A", child=Text(text="内容"))]
        c = Collapse(items=items)
        c.parent = root
        item = items[0]
        item.expanded = True
        c._start_toggle_anim()
        assert c._anim_ctrl.is_running is True
        assert root.animation_manager.register.called
        assert 0.0 <= item._progress <= 1.0
        # 推进到一半：进度从 0 开始上升
        c._anim_ctrl.on_animation_frame(AnimationFrame(timestamp=0, delta_time=0.15))
        assert 0.0 < item._progress < 1.0
        # 完成：到达目标 1.0
        c._anim_ctrl.on_animation_frame(AnimationFrame(timestamp=0, delta_time=0.15))
        assert item._progress == pytest.approx(1.0)

    def test_toggle_off_animates_to_zero(self):
        root = _MockRoot()
        items = [CollapseItem(title="A", child=Text(text="内容"), expanded=True)]
        c = Collapse(items=items)
        c.parent = root
        item = items[0]
        assert item._progress == 1.0
        item.expanded = False
        c._start_toggle_anim()
        c._anim_ctrl.on_animation_frame(AnimationFrame(timestamp=0, delta_time=0.3))
        assert item._progress == pytest.approx(0.0)

    def test_layout_uses_progress_height(self):
        child = Text(text="内容")
        items = [CollapseItem(title="A", child=child)]
        c = Collapse(items=items)
        item = items[0]
        item._progress = 0.5
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        child_h = child.get_preferred_size()[1]
        assert h == pytest.approx(40 + child_h * 0.5)
