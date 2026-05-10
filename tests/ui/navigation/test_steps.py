from tiny_gui.ui import Component, BoxConstraints, Steps
from tiny_gui.ui.navigation.steps import StepItem
from tiny_gui.ui.enums import StepsDirection


class TestStepItem:

    def test_default(self):
        item = StepItem(title="步骤")
        assert item.title == "步骤"
        assert item.description == ""
        assert item.icon == ""

    def test_with_description(self):
        item = StepItem(title="步骤", description="描述")
        assert item.description == "描述"


class TestSteps:

    def test_default(self):
        s = Steps()
        assert s.current == 0
        assert s.direction == StepsDirection.HORIZONTAL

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
        s = Steps(direction="vertical")
        assert s.direction == StepsDirection.VERTICAL

    def test_layout(self):
        items = [
            StepItem(title="步骤1", description="描述1"),
            StepItem(title="步骤2", description="描述2"),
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
        assert s._get_step_status(0) == 'finished'
        assert s._get_step_status(1) == 'active'
        assert s._get_step_status(2) == 'waiting'
