from tiny_gui.ui import Component, BoxConstraints, Pagination


class TestPagination:

    def test_default(self):
        p = Pagination()
        assert p.total == 0
        assert p.page_size == 10
        assert p.current == 1
        assert p.show_total is True

    def test_with_total(self):
        p = Pagination(total=100)
        assert p.total == 100

    def test_page_size(self):
        p = Pagination(total=100, page_size=20)
        assert p.page_size == 20

    def test_current(self):
        p = Pagination(total=100, current=3)
        assert p.current == 3

    def test_total_pages(self):
        p = Pagination(total=100, page_size=10)
        assert p._total_pages == 10

    def test_total_pages_round_up(self):
        p = Pagination(total=95, page_size=10)
        assert p._total_pages == 10

    def test_layout(self):
        p = Pagination(total=100)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = p.layout(constraints)
        assert w > 0
        assert h > 0

    def test_pagers(self):
        p = Pagination(total=100, page_size=10, current=1, pager_count=7)
        pagers = p._get_pagers()
        assert len(pagers) > 0
        assert 1 in pagers
