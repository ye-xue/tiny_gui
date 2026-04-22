"""
UI组件完整测试程序
展示所有可用的UI组件及其用法
"""

import sys
import os

# 添加src目录到路径（开发时使用）
# 如果已安装包，这行可以注释掉
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from tiny_gui.ui import Window, Column, Row, Text, Button, Tag, Badge, Divider, Input, Container, Padding, SizedBox, Center, Align, Expanded, Loading, ListView
from tiny_gui.theme.styles import ThemeColors
from tiny_gui.theme import toggle_dark_mode, get_current_theme


def create_test_ui():
    """创建包含所有UI组件的测试界面"""

    # ===== 主题切换按钮（固定在顶部）=====
    def on_theme_toggle():
        toggle_dark_mode()
        print(f"✅ 已切换到{'深色' if get_current_theme() == 'dark' else '浅色'}主题")

    theme_button = Button(
        text="🌓 切换主题",
        type="primary",
        height=36,
        on_click=on_theme_toggle
    )

    # ===== 第一部分：基础显示组件 =====
    section1_title = Text(text="1. 基础显示组件", type="primary",
                          bold=True, font_size=18)

    # Text组件
    text_normal = Text(text="普通文本")
    text_primary = Text(text="主要文本", type="primary")
    text_success = Text(text="成功文本", type="success")
    text_warning = Text(text="警告文本", type="warning")
    text_danger = Text(text="危险文本", type="danger")

    texts_row = Row(
        children=[text_normal, text_primary,
                  text_success, text_warning, text_danger]
    )
    texts_row.spacing = 15

    # Tag组件
    tag_default = Tag(text="默认标签")
    tag_primary = Tag(text="主要标签", type="primary")
    tag_success = Tag(text="成功标签", type="success")
    tag_warning = Tag(text="警告标签", type="warning")
    tag_danger = Tag(text="危险标签", type="danger")
    tag_info = Tag(text="信息标签", type="info")

    tags_row = Row(
        children=[tag_default, tag_primary, tag_success,
                  tag_warning, tag_danger, tag_info]
    )
    tags_row.spacing = 10

    # Badge组件
    badge_small = Badge(value=1, size=16)
    badge_normal = Badge(value=5)
    badge_large = Badge(value=99, size=24, font_size=14)
    badge_overflow = Badge(value=150, max_value=99)
    badge_dot = Badge(value=0, is_dot=True)
    badge_primary = Badge(value=3, type="primary")
    badge_success = Badge(value=7, type="success")

    badges_row = Row(
        children=[badge_small, badge_normal, badge_large,
                  badge_overflow, badge_dot, badge_primary, badge_success]
    )
    badges_row.spacing = 15

    # Divider组件
    divider1 = Divider(text="分隔线")
    divider2 = Divider()

    # ===== 第二部分：表单组件 =====
    section2_title = Text(text="2. 表单组件", type="primary",
                          bold=True, font_size=18)

    # Input组件
    input_basic = Input(placeholder="基本输入框")
    input_custom = Input(
        placeholder="自定义样式",
        height=50,
        padding_x=20,
        font_size=16
    )

    # ===== 第三部分：按钮组件 =====
    section3_title = Text(text="3. 按钮组件", type="primary",
                          bold=True, font_size=18)

    # Button组件 - 不同类型
    btn_default = Button(text="默认按钮", type="default")
    btn_primary = Button(text="主要按钮", type="primary")
    btn_success = Button(text="成功按钮", type="success")
    btn_warning = Button(text="警告按钮", type="warning")
    btn_danger = Button(text="危险按钮", type="danger")
    btn_info = Button(text="信息按钮", type="info")

    buttons_types_row = Row(
        children=[btn_default, btn_primary, btn_success,
                  btn_warning, btn_danger, btn_info]
    )
    buttons_types_row.spacing = 10

    # Button组件 - 不同尺寸
    btn_small = Button(text="小按钮", height=28, font_size=12, padding_x=15)
    btn_medium = Button(text="中按钮")  # 默认尺寸
    btn_large = Button(text="大按钮", height=48, font_size=16, padding_x=30)

    buttons_sizes_row = Row(
        children=[btn_small, btn_medium, btn_large]
    )
    buttons_sizes_row.spacing = 15

    # ===== 第四部分：布局组件 =====
    section4_title = Text(text="4. 布局组件", type="primary",
                          bold=True, font_size=18)

    # Column布局
    column_demo = Column(
        children=[
            Text(text="Column布局示例"),
            Text(text="垂直排列"),
            Text(text="子元素")
        ]
    )
    column_demo.spacing = 8

    # Row布局
    row_demo = Row(
        children=[Text(text="Row"), Text(text="布局"), Text(text="示例")]
    )
    row_demo.spacing = 10

    # Container容器
    container_demo = Container(
        child=Text(text="Container容器"),
        padding=20,
        # ✅ 使用主题颜色，而不是硬编码
    )

    # Padding组件
    padding_demo = Padding(
        child=Text(text="Padding组件", type="primary"),
        padding=15
    )

    # SizedBox组件
    sizedbox_demo = SizedBox(
        width=200,
        height=60,
        child=Center(child=Text(text="SizedBox固定尺寸"))
    )

    # Center组件
    center_demo = Center(
        child=Text(text="Center居中", type="success")
    )

    # Align组件
    align_demo = Align(
        child=Text(text="Align对齐"),
        alignment="top_right"
    )

    layouts_column = Column(
        children=[
            Text(text="Column:"),
            column_demo,
            SizedBox(height=10),
            Text(text="Row:"),
            row_demo,
            SizedBox(height=10),
            Text(text="Container:"),
            container_demo,
            SizedBox(height=10),
            Text(text="Padding:"),
            padding_demo,
            SizedBox(height=10),
            Text(text="SizedBox:"),
            sizedbox_demo,
            SizedBox(height=10),
            Text(text="Center:"),
            center_demo,
            SizedBox(height=10),
            Text(text="Align:"),
            align_demo
        ]
    )
    layouts_column.spacing = 5

    # ===== 第五部分：高级组件 =====
    section5_title = Text(text="5. 高级组件（演示）",
                          type="primary", bold=True, font_size=18)

    # Loading组件
    loading_demo = Loading(loading=True, text="加载中...")

    # Expanded和Flexible（需要在Row/Column中使用）
    # ✅ 使用主题颜色
    expanded_demo = Row(
        Expanded(child=Container(child=Text(text="Expanded 1"))),
        Expanded(child=Container(child=Text(text="Expanded 2"))),
        Expanded(child=Container(child=Text(text="Expanded 3")))
    )
    expanded_demo.spacing = 10

    advanced_column = Column(
        children=[
            Text(text="Loading:"),
            loading_demo,
            SizedBox(height=10),
            Text(text="Expanded:"),
            expanded_demo
        ]
    )
    advanced_column.spacing = 5

    # ===== 组装完整界面 =====
    # ⚠️ 注意：ListView中的Input点击无反应，暂时使用Column
    # TODO: 修复ListView的事件传递问题后，可以改回ListView
    list_view = ListView(
        children=[
            # 主题切换按钮（固定在顶部）
            theme_button,
            SizedBox(height=10),
            Divider(),
            SizedBox(height=15),

            # 第一部分 - 添加顶部间距
            SizedBox(height=20),
            section1_title,
            SizedBox(height=10),
            Text(text="Text组件:", font_size=12),
            texts_row,
            SizedBox(height=10),
            Text(text="Tag组件:", font_size=12),
            tags_row,
            SizedBox(height=10),
            Text(text="Badge组件:", font_size=12),
            badges_row,
            SizedBox(height=10),
            divider1,
            SizedBox(height=15),

            # 第二部分
            section2_title,
            SizedBox(height=10),
            input_basic,
            SizedBox(height=10),
            input_custom,
            SizedBox(height=15),
            divider2,
            SizedBox(height=15),

            # 第三部分
            section3_title,
            SizedBox(height=10),
            Text(text="按钮类型:", font_size=12),
            buttons_types_row,
            SizedBox(height=10),
            Text(text="按钮尺寸:", font_size=12),
            buttons_sizes_row,
            SizedBox(height=15),
            divider2,
            SizedBox(height=15),

            # 第四部分
            section4_title,
            SizedBox(height=10),
            layouts_column,
            SizedBox(height=15),
            divider2,
            SizedBox(height=15),

            # 第五部分
            section5_title,
            SizedBox(height=10),
            advanced_column,
            SizedBox(height=20)  # 底部间距
        ],
        spacing=0,
        padding=20  # ✅ ListView 的 padding
    )

    return list_view


def main():
    """主函数"""
    print("=" * 60)
    print("UI组件完整测试程序")
    print("=" * 60)
    print()
    print("测试内容包括：")
    print("  1. 基础显示组件 (Text, Tag, Badge, Divider)")
    print("  2. 表单组件 (Input)")
    print("  3. 按钮组件 (Button - 多种类型和尺寸)")
    print("  4. 布局组件 (Column, Row, Container, Padding, SizedBox, Center, Align)")
    print("  5. 高级组件 (Loading, Expanded, Flexible)")
    print()
    print("=" * 60)
    print()

    # 创建UI
    ui_root = create_test_ui()

    # 创建窗口
    window = Window(
        title="UI组件完整测试",
        width=900,
        height=700,
        child=ui_root
    )

    # 运行应用
    print("启动窗口...")
    window.run()

    print()
    print("测试程序已退出")


if __name__ == "__main__":
    main()
