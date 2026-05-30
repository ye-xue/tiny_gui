"""
Icon 图标组件
支持文本图标和 SVG 路径图标
"""

import math
from typing import Optional, Tuple, List, Union
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...theme import DesignTokens


class Icon(Component):
    """
    图标组件

    特性：
    - 支持文本图标（emoji / unicode 字符）
    - 支持 SVG 路径图标（单条或多条 path）
    - 支持丰富的 SVG 命令：M/m, L/l, H/h, V/v, C/c, S/s, Q/q, T/t, A/a, Z/z
    - 支持自定义颜色和大小
    - 支持自定义 SVG viewBox 尺寸，自动缩放到 target size
    - 支持 stroke-width（描边宽度，viewBox 单位），stroke-linecap/linejoin 默认 round
    - SVG 路径在构造阶段预解析为命令缓存，渲染时直接回放，避免重复解析

    用法：
        # 文本图标
        Icon(text="🏠", size=24, color="#333333")

        # 单条 SVG 路径（默认 viewBox=24，auto stroke）
        Icon(path="M12 2L2 22h20L12 2z", size=20, color="#666")

        # 自定义 stroke-width（viewBox 单位，线性缩放）
        Icon(path="M4 6h16M4 12h16M4 18h16", size=32, color="#666", stroke_width=2)

        # 自定义 viewBox（例如 512×512 的 SVG 图标）
        Icon(path="M256 96c0...z", size=48, view_box_size=512, color="#333", stroke_width=32)

        # 多条 SVG 路径共同构成图标
        Icon(path=[
            "M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2z",
            "M12 6a1 1 0 0 0-1 1v6a1 1 0 0 0 2 0V7a1 1 0 0 0-1-1z",
            "M12 17a1.25 1.25 0 1 0 1.25 1.25A1.25 1.25 0 0 0 12 17z",
        ], size=24, color="#1890ff")
    """

    _EPSILON = 1e-10
    DEFAULT_VIEW_BOX = 24.0

    def __init__(
        self,
        text: str = "",
        path: Union[str, List[str]] = "",
        size: float = 16,
        color: str = DesignTokens.colors.text_regular,
        view_box_size: float = 0.0,
        stroke_width: Optional[float] = None,
        stroke_linecap: str = "round",
        stroke_linejoin: str = "round",
        **kwargs
    ):
        super().__init__(**kwargs)
        self._text = text
        self._path = path if isinstance(path, list) else [path] if path else []
        self._icon_size = size
        self.color = color
        self._view_box_size = view_box_size if view_box_size > 0 else Icon.DEFAULT_VIEW_BOX
        self.stroke_width = stroke_width
        self.stroke_linecap = stroke_linecap
        self.stroke_linejoin = stroke_linejoin
        self._parsed_paths: List[List[Tuple]] = self._preparse_paths()

    @property
    def text(self) -> str:
        return self._text

    @property
    def path(self) -> Union[str, List[str]]:
        return self._path[0] if len(self._path) == 1 else self._path

    @property
    def paths(self) -> List[str]:
        return self._path

    @property
    def icon_size(self) -> float:
        return self._icon_size

    @icon_size.setter
    def icon_size(self, value: float):
        self._icon_size = value
        self.request_layout()

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, value: str):
        self._color = value
        self.request_repaint()

    @property
    def view_box_size(self) -> float:
        return self._view_box_size

    @property
    def stroke_width(self) -> Optional[float]:
        return self._stroke_width

    @stroke_width.setter
    def stroke_width(self, value: Optional[float]):
        self._stroke_width = value
        self.request_repaint()

    @property
    def stroke_linecap(self) -> str:
        return self._stroke_linecap

    @stroke_linecap.setter
    def stroke_linecap(self, value: str):
        self._stroke_linecap = value
        self.request_repaint()

    @property
    def stroke_linejoin(self) -> str:
        return self._stroke_linejoin

    @stroke_linejoin.setter
    def stroke_linejoin(self, value: str):
        self._stroke_linejoin = value
        self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        return (self._icon_size, self._icon_size)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        self.width = max(constraints.min_width, min(self._icon_size, constraints.max_width))
        self.height = max(constraints.min_height, min(self._icon_size, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        rgb = DesignTokens.colors.to_rgb(self._color)
        color_obj = Color.from_tuple(rgb)

        if self._text:
            self._render_text_icon(context, color_obj)
        elif self._parsed_paths:
            self._render_paths_icon(context, color_obj)

    def _render_text_icon(self, context: IGraphicsContext, color: Color):
        font = Font(size=int(self._icon_size), weight=400)
        rect = Rect(self._absolute_x, self._absolute_y + (self.height - self._icon_size) / 2,
                    self.width, self._icon_size)
        context.draw_text(self._text, rect, font, color)

    def _render_paths_icon(self, context: IGraphicsContext, color: Color):
        scale = self.width / self._view_box_size
        if self._stroke_width is not None:
            stroke = self._stroke_width * scale
        else:
            stroke = max(1.0, self.width * 0.052)
        for commands in self._parsed_paths:
            if not commands:
                continue
            path_obj = context.create_path()
            self._replay_commands(path_obj, commands)
            context.save()
            context.translate(self._absolute_x, self._absolute_y)
            if scale != 1.0:
                context.scale(scale, scale)
            context.draw_path(path_obj, fill_color=color, border_color=color, border_width=stroke,
                                linecap=self._stroke_linecap, linejoin=self._stroke_linejoin)
            context.restore()
            path_obj.dispose()

    def _preparse_paths(self) -> List[List[Tuple]]:
        parsed = []
        for path_data in self._path:
            if not path_data.strip():
                parsed.append([])
                continue
            parsed.append(self._preparse_commands(path_data))
        return parsed

    def _preparse_commands(self, data: str) -> List[Tuple]:
        tokens = self._tokenize(data)
        commands: List[Tuple] = []

        cur_x = cur_y = 0.0
        start_x = start_y = 0.0
        last_ctrl_x = last_ctrl_y = 0.0
        cmd = ''

        i = 0
        while i < len(tokens):
            token = tokens[i]

            if token.isalpha():
                cmd = token
                i += 1
            elif not cmd:
                i += 1
                continue

            if cmd == 'M' or cmd == 'm':
                x = float(tokens[i])
                y = float(tokens[i + 1])
                i += 2
                if cmd == 'm':
                    x += cur_x
                    y += cur_y
                cur_x, cur_y = x, y
                start_x, start_y = x, y
                commands.append(('M', x, y))
                cmd = 'L' if cmd == 'm' else 'M'
                last_ctrl_x, last_ctrl_y = x, y

            elif cmd == 'L' or cmd == 'l':
                x = float(tokens[i])
                y = float(tokens[i + 1])
                i += 2
                if cmd == 'l':
                    x += cur_x
                    y += cur_y
                cur_x, cur_y = x, y
                commands.append(('L', x, y))
                last_ctrl_x, last_ctrl_y = x, y

            elif cmd == 'H' or cmd == 'h':
                x = float(tokens[i])
                i += 1
                if cmd == 'h':
                    x += cur_x
                cur_x = x
                commands.append(('L', cur_x, cur_y))
                last_ctrl_x, last_ctrl_y = cur_x, cur_y

            elif cmd == 'V' or cmd == 'v':
                y = float(tokens[i])
                i += 1
                if cmd == 'v':
                    y += cur_y
                cur_y = y
                commands.append(('L', cur_x, cur_y))
                last_ctrl_x, last_ctrl_y = cur_x, cur_y

            elif cmd == 'C' or cmd == 'c':
                cx1 = float(tokens[i])
                cy1 = float(tokens[i + 1])
                cx2 = float(tokens[i + 2])
                cy2 = float(tokens[i + 3])
                x = float(tokens[i + 4])
                y = float(tokens[i + 5])
                i += 6
                if cmd == 'c':
                    cx1 += cur_x
                    cy1 += cur_y
                    cx2 += cur_x
                    cy2 += cur_y
                    x += cur_x
                    y += cur_y
                commands.append(('C', cx1, cy1, cx2, cy2, x, y))
                cur_x, cur_y = x, y
                last_ctrl_x, last_ctrl_y = cx2, cy2

            elif cmd == 'S' or cmd == 's':
                cx1 = 2.0 * cur_x - last_ctrl_x
                cy1 = 2.0 * cur_y - last_ctrl_y
                cx2 = float(tokens[i])
                cy2 = float(tokens[i + 1])
                x = float(tokens[i + 2])
                y = float(tokens[i + 3])
                i += 4
                if cmd == 's':
                    cx2 += cur_x
                    cy2 += cur_y
                    x += cur_x
                    y += cur_y
                commands.append(('C', cx1, cy1, cx2, cy2, x, y))
                cur_x, cur_y = x, y
                last_ctrl_x, last_ctrl_y = cx2, cy2

            elif cmd == 'Q' or cmd == 'q':
                cx = float(tokens[i])
                cy = float(tokens[i + 1])
                x = float(tokens[i + 2])
                y = float(tokens[i + 3])
                i += 4
                if cmd == 'q':
                    cx += cur_x
                    cy += cur_y
                    x += cur_x
                    y += cur_y
                cpx1 = cur_x + 2.0 / 3.0 * (cx - cur_x)
                cpy1 = cur_y + 2.0 / 3.0 * (cy - cur_y)
                cpx2 = x + 2.0 / 3.0 * (cx - x)
                cpy2 = y + 2.0 / 3.0 * (cy - y)
                commands.append(('C', cpx1, cpy1, cpx2, cpy2, x, y))
                cur_x, cur_y = x, y
                last_ctrl_x, last_ctrl_y = cx, cy

            elif cmd == 'T' or cmd == 't':
                cx = 2.0 * cur_x - last_ctrl_x
                cy = 2.0 * cur_y - last_ctrl_y
                x = float(tokens[i])
                y = float(tokens[i + 1])
                i += 2
                if cmd == 't':
                    x += cur_x
                    y += cur_y
                cpx1 = cur_x + 2.0 / 3.0 * (cx - cur_x)
                cpy1 = cur_y + 2.0 / 3.0 * (cy - cur_y)
                cpx2 = x + 2.0 / 3.0 * (cx - x)
                cpy2 = y + 2.0 / 3.0 * (cy - y)
                commands.append(('C', cpx1, cpy1, cpx2, cpy2, x, y))
                cur_x, cur_y = x, y
                last_ctrl_x, last_ctrl_y = cx, cy

            elif cmd == 'A' or cmd == 'a':
                rx = float(tokens[i])
                ry = float(tokens[i + 1])
                x_axis_rotation = float(tokens[i + 2])
                large_arc = int(tokens[i + 3])
                sweep = int(tokens[i + 4])
                x = float(tokens[i + 5])
                y = float(tokens[i + 6])
                i += 7
                if cmd == 'a':
                    x += cur_x
                    y += cur_y
                commands.append(('A', rx, ry, x_axis_rotation, large_arc, sweep, x, y))
                cur_x, cur_y = x, y
                last_ctrl_x, last_ctrl_y = x, y

            elif cmd == 'Z' or cmd == 'z':
                cur_x, cur_y = start_x, start_y
                commands.append(('Z',))
                last_ctrl_x, last_ctrl_y = cur_x, cur_y

            else:
                i += 1

        return commands

    @staticmethod
    def _replay_commands(path_obj, commands: List[Tuple]):
        cur_x = cur_y = 0.0
        for cmd in commands:
            c = cmd[0]
            if c == 'M':
                cur_x, cur_y = cmd[1], cmd[2]
                path_obj.move_to(cur_x, cur_y)
            elif c == 'L':
                cur_x, cur_y = cmd[1], cmd[2]
                path_obj.line_to(cur_x, cur_y)
            elif c == 'C':
                path_obj.bezier_to(cmd[1], cmd[2], cmd[3], cmd[4], cmd[5], cmd[6])
                cur_x, cur_y = cmd[5], cmd[6]
            elif c == 'A':
                Icon._arc_to(
                    path_obj,
                    cur_x, cur_y,
                    cmd[1], cmd[2], cmd[3], cmd[4], cmd[5],
                    cmd[6], cmd[7],
                )
                cur_x, cur_y = cmd[6], cmd[7]
            elif c == 'Z':
                path_obj.close()

    @staticmethod
    def _tokenize(data: str) -> List[str]:
        result = []
        current = ""
        for ch in data:
            if ch.isspace() or ch == ',':
                if current:
                    result.append(current)
                    current = ""
                continue

            if ch.isalpha():
                if current:
                    if current[-1] in ('e', 'E'):
                        current += ch
                    elif ch in ('e', 'E') and (current[-1].isdigit() or current[-1] == '.'):
                        current += ch
                    else:
                        result.append(current)
                        current = ""
                        result.append(ch)
                else:
                    result.append(ch)
                continue

            if ch == '-':
                if current and current[-1] not in ('e', 'E'):
                    result.append(current)
                    current = ch
                else:
                    current += ch
                continue

            if ch == '.':
                if current and '.' in current:
                    result.append(current)
                    current = ch
                else:
                    current += ch
                continue

            current += ch

        if current:
            result.append(current)
        return result

    @staticmethod
    def _arc_to(path_obj, x1, y1, rx, ry, angle, large_arc, sweep, x2, y2):
        if abs(x1 - x2) < Icon._EPSILON and abs(y1 - y2) < Icon._EPSILON:
            return

        rx = abs(rx)
        ry = abs(ry)

        cos_a = math.cos(math.radians(angle))
        sin_a = math.sin(math.radians(angle))

        x1p = cos_a * (x1 - x2) / 2 + sin_a * (y1 - y2) / 2
        y1p = -sin_a * (x1 - x2) / 2 + cos_a * (y1 - y2) / 2

        lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry)
        if lam > 1:
            s = math.sqrt(lam)
            rx *= s
            ry *= s

        sign = 1 if large_arc != sweep else -1
        rx2 = rx * rx
        ry2 = ry * ry
        num = rx2 * ry2 - rx2 * y1p * y1p - ry2 * x1p * x1p
        num = max(0, num)
        den = rx2 * y1p * y1p + ry2 * x1p * x1p
        coef = sign * math.sqrt(num / den) if den > Icon._EPSILON else 0

        cxp = coef * (rx * y1p) / ry
        cyp = coef * (-ry * x1p) / rx

        cx = cos_a * cxp - sin_a * cyp + (x1 + x2) / 2
        cy = sin_a * cxp + cos_a * cyp + (y1 + y2) / 2

        def _angle_between(ux, uy, vx, vy):
            dot = ux * vx + uy * vy
            length = math.sqrt(ux * ux + uy * uy) * math.sqrt(vx * vx + vy * vy)
            if length < Icon._EPSILON:
                return 0
            cos_val = max(-1.0, min(1.0, dot / length))
            a = math.degrees(math.acos(cos_val))
            if ux * vy - uy * vx < 0:
                a = -a
            return a

        ux = (x1p - cxp) / (rx if rx > Icon._EPSILON else 1)
        uy = (y1p - cyp) / (ry if ry > Icon._EPSILON else 1)
        vx = (-x1p - cxp) / (rx if rx > Icon._EPSILON else 1)
        vy = (-y1p - cyp) / (ry if ry > Icon._EPSILON else 1)

        start_angle = _angle_between(1, 0, ux, uy)
        delta = _angle_between(ux, uy, vx, vy)

        if sweep == 0 and delta > 0:
            delta -= 360
        elif sweep == 1 and delta < 0:
            delta += 360

        rect = Rect(cx - rx, cy - ry, rx * 2, ry * 2)
        path_obj.arc_to(rect, start_angle, delta)

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return (abs_x <= window_mouse_x < abs_x + self.width and
                abs_y <= window_mouse_y < abs_y + self.height)
