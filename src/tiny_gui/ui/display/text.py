"""
Text 组件
"""

from typing import Any, Dict, List, Optional, Tuple, Union

from ...core import Color, Font, Rect
from ...core.events import EventType
from ...core.logger import logger
from ...core.text_utils import estimate_text_width, get_cluster_boundaries, snap_to_cluster_boundary
from ...platform.rendering import IGraphicsContext
from ...theme import theme_manager
from ..core import BoxConstraints, Component
from ..enums import ComponentSize, ComponentType

# 主题派生值的按主题实例缓存（§6 合规：每次访问仍读取 theme_manager.current_theme，
# 主题切换 → 新主题实例 → identity 检查失败 → 自动重建；仅消除同一主题下的重复构建）。
_theme_derived_cache: Dict[str, Any] = {"theme": None, "size_config": None, "color_map": None}


def _rebuild_theme_derived(theme: Any) -> None:
    _theme_derived_cache["theme"] = theme
    _theme_derived_cache["size_config"] = {
        ComponentSize.SMALL: {
            "font_size": theme.font_size_sm,
        },
        ComponentSize.DEFAULT: {
            "font_size": theme.font_size_base,
        },
        ComponentSize.LARGE: {
            "font_size": theme.font_size_lg,
        },
    }
    _theme_derived_cache["color_map"] = {
        ComponentType.DEFAULT: theme.default_color,
        ComponentType.PRIMARY: theme.primary,
        ComponentType.SUCCESS: theme.success,
        ComponentType.WARNING: theme.warning,
        ComponentType.ERROR: theme.error,
        ComponentType.INFO: theme.info,
    }


def _get_size_config() -> Dict[ComponentSize, Dict[str, int]]:
    theme = theme_manager.current_theme
    if _theme_derived_cache["theme"] is not theme:
        _rebuild_theme_derived(theme)
    return _theme_derived_cache["size_config"]  # type: ignore[no-any-return]


def _get_color_map() -> Dict[ComponentType, Color]:
    theme = theme_manager.current_theme
    if _theme_derived_cache["theme"] is not theme:
        _rebuild_theme_derived(theme)
    return _theme_derived_cache["color_map"]  # type: ignore[no-any-return]


class Text(Component):
    """文本组件 - 支持选择复制"""

    # 私有字段类型声明：property 在 __init__ 之前引用这些字段，需类级注解供 mypy 推断
    _text: str
    _type: ComponentType
    _size: ComponentSize
    _measured_size: Optional[Tuple[float, float]]
    _lines: List[str]
    _line_prefix_sums: List[int]
    _line_heights: List[float]
    _selection_rects: Optional[List[Tuple[float, float, float, float]]]
    _bold: bool
    _max_width: Optional[int]
    _wrap: bool
    _ellipsis: bool
    _is_truncated: bool
    _color: Optional[Color]
    _font_size: Optional[int]
    _selectable: bool

    @property
    def _SIZE_CONFIG(self) -> Dict[ComponentSize, Dict[str, int]]:
        """size 三档 → 主题 token 映射（按主题实例缓存，主题切换自动重建）。

        每次访问读取 theme_manager.current_theme（动态）；仅在同一主题实例下复用结果，
        避免 render/layout 热路径上重复构建映射（§6：禁止导入时冻结）。
        """
        return _get_size_config()

    @property
    def size(self) -> ComponentSize:
        return self._size

    @size.setter
    def size(self, value: Union[ComponentSize, str]):
        converted = self.convert_enum(value, ComponentSize)
        if self._size == converted:
            return
        self._size = converted
        self._measured_size = None
        self._lines = []
        self._line_prefix_sums = [0]
        self.request_layout()

    @property
    def text(self):
        return self._text

    @text.setter
    def text(self, value):
        if self._text == value:
            return
        self._text = value
        # ✅ 清除测量缓存和分行缓存，确保下次重新测量
        self._measured_size = None
        self._lines = []
        self._line_prefix_sums = [0]
        self.request_layout()  # ← 已包含 request_repaint()

    @property
    def type(self):
        return self._type

    @type.setter
    def type(self, value):
        converted = self.convert_enum(value, ComponentType)
        if self._type == converted:
            return
        self._type = converted
        self.request_repaint()

    @property
    def font_size(self):
        return self._font_size

    @font_size.setter
    def font_size(self, value):
        if self._font_size == value:
            return
        self._font_size = value
        self._measured_size = None
        self._lines = []
        self._line_prefix_sums = [0]
        self.request_layout()

    @property
    def effective_font_size(self) -> int:
        """最终生效的字体大小（用户值优先于 size 档位默认值）。"""
        if self._font_size is not None:
            return int(self._font_size)
        return self._SIZE_CONFIG[self._size]["font_size"]

    @property
    def bold(self):
        return self._bold

    @bold.setter
    def bold(self, value):
        if self._bold == value:
            return
        self._bold = value
        self.request_repaint()  # ← 只重绘，不需要重新布局

    @property
    def max_width(self):
        return self._max_width

    @max_width.setter
    def max_width(self, value):
        if self._max_width == value:
            return
        self._max_width = value
        self.request_layout()  # ← 已包含 request_repaint()

    @property
    def wrap(self):
        return self._wrap

    @wrap.setter
    def wrap(self, value):
        if self._wrap == value:
            return
        self._wrap = value
        self.request_layout()  # ← 已包含 request_repaint()

    @property
    def ellipsis(self) -> bool:
        """单行省略号模式（CSS text-overflow: ellipsis）。

        True 且约束宽度有限时，超出宽度的行在布局阶段截断并追加 "…"
        （逐行处理，wrap=True 时不生效）。
        """
        return self._ellipsis

    @ellipsis.setter
    def ellipsis(self, value: bool):
        if self._ellipsis == value:
            return
        self._ellipsis = value
        self._measured_size = None
        self._lines = []
        self._line_prefix_sums = [0]
        self.request_layout()

    @property
    def is_truncated(self) -> bool:
        """最近一次布局是否发生了省略号截断（供 tooltip 提示判断）。"""
        return self._is_truncated

    @property
    def selectable(self):
        return self._selectable

    @selectable.setter
    def selectable(self, value):
        if self._selectable != value:
            self._selectable = value
            self.request_repaint()

    def _invalidate_selection_geometry(self):
        """选择变更：失效几何缓存并在条件允许时立即重建（render 只读缓存）"""
        self._selection_rects = None
        if getattr(self, "_lines", None) and getattr(self, "_selection_end", None) is not None:
            self._ensure_selection_rects()

    @property
    def selection_start(self) -> int:
        return self._selection_start

    @selection_start.setter
    def selection_start(self, value: int):
        self._selection_start = value
        self._invalidate_selection_geometry()

    @property
    def selection_end(self) -> int:
        return self._selection_end

    @selection_end.setter
    def selection_end(self, value: int):
        self._selection_end = value
        self._invalidate_selection_geometry()

    @property
    def color(self) -> Optional[Color]:
        return self._color

    @color.setter
    def color(self, value: Optional[Color]):
        if self._color == value:
            return
        self._color = value
        self.request_repaint()

    @property
    def effective_color(self) -> Color:
        """获取实际生效的颜色：自定义颜色优先，否则根据 type 从主题获取。

        DEFAULT 对齐 EP el-text 默认色（text-color-regular）。
        颜色映射按主题实例缓存（见 `_get_color_map`），热路径零重复构建。
        """
        if self._color is not None:
            return self._color
        return _get_color_map().get(self.type, theme_manager.current_theme.default_color)

    def __init__(
        self,
        text: str = "",
        type: Union[ComponentType, str] = ComponentType.DEFAULT,
        size: Union[ComponentSize, str] = ComponentSize.DEFAULT,
        font_size: Optional[int] = None,
        bold: bool = False,
        max_width: Optional[int] = None,
        wrap: bool = False,
        ellipsis: bool = False,
        selectable: bool = True,
        color: Optional[Color] = None,
        key=None,
    ):
        """
        Args:
            text: 文本内容
            type: 文本类型，可选值为 ComponentType 枚举或字符串（default/primary/success/warning/error/info）
            size: 组件尺寸（ComponentSize 或字符串 small/default/large），决定默认字号
            font_size: 字体大小（None 使用 size 档位默认值）
            bold: 是否加粗
            max_width: 最大宽度（None 表示不限制）
            wrap: 是否自动换行
            ellipsis: 是否单行省略号截断（约束宽度有限时超出部分显示 "…"，wrap=True 时不生效）
            selectable: 是否可选择复制
            color: 自定义文本颜色（None 表示根据 type 从主题获取）
            key: 组件标识
        """
        # 各 setter 有相等性守卫（守卫会先读字段），必须前置初始化
        self._selectable = True
        self._color = None
        self._text = ""
        self._type = ComponentType.DEFAULT
        self._size = ComponentSize.DEFAULT
        self._font_size = None
        self._bold = False
        self._max_width = None
        self._wrap = False
        self._ellipsis = False

        super().__init__(key=key)

        # 纯内部状态（无 property）
        self._measured_size = None
        self._lines = []
        self._line_prefix_sums = [0]
        self._line_heights = []  # 布局阶段缓存的行高（render 只读缓存）
        self._selection_rects = None  # 选择高亮矩形缓存（选择/布局变更时失效）
        self._is_truncated = False

        # property 参数走 setter
        self.selectable = selectable
        self.color = color
        self.text = text
        self.type = type
        self.size = self.convert_enum(size, ComponentSize)
        self.font_size = font_size
        self.bold = bold
        self.max_width = max_width
        self.wrap = wrap
        self.ellipsis = ellipsis

        # 选择相关
        self.selection_start = -1
        self.selection_end = -1
        self._is_dragging = False
        self._drag_start_pos = 0

        # ✅ 双击/三击由框架合成事件处理，不再需要自行计时

        # 注册鼠标事件
        if self.selectable:
            self.on(EventType.MOUSE_DOWN, lambda e: self._handle_mouse_down(e))
            self.on(EventType.MOUSE_MOVE, lambda e: self._handle_mouse_move(e))
            self.on(EventType.MOUSE_UP, lambda e: self._handle_mouse_up(e))
            self.on(EventType.MOUSE_DOUBLE_CLICK, lambda e: self._handle_double_click(e))
            self.on(EventType.MOUSE_TRIPLE_CLICK, lambda e: self._handle_triple_click(e))
            # ✅ 注册键盘事件，支持 Ctrl+C 复制
            self.on(EventType.KEY_DOWN, lambda e: self._handle_key_down(e))
            self.on(EventType.FOCUS_IN, lambda e: self._on_focus_internal())
            self.on(EventType.FOCUS_OUT, lambda e: self._on_blur_internal())

        # 注册到焦点管理器
        window = self.get_root_window()
        if window:
            window.focus_manager.register(self)

    def layout(self, constraints: BoxConstraints) -> Tuple[float, float]:
        """
        Text 布局方法

        Flutter 风格：根据约束和文本内容计算尺寸。
        使用精确测量（通过渲染器的离屏 Graphics）。
        """
        # 布局缓存：如果约束和文本都没变，直接返回缓存结果
        cache_key = (
            self._text,
            self.effective_font_size,
            self._bold,
            self._wrap,
            self._ellipsis,
            self._max_width,
            constraints.min_width,
            constraints.max_width,
            constraints.min_height,
            constraints.max_height,
        )
        if self._measured_size is not None and getattr(self, "_layout_cache_key", None) == cache_key:
            self.width, self.height = self._measured_size
            return self._measured_size

        self._is_truncated = False
        text_str = str(self.text)
        padding_x = 0
        padding_y = 0

        # 使用 measure_context 进行精确测量（组件层无需访问窗口句柄）
        with self.measure_context() as renderer:
            if renderer:
                try:
                    # 计算最大可用宽度（考虑 padding）
                    max_content_width = (
                        constraints.max_width - padding_x * 2 if constraints.max_width != float("inf") else float("inf")
                    )

                    # 如果需要换行且有宽度限制，进行分行处理
                    if self.wrap and max_content_width != float("inf"):
                        # 使用渲染器的 measure_text 进行分行
                        self._lines = self._wrap_text_with_renderer(renderer, text_str, max_content_width)
                        self._update_line_prefix_sums()

                        # 测量每一行：宽度取最大值，高度逐行缓存（render 只读缓存）
                        font = self._get_font()
                        max_line_width = 0.0
                        line_heights: List[float] = []
                        for line in self._lines:
                            if line:
                                line_width, line_height = renderer.measure_text(line, font)
                                max_line_width = max(max_line_width, float(line_width))
                                line_heights.append(float(line_height))
                            else:
                                line_heights.append(float(self.effective_font_size + 8))

                        measured_width = max_line_width + padding_x * 2
                        measured_height = sum(line_heights) + padding_y * 2
                    else:
                        self._lines = text_str.split("\n")
                        if self.ellipsis and max_content_width != float("inf"):
                            font = self._get_font()
                            for i, line in enumerate(self._lines):
                                if not line:
                                    continue
                                truncated_line = self._truncate_line(renderer, line, max_content_width, font)
                                if truncated_line != line:
                                    self._lines[i] = truncated_line
                                    self._is_truncated = True
                        self._update_line_prefix_sums()
                        font = self._get_font()
                        max_line_width = 0.0
                        line_heights = []
                        for line in self._lines:
                            if line:
                                lw, lh = renderer.measure_text(line, font)
                                max_line_width = max(max_line_width, float(lw))
                                line_heights.append(float(lh))
                            else:
                                line_heights.append(float(self.effective_font_size + 8))
                        measured_width = max_line_width + padding_x * 2
                        measured_height = sum(line_heights) + padding_y * 2

                    self._line_heights = line_heights

                except Exception as e:
                    # 如果测量失败，使用估算值作为回退
                    logger.warning("Text 文本测量失败，回退到估算值: %s", e, exc_info=True)
                    measured_width, measured_height = self._get_estimated_size()
                    self._lines = text_str.split("\n")
                    self._update_line_prefix_sums()
                    self._line_heights = [float(self.effective_font_size + 8)] * len(self._lines)
            else:
                # 没有窗口或渲染器，使用估算值
                measured_width, measured_height = self._get_estimated_size()
                self._lines = text_str.split("\n")
                self._update_line_prefix_sums()
                self._line_heights = [float(self.effective_font_size + 8)] * len(self._lines)

        # 根据约束调整尺寸（layout 返回值必须落在父约束内）
        final_width, final_height = constraints.constrain(measured_width, measured_height)

        self.width = final_width
        self.height = final_height

        # 行内容变化：选择几何缓存失效；若已有选择，基于新行高重建（render 不测量）
        self._selection_rects = None
        if self.has_selection():
            self._ensure_selection_rects(renderer=None)

        # 缓存布局结果
        self._measured_size = (self.width, self.height)
        self._layout_cache_key = cache_key

        return (self.width, self.height)

    def _line_height_at(self, index: int) -> float:
        """获取指定行的缓存行高（缺省回退到估算行高）"""
        if 0 <= index < len(self._line_heights):
            return self._line_heights[index]
        return float(self.effective_font_size + 8)

    def _ensure_selection_rects(self, renderer=None) -> List[Tuple[float, float, float, float]]:
        """构建/读取选择高亮矩形缓存（x, y, width, height）

        几何在布局完成/选择变更后构建一次，render 只读取缓存、不再调用测量。
        """
        if self._selection_rects is not None:
            return self._selection_rects

        if not self._selectable or not self.has_selection() or not self._lines:
            self._selection_rects = []
            return self._selection_rects

        start = min(self.selection_start, self.selection_end)
        end = max(self.selection_start, self.selection_end)
        font = self._get_font()

        own_context = False
        if renderer is None:
            ctx = self.measure_context()
            renderer = ctx.__enter__()
            own_context = True

        rects: List[Tuple[float, float, float, float]] = []
        try:
            char_index = 0
            current_y = 0.0
            for line_idx, line in enumerate(self._lines):
                line_height = self._line_height_at(line_idx)
                line_start_idx = char_index
                line_end_idx = char_index + len(line)
                if line and start < line_end_idx and end > line_start_idx:
                    sel_start_in_line = max(0, start - line_start_idx)
                    sel_end_in_line = min(len(line), end - line_start_idx)
                    prefix_start = line[:sel_start_in_line]
                    prefix_end = line[:sel_end_in_line]
                    if renderer is not None:
                        sel_start_x = float(renderer.measure_text(prefix_start, font)[0]) if prefix_start else 0.0
                        sel_end_x = float(renderer.measure_text(prefix_end, font)[0]) if prefix_end else 0.0
                    else:
                        sel_start_x = estimate_text_width(prefix_start, self.effective_font_size) if prefix_start else 0.0
                        sel_end_x = estimate_text_width(prefix_end, self.effective_font_size) if prefix_end else 0.0
                    rects.append((sel_start_x, current_y, sel_end_x - sel_start_x, line_height))
                char_index = line_end_idx
                current_y += line_height
        finally:
            if own_context:
                ctx.__exit__(None, None, None)

        self._selection_rects = rects
        return rects

    def _get_estimated_size(self) -> Tuple[float, float]:
        """
        获取估算尺寸（当无法进行精确测量时使用）

        Returns:
            (width, height) 估算的尺寸
        """
        text_str = str(self.text)

        estimated_width = estimate_text_width(text_str, self.effective_font_size)
        width = max(self.effective_font_size, estimated_width)
        height = self.effective_font_size + 6

        return (float(width), float(height))

    def _get_font(self) -> Font:
        """获取 Font 对象"""
        return Font(size=self.effective_font_size, weight=700 if self.bold else 400)

    @staticmethod
    def _truncate_line(renderer, line: str, max_width: float, font: Font) -> str:
        """单行截断到最大宽度，超出追加 "…"（二分查找最长可容纳前缀）。

        参考 VirtualTable._truncate_to_width 的实现策略，使用二分查找
        将测量次数控制在 O(log N)。
        """
        if float(renderer.measure_text(line, font)[0]) <= max_width:
            return line

        ellipsis = "…"
        ellipsis_width = float(renderer.measure_text(ellipsis, font)[0])
        avail = max_width - ellipsis_width
        if avail <= 0:
            return ellipsis

        lo, hi = 0, len(line)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if float(renderer.measure_text(line[:mid], font)[0]) <= avail:
                lo = mid
            else:
                hi = mid - 1
        if lo == 0:
            return ellipsis
        return line[:lo] + ellipsis

    def _wrap_text_with_renderer(self, renderer, text_str: str, max_width: float) -> list:
        """
        使用渲染器的 measure_text 进行文本分行

        Args:
            renderer: 渲染器对象（需要有 measure_text 方法）
            text_str: 原始文本
            max_width: 最大宽度（逻辑像素）

        Returns:
            分行后的文本列表
        """
        if not self.wrap:
            return text_str.split("\n")

        font = self._get_font()
        all_lines = []

        # 首先按换行符分割成段落
        paragraphs = text_str.split("\n")

        for paragraph in paragraphs:
            # 对每个段落进行自动换行处理
            if not paragraph:
                # 空行（连续的\n）
                all_lines.append("")
                continue

            lines = []
            current_line = ""

            # 修复数字/字母被拆分的问题：按自然断点分割
            if " " in paragraph:
                # 有空格，按空格分割
                words = paragraph.split(" ")
            elif any("\u4e00" <= c <= "\u9fff" for c in paragraph):
                # 包含中文，按字符分割
                words = list(paragraph)
            else:
                # 纯英文/数字，保持完整不换行
                words = [paragraph]

            for word in words:
                # 测试当前行加上这个词的宽度
                test_line = current_line + (" " if current_line and " " in paragraph else "") + word
                test_width, _ = renderer.measure_text(test_line, font)

                if test_width <= max_width:
                    # 可以放入当前行
                    current_line = test_line
                else:
                    # 需要换行
                    if current_line:
                        lines.append(current_line)

                    # 如果单个词就超过最大宽度，强制按字符截断
                    word_width, _ = renderer.measure_text(word, font)
                    if word_width > max_width:
                        # 逐字符拆分，确保每行不超出 max_width
                        for ch in word:
                            ch_test_line = current_line + ch
                            ch_test_width, _ = renderer.measure_text(ch_test_line, font)
                            if ch_test_width <= max_width:
                                current_line = ch_test_line
                            else:
                                if current_line:
                                    lines.append(current_line)
                                current_line = ch
                    else:
                        current_line = word

            # 添加最后一行
            if current_line:
                lines.append(current_line)

            all_lines.extend(lines)

        return all_lines if all_lines else [text_str]

    def get_preferred_size(self) -> Tuple[float, float]:
        """
        获取 Text 的自然尺寸（估算值）

        这是一个快速估算方法，用于：
        1. 在精确测量之前提供合理的默认尺寸
        2. 当 layout() 中无法进行精确测量时的回退方案

        注意：
        - 这个方法返回的是估算值，不是精确测量
        - 如果 _measured_size 存在，优先返回缓存的精确测量值
        - layout() 中通过 renderer.measure_text() 进行精确测量
        """
        # 如果已经测量过，始终返回缓存值（保证稳定性）
        if self._measured_size:
            return self._measured_size

        text_str = str(self.text)

        estimated_width = estimate_text_width(text_str, self.effective_font_size)
        width = max(self.effective_font_size, estimated_width)
        height = self.effective_font_size + 6

        return (float(width), float(height))

    def _update_line_prefix_sums(self):
        prefix_sums = [0]
        for line in self._lines:
            prefix_sums.append(prefix_sums[-1] + len(line))
        self._line_prefix_sums = prefix_sums

    def _wrap_text(self, text_str: str, context: "IGraphicsContext", max_width: float) -> list:
        """
        将文本按最大宽度分行（支持手动换行符）

        Args:
            text_str: 原始文本
            context: 图形上下文
            max_width: 最大宽度（逻辑像素）

        Returns:
            分行后的文本列表
        """
        if not self.wrap or not hasattr(context, "measure_text"):
            return text_str.split("\n")

        font = Font(size=self.effective_font_size, weight=700 if self.bold else 400)
        all_lines = []

        # ✅ 首先按换行符分割成段落
        paragraphs = text_str.split("\n")

        for paragraph in paragraphs:
            # 对每个段落进行自动换行处理
            if not paragraph:
                # 空行（连续的\n）
                all_lines.append("")
                continue

            lines = []
            current_line = ""

            # ✅ 修复数字/字母被拆分的问题：按自然断点分割，而不是按单个字符
            # 策略：
            # 1. 如果有空格，按空格分割（英文单词）
            # 2. 如果没有空格，但包含中文，按字符分割（中文每个字符独立）
            # 3. 如果没有空格且不含中文，保持为完整字符串（数字、字母等）

            if " " in paragraph:
                # 有空格，按空格分割
                words = paragraph.split(" ")
            elif any("\u4e00" <= c <= "\u9fff" for c in paragraph):
                # 包含中文，按字符分割
                words = list(paragraph)
            else:
                # 纯英文/数字，保持完整不换行
                words = [paragraph]

            for word in words:
                # 测试当前行加上这个词的宽度
                test_line = current_line + (" " if current_line and " " in paragraph else "") + word
                test_width, _ = context.measure_text(test_line, font)

                if test_width <= max_width:
                    # 可以放入当前行
                    current_line = test_line
                else:
                    # 需要换行
                    if current_line:
                        lines.append(current_line)

                    # 如果单个词就超过最大宽度，强制截断
                    word_width, _ = context.measure_text(word, font)
                    if word_width > max_width and len(word) > 1:
                        # 逐字符分割长词
                        char_line = ""
                        for char in word:
                            test_char_line = char_line + char
                            char_width, _ = context.measure_text(test_char_line, font)
                            if char_width <= max_width:
                                char_line = test_char_line
                            else:
                                if char_line:
                                    lines.append(char_line)
                                char_line = char
                        current_line = char_line
                    else:
                        current_line = word

            # 添加段落的最后一行
            if current_line:
                lines.append(current_line)

            # 将当前段落的所有行添加到总列表中
            all_lines.extend(lines)

        return all_lines if all_lines else [text_str]

    def _get_text(self) -> str:
        """获取实际文本字符串"""
        return str(self.text)

    def has_selection(self) -> bool:
        """是否有选中文本"""
        if self.selection_start == -1 or self.selection_end == -1:
            return False
        # 确保选择范围有效
        text_len = len(self._get_text())
        return (
            self.selection_start >= 0
            and self.selection_end >= 0
            and self.selection_start <= text_len
            and self.selection_end <= text_len
        )

    def _get_cursor_pos_from_xy(self, x: float, y: float) -> int:
        """
        根据 x, y 坐标计算光标位置（支持多行，对齐到字形簇边界）

        Args:
            x: X坐标（相对于组件）
            y: Y坐标（相对于组件）

        Returns:
            光标位置（字符索引，对齐到簇边界）
        """
        text_str = self._get_text()

        # 如果没有文本，返回 0
        if not text_str or not self._lines:
            return 0

        padding_x = 0
        padding_y = 0

        with self.measure_context() as mctx:
            if mctx is None:
                # 降级方案：使用固定宽度估算
                char_width = 10
                line_height = self.effective_font_size + 8
                line_idx = max(0, min(len(self._lines) - 1, int((y - padding_y) / line_height)))
                click_offset = x - padding_x
                pos_in_line = max(0, min(len(self._lines[line_idx]), click_offset // char_width))

                # 计算全局字符索引
                global_pos = sum(len(line) for line in self._lines[:line_idx]) + pos_in_line
            else:
                root_window = self.get_root_window()
                if root_window is None:
                    return -1
                renderer = root_window.renderer

                # ✅ 使用渲染器的离屏测量方法，避免频繁创建和销毁上下文
                font = Font(size=self.effective_font_size, weight=700 if self.bold else 400)

                # 确定点击的是哪一行
                line_height = 0
                current_y = padding_y
                clicked_line_idx = 0

                # 如果鼠标在组件上方，选中文本开头
                if y < padding_y:
                    return 0

                for i, line in enumerate(self._lines):
                    if line:  # 非空行
                        _, h = renderer.measure_text(line, font)
                        line_height = h
                    else:  # 空行，使用默认行高
                        line_height = self.effective_font_size + 8

                    if current_y <= y < current_y + line_height:
                        clicked_line_idx = i
                        break
                    current_y += line_height
                else:
                    # 如果 y 超出所有行，使用最后一行
                    clicked_line_idx = len(self._lines) - 1

                # 在选中的行中确定字符位置
                clicked_line = self._lines[clicked_line_idx]
                click_offset = x - padding_x

                # 如果点击位置在文本开始之前
                if click_offset <= 0:
                    # 返回该行的第一个字符的全局索引
                    global_pos = self._line_prefix_sums[clicked_line_idx]
                else:
                    # ✅ 复用外层 measure_context，O(n) 替代 O(n²)
                    widths = mctx.measure_text_cumulative(clicked_line, font)
                    if not widths:
                        widths = [0.0] * (len(clicked_line) + 1)
                    global_pos = self._line_prefix_sums[clicked_line_idx + 1]
                    max_width_idx = len(widths) - 1
                    for i in range(len(clicked_line) + 1):
                        # 防御：测量实现返回簇级宽度（短于字符数）时钳制索引，避免越界
                        width = widths[i] if i < len(widths) else widths[max_width_idx]
                        if i + 1 < len(clicked_line):
                            next_width = widths[i + 1] if i + 1 < len(widths) else widths[max_width_idx]
                        else:
                            next_width = width + 10

                        char_mid = (width + next_width) / 2

                        if click_offset < width:
                            global_pos = self._line_prefix_sums[clicked_line_idx] + i
                            break

                        if click_offset <= next_width:
                            if click_offset < char_mid:
                                global_pos = self._line_prefix_sums[clicked_line_idx] + i
                            else:
                                global_pos = self._line_prefix_sums[clicked_line_idx] + i + 1
                            break

        # ✅ 将光标位置对齐到字形簇边界，避免落在 emoji 序列中间
        boundaries = get_cluster_boundaries(text_str)
        return snap_to_cluster_boundary(int(global_pos), boundaries)

    def _handle_mouse_down(self, event):
        if not self.selectable or not hasattr(event, "mouse") or not event.mouse:
            return

        if self.hit_test(event.mouse.x, event.mouse.y):
            try:
                rel_x, rel_y = event.local_x, event.local_y
                button = event.mouse.button if hasattr(event.mouse, "button") else "left"

                if button == "right":
                    if self.has_selection():
                        self._copy_to_clipboard()
                else:
                    new_pos = self._get_cursor_pos_from_xy(rel_x, rel_y)

                    self._is_dragging = True
                    self._drag_start_pos = new_pos
                    self.selection_start = new_pos
                    self.selection_end = new_pos
                    self.request_repaint()

                    self.request_focus()

                    window = self.get_root_window()
                    if window:
                        window.focus_manager.request_mouse_capture(self)

                    event.stop_propagation()
            except Exception as e:
                logger.error("Text._handle_mouse_down 处理异常: %s", e, exc_info=True)
        else:
            window = self.get_root_window()
            if window and window.focus_manager.get_mouse_capture() is self:
                window.focus_manager.release_mouse_capture(self)

    def _handle_mouse_move(self, event):
        """处理鼠标移动 - 拖拽选择（支持多行）"""
        if not self._is_dragging or not self.selectable:
            return

        if hasattr(event, "mouse") and event.mouse:
            # ✅ 始终将窗口坐标转换为相对于组件的坐标
            rel_x, rel_y = event.local_x, event.local_y

            # 计算当前光标位置（支持多行）
            current_pos = self._get_cursor_pos_from_xy(rel_x, rel_y)

            # 更新选择范围
            if current_pos != self._drag_start_pos:
                self.selection_start = min(self._drag_start_pos, current_pos)
                self.selection_end = max(self._drag_start_pos, current_pos)
            else:
                # 如果回到起点，清除选择
                self.selection_start = -1
                self.selection_end = -1

            self.request_repaint()

            # ✅ 停止事件传播，防止触发父容器的滚动
            event.stop_propagation()

    def _handle_mouse_up(self, event):
        """处理鼠标释放 - 结束选择"""
        was_dragging = self._is_dragging
        self._is_dragging = False

        if was_dragging:
            window = self.get_root_window()
            if window:
                window.focus_manager.release_mouse_capture(self)

        if was_dragging:
            event.stop_propagation()

    def _handle_double_click(self, event):
        """处理双击 - 选中单词"""
        if not self.hit_test(event.mouse.x, event.mouse.y):
            return
        mouse_data = event.get_data()
        if not mouse_data:
            return
        rel_x, rel_y = event.local_x, event.local_y
        new_pos = self._get_cursor_pos_from_xy(rel_x, rel_y)
        self._select_word_at(new_pos)
        self.request_focus()
        event.stop_propagation()

    def _handle_triple_click(self, event):
        """处理三击 - 全选"""
        if not self.hit_test(event.mouse.x, event.mouse.y):
            return
        self._select_all()
        self.request_focus()
        event.stop_propagation()

    def _handle_key_down(self, event):
        """
        处理键盘按下事件 - 支持 Ctrl+C 复制和 Ctrl+A 全选

        Args:
            event: 键盘事件 (KeyInputEvent)
        """
        if not self.selectable:
            return

        if not hasattr(event, "key") or not event.key:
            return

        key_data = event.key

        ctrl_pressed = key_data.ctrl
        key_name = key_data.key_name

        # Ctrl+A 全选
        if ctrl_pressed and key_name == "A":
            self._select_all()
            event.stop_propagation()
            return

        # Ctrl+C 复制（需要有选择）
        if ctrl_pressed and key_name == "C":
            if self.has_selection():
                # 执行复制
                self._copy_to_clipboard()
            # ✅ 停止事件传播，防止其他组件处理
            event.stop_propagation()

    def _on_focus_internal(self):
        # Text 获得焦点时不需要特殊处理，保持选择状态
        if self.on_focus:
            self.on_focus()

    def _on_blur_internal(self):
        """失去焦点时的内部状态处理 + 用户回调"""
        if self.has_selection():
            self.selection_start = -1
            self.selection_end = -1
            self.request_repaint()
        if self.on_blur:
            self.on_blur()

    def _copy_to_clipboard(self):
        """复制选中文本到剪贴板"""
        if not self.has_selection():
            return

        # 获取选中的文本
        text_str = self._get_text()
        start = min(self.selection_start, self.selection_end)
        end = max(self.selection_start, self.selection_end)
        selected_text = text_str[start:end]

        if selected_text:
            from ...platform import get_system

            result = get_system().clipboard.set_text(selected_text)
            if result:
                logger.info("Text 已复制到剪贴板: %r", selected_text)
            else:
                logger.warning("Text 复制到剪贴板失败")

    def _select_all(self):
        """全选文本"""
        text_str = self._get_text()
        text_len = len(text_str)
        if text_len > 0:
            self.selection_start = 0
            self.selection_end = text_len
            self.request_repaint()

    def _select_word_at(self, pos: int):
        """
        选中光标位置的单词或行

        Args:
            pos: 字符位置索引
        """
        text_str = self._get_text()
        if not text_str or pos < 0 or pos > len(text_str):
            return

        # ✅ 如果 _lines 还未初始化，先按换行符分割
        if not self._lines:
            self._lines = text_str.split("\n")

        # ✅ 多行文本：先确定点击的是哪一行
        # 计算 pos 所在的行
        char_index = 0
        clicked_line_idx = 0
        clicked_line_start = 0
        clicked_line_end = 0

        for line_idx, line in enumerate(self._lines):
            line_len = len(line) + 1  # +1 是因为有换行符
            if char_index <= pos < char_index + line_len:
                clicked_line_idx = line_idx
                clicked_line_start = char_index
                clicked_line_end = char_index + len(line)
                break
            char_index += line_len
        else:
            # 如果没有找到，说明pos在最后一行之后
            clicked_line_idx = len(self._lines) - 1
            clicked_line_start = char_index - len(self._lines[-1]) - 1
            clicked_line_end = char_index - 1

        # 在该行内查找单词边界
        line_text = self._lines[clicked_line_idx]
        pos_in_line = pos - clicked_line_start

        # 如果点击位置超出该行长度，选中整行
        if pos_in_line >= len(line_text):
            self.selection_start = clicked_line_start
            self.selection_end = clicked_line_end
            self.request_repaint()
            return

        # 向左查找单词边界（以空格、标点为分隔）
        start = pos_in_line
        while start > 0 and not line_text[start - 1].isspace() and line_text[start - 1] not in ".,;:!?()[]{}":
            start -= 1

        # 向右查找单词边界
        end = pos_in_line
        while end < len(line_text) and not line_text[end].isspace() and line_text[end] not in ".,;:!?()[]{}":
            end += 1

        # 设置选择范围（转换为全局索引，并对齐到簇边界）
        boundaries = get_cluster_boundaries(text_str)
        self.selection_start = snap_to_cluster_boundary(clicked_line_start + start, boundaries)
        self.selection_end = snap_to_cluster_boundary(clicked_line_start + end, boundaries)
        self.request_repaint()

    def render(self, context: IGraphicsContext):
        """渲染文本（支持选择高亮和多行）- 绘制参数由渲染层自动缩放"""
        # 获取文本值
        str(self.text)

        # ✅ effective_color 现在直接返回 Color 实例
        color_obj = self.effective_color

        # ✅ 直接使用逻辑像素，渲染层自动缩放
        font = Font(size=self.effective_font_size, weight=700 if self.bold else 400)

        # ✅ 仿照 Flutter：文本渲染不添加硬编码的 padding
        # padding 应该由外部容器（如 Container、SizedBox）控制
        padding_x = 0
        padding_y = 0

        # ✅ 绘制选择背景：几何来自布局/选择变更时构建的缓存（render 不测量）
        if self.has_selection() and self.selectable:
            sel_color = theme_manager.current_theme.primary_bg
            for sel_x, sel_y, sel_w, sel_h in self._ensure_selection_rects(renderer=None):
                context.draw_rectangle(Rect(padding_x + sel_x, sel_y, sel_w, sel_h), fill_color=sel_color)

        # ✅ 渲染多行文本 - 使用整行绘制保证字距调整；行高来自布局缓存
        current_y = float(padding_y)
        for line_idx, line in enumerate(self._lines):
            line_height = self._line_height_at(line_idx)
            if line:  # 非空行才绘制文本
                # 局部坐标：原点即组件左上角
                line_rect = Rect(padding_x, current_y, self.width - padding_x * 2, line_height)
                context.draw_text(line, line_rect, font, color_obj)

            current_y += line_height
