"""
简单的响应式示例 - 只有 Window 和 Text

演示如何使用 h 函数创建响应式文本组件
"""
import sys
sys.path.insert(0, 'src')

from tiny_gui.ui import Window, Column, Text
from tiny_gui.core import h
from tiny_gui.core.reactive import create_signal


def main():
    # 创建窗口
    window = Window(title="简单响应式示例", width=600, height=400)
    
    # ✅ 创建响应式信号
    counter, set_counter = create_signal(0)
    message, set_message = create_signal("Hello, Reactive World!")
    
    # ✅ 使用 h 函数创建响应式组件
    # text 属性会自动订阅 signal，当值变化时自动更新 UI
    content = Column(
        spacing=15,
        children=[
            # 标题
            Text(text="📊 响应式计数器", bold=True),
            
            # 显示当前计数（响应式）
            h(Text, text=lambda: f"当前计数: {counter()}"),
            
            # 显示双倍计数（计算属性）
            h(Text, text=lambda: f"双倍计数: {counter() * 2}"),
            
            # 显示消息（响应式）
            h(Text, text=message),
            
            # 说明文字
            Text(text="\n💡 提示：在控制台输入以下命令测试："),
            Text(text="  set_counter(10)  # 设置计数为10"),
            Text(text="  set_message('新消息')  # 更新消息"),
        ]
    )
    
    # ✅ 将内容添加到窗口
    window.add_child(content)
    
    # 将信号暴露到全局，方便在控制台测试
    import builtins
    builtins.set_counter = set_counter
    builtins.set_message = set_message
    builtins.counter = counter
    builtins.message = message
    
    print("=" * 60)
    print("简单响应式示例已启动")
    print("=" * 60)
    print("\n在 Python 控制台中尝试:")
    print("  set_counter(5)      # 设置计数为 5")
    print("  set_counter(100)    # 设置计数为 100")
    print("  set_message('Hello') # 更新消息")
    print("  counter()           # 查看当前计数")
    print("=" * 60)
    
    # 运行窗口
    window.run()


if __name__ == "__main__":
    main()
