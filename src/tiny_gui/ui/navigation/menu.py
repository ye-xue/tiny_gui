"""
Menu 菜单组件
为页面和功能提供导航的菜单
"""

from typing import Callable, List, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...platform.rendering import IGraphicsContext
from ...platform.window import CursorType
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..display.icons import Down, Right
from ..enums import MenuMode


class MenuItem:
    """菜单项（内部数据类）"""

    def __init__(
        self,
        key: str,
        label: str,
        icon: str = "",
        children: Optional[List["MenuItem"]] = None,
        disabled: bool = False,
        divided: bool = False,
        **extra,
    ):
        self.key = key
        self.label = label
        self.icon = icon
        self.children = children
        self.disabled = disabled
        self.divided = divided
        self.expanded = False
        self.extra = extra

    @classmethod
    def from_dict(
        cls,
        data: dict,
        key_field: str = "key",
        label_field: str = "label",
        icon_field: str = "icon",
        children_field: str = "children",
        disabled_field: str = "disabled",
        divided_field: str = "divided",
    ) -> "MenuItem":
        known_fields = {key_field, label_field, icon_field, children_field, disabled_field, divided_field}
        extra = {k: v for k, v in data.items() if k not in known_fields}

        children = None
        raw_children = data.get(children_field)
        if raw_children:
            children = [
                cls.from_dict(child, key_field, label_field, icon_field, children_field, disabled_field, divided_field)
                for child in raw_children
            ]

        raw_icon = data.get(icon_field, "")
        if hasattr(raw_icon, "_text") and hasattr(raw_icon, "icon_size"):
            icon = raw_icon
        elif raw_icon:
            icon = str(raw_icon)
        else:
            icon = ""

        return cls(
            key=str(data.get(key_field, "")),
            label=str(data.get(label_field, "")),
            icon=icon,
            children=children,
            disabled=bool(data.get(disabled_field, False)),
            divided=bool(data.get(divided_field, False)),
            **extra,
        )

    @classmethod
    def from_list(
        cls,
        data_list: list,
        key_field: str = "key",
        label_field: str = "label",
        icon_field: str = "icon",
        children_field: str = "children",
        disabled_field: str = "disabled",
        divided_field: str = "divided",
    ) -> List["MenuItem"]:
        return [
            cls.from_dict(item, key_field, label_field, icon_field, children_field, disabled_field, divided_field)
            for item in data_list
        ]


class Menu(Component):
    """
    菜单组件

    特性：
    - 支持垂直/水平/内联三种模式
    - 支持 Menu 嵌套 Menu 的层级结构
    - 支持展开/折叠（内联模式）
    - 支持禁用菜单项
    - 支持选中高亮
    - 支持分割线
    - 支持图标

    用法：
        # 方式一：Menu 嵌套 Menu（推荐）
        Menu(
            children=[
                Menu(label="首页", icon="🏠", key="home"),
                Menu(label="用户管理", icon="👤", key="user", children=[
                    Menu(label="用户列表", key="user-list"),
                    Menu(label="角色管理", key="user-role"),
                ]),
                Menu(label="系统设置", icon="⚙", key="settings"),
            ],
            mode=MenuMode.INLINE,
            on_select=lambda key: print(f"选中: {key}"),
        )

        # 方式二：使用 MenuItem 对象（兼容）
        Menu(
            items=[
                MenuItem("home", "首页", icon="🏠"),
                MenuItem("user", "用户管理", children=[
                    MenuItem("user-list", "用户列表"),
                ]),
            ],
            mode=MenuMode.INLINE,
        )

        # 方式三：使用嵌套字典数据（兼容）
        Menu(
            data=[
                {'title': '首页', 'name': 'home', 'icon': '🏠'},
                {'title': '用户管理', 'name': 'user', 'children': [
                    {'title': '用户列表', 'name': 'user-list'},
                ]},
            ],
            mode=MenuMode.INLINE,
        )

    """

    @property
    def mode(self) -> MenuMode:
        return self._mode

    @mode.setter
    def mode(self, value):
        self._mode = self.convert_enum(value, MenuMode)
        self.request_layout()

    @property
    def active_key(self) -> str:
        return self._active_key

    @active_key.setter
    def active_key(self, value: str):
        self._active_key = value
        self.request_repaint()

    @property
    def collapsed(self) -> bool:
        return self._collapsed

    @collapsed.setter
    def collapsed(self, value: bool):
        self._collapsed = value
        self.request_layout()

    @property
    def label(self) -> str:
        return self._label

    @label.setter
    def label(self, value: str):
        self._label = value

    @property
    def icon(self) -> str:
        return self._icon

    @icon.setter
    def icon(self, value: str):
        self._icon = value

    @property
    def items(self):
        return self._items

    @items.setter
    def items(self, value):
        self._items = value or []
        self.request_layout()

    @property
    def data(self):
        return self._items

    @data.setter
    def data(self, value):
        self._items = MenuItem.from_list(value) if value else []
        self.request_layout()

    @property
    def disabled(self) -> bool:
        return self._disabled

    @disabled.setter
    def disabled(self, value: bool):
        self._disabled = value

    @property
    def divided(self) -> bool:
        return self._divided

    @divided.setter
    def divided(self, value: bool):
        self._divided = value

    @property
    def collapsed_width(self) -> float:
        return self._collapsed_width

    @collapsed_width.setter
    def collapsed_width(self, value: float):
        self._collapsed_width = value
        self.request_layout()

    def __init__(
        self,
        label: str = "",
        icon: str = "",
        key: str = "",
        children: Optional[List["Menu"]] = None,
        items: Optional[List[MenuItem]] = None,
        data: Optional[List[dict]] = None,
        disabled: bool = False,
        divided: bool = False,
        mode: Union[MenuMode, str] = MenuMode.VERTICAL,
        active_key: str = "",
        collapsed: bool = False,
        collapsed_width: float = 64,
        on_select: Optional[Callable[[str], None]] = None,
        on_open_change: Optional[Callable[[str, bool], None]] = None,
        **kwargs,
    ):
        """
        Args:
            label: 菜单项标签文字
            icon: 菜单项图标（字符串或 SVG 图标对象）
            key: 菜单项唯一标识
            children: 子菜单列表（Menu 嵌套）
            items: MenuItem 对象列表
            data: 字典数据列表（自动转换为 MenuItem）
            disabled: 是否禁用
            divided: 是否显示分割线
            mode: 菜单模式（MenuMode.VERTICAL / HORIZONTAL / INLINE）
            active_key: 当前激活项的 key
            collapsed: 是否折叠（仅垂直模式有效）
            collapsed_width: 折叠后的宽度
            on_select: 选中菜单项的回调，接收 key
            on_open_change: 展开/折叠子菜单的回调，接收 key 和展开状态
            **kwargs: 基类 Component 参数（如 key, id, on_click 等）
        """
        super().__init__(**kwargs)

        # 纯内部状态（无 property）
        self._hovered_key: Optional[str] = None
        self._menu_key = key
        self._on_select = on_select
        self._on_open_change = on_open_change

        # _children 覆盖基类实例属性（组合式子组件管理，与基类 _children 冲突故直接赋值）
        self._children = list(children) if children else []

        # property 参数走 setter
        self.label = label
        self.icon = icon
        self.disabled = disabled
        self.divided = divided
        self.collapsed_width = collapsed_width
        self.mode = self.convert_enum(mode, MenuMode)
        self.active_key = active_key
        self.collapsed = collapsed

        if items is not None:
            self._items = items
        elif data is not None:
            self._items = MenuItem.from_list(data)
        elif self._children:
            self._items = [c._to_menu_item() for c in self._children if isinstance(c, Menu)]
        else:
            self._items = []

        self.on(EventType.MOUSE_MOVE, self._handle_mouse_move)
        self.on(EventType.MOUSE_LEAVE, self._handle_mouse_leave)
        self.on(EventType.MOUSE_DOWN, self._handle_mouse_down)

    def _to_menu_item(self) -> MenuItem:
        child_items = None
        if self._children:
            child_items = [c._to_menu_item() for c in self._children if isinstance(c, Menu)]
        return MenuItem(
            key=self._menu_key,
            label=self._label,
            icon=self._icon,
            children=child_items,
            disabled=self._disabled,
            divided=self._divided,
        )

    def _flatten_visible_items(self, items: Optional[List[MenuItem]] = None, depth: int = 0) -> List[Tuple[MenuItem, int]]:
        result = []
        for item in items or self._items:
            result.append((item, depth))
            if self._mode == MenuMode.INLINE and item.expanded and item.children:
                result.extend(self._flatten_visible_items(item.children, depth + 1))
        return result

    def _get_item_height(self) -> float:
        return theme_manager.current_theme.menu_item_height

    def _get_sub_item_height(self) -> float:
        return theme_manager.current_theme.menu_item_height

    def _get_total_height(self) -> float:
        if self._mode == MenuMode.HORIZONTAL:
            return self._get_item_height()
        visible = self._flatten_visible_items()
        total = 0.0
        for item, depth in visible:
            total += self._get_sub_item_height() if depth > 0 else self._get_item_height()
        return total

    def _find_item_by_key(self, items: List[MenuItem], key: str) -> Optional[MenuItem]:
        for item in items:
            if item.key == key:
                return item
            if item.children:
                found = self._find_item_by_key(item.children, key)
                if found:
                    return found
        return None

    def _is_ancestor_of_active(self, item: MenuItem) -> bool:
        if not self._active_key or not item.children:
            return False
        return self._find_item_by_key(item.children, self._active_key) is not None

    @staticmethod
    def _get_icon_display(icon) -> str:
        if not icon:
            return ""
        if hasattr(icon, "_text") and hasattr(icon, "_path"):
            return getattr(icon, "_text", "")
        return str(icon)

    def _render_menu_icon(
        self, context: IGraphicsContext, icon, x: float, y: float, w: float, h: float, font: Font, color: Color
    ):
        if not icon:
            return
        if isinstance(icon, str):
            icon_rect = Rect(x, y, w, h)
            context.draw_text(icon, icon_rect, font, color)
        elif hasattr(icon, "_text") and icon._text:
            icon_rect = Rect(x, y, w, h)
            context.draw_text(icon._text, icon_rect, font, color)
        elif hasattr(icon, "_parsed_paths") and icon._parsed_paths:
            scale = w / getattr(icon, "view_box_size", 24.0)
            stroke_w = getattr(icon, "_stroke_width", None)
            if stroke_w is not None:
                stroke = stroke_w * scale
            else:
                stroke = max(1.0, w * 0.052)
            for commands in icon._parsed_paths:
                if not commands:
                    continue
                path_obj = context.create_path()
                icon._replay_commands(path_obj, commands)
                context.save()
                context.translate(x, y)
                if scale != 1.0:
                    context.scale(scale, scale)
                vb_x = getattr(icon, "_view_box_x", 0.0)
                vb_y = getattr(icon, "_view_box_y", 0.0)
                if vb_x != 0 or vb_y != 0:
                    context.translate(-vb_x, -vb_y)
                context.draw_path(
                    path_obj,
                    fill_color=color,
                    border_color=color,
                    border_width=stroke,
                    linecap=getattr(icon, "_stroke_linecap", "round"),
                    linejoin=getattr(icon, "_stroke_linejoin", "round"),
                )
                context.restore()
                path_obj.dispose()

    def _find_item_at_y(self, local_y: float):
        """根据 y 坐标查找对应的菜单项（考虑子项不同高度）"""
        visible = self._flatten_visible_items()
        y_offset = 0.0
        for item, depth in visible:
            item_h = self._get_sub_item_height() if depth > 0 else self._get_item_height()
            if y_offset <= local_y < y_offset + item_h:
                return item, depth
            y_offset += item_h
        return None, None

    def _handle_mouse_move(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_x, local_y = event.local_x, event.local_y

        found = None
        if self._mode == MenuMode.HORIZONTAL:
            item_w = self.width / max(len(self._items), 1)
            idx = int(local_x / item_w)
            if 0 <= idx < len(self._items) and not self._items[idx].disabled:
                found = self._items[idx].key
        else:
            item, depth = self._find_item_at_y(local_y)
            if item and not item.disabled:
                found = item.key

        if found != self._hovered_key:
            self._hovered_key = found
            self.set_cursor(CursorType.HAND if found else CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_leave(self, event):
        if self._hovered_key is not None:
            self._hovered_key = None
            self.set_cursor(CursorType.ARROW)
            self.request_repaint()

    def _handle_mouse_down(self, event):
        if not hasattr(event, "mouse") or not event.mouse:
            return
        local_x, local_y = event.local_x, event.local_y

        if self._mode == MenuMode.HORIZONTAL:
            item_w = self.width / max(len(self._items), 1)
            idx = int(local_x / item_w)
            if 0 <= idx < len(self._items):
                item = self._items[idx]
                if not item.disabled:
                    if item.children:
                        pass
                    else:
                        self._active_key = item.key
                        if self._on_select:
                            self._on_select(item.key)
                        self.request_repaint()
        else:
            item, depth = self._find_item_at_y(local_y)
            if not item or item.disabled:
                return

            if item.children and self._mode == MenuMode.INLINE:
                item.expanded = not item.expanded
                if self._on_open_change:
                    self._on_open_change(item.key, item.expanded)
                self.request_layout()
                self.request_repaint()
            else:
                self._active_key = item.key
                if self._on_select:
                    self._on_select(item.key)
                self.request_repaint()

    def get_preferred_size(self) -> Tuple[float, float]:
        if self._mode == MenuMode.HORIZONTAL:
            return (len(self._items) * 120, self._get_item_height())
        elif self._collapsed:
            return (self._collapsed_width, self._get_total_height())
        else:
            return (240, self._get_total_height())

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        pref_w, pref_h = self.get_preferred_size()
        self.width = max(constraints.min_width, min(pref_w, constraints.max_width))
        self.height = max(constraints.min_height, min(pref_h, constraints.max_height))
        return (self.width, self.height)

    def render(self, context: IGraphicsContext):
        if self._mode == MenuMode.HORIZONTAL:
            self._render_horizontal(context)
        else:
            self._render_vertical(context)

    def _render_horizontal(self, context: IGraphicsContext):
        # ✅ theme_manager.current_theme.X 已是 Color 实例，渲染层直接使用
        bg_color = theme_manager.current_theme.bg_container
        primary_color = theme_manager.current_theme.primary
        active_bg = theme_manager.current_theme.primary_bg
        hover_bg = theme_manager.current_theme.fill_tertiary
        item_radius = theme_manager.current_theme.border_radius_sm

        bg_rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(bg_rect, fill_color=bg_color)

        item_w = self.width / max(len(self._items), 1)
        font = Font(size=theme_manager.current_theme.font_size_base, weight=400)
        active_font = Font(size=theme_manager.current_theme.font_size_base, weight=500)

        for i, item in enumerate(self._items):
            ix = i * item_w
            iy = 0
            is_active = item.key == self._active_key
            is_hovered = item.key == self._hovered_key

            # 激活项：primary_bg 圆角背景 + 2px 底部指示条
            if is_active:
                active_rect = Rect(ix + 2, iy + 2, item_w - 4, self.height - 4)
                context.draw_rectangle(active_rect, fill_color=active_bg, radius=item_radius)
                indicator_rect = Rect(ix, iy + self.height - 2, item_w, 2)
                context.draw_rectangle(indicator_rect, fill_color=primary_color)

            # hover：fill_tertiary 圆角背景
            if is_hovered and not is_active:
                hover_rect = Rect(ix + 2, iy + 2, item_w - 4, self.height - 4)
                context.draw_rectangle(hover_rect, fill_color=hover_bg, radius=item_radius)

            # disabled：text_disabled
            if item.disabled:
                color_obj = theme_manager.current_theme.text_disabled
            elif is_active:
                color_obj = primary_color
            elif is_hovered:
                color_obj = primary_color  # antd: hover 文字 = colorPrimary
            else:
                color_obj = theme_manager.current_theme.text  # antd: 未选中 = colorText

            if item.icon:
                icon_w = theme_manager.current_theme.font_size_base + 4
                label_w = len(item.label) * 7
                total_w = icon_w + label_w + 4
                start_x = ix + (item_w - total_w) / 2
                self._render_menu_icon(
                    context,
                    item.icon,
                    start_x,
                    iy + (self.height - theme_manager.current_theme.font_size_base) / 2,
                    icon_w,
                    theme_manager.current_theme.font_size_base,
                    active_font if is_active else font,
                    color_obj,
                )
                text_x = start_x + icon_w + 4
            else:
                text_x = ix + (item_w - len(item.label) * 7) / 2

            text_rect = Rect(
                text_x,
                iy + (self.height - theme_manager.current_theme.font_size_base) / 2,
                item_w - 8,
                theme_manager.current_theme.font_size_base,
            )
            context.draw_text(item.label, text_rect, active_font if is_active else font, color_obj)

    def _render_vertical(self, context: IGraphicsContext):
        # ✅ theme_manager.current_theme.X 已是 Color 实例，渲染层直接使用
        bg_color = theme_manager.current_theme.bg_container
        primary_color = theme_manager.current_theme.primary
        active_bg = theme_manager.current_theme.primary_bg
        hover_bg = theme_manager.current_theme.fill_tertiary
        item_radius = theme_manager.current_theme.border_radius_sm

        bg_rect = Rect(0, 0, self.width, self.height)
        context.draw_rectangle(bg_rect, fill_color=bg_color)

        visible = self._flatten_visible_items()
        font = Font(size=theme_manager.current_theme.font_size_base, weight=400)
        active_font = Font(size=theme_manager.current_theme.font_size_base, weight=500)

        y_offset = 0.0
        for i, (item, depth) in enumerate(visible):
            item_h = self._get_sub_item_height() if depth > 0 else self._get_item_height()
            iy = y_offset
            is_active = item.key == self._active_key
            is_ancestor_active = not is_active and self._is_ancestor_of_active(item)
            is_hovered = item.key == self._hovered_key

            # 激活项：primary_bg 圆角背景 + rounded corners
            if is_active:
                active_rect = Rect(4, iy + 2, self.width - 8, item_h - 4)
                context.draw_rectangle(active_rect, fill_color=active_bg, radius=item_radius)

            # hover：fill_tertiary 圆角背景
            if is_hovered and not is_active and not item.disabled:
                hover_rect = Rect(4, iy + 2, self.width - 8, item_h - 4)
                context.draw_rectangle(hover_rect, fill_color=hover_bg, radius=item_radius)

            # disabled：text_disabled
            if item.disabled:
                color_obj = theme_manager.current_theme.text_disabled
            elif is_active:
                color_obj = primary_color
            elif is_ancestor_active:
                color_obj = primary_color
            elif is_hovered:
                color_obj = primary_color  # antd: hover 文字 = colorPrimary
            else:
                color_obj = theme_manager.current_theme.text  # antd: 未选中 = colorText

            # 缩进：base-level-padding=20, level-padding=20
            indent: float = depth * 20 + 20
            if self._collapsed:
                indent = (self._collapsed_width - 16) / 2

            if is_active:
                use_font = active_font
            else:
                use_font = font

            if self._collapsed and item.icon:
                self._render_menu_icon(
                    context,
                    item.icon,
                    indent - 8,
                    iy + (item_h - theme_manager.current_theme.font_size_base) / 2,
                    16,
                    theme_manager.current_theme.font_size_base,
                    use_font,
                    color_obj,
                )
            elif self._collapsed:
                label_rect = Rect(
                    indent - 4,
                    iy + (item_h - theme_manager.current_theme.font_size_base) / 2,
                    8,
                    theme_manager.current_theme.font_size_base,
                )
                context.draw_text(item.label[0], label_rect, use_font, color_obj)
            else:
                label_x = indent
                if item.icon:
                    self._render_menu_icon(
                        context,
                        item.icon,
                        label_x,
                        iy + (item_h - theme_manager.current_theme.font_size_base) / 2,
                        theme_manager.current_theme.font_size_base + 4,
                        theme_manager.current_theme.font_size_base,
                        use_font,
                        color_obj,
                    )
                    label_x += theme_manager.current_theme.font_size_base + 8
                elif depth > 0:
                    label_x += theme_manager.current_theme.font_size_base + 8
                label_rect = Rect(
                    label_x,
                    iy + (item_h - theme_manager.current_theme.font_size_base) / 2,
                    self.width - label_x - 20,
                    theme_manager.current_theme.font_size_base,
                )
                context.draw_text(item.label, label_rect, use_font, color_obj)

                if item.children and self._mode == MenuMode.INLINE:
                    arrow_s = 12
                    arrow_x = self.width - 20
                    arrow_y = y_offset + (item_h - arrow_s) / 2
                    if item.expanded:
                        icon = Down(size=arrow_s, color=theme_manager.current_theme.text)
                    else:
                        icon = Right(size=arrow_s, color=theme_manager.current_theme.text)
                    icon.parent = self
                    icon.layout(BoxConstraints.tight(arrow_s, arrow_s))
                    icon.set_bounds_internal(arrow_x, arrow_y, arrow_s, arrow_s)
                    icon.update_absolute_position()
                    icon.paint(context)

            y_offset += item_h

    def hit_test(self, window_mouse_x: float, window_mouse_y: float) -> bool:
        abs_x, abs_y = self.get_absolute_position()
        return abs_x <= window_mouse_x < abs_x + self.width and abs_y <= window_mouse_y < abs_y + self.height
