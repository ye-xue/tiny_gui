"""B4-4：每个 metrics schema key 的组件覆盖（``SeedTokens(components=...)``）生效。

逐个 schema / key 断言「覆盖值 → ``_table`` 解析结果」链路完整：保证 B0 新增的每个
key 都不会因为 schema 缺失 / 校验器拒绝 / 合并逻辑丢失而静默失效。

说明：
- 使用 ``_table(schema, alias)`` 直接验证覆盖合并层（与组件读取层解耦，组件级读取由
  ``test_theme_metrics_b2a/b/c``、``test_theme_tokens_b1*`` 等用例覆盖）；
- ``button`` schema 无公开组件别名（``Button`` 映射到 ``control``，其 icon/loading 键由
  ``button_metrics()`` 内部读取），无法通过 ``components`` 覆盖，单独跳过并注释；
- 多档 schema 取 MEDIUM 档断言（覆盖会合并到所有档）。
"""

import itertools

import pytest

from tiny_gui.theme import SeedTokens, Theme, theme_manager
from tiny_gui.ui._metrics import _SCHEMA_KEYS, COMPONENT_METRICS_SCHEMA, METRICS_SCHEMAS, _table
from tiny_gui.ui.enums import ComponentSize

_seq = itertools.count()
_SIZES = (ComponentSize.SMALL, ComponentSize.MEDIUM, ComponentSize.LARGE)

#: schema → 可用于 components 覆盖的组件别名（取第一个非通配别名）
_ALIASES: dict = {}
for _component, _schema in COMPONENT_METRICS_SCHEMA.items():
    _ALIASES.setdefault(_schema, _component)


@pytest.fixture
def restore_theme():
    original = theme_manager.current_theme.name
    try:
        yield
    finally:
        theme_manager.set_theme(original)


@pytest.mark.parametrize("schema", sorted(name for name in _SCHEMA_KEYS if name != "button"))
def test_every_schema_key_overridable(schema, restore_theme):
    alias = _ALIASES[schema]
    keys = _SCHEMA_KEYS[schema]
    values = {key: 1000 + index for index, key in enumerate(keys)}
    assert len(values) == len(keys)

    name = f"_b4_override_{next(_seq)}"
    theme_manager.register(Theme(SeedTokens(name=name, components={alias: values})))
    theme_manager.set_theme(name)

    table = _table(schema, alias)
    # 覆盖应合并到该 schema 构建出的所有档位
    metrics = table[ComponentSize.MEDIUM]
    for key, expected in values.items():
        assert metrics[key] == expected, f"{schema}.{key}"
        for size in table:
            if size in _SIZES:
                assert table[size][key] == expected, f"{schema}.{key}@{size.value}"


def test_component_alias_schema_parity():
    """每个内部 schema（除 button）都必须有公开组件别名，否则组件覆盖被校验器拒绝。"""
    missing = sorted(set(_SCHEMA_KEYS) - set(_ALIASES) - {"button"})
    assert not missing, missing
    for component, schema in COMPONENT_METRICS_SCHEMA.items():
        assert METRICS_SCHEMAS[component] is METRICS_SCHEMAS[schema]
