"""E4：演示的 print 字面量必须能在 GBK 控制台（cp936）编码。

默认 Windows 控制台为 GBK；print emoji 会在窗口创建前抛 UnicodeEncodeError。
GUI Text 中的 emoji 由 DirectWrite 渲染，不受此约束（只扫描 print 调用）。
"""

import ast
from pathlib import Path

import pytest

EXAMPLES_DIR = Path(__file__).resolve().parents[2] / "examples"


def _demo_files():
    return sorted(EXAMPLES_DIR.rglob("*.py"))


def _print_string_literals(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Name) and func.id == "print"):
            continue
        for arg in [*node.args, *(kw.value for kw in node.keywords)]:
            for inner in ast.walk(arg):
                if isinstance(inner, ast.Constant) and isinstance(inner.value, str):
                    yield inner.value, inner.lineno


@pytest.mark.parametrize(
    "path",
    _demo_files(),
    ids=lambda p: str(p.relative_to(EXAMPLES_DIR)).replace("\\", "/"),
)
def test_print_literals_are_gbk_encodable(path):
    problems = []
    for text, lineno in _print_string_literals(path):
        try:
            text.encode("gbk")
        except UnicodeEncodeError as exc:
            problems.append(f"{path}:{lineno}: {text!r}（{exc.reason}）")
    assert not problems, "print 字面量无法在 GBK 控制台输出：\n" + "\n".join(problems)
