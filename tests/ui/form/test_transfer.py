from tiny_gui.ui import Component, BoxConstraints, Transfer
from tiny_gui.ui.form.transfer import TransferItem


class TestTransferItem:

    def test_default(self):
        item = TransferItem(key="1", label="选项1")
        assert item.key == "1"
        assert item.label == "选项1"
        assert item.disabled is False

    def test_disabled(self):
        item = TransferItem(key="1", label="禁用", disabled=True)
        assert item.disabled is True


class TestTransfer:

    def test_default(self):
        t = Transfer()
        assert t.value == [] or t.value is None

    def test_with_data(self):
        data = [
            TransferItem(key="1", label="选项1"),
            TransferItem(key="2", label="选项2"),
            TransferItem(key="3", label="选项3"),
        ]
        t = Transfer(data=data)
        assert len(t._data) == 3

    def test_with_value(self):
        data = [
            TransferItem(key="1", label="选项1"),
            TransferItem(key="2", label="选项2"),
        ]
        t = Transfer(data=data, value=["1"])
        assert "1" in t.value

    def test_titles(self):
        t = Transfer(titles=("源列表", "目标列表"))
        assert t._titles == ("源列表", "目标列表")

    def test_layout(self):
        data = [
            TransferItem(key="1", label="选项1"),
            TransferItem(key="2", label="选项2"),
        ]
        t = Transfer(data=data)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = t.layout(constraints)
        assert w > 0
        assert h > 0

    def test_left_items(self):
        data = [
            TransferItem(key="1", label="选项1"),
            TransferItem(key="2", label="选项2"),
            TransferItem(key="3", label="选项3"),
        ]
        t = Transfer(data=data, value=["2"])
        left = t._get_left_items()
        right = t._get_right_items()
        assert len(left) == 2
        assert len(right) == 1
