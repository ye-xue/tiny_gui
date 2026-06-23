"""测试 RouterView 组件"""

from tiny_gui import Router, RouteConfig
from tiny_gui.ui import RouterView, Window, Component, BoxConstraints, Column, Text


# ==================== 测试用辅助组件 ====================


def _make_rv(router=None, **kwargs):
    """创建 RouterView，通过 Window 注入 router"""
    rv = RouterView(**kwargs)
    if router is not None:
        win = Window(child=rv, router=router)
    return rv


class HomePage(Column):
    def __init__(self, **kwargs):
        children = [Text(text="Home")]
        super().__init__(children=children, **kwargs)


class AboutPage(Column):
    def __init__(self, **kwargs):
        children = [Text(text="About")]
        super().__init__(children=children, **kwargs)


class UserPage(Column):
    def __init__(self, id=None, **kwargs):
        self.user_id = id
        children = [Text(text=f"User {id}" if id else "User")]
        super().__init__(children=children, **kwargs)


# ==================== 构造 ====================


def test_router_view_default():
    rv = RouterView()
    assert rv._router is None
    assert rv.current_component is None
    assert rv.current_route is None


def test_router_view_with_router():
    router = Router()
    rv = _make_rv(router)
    assert rv.get_router() is router


# ==================== get_router ====================


def test_get_router_direct():
    router = Router()
    rv = _make_rv(router)
    assert rv.get_router() is router


def test_get_router_none():
    rv = RouterView()
    assert rv.get_router() is None


def test_get_router_inherits_from_parent():
    router = Router()
    parent_rv = _make_rv(router)
    child_rv = RouterView()

    # Simulate parent-child relationship
    child_rv.parent = parent_rv
    assert child_rv.get_router() is router


# ==================== _get_depth ====================


def test_depth_zero():
    rv = RouterView()
    assert rv._get_depth() == 0


def test_depth_one():
    parent = RouterView()
    child = RouterView()
    child.parent = parent
    assert child._get_depth() == 1


def test_depth_nested():
    rv1 = RouterView()
    rv2 = RouterView()
    rv3 = RouterView()
    rv3.parent = rv2
    rv2.parent = rv1
    assert rv3._get_depth() == 2


# ==================== _get_matched_record ====================


def test_matched_record_no_router():
    rv = RouterView()
    assert rv._get_matched_record() is None


def test_matched_record_with_navigation():
    router = Router()
    router.add_route("/", HomePage)
    router.push("/")

    rv = _make_rv(router)
    record = rv._get_matched_record()
    assert record is not None
    assert record.path == "/"


def test_matched_record_nonexistent_path():
    router = Router()
    router.add_route("/", HomePage)
    router.push("/")

    # RouterView at depth 1 won't find a match if no sub-routes
    rv = _make_rv(router)
    # Depth 0 should match '/'
    record = rv._get_matched_record()
    assert record is not None
    assert record.path == "/"


# ==================== virtual_children ====================


def test_virtual_children_empty():
    rv = RouterView()
    assert rv.virtual_children == []


def test_virtual_children_with_component():
    router = Router()
    router.add_route("/", HomePage)
    rv = _make_rv(router)
    router.push("/")
    rv._sync_record()

    kids = rv.virtual_children
    assert len(kids) == 1
    # Should be a Component (HomePage instance)
    from tiny_gui.ui.core import Component

    assert isinstance(kids[0], Component)


# ==================== _sync_record ====================


def test_sync_record_no_router():
    rv = RouterView()
    rv._sync_record()  # should not raise
    assert rv.current_component is None


def test_sync_record_creates_component():
    router = Router()
    router.add_route("/", HomePage)
    router.push("/")

    rv = _make_rv(router)
    rv._sync_record()
    assert rv.current_component is not None
    assert isinstance(rv.current_component, HomePage)


def test_sync_record_clears_component():
    router = Router()
    router.add_route("/", HomePage)
    router.add_route("/about", AboutPage)
    router.push("/")

    rv = _make_rv(router)
    rv._sync_record()
    assert rv.current_component is not None

    # Navigate to about
    router.push("/about")
    rv._sync_record()
    assert rv.current_component is not None
    assert isinstance(rv.current_component, AboutPage)


def test_sync_record_no_match():
    router = Router()
    router.add_route("/", HomePage)
    rv = _make_rv(router)

    # No navigation yet, no match
    rv._sync_record()
    assert rv.current_component is None


# ==================== layout ====================


def test_layout_no_component():
    rv = RouterView()
    w, h = rv.layout(BoxConstraints.loose(800, 600))
    assert w == 0
    assert h == 0


def test_layout_with_component():
    router = Router()
    router.add_route("/", HomePage)
    router.push("/")

    rv = _make_rv(router)
    rv._sync_record()
    w, h = rv.layout(BoxConstraints.loose(800, 600))
    assert w > 0
    assert h > 0


# ==================== get_preferred_size ====================


def test_get_preferred_size_no_component():
    rv = RouterView()
    w, h = rv.get_preferred_size()
    assert w == 800
    assert h == 600


def test_get_preferred_size_with_component():
    router = Router()
    router.add_route("/", HomePage)
    router.push("/")

    rv = _make_rv(router)
    rv._sync_record()
    w, h = rv.get_preferred_size()
    assert w > 0
    assert h > 0


# ==================== update_route lifecycle ====================


def test_update_route_triggers_layout():
    router = Router()
    router.add_route("/", HomePage)
    router.push("/")

    rv = _make_rv(router)
    # After navigation callback, update_route syncs and requests layout
    rv.update_route()
    assert rv.current_component is not None
    assert isinstance(rv.current_component, HomePage)


# ==================== context from parent ====================


def test_nested_router_view_inherits_router():
    router = Router()
    router.add_route("/", HomePage)

    parent_rv = _make_rv(router)
    child_rv = RouterView()
    child_rv.parent = parent_rv

    assert child_rv.get_router() is router


# ==================== get_router 从 Window 获取 ====================


def test_get_router_from_window():
    """RouterView 通过 Window 获取 router"""
    router = Router()
    router.add_route("/", HomePage)
    rv = RouterView()
    win = Window(child=rv, router=router)

    assert rv._router is None  # 没有直接设置
    assert rv.get_router() is router  # 通过 Window 获取


def test_get_router_from_window_deep_hierarchy():
    """深层嵌套组件也能通过 Window 获取 router"""
    router = Router()
    router.add_route("/", HomePage)

    rv = RouterView()
    col = Column(children=[rv])
    win = Window(child=col, router=router)

    assert rv.get_router() is router


def test_get_router_window_takes_priority_over_none():
    """Window 有 router 时，即使中间有 _router=None 的 RouterView 也能获取"""
    router = Router()
    router.add_route("/", HomePage)

    rv = RouterView()
    win = Window(child=rv, router=router)

    # rv._router is None, 但 get_router 沿父链找到 Window._router
    assert rv.get_router() is router


# ==================== _is_same_route 跳过重建 ====================


def test_is_same_route_identical():
    """相同路径、参数、查询、组件类 → 判定为相同路由"""
    from tiny_gui.core import RouteRecord, RouteConfig

    config = RouteConfig(path="/home", component=HomePage)
    r1 = RouteRecord(path="/home", params={}, query={}, config=config)
    r2 = RouteRecord(path="/home", params={}, query={}, config=config)
    assert RouterView._is_same_route(r1, r2) is True


def test_is_same_route_different_path():
    """不同路径 → 不相同"""
    from tiny_gui.core import RouteRecord, RouteConfig

    config = RouteConfig(path="/home", component=HomePage)
    r1 = RouteRecord(path="/home", params={}, query={}, config=config)
    r2 = RouteRecord(path="/about", params={}, query={}, config=config)
    assert RouterView._is_same_route(r1, r2) is False


def test_is_same_route_different_params():
    """不同参数 → 不相同"""
    from tiny_gui.core import RouteRecord, RouteConfig

    config = RouteConfig(path="/user/:id", component=HomePage)
    r1 = RouteRecord(path="/user/1", params={"id": "1"}, query={}, config=config)
    r2 = RouteRecord(path="/user/2", params={"id": "2"}, query={}, config=config)
    assert RouterView._is_same_route(r1, r2) is False


def test_is_same_route_different_query():
    """不同查询参数 → 不相同"""
    from tiny_gui.core import RouteRecord, RouteConfig

    config = RouteConfig(path="/search", component=HomePage)
    r1 = RouteRecord(path="/search", params={}, query={"q": "a"}, config=config)
    r2 = RouteRecord(path="/search", params={}, query={"q": "b"}, config=config)
    assert RouterView._is_same_route(r1, r2) is False


def test_is_same_route_different_component():
    """不同组件类 → 不相同"""
    from tiny_gui.core import RouteRecord, RouteConfig

    c1 = RouteConfig(path="/page", component=HomePage)
    c2 = RouteConfig(path="/page", component=AboutPage)
    r1 = RouteRecord(path="/page", params={}, query={}, config=c1)
    r2 = RouteRecord(path="/page", params={}, query={}, config=c2)
    assert RouterView._is_same_route(r1, r2) is False


def test_sync_record_skips_rebuild_on_same_route():
    """同路由不重建组件"""
    router = Router()
    router.add_route("/home", HomePage)

    rv = _make_rv(router)
    router.push("/home")
    rv.update_route()

    assert rv.current_component is not None
    first_component = rv.current_component

    # 再次 push 相同路径
    router.push("/home")
    rv.update_route()

    # 组件实例应保持不变
    assert rv.current_component is first_component


def test_sync_record_rebuilds_on_different_route():
    """不同路由会重建组件"""
    router = Router()
    router.add_route("/home", HomePage)
    router.add_route("/about", AboutPage)

    rv = _make_rv(router)
    router.push("/home")
    rv.update_route()

    first_component = rv.current_component

    router.push("/about")
    rv.update_route()

    assert rv.current_component is not first_component
    assert isinstance(rv.current_component, AboutPage)


# ==================== default_route 自动导航 ====================


def test_default_route_auto_navigates():
    """default_route 在首次 layout 时自动导航"""
    router = Router()
    router.add_route("/home", HomePage)

    rv = RouterView(default_route="/home")
    win = Window(child=rv, router=router)

    # 注册回调让 RouterView 跟随导航
    router.on_navigate(lambda r: rv.update_route(r))

    # 首次 layout 触发自动导航
    rv.layout(BoxConstraints(0, 800, 0, 600))

    assert rv.current_route is not None
    assert rv.current_route.path == "/home"
    assert rv.current_component is not None
    assert isinstance(rv.current_component, HomePage)


def test_default_route_only_triggers_once():
    """default_route 只触发一次"""
    router = Router()
    router.add_route("/home", HomePage)
    router.add_route("/about", AboutPage)

    rv = RouterView(default_route="/home")
    win = Window(child=rv, router=router)
    router.on_navigate(lambda r: rv.update_route(r))

    # 首次 layout → 自动导航到 /home
    rv.layout(BoxConstraints(0, 800, 0, 600))
    assert rv.current_route.path == "/home"

    # 手动导航到 /about
    router.push("/about")
    rv.update_route()
    assert rv.current_route.path == "/about"

    # 再次 layout 不应重新导航到 /home
    rv.layout(BoxConstraints(0, 800, 0, 600))
    assert rv.current_route.path == "/about"


def test_default_route_none_no_auto_navigate():
    """无 default_route 时不自动导航"""
    router = Router()
    router.add_route("/home", HomePage)

    rv = RouterView()  # 无 default_route
    win = Window(child=rv, router=router)

    rv.layout(BoxConstraints(0, 800, 0, 600))

    assert rv.current_route is None
    assert rv.current_component is None


# ==================== _create_component 注入 router ====================


class PageWithRouter(Component):
    """接收 router 参数的组件"""

    def __init__(self, router=None, **kwargs):
        self.received_router = router
        super().__init__(**kwargs)

    def layout(self, constraints):
        self.width, self.height = constraints.constrain(100, 100)
        return (self.width, self.height)

    def render(self, context):
        pass

    def get_preferred_size(self):
        return (100, 100)


def test_create_component_injects_router():
    """组件签名含 router 参数时自动注入"""
    router = Router()
    router.add_route("/page", PageWithRouter)

    rv = _make_rv(router)
    router.push("/page")
    rv.update_route()

    assert rv.current_component is not None
    assert isinstance(rv.current_component, PageWithRouter)
    assert rv.current_component.received_router is router


def test_create_component_without_router_param():
    """组件签名不含 router 参数时正常创建"""
    router = Router()
    router.add_route("/home", HomePage)

    rv = _make_rv(router)
    router.push("/home")
    rv.update_route()

    assert rv.current_component is not None
    assert isinstance(rv.current_component, HomePage)


def test_create_component_function_factory_with_router():
    """函数工厂签名含 router 参数时自动注入"""
    created_with = {}

    def page_factory(router=None):
        created_with["router"] = router
        return HomePage()

    router = Router()
    router.add_route("/page", page_factory)

    rv = _make_rv(router)
    router.push("/page")
    rv.update_route()

    assert created_with.get("router") is router
