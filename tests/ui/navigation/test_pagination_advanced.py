"""Pagination P1：show_size_changer / quick_jumper / simple / disabled 测试。"""

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Pagination, Window


def _mount(pagination, width=700, height=120):
    win = Window(title="t", width=width, height=height, children=[pagination])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


class TestPageSizeChanger:
    def test_creates_select_and_changes_size(self):
        changes = []
        pagination = Pagination(
            total=100,
            page_size=10,
            show_size_changer=True,
            on_change=lambda page, size: changes.append((page, size)),
        )
        _, runner = _mount(pagination)
        try:
            assert pagination._size_select is not None
            assert pagination._size_inner is not None
            assert pagination._size_rect is not None
            pagination._on_size_changed("20")
            assert pagination.page_size == 20
            assert pagination.current == 1
            assert pagination._size_inner.value == "20"
            assert changes == [(1, 20)]
            assert pagination._total_pages == 5
        finally:
            runner.teardown()

    def test_page_size_setter_syncs_select(self):
        pagination = Pagination(total=100, show_size_changer=True)
        pagination.page_size = 50
        assert pagination._size_inner is not None
        assert pagination._size_inner.value == "50"

    def test_toggle_size_changer_runtime(self):
        pagination = Pagination(total=100)
        assert pagination._size_select is None
        pagination.show_size_changer = True
        assert pagination._size_select is not None
        pagination.show_size_changer = False
        assert pagination._size_select is None


class TestQuickJumper:
    def test_jump_to_page(self):
        changes = []
        pagination = Pagination(
            total=100,
            page_size=10,
            quick_jumper=True,
            on_change=lambda page, size: changes.append((page, size)),
        )
        _, runner = _mount(pagination)
        try:
            assert pagination._jump_input is not None
            assert pagination._jump_rect is not None
            inner = pagination._jump_input._children[0]
            inner.value = "3"
            pagination._on_jump_submit()
            assert pagination.current == 3
            assert inner.value == ""
            assert changes == [(3, 10)]
        finally:
            runner.teardown()

    def test_jump_clamped(self):
        pagination = Pagination(total=100, page_size=10, quick_jumper=True)
        _, runner = _mount(pagination)
        try:
            inner = pagination._jump_input._children[0]
            inner.value = "999"
            pagination._on_jump_submit()
            assert pagination.current == 10
        finally:
            runner.teardown()

    def test_invalid_jump_clears_input(self):
        pagination = Pagination(total=100, quick_jumper=True)
        _, runner = _mount(pagination)
        try:
            inner = pagination._jump_input._children[0]
            inner.value = "abc"
            pagination._on_jump_submit()
            assert pagination.current == 1
            assert inner.value == ""
        finally:
            runner.teardown()


class TestSimplePagination:
    def test_simple_rects_and_render(self):
        pagination = Pagination(total=100, page_size=10, current=2, simple=True)
        _, runner = _mount(pagination)
        try:
            assert len(pagination._get_pager_rects()) == 3
            ctx = runner.pump_frame()
            assert "2 / 10" in ctx.texts()
            assert pagination._size_rect is None
        finally:
            runner.teardown()

    def test_simple_total_width_smaller(self):
        simple = Pagination(total=1000, page_size=10, simple=True)
        full = Pagination(total=1000, page_size=10)
        assert simple.get_preferred_size()[0] < full.get_preferred_size()[0]


class TestDisabledPagination:
    def test_disabled_blocks_click(self):
        changes = []
        pagination = Pagination(total=100, page_size=10, disabled=True, on_change=lambda p, s: changes.append(p))
        _, runner = _mount(pagination)
        try:
            rects = pagination._get_pager_rects()
            next_rect = rects[-1]
            _, rx, _, rw, rh = next_rect
            offset = pagination._get_offset_x()
            runner.click(int(offset + rx + rw / 2), int(rh / 2))
            assert changes == []
            assert pagination.current == 1
        finally:
            runner.teardown()

    def test_disabled_propagates_to_widgets(self):
        pagination = Pagination(total=100, show_size_changer=True, quick_jumper=True, disabled=True)
        _, runner = _mount(pagination)
        try:
            assert pagination._size_inner.disabled is True
            assert pagination._jump_input._children[0].disabled is True
            pagination.disabled = False
            assert pagination._size_inner.disabled is False
        finally:
            runner.teardown()
