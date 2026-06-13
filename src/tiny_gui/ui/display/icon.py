"""
Icon 图标组件
支持文本图标和标准 SVG 内容
"""

import math
import re
import logging
from typing import Optional, Tuple, List
from ..core import Component, BoxConstraints
from ...platform.rendering import IGraphicsContext, Rect, Color, Font
from ...platform.events import Event, EventType
from ...platform.cursor import CursorType
from ...theme import DesignTokens


class Icon(Component):
    """
    图标组件

    特性：
    - 支持文本图标（emoji / unicode 字符）
    - 支持标准 SVG 内容，自动解析 viewBox、path 数据及 stroke 属性
    - 支持丰富的 SVG 命令：M/m, L/l, H/h, V/v, C/c, S/s, Q/q, T/t, A/a, Z/z
    - 支持自定义颜色和大小
    - SVG 路径在构造阶段预解析为命令缓存，渲染时直接回放，避免重复解析

    用法：
        # 文本图标
        Icon(text="A", size=24, color="#333333")

        # 标准 SVG 内容（自动解析 viewBox、path 和 stroke 属性）
        Icon(svg='<svg viewBox="64 64 896 896"><path d="M946.5 505L560.1..."/></svg>', size=24, color="#333333")

        # 通过图标库按类名导入
        from tiny_gui.ui.display.icons import Home
        icon = Home(size=24, color="#333333")
    """

    _EPSILON = 1e-10
    DEFAULT_VIEW_BOX = 24.0

    def __init__(
        self,
        text: str = "",
        svg: str = "",
        size: float = 16,
        color: str = DesignTokens.colors.text_regular,
        **kwargs
    ):
        """
        Args:
            text: 文本图标内容（emoji/unicode 字符，与 svg 二选一）
            svg: SVG 内容字符串（与 text 二选一）
            size: 图标大小
            color: 图标颜色
        """
        super().__init__(**kwargs)

        self._pressed = False

        self.svg = svg
        self.text = text
        self.icon_size = size
        self.color = color

        if self.on_click:
            self.on(EventType.MOUSE_ENTER, self._handle_mouse_enter)
            self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
            self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)
            self.on(EventType.MOUSE_UP, self._handle_mouse_up)

    def _handle_mouse_enter(self, event):
        self.set_cursor(CursorType.HAND)
        self.request_repaint()

    def _handle_mouse_leave(self, event):
        self._pressed = False
        self.set_cursor(CursorType.ARROW)
        self.request_repaint()

    def _handle_mouse_down(self, event):
        if hasattr(event, 'mouse') and event.mouse:
            if self.hit_test(event.mouse.x, event.mouse.y):
                self._pressed = True
                self.request_repaint()

    def _handle_mouse_up(self, event):
        if hasattr(event, 'mouse') and event.mouse:
            if self.hit_test(event.mouse.x, event.mouse.y) and self._pressed:
                self._pressed = False
                self.request_repaint()
            elif self._pressed:
                self._pressed = False
                self.request_repaint()

    @property
    def text(self) -> str:
        return self._text

    @text.setter
    def text(self, value):
        if getattr(self, '_text', None) != value:
            self._text = value
            if value and len(value) > 2:
                logging.warning(
                    f"Icon: text='{value}' 包含多个字符，建议使用单字符 emoji 或 SVG 图标。"
                    f"多文字图标会自动缩小字体以适配边界，但显示效果可能不佳。"
                )
            self.request_repaint()

    @property
    def paths(self) -> List[str]:
        return self._path

    @property
    def svg(self) -> str:
        return self._svg if hasattr(self, '_svg') else ""

    @svg.setter
    def svg(self, value):
        self._svg = value
        if value:
            parsed = Icon._parse_svg(value)
            self._path = parsed["paths"]
            self._view_box_size = parsed["view_box_size"]
            self._view_box_x = parsed["view_box_x"]
            self._view_box_y = parsed["view_box_y"]
            self._stroke_width = parsed["stroke_width"]
            self._stroke_linecap = parsed["stroke_linecap"] or "round"
            self._stroke_linejoin = parsed["stroke_linejoin"] or "round"
        else:
            self._path = []
            self._view_box_size = Icon.DEFAULT_VIEW_BOX
            self._view_box_x = 0.0
            self._view_box_y = 0.0
            self._stroke_width = None
            self._stroke_linecap = "round"
            self._stroke_linejoin = "round"
        self.request_repaint()

    @property
    def icon_size(self) -> float:
        return self._icon_size

    @icon_size.setter
    def icon_size(self, value: float):
        if getattr(self, '_icon_size', None) != value:
            self._icon_size = value
            self.request_layout()

    @property
    def color(self) -> str:
        return self._color

    @color.setter
    def color(self, value: str):
        if getattr(self, '_color', None) != value:
            self._color = value
            self.request_repaint()

    @property
    def view_box_size(self) -> float:
        return self._view_box_size

    @property
    def view_box_x(self) -> float:
        return self._view_box_x

    @property
    def view_box_y(self) -> float:
        return self._view_box_y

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
        elif self._path:
            self._render_paths_icon(context, color_obj)

    def _cache_id(self) -> tuple:
        return ('bmp', hash(self._svg), self._icon_size, self._color)

    def _render_text_icon(self, context: IGraphicsContext, color: Color):
        font_size = int(self._icon_size)
        font = Font(size=font_size, weight=400)

        # 测量文本宽度，自动缩小字体以适配图标边界
        text_w, text_h = context.measure_text(self._text, font)
        if text_w > self.width and text_w > 0:
            font_size = max(6, int(font_size * self.width / text_w))
            font = Font(size=font_size, weight=400)

        # 垂直居中
        actual_h = font_size
        y_offset = (self.height - actual_h) / 2
        rect = Rect(self.x, self.y + y_offset, self.width, actual_h)
        context.draw_text(self._text, rect, font, color)

    def _render_paths_icon(self, context: IGraphicsContext, color: Color):
        cache_id = self._cache_id()
        rect = Rect(self.x, self.y, self.width, self.height)

        if context.draw_bitmap_cache(cache_id, rect):
            return

        # 按需解析 SVG 路径为命令（位图缓存命中时不解析）
        parsed_paths = self._preparse_paths()

        icon = self

        def _draw_to_cache(ctx: IGraphicsContext):
            scale = icon.width / icon._view_box_size
            if icon._stroke_width is not None:
                stroke = icon._stroke_width * scale
            else:
                stroke = max(1.0, icon.width * 0.052)
            for commands in parsed_paths:
                if not commands:
                    continue
                path_obj = ctx.create_path()
                Icon._replay_commands(path_obj, commands)
                ctx.save()
                if scale != 1.0:
                    ctx.scale(scale, scale)
                if icon._view_box_x != 0 or icon._view_box_y != 0:
                    ctx.translate(-icon._view_box_x, -icon._view_box_y)
                ctx.draw_path(path_obj, fill_color=color, border_color=color, border_width=stroke,
                              linecap=icon._stroke_linecap, linejoin=icon._stroke_linejoin)
                ctx.restore()
                path_obj.dispose()

        if context.create_bitmap_cache(cache_id, self.width, self.height, _draw_to_cache):
            context.draw_bitmap_cache(cache_id, rect)
        else:
            self._render_paths_direct(self, context, color, parsed_paths)

    @staticmethod
    def _render_paths_direct(icon: 'Icon', context: IGraphicsContext, color: Color, parsed_paths: List[List[Tuple]]):
        scale = icon.width / icon._view_box_size
        if icon._stroke_width is not None:
            stroke = icon._stroke_width * scale
        else:
            stroke = max(1.0, icon.width * 0.052)
        for commands in parsed_paths:
            if not commands:
                continue
            path_obj = context.create_path()
            Icon._replay_commands(path_obj, commands)
            context.save()
            context.translate(icon.x, icon.y)
            if scale != 1.0:
                context.scale(scale, scale)
            if icon._view_box_x != 0 or icon._view_box_y != 0:
                context.translate(-icon._view_box_x, -icon._view_box_y)
            context.draw_path(path_obj, fill_color=color, border_color=color, border_width=stroke,
                              linecap=icon._stroke_linecap, linejoin=icon._stroke_linejoin)
            context.restore()
            path_obj.dispose()

    @staticmethod
    def _parse_svg(svg_content: str) -> dict:
        parsed_paths: List[str] = []
        view_box_size = Icon.DEFAULT_VIEW_BOX
        view_box_x = 0.0
        view_box_y = 0.0
        stroke_width = None
        stroke_linecap = None
        stroke_linejoin = None

        vb_match = re.search(r'viewBox\s*=\s*"([^"]+)"', svg_content)
        if not vb_match:
            vb_match = re.search(r"viewBox\s*=\s*'([^']+)'", svg_content)
        if vb_match:
            parts = vb_match.group(1).strip().split()
            if len(parts) == 4:
                view_box_x = float(parts[0])
                view_box_y = float(parts[1])
                view_box_size = float(parts[2])

        sw_match = re.search(r'<svg[^>]*?stroke-width\s*=\s*"([^"]+)"', svg_content)
        if not sw_match:
            sw_match = re.search(r"<svg[^>]*?stroke-width\s*=\s*'([^']+)'", svg_content)
        if not sw_match:
            sw_match = re.search(r'<path[^>]*?stroke-width\s*=\s*"([^"]+)"', svg_content)
        if not sw_match:
            sw_match = re.search(r"<path[^>]*?stroke-width\s*=\s*'([^']+)'", svg_content)
        if sw_match:
            stroke_width = float(sw_match.group(1))

        slc_match = re.search(r'<svg[^>]*?stroke-linecap\s*=\s*"([^"]+)"', svg_content)
        if not slc_match:
            slc_match = re.search(r"<svg[^>]*?stroke-linecap\s*=\s*'([^']+)'", svg_content)
        if not slc_match:
            slc_match = re.search(r'<path[^>]*?stroke-linecap\s*=\s*"([^"]+)"', svg_content)
        if not slc_match:
            slc_match = re.search(r"<path[^>]*?stroke-linecap\s*=\s*'([^']+)'", svg_content)
        if slc_match:
            stroke_linecap = slc_match.group(1)

        slj_match = re.search(r'<svg[^>]*?stroke-linejoin\s*=\s*"([^"]+)"', svg_content)
        if not slj_match:
            slj_match = re.search(r"<svg[^>]*?stroke-linejoin\s*=\s*'([^']+)'", svg_content)
        if not slj_match:
            slj_match = re.search(r'<path[^>]*?stroke-linejoin\s*=\s*"([^"]+)"', svg_content)
        if not slj_match:
            slj_match = re.search(r"<path[^>]*?stroke-linejoin\s*=\s*'([^']+)'", svg_content)
        if slj_match:
            stroke_linejoin = slj_match.group(1)

        for d_match in re.finditer(r'<path\s[^>]*?d\s*=\s*"([^"]+)"', svg_content):
            parsed_paths.append(d_match.group(1))
        if not parsed_paths:
            for d_match in re.finditer(r"<path\s[^>]*?d\s*=\s*'([^']+)'", svg_content):
                parsed_paths.append(d_match.group(1))

        return {
            "paths": parsed_paths,
            "view_box_size": view_box_size,
            "view_box_x": view_box_x,
            "view_box_y": view_box_y,
            "stroke_width": stroke_width,
            "stroke_linecap": stroke_linecap,
            "stroke_linejoin": stroke_linejoin,
        }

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
                rx = float(tokens[i]); i += 1
                ry = float(tokens[i]); i += 1
                x_axis_rotation = float(tokens[i]); i += 1
                token = tokens[i]
                if token in ('0', '1'):
                    large_arc = int(token); i += 1
                elif len(token) > 1 and token[0] in '01':
                    large_arc = int(token[0])
                    tokens[i] = token[1:]
                else:
                    large_arc = int(float(token)); i += 1
                token = tokens[i]
                if token in ('0', '1'):
                    sweep = int(token); i += 1
                elif len(token) > 1 and token[0] in '01':
                    sweep = int(token[0])
                    tokens[i] = token[1:]
                else:
                    sweep = int(float(token)); i += 1
                x = float(tokens[i]); i += 1
                y = float(tokens[i]); i += 1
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
