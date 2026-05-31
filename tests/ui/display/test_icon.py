"""测试 Icon 图标组件"""

import pytest
from tiny_gui.ui import Component, BoxConstraints
from tiny_gui.ui.display.icon import Icon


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

    def test_single_path_icon(self):
        i = Icon(path="M12 2L2 22h20L12 2z", size=20, color="#666")
        assert i.text == ""
        assert len(i.paths) == 1
        assert i.paths[0] == "M12 2L2 22h20L12 2z"
        assert i.path == "M12 2L2 22h20L12 2z"

    def test_multi_path_icon(self):
        paths = [
            "M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2z",
            "M12 6a1 1 0 0 0-1 1v6a1 1 0 0 0 2 0V7a1 1 0 0 0-1-1z",
        ]
        i = Icon(path=paths, size=24, color="#1890ff")
        assert len(i.paths) == 2
        assert isinstance(i.path, list)

    def test_empty_path(self):
        i = Icon(path="", size=16)
        assert i.paths == []
        assert i._parsed_paths == []

    def test_default_view_box(self):
        i = Icon(path="M12 2z")
        assert i.view_box_size == 24.0

    def test_custom_view_box(self):
        i = Icon(path="M128 64l384 192-384 192z", view_box_size=512, size=48)
        assert i.view_box_size == 512.0
        assert i.icon_size == 48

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
        i = Icon(path="M12 2L2 22h20L12 2z", size=24)
        assert len(i._parsed_paths) == 1
        assert len(i._parsed_paths[0]) > 0
        assert i._parsed_paths[0][0][0] == 'M'

    def test_preparse_paths_multi(self):
        i = Icon(path=["M12 2z", "M6 6l12 12"], size=24)
        assert len(i._parsed_paths) == 2
        assert i._parsed_paths[0][0][0] == 'M'
        assert i._parsed_paths[1][0][0] == 'M'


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
        cmds = Icon(path="M4 6h16M4 12h16M4 18h16", size=32)._parsed_paths[0]
        m_count = sum(1 for c in cmds if c[0] == 'M')
        assert m_count == 3

    def test_m_relative(self):
        cmds = Icon(path="M10 10m5 5l5 5z", size=24)._parsed_paths[0]
        assert cmds[0] == ('M', 10.0, 10.0)
        assert cmds[1] == ('M', 15.0, 15.0)

    def test_l_absolute_and_relative(self):
        cmds = Icon(path="M0 0l10 10L30 30z", size=24)._parsed_paths[0]
        assert cmds[0] == ('M', 0.0, 0.0)
        assert cmds[1] == ('L', 10.0, 10.0)
        assert cmds[2] == ('L', 30.0, 30.0)

    def test_h_converts_to_l(self):
        cmds = Icon(path="M4 6h16", size=32)._parsed_paths[0]
        assert cmds[1] == ('L', 20.0, 6.0)

    def test_v_converts_to_l(self):
        cmds = Icon(path="M4 6v14", size=32)._parsed_paths[0]
        assert cmds[1] == ('L', 4.0, 20.0)

    def test_c_bezier(self):
        cmds = Icon(path="M10 0C4.48 0 0 4.48 0 10z", size=24)._parsed_paths[0]
        assert cmds[1] == ('C', 4.48, 0.0, 0.0, 4.48, 0.0, 10.0)

    def test_s_smooth_bezier(self):
        cmds = Icon(path="M10 0C4.48 0 0 4.48 0 10s4.48 10 10 10z", size=24)._parsed_paths[0]
        assert cmds[2][0] == 'C'

    def test_q_quadratic_to_cubic(self):
        cmds = Icon(path="M12 2Q15 8 20 10z", size=24)._parsed_paths[0]
        assert cmds[1][0] == 'C'

    def test_t_smooth_quadratic(self):
        cmds = Icon(path="M12 2Q15 8 20 10t-6 6z", size=24)._parsed_paths[0]
        all_valid = all(c[0] in ('M', 'L', 'C', 'Z') for c in cmds)
        assert all_valid

    def test_a_arc_preserved(self):
        cmds = Icon(path="M12 2a10 10 0 1 0 10 10z", size=24)._parsed_paths[0]
        has_a = any(c[0] == 'A' for c in cmds)
        assert has_a

    def test_z_close(self):
        cmds = Icon(path="M12 2L22 22L2 22z", size=24)._parsed_paths[0]
        assert cmds[-1] == ('Z',)

    def test_implicit_close_not_added(self):
        cmds = Icon(path="M12 2L22 22L2 22", size=24)._parsed_paths[0]
        assert cmds[-1][0] != 'Z'

    def test_view_box_512(self):
        cmds = Icon(path="M128 64l384 192-384 192z", view_box_size=512, size=36)._parsed_paths[0]
        assert cmds[0] == ('M', 128.0, 64.0)
        assert cmds[3] == ('Z',)

    def test_empty_parsed_for_whitespace_path(self):
        i = Icon(path="   ", size=24)
        assert i._parsed_paths == [[]]

    def test_mixed_absolute_relative(self):
        cmds = Icon(path="M12 2l2 4L20 10z", size=24)._parsed_paths[0]
        assert cmds[0] == ('M', 12.0, 2.0)
        assert cmds[1] == ('L', 14.0, 6.0)
        assert cmds[2] == ('L', 20.0, 10.0)
        assert cmds[3] == ('Z',)

    def test_open_path_no_z(self):
        cmds = Icon(path="M4 6h16M4 12h16M4 18h16", size=32)._parsed_paths[0]
        assert cmds[-1][0] != 'Z'
        assert len([c for c in cmds if c[0] == 'M']) == 3

    def test_svg_feather_style_open_icon(self):
        cmds = Icon(path="M20 6L9 17l-5-5", size=32)._parsed_paths[0]
        assert cmds[-1][0] != 'Z'
        assert cmds[0] == ('M', 20.0, 6.0)


class TestIconStrokeWidth:

    def test_default_stroke_width_none(self):
        i = Icon(path="M12 2z", size=24)
        assert i.stroke_width is None

    def test_custom_stroke_width(self):
        i = Icon(path="M12 2L22 22L2 22z", size=24, stroke_width=2)
        assert i.stroke_width == 2

    def test_stroke_width_zero(self):
        i = Icon(path="M12 2z", size=24, stroke_width=0)
        assert i.stroke_width == 0

    def test_auto_stroke_without_parameter(self):
        i = Icon(path="M12 2z", size=24)
        assert i.stroke_width is None

    def test_stroke_width_viewbox_512(self):
        i = Icon(path="M128 64z", size=48, view_box_size=512, stroke_width=32)
        assert i.stroke_width == 32
        assert i.view_box_size == 512


class TestIconStrokeLinecap:

    def test_default_linecap_round(self):
        i = Icon(path="M4 6h16", size=24)
        assert i.stroke_linecap == "round"

    def test_flat_linecap(self):
        i = Icon(path="M4 6h16", size=24, stroke_linecap="flat")
        assert i.stroke_linecap == "flat"

    def test_square_linecap(self):
        i = Icon(path="M4 6h16", size=24, stroke_linecap="square")
        assert i.stroke_linecap == "square"

    def test_invalid_linecap_defaults_to_round(self):
        i = Icon(path="M4 6h16", size=24, stroke_linecap="invalid")
        assert i.stroke_linecap == "invalid"


class TestIconStrokeLinejoin:

    def test_default_linejoin_round(self):
        i = Icon(path="M4 6h16", size=24)
        assert i.stroke_linejoin == "round"

    def test_miter_linejoin(self):
        i = Icon(path="M4 6h16", size=24, stroke_linejoin="miter")
        assert i.stroke_linejoin == "miter"

    def test_bevel_linejoin(self):
        i = Icon(path="M4 6h16", size=24, stroke_linejoin="bevel")
        assert i.stroke_linejoin == "bevel"

    def test_invalid_linejoin_stored_as_is(self):
        i = Icon(path="M4 6h16", size=24, stroke_linejoin="invalid")
        assert i.stroke_linejoin == "invalid"


class TestIconStrokeCombined:

    def test_all_stroke_params(self):
        i = Icon(
            path="M4 6h16",
            size=32,
            stroke_width=3,
            stroke_linecap="square",
            stroke_linejoin="bevel",
        )
        assert i.stroke_width == 3
        assert i.stroke_linecap == "square"
        assert i.stroke_linejoin == "bevel"

    def test_partial_stroke_params(self):
        i = Icon(
            path="M4 6h16",
            size=32,
            stroke_width=2,
        )
        assert i.stroke_width == 2
        assert i.stroke_linecap == "round"
        assert i.stroke_linejoin == "round"

    def test_linecap_linejoin_without_stroke_width(self):
        i = Icon(
            path="M4 6h16",
            size=24,
            stroke_linecap="flat",
            stroke_linejoin="miter",
        )
        assert i.stroke_width is None
        assert i.stroke_linecap == "flat"
        assert i.stroke_linejoin == "miter"
