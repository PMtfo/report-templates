"""在仓库外使用独立解释器运行，不依赖网络和业务权限。"""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = (ROOT / "examples/sample.csv").read_text(encoding="utf-8")

EXPECTED = ["13.00%", "17.00%", "-4.00 个百分点"]
LAST = "## 6.3 置信度说明"
COUNT = "54 项"
INVALID = [SAMPLE.replace("目标", "基准"), SAMPLE.replace("基准", "目标", 1),
           SAMPLE.replace("200,26", "0,0"), SAMPLE.replace("200,26", "200,201"),
           SAMPLE.replace("03-02", "01-05"), SAMPLE.replace("03-09", "03-10"),
           SAMPLE.replace("2026-03-02,基准,100,20\n", "")]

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

    def test_export_structure(self):
        keys = "开课期数,是否填地址,运单状态,是否激活,是否加老师微信,是否参课,是否完课,是否续报"
        header = keys + "," + ",".join("col" + str(i) for i in range(57))
        data = header + "\n" + ",".join(["x"] * 65)
        self.csv.write_text(data, encoding="utf-8-sig")
        self.assertIn("8/8", self.cli("--check-export", self.csv))
        for bad in [header, data.replace("是否激活", "是否激活历史"), data + ",x",
                    data.replace("col55", "col56"), data + "\n,"]:
            self.csv.write_text(bad, encoding="utf-8")
            self.cli("--check-export", self.csv, ok=False)
