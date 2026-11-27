"""AGENTS.md 文档门禁：字节上限、链接有效性、§引用与规则完整性。

背景：AGENTS.md 是 workspace 指令，超出预算（65,536B）会被截断；历史峰值 92.7KB，
尾部 30% 规则对模型不可见。本测试锁定「完整可见 + 规则不丢失」两个不变量。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "AGENTS.md"
CHECKLIST = ROOT / "docs" / "CHECKLIST_component.md"
BUDGET = 65536
AGENTS_LIMIT = 46000  # 距 workspace 预算留 ~1.5KB；超限必须先把细节下沉 docs
CHECKLIST_LIMIT = 24000


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def _anchor_slug(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[^\w\u4e00-\u9fff \-]", "", s)
    return s.replace(" ", "-")


def _anchors(path: Path) -> set[str]:
    return {
        _anchor_slug(line.lstrip("#").strip())
        for line in _text(path).splitlines()
        if line.startswith("#")
    }


def _section_numbers(text: str) -> set[str]:
    numbers: set[str] = set()
    for line in text.splitlines():
        m = re.match(r"^#{2,4} (\d+)(?:\.(\d+))?[. ]", line)
        if m:
            numbers.add(m.group(1) + (f".{m.group(2)}" if m.group(2) else ""))
    return numbers


def test_agents_size_within_budget() -> None:
    raw = AGENTS.read_bytes()
    size = len(raw.replace(b"\r\n", b"\n"))
    # 硬不变量：注入预算是按原始字节计，超 BUDGET 会被截断
    assert len(raw) < BUDGET, (
        f"AGENTS.md 原始 {len(raw)}B 已达 workspace 预算 {BUDGET}B，注入时会被截断。"
        "（.gitattributes 已强制 LF；若出现 CRLF 请检查检出配置）"
    )
    assert size <= AGENTS_LIMIT, (
        f"AGENTS.md {size}B 超过 {AGENTS_LIMIT}B 门禁（workspace 预算 {BUDGET}B）。"
        "新增规则前先把实现细节移入 docs/GUIDE_*.md。"
    )
    assert size > 20000, f"AGENTS.md 仅 {size}B，疑似内容丢失"


def test_checklist_exists_and_bounded() -> None:
    text = _text(CHECKLIST)
    assert len(text.encode("utf-8")) <= CHECKLIST_LIMIT
    for keyword in ("开发规范检查清单", "常见陷阱速查", "新建组件交付协议", "历史事故回归清单"):
        assert keyword in text, f"CHECKLIST 缺少小节：{keyword}"
    # 43 项检查清单至少 30 行表格，防止被误删
    rows = [x for x in text.splitlines() if x.strip().startswith("|")]
    assert len(rows) >= 45, f"CHECKLIST 表格行仅 {len(rows)}，疑似清单被删减"


def test_all_links_and_anchors_resolve() -> None:
    text = _text(AGENTS)
    bad: list[str] = []
    for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", text):
        target = m.group(2).strip()
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        path_part, _, anchor = target.partition("#")
        if not path_part:
            continue
        resolved = (AGENTS.parent / path_part).resolve()
        if not resolved.exists():
            bad.append(f"missing file: {target}")
        elif anchor and anchor not in _anchors(resolved):
            bad.append(f"missing anchor: {target}")
    assert not bad, "AGENTS.md 存在断链：\n" + "\n".join(bad)


def test_section_numbering_and_new_rules_present() -> None:
    text = _text(AGENTS)
    numbers = _section_numbers(text)
    for i in range(1, 25):
        assert str(i) in numbers, f"缺少 §{i}（编号冻结，不得改号）"
    for sub in ("8.1", "8.3", "8.5", "8.7", "9.1", "9.2", "9.4", "13.1", "13.3", "13.4"):
        assert sub in numbers, f"缺少 §{sub}"
    must_have = {
        "容器目标阶段": "容器悬停 / 移出必须用目标阶段监听",
        "event.target 守卫": "event.target is not self",
        "视觉/命中矩形分离": "视觉矩形与命中矩形分离",
        "透明代理布局": "布局透明代理",
        "disabled 只禁交互": "只禁交互，不覆盖语义色",
        "尺寸先测内容": "尺寸先测内容",
        "构造期依赖": "构造期依赖",
        "paint_bounds": "paint_bounds()",
        "set_bounds_internal": "set_bounds_internal",
        "on_click Event": "接收原生 `Event`",
    }
    missing = [name for name, keyword in must_have.items() if keyword not in text]
    assert not missing, f"AGENTS.md 缺少关键规则：{missing}"


def test_cross_references_from_docs_resolve() -> None:
    """docs / benchmarks / README 中的 `AGENTS.md §N` 必须指向存在的编号。"""
    agents_numbers = _section_numbers(_text(AGENTS))
    ref_re = re.compile(r"AGENTS(?:\.md)?\s*§\s*(\d+(?:\.\d+)?)")
    broken: list[str] = []
    candidates = [ROOT / "README.md"]
    candidates += list((ROOT / "docs").rglob("*.md"))
    candidates += list((ROOT / "benchmarks").rglob("*.md"))
    for path in candidates:
        if not path.exists():
            continue
        for m in ref_re.finditer(_text(path)):
            if m.group(1) not in agents_numbers:
                rel = path.relative_to(ROOT).as_posix()
                broken.append(f"{rel}: §{m.group(1)}")
    assert not broken, "跨文档引用失效：\n" + "\n".join(broken)
