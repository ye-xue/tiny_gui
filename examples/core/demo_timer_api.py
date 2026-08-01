"""
演示改进后的定时器 API

展示如何使用 set_timer 和 set_interval
"""

from tiny_gui import Button, Column, Text, Window


class TimerDemoComponent(Column):
    """定时器演示组件"""

    def __init__(self):
        super().__init__()

        self.one_shot_triggered = False
        self.interval_count = 0
        self.interval_timer_id = None

        # 创建UI组件
        self.title_text = Text("定时器 API 演示", font_size=20, bold=True)
        self.oneshot_text = Text("一次性定时器: 等待中...")
        self.interval_text = Text("重复定时器: 0 次")
        self.cancel_btn = Button("取消重复定时器", on_click=self._on_cancel_click)

        self.add_child(self.title_text)
        self.add_child(self.oneshot_text)
        self.add_child(self.interval_text)
        self.add_child(self.cancel_btn)

    def on_mount(self):
        """组件挂载时启动定时器"""
        print("[TimerDemo] Mounted")

        window = self.get_root_window()
        if window is None:
            return

        # 一次性定时器（3秒后执行）
        print("[TimerDemo] Setting one-shot timer (3 seconds)...")
        window.timer_manager.set_timer(callback=self._on_one_shot_timer, interval_ms=3000)

        # 重复定时器（每秒执行一次）
        print("[TimerDemo] Setting interval timer (1 second)...")
        self.interval_timer_id = window.timer_manager.set_interval(
            callback=self._on_interval_timer, interval_ms=1000
        )

    def _on_one_shot_timer(self):
        """一次性定时器回调"""
        if not self.one_shot_triggered:
            self.one_shot_triggered = True
            print("[TimerDemo] One-shot timer triggered!")
            self.oneshot_text.text = "一次性定时器: 已触发!"

    def _on_interval_timer(self):
        """重复定时器回调"""
        self.interval_count += 1
        print(f"[TimerDemo] Interval timer triggered (count: {self.interval_count})")
        self.interval_text.text = f"重复定时器: {self.interval_count} 次"

    def _on_cancel_click(self, event=None):
        """取消按钮点击"""
        if self.interval_timer_id:
            window = self.get_root_window()
            if window is not None:
                window.timer_manager.kill_timer(self.interval_timer_id)
            self.interval_timer_id = None
            self.interval_text.text = f"重复定时器: 已取消 (共 {self.interval_count} 次)"
            self.cancel_btn.text = "已取消"
            print("[TimerDemo] Interval timer cancelled by user")

    def on_unmount(self):
        """组件卸载时清理定时器"""
        print(f"[TimerDemo] Unmounting (interval count: {self.interval_count})")
        if self.interval_timer_id:
            window = self.get_root_window()
            if window is not None:
                window.timer_manager.kill_timer(self.interval_timer_id)
            self.interval_timer_id = None
            print("[TimerDemo] Interval timer cancelled")

    def get_preferred_size(self):
        return (400, 300)


def main():
    """主函数"""
    print("=" * 60)
    print("演示：改进后的定时器 API")
    print("=" * 60)

    # 创建窗口
    window = Window(title="定时器 API 演示", width=500, height=400)

    # 创建演示组件
    demo = TimerDemoComponent()
    window.add_child(demo)

    print("\n提示：")
    print("1. 一次性定时器将在 3 秒后触发")
    print("2. 重复定时器将每秒触发一次")
    print("3. 关闭窗口时，定时器会自动清理")
    print("\n运行窗口...")

    # 运行窗口
    window.run()

    print("\n窗口已关闭，所有定时器已清理")


if __name__ == "__main__":
    main()
