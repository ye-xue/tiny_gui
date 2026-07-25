"""测试性能优化相关的缓存机制

覆盖提交 badd37c / e2a0081 中未测试的缓存优化：
- Color.from_hex 字符串→Color LRU 缓存（_parse_color_string，maxsize=512）
- Color 实例 _rgb slot 缓存（to_tuple / to_rgb）
- clear_color_cache 清空字符串解析缓存
- OverlayStack 版本号缓存（version 属性 + _bump_version）
- 响应式 effect 快速路径（signal → effect 直接订阅跳过递归收集）
"""

import pytest

from tiny_gui.core.graphics import Color, _parse_color_string, clear_color_cache
from tiny_gui.core.overlay import OverlayEntry, OverlayStack
from tiny_gui.core.reactive import create_computed, create_effect, create_signal


# ==================== Color 全局 hex 缓存 ====================


class TestColorHexCache:
    """Color.from_hex 的全局缓存：相同字符串返回同一实例"""

    def setup_method(self):
        clear_color_cache()

    def teardown_method(self):
        clear_color_cache()

    def test_same_hex_returns_same_instance(self):
        c1 = Color.from_hex("#409EFF")
        c2 = Color.from_hex("#409EFF")
        assert c1 is c2

    def test_different_hex_returns_different_instance(self):
        c1 = Color.from_hex("#409EFF")
        c2 = Color.from_hex("#FF0000")
        assert c1 is not c2

    def test_cache_populated_after_call(self):
        assert _parse_color_string.cache_info().currsize == 0
        Color.from_hex("#409EFF")
        assert _parse_color_string.cache_info().currsize >= 1

    def test_clear_color_cache_empties_cache(self):
        Color.from_hex("#409EFF")
        assert _parse_color_string.cache_info().currsize > 0
        clear_color_cache()
        assert _parse_color_string.cache_info().currsize == 0

    def test_clear_color_cache_forces_reparse(self):
        """清空缓存后再次解析应返回新实例"""
        c1 = Color.from_hex("#409EFF")
        clear_color_cache()
        c2 = Color.from_hex("#409EFF")
        assert c1 is not c2
        # 但值相等
        assert (c1.r, c1.g, c1.b, c1.a) == (c2.r, c2.g, c2.b, c2.a)

    def test_rgb_func_cached_separately(self):
        """rgb() 函数格式与 hex 格式独立缓存"""
        c_hex = Color.from_hex("#409EFF")
        c_rgb = Color.from_hex("rgb(64, 158, 255)")
        # 不同字符串 key，不同实例
        assert c_hex is not c_rgb
        # 但值相等
        assert (c_hex.r, c_hex.g, c_hex.b) == (c_rgb.r, c_rgb.g, c_rgb.b)

    def test_rgba_func_cached(self):
        c1 = Color.from_hex("rgba(64, 158, 255, 128)")
        c2 = Color.from_hex("rgba(64, 158, 255, 128)")
        assert c1 is c2

    def test_short_hex_cached(self):
        c1 = Color.from_hex("#fff")
        c2 = Color.from_hex("#fff")
        assert c1 is c2

    def test_no_prefix_hex_cached(self):
        c1 = Color.from_hex("409EFF")
        c2 = Color.from_hex("409EFF")
        assert c1 is c2

    def test_color_instance_passthrough_not_cached(self):
        """Color 实例透传不应进入字符串缓存"""
        original = Color(1, 2, 3)
        result = Color.from_hex(original)
        assert result is original
        assert _parse_color_string.cache_info().currsize == 0


# ==================== Color _rgb slot 缓存 ====================


class TestColorRgbSlotCache:
    """Color.to_tuple / to_rgb 使用 _rgb slot 缓存避免重复拆包"""

    def test_to_rgb_caches_in_slot(self):
        c = Color(64, 158, 255)
        assert c._rgb is None  # 初始未缓存
        rgb1 = c.to_rgb()
        assert c._rgb is not None  # 缓存已填充
        rgb2 = c.to_rgb()
        assert rgb1 is rgb2  # 同一元组对象

    def test_to_tuple_uses_rgb_cache(self):
        c = Color(64, 158, 255, 128)
        assert c._rgb is None
        t = c.to_tuple()
        assert c._rgb is not None
        # to_tuple 返回 RGB 三元组（不含 alpha）
        t2 = c.to_tuple()
        assert t == t2 == (64, 158, 255)

    def test_new_color_rgb_slot_is_none(self):
        c = Color(1, 2, 3)
        assert c._rgb is None

    def test_rgb_slot_holds_rgb_only(self):
        """_rgb 缓存仅含 RGB 三元组（不含 alpha）"""
        c = Color(10, 20, 30, 40)
        c.to_tuple()
        assert c._rgb == (10, 20, 30)
        assert len(c._rgb) == 3


# ==================== OverlayStack 版本号缓存 ====================


class TestOverlayVersionCache:
    """OverlayStack.version 在结构变更时自增，供外部缓存失效检测"""

    def _make_entry(self, name="e"):
        return OverlayEntry(component=type("C", (), {
            "visible": True, "offset_x": 0, "offset_y": 0,
            "width": 100, "height": 100,
            "find_component_at": lambda self, x, y: self if 0 <= x <= 100 and 0 <= y <= 100 else None,
        })())

    def test_initial_version_is_zero(self):
        stack = OverlayStack()
        assert stack.version == 0

    def test_insert_bumps_version(self):
        stack = OverlayStack()
        v0 = stack.version
        stack.insert(self._make_entry())
        assert stack.version == v0 + 1

    def test_remove_bumps_version(self):
        stack = OverlayStack()
        e = self._make_entry()
        stack.insert(e)
        v = stack.version
        stack.remove(e)
        assert stack.version == v + 1

    def test_insert_above_bumps_version(self):
        stack = OverlayStack()
        e1 = self._make_entry()
        e2 = self._make_entry()
        stack.insert(e1)
        v = stack.version
        stack.insert_above(e2, e1)
        assert stack.version == v + 1

    def test_insert_below_bumps_version(self):
        stack = OverlayStack()
        e1 = self._make_entry()
        e2 = self._make_entry()
        stack.insert(e1)
        v = stack.version
        stack.insert_below(e2, e1)
        assert stack.version == v + 1

    def test_multiple_inserts_bump_each_time(self):
        stack = OverlayStack()
        for i in range(5):
            stack.insert(self._make_entry())
        assert stack.version == 5

    def test_remove_nonexistent_raises(self):
        stack = OverlayStack()
        with pytest.raises(RuntimeError):
            stack.remove(self._make_entry())

    def test_version_stable_without_structural_change(self):
        """无结构变更时 version 保持稳定"""
        stack = OverlayStack()
        e = self._make_entry()
        stack.insert(e)
        v = stack.version
        # 仅读取 render_list 不应改变版本
        stack.get_render_list()
        stack.get_render_list()
        assert stack.version == v


# ==================== 响应式 effect 快速路径 ====================


class TestReactiveEffectFastPath:
    """signal → effect 直接订阅应走快速路径（无 ComputedNode 中间层）

    快速路径优化：当所有订阅者都是 EffectNode 时，直接执行，
    跳过 _collect_effects 的递归收集 + set 分配。
    """

    def test_signal_to_effect_direct_subscription(self):
        """signal 直接被 effect 订阅，set 后 effect 立即执行"""
        count, set_count = create_signal(0)
        values = []
        create_effect(lambda: values.append(count()))

        assert values == [0]  # 初始执行
        set_count(1)
        assert values == [0, 1]
        set_count(2)
        assert values == [0, 1, 2]

    def test_multiple_effects_on_same_signal(self):
        """多个 effect 订阅同一 signal，set 后全部执行"""
        s, set_s = create_signal(10)
        calls_a = []
        calls_b = []
        create_effect(lambda: calls_a.append(s()))
        create_effect(lambda: calls_b.append(s()))
        set_s(20)
        assert calls_a[-1] == 20
        assert calls_b[-1] == 20

    def test_signal_with_computed_uses_slow_path(self):
        """有 ComputedNode 中间层时走慢速路径，但结果应正确"""
        base, set_base = create_signal(10)
        doubled = create_computed(lambda: base() * 2)
        results = []
        create_effect(lambda: results.append(doubled()))

        assert results == [20]
        set_base(5)
        assert results == [20, 10]

    def test_fast_path_correctness_after_cleanup(self):
        """effect cleanup 后不应再被触发"""
        s, set_s = create_signal(0)
        calls = []
        cleanup = create_effect(lambda: calls.append(s()))
        set_s(1)
        cleanup()
        set_s(2)
        assert calls == [0, 1]
