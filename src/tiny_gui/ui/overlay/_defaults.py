"""命名层的默认交互策略（唯一权威表，A10）

- ``LAYER_BARRIER_DEFAULTS``：层名 → 默认 barrier（命中在层边界停止）；
- ``LAYER_FOCUS_TRAP_DEFAULTS``：层名 → 是否默认焦点陷阱（Tab 不逃逸）。

``host.py``（惰性建层 / adopt）与 ``_records.py``（条目记录）都从这里取值，
不得各自维护副本。B6 层名收敛时只需改这一处（旧名由别名解析到规范名）。
"""

from typing import Dict

#: 层名 → 默认 barrier（True = 命中在层边界停止，不穿透到内容区）
LAYER_BARRIER_DEFAULTS: Dict[str, bool] = {
    "loading": True,
    "modal": True,
    "fullscreen": True,
    "notification": False,
    "message": False,
    "dropdown": False,
    "popover": False,
    "fixed": False,
    "sticky": False,
    "tooltip": False,
}

#: 层名 → 是否默认焦点陷阱（Tab 不逃逸）
LAYER_FOCUS_TRAP_DEFAULTS: Dict[str, bool] = {
    "modal": True,
    "fullscreen": True,
    "loading": True,
}
