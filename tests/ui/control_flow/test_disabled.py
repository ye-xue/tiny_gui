"""测试 Disabled 禁用包装组件"""

from tiny_gui import create_signal, Disabled, Text, Button, Column, SizedBox
from tiny_gui.ui.core import BoxConstraints


class TestDisabledBasic:
    """基础功能测试"""

    def test_default(self):
        """默认 disabled=True"""
        d = Disabled()
        assert d.disabled == True

    def test_disabled_true(self):
        """显式设置 disabled=True"""
        child = Text(text="内容")
        d = Disabled(disabled=True, child=child)
        d.mount()
        assert d.disabled == True
        assert child.enabled == False

    def test_disabled_false(self):
        """设置 disabled=False"""
        child = Text(text="内容")
        d = Disabled(disabled=False, child=child)
        d.mount()
        assert d.disabled == False
        assert child.enabled == True

    def test_virtual_children(self):
        """virtual_children 返回子组件"""
        child = Text(text="内容")
        d = Disabled(disabled=True, child=child)
        d.mount()
        assert len(d.virtual_children) == 1
        assert d.virtual_children[0] is child

    def test_multiple_children(self):
        """支持多个子组件"""
        d = Disabled(
            disabled=True,
            children=[Text(text="A"), Text(text="B")]
        )
        d.mount()
        assert len(d.virtual_children) == 2
        for child in d.virtual_children:
            assert child.enabled == False


class TestDisabledReactive:
    """响应式测试"""

    def test_reactive_signal(self):
        """传入 Signal getter 时自动绑定响应式"""
        is_disabled, set_disabled = create_signal(True)
        child = Text(text="内容")
        d = Disabled(disabled=is_disabled, child=child)
        d.mount()

        assert d.disabled == True
        assert child.enabled == False

        set_disabled(False)
        assert d.disabled == False
        assert child.enabled == True

        set_disabled(True)
        assert d.disabled == True
        assert child.enabled == False

    def test_reactive_propagates_to_nested_children(self):
        """响应式更新传播到嵌套子组件"""
        is_disabled, set_disabled = create_signal(True)
        inner_btn = Button(text="按钮")
        col = Column(children=[inner_btn])
        d = Disabled(disabled=is_disabled, child=col)
        d.mount()

        assert inner_btn.enabled == False

        set_disabled(False)
        assert inner_btn.enabled == True

    def test_static_value_not_reactive(self):
        """静态值不会响应式更新"""
        d = Disabled(disabled=True, child=Text(text="内容"))
        d.mount()
        # 直接修改 disabled property 仍然有效
        d.disabled = False
        assert d.disabled == False
        assert d.virtual_children[0].enabled == True


class TestDisabledProperty:
    """property setter 测试"""

    def test_setter_updates_children(self):
        """修改 disabled property 自动更新子组件 enabled 状态"""
        child = Text(text="内容")
        d = Disabled(disabled=True, child=child)
        d.mount()

        assert child.enabled == False

        d.disabled = False
        assert child.enabled == True

        d.disabled = True
        assert child.enabled == False

    def test_setter_no_change_skips(self):
        """相同值不重复触发"""
        child = Text(text="内容")
        d = Disabled(disabled=True, child=child)
        d.mount()

        # 相同值不应报错
        d.disabled = True
        assert d.disabled == True

    def test_setter_propagates_to_nested(self):
        """修改 disabled property 传播到嵌套子组件"""
        inner = Text(text="内部")
        col = Column(children=[inner])
        d = Disabled(disabled=True, child=col)
        d.mount()

        assert inner.enabled == False

        d.disabled = False
        assert inner.enabled == True


class TestDisabledLayout:
    """布局测试"""

    def test_layout_with_children(self):
        """有子组件时正常布局"""
        child = Text(text="内容")
        d = Disabled(disabled=True, child=child)
        d.mount()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = d.layout(constraints)
        assert w >= 0
        assert h >= 0

    def test_layout_empty(self):
        """无子组件时返回零尺寸"""
        d = Disabled(disabled=True)
        d.mount()
        constraints = BoxConstraints(0, 500, 0, 500)
        w, h = d.layout(constraints)
        assert w == 0
        assert h == 0

    def test_layout_disabled_same_as_enabled(self):
        """禁用和启用状态下布局尺寸一致（遮罩不影响布局）"""
        child = Text(text="内容")

        d_enabled = Disabled(disabled=False, child=child)
        d_enabled.mount()
        constraints = BoxConstraints(0, 500, 0, 500)
        w1, h1 = d_enabled.layout(constraints)

        d_disabled = Disabled(disabled=True, child=Text(text="内容"))
        d_disabled.mount()
        w2, h2 = d_disabled.layout(constraints)

        assert w1 == w2
        assert h1 == h2


class TestDisabledOverlay:
    """遮罩相关测试"""

    def test_overlay_opacity_default(self):
        """默认遮罩透明度"""
        d = Disabled(disabled=True, child=Text(text="内容"))
        assert d.overlay_opacity == 0.1

    def test_overlay_opacity_custom(self):
        """自定义遮罩透明度"""
        d = Disabled(disabled=True, child=Text(text="内容"), overlay_opacity=0.5)
        assert d.overlay_opacity == 0.5

    def test_overlay_opacity_clamped(self):
        """遮罩透明度限制在 0-1 范围"""
        d1 = Disabled(disabled=True, child=Text(text="内容"), overlay_opacity=-0.5)
        assert d1.overlay_opacity == 0.0

        d2 = Disabled(disabled=True, child=Text(text="内容"), overlay_opacity=1.5)
        assert d2.overlay_opacity == 1.0
