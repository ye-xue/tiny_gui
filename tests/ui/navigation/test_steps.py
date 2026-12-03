from tiny_gui.platform.headless import HeadlessGraphicsContext
from tiny_gui.theme import theme_manager
from tiny_gui.ui import BoxConstraints, Steps
from tiny_gui.ui.enums import StepsOrientation
from tiny_gui.ui.navigation.steps import StepItem


class TestStepItem:
    def test_default(self):
        item = StepItem(title="步骤")
        assert item.title == "步骤"
        assert item.content == ""
        assert item.icon == ""

    def test_with_description(self):
        item = StepItem(title="步骤", content="描述")
        assert item.content == "描述"


class TestSteps:
    def test_default(self):
        s = Steps()
        assert s.current == 0
        assert s.orientation == StepsOrientation.HORIZONTAL

    def test_with_items(self):
        items = [
            StepItem(title="步骤1"),
            StepItem(title="步骤2"),
            StepItem(title="步骤3"),
        ]
        s = Steps(items=items)
        assert len(s.items) == 3

    def test_current(self):
        s = Steps(current=1)
        assert s.current == 1

    def test_direction_vertical(self):
        s = Steps(orientation="vertical")
        assert s.orientation == StepsOrientation.VERTICAL

    def test_layout(self):
        items = [
            StepItem(title="步骤1", content="描述1"),
            StepItem(title="步骤2", content="描述2"),
        ]
        s = Steps(items=items)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = s.layout(constraints)
        assert w > 0
        assert h > 0

    def test_step_status(self):
        items = [
            StepItem(title="步骤1"),
            StepItem(title="步骤2"),
            StepItem(title="步骤3"),
        ]
        s = Steps(items=items, current=1)
        assert s._get_step_status(0) == "finished"
        assert s._get_step_status(1) == "active"
        assert s._get_step_status(2) == "waiting"


class TestStepsAntdTypography:
    def test_title_and_description_font_sizes(self):
        """antd 6.7.2：标题 fontSizeLG(16)，描述 fontSize(14)。"""
        s = Steps(items=[StepItem(title="步骤", content="描述")])
        s.layout(BoxConstraints(0, 500, 0, 200))
        ctx = HeadlessGraphicsContext()
        s.render(ctx)
        fonts = {
            call["text"]: call["font"]
            for call in ctx.calls
            if call["method"] == "draw_text"
        }
        t = theme_manager.current_theme
        assert fonts["步骤"].size == t.font_size_lg
        assert fonts["描述"].size == t.font_size_base
