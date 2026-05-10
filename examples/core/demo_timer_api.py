"""
演示改进后的定时器 API

展示如何使用 set_timer 和 set_interval
"""

from tiny_gui import Window, Column, Text, Button, timer_manager


class TimerDemoComponent(Column):
    """定时器演示组件"""
    
    def __init__(self):
        super().__init__()
        
        self.one_shot_triggered = False
        self.interval_count = 0
        self.interval_timer_id = None
    
    def on_mount(self):
        """组件挂载时启动定时器"""
        print("[TimerDemo] Mounted")
        
        # ✅ 一次性定时器（3秒后执行）
        print("[TimerDemo] Setting one-shot timer (3 seconds)...")
        timer_manager.set_timer(
            callback=self._on_one_shot_timer,
            interval_ms=3000
        )
        
        # ✅ 重复定时器（每秒执行一次）
        print("[TimerDemo] Setting interval timer (1 second)...")
        self.interval_timer_id = timer_manager.set_interval(
            callback=self._on_interval_timer,
            interval_ms=1000
        )
    
    def _on_one_shot_timer(self):
        """一次性定时器回调"""
        if not self.one_shot_triggered:
            self.one_shot_triggered = True
            print("[TimerDemo] One-shot timer triggered!")
            self.mark_layout_dirty()
    
    def _on_interval_timer(self):
        """重复定时器回调"""
        self.interval_count += 1
        print(f"[TimerDemo] Interval timer triggered (count: {self.interval_count})")
        self.mark_layout_dirty()
    
    def on_unmount(self):
        """组件卸载时清理定时器"""
        print(f"[TimerDemo] Unmounting (interval count: {self.interval_count})")
        if self.interval_timer_id:
            timer_manager.kill_timer(self.interval_timer_id)
            print("[TimerDemo] Interval timer cancelled")
    
    def get_preferred_size(self):
        return (400, 300)
    
    def render(self, context):
        from tiny_gui.platform.rendering import Rect, Color
        from tiny_gui.theme import DesignTokens
        
        # 绘制背景
        bg_color = Color.from_rgb(*DesignTokens.colors.to_rgb(DesignTokens.colors.bg_white))
        rect = Rect(self.x, self.y, self.width, self.height)
        context.draw_rectangle(rect, fill_color=bg_color)
        
        # 渲染子组件
        super().render(context)


def main():
    """主函数"""
    print("=" * 60)
    print("演示：改进后的定时器 API")
    print("=" * 60)
    
    # 创建窗口
    window = Window(
        title="定时器 API 演示",
        width=500,
        height=400
    )
    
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
