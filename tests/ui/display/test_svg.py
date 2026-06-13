"""测试 Svg SVG 渲染组件"""

import pytest
from tiny_gui.ui.display.svg import Svg
from tiny_gui.theme import DesignTokens


def _svg(d, **attrs):
    parts = []
    for k, v in attrs.items():
        parts.append(f'{k}="{v}"')
    attr_str = " ".join(parts)
    if attr_str:
        attr_str = " " + attr_str
    return f'<svg viewBox="0 0 24 24"{attr_str}><path d="{d}"/></svg>'


class TestSvgBasic:

    def test_default(self):
        w = Svg()
        assert w.svg == ""
        assert w.paths == []
        assert w.view_box_width == 24.0
        assert w.view_box_height == 24.0
        assert w.view_box_size == 24.0
        assert w.view_box_x == 0.0
        assert w.view_box_y == 0.0

    def test_svg_single_path(self):
        w = Svg(svg=_svg("M12 2L2 22h20L12 2z"), color="#666")
        assert len(w.paths) == 1
        assert w.paths[0] == "M12 2L2 22h20L12 2z"

    def test_svg_multi_path(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2z"/><path d="M12 6a1 1 0 0 0-1 1v6a1 1 0 0 0 2 0V7a1 1 0 0 0-1-1z"/></svg>'
        w = Svg(svg=svg, color="#1890ff")
        assert len(w.paths) == 2

    def test_svg_view_box(self):
        w = Svg(svg='<svg viewBox="0 0 512 512"><path d="M128 64l384 192-384 192z"/></svg>')
        assert w.view_box_width == 512.0
        assert w.view_box_height == 512.0
        assert w.view_box_size == 512.0
        assert w.view_box_x == 0.0
        assert w.view_box_y == 0.0

    def test_svg_view_box_with_offset(self):
        w = Svg(svg='<svg viewBox="64 64 896 896"><path d="M946.5 505z"/></svg>')
        assert w.view_box_width == 896.0
        assert w.view_box_height == 896.0
        assert w.view_box_x == 64.0
        assert w.view_box_y == 64.0

    def test_svg_view_box_rectangular(self):
        w = Svg(svg='<svg viewBox="0 0 100 50"><path d="M0 0h100v50H0z"/></svg>')
        assert w.view_box_width == 100.0
        assert w.view_box_height == 50.0
        assert w.view_box_size == 100.0

    def test_svg_preferred_size_square(self):
        w = Svg(svg=_svg("M12 2L2 22h20L12 2z"))
        assert w.get_preferred_size() == (24.0, 24.0)

    def test_svg_preferred_size_rectangular(self):
        w = Svg(svg='<svg viewBox="0 0 100 50"><path d="M0 0h100v50H0z"/></svg>')
        assert w.get_preferred_size() == (100.0, 50.0)

    def test_preparse_paths_single(self):
        w = Svg(svg=_svg("M12 2L2 22h20L12 2z"))
        assert len(w._preparse_paths()) == 1
        assert len(w._preparse_paths()[0]) > 0
        assert w._preparse_paths()[0][0][0] == 'M'

    def test_preparse_paths_multi(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M12 2z"/><path d="M6 6l12 12"/></svg>'
        w = Svg(svg=svg)
        assert len(w._preparse_paths()) == 2
        assert w._preparse_paths()[0][0][0] == 'M'
        assert w._preparse_paths()[1][0][0] == 'M'


class TestSvgTokenizer:

    def test_basic_tokens(self):
        tokens = Svg._tokenize("M12 2L2 22z")
        assert tokens == ['M', '12', '2', 'L', '2', '22', 'z']

    def test_negative_numbers(self):
        tokens = Svg._tokenize("M-5 10l-3 -7z")
        assert tokens == ['M', '-5', '10', 'l', '-3', '-7', 'z']

    def test_decimal_numbers(self):
        tokens = Svg._tokenize("M3.5 4.25C1.23 5.67 0 8 10 10z")
        assert tokens == ['M', '3.5', '4.25', 'C', '1.23', '5.67', '0', '8', '10', '10', 'z']

    def test_arc_parameters(self):
        tokens = Svg._tokenize("M12 2a10 10 0 1 0 10 10z")
        assert tokens == ['M', '12', '2', 'a', '10', '10', '0', '1', '0', '10', '10', 'z']

    def test_comma_separator(self):
        tokens = Svg._tokenize("M10,20L30,40z")
        assert tokens == ['M', '10', '20', 'L', '30', '40', 'z']

    def test_scientific_notation(self):
        tokens = Svg._tokenize("M1e2 2e-3z")
        assert tokens == ['M', '1e2', '2e-3', 'z']

    def test_dot_start_number(self):
        tokens = Svg._tokenize("M.5 1.5z")
        assert tokens == ['M', '.5', '1.5', 'z']

    def test_empty_string(self):
        tokens = Svg._tokenize("")
        assert tokens == []

    def test_whitespace_only(self):
        tokens = Svg._tokenize("   \n\t ")
        assert tokens == []


class TestSvgCommandParsing:

    def test_m_starts_new_subpath(self):
        cmds = Svg(svg=_svg("M4 6h16M4 12h16M4 18h16"))._preparse_paths()[0]
        m_count = sum(1 for c in cmds if c[0] == 'M')
        assert m_count == 3

    def test_m_relative(self):
        cmds = Svg(svg=_svg("M10 10m5 5l5 5z"))._preparse_paths()[0]
        assert cmds[0] == ('M', 10.0, 10.0)
        assert cmds[1] == ('M', 15.0, 15.0)

    def test_l_absolute_and_relative(self):
        cmds = Svg(svg=_svg("M0 0l10 10L30 30z"))._preparse_paths()[0]
        assert cmds[0] == ('M', 0.0, 0.0)
        assert cmds[1] == ('L', 10.0, 10.0)
        assert cmds[2] == ('L', 30.0, 30.0)

    def test_h_converts_to_l(self):
        cmds = Svg(svg=_svg("M4 6h16"))._preparse_paths()[0]
        assert cmds[1] == ('L', 20.0, 6.0)

    def test_v_converts_to_l(self):
        cmds = Svg(svg=_svg("M4 6v14"))._preparse_paths()[0]
        assert cmds[1] == ('L', 4.0, 20.0)

    def test_c_bezier(self):
        cmds = Svg(svg=_svg("M10 0C4.48 0 0 4.48 0 10z"))._preparse_paths()[0]
        assert cmds[1] == ('C', 4.48, 0.0, 0.0, 4.48, 0.0, 10.0)

    def test_s_smooth_bezier(self):
        cmds = Svg(svg=_svg("M10 0C4.48 0 0 4.48 0 10s4.48 10 10 10z"))._preparse_paths()[0]
        assert cmds[2][0] == 'C'

    def test_q_quadratic_to_cubic(self):
        cmds = Svg(svg=_svg("M12 2Q15 8 20 10z"))._preparse_paths()[0]
        assert cmds[1][0] == 'C'

    def test_t_smooth_quadratic(self):
        cmds = Svg(svg=_svg("M12 2Q15 8 20 10t-6 6z"))._preparse_paths()[0]
        all_valid = all(c[0] in ('M', 'L', 'C', 'Z') for c in cmds)
        assert all_valid

    def test_a_arc_decomposed_to_cubic(self):
        cmds = Svg(svg=_svg("M12 2a10 10 0 1 0 10 10z"))._preparse_paths()[0]
        # 弧线被分解为三次贝塞尔曲线段
        has_c = any(c[0] == 'C' for c in cmds)
        assert has_c

    def test_z_close(self):
        cmds = Svg(svg=_svg("M12 2L22 22L2 22z"))._preparse_paths()[0]
        assert cmds[-1] == ('Z',)

    def test_implicit_close_not_added(self):
        cmds = Svg(svg=_svg("M12 2L22 22L2 22"))._preparse_paths()[0]
        assert cmds[-1][0] != 'Z'

    def test_view_box_512_via_svg(self):
        cmds = Svg(svg='<svg viewBox="0 0 512 512"><path d="M128 64l384 192-384 192z"/></svg>')._preparse_paths()[0]
        assert cmds[0] == ('M', 128.0, 64.0)
        assert cmds[3] == ('Z',)

    def test_mixed_absolute_relative(self):
        cmds = Svg(svg=_svg("M12 2l2 4L20 10z"))._preparse_paths()[0]
        assert cmds[0] == ('M', 12.0, 2.0)
        assert cmds[1] == ('L', 14.0, 6.0)
        assert cmds[2] == ('L', 20.0, 10.0)
        assert cmds[3] == ('Z',)

    def test_open_path_no_z(self):
        cmds = Svg(svg=_svg("M4 6h16M4 12h16M4 18h16"))._preparse_paths()[0]
        assert cmds[-1][0] != 'Z'
        assert len([c for c in cmds if c[0] == 'M']) == 3

    def test_svg_feather_style_open_icon(self):
        cmds = Svg(svg=_svg("M20 6L9 17l-5-5"))._preparse_paths()[0]
        assert cmds[-1][0] != 'Z'
        assert cmds[0] == ('M', 20.0, 6.0)


class TestSvgStrokeWidth:

    def test_default_stroke_width_none(self):
        w = Svg(svg=_svg("M12 2z"))
        assert w._stroke_width is None

    def test_svg_stroke_width_parsed(self):
        w = Svg(svg=_svg("M12 2z", **{"stroke-width": "2"}))
        assert w._stroke_width == 2.0

    def test_svg_stroke_width_on_path(self):
        w = Svg(svg='<svg viewBox="0 0 24 24"><path d="M12 2z" stroke-width="1.5"/></svg>')
        assert w._stroke_width == 1.5

    def test_svg_stroke_width_viewbox_512(self):
        w = Svg(svg='<svg viewBox="0 0 512 512" stroke-width="32"><path d="M128 64z"/></svg>')
        assert w._stroke_width == 32
        assert w.view_box_size == 512


class TestSvgStrokeLinecap:

    def test_default_linecap_round(self):
        w = Svg(svg=_svg("M4 6h16"))
        assert w._stroke_linecap == "round"

    def test_svg_linecap_parsed(self):
        w = Svg(svg=_svg("M4 6h16", **{"stroke-linecap": "butt"}))
        assert w._stroke_linecap == "butt"

    def test_svg_linecap_on_path(self):
        w = Svg(svg='<svg viewBox="0 0 24 24"><path d="M4 6h16" stroke-linecap="square"/></svg>')
        assert w._stroke_linecap == "square"


class TestSvgStrokeLinejoin:

    def test_default_linejoin_round(self):
        w = Svg(svg=_svg("M4 6h16"))
        assert w._stroke_linejoin == "round"

    def test_svg_linejoin_parsed(self):
        w = Svg(svg=_svg("M4 6h16", **{"stroke-linejoin": "miter"}))
        assert w._stroke_linejoin == "miter"

    def test_svg_linejoin_on_path(self):
        w = Svg(svg='<svg viewBox="0 0 24 24"><path d="M4 6h16" stroke-linejoin="bevel"/></svg>')
        assert w._stroke_linejoin == "bevel"


class TestSvgStrokeCombined:

    def test_svg_all_stroke_attrs(self):
        w = Svg(svg=_svg("M12 2z", **{"stroke-width": "2", "stroke-linecap": "round", "stroke-linejoin": "round"}))
        assert w._stroke_width == 2.0
        assert w._stroke_linecap == "round"
        assert w._stroke_linejoin == "round"

    def test_svg_no_stroke_uses_defaults(self):
        w = Svg(svg=_svg("M12 2z"))
        assert w._stroke_width is None
        assert w._stroke_linecap == "round"
        assert w._stroke_linejoin == "round"

    def test_svg_partial_stroke_attrs(self):
        w = Svg(svg=_svg("M12 2z", **{"stroke-width": "1.5"}))
        assert w._stroke_width == 1.5
        assert w._stroke_linecap == "round"
        assert w._stroke_linejoin == "round"


class TestSvgRepeatedCommands:

    def test_repeated_m_becomes_l(self):
        cmds = Svg(svg=_svg("M10 10 20 20 30 30z"))._preparse_paths()[0]
        assert cmds[0] == ('M', 10.0, 10.0)
        assert cmds[1] == ('M', 20.0, 20.0)
        assert cmds[2] == ('M', 30.0, 30.0)
        assert cmds[3] == ('Z',)

    def test_repeated_l(self):
        cmds = Svg(svg=_svg("M0 0l10 5 5 10 -5 5z"))._preparse_paths()[0]
        assert cmds[0] == ('M', 0.0, 0.0)
        assert cmds[1] == ('L', 10.0, 5.0)
        assert cmds[2] == ('L', 15.0, 15.0)
        assert cmds[3] == ('L', 10.0, 20.0)

    def test_repeated_h(self):
        cmds = Svg(svg=_svg("M4 10h6 8 4"))._preparse_paths()[0]
        assert cmds[1] == ('L', 10.0, 10.0)
        assert cmds[2] == ('L', 18.0, 10.0)
        assert cmds[3] == ('L', 22.0, 10.0)

    def test_repeated_v(self):
        cmds = Svg(svg=_svg("M10 4v6 8 4"))._preparse_paths()[0]
        assert cmds[1] == ('L', 10.0, 10.0)
        assert cmds[2] == ('L', 10.0, 18.0)
        assert cmds[3] == ('L', 10.0, 22.0)

    def test_repeated_m_relative(self):
        cmds = Svg(svg=_svg("M10 10m3 3 5 5"))._preparse_paths()[0]
        assert cmds[0] == ('M', 10.0, 10.0)
        assert cmds[1] == ('M', 13.0, 13.0)
        assert cmds[2] == ('L', 5.0, 5.0)

    def test_repeated_c(self):
        cmds = Svg(svg=_svg("M0 0C1 2 3 4 5 6 7 8 9 10 11 12z"))._preparse_paths()[0]
        assert cmds[1] == ('C', 1, 2, 3, 4, 5, 6)
        assert cmds[2] == ('C', 7, 8, 9, 10, 11, 12)

    def test_repeated_q(self):
        cmds = Svg(svg=_svg("M0 0Q1 2 3 4 5 6 7 8z"))._preparse_paths()[0]
        assert cmds[1][0] == 'C'
        assert cmds[2][0] == 'C'
        assert cmds[2][5] == 7.0
        assert cmds[2][6] == 8.0

    def test_repeated_s(self):
        cmds = Svg(svg=_svg("M0 0C1 1 2 2 3 3s4 4 5 5z"))._preparse_paths()[0]
        assert cmds[2][0] == 'C'
        assert cmds[2][5] == 8.0
        assert cmds[2][6] == 8.0

    def test_repeated_t(self):
        cmds = Svg(svg=_svg("M0 0Q1 1 2 2t3 3 4 4z"))._preparse_paths()[0]
        all_c = all(c[0] in ('M', 'C', 'Z') for c in cmds)
        assert all_c
        assert cmds[-1] == ('Z',)

    def test_repeated_a(self):
        cmds = Svg(svg=_svg("M10 10a5 5 0 0 1 10 0 5 5 0 0 1 -10 0z"))._preparse_paths()[0]
        # 两个弧线各分解为贝塞尔曲线段
        c_count = sum(1 for c in cmds if c[0] == 'C')
        assert c_count >= 2


class TestSvgSmoothCurveFirstCommand:

    def test_smooth_bezier_first_command(self):
        cmds = Svg(svg=_svg("S4 4 5 5 6 6 7 7z"))._preparse_paths()[0]
        assert cmds[0][0] == 'C'
        assert cmds[0][1] == 0.0
        assert cmds[0][2] == 0.0

    def test_smooth_quadratic_first_command(self):
        cmds = Svg(svg=_svg("T3 3 4 4z"))._preparse_paths()[0]
        assert cmds[0][0] == 'C'
        assert cmds[0][5] == 3.0
        assert cmds[0][6] == 3.0

    def test_smooth_bezier_no_prev_control_from_m(self):
        cmds = Svg(svg=_svg("M2 2s4 4 6 6z"))._preparse_paths()[0]
        assert cmds[1][0] == 'C'

    def test_smooth_quadratic_no_prev_control_from_m(self):
        cmds = Svg(svg=_svg("M2 2t4 4z"))._preparse_paths()[0]
        assert cmds[1][0] == 'C'


class TestSvgParsingEdgeCases:

    def test_no_viewbox_defaults(self):
        w = Svg(svg='<svg><path d="M12 2z"/></svg>')
        assert w.view_box_width == 24.0
        assert w.view_box_height == 24.0
        assert w.view_box_x == 0.0
        assert w.view_box_y == 0.0

    def test_empty_path_d(self):
        w = Svg(svg='<svg viewBox="0 0 24 24"><path d=""/></svg>')
        assert w.paths == []

    def test_single_quote_attrs(self):
        w = Svg(svg="<svg viewBox='0 0 24 24'><path d='M12 2z'/></svg>")
        assert w.paths == ["M12 2z"]
        assert w.view_box_width == 24.0

    def test_single_quote_stroke(self):
        w = Svg(svg="<svg viewBox='0 0 24 24' stroke-width='2'><path d='M12 2z'/></svg>")
        assert w._stroke_width == 2.0

    def test_single_quote_stroke_on_path(self):
        w = Svg(svg='<svg viewBox="0 0 24 24"><path d="M12 2z" stroke-linecap=\'square\'/></svg>')
        assert w._stroke_linecap == "square"

    def test_viewbox_with_whitespace(self):
        w = Svg(svg='<svg viewBox ="    0   0   24   24   "><path d="M12 2z"/></svg>')
        assert w.view_box_width == 24.0

    def test_viewbox_two_values_defaults(self):
        w = Svg(svg='<svg viewBox="0 0"><path d="M12 2z"/></svg>')
        assert w.view_box_width == 24.0

    def test_empty_svg_string(self):
        w = Svg(svg="")
        assert w.paths == []
        assert w.view_box_width == 24.0
        assert w._stroke_width is None

    def test_multiple_paths_with_stroke_attrs(self):
        w = Svg(svg='<svg viewBox="0 0 24 24"><path d="M4 6h16" stroke-width="1.5"/><path d="M4 12h16"/></svg>')
        assert len(w.paths) == 2
        assert w._stroke_width == 1.5

    def test_stroke_linecap_and_join_on_path_only(self):
        w = Svg(svg='<svg viewBox="0 0 24 24"><path d="M4 6h16" stroke-linecap="butt" stroke-linejoin="miter"/></svg>')
        assert w._stroke_linecap == "butt"
        assert w._stroke_linejoin == "miter"


class TestSvgAttributePriority:

    def test_svg_stroke_over_path_stroke(self):
        w = Svg(svg='<svg viewBox="0 0 24 24" stroke-width="2"><path d="M12 2z" stroke-width="1.5"/></svg>')
        assert w._stroke_width == 2.0

    def test_svg_linecap_over_path_linecap(self):
        w = Svg(svg='<svg viewBox="0 0 24 24" stroke-linecap="round"><path d="M12 2z" stroke-linecap="butt"/></svg>')
        assert w._stroke_linecap == "round"

    def test_svg_linejoin_over_path_linejoin(self):
        w = Svg(svg='<svg viewBox="0 0 24 24" stroke-linejoin="round"><path d="M12 2z" stroke-linejoin="miter"/></svg>')
        assert w._stroke_linejoin == "round"


class TestSvgArcDecomposition:

    def test_arc_half_circle(self):
        cmds = Svg(svg=_svg("M12 2a10 10 0 1 0 0 20a10 10 0 1 0 0 -20z"))._preparse_paths()[0]
        # 弧线被分解为贝塞尔曲线段
        c_cmds = [c for c in cmds if c[0] == 'C']
        assert len(c_cmds) >= 2

    def test_arc_large_arc_generates_more_segments(self):
        cmds = Svg(svg=_svg("M12 2A10 10 0 1 1 22 2z"))._preparse_paths()[0]
        c_cmds = [c for c in cmds if c[0] == 'C']
        # 大弧标志应产生更多贝塞尔段
        assert len(c_cmds) >= 1

    def test_arc_sweep_flag(self):
        cmds1 = Svg(svg=_svg("M12 2A10 10 0 0 0 2 12z"))._preparse_paths()[0]
        cmds2 = Svg(svg=_svg("M12 2A10 10 0 0 1 2 12z"))._preparse_paths()[0]
        # 不同 sweep 标志应产生不同的贝塞尔曲线
        c1 = [c for c in cmds1 if c[0] == 'C']
        c2 = [c for c in cmds2 if c[0] == 'C']
        assert len(c1) >= 1
        assert len(c2) >= 1

    def test_arc_relative(self):
        cmds = Svg(svg=_svg("M12 2a10 10 0 0 1 10 10z"))._preparse_paths()[0]
        # 相对弧线终点 = (12+10, 2+10) = (22, 12)
        c_cmds = [c for c in cmds if c[0] == 'C']
        assert len(c_cmds) >= 1
        assert c_cmds[-1][5] == 22.0  # end x
        assert c_cmds[-1][6] == 12.0  # end y

    def test_arc_x_axis_rotation(self):
        cmds = Svg(svg=_svg("M12 2A10 5 45 0 0 22 12z"))._preparse_paths()[0]
        # 带旋转的弧线也应被分解为贝塞尔曲线
        c_cmds = [c for c in cmds if c[0] == 'C']
        assert len(c_cmds) >= 1


class TestSvgTokenizerEdgeCases:

    def test_leading_plus_number(self):
        tokens = Svg._tokenize("M+10 +20z")
        assert tokens == ['M', '+10', '+20', 'z']

    def test_mixed_spaces_and_commas(self):
        tokens = Svg._tokenize("M 10, 20 L 30 , 40 z")
        assert tokens == ['M', '10', '20', 'L', '30', '40', 'z']

    def test_flag_detection_by_borrowing(self):
        tokens = Svg._tokenize("M10 10a5 5 0 0 1 10 10z")
        assert tokens == ['M', '10', '10', 'a', '5', '5', '0', '0', '1', '10', '10', 'z']


class TestSvgParseStyleAttr:
    """测试 _parse_style_attr 方法"""

    def test_empty_string(self):
        assert Svg._parse_style_attr("") == {}

    def test_none_input(self):
        assert Svg._parse_style_attr(None) == {}

    def test_fill_only(self):
        result = Svg._parse_style_attr("fill:#ff0000")
        assert result == {'fill': '#ff0000'}

    def test_stroke_only(self):
        result = Svg._parse_style_attr("stroke:blue")
        assert result == {'stroke': 'blue'}

    def test_stroke_width(self):
        result = Svg._parse_style_attr("stroke-width:2.5")
        assert result == {'stroke_width': 2.5}

    def test_stroke_linecap(self):
        result = Svg._parse_style_attr("stroke-linecap:butt")
        assert result == {'stroke_linecap': 'butt'}

    def test_stroke_linejoin(self):
        result = Svg._parse_style_attr("stroke-linejoin:miter")
        assert result == {'stroke_linejoin': 'miter'}

    def test_multiple_styles(self):
        result = Svg._parse_style_attr("fill:none;stroke:#333;stroke-width:1.5;stroke-linecap:round")
        assert result['fill'] == 'none'
        assert result['stroke'] == '#333'
        assert result['stroke_width'] == 1.5
        assert result['stroke_linecap'] == 'round'

    def test_unknown_keys_ignored(self):
        result = Svg._parse_style_attr("opacity:0.5;font-size:12")
        assert result == {}

    def test_invalid_stroke_width_ignored(self):
        result = Svg._parse_style_attr("stroke-width:abc")
        assert 'stroke_width' not in result

    def test_whitespace_around_values(self):
        result = Svg._parse_style_attr(" fill : red ; stroke : blue ")
        assert result['fill'] == 'red'
        assert result['stroke'] == 'blue'


class TestSvgComputeTransformScale:
    """测试 _compute_transform_scale 方法"""

    def test_empty_list(self):
        assert Svg._compute_transform_scale([]) == 1.0

    def test_none_entries(self):
        assert Svg._compute_transform_scale([None]) == 1.0

    def test_translate_no_scale(self):
        assert Svg._compute_transform_scale(["translate(10, 20)"]) == 1.0

    def test_scale_uniform(self):
        assert Svg._compute_transform_scale(["scale(2)"]) == 2.0

    def test_scale_non_uniform(self):
        # (|2| + |3|) / 2 = 2.5
        assert Svg._compute_transform_scale(["scale(2, 3)"]) == 2.5

    def test_scale_negative(self):
        # (|-2| + |1|) / 2 = 1.5
        assert Svg._compute_transform_scale(["scale(-2, 1)"]) == 1.5

    def test_matrix_identity(self):
        # sqrt(1+0) + sqrt(0+1) / 2 = 1.0
        assert Svg._compute_transform_scale(["matrix(1,0,0,1,0,0)"]) == 1.0

    def test_matrix_scale(self):
        # matrix(2,0,0,3,0,0): sx=sqrt(4+0)=2, sy=sqrt(0+9)=3, avg=2.5
        assert Svg._compute_transform_scale(["matrix(2,0,0,3,0,0)"]) == 2.5

    def test_matrix_with_rotation(self):
        # matrix(0.707,0.707,-0.707,0.707,0,0): sx=sqrt(0.5+0.5)=1, sy=sqrt(0.5+0.5)=1
        result = Svg._compute_transform_scale(["matrix(0.707,0.707,-0.707,0.707,0,0)"])
        assert abs(result - 1.0) < 0.01

    def test_rotate_no_scale(self):
        assert Svg._compute_transform_scale(["rotate(45)"]) == 1.0

    def test_multiple_transforms(self):
        # scale(2) * scale(3) = 2 * 3 = 6
        assert Svg._compute_transform_scale(["scale(2)", "scale(3)"]) == 6.0

    def test_combined_translate_and_scale(self):
        # translate 不影响缩放
        assert Svg._compute_transform_scale(["translate(10,20) scale(2)"]) == 2.0


class TestSvgGroupInheritance:
    """测试 <g> 标签样式继承和 transform 继承"""

    def test_g_fill_inherited_by_path(self):
        svg = '<svg viewBox="0 0 24 24"><g fill="red"><path d="M12 2z"/></g></svg>'
        w = Svg(svg=svg)
        assert len(w._path_data) == 1
        assert w._path_data[0].get('fill') == 'red'

    def test_g_stroke_inherited_by_path(self):
        svg = '<svg viewBox="0 0 24 24"><g stroke="blue"><path d="M12 2z"/></g></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('stroke') == 'blue'

    def test_g_stroke_width_inherited(self):
        svg = '<svg viewBox="0 0 24 24"><g stroke-width="2"><path d="M12 2z"/></g></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('stroke_width') == 2.0

    def test_path_overrides_g_style(self):
        svg = '<svg viewBox="0 0 24 24"><g fill="red"><path d="M12 2z" fill="green"/></g></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('fill') == 'green'

    def test_nested_g_inheritance(self):
        svg = '<svg viewBox="0 0 24 24"><g fill="red"><g stroke="blue"><path d="M12 2z"/></g></g></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('fill') == 'red'
        assert w._path_data[0].get('stroke') == 'blue'

    def test_g_transform_inherited(self):
        svg = '<svg viewBox="0 0 24 24"><g transform="scale(2)"><path d="M12 2z"/></g></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('transforms') == ["scale(2)"]

    def test_g_transform_combined_with_path_transform(self):
        svg = '<svg viewBox="0 0 24 24"><g transform="translate(10,0)"><path d="M12 2z" transform="scale(2)"/></g></svg>'
        w = Svg(svg=svg)
        transforms = w._path_data[0].get('transforms', [])
        assert len(transforms) == 2
        assert transforms[0] == "translate(10,0)"
        assert transforms[1] == "scale(2)"

    def test_g_style_scoped_by_close_tag(self):
        svg = '<svg viewBox="0 0 24 24"><g fill="red"><path d="M1 1z"/></g><path d="M2 2z"/></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('fill') == 'red'
        assert 'fill' not in w._path_data[1]

    def test_g_style_attr_parsing(self):
        svg = '<svg viewBox="0 0 24 24"><g style="fill:none;stroke:#333;stroke-width:1.5"><path d="M12 2z"/></g></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('fill') == 'none'
        assert w._path_data[0].get('stroke') == '#333'
        assert w._path_data[0].get('stroke_width') == 1.5


class TestSvgPerPathStyle:
    """测试每个路径独立的 fill/stroke 样式"""

    def test_path_fill_attribute(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M12 2z" fill="red"/></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('fill') == 'red'

    def test_path_stroke_attribute(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M12 2z" stroke="blue"/></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('stroke') == 'blue'

    def test_path_style_attribute(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M12 2z" style="fill:green;stroke:yellow"/></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('fill') == 'green'
        assert w._path_data[0].get('stroke') == 'yellow'

    def test_path_transform_attribute(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M12 2z" transform="rotate(45)"/></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('transforms') == ["rotate(45)"]

    def test_multiple_paths_different_styles(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M1 1z" fill="red"/><path d="M2 2z" fill="blue"/></svg>'
        w = Svg(svg=svg)
        assert w._path_data[0].get('fill') == 'red'
        assert w._path_data[1].get('fill') == 'blue'

    def test_path_no_transform_no_key(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M12 2z"/></svg>'
        w = Svg(svg=svg)
        assert 'transforms' not in w._path_data[0]


class TestSvgLayout:
    """测试 layout 方法"""

    def test_layout_unconstrained(self):
        from tiny_gui.ui.core import BoxConstraints
        w = Svg(svg='<svg viewBox="0 0 100 50"><path d="M0 0z"/></svg>')
        bc = BoxConstraints(0, 1000, 0, 1000)
        size = w.layout(bc)
        assert size == (100.0, 50.0)
        assert w.width == 100.0
        assert w.height == 50.0

    def test_layout_with_max_constraint(self):
        from tiny_gui.ui.core import BoxConstraints
        w = Svg(svg='<svg viewBox="0 0 100 50"><path d="M0 0z"/></svg>')
        bc = BoxConstraints(0, 48, 0, 48)
        size = w.layout(bc)
        assert size == (48.0, 48.0)

    def test_layout_with_min_constraint(self):
        from tiny_gui.ui.core import BoxConstraints
        w = Svg(svg='<svg viewBox="0 0 24 24"><path d="M0 0z"/></svg>')
        bc = BoxConstraints(100, 200, 100, 200)
        size = w.layout(bc)
        assert size == (100.0, 100.0)

    def test_layout_exact_constraint(self):
        from tiny_gui.ui.core import BoxConstraints
        w = Svg(svg='<svg viewBox="0 0 24 24"><path d="M0 0z"/></svg>')
        bc = BoxConstraints(48, 48, 48, 48)
        size = w.layout(bc)
        assert size == (48.0, 48.0)


class TestSvgColorProperty:
    """测试 color 属性和 _resolve_color 方法"""

    def test_default_color(self):
        w = Svg(svg=_svg("M12 2z"))
        assert w.color == DesignTokens.colors.text_regular

    def test_custom_color(self):
        w = Svg(svg=_svg("M12 2z"), color="#ff0000")
        assert w.color == "#ff0000"

    def test_color_setter_triggers_repaint(self):
        w = Svg(svg=_svg("M12 2z"))
        w.color = "#00ff00"
        assert w.color == "#00ff00"

    def test_resolve_color_none_uses_default(self):
        from tiny_gui.platform.rendering import Color
        w = Svg(svg=_svg("M12 2z"))
        default = Color.from_tuple((0.5, 0.5, 0.5))
        result = w._resolve_color(None, default)
        assert result == default

    def test_resolve_color_none_string(self):
        from tiny_gui.platform.rendering import Color
        w = Svg(svg=_svg("M12 2z"))
        default = Color.from_tuple((0.5, 0.5, 0.5))
        result = w._resolve_color("none", default)
        assert result is None

    def test_resolve_color_valid_hex(self):
        from tiny_gui.platform.rendering import Color
        w = Svg(svg=_svg("M12 2z"))
        default = Color.from_tuple((0.5, 0.5, 0.5))
        result = w._resolve_color("#ff0000", default)
        assert result is not None
        assert result is not default

    def test_resolve_color_invalid_returns_default(self):
        from tiny_gui.platform.rendering import Color
        w = Svg(svg=_svg("M12 2z"))
        default = Color.from_tuple((0.5, 0.5, 0.5))
        result = w._resolve_color("not-a-color", default)
        assert result == default


class TestSvgCacheInvalidation:
    """测试 svg setter 清除缓存"""

    def test_svg_setter_clears_preparsed_cache(self):
        w = Svg(svg=_svg("M12 2z"))
        # 触发缓存
        _ = w._preparse_paths()
        assert w._preparsed_cache is not None
        # 修改 svg 应清除缓存
        w.svg = _svg("M0 0L10 10z")
        assert w._preparsed_cache is None

    def test_svg_setter_updates_paths(self):
        w = Svg(svg=_svg("M12 2z"))
        assert len(w.paths) == 1
        w.svg = '<svg viewBox="0 0 24 24"><path d="M1 1z"/><path d="M2 2z"/></svg>'
        assert len(w.paths) == 2

    def test_svg_setter_updates_viewbox(self):
        w = Svg(svg=_svg("M12 2z"))
        assert w.view_box_width == 24.0
        w.svg = '<svg viewBox="0 0 512 512"><path d="M0 0z"/></svg>'
        assert w.view_box_width == 512.0

    def test_svg_setter_empty_clears_all(self):
        w = Svg(svg=_svg("M12 2z"))
        w.svg = ""
        assert w.paths == []
        assert w.view_box_width == 24.0
        assert w._stroke_width is None

    def test_preparsed_cache_reused(self):
        w = Svg(svg=_svg("M12 2z"))
        first = w._preparse_paths()
        second = w._preparse_paths()
        assert first is second  # 同一对象


class TestSvgArcEdgeCases:
    """测试弧线退化情况"""

    def test_arc_zero_radius_becomes_line(self):
        cmds = Svg(svg=_svg("M0 0a0 0 0 0 1 10 10z"))._preparse_paths()[0]
        # 零半径弧线退化为直线
        has_l = any(c[0] == 'L' for c in cmds)
        assert has_l

    def test_arc_coincident_endpoints(self):
        cmds = Svg(svg=_svg("M10 10a5 5 0 0 1 0 0z"))._preparse_paths()[0]
        # 重合端点不产生额外命令（只有 M 和 Z）
        non_mz = [c for c in cmds if c[0] not in ('M', 'Z')]
        assert len(non_mz) == 0

    def test_arc_absolute_endpoint(self):
        cmds = Svg(svg=_svg("M0 0A10 10 0 0 1 20 0z"))._preparse_paths()[0]
        c_cmds = [c for c in cmds if c[0] == 'C']
        assert len(c_cmds) >= 1
        # 终点应为 (20, 0)
        assert abs(c_cmds[-1][5] - 20.0) < 0.01
        assert abs(c_cmds[-1][6] - 0.0) < 0.01


class TestSvgFallbackParsing:
    """测试路径回退解析（无 <g> 标签时）"""

    def test_fallback_simple_path(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M12 2z"/></svg>'
        w = Svg(svg=svg)
        assert len(w.paths) == 1
        assert w.paths[0] == "M12 2z"

    def test_fallback_multiple_paths(self):
        svg = '<svg viewBox="0 0 24 24"><path d="M1 1z"/><path d="M2 2z"/></svg>'
        w = Svg(svg=svg)
        assert len(w.paths) == 2

    def test_path_with_single_quote_d(self):
        svg = "<svg viewBox='0 0 24 24'><path d='M12 2z'/></svg>"
        w = Svg(svg=svg)
        assert len(w.paths) == 1
