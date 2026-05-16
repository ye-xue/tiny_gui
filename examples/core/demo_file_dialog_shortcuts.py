"""
文件对话框 + 键盘快捷键 演示

文件对话框：
  - 单文件选择 (Ctrl+O)
  - 多文件选择 (Ctrl+Shift+O)
  - 文件夹选择 (Ctrl+D)
  - 保存文件   (Ctrl+S)

键盘快捷键系统：
  - Shortcuts 组件声明快捷键映射
  - Actions 组件提供回调处理
  - 支持 Ctrl/Shift/Alt 修饰键
"""

from tiny_gui import (
    Window, Column, Row, Text, Button, SizedBox,
    Shortcut, Shortcuts, Actions,
)
from tiny_gui.ui.core import BoxConstraints
from tiny_gui.platform.rendering import Rect, Color, Font


class FileShortcutDemo(Column):

    def __init__(self):
        super().__init__()
        self._result_text = "等待操作..."

        self._build_ui()

    def _build_ui(self):
        self._children.clear()

        result_label = Text(
            text=self._result_text,
            font_size=12,
            selectable=True,
        )

        actions = Actions(
            actions={
                "open_file": self._on_open_file,
                "open_files": self._on_open_files,
                "open_folder": self._on_open_folder,
                "save_file": self._on_save_file,
            },
            child=Shortcuts(
                shortcuts={
                    Shortcut(ctrl=True, key="O"): "open_file",
                    Shortcut(ctrl=True, shift=True, key="O"): "open_files",
                    Shortcut(ctrl=True, key="D"): "open_folder",
                    Shortcut(ctrl=True, key="S"): "save_file",
                },
                child=Column(
                    children=[
                        SizedBox(height=10),
                        Text(text="文件对话框 + 快捷键演示", font_size=18, bold=True),
                        SizedBox(height=15),
                        Row(
                            children=[
                                Button(text="打开文件 (Ctrl+O)", on_click=self._on_open_file),
                                SizedBox(width=10),
                                Button(text="多文件 (Ctrl+Shift+O)", on_click=self._on_open_files),
                            ],
                            spacing=10,
                        ),
                        SizedBox(height=10),
                        Row(
                            children=[
                                Button(text="选择文件夹 (Ctrl+D)", on_click=self._on_open_folder),
                                SizedBox(width=10),
                                Button(text="保存文件 (Ctrl+S)", on_click=self._on_save_file),
                            ],
                            spacing=10,
                        ),
                        SizedBox(height=20),
                        Text(text="操作结果：", font_size=14, bold=True),
                        SizedBox(height=5),
                        result_label,
                        SizedBox(height=20),
                        Text(
                            text="提示：点击按钮或使用快捷键均可触发",
                            font_size=11,
                        ),
                    ],
                    spacing=5,
                ),
            ),
        )

        self.add_child(actions)

    def _get_wm(self):
        parent = self.parent
        while parent:
            if hasattr(parent, 'wm'):
                return parent.wm
            parent = parent.parent
        return None

    def _on_open_file(self):
        wm = self._get_wm()
        if not wm:
            self._result_text = "错误：无法获取窗口管理器"
            self._rebuild()
            return
        result = wm.open_file_dialog(
            title="选择文件",
            filters=[("Python 文件", "*.py"), ("文本文件", "*.txt"), ("所有文件", "*.*")],
        )
        if result:
            self._result_text = f"选中文件：{result}"
        else:
            self._result_text = "已取消"
        self._rebuild()

    def _on_open_files(self):
        wm = self._get_wm()
        if not wm:
            self._result_text = "错误：无法获取窗口管理器"
            self._rebuild()
            return
        result = wm.open_file_dialog(
            title="选择多个文件",
            filters=[("图片文件", "*.png;*.jpg;*.bmp"), ("所有文件", "*.*")],
            multi_select=True,
        )
        if result:
            self._result_text = f"选中 {len(result)} 个文件：\n" + "\n".join(result)
        else:
            self._result_text = "已取消"
        self._rebuild()

    def _on_open_folder(self):
        wm = self._get_wm()
        if not wm:
            self._result_text = "错误：无法获取窗口管理器"
            self._rebuild()
            return
        result = wm.open_folder_dialog(title="选择文件夹")
        if result:
            self._result_text = f"选中文件夹：{result}"
        else:
            self._result_text = "已取消"
        self._rebuild()

    def _on_save_file(self):
        wm = self._get_wm()
        if not wm:
            self._result_text = "错误：无法获取窗口管理器"
            self._rebuild()
            return
        result = wm.save_file_dialog(
            title="保存文件",
            filters=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            default_extension="txt",
            default_filename="output.txt",
        )
        if result:
            self._result_text = f"保存路径：{result}"
        else:
            self._result_text = "已取消"
        self._rebuild()

    def _rebuild(self):
        self._build_ui()
        self.request_layout()


def main():
    window = Window(
        title="文件对话框 + 快捷键演示",
        width=700,
        height=500,
        child=FileShortcutDemo(),
    )
    window.run()


if __name__ == "__main__":
    main()