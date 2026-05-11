"""测试 SimpleLoading 和 DotLoading 轻量加载指示器"""

import pytest
from tiny_gui.ui.feedback.simple_loading import SimpleLoading, DotLoading


class TestSimpleLoading:

    def test_default(self):
        sl = SimpleLoading()
        assert sl.size == 16
        assert sl.color is not None
        assert sl._opacity == 1.0
        assert sl._animation_phase == 0.0
        assert sl._animation_speed == 4.0
        assert sl._animation_active is False

    def test_custom_size(self):
        sl = SimpleLoading(size=32)
        assert sl.size == 32

    def test_custom_color(self):
        sl = SimpleLoading(color="#FF0000")
        assert sl.color == "#FF0000"

    def test_get_preferred_size(self):
        sl = SimpleLoading(size=24)
        w, h = sl.get_preferred_size()
        assert w == 24
        assert h == 24

    def test_stop_animation_when_not_active(self):
        sl = SimpleLoading()
        sl.stop_animation()
        assert sl._animation_active is False

    def test_is_animation_active(self):
        sl = SimpleLoading()
        assert sl.is_animation_active() is False
        sl._animation_active = True
        assert sl.is_animation_active() is True
        sl.visible = False
        assert sl.is_animation_active() is False

    def test_on_animation_frame_updates_opacity(self):
        sl = SimpleLoading()
        sl._animation_active = True

        class MockFrame:
            timestamp = 100.0
            delta_time = 0.1

        sl.on_animation_frame(MockFrame())
        assert sl._opacity >= 0.3
        assert sl._opacity <= 1.0

    def test_on_animation_frame_when_inactive(self):
        sl = SimpleLoading()
        sl._animation_active = False
        original_opacity = sl._opacity

        class MockFrame:
            timestamp = 100.0
            delta_time = 0.5

        sl.on_animation_frame(MockFrame())
        assert sl._opacity == original_opacity


class TestDotLoading:

    def test_default(self):
        dl = DotLoading()
        assert dl.size == 48
        assert dl.dot_count == 3
        assert dl.dot_size > 0
        assert dl._animation_active is False
        assert dl._animation_speed == 2.0

    def test_custom_size_and_count(self):
        dl = DotLoading(size=60, dot_count=5)
        assert dl.size == 60
        assert dl.dot_count == 5

    def test_custom_color(self):
        dl = DotLoading(color="#00FF00")
        assert dl.color == "#00FF00"

    def test_get_preferred_size(self):
        dl = DotLoading(size=48, dot_count=3)
        w, h = dl.get_preferred_size()
        assert w == 48
        assert h > 0

    def test_stop_animation(self):
        dl = DotLoading()
        dl.stop_animation()
        assert dl._animation_active is False

    def test_is_animation_active(self):
        dl = DotLoading()
        assert dl.is_animation_active() is False
        dl._animation_active = True
        assert dl.is_animation_active() is True
        dl.visible = False
        assert dl.is_animation_active() is False

    def test_on_animation_frame_updates_phases(self):
        dl = DotLoading()
        dl._animation_active = True
        initial_phases = dl._phases[:]

        class MockFrame:
            timestamp = 100.0
            delta_time = 0.1

        dl.on_animation_frame(MockFrame())
        for i in range(dl.dot_count):
            assert dl._phases[i] != initial_phases[i]

    def test_on_animation_frame_when_inactive(self):
        dl = DotLoading()
        dl._animation_active = False
        initial_phases = dl._phases[:]

        class MockFrame:
            timestamp = 100.0
            delta_time = 0.5

        dl.on_animation_frame(MockFrame())
        assert dl._phases == initial_phases

    def test_phases_initialization(self):
        dl = DotLoading(dot_count=4)
        assert len(dl._phases) == 4
        for i in range(1, 4):
            assert dl._phases[i] > dl._phases[i-1]

    def test_on_animation_frame_triggers_repaint(self):
        dl = DotLoading()
        dl._animation_active = True
        repaint_called = False

        original_request_repaint = dl.request_repaint
        def mock_request_repaint():
            nonlocal repaint_called
            repaint_called = True
        dl.request_repaint = mock_request_repaint

        class MockFrame:
            timestamp = 100.0
            delta_time = 0.1

        dl.on_animation_frame(MockFrame())
        assert repaint_called is True
