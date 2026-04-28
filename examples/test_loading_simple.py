"""
简单测试 Loading 组件
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui import Window, Column, Loading


def main():
    window = Window(
        title="Loading 测试",
        width=500,
        height=400
    )
    
    loading = Loading(
        loading=True,
        text="加载中...",
        spinner_size=40,
        font_size=14
    )
    
    column = Column(
        cross_axis_align='center',
        main_axis_align='center',
        children=[loading]
    )
    
    window.add_child(column)
    window.run()


if __name__ == "__main__":
    main()
