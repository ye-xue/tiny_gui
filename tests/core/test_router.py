"""
测试路由系统（基础路由 + 嵌套路由）
"""

from tiny_gui.core import Router, RouteRecord, RouteConfig


def test_basic_routing():
    """测试基础路由"""
    print("=" * 60)
    print("测试1: 基础路由")
    
    router = Router()
    
    # 注册路由
    class HomePage:
        pass
    
    class AboutPage:
        pass
    
    router.add_route('/', HomePage)
    router.add_route('/about', AboutPage)
    
    # 导航
    assert router.push('/') == True
    assert router.get_current_route().path == '/'
    
    assert router.push('/about') == True
    assert router.get_current_route().path == '/about'
    
    print("[OK] 基础路由测试通过")


def test_parametric_routes():
    """测试参数化路由"""
    print("\n" + "=" * 60)
    print("测试2: 参数化路由")
    
    router = Router()
    
    class UserProfilePage:
        def __init__(self, id=None):
            self.user_id = id
    
    router.add_route('/user/:id', UserProfilePage)
    
    # 导航到参数化路由
    assert router.push('/user/123') == True
    route = router.get_current_route()
    assert route.params['id'] == '123'
    
    assert router.push('/user/456') == True
    route = router.get_current_route()
    assert route.params['id'] == '456'
    
    print("[OK] 参数化路由测试通过")


def test_query_parameters():
    """测试查询参数"""
    print("\n" + "=" * 60)
    print("测试3: 查询参数")
    
    router = Router()
    
    class SearchPage:
        pass
    
    router.add_route('/search', SearchPage)
    
    # 带查询参数导航
    assert router.push('/search?q=python&page=2') == True
    route = router.get_current_route()
    assert route.query['q'] == 'python'
    assert route.query['page'] == '2'
    
    print("[OK] 查询参数测试通过")


def test_named_routes():
    """测试命名路由"""
    print("\n" + "=" * 60)
    print("测试4: 命名路由")
    
    router = Router()
    
    class UserProfilePage:
        pass
    
    router.add_route('/user/:id', UserProfilePage, name='user_profile')
    
    # 通过名称导航
    assert router.push_by_name('user_profile', params={'id': '789'}) == True
    route = router.get_current_route()
    assert route.path == '/user/789'
    assert route.params['id'] == '789'
    
    print("[OK] 命名路由测试通过")


def test_route_guards():
    """测试路由守卫"""
    print("\n" + "=" * 60)
    print("测试5: 路由守卫")
    
    router = Router()
    
    class ProtectedPage:
        pass
    
    class LoginPage:
        pass
    
    # 定义守卫
    def auth_guard(route_record, from_route):
        # 模拟：总是阻止访问受保护页面
        return False
    
    router.add_route('/protected', ProtectedPage, before_enter=auth_guard)
    router.add_route('/login', LoginPage)
    
    # 尝试导航到受保护页面（应该被阻止）
    result = router.push('/protected')
    assert result == False  # 守卫返回False，导航被阻止
    
    # 导航到登录页（应该成功）
    assert router.push('/login') == True
    
    print("[OK] 路由守卫测试通过")


def test_navigation_history():
    """测试导航历史"""
    print("\n" + "=" * 60)
    print("测试6: 导航历史")
    
    router = Router()
    
    class Page1:
        pass
    
    class Page2:
        pass
    
    class Page3:
        pass
    
    router.add_route('/page1', Page1)
    router.add_route('/page2', Page2)
    router.add_route('/page3', Page3)
    
    # 导航
    router.push('/page1')
    router.push('/page2')
    router.push('/page3')
    
    # 检查历史记录
    assert router.can_go_back() == True
    assert len(router._history) == 2
    
    # 返回
    router.back()
    assert router.get_current_route().path == '/page2'
    
    router.back()
    assert router.get_current_route().path == '/page1'
    
    # 无法再返回
    assert router.can_go_back() == False
    
    print("[OK] 导航历史测试通过")


def test_replace_navigation():
    """测试替换导航"""
    print("\n" + "=" * 60)
    print("测试7: 替换导航")
    
    router = Router()
    
    class LoginPage:
        pass
    
    class DashboardPage:
        pass
    
    router.add_route('/login', LoginPage)
    router.add_route('/dashboard', DashboardPage)
    
    # 导航到登录页
    router.push('/login')
    
    # 替换为仪表板（不添加到历史）
    router.replace('/dashboard')
    
    # 检查历史（应该为空，因为replace不添加历史）
    assert len(router._history) == 0
    
    print("[OK] 替换导航测试通过")


# ==================== 嵌套路由测试 ====================

def test_nested_route_configuration():
    """测试嵌套路由配置"""
    print("\n" + "=" * 60)
    print("测试8: 嵌套路由配置")

    router = Router()

    class ParentPage:
        pass

    class ChildPage:
        pass

    # 用元组格式
    router.add_route('/parent/:id', ParentPage, children=[
        ('child', ChildPage),
    ])

    config = router._routes['/parent/:id']
    assert len(config.children) == 1
    assert isinstance(config.children[0], RouteConfig)
    assert config.children[0].path == 'child'
    assert config.children[0].component == ChildPage

    print("[OK] 嵌套路由配置测试通过")


def test_nested_child_formats():
    """测试 children 多种格式"""
    print("\n" + "=" * 60)
    print("测试9: 子路由格式归一化")

    class A:
        pass
    class B:
        pass
    class C:
        pass

    router = Router()

    # 元组
    router.add_route('/t1', A, children=[('sub', B)])
    c1 = router._routes['/t1'].children[0]
    assert c1.path == 'sub' and c1.component == B

    # RouteConfig
    router.add_route('/t2', A, children=[RouteConfig(path='sub2', component=C)])
    c2 = router._routes['/t2'].children[0]
    assert c2.path == 'sub2' and c2.component == C

    # 字典
    router.add_route('/t3', A, children=[{'path': 'sub3', 'component': B}])
    c3 = router._routes['/t3'].children[0]
    assert c3.path == 'sub3' and c3.component == B

    # 空 children
    router.add_route('/t4', A)
    assert router._routes['/t4'].children == []

    print("[OK] 子路由格式归一化测试通过")


def test_nested_match_returns_chain():
    """测试嵌套路由匹配返回完整链"""
    print("\n" + "=" * 60)
    print("测试10: 嵌套路由匹配链")

    router = Router()

    class ParentPage:
        pass

    class ChildA:
        pass

    class ChildB:
        pass

    router.add_route('/section/:id', ParentPage, children=[
        ('a', ChildA),
        ('b', ChildB),
    ])

    # 匹配子路由时应返回父+子两条
    matched = router._match_routes('/section/42/a', {})
    assert len(matched) == 2
    assert matched[0].config.component == ParentPage
    assert matched[0].params == {'id': '42'}
    assert matched[1].config.component == ChildA
    assert matched[1].params == {}

    # 另一个子路由
    matched = router._match_routes('/section/99/b', {})
    assert len(matched) == 2
    assert matched[0].config.component == ParentPage
    assert matched[1].config.component == ChildB

    # 仅父路由（无剩余段匹配子路由）
    matched = router._match_routes('/section/1', {})
    assert len(matched) == 1
    assert matched[0].config.component == ParentPage

    print("[OK] 嵌套路由匹配链测试通过")


def test_nested_flat_backward_compat():
    """测试扁平路由在嵌套系统中的向后兼容"""
    print("\n" + "=" * 60)
    print("测试11: 扁平路由向后兼容")

    router = Router()

    class HomePage:
        pass

    router.add_route('/', HomePage)  # 没有 children

    matched = router._match_routes('/', {})
    assert len(matched) == 1
    assert matched[0].config.component == HomePage

    print("[OK] 扁平路由向后兼容测试通过")


def test_nested_push_and_get_matched():
    """测试 push 后的 get_matched_routes"""
    print("\n" + "=" * 60)
    print("测试12: push 后 get_matched_routes")

    router = Router()

    class Parent:
        pass

    class Child:
        pass

    router.add_route('/parent/:id', Parent, children=[
        ('child', Child),
    ])

    # push 嵌套路由
    router.push('/parent/7/child')
    assert router.get_current_route().config.component == Child

    matched = router.get_matched_routes()
    assert len(matched) == 2
    assert matched[0].config.component == Parent
    assert matched[0].params == {'id': '7'}
    assert matched[1].config.component == Child

    # push 仅父路由
    router.push('/parent/7')
    assert router.get_current_route().config.component == Parent
    matched = router.get_matched_routes()
    assert len(matched) == 1
    assert matched[0].config.component == Parent

    print("[OK] push 后 get_matched_routes 测试通过")


def test_nested_navigation_history():
    """测试嵌套路由的导航历史"""
    print("\n" + "=" * 60)
    print("测试13: 嵌套路由历史")

    router = Router()

    class Parent:
        pass

    class ChildA:
        pass

    class ChildB:
        pass

    router.add_route('/parent/:id', Parent, children=[
        ('a', ChildA),
        ('b', ChildB),
    ])

    router.push('/parent/1/a')
    router.push('/parent/1/b')

    # 历史有两项（每项是完整的匹配链）
    assert len(router._history) == 1
    router.back()
    matched = router.get_matched_routes()
    assert matched[1].config.component == ChildA

    print("[OK] 嵌套路由历史测试通过")


def test_router_view_depth():
    """测试 RouterView 深度计算"""
    print("\n" + "=" * 60)
    print("测试14: RouterView 深度计算")

    from tiny_gui.ui import RouterView

    # 顶层 RouterView（depth=0）
    rv0 = RouterView()
    assert rv0._get_depth() == 0

    # 嵌套 RouterView：模拟 parent 关系
    rv1 = RouterView()
    rv1.parent = rv0
    assert rv1._get_depth() == 1

    # 三层嵌套
    rv2 = RouterView()
    rv2.parent = rv1
    assert rv2._get_depth() == 2

    print("[OK] RouterView 深度计算测试通过")


def test_router_view_inherit_router():
    """测试 RouterView 路由器继承"""
    print("\n" + "=" * 60)
    print("测试15: RouterView 路由器继承")

    from tiny_gui.ui import RouterView

    router = Router()

    # 显式传入 router
    rv0 = RouterView(router)
    assert rv0.get_router() is router

    # 嵌套 RouterView 继承
    rv1 = RouterView()
    rv1.parent = rv0
    assert rv1.get_router() is router

    # 无 router 也无父 RouterView
    rv2 = RouterView()
    assert rv2.get_router() is None

    print("[OK] RouterView 路由器继承测试通过")


def test_router_view_matched_record():
    """测试 RouterView 根据深度获取匹配记录"""
    print("\n" + "=" * 60)
    print("测试16: RouterView 深度匹配记录")

    from tiny_gui.ui import RouterView

    router = Router()

    class Parent:
        pass

    class Child:
        pass

    router.add_route('/parent/:id', Parent, children=[
        ('child', Child),
    ])

    router.push('/parent/5/child')

    # 顶层 RouterView（depth=0）→ 应取 Parent
    rv0 = RouterView(router)
    record = rv0._get_matched_record()
    assert record is not None
    assert record.config.component == Parent
    assert record.params == {'id': '5'}

    # 嵌套 RouterView（depth=1）→ 应取 Child
    rv1 = RouterView()
    rv1.parent = rv0
    record = rv1._get_matched_record()
    assert record is not None
    assert record.config.component == Child

    # depth=2 → 无匹配
    rv2 = RouterView()
    rv2.parent = rv1
    assert rv2._get_matched_record() is None

    print("[OK] RouterView 深度匹配记录测试通过")


def run_all_tests():
    """运行所有测试"""
    print("\n[TEST] 开始测试路由系统\n")

    try:
        test_basic_routing()
        test_parametric_routes()
        test_query_parameters()
        test_named_routes()
        test_route_guards()
        test_navigation_history()
        test_replace_navigation()
        # 嵌套路由测试
        test_nested_route_configuration()
        test_nested_child_formats()
        test_nested_match_returns_chain()
        test_nested_flat_backward_compat()
        test_nested_push_and_get_matched()
        test_nested_navigation_history()
        test_router_view_depth()
        test_router_view_inherit_router()
        test_router_view_matched_record()

        print("\n" + "=" * 60)
        print("所有路由测试通过！")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n[FAIL] 测试失败: {e}")
        raise
    except Exception as e:
        print(f"\n[ERROR] 测试出错: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == "__main__":
    run_all_tests()
