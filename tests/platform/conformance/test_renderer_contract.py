"""IRenderer 接口契约（headless 与 d2d 双后端参数化）"""

from tests._image_data import make_bmp, make_png
from tiny_gui.core import Font, Rect
from tiny_gui.platform.rendering import IRenderer


class TestRendererContract:
    def test_subclass_and_no_abstract_left(self, renderer):
        assert isinstance(renderer, IRenderer)
        assert not type(renderer).__abstractmethods__
        # create_context 已从接口移除（独立上下文统一走 create_measure_context）
        assert not hasattr(IRenderer, "create_context")

    def test_measure_text_returns_floats(self, renderer):
        width, height = renderer.measure_text("Hello世界", Font(size=14))
        assert isinstance(width, float) and isinstance(height, float)
        assert width > 0 and height > 0

    def test_measure_image_png_bmp(self, renderer):
        assert renderer.measure_image(make_png(64, 32)) == (64.0, 32.0)
        assert renderer.measure_image(make_bmp(9, 5)) == (9.0, 5.0)
        assert renderer.measure_image(b"not an image") == (0.0, 0.0)

    def test_measure_image_cached_deterministic(self, renderer):
        data = make_png(20, 10)
        assert renderer.measure_image(data) == renderer.measure_image(data)

    def test_get_client_rect_returns_rect(self, renderer):
        rect = renderer.get_client_rect(0)
        assert isinstance(rect, Rect)
        assert rect.width >= 0 and rect.height >= 0

    def test_set_window_scale_factor_no_crash(self, renderer):
        renderer.set_window_scale_factor(0, 1.5)
        renderer.set_window_scale_factor(0, 1.0)

    def test_performance_stats_keys(self, renderer):
        stats = renderer.get_performance_stats()
        assert isinstance(stats, dict)
        assert {"fps", "frame_time_ms", "draw_calls"} <= set(stats)

    def test_measure_context_roundtrip(self, renderer):
        context = renderer.create_measure_context(0)
        assert context is not None
        width, height = context.measure_text("abc", Font(size=14))
        assert width > 0 and height > 0
        renderer.release_measure_context(0, context)
