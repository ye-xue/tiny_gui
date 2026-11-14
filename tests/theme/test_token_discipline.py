"""主题 token 消费纪律测试（T8）。

把「组件不得直接读 Map / 不得硬编码 spacing」变成可执行规则：

- 组件目录（``src/tiny_gui/ui``）不得出现 EP ramp 读取
  （``_light3/5/7/8/9``、``_dark2``、``getattr(theme, f"..._light")``）；
- 选中面不得使用 ``primary_light9``，统一 ``primary_bg``；
- T5–T7 已迁移组件（Button / Tag / Alert）不得硬编码非零 padding/spacing。

允许模块：``_semantic_colors.py`` / ``_component_tokens.py`` / ``_metrics.py``
是 Map → Component 的唯一解析层。
"""

import re
from pathlib import Path

_UI_ROOT = Path(__file__).resolve().parents[2] / "src" / "tiny_gui" / "ui"
_EXCLUDED = {"_semantic_colors.py", "_component_tokens.py", "_metrics.py"}

_RAMP_PATTERNS = (
    re.compile(r"_light[35789]\b"),
    re.compile(r"_dark2\b"),
    re.compile(r"getattr\(\s*[^,]+,\s*f[\"'][^\"']*_light"),
)

_SELECTION_FILES = (
    "form/select.py",
    "navigation/menu.py",
    "form/_time_panel.py",
    "display/tree.py",
    "form/transfer.py",
    "display/virtual_table/render/render_mixin.py",
)

_MIGRATED_COMPONENTS = (
    "display/button.py",
    "display/tag.py",
    "feedback/alert.py",
)

_HARDCODED_SPACING = re.compile(r"\b(?:padding|spacing)\s*=\s*[1-9]\d*")


def _component_sources():
    for path in sorted(_UI_ROOT.rglob("*.py")):
        if path.name in _EXCLUDED:
            continue
        yield path


def _code_lines(path: Path):
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if line.lstrip().startswith("#"):
            continue
        yield lineno, line


def test_no_ep_ramp_reads_in_components():
    violations = []
    for path in _component_sources():
        for lineno, line in _code_lines(path):
            for pattern in _RAMP_PATTERNS:
                if pattern.search(line):
                    violations.append(f"{path.relative_to(_UI_ROOT)}:{lineno}: {line.strip()}")
    assert not violations, "组件不得直接读取 EP ramp / Map token:\n" + "\n".join(violations)


def test_selection_surface_uses_primary_bg():
    violations = []
    for path in _component_sources():
        for lineno, line in _code_lines(path):
            if "primary_light9" in line:
                violations.append(f"{path.relative_to(_UI_ROOT)}:{lineno}: {line.strip()}")
    assert not violations, "选中面必须使用 primary_bg:\n" + "\n".join(violations)


def test_selection_surface_consumers_use_surface_resolver():
    for relative in _SELECTION_FILES:
        source = (_UI_ROOT / relative).read_text(encoding="utf-8")
        assert "surface_colors" in source, f"{relative} 应通过 surface_colors 消费选中面"


def test_migrated_components_have_no_hardcoded_spacing():
    violations = []
    for relative in _MIGRATED_COMPONENTS:
        path = _UI_ROOT / relative
        for lineno, line in _code_lines(path):
            if _HARDCODED_SPACING.search(line):
                violations.append(f"{relative}:{lineno}: {line.strip()}")
    assert not violations, "已迁移组件不得硬编码非零 padding/spacing:\n" + "\n".join(violations)
