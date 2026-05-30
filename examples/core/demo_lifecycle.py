"""
组件生命周期示例

展示如何使用 on_mount() 和 on_unmount() 生命周期钩子
"""


from tiny_gui.ui import Window, Column, Row, SizedBox, Text, Button, Show
from tiny_gui.core import create_signal, create_computed


class TimerComponent(Text):
    """
    定时器组件示例
    
    演示如何在 on_mount 中启动定时器，在 on_unmount 中停止
    """
    
    def __init__(self, **kwargs):
        super().__init__(text="Timer: 0", **kwargs)
        self.counter = 0
        self._timer_id = None
    
    def on_mount(self):
        """组件挂载时启动定时器"""
        print(f"[TimerComponent] Mounted - 启动定时器")
        
        from tiny_gui.core import timer_manager
        
        def on_tick():
            self.counter += 1
            self.text = f"Timer: {self.counter}"
            self.request_repaint()
            
            # 继续设置下一个定时器
            if self._is_mounted:
                self._timer_id = timer_manager.set_timer(on_tick, 1000)
        
        # 启动第一个定时器
        self._timer_id = timer_manager.set_timer(on_tick, 1000)
    
    def on_unmount(self):
        """组件卸载时停止定时器"""
        print(f"[TimerComponent] Unmounted - 停止定时器 (counter={self.counter})")
        
        if self._timer_id:
            from tiny_gui.core import timer_manager
            timer_manager.kill_timer(self._timer_id)
            self._timer_id = None


class ConnectionComponent(Text):
    """
    模拟外部连接组件
    
    演示如何管理外部资源（如WebSocket、API连接等）
    """
    
    def __init__(self, **kwargs):
        super().__init__(text="Status: Initializing...", type="warning", **kwargs)
        self.connected = False
        self.data_loaded = False
    
    def before_mount(self):
        """组件挂载前预加载数据"""
        print(f"[ConnectionComponent] Before Mount - 预加载数据...")
        
        # 模拟异步数据加载
        import threading
        
        def preload():
            import time
            time.sleep(0.5)  # 模拟加载延迟
            self.data_loaded = True
            print(f"[ConnectionComponent] 数据预加载完成！")
        
        thread = threading.Thread(target=preload, daemon=True)
        thread.start()
    
    def on_mount(self):
        """组件挂载时建立连接"""
        print(f"[ConnectionComponent] Mounted - 建立连接...")
        
        # 等待数据加载完成后才建立连接
        import threading
        
        def connect():
            import time
            # 等待数据预加载完成
            while not self.data_loaded:
                time.sleep(0.1)
            
            time.sleep(0.5)  # 模拟连接延迟
            self.connected = True
            self.text = "Status: Connected ✓"
            self.type = "success"
            self.request_repaint()
            print(f"[ConnectionComponent] 连接成功！")
        
        thread = threading.Thread(target=connect, daemon=True)
        thread.start()
    
    def on_unmount(self):
        """组件卸载时断开连接"""
        print(f"[ConnectionComponent] Unmounted - 断开连接")
        
        if self.connected:
            # 模拟断开连接
            self.connected = False
            print(f"[ConnectionComponent] 连接已断开")


def main():
    """生命周期示例"""
    
    # 控制组件显示的状态
    show_timer, set_show_timer = create_signal(True)
    show_connection, set_show_connection = create_signal(False)
    
    print("=" * 60)
    print("组件生命周期示例")
    print("=" * 60)
    print("\n提示:")
    print("- Timer组件会在挂载时自动启动定时器")
    print("- Connection组件会模拟建立/断开连接")
    print("- 点击按钮切换组件显示，观察生命周期调用")
    print("- 关闭窗口时会自动清理所有资源\n")
    
    # 创建窗口
    window = Window(
        title="组件生命周期示例",
        width=500,
        height=400,
        children=[
            Column(
                children=[
                    # 标题
                    Text(text="🔄 组件生命周期管理", font_size=22, bold=True),
                    
                    SizedBox(height=30),
                    
                    # 控制按钮
                    Row(
                        children=[
                            Button(
                                text="显示/隐藏 Timer",
                                on_click=lambda: set_show_timer(not show_timer()),
                                type="primary"
                            ),
                            SizedBox(width=15),
                            Button(
                                text="显示/隐藏 Connection",
                                on_click=lambda: set_show_connection(not show_connection()),
                                type="info"
                            ),
                        ]
                    ),
                    
                    SizedBox(height=30),
                    
                    # 动态组件区域
                    Column(
                        children=[
                            # Timer组件状态（使用Computed）
                            Text(
                                text=create_computed(lambda: "✅ Timer组件已挂载" if show_timer() else "❌ Timer组件未挂载"),
                                font_size=14,
                                type="success"
                            ),
                            Show(
                                when=show_timer,
                                child=TimerComponent(font_size=14, type="primary")
                            ),
                            SizedBox(height=10),
                            
                            # Connection组件状态（使用Computed）
                            Text(
                                text=create_computed(lambda: "✅ Connection组件已挂载" if show_connection() else "❌ Connection组件未挂载"),
                                font_size=14,
                                type="success"
                            ),
                            Show(
                                when=show_connection,
                                child=ConnectionComponent(font_size=14)
                            ),
                        ],
                        padding=20
                    ),
                    
                    SizedBox(height=20),
                    
                    # 说明
                    Text(text="💡 观察控制台输出，查看生命周期调用", font_size=12, type="info"),
                    SizedBox(height=5),
                    Text(text="💡 关闭窗口时会自动调用所有组件的 cleanup()", font_size=12, type="info"),
                ],
                padding=30
            )
        ]
    )
    
    # 运行窗口
    window.run()


if __name__ == "__main__":
    main()
