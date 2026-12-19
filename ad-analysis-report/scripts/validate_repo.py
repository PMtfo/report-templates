#!/usr/bin/env python3
"""投放分析报告仓库结构/敏感信息自检（只读）。"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = [
    "AGENTS.md",
    "START_HERE.md",
    "scripts/start.py",
    "scripts/summary.py",
    "examples/sample.csv",
    "tests/test_start.py",
    "scripts/check_links.py",
    "README.md",
    "CHANGELOG.md",
    "ssot/01-投放分析-SSOT.md",
    "ssot/02-投放方法论-SSOT.md",
    "ssot/03-取数入口-SSOT.md",
    "templates/投放分析报告-模板.md",
    "templates/折损分析报告-模板.md",
    "templates/收益分析报告-模板.md",
    "prompts/投放分析报告-提示词.md",
    "prompts/折损分析报告-提示词.md",
    "prompts/收益分析报告-提示词.md",
    "workflow/完整流程.md",
    "references/指标口径-公式表.md",
    "references/API-接口清单.md",
    "references/工具与数据源.md",
    "references/agentmd-引用清单.md",
]

# 不应出现在公开仓库的内容（敏感值 / 内部 token / 绝对家目录路径 / 真实账户 id）
SECRET_PATTERNS = {
    "abs_home_path": re.compile(r"/Users/[A-Za-z0-9_.-]+"),
    "real_advertiser_id": re.compile(r"\b17\d{14}\b"),
    "lark_doc_token": re.compile(r"\b(?:doxcn|doccn|WQFks|k81bk|jRDdw|FJv4d|LKxKd)[A-Za-z0-9]{4,}"),
    "api_key_like": re.compile(r"\b(?:sk|ghp|gho|xoxb|Bearer)[-_ ][A-Za-z0-9]{10,}"),
    "cookie_line": re.compile(r"(?i)\bsessionid\s*=\s*\S+"),
}

# 允许的示例占位符形态（如 <advertiser_id> / <金额>），不是真实值
PLACEHOLDER = re.compile(r"<[^<>\n]{1,30}>")


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    for rel in REQUIRED:
        if not (ROOT / rel).is_file():
            errors.append(f"缺失必需文件：{rel}")

    md_files = [p for p in ROOT.rglob("*.md") if not {".git", ".venv", "__pycache__"}.intersection(p.relative_to(ROOT).parts)]
    for path in sorted(md_files):
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            errors.append(f"空文件：{path.relative_to(ROOT)}")
            continue
        for kind, pat in SECRET_PATTERNS.items():
            if pat.search(text):
                errors.append(f"{path.relative_to(ROOT)} 命中敏感模式 {kind}")

    # 标题不得为空；一级标题应存在
    for rel in REQUIRED:
        if rel.endswith(".md") and (ROOT / rel).is_file():
            head = "\n".join((ROOT / rel).read_text(encoding="utf-8").splitlines()[:5])
            if not head.lstrip().startswith("#"):
                warnings.append(f"缺少一级标题：{rel}")

    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"FAIL: {e}")
    if errors:
        print(f"\n结果：FAIL（{len(errors)} 项）")
        return 1
    print(f"结果：PASS（必需文件 {len(REQUIRED)}，Markdown {len(md_files)}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
