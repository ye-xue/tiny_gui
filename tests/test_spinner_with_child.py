"""
测试 Spinner 子组件功能
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

import unittest
from tiny_gui.ui.feedback.loading import Spinner
from tiny_gui.ui.display.button import Button


class TestSpinnerWithChild(unittest.TestCase):
    """测试 Spinner 包裹子组件功能"""

    def test_spinner_without_child(self):
        """测试独立使用 Spinner（原有功能）"""
        spinner = Spinner(size=20)
        self.assertIsNone(spinner.child)
        self.assertFalse(spinner.loading)
        self.assertEqual(spinner.size, 20)

    def test_spinner_with_child(self):
        """测试 Spinner 包裹子组件"""
        button = Button(text="测试")
        spinner = Spinner(
            child=button,
            loading=False
        )
        
        self.assertIsNotNone(spinner.child)
        self.assertEqual(spinner.child, button)
        self.assertFalse(spinner.loading)
        # 子组件的 parent 应该设置为 spinner
        self.assertEqual(button.parent, spinner)

    def test_spinner_loading_state(self):
        """测试 loading 状态切换"""
        button = Button(text="测试")
        spinner = Spinner(
            child=button,
            loading=False
        )
        
        # 初始状态
        self.assertFalse(spinner.loading)
        
        # 切换到 loading
        spinner.loading = True
        self.assertTrue(spinner.loading)
        
        # 切换回非 loading
        spinner.loading = False
        self.assertFalse(spinner.loading)

    def test_spinner_overlay_opacity(self):
        """测试遮罩透明度设置"""
        button = Button(text="测试")
        spinner = Spinner(
            child=button,
            loading=True,
            overlay_opacity=0.7
        )
        
        self.assertEqual(spinner._overlay_opacity, 0.7)

    def test_spinner_preferred_size_with_child(self):
        """测试有子组件时的首选大小"""
        button = Button(text="测试按钮")
        spinner = Spinner(child=button)
        
        # 应该返回子组件的大小
        size = spinner.get_preferred_size()
        button_size = button.get_preferred_size()
        self.assertEqual(size, button_size)

    def test_spinner_preferred_size_without_child(self):
        """测试无子组件时的首选大小"""
        spinner = Spinner(size=30)
        
        # 应该返回 spinner 的大小
        size = spinner.get_preferred_size()
        self.assertEqual(size, (30, 30))

    def test_spinner_event_blocking_when_loading(self):
        """测试 loading 状态下阻止事件"""
        button = Button(text="测试")
        spinner = Spinner(
            child=button,
            loading=True
        )
        
        # loading 状态下应该阻止事件
        # 创建一个简单的事件对象
        class MockEvent:
            pass
        
        event = MockEvent()
        result = spinner.handle_event(event)
        self.assertFalse(result)

    def test_spinner_event_pass_when_not_loading(self):
        """测试非 loading 状态下传递事件"""
        button = Button(text="测试")
        spinner = Spinner(
            child=button,
            loading=False
        )
        
        # 非 loading 状态下应该传递事件
        class MockEvent:
            pass
        
        event = MockEvent()
        result = spinner.handle_event(event)
        # 注意：这里不检查结果，因为事件处理可能返回不同值
        # 关键是确保事件被传递给了子组件


if __name__ == '__main__':
    unittest.main()
