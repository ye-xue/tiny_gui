"""测试 Icon 图标组件"""

import pytest
from tiny_gui.ui import Component, BoxConstraints
from tiny_gui.ui.display.icon import Icon


def _svg(d, **attrs):
    parts = []
    for k, v in attrs.items():
        parts.append(f'{k}="{v}"')
    attr_str = " ".join(parts)
    if attr_str:
        attr_str = " " + attr_str
    return f'<svg viewBox="0 0 24 24"{attr_str}><path d="{d}"/></svg>'


class TestIcon:

    def test_default(self):
        i = Icon()
        assert i.text == ""
        assert i.paths == []
        assert i.icon_size == 16
        assert i.view_box_size == 24.0

    def test_text_icon(self):
        i = Icon(text="🏠", size=32, color="#1890ff")
        assert i.text == "🏠"
        assert i.paths == []
        assert i.icon_size == 32

    def test_svg_single_path(self):
        i = Icon(svg=_svg("M12 2L2 22h20L12 2z"), size=20, color="#666")
        assert i.text == ""
        assert len(i.paths) == 1
        assert i.paths[0] == "M12 2L2 22h20L12 2z"

    def test_svg_multi_path(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2z"/><path d="M12 6a1 1 0 0 0-1 1v6a1 1 0 0 0 2 0V7a1 1 0 0 0-1-1z"/></svg>'
        i = Icon(svg=svg, size=24, color="#1890ff")
        assert len(i.paths) == 2

    def test_svg_view_box(self):
        i = Icon(svg='<svg viewBox="0 0 512 512"><path d="M128 64l384 192-384 192z"/></svg>', size=48)
        assert i.view_box_size == 512.0
        assert i.view_box_x == 0.0
        assert i.view_box_y == 0.0
        assert i.icon_size == 48

    def test_svg_view_box_with_offset(self):
        i = Icon(svg='<svg viewBox="64 64 896 896"><path d="M946.5 505z"/></svg>', size=24)
        assert i.view_box_size == 896.0
        assert i.view_box_x == 64.0
        assert i.view_box_y == 64.0

    def test_color_default(self):
        i = Icon()
        assert i._color != ""

    def test_preferred_size(self):
        i = Icon(size=32)
        pref = i.get_preferred_size()
        assert pref == (32, 32)

    def test_layout_respects_constraints(self):
        i = Icon(size=32)
        constraints = BoxConstraints(min_width=0, max_width=20, min_height=0, max_height=20)
        w, h = i.layout(constraints)
        assert w <= 20
        assert h <= 20

    def test_layout_min_constraints(self):
        i = Icon(size=16)
        constraints = BoxConstraints(min_width=24, max_width=40, min_height=24, max_height=40)
        w, h = i.layout(constraints)
        assert w >= 24
        assert h >= 24

    def test_hit_test(self):
        i = Icon(size=32)
        i.offset_x = 10
        i.offset_y = 10
        i.width = 32
        i.height = 32
        assert i.hit_test(10, 10) is True
        assert i.hit_test(41, 41) is True
        assert i.hit_test(42, 42) is False
        assert i.hit_test(9, 9) is False

    def test_preparse_paths_single(self):
        i = Icon(svg=_svg("M12 2L2 22h20L12 2z"), size=24)
        assert len(i._preparse_paths()) == 1
        assert len(i._preparse_paths()[0]) > 0
        assert i._preparse_paths()[0][0][0] == 'M'

    def test_preparse_paths_multi(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M12 2z"/><path d="M6 6l12 12"/></svg>'
        i = Icon(svg=svg, size=24)
        assert len(i._preparse_paths()) == 2
        assert i._preparse_paths()[0][0][0] == 'M'
        assert i._preparse_paths()[1][0][0] == 'M'


class TestIconTokenizer:

    def test_basic_tokens(self):
        tokens = Icon._tokenize("M12 2L2 22z")
        assert tokens == ['M', '12', '2', 'L', '2', '22', 'z']

    def test_negative_numbers(self):
        tokens = Icon._tokenize("M-5 10l-3 -7z")
        assert tokens == ['M', '-5', '10', 'l', '-3', '-7', 'z']

    def test_decimal_numbers(self):
        tokens = Icon._tokenize("M3.5 4.25C1.23 5.67 0 8 10 10z")
        assert tokens == ['M', '3.5', '4.25', 'C', '1.23', '5.67', '0', '8', '10', '10', 'z']

    def test_arc_parameters(self):
        tokens = Icon._tokenize("M12 2a10 10 0 1 0 10 10z")
        assert tokens == ['M', '12', '2', 'a', '10', '10', '0', '1', '0', '10', '10', 'z']

    def test_comma_separator(self):
        tokens = Icon._tokenize("M10,20L30,40z")
        assert tokens == ['M', '10', '20', 'L', '30', '40', 'z']

    def test_scientific_notation(self):
        tokens = Icon._tokenize("M1e2 2e-3z")
        assert tokens == ['M', '1e2', '2e-3', 'z']

    def test_dot_start_number(self):
        tokens = Icon._tokenize("M.5 1.5z")
        assert tokens == ['M', '.5', '1.5', 'z']

    def test_empty_string(self):
        tokens = Icon._tokenize("")
        assert tokens == []

    def test_whitespace_only(self):
        tokens = Icon._tokenize("   \n\t ")
        assert tokens == []


class TestIconCommandParsing:

    def test_m_starts_new_subpath(self):
        cmds = Icon(svg=_svg("M4 6h16M4 12h16M4 18h16"), size=32)._preparse_paths()[0]
        m_count = sum(1 for c in cmds if c[0] == 'M')
        assert m_count == 3

    def test_m_relative(self):
        cmds = Icon(svg=_svg("M10 10m5 5l5 5z"), size=24)._preparse_paths()[0]
        assert cmds[0] == ('M', 10.0, 10.0)
        assert cmds[1] == ('M', 15.0, 15.0)

    def test_l_absolute_and_relative(self):
        cmds = Icon(svg=_svg("M0 0l10 10L30 30z"), size=24)._preparse_paths()[0]
        assert cmds[0] == ('M', 0.0, 0.0)
        assert cmds[1] == ('L', 10.0, 10.0)
        assert cmds[2] == ('L', 30.0, 30.0)

    def test_h_converts_to_l(self):
        cmds = Icon(svg=_svg("M4 6h16"), size=32)._preparse_paths()[0]
        assert cmds[1] == ('L', 20.0, 6.0)

    def test_v_converts_to_l(self):
        cmds = Icon(svg=_svg("M4 6v14"), size=32)._preparse_paths()[0]
        assert cmds[1] == ('L', 4.0, 20.0)

    def test_c_bezier(self):
        cmds = Icon(svg=_svg("M10 0C4.48 0 0 4.48 0 10z"), size=24)._preparse_paths()[0]
        assert cmds[1] == ('C', 4.48, 0.0, 0.0, 4.48, 0.0, 10.0)

    def test_s_smooth_bezier(self):
        cmds = Icon(svg=_svg("M10 0C4.48 0 0 4.48 0 10s4.48 10 10 10z"), size=24)._preparse_paths()[0]
        assert cmds[2][0] == 'C'

    def test_q_quadratic_to_cubic(self):
        cmds = Icon(svg=_svg("M12 2Q15 8 20 10z"), size=24)._preparse_paths()[0]
        assert cmds[1][0] == 'C'

    def test_t_smooth_quadratic(self):
        cmds = Icon(svg=_svg("M12 2Q15 8 20 10t-6 6z"), size=24)._preparse_paths()[0]
        all_valid = all(c[0] in ('M', 'L', 'C', 'Z') for c in cmds)
        assert all_valid

    def test_a_arc_preserved(self):
        cmds = Icon(svg=_svg("M12 2a10 10 0 1 0 10 10z"), size=24)._preparse_paths()[0]
        has_a = any(c[0] == 'A' for c in cmds)
        assert has_a

    def test_z_close(self):
        cmds = Icon(svg=_svg("M12 2L22 22L2 22z"), size=24)._preparse_paths()[0]
        assert cmds[-1] == ('Z',)

    def test_implicit_close_not_added(self):
        cmds = Icon(svg=_svg("M12 2L22 22L2 22"), size=24)._preparse_paths()[0]
        assert cmds[-1][0] != 'Z'

    def test_view_box_512_via_svg(self):
        cmds = Icon(svg='<svg viewBox="0 0 512 512"><path d="M128 64l384 192-384 192z"/></svg>', size=36)._preparse_paths()[0]
        assert cmds[0] == ('M', 128.0, 64.0)
        assert cmds[3] == ('Z',)

    def test_mixed_absolute_relative(self):
        cmds = Icon(svg=_svg("M12 2l2 4L20 10z"), size=24)._preparse_paths()[0]
        assert cmds[0] == ('M', 12.0, 2.0)
        assert cmds[1] == ('L', 14.0, 6.0)
        assert cmds[2] == ('L', 20.0, 10.0)
        assert cmds[3] == ('Z',)

    def test_open_path_no_z(self):
        cmds = Icon(svg=_svg("M4 6h16M4 12h16M4 18h16"), size=32)._preparse_paths()[0]
        assert cmds[-1][0] != 'Z'
        assert len([c for c in cmds if c[0] == 'M']) == 3

    def test_svg_feather_style_open_icon(self):
        cmds = Icon(svg=_svg("M20 6L9 17l-5-5"), size=32)._preparse_paths()[0]
        assert cmds[-1][0] != 'Z'
        assert cmds[0] == ('M', 20.0, 6.0)


class TestIconStrokeWidth:

    def test_default_stroke_width_none(self):
        i = Icon(svg=_svg("M12 2z"), size=24)
        assert i._stroke_width is None

    def test_svg_stroke_width_parsed(self):
        i = Icon(svg=_svg("M12 2z", **{"stroke-width": "2"}), size=24)
        assert i._stroke_width == 2.0

    def test_svg_stroke_width_on_path(self):
        i = Icon(svg='<svg viewBox="0 0 24 24"><path d="M12 2z" stroke-width="1.5"/></svg>', size=24)
        assert i._stroke_width == 1.5

    def test_svg_stroke_width_viewbox_512(self):
        i = Icon(svg='<svg viewBox="0 0 512 512" stroke-width="32"><path d="M128 64z"/></svg>', size=48)
        assert i._stroke_width == 32
        assert i.view_box_size == 512


class TestIconStrokeLinecap:

    def test_default_linecap_round(self):
        i = Icon(svg=_svg("M4 6h16"), size=24)
        assert i._stroke_linecap == "round"

    def test_svg_linecap_parsed(self):
        i = Icon(svg=_svg("M4 6h16", **{"stroke-linecap": "butt"}), size=24)
        assert i._stroke_linecap == "butt"

    def test_svg_linecap_on_path(self):
        i = Icon(svg='<svg viewBox="0 0 24 24"><path d="M4 6h16" stroke-linecap="square"/></svg>', size=24)
        assert i._stroke_linecap == "square"


class TestIconStrokeLinejoin:

    def test_default_linejoin_round(self):
        i = Icon(svg=_svg("M4 6h16"), size=24)
        assert i._stroke_linejoin == "round"

    def test_svg_linejoin_parsed(self):
        i = Icon(svg=_svg("M4 6h16", **{"stroke-linejoin": "miter"}), size=24)
        assert i._stroke_linejoin == "miter"

    def test_svg_linejoin_on_path(self):
        i = Icon(svg='<svg viewBox="0 0 24 24"><path d="M4 6h16" stroke-linejoin="bevel"/></svg>', size=24)
        assert i._stroke_linejoin == "bevel"


class TestIconStrokeCombined:

    def test_svg_all_stroke_attrs(self):
        i = Icon(svg=_svg("M12 2z", **{"stroke-width": "2", "stroke-linecap": "round", "stroke-linejoin": "round"}), size=24)
        assert i._stroke_width == 2.0
        assert i._stroke_linecap == "round"
        assert i._stroke_linejoin == "round"

    def test_svg_no_stroke_uses_defaults(self):
        i = Icon(svg=_svg("M12 2z"), size=24)
        assert i._stroke_width is None
        assert i._stroke_linecap == "round"
        assert i._stroke_linejoin == "round"

    def test_svg_partial_stroke_attrs(self):
        i = Icon(svg=_svg("M12 2z", **{"stroke-width": "1.5"}), size=24)
        assert i._stroke_width == 1.5
        assert i._stroke_linecap == "round"
        assert i._stroke_linejoin == "round"


class TestIconRepeatedCommands:

    def test_repeated_m_becomes_l(self):
        cmds = Icon(svg=_svg("M10 10 20 20 30 30z"), size=24)._preparse_paths()[0]
        assert cmds[0] == ('M', 10.0, 10.0)
        assert cmds[1] == ('M', 20.0, 20.0)
        assert cmds[2] == ('M', 30.0, 30.0)
        assert cmds[3] == ('Z',)

    def test_repeated_l(self):
        cmds = Icon(svg=_svg("M0 0l10 5 5 10 -5 5z"), size=24)._preparse_paths()[0]
        assert cmds[0] == ('M', 0.0, 0.0)
        assert cmds[1] == ('L', 10.0, 5.0)
        assert cmds[2] == ('L', 15.0, 15.0)
        assert cmds[3] == ('L', 10.0, 20.0)

    def test_repeated_h(self):
        cmds = Icon(svg=_svg("M4 10h6 8 4"), size=24)._preparse_paths()[0]
        assert cmds[1] == ('L', 10.0, 10.0)
        assert cmds[2] == ('L', 18.0, 10.0)
        assert cmds[3] == ('L', 22.0, 10.0)

    def test_repeated_v(self):
        cmds = Icon(svg=_svg("M10 4v6 8 4"), size=24)._preparse_paths()[0]
        assert cmds[1] == ('L', 10.0, 10.0)
        assert cmds[2] == ('L', 10.0, 18.0)
        assert cmds[3] == ('L', 10.0, 22.0)

    def test_repeated_m_relative(self):
        cmds = Icon(svg=_svg("M10 10m3 3 5 5"), size=24)._preparse_paths()[0]
        assert cmds[0] == ('M', 10.0, 10.0)
        assert cmds[1] == ('M', 13.0, 13.0)
        assert cmds[2] == ('L', 5.0, 5.0)

    def test_repeated_c(self):
        cmds = Icon(svg=_svg("M0 0C1 2 3 4 5 6 7 8 9 10 11 12z"), size=24)._preparse_paths()[0]
        assert cmds[1] == ('C', 1, 2, 3, 4, 5, 6)
        assert cmds[2] == ('C', 7, 8, 9, 10, 11, 12)

    def test_repeated_q(self):
        cmds = Icon(svg=_svg("M0 0Q1 2 3 4 5 6 7 8z"), size=24)._preparse_paths()[0]
        assert cmds[1][0] == 'C'
        assert cmds[2][0] == 'C'
        assert cmds[2][5] == 7.0
        assert cmds[2][6] == 8.0

    def test_repeated_s(self):
        cmds = Icon(svg=_svg("M0 0C1 1 2 2 3 3s4 4 5 5z"), size=24)._preparse_paths()[0]
        assert cmds[2][0] == 'C'
        assert cmds[2][5] == 8.0
        assert cmds[2][6] == 8.0

    def test_repeated_t(self):
        cmds = Icon(svg=_svg("M0 0Q1 1 2 2t3 3 4 4z"), size=24)._preparse_paths()[0]
        all_c = all(c[0] in ('M', 'C', 'Z') for c in cmds)
        assert all_c
        assert cmds[-1] == ('Z',)

    def test_repeated_a(self):
        cmds = Icon(svg=_svg("M10 10a5 5 0 0 1 10 0 5 5 0 0 1 -10 0z"), size=24)._preparse_paths()[0]
        has_two_a = sum(1 for c in cmds if c[0] == 'A') >= 2
        assert has_two_a


class TestIconSmoothCurveFirstCommand:

    def test_smooth_bezier_first_command(self):
        cmds = Icon(svg=_svg("S4 4 5 5 6 6 7 7z"), size=24)._preparse_paths()[0]
        assert cmds[0][0] == 'C'
        assert cmds[0][1] == 0.0
        assert cmds[0][2] == 0.0

    def test_smooth_quadratic_first_command(self):
        cmds = Icon(svg=_svg("T3 3 4 4z"), size=24)._preparse_paths()[0]
        assert cmds[0][0] == 'C'
        assert cmds[0][5] == 3.0
        assert cmds[0][6] == 3.0

    def test_smooth_bezier_no_prev_control_from_m(self):
        cmds = Icon(svg=_svg("M2 2s4 4 6 6z"), size=24)._preparse_paths()[0]
        assert cmds[1][0] == 'C'

    def test_smooth_quadratic_no_prev_control_from_m(self):
        cmds = Icon(svg=_svg("M2 2t4 4z"), size=24)._preparse_paths()[0]
        assert cmds[1][0] == 'C'


class TestIconSvgParsingEdgeCases:

    def test_no_viewbox_defaults(self):
        i = Icon(svg='<svg><path d="M12 2z"/></svg>', size=24)
        assert i.view_box_size == 24.0
        assert i.view_box_x == 0.0
        assert i.view_box_y == 0.0

    def test_empty_path_d(self):
        i = Icon(svg='<svg viewBox="0 0 24 24"><path d=""/></svg>', size=24)
        assert i.paths == []

    def test_single_quote_attrs(self):
        i = Icon(svg="<svg viewBox='0 0 24 24'><path d='M12 2z'/></svg>", size=24)
        assert i.paths == ["M12 2z"]
        assert i.view_box_size == 24.0

    def test_single_quote_stroke(self):
        i = Icon(svg="<svg viewBox='0 0 24 24' stroke-width='2'><path d='M12 2z'/></svg>", size=24)
        assert i._stroke_width == 2.0

    def test_single_quote_stroke_on_path(self):
        i = Icon(svg='<svg viewBox="0 0 24 24"><path d="M12 2z" stroke-linecap=\'square\'/></svg>', size=24)
        assert i._stroke_linecap == "square"

    def test_viewbox_with_whitespace(self):
        i = Icon(svg='<svg viewBox ="    0   0   24   24   "><path d="M12 2z"/></svg>', size=24)
        assert i.view_box_size == 24.0

    def test_viewbox_two_values_defaults(self):
        i = Icon(svg='<svg viewBox="0 0"><path d="M12 2z"/></svg>', size=24)
        assert i.view_box_size == 24.0

    def test_empty_svg_string(self):
        i = Icon(svg="", size=24)
        assert i.paths == []
        assert i.view_box_size == 24.0
        assert i._stroke_width is None

    def test_multiple_paths_with_stroke_attrs(self):
        i = Icon(svg='<svg viewBox="0 0 24 24"><path d="M4 6h16" stroke-width="1.5"/><path d="M4 12h16"/></svg>', size=24)
        assert len(i.paths) == 2
        assert i._stroke_width == 1.5

    def test_stroke_linecap_and_join_on_path_only(self):
        i = Icon(svg='<svg viewBox="0 0 24 24"><path d="M4 6h16" stroke-linecap="butt" stroke-linejoin="miter"/></svg>', size=24)
        assert i._stroke_linecap == "butt"
        assert i._stroke_linejoin == "miter"


class TestIconPropertyReactivity:

    def test_set_icon_size(self):
        i = Icon(size=16)
        assert i.icon_size == 16
        i.icon_size = 32
        assert i.icon_size == 32

    def test_set_color(self):
        i = Icon(color="#ff0000")
        assert i.color == "#ff0000"
        i.color = "#00ff00"
        assert i.color == "#00ff00"

    def test_default_color(self):
        i = Icon()
        assert i.color != ""

    def test_size_0(self):
        i = Icon(size=0)
        assert i.icon_size == 0
        pref = i.get_preferred_size()
        assert pref == (0, 0)

    def test_large_size(self):
        i = Icon(size=512)
        assert i.icon_size == 512

    def test_viewbox_larger_than_size(self):
        i = Icon(svg='<svg viewBox="0 0 512 512"><path d="M128 64z"/></svg>', size=16)
        assert i.view_box_size == 512.0
        assert i.icon_size == 16


class TestIconCacheId:

    def test_cache_id_text_icon(self):
        i = Icon(text="X", size=16, color="#333")
        cid = i._cache_id()
        assert isinstance(cid, tuple)
        assert cid[0] == "bmp"
        assert cid[2] == 16
        assert "#333" in str(cid)

    def test_cache_id_svg_icon(self):
        i = Icon(svg=_svg("M12 2z"), size=24, color="#1890ff")
        cid = i._cache_id()
        assert isinstance(cid, tuple)
        assert cid[0] == "bmp"
        assert cid[2] == 24
        assert "#1890ff" in str(cid)

    def test_cache_id_different_size_different(self):
        i1 = Icon(svg=_svg("M12 2z"), size=16, color="#333")
        i2 = Icon(svg=_svg("M12 2z"), size=24, color="#333")
        assert i1._cache_id() != i2._cache_id()

    def test_cache_id_different_color_different(self):
        i1 = Icon(svg=_svg("M12 2z"), size=16, color="#333")
        i2 = Icon(svg=_svg("M12 2z"), size=16, color="#666")
        assert i1._cache_id() != i2._cache_id()

    def test_cache_id_different_svg_different(self):
        i1 = Icon(svg=_svg("M12 2z"), size=16, color="#333")
        i2 = Icon(svg=_svg("M0 0L10 10z"), size=16, color="#333")
        assert i1._cache_id() != i2._cache_id()

    def test_cache_id_same_params_same(self):
        i1 = Icon(svg=_svg("M12 2z"), size=16, color="#333")
        i2 = Icon(svg=_svg("M12 2z"), size=16, color="#333")
        assert i1._cache_id() == i2._cache_id()


class TestIconSvgAttributePriority:

    def test_svg_stroke_over_path_stroke(self):
        i = Icon(svg='<svg viewBox="0 0 24 24" stroke-width="2"><path d="M12 2z" stroke-width="1.5"/></svg>', size=24)
        assert i._stroke_width == 2.0

    def test_svg_linecap_over_path_linecap(self):
        i = Icon(svg='<svg viewBox="0 0 24 24" stroke-linecap="round"><path d="M12 2z" stroke-linecap="butt"/></svg>', size=24)
        assert i._stroke_linecap == "round"

    def test_svg_linejoin_over_path_linejoin(self):
        i = Icon(svg='<svg viewBox="0 0 24 24" stroke-linejoin="round"><path d="M12 2z" stroke-linejoin="miter"/></svg>', size=24)
        assert i._stroke_linejoin == "round"


class TestIconArcDecomposition:

    def test_arc_half_circle(self):
        cmds = Icon(svg=_svg("M12 2a10 10 0 1 0 0 20a10 10 0 1 0 0 -20z"), size=24)._preparse_paths()[0]
        has_a = any(c[0] == 'A' for c in cmds)
        assert has_a

    def test_arc_large_arc_flag(self):
        cmds = Icon(svg=_svg("M12 2A10 10 0 1 1 22 2z"), size=24)._preparse_paths()[0]
        a_cmds = [c for c in cmds if c[0] == 'A']
        assert len(a_cmds) >= 1
        assert a_cmds[0][4] == 1

    def test_arc_sweep_flag(self):
        cmds = Icon(svg=_svg("M12 2A10 10 0 0 0 2 12z"), size=24)._preparse_paths()[0]
        a_cmds = [c for c in cmds if c[0] == 'A']
        assert len(a_cmds) >= 1
        assert a_cmds[0][5] == 0

    def test_arc_relative(self):
        cmds = Icon(svg=_svg("M12 2a10 10 0 0 1 10 10z"), size=24)._preparse_paths()[0]
        a_cmds = [c for c in cmds if c[0] == 'A']
        assert len(a_cmds) >= 1
        assert a_cmds[0][6] == 22.0
        assert a_cmds[0][7] == 12.0

    def test_arc_x_axis_rotation(self):
        cmds = Icon(svg=_svg("M12 2A10 5 45 0 0 22 12z"), size=24)._preparse_paths()[0]
        a_cmds = [c for c in cmds if c[0] == 'A']
        assert len(a_cmds) >= 1
        assert a_cmds[0][1] == 10.0
        assert a_cmds[0][2] == 5.0
        assert a_cmds[0][3] == 45.0


class TestIconTokenizerEdgeCases:

    def test_leading_plus_number(self):
        tokens = Icon._tokenize("M+10 +20z")
        assert tokens == ['M', '+10', '+20', 'z']

    def test_mixed_spaces_and_commas(self):
        tokens = Icon._tokenize("M 10, 20 L 30 , 40 z")
        assert tokens == ['M', '10', '20', 'L', '30', '40', 'z']

    def test_tight_coupling_number_and_char(self):
        tokens = Icon._tokenize("M10 20L30 40z")
        assert tokens == ['M', '10', '20', 'L', '30', '40', 'z']

    def test_number_with_no_integer_part(self):
        tokens = Icon._tokenize("M.5.8z")
        assert tokens == ['M', '.5', '.8', 'z']

    def test_multiple_decimals(self):
        tokens = Icon._tokenize("M3.14 2.718z")
        assert tokens == ['M', '3.14', '2.718', 'z']

    def test_flag_detection_by_borrowing(self):
        cmds = Icon(svg=_svg("M10 10a5 5 0 19 10 10z"), size=24)._preparse_paths()[0]
        a_cmds = [c for c in cmds if c[0] == 'A']
        assert len(a_cmds) >= 1
        assert a_cmds[0][4] == 1

    def test_flag_detection_01_within_token(self):
        tokens = Icon._tokenize("M10 10a5 5 0 0 1 10 10z")
        assert tokens == ['M', '10', '10', 'a', '5', '5', '0', '0', '1', '10', '10', 'z']
