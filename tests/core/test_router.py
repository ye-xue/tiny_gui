"""测试路由系统（基础路由 + 嵌套路由）"""

from tiny_gui.core import Router, RouteRecord, RouteConfig


def test_basic_routing():
    """测试基础路由"""
    router = Router()

    class HomePage:
        pass

    class AboutPage:
        pass

    router.add_route('/', HomePage)
    router.add_route('/about', AboutPage)

    assert router.push('/') == True
    assert router.get_current_route().path == '/'

    assert router.push('/about') == True
    assert router.get_current_route().path == '/about'


def test_parametric_routes():
    """测试参数化路由"""
    router = Router()

    class UserProfilePage:
        def __init__(self, id=None):
            self.user_id = id

    router.add_route('/user/:id', UserProfilePage)

    assert router.push('/user/123') == True
    route = router.get_current_route()
    assert route.params['id'] == '123'

    assert router.push('/user/456') == True
    route = router.get_current_route()
    assert route.params['id'] == '456'


def test_query_parameters():
    """测试查询参数"""
    router = Router()

    class SearchPage:
        pass

    router.add_route('/search', SearchPage)

    assert router.push('/search?q=python&page=2') == True
    route = router.get_current_route()
    assert route.query['q'] == 'python'
    assert route.query['page'] == '2'


def test_named_routes():
    """测试命名路由"""
    router = Router()

    class UserProfilePage:
        pass

    router.add_route('/user/:id', UserProfilePage, name='user_profile')

    assert router.push_by_name('user_profile', params={'id': '789'}) == True
    route = router.get_current_route()
    assert route.path == '/user/789'
    assert route.params['id'] == '789'


def test_route_guards():
    """测试路由守卫"""
    router = Router()

    class ProtectedPage:
        pass

    class LoginPage:
        pass

    def auth_guard(route_record, from_route):
        return False

    router.add_route('/protected', ProtectedPage, before_enter=auth_guard)
    router.add_route('/login', LoginPage)

    result = router.push('/protected')
    assert result == False

    assert router.push('/login') == True


def test_navigation_history():
    """测试导航历史"""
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

    router.push('/page1')
    router.push('/page2')
    router.push('/page3')

    assert router.can_go_back() == True
    assert len(router._history) == 2

    router.back()
    assert router.get_current_route().path == '/page2'

    router.back()
    assert router.get_current_route().path == '/page1'

    assert router.can_go_back() == False


def test_replace_navigation():
    """测试替换导航"""
    router = Router()

    class LoginPage:
        pass

    class DashboardPage:
        pass

    router.add_route('/login', LoginPage)
    router.add_route('/dashboard', DashboardPage)

    router.push('/login')
    router.replace('/dashboard')

    assert len(router._history) == 0


# ==================== 嵌套路由测试 ====================

def test_nested_route_configuration():
    """测试嵌套路由配置"""
    router = Router()

    class ParentPage:
        pass

    class ChildPage:
        pass

    router.add_route('/parent/:id', ParentPage, children=[
        ('child', ChildPage),
    ])

    config = router._routes['/parent/:id']
    assert len(config.children) == 1
    assert isinstance(config.children[0], RouteConfig)
    assert config.children[0].path == 'child'
    assert config.children[0].component == ChildPage


def test_nested_child_formats():
    """测试 children 多种格式"""
    class A:
        pass

    class B:
        pass

    class C:
        pass

    router = Router()

    router.add_route('/t1', A, children=[('sub', B)])
    c1 = router._routes['/t1'].children[0]
    assert c1.path == 'sub' and c1.component == B

    router.add_route('/t2', A, children=[RouteConfig(path='sub2', component=C)])
    c2 = router._routes['/t2'].children[0]
    assert c2.path == 'sub2' and c2.component == C

    router.add_route('/t3', A, children=[{'path': 'sub3', 'component': B}])
    c3 = router._routes['/t3'].children[0]
    assert c3.path == 'sub3' and c3.component == B

    router.add_route('/t4', A)
    assert router._routes['/t4'].children == []


def test_nested_match_returns_chain():
    """测试嵌套路由匹配返回完整链"""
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

    matched = router._match_routes('/section/42/a', {})
    assert len(matched) == 2
    assert matched[0].config.component == ParentPage
    assert matched[0].params == {'id': '42'}
    assert matched[1].config.component == ChildA
    assert matched[1].params == {}

    matched = router._match_routes('/section/99/b', {})
    assert len(matched) == 2
    assert matched[0].config.component == ParentPage
    assert matched[1].config.component == ChildB

    matched = router._match_routes('/section/1', {})
    assert len(matched) == 1
    assert matched[0].config.component == ParentPage


def test_nested_flat_backward_compat():
    """测试扁平路由在嵌套系统中的向后兼容"""
    router = Router()

    class HomePage:
        pass

    router.add_route('/', HomePage)

    matched = router._match_routes('/', {})
    assert len(matched) == 1
    assert matched[0].config.component == HomePage


def test_nested_push_and_get_matched():
    """测试 push 后的 get_matched_routes"""
    router = Router()

    class Parent:
        pass

    class Child:
        pass

    router.add_route('/parent/:id', Parent, children=[
        ('child', Child),
    ])

    router.push('/parent/7/child')
    assert router.get_current_route().config.component == Child

    matched = router.get_matched_routes()
    assert len(matched) == 2
    assert matched[0].config.component == Parent
    assert matched[0].params == {'id': '7'}
    assert matched[1].config.component == Child

    router.push('/parent/7')
    assert router.get_current_route().config.component == Parent
    matched = router.get_matched_routes()
    assert len(matched) == 1
    assert matched[0].config.component == Parent


def test_nested_navigation_history():
    """测试嵌套路由的导航历史"""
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

    assert len(router._history) == 1
    router.back()
    matched = router.get_matched_routes()
    assert matched[1].config.component == ChildA


def test_router_view_depth():
    """测试 RouterView 深度计算"""
    from tiny_gui.ui import RouterView

    rv0 = RouterView()
    assert rv0._get_depth() == 0

    rv1 = RouterView()
    rv1.parent = rv0
    assert rv1._get_depth() == 1

    rv2 = RouterView()
    rv2.parent = rv1
    assert rv2._get_depth() == 2


def test_router_view_inherit_router():
    """测试 RouterView 路由器继承"""
    from tiny_gui.ui import RouterView

    router = Router()

    rv0 = RouterView(router)
    assert rv0.get_router() is router

    rv1 = RouterView()
    rv1.parent = rv0
    assert rv1.get_router() is router

    rv2 = RouterView()
    assert rv2.get_router() is None


def test_router_view_matched_record():
    """测试 RouterView 根据深度获取匹配记录"""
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

    rv0 = RouterView(router)
    record = rv0._get_matched_record()
    assert record is not None
    assert record.config.component == Parent
    assert record.params == {'id': '5'}

    rv1 = RouterView()
    rv1.parent = rv0
    record = rv1._get_matched_record()
    assert record is not None
    assert record.config.component == Child

    rv2 = RouterView()
    rv2.parent = rv1
    assert rv2._get_matched_record() is None
