"""
反馈组件测试程序
演示 Dialog、Message �?Notification 的使�?
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(

from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Divider, SizedBox,
    Dialog, Message, Notification
)


def test_dialog():
    """测试对话框组�?""
    
    title = Text(text="1. Dialog - 对话�?, type="primary", bold=True, font_size=18)
    
    # 创建对话�?
    confirm_dialog = Dialog(
        title="确认操作",
        content="确定要执行这个操作吗？此操作不可撤销�?,
        confirm_text="确定",
        cancel_text="取消",
        on_confirm=lambda: print("[Dialog] 用户点击了确�?),
        on_cancel=lambda: print("[Dialog] 用户点击了取�?)
    )
    
    delete_dialog = Dialog(
        title="删除确认",
        content="确定要删除这个项目吗�?,
        confirm_text="删除",
        cancel_text="取消",
        show_cancel=True,
        on_confirm=lambda: print("[Dialog] 项目已删�?),
        on_cancel=lambda: print("[Dialog] 取消删除")
    )
    
    # 按钮
    def show_confirm_dialog():
        confirm_dialog.show()
        print("[TEST] 显示确认对话�?)
    
    def show_delete_dialog():
        delete_dialog.show()
        print("[TEST] 显示删除对话�?)
    
    buttons = Row(
        children=[
            Button(text="显示确认对话�?, type="primary", height=36, on_click=show_confirm_dialog),
            Button(text="显示删除对话�?, type="danger", height=36, on_click=show_delete_dialog)
        ],
        spacing=10
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=10),
            confirm_dialog,
            delete_dialog
        ]
    )


def test_message():
    """测试消息提示组件"""
    
    title = Text(text="2. Message - 消息提示", type="primary", bold=True, font_size=18)
    
    # 创建消息管理�?
    message = Message(duration=3000, position="top")
    
    # 按钮
    def show_success():
        message.success("操作成功�?)
        print("[TEST] 显示成功消息")
    
    def show_warning():
        message.warning("请注意，这是一个警�?)
        print("[TEST] 显示警告消息")
    
    def show_error():
        message.error("操作失败，请重试")
        print("[TEST] 显示错误消息")
    
    def show_info():
        message.info("这是一条提示信�?)
        print("[TEST] 显示信息消息")
    
    buttons = Row(
        children=[
            Button(text="成功消息", type="success", height=36, on_click=show_success),
            Button(text="警告消息", type="warning", height=36, on_click=show_warning),
            Button(text="错误消息", type="danger", height=36, on_click=show_error),
            Button(text="信息消息", height=36, on_click=show_info)
        ],
        spacing=8
    )
    
    description = Text(
        text="消息会自动消失，默认3秒后关闭",
        font_size=12
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=10),
            description,
            SizedBox(height=10),
            message  # 添加消息组件
        ]
    )


def test_notification():
    """测试通知组件"""
    
    title = Text(text="3. Notification - 通知提醒", type="primary", bold=True, font_size=18)
    
    # 创建通知管理�?
    notification = Notification(position="top-right", max_count=3)
    
    # 按钮
    def show_success_notif():
        notification.success("保存成功", "您的数据已成功保存到服务�?)
        print("[TEST] 显示成功通知")
    
    def show_warning_notif():
        notification.warning("存储空间不足", "您的存储空间即将用完，请及时清理")
        print("[TEST] 显示警告通知")
    
    def show_error_notif():
        notification.error("连接失败", "无法连接到服务器，请检查网络设�?)
        print("[TEST] 显示错误通知")
    
    def show_info_notif():
        notification.info("新消�?, "您有一条未读消息，点击查看")
        print("[TEST] 显示信息通知")
    
    def clear_all():
        notification.clear()
        print("[TEST] 清空所有通知")
    
    buttons = Row(
        children=[
            Button(text="成功通知", type="success", height=36, on_click=show_success_notif),
            Button(text="警告通知", type="warning", height=36, on_click=show_warning_notif),
            Button(text="错误通知", type="danger", height=36, on_click=show_error_notif),
            Button(text="信息通知", height=36, on_click=show_info_notif),
            Button(text="清空全部", height=36, on_click=clear_all)
        ],
        spacing=8
    )
    
    description = Text(
        text="通知显示在右上角，最多同时显�?条，可手动关�?,
        font_size=12
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=10),
            description,
            SizedBox(height=10),
            notification  # 添加通知组件
        ]
    )


def test_combined():
    """测试组合使用"""
    
    title = Text(text="4. 组合使用示例", type="primary", bold=True, font_size=18)
    
    # 创建反馈组件
    message = Message(duration=2000, position="bottom")
    notification = Notification(position="top-right", max_count=2)
    
    delete_dialog = Dialog(
        title="确认删除",
        content="确定要删除这条记录吗�?,
        confirm_text="删除",
        cancel_text="取消",
        on_confirm=lambda: [
            print("[TEST] 删除成功"),
            message.success("删除成功"),
            notification.info("操作记录", "已删除一条记�?)
        ],
        on_cancel=lambda: print("[TEST] 取消删除")
    )
    
    # 按钮
    def show_delete_confirm():
        delete_dialog.show()
        print("[TEST] 显示删除确认对话�?)
    
    action_buttons = Row(
        children=[
            Button(text="删除记录", type="danger", height=36, on_click=show_delete_confirm),
            Button(text="发送通知", type="primary", height=36, 
                  on_click=lambda: notification.success("新消�?, "您收到一条新消息"))
        ],
        spacing=10
    )
    
    description = Text(
        text="点击删除按钮会依次触发：对话�?�?消息 �?通知",
        font_size=12
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            action_buttons,
            SizedBox(height=10),
            description,
            SizedBox(height=10),
            delete_dialog,
            message,
            notification
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("反馈组件测试程序")
    print("=" * 60)
    print()
    print("测试内容包括�?)
    print("  1. Dialog - 模态对话框")
    print("  2. Message - 消息提示（自动消失）")
    print("  3. Notification - 通知提醒（可手动关闭�?)
    print("  4. 组合使用示例")
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_dialog(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_message(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_notification(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_combined(),
            SizedBox(height=20)
        ],
        padding=20,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="反馈组件测试",
        width=900,
        height=800,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击按钮测试不同的反馈组�?)
    print("  - Dialog 是模态的，需要用户交�?)
    print("  - Message 会自动消�?)
    print("  - Notification 可以手动关闭")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
__file__

from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Divider, SizedBox,
    Dialog, Message, Notification
)


def test_dialog():
    """测试对话框组�?""
    
    title = Text(text="1. Dialog - 对话�?, type="primary", bold=True, font_size=18)
    
    # 创建对话�?
    confirm_dialog = Dialog(
        title="确认操作",
        content="确定要执行这个操作吗？此操作不可撤销�?,
        confirm_text="确定",
        cancel_text="取消",
        on_confirm=lambda: print("[Dialog] 用户点击了确�?),
        on_cancel=lambda: print("[Dialog] 用户点击了取�?)
    )
    
    delete_dialog = Dialog(
        title="删除确认",
        content="确定要删除这个项目吗�?,
        confirm_text="删除",
        cancel_text="取消",
        show_cancel=True,
        on_confirm=lambda: print("[Dialog] 项目已删�?),
        on_cancel=lambda: print("[Dialog] 取消删除")
    )
    
    # 按钮
    def show_confirm_dialog():
        confirm_dialog.show()
        print("[TEST] 显示确认对话�?)
    
    def show_delete_dialog():
        delete_dialog.show()
        print("[TEST] 显示删除对话�?)
    
    buttons = Row(
        children=[
            Button(text="显示确认对话�?, type="primary", height=36, on_click=show_confirm_dialog),
            Button(text="显示删除对话�?, type="danger", height=36, on_click=show_delete_dialog)
        ],
        spacing=10
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=10),
            confirm_dialog,
            delete_dialog
        ]
    )


def test_message():
    """测试消息提示组件"""
    
    title = Text(text="2. Message - 消息提示", type="primary", bold=True, font_size=18)
    
    # 创建消息管理�?
    message = Message(duration=3000, position="top")
    
    # 按钮
    def show_success():
        message.success("操作成功�?)
        print("[TEST] 显示成功消息")
    
    def show_warning():
        message.warning("请注意，这是一个警�?)
        print("[TEST] 显示警告消息")
    
    def show_error():
        message.error("操作失败，请重试")
        print("[TEST] 显示错误消息")
    
    def show_info():
        message.info("这是一条提示信�?)
        print("[TEST] 显示信息消息")
    
    buttons = Row(
        children=[
            Button(text="成功消息", type="success", height=36, on_click=show_success),
            Button(text="警告消息", type="warning", height=36, on_click=show_warning),
            Button(text="错误消息", type="danger", height=36, on_click=show_error),
            Button(text="信息消息", height=36, on_click=show_info)
        ],
        spacing=8
    )
    
    description = Text(
        text="消息会自动消失，默认3秒后关闭",
        font_size=12
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=10),
            description,
            SizedBox(height=10),
            message  # 添加消息组件
        ]
    )


def test_notification():
    """测试通知组件"""
    
    title = Text(text="3. Notification - 通知提醒", type="primary", bold=True, font_size=18)
    
    # 创建通知管理�?
    notification = Notification(position="top-right", max_count=3)
    
    # 按钮
    def show_success_notif():
        notification.success("保存成功", "您的数据已成功保存到服务�?)
        print("[TEST] 显示成功通知")
    
    def show_warning_notif():
        notification.warning("存储空间不足", "您的存储空间即将用完，请及时清理")
        print("[TEST] 显示警告通知")
    
    def show_error_notif():
        notification.error("连接失败", "无法连接到服务器，请检查网络设�?)
        print("[TEST] 显示错误通知")
    
    def show_info_notif():
        notification.info("新消�?, "您有一条未读消息，点击查看")
        print("[TEST] 显示信息通知")
    
    def clear_all():
        notification.clear()
        print("[TEST] 清空所有通知")
    
    buttons = Row(
        children=[
            Button(text="成功通知", type="success", height=36, on_click=show_success_notif),
            Button(text="警告通知", type="warning", height=36, on_click=show_warning_notif),
            Button(text="错误通知", type="danger", height=36, on_click=show_error_notif),
            Button(text="信息通知", height=36, on_click=show_info_notif),
            Button(text="清空全部", height=36, on_click=clear_all)
        ],
        spacing=8
    )
    
    description = Text(
        text="通知显示在右上角，最多同时显�?条，可手动关�?,
        font_size=12
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=10),
            description,
            SizedBox(height=10),
            notification  # 添加通知组件
        ]
    )


def test_combined():
    """测试组合使用"""
    
    title = Text(text="4. 组合使用示例", type="primary", bold=True, font_size=18)
    
    # 创建反馈组件
    message = Message(duration=2000, position="bottom")
    notification = Notification(position="top-right", max_count=2)
    
    delete_dialog = Dialog(
        title="确认删除",
        content="确定要删除这条记录吗�?,
        confirm_text="删除",
        cancel_text="取消",
        on_confirm=lambda: [
            print("[TEST] 删除成功"),
            message.success("删除成功"),
            notification.info("操作记录", "已删除一条记�?)
        ],
        on_cancel=lambda: print("[TEST] 取消删除")
    )
    
    # 按钮
    def show_delete_confirm():
        delete_dialog.show()
        print("[TEST] 显示删除确认对话�?)
    
    action_buttons = Row(
        children=[
            Button(text="删除记录", type="danger", height=36, on_click=show_delete_confirm),
            Button(text="发送通知", type="primary", height=36, 
                  on_click=lambda: notification.success("新消�?, "您收到一条新消息"))
        ],
        spacing=10
    )
    
    description = Text(
        text="点击删除按钮会依次触发：对话�?�?消息 �?通知",
        font_size=12
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            action_buttons,
            SizedBox(height=10),
            description,
            SizedBox(height=10),
            delete_dialog,
            message,
            notification
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("反馈组件测试程序")
    print("=" * 60)
    print()
    print("测试内容包括�?)
    print("  1. Dialog - 模态对话框")
    print("  2. Message - 消息提示（自动消失）")
    print("  3. Notification - 通知提醒（可手动关闭�?)
    print("  4. 组合使用示例")
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_dialog(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_message(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_notification(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_combined(),
            SizedBox(height=20)
        ],
        padding=20,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="反馈组件测试",
        width=900,
        height=800,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击按钮测试不同的反馈组�?)
    print("  - Dialog 是模态的，需要用户交�?)
    print("  - Message 会自动消�?)
    print("  - Notification 可以手动关闭")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
))), 'src'))

from tiny_gui.ui import (
    Window, Column, Row, Text, Button, Divider, SizedBox,
    Dialog, Message, Notification
)


def test_dialog():
    """测试对话框组�?""
    
    title = Text(text="1. Dialog - 对话�?, type="primary", bold=True, font_size=18)
    
    # 创建对话�?
    confirm_dialog = Dialog(
        title="确认操作",
        content="确定要执行这个操作吗？此操作不可撤销�?,
        confirm_text="确定",
        cancel_text="取消",
        on_confirm=lambda: print("[Dialog] 用户点击了确�?),
        on_cancel=lambda: print("[Dialog] 用户点击了取�?)
    )
    
    delete_dialog = Dialog(
        title="删除确认",
        content="确定要删除这个项目吗�?,
        confirm_text="删除",
        cancel_text="取消",
        show_cancel=True,
        on_confirm=lambda: print("[Dialog] 项目已删�?),
        on_cancel=lambda: print("[Dialog] 取消删除")
    )
    
    # 按钮
    def show_confirm_dialog():
        confirm_dialog.show()
        print("[TEST] 显示确认对话�?)
    
    def show_delete_dialog():
        delete_dialog.show()
        print("[TEST] 显示删除对话�?)
    
    buttons = Row(
        children=[
            Button(text="显示确认对话�?, type="primary", height=36, on_click=show_confirm_dialog),
            Button(text="显示删除对话�?, type="danger", height=36, on_click=show_delete_dialog)
        ],
        spacing=10
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=10),
            confirm_dialog,
            delete_dialog
        ]
    )


def test_message():
    """测试消息提示组件"""
    
    title = Text(text="2. Message - 消息提示", type="primary", bold=True, font_size=18)
    
    # 创建消息管理�?
    message = Message(duration=3000, position="top")
    
    # 按钮
    def show_success():
        message.success("操作成功�?)
        print("[TEST] 显示成功消息")
    
    def show_warning():
        message.warning("请注意，这是一个警�?)
        print("[TEST] 显示警告消息")
    
    def show_error():
        message.error("操作失败，请重试")
        print("[TEST] 显示错误消息")
    
    def show_info():
        message.info("这是一条提示信�?)
        print("[TEST] 显示信息消息")
    
    buttons = Row(
        children=[
            Button(text="成功消息", type="success", height=36, on_click=show_success),
            Button(text="警告消息", type="warning", height=36, on_click=show_warning),
            Button(text="错误消息", type="danger", height=36, on_click=show_error),
            Button(text="信息消息", height=36, on_click=show_info)
        ],
        spacing=8
    )
    
    description = Text(
        text="消息会自动消失，默认3秒后关闭",
        font_size=12
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=10),
            description,
            SizedBox(height=10),
            message  # 添加消息组件
        ]
    )


def test_notification():
    """测试通知组件"""
    
    title = Text(text="3. Notification - 通知提醒", type="primary", bold=True, font_size=18)
    
    # 创建通知管理�?
    notification = Notification(position="top-right", max_count=3)
    
    # 按钮
    def show_success_notif():
        notification.success("保存成功", "您的数据已成功保存到服务�?)
        print("[TEST] 显示成功通知")
    
    def show_warning_notif():
        notification.warning("存储空间不足", "您的存储空间即将用完，请及时清理")
        print("[TEST] 显示警告通知")
    
    def show_error_notif():
        notification.error("连接失败", "无法连接到服务器，请检查网络设�?)
        print("[TEST] 显示错误通知")
    
    def show_info_notif():
        notification.info("新消�?, "您有一条未读消息，点击查看")
        print("[TEST] 显示信息通知")
    
    def clear_all():
        notification.clear()
        print("[TEST] 清空所有通知")
    
    buttons = Row(
        children=[
            Button(text="成功通知", type="success", height=36, on_click=show_success_notif),
            Button(text="警告通知", type="warning", height=36, on_click=show_warning_notif),
            Button(text="错误通知", type="danger", height=36, on_click=show_error_notif),
            Button(text="信息通知", height=36, on_click=show_info_notif),
            Button(text="清空全部", height=36, on_click=clear_all)
        ],
        spacing=8
    )
    
    description = Text(
        text="通知显示在右上角，最多同时显�?条，可手动关�?,
        font_size=12
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            buttons,
            SizedBox(height=10),
            description,
            SizedBox(height=10),
            notification  # 添加通知组件
        ]
    )


def test_combined():
    """测试组合使用"""
    
    title = Text(text="4. 组合使用示例", type="primary", bold=True, font_size=18)
    
    # 创建反馈组件
    message = Message(duration=2000, position="bottom")
    notification = Notification(position="top-right", max_count=2)
    
    delete_dialog = Dialog(
        title="确认删除",
        content="确定要删除这条记录吗�?,
        confirm_text="删除",
        cancel_text="取消",
        on_confirm=lambda: [
            print("[TEST] 删除成功"),
            message.success("删除成功"),
            notification.info("操作记录", "已删除一条记�?)
        ],
        on_cancel=lambda: print("[TEST] 取消删除")
    )
    
    # 按钮
    def show_delete_confirm():
        delete_dialog.show()
        print("[TEST] 显示删除确认对话�?)
    
    action_buttons = Row(
        children=[
            Button(text="删除记录", type="danger", height=36, on_click=show_delete_confirm),
            Button(text="发送通知", type="primary", height=36, 
                  on_click=lambda: notification.success("新消�?, "您收到一条新消息"))
        ],
        spacing=10
    )
    
    description = Text(
        text="点击删除按钮会依次触发：对话�?�?消息 �?通知",
        font_size=12
    )
    
    return Column(
        children=[
            title,
            SizedBox(height=15),
            action_buttons,
            SizedBox(height=10),
            description,
            SizedBox(height=10),
            delete_dialog,
            message,
            notification
        ]
    )


def main():
    """主函�?""
    print("=" * 60)
    print("反馈组件测试程序")
    print("=" * 60)
    print()
    print("测试内容包括�?)
    print("  1. Dialog - 模态对话框")
    print("  2. Message - 消息提示（自动消失）")
    print("  3. Notification - 通知提醒（可手动关闭�?)
    print("  4. 组合使用示例")
    print()
    print("=" * 60)
    print()
    
    # 创建UI
    content = Column(
        children=[
            test_dialog(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_message(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_notification(),
            SizedBox(height=30),
            Divider(text=""),
            SizedBox(height=30),
            test_combined(),
            SizedBox(height=20)
        ],
        padding=20,
        spacing=0
    )
    
    # 创建窗口
    window = Window(
        title="反馈组件测试",
        width=900,
        height=800,
        child=content
    )
    
    print("启动窗口...")
    print("\n提示�?)
    print("  - 点击按钮测试不同的反馈组�?)
    print("  - Dialog 是模态的，需要用户交�?)
    print("  - Message 会自动消�?)
    print("  - Notification 可以手动关闭")
    print()
    
    window.run()
    
    print()
    print("测试程序已退�?)


if __name__ == "__main__":
    main()
