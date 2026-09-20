"""Tier 1 无头基准场景。

每个场景 = 组件树构建（``build``） + 每帧驱动（``mutate``） + 可选自检（``verify``）。

场景只依赖运行器的两个能力：``pump_frame``（驱动单帧）与 ``dispatch_mouse``
（注入鼠标事件）。因此除冷启动场景外，均可被 e2e 脚本通过适配器复用。
"""

from typing import Any, Callable, Dict, List, Optional

from tiny_gui.core.events import EventType
from tiny_gui.ui import (
    AnimatedProps,
    Button,
    Column,
    Container,
    GridView,
    ListView,
    Opacity,
    Row,
    TableColumn,
    Text,
    VirtualTable,
)
from tiny_gui.ui.core import Component


class Scenario:
    """基准场景基类。"""

    name: str = "scenario"
    description: str = ""
    #: 默认测量帧数与预热帧数（可被 CLI 覆盖）
    default_frames: int = 200
    default_warmup: int = 20
    #: 是否参与插桩计数 pass（冷启动场景在插桩 pass 中无法复现冷状态，故关闭）
    track_counts: bool = True

    def __init__(self) -> None:
        self._runner: Any = None

    def bind(self, runner: Any) -> None:
        """绑定运行器（需提供 ``dispatch_mouse`` / ``window``）。"""
        self._runner = runner

    def build(self) -> Component:
        """构建组件树（每次运行新建，避免跨场景污染）。"""
        raise NotImplementedError

    def mutate(self, frame: int) -> None:
        """每帧在 ``pump_frame`` 之前调用（默认无操作）。"""

    def verify(self) -> Optional[str]:
        """场景自检，返回人类可读说明（None 表示无自检）。"""
        return None

    # ---- 事件注入辅助 ----

    def _wheel_scroll(self, wheel_delta: int = -120) -> None:
        """在窗口中心注入滚轮事件（滚动场景通用）。"""
        window = self._runner.window
        x = int(window.width) // 2
        y = int(window.height) // 2
        self._runner.dispatch_mouse(EventType.MOUSE_WHEEL, x, y, wheel_delta=wheel_delta)


class FlatTreeScenario(Scenario):
    """S1：平坦宽树 —— N 个 Text 的 Column（线性组件成本）。"""

    def __init__(self, count: int):
        super().__init__()
        self.count = count
        self.name = f"S1_flat_{count}"
        self.description = f"平坦组件树：{count} 个 Text 的 Column"

    def build(self) -> Component:
        return Column(children=[Text(text=f"row {i}: 平坦组件树基准文本") for i in range(self.count)])


class DeepNestScenario(Scenario):
    """S2：深嵌套 —— depth 层 Container 包裹单个叶子（递归深度成本）。"""

    def __init__(self, depth: int = 20):
        super().__init__()
        self.depth = depth
        self.name = f"S2_deep_{depth}"
        self.description = f"深嵌套：{depth} 层 Container 包裹叶子"

    def build(self) -> Component:
        node: Component = Text(text="deep leaf")
        for _ in range(self.depth):
            node = Container(child=node, padding=2)
        return node


class LayoutChurnScenario(Scenario):
    """S3：布局抖动 —— 每帧改一个 Text 触发全树重布局。"""

    def __init__(self, count: int = 500):
        super().__init__()
        self.count = count
        self.name = f"S3_layout_churn_{count}"
        self.description = f"布局抖动：{count} 个 Text，每帧一个文本变化触发重布局"
        self._targets: List[Text] = []

    def build(self) -> Component:
        self._targets = [Text(text=f"row {i}") for i in range(self.count)]
        return Column(children=self._targets)

    def mutate(self, frame: int) -> None:
        self._targets[frame % len(self._targets)].text = f"churn {frame}"


class RepaintOnlyScenario(Scenario):
    """S4：纯重绘 —— 每帧改一个 Opacity 触发重绘（无布局）。"""

    def __init__(self, count: int = 500):
        super().__init__()
        self.count = count
        self.name = f"S4_repaint_only_{count}"
        self.description = f"纯重绘：{count} 个 Opacity，每帧一个透明度变化"
        self._targets: List[Opacity] = []

    def build(self) -> Component:
        self._targets = [
            Opacity(opacity=1.0, child=Container(width=24, height=16, child=Text(text=f"r{i}")))
            for i in range(self.count)
        ]
        return Column(children=self._targets)

    def mutate(self, frame: int) -> None:
        self._targets[frame % len(self._targets)].opacity = 0.5 if frame % 2 == 0 else 1.0


class ListScrollScenario(Scenario):
    """S5：列表滚动 —— 虚拟化（item_extent）与非虚拟化对照。"""

    def __init__(self, count: int = 10000, virtual: bool = True):
        super().__init__()
        self.count = count
        self.virtual = virtual
        suffix = "virtual" if virtual else "plain"
        self.name = f"S5_list_{count}_{suffix}"
        self.description = f"列表滚动：{count} 项，{'虚拟化' if virtual else '全量布局'}"
        self._list_view: Optional[ListView] = None

    def build(self) -> Component:
        items = [Text(text=f"item {i}: 列表滚动基准") for i in range(self.count)]
        self._list_view = ListView(children=items, item_extent=32 if self.virtual else None)
        return self._list_view

    def mutate(self, frame: int) -> None:
        self._wheel_scroll()

    def verify(self) -> Optional[str]:
        offset = self._list_view.scroll_offset if self._list_view else 0.0
        return f"scroll_offset={offset:.1f}（应 > 0，确认滚轮事件生效）"


class GridScrollScenario(Scenario):
    """S6：网格滚动 —— 虚拟化网格滚动成本。"""

    def __init__(self, count: int = 10000, virtual: bool = True):
        super().__init__()
        self.count = count
        self.virtual = virtual
        suffix = "virtual" if virtual else "plain"
        self.name = f"S6_grid_{count}_{suffix}"
        self.description = f"网格滚动：{count} 格，{'虚拟化' if virtual else '全量布局'}"
        self._grid: Optional[GridView] = None

    def build(self) -> Component:
        cells = [Container(width=120, height=60, child=Text(text=f"cell {i}")) for i in range(self.count)]
        self._grid = GridView(children=cells, columns=4, item_extent=80 if self.virtual else None)
        return self._grid

    def mutate(self, frame: int) -> None:
        self._wheel_scroll()

    def verify(self) -> Optional[str]:
        offset = self._grid.scroll_offset if self._grid else 0.0
        return f"scroll_offset={offset:.1f}（应 > 0，确认滚轮事件生效）"


class VirtualTableScenario(Scenario):
    """S7：虚拟表格 —— 10 万行按需构建（row_builder 懒加载）。"""

    def __init__(self, rows: int = 100000):
        super().__init__()
        self.rows = rows
        self.name = f"S7_virtual_table_{rows}"
        self.description = f"虚拟表格：{rows} 行，滚动浏览"
        self._table: Optional[VirtualTable] = None

    def build(self) -> Component:
        columns = [
            TableColumn(key="id", title="ID", width=80),
            TableColumn(key="name", title="名称", width=200),
            TableColumn(key="value", title="值", width=120),
        ]
        self._table = VirtualTable(
            columns=columns,
            row_count=self.rows,
            row_builder=lambda i: {"id": i, "name": f"记录 {i}", "value": i * 2},
        )
        return self._table

    def mutate(self, frame: int) -> None:
        self._wheel_scroll()

    def verify(self) -> Optional[str]:
        offset = getattr(self._table, "scroll_offset", 0.0) if self._table else 0.0
        return f"scroll_offset={offset:.1f}（应 > 0，确认滚轮事件生效）"


class AnimationScenario(Scenario):
    """S8：并发动画 —— K 个 AnimatedProps 循环呼吸（帧循环 + 属性写入成本）。"""

    def __init__(self, count: int = 100):
        super().__init__()
        self.count = count
        self.name = f"S8_anim_{count}"
        self.description = f"并发动画：{count} 个 AnimatedProps 无限往返"
        self._anims: List[AnimatedProps] = []

    def build(self) -> Component:
        self._anims = [
            AnimatedProps(
                opacity=0.2,
                duration=1.0,
                repeat=0,
                auto_reverse=True,
                child=Opacity(opacity=1.0, child=Container(width=24, height=16, child=Text(text=str(i)))),
            )
            for i in range(self.count)
        ]
        return Column(children=self._anims)

    def verify(self) -> Optional[str]:
        active = sum(1 for a in self._anims if a.is_animating)
        return f"active_animations={active}/{self.count}（应全部活跃）"


class EventDispatchScenario(Scenario):
    """S9：事件分发 —— 深树中的鼠标移动/点击（三阶段分发 + 命中测试成本）。"""

    def __init__(self, depth: int = 10, leaves: int = 20):
        super().__init__()
        self.depth = depth
        self.leaves = leaves
        self.name = "S9_event_deep"
        self.description = f"事件分发：{depth} 层嵌套 + {leaves} 个按钮，逐帧注入鼠标事件"

    def build(self) -> Component:
        node: Component = Row(children=[Button(text=f"b{i}") for i in range(self.leaves)])
        for _ in range(self.depth):
            node = Container(child=node, padding=4)
        return node

    def mutate(self, frame: int) -> None:
        x = 60 + (frame * 7) % 400
        y = 30 + (frame * 11) % 200
        self._runner.dispatch_mouse(EventType.MOUSE_MOVE, x, y)
        if frame % 5 == 0:
            self._runner.dispatch_mouse(EventType.MOUSE_DOWN, x, y)
            self._runner.dispatch_mouse(EventType.MOUSE_UP, x, y)


class TextMeasureScenario(Scenario):
    """S10：文本测量冷启动 —— 首次布局需要测量 500 段不同文本。

    冷启动只发生在第一帧，插桩 pass 无法复现，故关闭计数采集。
    """

    track_counts = False

    def __init__(self, count: int = 500):
        super().__init__()
        self.count = count
        self.name = f"S10_text_cold_{count}"
        self.description = f"文本测量冷启动：{count} 段不同文本首次布局"
        self.default_warmup = 0
        self.default_frames = 30

    def build(self) -> Component:
        return Column(children=[Text(text=f"文本测量样本 {i} — ABCdef {i * 7} 中文混排") for i in range(self.count)])


# ==================== 注册表 ====================


def _registry() -> Dict[str, Callable[[], Scenario]]:
    return {
        "S1_flat_100": lambda: FlatTreeScenario(100),
        "S1_flat_500": lambda: FlatTreeScenario(500),
        "S1_flat_1000": lambda: FlatTreeScenario(1000),
        "S2_deep_20": lambda: DeepNestScenario(20),
        "S3_layout_churn_500": lambda: LayoutChurnScenario(500),
        "S4_repaint_only_500": lambda: RepaintOnlyScenario(500),
        "S5_list_1k_plain": lambda: ListScrollScenario(1000, virtual=False),
        "S5_list_10k_virtual": lambda: ListScrollScenario(10000, virtual=True),
        "S6_grid_10k_virtual": lambda: GridScrollScenario(10000, virtual=True),
        "S7_virtual_table_100k": lambda: VirtualTableScenario(100000),
        "S8_anim_10": lambda: AnimationScenario(10),
        "S8_anim_100": lambda: AnimationScenario(100),
        "S9_event_deep": lambda: EventDispatchScenario(),
        "S10_text_cold_500": lambda: TextMeasureScenario(500),
    }


SCENARIO_FACTORIES: Dict[str, Callable[[], Scenario]] = _registry()


def list_scenario_names() -> List[str]:
    return list(SCENARIO_FACTORIES.keys())


def create_scenario(name: str) -> Scenario:
    if name not in SCENARIO_FACTORIES:
        raise KeyError(f"未知场景 '{name}'；可用场景：{', '.join(list_scenario_names())}")
    return SCENARIO_FACTORIES[name]()
