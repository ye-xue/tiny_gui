"""Tag.closable 运行期切换的生命周期一致性"""

from tiny_gui.ui import Tag


def test_closable_toggle_mounts_and_unmounts_icon():
    tag = Tag(text="标签")
    tag.mount()

    tag.closable = True
    icon = tag._close_icon
    assert icon is not None
    assert icon in tag._children
    assert icon._is_mounted is True, "运行期新增的关闭图标应随父组件挂载"

    tag.closable = False
    assert icon not in tag._children
    assert icon._is_mounted is False, "移除的关闭图标应被卸载"
