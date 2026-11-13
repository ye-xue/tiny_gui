"""Slider range / marks 测试。"""

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Slider, Window


def _mount(slider, width=400, height=160):
    win = Window(title="t", width=width, height=height, children=[slider])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


class TestSliderRange:
    def test_range_value_normalized(self):
        slider = Slider(range=True, value=(80, 20))
        assert slider.value == (20, 80)

    def test_range_from_scalar(self):
        slider = Slider(value=40)
        slider.range = True
        assert slider.value == (40, 40)
        slider.range = False
        assert slider.value == 40

    def test_drag_lower_thumb(self):
        changes = []
        slider = Slider(range=True, value=(20, 80), on_change=changes.append)
        _, runner = _mount(slider)
        try:
            thumb = slider.effective_thumb_size
            padding = thumb / 2
            track_w = slider.width - thumb
            x = padding + 0.4 * track_w
            runner.click(int(x), int(slider.height / 2))
            assert abs(slider.value[0] - 40) <= 1
            assert slider.value[1] == 80
            assert abs(changes[-1][0] - 40) <= 1
            assert changes[-1][1] == 80
        finally:
            runner.teardown()

    def test_drag_upper_thumb(self):
        slider = Slider(range=True, value=(20, 80))
        _, runner = _mount(slider)
        try:
            thumb = slider.effective_thumb_size
            padding = thumb / 2
            track_w = slider.width - thumb
            x = padding + 0.6 * track_w
            runner.click(int(x), int(slider.height / 2))
            assert slider.value[0] == 20
            assert abs(slider.value[1] - 60) <= 1
        finally:
            runner.teardown()

    def test_drag_cannot_cross(self):
        slider = Slider(range=True, value=(40, 60))
        _, runner = _mount(slider)
        try:
            thumb = slider.effective_thumb_size
            padding = thumb / 2
            track_w = slider.width - thumb
            x = padding + 0.9 * track_w
            runner.click(int(x), int(slider.height / 2))
            # 最近的是 upper（60），拖到 90 应保持 lower ≤ upper
            assert slider.value[0] <= slider.value[1]
            assert 88 <= slider.value[1] <= 90
        finally:
            runner.teardown()


class TestSliderMarks:
    def test_marks_increase_height(self):
        plain = Slider()
        marked = Slider(marks={0: "0", 50: "50", 100: "100"})
        assert marked.get_preferred_size()[1] > plain.get_preferred_size()[1]
        assert marked.marks == {0: "0", 50: "50", 100: "100"}

    def test_marks_render(self):
        slider = Slider(marks={0: "零", 50: "半", 100: "满"})
        _, runner = _mount(slider)
        try:
            ctx = runner.pump_frame()
            assert "零" in ctx.texts()
            assert "半" in ctx.texts()
            assert "满" in ctx.texts()
        finally:
            runner.teardown()

    def test_marks_setter(self):
        slider = Slider()
        assert slider.marks == {}
        slider.marks = {25: "25%"}
        assert slider.marks == {25: "25%"}

    def test_range_with_marks(self):
        slider = Slider(range=True, value=(20, 80), marks={0: "0", 100: "100"}, show_value=True)
        _, runner = _mount(slider)
        try:
            ctx = runner.pump_frame()
            assert "20 - 80" in ctx.texts()
            assert "0" in ctx.texts() and "100" in ctx.texts()
        finally:
            runner.teardown()
