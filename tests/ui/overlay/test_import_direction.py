"""导入方向契约（A8）：``ui/overlay`` 不得反向依赖 ``ui/feedback``。

``tiny_gui.ui`` 的包 ``__init__`` 会 eager 导入全部组件（含 feedback），
因此进程内无法用 ``sys.modules`` 证明 overlay 不触发 feedback。这里对
``ui/overlay`` 包内每个模块做静态 AST 检查：任何（相对/绝对）导入解析后
都不得指向 ``tiny_gui.ui.feedback``。
"""

import ast
from pathlib import Path

import pytest

import tiny_gui.ui
from tiny_gui.ui.overlay.component import OverlayComponent

PACKAGE = "tiny_gui.ui.overlay"
PACKAGE_PARTS = PACKAGE.split(".")
OVERLAY_DIR = Path(tiny_gui.ui.__file__).resolve().parent / "overlay"


def _resolve_imports(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            level = node.level or 0
            if level == 0:
                base = []
            else:
                base = PACKAGE_PARTS[: len(PACKAGE_PARTS) - (level - 1)]
            parts = base + ([node.module] if node.module else [])
            yield ".".join(parts)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name


def test_overlay_package_does_not_import_feedback():
    offenders = {}
    for path in sorted(OVERLAY_DIR.glob("*.py")):
        bad = [
            module
            for module in _resolve_imports(path)
            if module == "tiny_gui.ui.feedback" or module.startswith("tiny_gui.ui.feedback.")
        ]
        if bad:
            offenders[path.name] = bad
    assert not offenders, f"ui/overlay 不得导入 ui/feedback: {offenders}"


def test_overlay_component_public_paths_share_class():
    assert tiny_gui.ui.OverlayComponent is OverlayComponent
    assert tiny_gui.ui.overlay.OverlayComponent is OverlayComponent


def test_legacy_overlay_base_import_fails():
    with pytest.raises(ImportError):
        import tiny_gui.ui.feedback._overlay_base  # noqa: F401
