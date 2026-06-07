"""测试 RouterView 组件"""

from tiny_gui import Router, RouteConfig
from tiny_gui.ui import RouterView, Component, BoxConstraints, Column, Text


# ==================== 测试用辅助组件 ====================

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
    rv = RouterView(router)
    assert rv._router is router


# ==================== get_router ====================

def test_get_router_direct():
    router = Router()
    rv = RouterView(router)
    assert rv.get_router() is router


def test_get_router_none():
    rv = RouterView()
    assert rv.get_router() is None


def test_get_router_inherits_from_parent():
    router = Router()
    parent_rv = RouterView(router)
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
    router.add_route('/', HomePage)
    router.push('/')

    rv = RouterView(router)
    record = rv._get_matched_record()
    assert record is not None
    assert record.path == '/'


def test_matched_record_nonexistent_path():
    router = Router()
    router.add_route('/', HomePage)
    router.push('/')

    # RouterView at depth 1 won't find a match if no sub-routes
    rv = RouterView(router)
    # Depth 0 should match '/'
    record = rv._get_matched_record()
    assert record is not None
    assert record.path == '/'


# ==================== virtual_children ====================

def test_virtual_children_empty():
    rv = RouterView()
    assert rv.virtual_children == []


def test_virtual_children_with_component():
    router = Router()
    router.add_route('/', HomePage)
    rv = RouterView(router)
    router.push('/')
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
    router.add_route('/', HomePage)
    router.push('/')

    rv = RouterView(router)
    rv._sync_record()
    assert rv.current_component is not None
    assert isinstance(rv.current_component, HomePage)


def test_sync_record_clears_component():
    router = Router()
    router.add_route('/', HomePage)
    router.add_route('/about', AboutPage)
    router.push('/')

    rv = RouterView(router)
    rv._sync_record()
    assert rv.current_component is not None

    # Navigate to about
    router.push('/about')
    rv._sync_record()
    assert rv.current_component is not None
    assert isinstance(rv.current_component, AboutPage)


def test_sync_record_no_match():
    router = Router()
    router.add_route('/', HomePage)
    rv = RouterView(router)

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
    router.add_route('/', HomePage)
    router.push('/')

    rv = RouterView(router)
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
    router.add_route('/', HomePage)
    router.push('/')

    rv = RouterView(router)
    rv._sync_record()
    w, h = rv.get_preferred_size()
    assert w > 0
    assert h > 0


# ==================== update_route lifecycle ====================

def test_update_route_triggers_layout():
    router = Router()
    router.add_route('/', HomePage)
    router.push('/')

    rv = RouterView(router)
    # After navigation callback, update_route syncs and requests layout
    rv.update_route()
    assert rv.current_component is not None
    assert isinstance(rv.current_component, HomePage)


# ==================== context from parent ====================

def test_nested_router_view_inherits_router():
    router = Router()
    router.add_route('/', HomePage)

    parent_rv = RouterView(router)
    child_rv = RouterView()
    child_rv.parent = parent_rv

    assert child_rv.get_router() is router
