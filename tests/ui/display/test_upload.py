"""Upload 文件上传组件测试。"""

from tiny_gui.core.events import DropFilesEvent, DropFilesInputEvent, EventType
from tiny_gui.platform.headless import HeadlessRunner
from tiny_gui.ui import Upload, Window


def _mount(upload, width=600, height=420):
    win = Window(title="t", width=width, height=height, children=[upload])
    runner = HeadlessRunner(win)
    runner.setup()
    runner.pump_frame()
    return win, runner


def _make_file(tmp_path, name, content=b"x"):
    path = tmp_path / name
    path.write_bytes(content)
    return str(path)


class TestUploadFiles:
    def test_add_files_and_change_callback(self, tmp_path):
        changes = []
        upload = Upload(on_change=lambda files: changes.append(list(files)))
        _, runner = _mount(upload)
        try:
            a = _make_file(tmp_path, "a.txt")
            b = _make_file(tmp_path, "b.txt")
            added = upload.add_files([a, b])
            assert len(added) == 2
            assert [f.name for f in upload.files] == ["a.txt", "b.txt"]
            assert changes[-1][0].path == a
        finally:
            runner.teardown()

    def test_type_filter(self, tmp_path):
        rejected = []
        upload = Upload(file_types=[".png"], on_reject=lambda path, reason: rejected.append(reason))
        _, runner = _mount(upload)
        try:
            ok = _make_file(tmp_path, "a.png")
            bad = _make_file(tmp_path, "b.txt")
            added = upload.add_files([ok, bad])
            assert [f.name for f in added] == ["a.png"]
            assert len(rejected) == 1 and "类型" in rejected[0]
        finally:
            runner.teardown()

    def test_size_limit(self, tmp_path):
        rejected = []
        upload = Upload(max_size=4, on_reject=lambda path, reason: rejected.append(reason))
        _, runner = _mount(upload)
        try:
            small = _make_file(tmp_path, "small.bin", b"123")
            big = _make_file(tmp_path, "big.bin", b"123456")
            upload.add_files([small, big])
            assert [f.name for f in upload.files] == ["small.bin"]
            assert len(rejected) == 1 and "大小" in rejected[0]
        finally:
            runner.teardown()

    def test_multiple_false(self):
        upload = Upload(multiple=False)
        _, runner = _mount(upload)
        try:
            upload.add_files(["C:/a.txt"])
            upload.add_files(["C:/b.txt"])
            assert [f.name for f in upload.files] == ["a.txt"]
        finally:
            runner.teardown()

    def test_deduplicate(self, tmp_path):
        upload = Upload()
        _, runner = _mount(upload)
        try:
            path = _make_file(tmp_path, "a.txt")
            upload.add_files([path])
            upload.add_files([path])
            assert len(upload.files) == 1
        finally:
            runner.teardown()

    def test_remove_and_clear(self, tmp_path):
        changes = []
        upload = Upload(on_change=lambda files: changes.append(len(files)))
        _, runner = _mount(upload)
        try:
            a = _make_file(tmp_path, "a.txt")
            b = _make_file(tmp_path, "b.txt")
            upload.add_files([a, b])
            assert upload.remove_file("a.txt") is True
            assert [f.name for f in upload.files] == ["b.txt"]
            upload.clear()
            assert upload.files == []
            assert changes[-1] == 0
            assert upload.remove_file("missing") is False
        finally:
            runner.teardown()


class TestUploadProgress:
    def test_progress_and_status(self):
        upload = Upload(files=[])
        _, runner = _mount(upload)
        try:
            upload.add_files(["C:/a.bin"])
            entry = upload.files[0]
            upload.set_progress(entry, 40)
            assert entry.progress == 40
            assert entry.status == "uploading"
            upload.set_progress(entry, 100)
            assert entry.status == "done"
            upload.set_progress(entry, 10, status="error")
            assert entry.status == "error"
        finally:
            runner.teardown()


class TestUploadDrop:
    def test_drop_dispatch(self, tmp_path):
        upload = Upload()
        win, runner = _mount(upload)
        try:
            path = _make_file(tmp_path, "drop.txt")
            event = DropFilesInputEvent(
                EventType.DROP_FILES,
                DropFilesEvent(files=[path], x=20, y=20),
                source=win.hwnd,
            )
            win.handle_event(event)
            runner.pump_frame()
            assert [f.name for f in upload.files] == ["drop.txt"]
        finally:
            runner.teardown()

    def test_drop_outside_ignored(self, tmp_path):
        upload = Upload()
        win, runner = _mount(upload)
        try:
            path = _make_file(tmp_path, "drop.txt")
            event = DropFilesInputEvent(
                EventType.DROP_FILES,
                DropFilesEvent(files=[path], x=590, y=400),
                source=win.hwnd,
            )
            win.handle_event(event)
            assert upload.files == []
        finally:
            runner.teardown()


class TestUploadRender:
    def test_renders_drop_zone_and_rows(self, tmp_path):
        upload = Upload()
        _, runner = _mount(upload)
        try:
            path = _make_file(tmp_path, "render.txt")
            upload.add_files([path])
            ctx = runner.pump_frame()
            assert "点击或拖拽文件到此区域" in ctx.texts()
            assert "render.txt" in ctx.texts()
        finally:
            runner.teardown()

    def test_remove_button_click(self, tmp_path):
        upload = Upload()
        _, runner = _mount(upload)
        try:
            path = _make_file(tmp_path, "remove.txt")
            upload.add_files([path])
            runner.pump_frame()
            x, y, w, h = upload._remove_rects[0]
            runner.click(int(x + w / 2), int(y + h / 2))
            assert upload.files == []
        finally:
            runner.teardown()
