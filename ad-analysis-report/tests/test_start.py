"""在仓库外使用独立解释器运行，不依赖网络和业务权限。"""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = (ROOT / "examples/sample.csv").read_text(encoding="utf-8")

EXPECTED = ["CPA 30.00 元", "ROI 1.33", "4.00%", "3.33%", "40.00"]
LAST = "# 七、缺口与下一步调研"
COUNT = "53 项"
INVALID = [SAMPLE.replace("480", "-1"), SAMPLE.replace("480", "NaN"),
           SAMPLE.replace("600", "0.5")]

class OnboardingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.csv = self.work / "汇总 表.csv"
        self.out = self.work / "检查 结果.md"

    def cli(self, *args, ok=True):
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(ROOT / "scripts/start.py"), *args],
            cwd=self.work, capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(proc.returncode == 0, ok, proc.stdout + proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout + proc.stderr

    def test_doctor(self):
        self.assertIn("正式环境未验证", self.cli("--doctor"))

    def test_demo_and_overwrite(self):
        self.cli("--demo", "--output", self.out)
        original = self.out.read_text(encoding="utf-8")
        self.assertIn("模拟演练", original)
        for expected in EXPECTED:
            self.assertIn(expected, original)
        self.assertIn("未覆盖", self.cli("--output", self.out, ok=False))
        self.assertEqual(self.out.read_text(encoding="utf-8"), original)

    def test_csv_bom(self):
        self.csv.write_text(SAMPLE, encoding="utf-8-sig")
        self.cli("--csv", self.csv, "--output", self.out)
        self.assertIn("本地汇总草稿", self.out.read_text(encoding="utf-8"))

    def test_invalid_csv(self):
        rows = SAMPLE.splitlines()
        bad = ["", rows[0], SAMPLE + rows[1], SAMPLE.replace("2026-03-02", "2026-02-31"),
               SAMPLE.replace("2026-03-02", "private-text"), SAMPLE.replace(",", ",,", 1),
               SAMPLE.replace("2026-03-02", ""), *INVALID]
        for i, data in enumerate(bad):
            with self.subTest(i=i):
                self.csv.write_text(data, encoding="utf-8")
                msg = self.cli("--csv", self.csv, "--output", self.out, ok=False)
                self.assertNotIn("private-text", msg)
                self.assertFalse(self.out.exists())

    def test_outline(self):
        self.cli("--outline", "--output", self.out)
        content = self.out.read_text(encoding="utf-8")
        self.assertIn(LAST, content)
        self.assertIn(COUNT, self.cli("--check-outline", self.out))
        self.out.write_text(content.replace(LAST, ""), encoding="utf-8")
        self.assertIn("不匹配", self.cli("--check-outline", self.out, ok=False))

    def test_zero_denominators(self):
        self.csv.write_text(SAMPLE.splitlines()[0] + "\n2026-03-02,0,0,0,0,0", encoding="utf-8")
        self.cli("--csv", self.csv, "--output", self.out)
        self.assertIn("不可计算", self.out.read_text(encoding="utf-8"))
