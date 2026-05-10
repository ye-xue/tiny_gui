from tiny_gui.ui import Component, BoxConstraints, Carousel, Text


class TestCarousel:

    def test_default(self):
        c = Carousel()
        assert c.autoplay is True
        assert c.interval == 3000
        assert c.show_arrows is True
        assert c.show_indicators is True
        assert c.current_index == 0

    def test_with_items(self):
        items = [Text(text=f"页面{i}") for i in range(3)]
        c = Carousel(items=items)
        assert c.current_index == 0

    def test_autoplay_false(self):
        c = Carousel(autoplay=False)
        assert c.autoplay is False

    def test_interval(self):
        c = Carousel(interval=5000)
        assert c.interval == 5000

    def test_no_arrows(self):
        c = Carousel(show_arrows=False)
        assert c.show_arrows is False

    def test_no_indicators(self):
        c = Carousel(show_indicators=False)
        assert c.show_indicators is False

    def test_layout(self):
        items = [Text(text=f"页面{i}") for i in range(3)]
        c = Carousel(items=items)
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        assert w > 0
        assert h > 0

    def test_layout_empty(self):
        c = Carousel()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = c.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_current_index_setter(self):
        items = [Text(text=f"页面{i}") for i in range(3)]
        c = Carousel(items=items)
        c.current_index = 2
        assert c.current_index == 2

    def test_current_index_wraps(self):
        items = [Text(text=f"页面{i}") for i in range(3)]
        c = Carousel(items=items)
        c.current_index = 10
        assert c.current_index == 10 % 3
