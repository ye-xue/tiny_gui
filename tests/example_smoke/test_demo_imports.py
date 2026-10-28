"""E9a 导入矩阵：E12 合并后的 82 个演示模块全部可导入。"""

import importlib
import pathlib

import pytest

from tests.example_smoke.demo_manifest import (
    CONSOLE_DEMOS,
    DEMO_MODULES,
    PLATFORM_DEMOS,
    WINDOW_DEMOS,
)


def test_manifest_covers_every_demo_file():
    """清单与 examples/ 下的 demo_*.py 一一对应：新增/删除演示必须同步清单"""
    root = pathlib.Path(__file__).resolve().parents[2]
    on_disk = sorted(
        ".".join(path.relative_to(root).with_suffix("").parts)
        for path in (root / "examples").rglob("demo_*.py")
    )
    assert sorted(DEMO_MODULES) == on_disk
    assert len(DEMO_MODULES) == 82
    assert len(WINDOW_DEMOS) == 76
    assert len(CONSOLE_DEMOS) == 2
    assert len(PLATFORM_DEMOS) == 4


def test_manifest_categories_are_disjoint():
    assert set(WINDOW_DEMOS).isdisjoint(CONSOLE_DEMOS)
    assert set(WINDOW_DEMOS).isdisjoint(PLATFORM_DEMOS)
    assert set(CONSOLE_DEMOS).isdisjoint(PLATFORM_DEMOS)


@pytest.mark.parametrize("module_name", DEMO_MODULES)
def test_demo_module_imports(module_name):
    module = importlib.import_module(module_name)
    assert module is not None
