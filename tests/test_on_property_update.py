"""
测试组件的响应式属性绑定

验证响应式属性通过 setattr 正确更新
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import create_signal
from tiny_gui.ui.display.text import Text
from tiny_gui.ui.layouts.column import Column


def test_on_property_update_hook():
    """测试响应式属性绑定正确更新组件属性"""

    print("=" * 60)
    print("测试响应式属性绑定")
    print("=" * 60)

    count, set_count = create_signal(0)

    text_comp = Text(text=count, font_size=24)

    print("[OK] 初始值:", text_comp.text)
    assert text_comp.text == 0

    set_count(5)

    print("[OK] 更新后:", text_comp.text)
    assert text_comp.text == 5

    assert text_comp._measured_size is None, "Text 组件的测量缓存应该被清除"
    assert text_comp._lines == [], "Text 组件的行缓存应该被清除"

    print("\n[OK] 所有测试通过！")
    print("- 响应式属性绑定正确更新了组件属性")
    print("- Text 组件正确清除了测量缓存")


def test_custom_component_override():
    """测试自定义组件的属性更新"""

    print("\n" + "=" * 60)
    print("测试自定义组件的属性更新")
    print("=" * 60)

    class CustomText(Text):
        def __init__(self, **kwargs):
            self.update_log = []
            super().__init__(**kwargs)

        @property
        def text(self):
            return self._text if hasattr(self, '_text') else ""

        @text.setter
        def text(self, value):
            if hasattr(self, 'update_log'):
                self.update_log.append({
                    'prop': 'text',
                    'old': self._text if hasattr(self, '_text') else None,
                    'new': value
                })
            Text.text.fset(self, value)

    value, set_value = create_signal("initial")

    custom = CustomText(text=value)

    print("[OK] 初始值:", custom.text)
    assert custom.text == "initial"
    initial_count = len(custom.update_log)
    assert initial_count > 0

    custom.update_log.clear()

    set_value("updated")

    print("[OK] 更新后:", custom.text)
    assert custom.text == "updated"
    assert len(custom.update_log) == 1
    assert custom.update_log[0]['prop'] == 'text'

    print("\n[OK] 自定义组件测试通过！")
    print("- 自定义组件通过重写 setter 捕获属性更新")
    print("- 响应式绑定正常触发属性更新")


if __name__ == "__main__":
    test_on_property_update_hook()
    test_custom_component_override()

    print("\n" + "=" * 60)
    print("[ALL PASS] 所有测试完成！")
    print("=" * 60)
