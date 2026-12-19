#!/usr/bin/env python3
"""检查 Markdown 相对链接是否可达（只读）。"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def main() -> int:
    bad = []
    checked = 0
    for path in sorted(ROOT.rglob("*.md")):
        if {".git", ".venv", "__pycache__"}.intersection(path.relative_to(ROOT).parts):
            continue
        text = path.read_text(encoding="utf-8")
        for m in LINK.finditer(text):
            raw = m.group(1)
            if re.fullmatch(r"<[^<>]+>", raw):  # 占位符链接
                continue
            target = raw.strip("<>")
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            target = target.split("#")[0]
            if not target:
                continue
            checked += 1
            resolved = (path.parent / target).resolve()
            if not resolved.exists():
                bad.append(f"{path.relative_to(ROOT)} -> {target}")
    for b in bad:
        print(f"FAIL: 断链 {b}")
    if bad:
        print(f"\n结果：FAIL（{len(bad)}/{checked} 断链）")
        return 1
    print(f"结果：PASS（检查 {checked} 条相对链接）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
