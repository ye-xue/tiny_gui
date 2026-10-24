"""T1.2 测试辅助：记录挂载 / 卸载次数的探针组件。"""

from tiny_gui.ui import Text


class LifecycleProbe(Text):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.mount_count = 0
        self.unmount_count = 0

    def on_mount(self):
        self.mount_count += 1

    def on_unmount(self):
        self.unmount_count += 1
