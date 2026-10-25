"""值对象不可变契约（T4.4）

Color / Rect / Font 为纯值类型：构造后字段不可赋值/删除；派生方法返回新实例；
Color.from_hex 的 LRU 缓存共享同一不可变实例。
"""

import pytest

from tiny_gui.core import Color, Font, Rect


class TestValueObjectsImmutable:
    @pytest.mark.parametrize(
        "obj, attr, value",
        [
            (Color(1, 2, 3), "r", 9),
            (Color(1, 2, 3), "a", 0),
            (Rect(0, 0, 10, 10), "x", 5),
            (Rect(0, 0, 10, 10), "width", 20),
            (Font(), "size", 20),
            (Font(), "family", "Arial"),
        ],
    )
    def test_field_assignment_raises(self, obj, attr, value):
        with pytest.raises(AttributeError, match="immutable"):
            setattr(obj, attr, value)

    def test_field_deletion_raises(self):
        with pytest.raises(AttributeError, match="immutable"):
            del Color(1, 2, 3).r

    def test_derived_values_are_new_instances(self):
        c = Color(10, 20, 30)
        assert c.with_alpha(128) is not c
        assert c.mix(Color(0, 0, 0)) is not c
        assert c.to_rgb() == (10, 20, 30)

    def test_hex_cache_returns_shared_immutable_instance(self):
        a = Color.from_hex("#409EFF")
        b = Color.from_hex("#409EFF")
        assert a is b
        with pytest.raises(AttributeError):
            a.r = 0

    def test_constructed_from_color_copies_channels(self):
        a = Color(1, 2, 3, 4)
        b = Color(a)
        assert b == a
        assert b is not a

    def test_rect_edges_are_precomputed(self):
        r = Rect(10.5, 20.5, 100, 50)
        assert (r.left, r.top, r.right, r.bottom) == (10.5, 20.5, 110.5, 70.5)
