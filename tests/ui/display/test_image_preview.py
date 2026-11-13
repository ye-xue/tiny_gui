"""Image preview / PreviewGroup / fallback / on_error 测试。"""

import base64

from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Image, PreviewGroup, Text, Window

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def _mount(root, width=600, height=420):
    win = Window(title="t", width=width, height=height, children=[root])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


class TestImagePreview:
    def test_preview_click_opens_mask(self):
        image = Image(src=PNG_1X1, width=120, height=90, preview=True)
        win, runner = _mount(image)
        try:
            runner.click(60, 45)
            runner.pump_frame()
            assert len(win.overlays) >= 1
            mask = win.overlays[-1]
            assert mask.visible
            mask.hide()
        finally:
            runner.teardown()

    def test_preview_disabled_no_overlay(self):
        image = Image(src=PNG_1X1, width=120, height=90)
        win, runner = _mount(image)
        try:
            runner.click(60, 45)
            assert len(win.overlays) == 0
        finally:
            runner.teardown()


class TestImageFallback:
    def test_invalid_src_uses_fallback_src(self):
        errors = []
        image = Image(src=b"not-an-image", fallback=PNG_1X1, width=80, height=60, on_error=errors.append)
        _, runner = _mount(image)
        try:
            runner.pump_frame()
            assert image._load_failed is True
            assert errors and errors[0] == b"not-an-image"
            assert image._natural_width >= 1
        finally:
            runner.teardown()

    def test_invalid_src_uses_fallback_component(self):
        fallback = Text("加载失败")
        image = Image(src=b"broken", fallback=fallback, width=120, height=80)
        _, runner = _mount(image)
        try:
            runner.pump_frame()
            assert image._load_failed is True
            assert fallback.parent is image
            ctx = runner.pump_frame()
            assert "加载失败" in ctx.texts()
        finally:
            runner.teardown()

    def test_on_error_called_once(self):
        errors = []
        image = Image(src=b"broken", on_error=lambda src: errors.append(src), width=80, height=60)
        _, runner = _mount(image)
        try:
            runner.pump_frame()
            runner.pump_frame()
            assert len(errors) == 1
        finally:
            runner.teardown()

    def test_src_change_resets_failure(self):
        image = Image(src=b"broken", width=80, height=60)
        _, runner = _mount(image)
        try:
            runner.pump_frame()
            assert image._load_failed is True
            image.src = PNG_1X1
            runner.pump_frame()
            assert image._load_failed is False
        finally:
            runner.teardown()


class TestPreviewGroup:
    def test_group_builds_thumbnails(self):
        group = PreviewGroup(sources=[PNG_1X1, PNG_1X1], width=80, height=60)
        _, runner = _mount(group)
        try:
            assert len(group._sources) == 2
            assert group.get_preferred_size()[0] > 0
            runner.pump_frame()
            assert group.width > 0
        finally:
            runner.teardown()

    def test_group_click_opens_preview(self):
        group = PreviewGroup(sources=[PNG_1X1, PNG_1X1], width=80, height=60)
        win, runner = _mount(group)
        try:
            runner.click(20, 20)
            runner.pump_frame()
            assert len(win.overlays) >= 1
        finally:
            runner.teardown()

    def test_sources_update_rebuilds(self):
        group = PreviewGroup(sources=[PNG_1X1], width=60, height=40)
        group.sources = [PNG_1X1, PNG_1X1, PNG_1X1]
        assert len(group.sources) == 3
