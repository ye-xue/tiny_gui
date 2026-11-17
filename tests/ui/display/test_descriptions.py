"""Descriptions 描述列表测试。"""

import pytest

from tiny_gui.ui import BoxConstraints, Button, Descriptions, DescriptionsItem, Row, Text
from tiny_gui.ui._metrics import descriptions_metrics
from tiny_gui.ui.enums import ComponentSize, DescriptionsLayout


def _items(count=4, span=1):
    return [
        DescriptionsItem(key=f"k{i}", label=f"标签{i}", children=f"内容{i}", span=span)
        for i in range(count)
    ]


class TestDescriptionsBasics:
    def test_default(self):
        d = Descriptions(items=_items(2))
        assert d.bordered is False
        assert d.layout_mode == DescriptionsLayout.HORIZONTAL
        assert d.column == 3
        assert d.colon is True

    def test_labels_are_text_with_colon(self):
        d = Descriptions(items=[DescriptionsItem(key="a", label="姓名", children="张三")])
        labels = [w for w in d._managed if isinstance(w, Text) and w.text == "姓名:"]
        assert len(labels) == 1
        assert labels[0].type is not None

    def test_colon_false(self):
        d = Descriptions(items=[DescriptionsItem(key="a", label="姓名", children="张三")], colon=False)
        labels = [w for w in d._managed if isinstance(w, Text) and w.text == "姓名"]
        assert len(labels) == 1

    def test_layout_basic(self):
        d = Descriptions(items=_items(4))
        w, h = d.layout(BoxConstraints(0, 600, 0, 600))
        assert w == 600
        assert h > 0
        assert len(d._cell_rects) == 4

    def test_empty_items(self):
        d = Descriptions()
        assert d.layout(BoxConstraints(0, 300, 0, 300)) == (300, 0)

    def test_duplicate_and_invalid(self):
        with pytest.raises(ValueError):
            Descriptions(items=[DescriptionsItem(key="a"), DescriptionsItem(key="a")])
        with pytest.raises(ValueError):
            DescriptionsItem(key="a", span=0)
        with pytest.raises(ValueError):
            DescriptionsItem(key="")

    def test_unknown_style_key(self):
        with pytest.raises(ValueError):
            DescriptionsItem(key="a", label_style={"font_size": 12, "bogus": 1})
        with pytest.raises(ValueError):
            Descriptions(label_style={"className": "x"})


class TestDescriptionsHeader:
    def test_title_and_extra(self):
        extra = Button(text="编辑")
        d = Descriptions(items=_items(1), title="用户信息", extra=extra)
        d.layout(BoxConstraints(0, 600, 0, 600))
        assert d._title_text is not None
        assert d._title_text.text == "用户信息"
        assert extra.parent is d
        # extra 右对齐
        assert extra.offset_x + extra.width == pytest.approx(600)
        # 内容在标题下方
        assert d._cell_rects[0][1] > 0

    def test_extra_row_aligned_without_overlap(self):
        extra = Row(children=[Button(text="编辑"), Button(text="更多")], spacing=8)
        d = Descriptions(items=_items(1), title="用户信息", extra=extra)
        d.layout(BoxConstraints(0, 600, 0, 600))
        # Row 默认 main_axis_size=MAX，不能用其 layout 返回值当自然宽度
        assert extra.width < 600
        assert extra.offset_x + extra.width == pytest.approx(600)
        assert extra.offset_x >= d._title_text.width

    def test_title_metric_font(self):
        d = Descriptions(items=_items(1), title="标题", size=ComponentSize.LARGE)
        assert d._title_text.font_size == descriptions_metrics(ComponentSize.LARGE)["title_font_size"]

    def test_extra_runtime_update(self):
        d = Descriptions(items=_items(1))
        btn = Button(text="操作")
        d.extra = btn
        assert btn.parent is d
        d.extra = None
        assert btn.parent is not d


class TestDescriptionsColumns:
    def test_span_wraps_row(self):
        items = [
            DescriptionsItem(key="a", label="A", children="1"),
            DescriptionsItem(key="b", label="B", children="2"),
            DescriptionsItem(key="c", label="C", children="3"),
            DescriptionsItem(key="d", label="D", children="4", span=2),
        ]
        d = Descriptions(items=items)
        d.layout(BoxConstraints(0, 600, 0, 600))
        rects = d._cell_rects
        assert len(rects) == 4
        assert rects[3][1] > rects[0][1]
        # span 钳制为剩余列宽
        assert rects[3][2] == pytest.approx(400)

    def test_span_clamped_to_columns(self):
        d = Descriptions(items=[DescriptionsItem(key="a", label="A", children="1", span=9)])
        d.layout(BoxConstraints(0, 600, 0, 600))
        assert d._cell_rects[0][2] == pytest.approx(600)

    def test_bordered_row_fills_remaining_columns(self):
        items = [
            DescriptionsItem(key="a", label="A", children="1"),
            DescriptionsItem(key="b", label="B", children="2"),
            DescriptionsItem(key="c", label="C", children="3"),
        ]
        d = Descriptions(items=items, bordered=True, column=2)
        d.layout(BoxConstraints(0, 600, 0, 600))
        assert len(d._filler_rects) == 1
        fx, fy, fw, fh = d._filler_rects[0]
        assert (fx, fw) == (pytest.approx(300), pytest.approx(300))
        last = d._cell_rects[2]
        assert (fy, fh) == (last[1], last[3])

    def test_unbordered_no_filler(self):
        d = Descriptions(items=_items(3), column=2)
        d.layout(BoxConstraints(0, 600, 0, 600))
        assert d._filler_rects == []

    def test_responsive_column(self, monkeypatch):
        class _Data:
            breakpoint = "xs"

        monkeypatch.setattr(
            "tiny_gui.ui.display.descriptions.MediaQuery.of", staticmethod(lambda comp: _Data())
        )
        d = Descriptions(items=_items(2), column={"xs": 1, "md": 3})
        assert d._effective_column() == 1
        d.layout(BoxConstraints(0, 600, 0, 600))
        # 单列：每项独占一行
        assert d._cell_rects[0][2] == pytest.approx(600)
        assert d._cell_rects[1][1] > d._cell_rects[0][1]

    def test_responsive_fallback(self, monkeypatch):
        class _Data:
            breakpoint = "sm"

        monkeypatch.setattr(
            "tiny_gui.ui.display.descriptions.MediaQuery.of", staticmethod(lambda comp: _Data())
        )
        d = Descriptions(column={"md": 2})
        assert d._effective_column() == 3

    def test_invalid_column(self):
        with pytest.raises(ValueError):
            Descriptions(column=0)
        with pytest.raises(ValueError):
            Descriptions(column={"xxl": 2})
        with pytest.raises(ValueError):
            Descriptions(column={"xs": 0})


class TestDescriptionsLayoutModes:
    def test_vertical_positions(self):
        d = Descriptions(
            items=[DescriptionsItem(key="a", label="标签", children="内容")],
            layout="vertical",
        )
        assert d.layout_mode == DescriptionsLayout.VERTICAL
        d.layout(BoxConstraints(0, 600, 0, 600))
        label = next(w for w in d._managed if isinstance(w, Text) and w.text == "标签:")
        content = next(w for w in d._managed if isinstance(w, Text) and w.text == "内容")
        assert content.offset_y > label.offset_y
        assert label.offset_x == content.offset_x

    def test_horizontal_positions(self):
        d = Descriptions(items=[DescriptionsItem(key="a", label="标签", children="内容")])
        d.layout(BoxConstraints(0, 600, 0, 600))
        label = next(w for w in d._managed if isinstance(w, Text) and w.text == "标签:")
        content = next(w for w in d._managed if isinstance(w, Text) and w.text == "内容")
        assert content.offset_x > label.offset_x
        assert content.offset_y == label.offset_y

    def test_component_label_and_content(self):
        label = Text(text="自定义标签")
        content = Text(text="自定义内容")
        d = Descriptions(items=[DescriptionsItem(key="a", label=label, children=content)])
        d.layout(BoxConstraints(0, 600, 0, 600))
        assert label.parent is d and content.parent is d
        assert content.offset_x > label.offset_x

    def test_bordered_bands(self):
        d = Descriptions(items=_items(2), bordered=True)
        d.layout(BoxConstraints(0, 600, 0, 600))
        assert len(d._bands) == 2

    def test_vertical_band_stops_before_content(self):
        d = Descriptions(
            items=[DescriptionsItem(key="a", label="标签", children="内容")],
            layout="vertical",
            bordered=True,
        )
        d.layout(BoxConstraints(0, 600, 0, 600))
        content = next(w for w in d._managed if isinstance(w, Text) and w.text == "内容")
        band = d._bands[0]
        assert band[1] + band[3] <= content.offset_y
        assert band[1] + band[3] <= d._cell_rects[0][1] + d._cell_rects[0][3]

    def test_bordered_cells_share_row_height(self):
        items = [
            DescriptionsItem(key="a", label="A", children="短"),
            DescriptionsItem(key="b", label="B", children="第一行\n第二行"),
        ]
        d = Descriptions(items=items, bordered=True, column=2)
        d.layout(BoxConstraints(0, 600, 0, 600))
        rects = d._cell_rects
        assert rects[0][3] == rects[1][3] > 38
        # 标签带与单元格边框保持同高，避免行内边框错位
        assert d._bands[0][3] == rects[0][3]

    def test_unbordered_no_bands(self):
        d = Descriptions(items=_items(2))
        d.layout(BoxConstraints(0, 600, 0, 600))
        assert d._bands == []


class TestDescriptionsSizes:
    def test_size_metrics(self):
        d = Descriptions(items=_items(1), size="large")
        assert d.size == ComponentSize.LARGE
        metrics = descriptions_metrics(ComponentSize.LARGE)
        labels = [w for w, kind in d._texts if kind == "label"]
        assert labels[0].font_size == metrics["label_font_size"]

    def test_size_change_updates_fonts(self):
        d = Descriptions(items=_items(1), size="small")
        d.size = ComponentSize.LARGE
        metrics = descriptions_metrics(ComponentSize.LARGE)
        labels = [w for w, kind in d._texts if kind == "label"]
        assert labels[0].font_size == metrics["label_font_size"]

    def test_theme_change_updates_fonts(self):
        d = Descriptions(items=_items(1))
        called = []
        d.request_layout = lambda: called.append(True)
        d._on_theme_changed("light")
        assert called
