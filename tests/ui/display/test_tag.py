from tiny_gui.ui import Component, BoxConstraints, Tag
from tiny_gui.ui.enums import ComponentType, ComponentSize


class TestTag:

    def test_default(self):
        t = Tag()
        assert t.text == ""
        assert t.type == ComponentType.DEFAULT
        assert t.size == ComponentSize.DEFAULT
        assert t.closable is False
        assert t.light is False

    def test_with_text(self):
        t = Tag(text="标签")
        assert t.text == "标签"

    def test_type_enum(self):
        t = Tag(text="主要", type=ComponentType.PRIMARY)
        assert t.type == ComponentType.PRIMARY

    def test_type_string(self):
        t = Tag(text="成功", type="success")
        assert t.type == ComponentType.SUCCESS

    def test_size_enum(self):
        t = Tag(text="小标签", size=ComponentSize.SMALL)
        assert t.size == ComponentSize.SMALL

    def test_size_string(self):
        t = Tag(text="大标签", size="large")
        assert t.size == ComponentSize.LARGE

    def test_closable(self):
        t = Tag(text="可关闭", closable=True)
        assert t.closable is True

    def test_light(self):
        t = Tag(text="浅色", light=True)
        assert t.light is True

    def test_layout(self):
        t = Tag(text="测试标签")
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_closable_layout(self):
        t = Tag(text="可关闭", closable=True)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_text_setter(self):
        t = Tag(text="旧文本")
        t.text = "新文本"
        assert t.text == "新文本"

    def test_type_setter(self):
        t = Tag(text="标签", type="default")
        t.type = ComponentType.DANGER
        assert t.type == ComponentType.DANGER

    def test_size_setter(self):
        t = Tag(text="标签", size="default")
        t.size = ComponentSize.LARGE
        assert t.size == ComponentSize.LARGE

    def test_all_types(self):
        for ct in ComponentType:
            t = Tag(text=ct.name, type=ct)
            assert t.type == ct

    def test_all_sizes(self):
        for cs in ComponentSize:
            t = Tag(text=cs.name, size=cs)
            assert t.size == cs
