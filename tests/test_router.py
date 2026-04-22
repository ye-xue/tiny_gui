"""
路由系统测试程序
"""

from tiny_gui.core import Router, RouteRecord
from tiny_gui.ui import Window, Column, Text, Button, SizedBox, RouterView


# 模拟页面组件（使用函数返回Column�?
def create_home_page(router):
    """首页"""
    return Column(
        children=[
            Text("🏠 首页", font_size=24),
            SizedBox(height=20),
            Text("欢迎来到首页�?, font_size=16),
            SizedBox(height=20),
            Button(
                text="前往用户�?,
                on_click=lambda: router.push('/user/123')
            ),
            SizedBox(height=10),
            Button(
                text="前往搜索�?,
                on_click=lambda: router.push('/search?q=python')
            ),
        ],
        padding=20
    )


def create_user_profile_page(router, id):
    """用户资料�?""
    return Column(
        children=[
            Text(f"👤 用户资料", font_size=24),
            SizedBox(height=20),
            Text(f"用户ID: {id}", font_size=16),
            SizedBox(height=20),
            Button(
                text="返回首页",
                on_click=lambda: router.back()
            ),
        ],
        padding=20
    )


def create_search_page(router, q):
    """搜索�?""
    return Column(
        children=[
            Text("🔍 搜索结果", font_size=24),
            SizedBox(height=20),
            Text(f"搜索关键�? {q}", font_size=16),
            SizedBox(height=20),
            Button(
                text="返回首页",
                on_click=lambda: router.back()
            ),
        ],
        padding=20
    )


def create_app():
    """创建应用"""
    
    # 创建路由�?
    router = Router()
    
    # 注册路由（使用函数）
    router.add_route('/', create_home_page)
    router.add_route('/home', create_home_page)
    router.add_route('/user/:id', create_user_profile_page)
    router.add_route('/search', create_search_page)
    
    # 创建路由视图
    router_view = RouterView(router)
    
    # 注册导航回调，更新路由视�?
    def on_navigate_callback(route_record: RouteRecord):
        print(f"\n[Router Callback] Path: {route_record.path}")
        print(f"  Params: {route_record.params}")
        print(f"  Query: {route_record.query}")
        
        # 更新路由视图
        router_view.update_route(route_record)
    
    router.on_navigate(on_navigate_callback)
    
    # 创建窗口，使用RouterView作为根组�?
    window = Window(title="路由系统测试", width=800, height=600, child=router_view)
    
    # �?在Window创建后设置初始路由（这样window_manager已经设置�?
    initial_route = router._match_route('/home', {})
    if initial_route:
        router._current_route = initial_route
        router_view.update_route(initial_route)
    
    return window, router


if __name__ == '__main__':
    print("=" * 70)
    print("路由系统测试")
    print("=" * 70)
    print("\n测试内容�?)
    print("1. �?基本路由导航")
    print("2. �?参数化路�?(/user/:id)")
    print("3. �?查询参数 (/search?q=keyword)")
    print("4. �?历史记录（后退功能�?)
    print("5. �?路由守卫")
    print("\n" + "=" * 70)
    
    window, router = create_app()
    
    print("\n提示�?)
    print("- 点击按钮进行页面导航")
    print("- 查看控制台输出的路由信息")
    print("- 使用浏览器的后退按钮返回上一�?)
    print("\n" + "=" * 70)
    
    window.run()
