"""保护折损分析审定版的表格布局、正文图位和分母边界。"""
from pathlib import Path
import re
import unittest

TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "折损分析报告-模板.md"


class TemplateTests(unittest.TestCase):
    def setUp(self):
        self.text = TEMPLATE.read_text(encoding="utf-8")

    def test_section_tables(self):
        sections = re.split(r"^## ", self.text, flags=re.M)
        self.assertIn("> **结论", sections[0])
        self.assertEqual(len(re.findall(r"^#{2,4} ", self.text, re.M)), 53)
        widths = [[4], [9, 9], [4, 4, 4, 4, 4, 7], [9]*9, [4, 4, 7],
                  [6, 3, 6, 4, 8, 4, 4, 4, 4, 3, 8, 8, 4], [3], [3, 4, 6]]
        tables = [re.findall(r"^\|(?:---\|)+$", s, re.M) for s in sections[1:]]
        self.assertEqual([[r.count("|")-1 for r in rows] for rows in tables], widths)
        for table in re.findall(r"(?:^\|.*\|\n?)+", self.text, re.M):
            self.assertEqual(len({row.count("|") for row in table.splitlines()}), 1)
        self.assertIn("总折损率上升超过 2.00pp", sections[4])
        self.assertEqual(re.findall(r"^#### (P\d)", sections[7], re.M), ["P0", "P1", "P2"])

    def test_chart_positions_and_populations(self):
        parts = re.split(r"^### ", self.text, flags=re.M)
        figures = [(s.split()[0], name) for s in parts
                   for name in re.findall(r"^> 配图 `(.+?)\.svg`", s, re.M)]
        self.assertEqual(figures, [("1.2", "trend"), ("1.3", "heat"), ("3.2", "latency"),
                                   ("3.3", "chain"), ("6.4", "focus"), ("6.6", "contribution")])
        timing = next(s for s in parts if s.startswith("3.2 "))
        self.assertIn("全期已兑退款的累计分布", timing)
        self.assertIn("D1 主动兑后退款的互斥分档", timing)
        self.assertIn("|超过 24 小时|", timing)
