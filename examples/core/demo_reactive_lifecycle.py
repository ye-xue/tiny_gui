"""
演示组件生命周期与响应式系统的自动集成

展示如何使用 Component.create_effect() 自动管理副作用的生命周期
"""


from tiny_gui import Window, Column, Text, Button, create_signal, DesignTokens


class CounterComponent(Column):
    """计数器组件 - 演示自动清理 effect"""
    
    def __init__(self):
        super().__init__()
        
        self.count, self.set_count = create_signal(0)
        self.effect_count = 0
    
    def on_mount(self):
        """组件挂载时创建 effect"""
        print("[CounterComponent] Mounted")
        
        self.create_effect(lambda: self._on_count_change())
        
        print(f"[CounterComponent] Effect created, will auto-cleanup on unmount")
    
    def _on_count_change(self):
        """当 count 变化时自动调用"""
        self.effect_count += 1
        current_count = self.count()
        print(f"[CounterComponent] Count changed to {current_count} (effect executed {self.effect_count} times)")
        
        self.request_layout()
    
    def on_unmount(self):
        """组件卸载时自动清理"""
        print(f"[CounterComponent] Unmounting (effect was executed {self.effect_count} times)")
    
    def get_preferred_size(self):
        return (300, 200)
    
    def layout(self, constraints):
        pref_w, pref_h = self.get_preferred_size()
        self.width, self.height = constraints.constrain(pref_w, pref_h)
        return (self.width, self.height)
    
    def render(self, context):
        from tiny_gui.platform.rendering import Rect, Color
        
        bg_color = Color.from_rgb(*DesignTokens.colors.to_rgb(DesignTokens.colors.bg_page))
        border_color = Color.from_rgb(*DesignTokens.colors.to_rgb(DesignTokens.colors.border_base))
        rect = Rect(self.x, self.y, self.width, self.height)
        context.draw_rectangle(rect, fill_color=bg_color, border_color=border_color, border_width=1)
        
        super().render(context)


def main():
    """主函数"""
    print("=" * 60)
    print("演示：组件生命周期与响应式系统自动集成")
    print("=" * 60)
    
    # 创建窗口
    window = Window(
        title="响应式生命周期演示",
        width=400,
        height=300
    )
    
    # 创建计数器组件
    counter = CounterComponent()
    window.add_child(counter)
    
    print("\n提示：")
    print("1. 组件挂载时会自动创建 effect")
    print("2. effect 会在 count 变化时自动执行")
    print("3. 关闭窗口时，effect 会自动清理，无需手动管理")
    print("\n运行窗口...")
    
    # 运行窗口
    window.run()
    
    print("\n窗口已关闭，所有 effect 已自动清理")


if __name__ == "__main__":
    main()
