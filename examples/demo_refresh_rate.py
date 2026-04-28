"""
屏幕刷新率获取示例

演示如何获取显示器的刷新率，用于动画和性能优化。
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from tiny_gui.platform import PlatformWindowManager


def main():
    print("=" * 60)
    print("屏幕刷新率获取示例")
    print("=" * 60)
    
    # 创建窗口管理器
    wm = PlatformWindowManager()
    
    # 1. 获取主显示器的刷新率
    print("\n1. 获取主显示器刷新率:")
    refresh_rate = wm.get_refresh_rate()
    print(f"   主显示器刷新率: {refresh_rate} Hz")
    
    # 2. 创建窗口并获取该窗口所在显示器的刷新率
    print("\n2. 创建窗口并获取其所在显示器刷新率:")
    hwnd = wm.create_window("刷新率测试", 400, 300)
    
    if hwnd:
        refresh_rate = wm.get_refresh_rate(hwnd)
        print(f"   窗口所在显示器刷新率: {refresh_rate} Hz")
        
        # 3. 根据刷新率计算动画帧间隔
        print("\n3. 基于刷新率的动画配置:")
        frame_interval_ms = 1000 / refresh_rate  # 每帧间隔（毫秒）
        fps = refresh_rate
        print(f"   目标 FPS: {fps}")
        print(f"   每帧间隔: {frame_interval_ms:.2f} ms")
        
        # 4. 常见的刷新率及其适用场景
        print("\n4. 常见刷新率及适用场景:")
        refresh_rate_info = {
            30: "基础视频播放、低功耗设备",
            60: "标准桌面应用、网页浏览",
            75: "轻度游戏、流畅滚动",
            120: "高性能游戏、流畅动画",
            144: "电竞游戏、专业动画",
            165: "高端电竞显示器",
            240: "专业电竞、极致流畅体验",
        }
        
        if refresh_rate in refresh_rate_info:
            print(f"   {refresh_rate} Hz: {refresh_rate_info[refresh_rate]}")
        else:
            print(f"   {refresh_rate} Hz: 自定义刷新率")
        
        # 5. 动画建议
        print("\n5. 动画开发建议:")
        if refresh_rate >= 120:
            print("   ✓ 您的显示器支持高刷新率")
            print("   ✓ 建议使用 requestAnimationFrame 实现流畅动画")
            print("   ✓ 可以实现 120 FPS 的丝滑动画效果")
        elif refresh_rate >= 60:
            print("   ✓ 标准刷新率显示器")
            print("   ✓ 适合大多数 UI 动画需求")
            print("   ✓ 60 FPS 已经足够流畅")
        else:
            print("   ⚠ 较低刷新率")
            print("   ⚠ 建议简化动画效果以保证流畅性")
        
        # 清理
        wm.destroy_window(hwnd)
    
    print("\n" + "=" * 60)
    print("示例完成")
    print("=" * 60)


if __name__ == "__main__":
    main()
