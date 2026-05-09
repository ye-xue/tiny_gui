"""
测试路由系统
"""
import sys
import os

# 添加src目录到路径
src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
sys.path.insert(0, os.path.abspath(src_path))

from tiny_gui.core import Router, RouteRecord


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
    
    print("✅ 参数化路由测试通过")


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
    
    print("✅ 查询参数测试通过")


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
    
    print("✅ 命名路由测试通过")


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
        
        print("\n" + "=" * 60)
        print("🎉 所有路由测试通过！")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
        raise
    except Exception as e:
        print(f"\n❌ 测试出错: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == "__main__":
    run_all_tests()
