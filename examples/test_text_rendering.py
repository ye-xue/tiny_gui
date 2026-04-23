"""
文本渲染测试

测试不同长度、不同字符组合的文本显示情况
用于排查文本截断问题
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.ui import Window, Column, Row, SizedBox, Text
from tiny_gui.core import Signal


def main():
    """文本渲染测试"""
    
    # ✅ 启用文本边框调试
    os.environ['DEBUG_TEXT_BORDERS'] = '1'
    
    print("=" * 60)
    print("文本渲染测试")
    print("=" * 60)
    
    # 创建窗口
    window = Window(
        title="文本渲染测试",
        width=600,
        height=700,
        children=[
            Column(
                cross_axis_align='start',
                children=[
                    # 标题
                    Text(text=" 文本渲染测试", font_size=20, bold=True),
                    SizedBox(height=20),
                    
                    # 测试1：不同长度的中文
                    Text(text="测试1：短文本", font_size=14, type="primary"),
                    Text(text="测试1：中等长度文本测试", font_size=14, type="primary"),
                    Text(text="测试1：这是一个非常长的文本，用于测试长文本的显示是否正常", font_size=14, type="primary"),
                    SizedBox(height=15),
                    
                    # 测试2：混合中英文
                    Text(text="测试2：Text 组件", font_size=14, type="success"),
                    Text(text="测试2：Text Component Test", font_size=14, type="success"),
                    Text(text="测试2：💡 Text 组件直接接收 Computed 对象", font_size=14, type="success"),
                    SizedBox(height=15),
                    
                    # 测试3：纯英文
                    Text(text="Test 3: Short", font_size=14, type="info"),
                    Text(text="Test 3: Medium length text", font_size=14, type="info"),
                    Text(text="Test 3: This is a very long text to test rendering", font_size=14, type="info"),
                    SizedBox(height=15),
                    
                    # 测试4：特殊字符
                    Text(text="测试4：特殊字符 !@#$%", font_size=14, type="warning"),
                    Text(text="测试4：数字 123456789", font_size=14, type="warning"),
                    Text(text="测试4：混合 中文English123", font_size=14, type="warning"),
                    SizedBox(height=15),
                    
                    # 测试5：精确测量文本（之前出问题的文本）
                    Text(text="💡 Text 组件直接接收 Computed 对象", font_size=12, type="danger"),
                    Text(text="无需手动订阅，自动更新 UI", font_size=12, type="danger"),
                    SizedBox(height=15),
                    
                    # 测试6：不同字号
                    Text(text="字号10px测试文本", font_size=10),
                    Text(text="字号12px测试文本", font_size=12),
                    Text(text="字号14px测试文本", font_size=14),
                    Text(text="字号16px测试文本", font_size=16),
                    Text(text="字号18px测试文本", font_size=18),
                    Text(text="字号20px测试文本", font_size=20),
                    SizedBox(height=15),
                    
                    # 提示
                    Text(text="💡 请检查每行文本是否完整显示，特别是最后一个字符", font_size=12, type="info"),
                ],
                padding=30
            )
        ]
    )
    
    # 运行窗口
    window.run()


if __name__ == "__main__":
    main()
