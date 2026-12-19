import copy
from datetime import date, timedelta
import io
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import onboard
import analyze as a


def run(rows, cutoff=date(2099,2,10)):
    return a.analyze(rows, "演练", "demo", "C", ["A", "B"], cutoff)


class TencentTests(unittest.TestCase):
    def setUp(self):
        self.rows = list(onboard.demo_rows())

    def test_demo(self):
        onboard.doctor()
        result = run(self.rows)
        self.assertEqual(result["总体"]["差值"], "-5.00pp")
        self.assertEqual(result["总体"]["基准"]["续报率"], "20.00%")
        self.assertEqual(len(result["漏斗"]),14)
        svg = a.bridge(result)
        ElementTree.fromstring(svg)
        self.assertNotIn("<image",svg)

    def test_channel(self):
        self.assertEqual([a.channel(*v)for v in [("r","a"), ("r",""), ("",""), ("","a")]],
                         ["ADQ", "微信豆及小店直播", "自然流及小店商品", "仅账户异常"])

    def test_per_period(self):
        self.assertEqual([a.band(n)for n in (9,10,29,30)], ["<10", "10–29","10–29","≥30"])
        data = run(self.rows)
        self.assertEqual([r["实体期次"] for r in data["计划分档"]], [2,2,0,1,0,1])
        self.assertEqual([r["有效单"] for r in data["账户分档"]], [0,40,0,0,0,35])

    def test_filter(self):
        self.rows.append(dict(self.rows[0], keyfrom="demo-kefu"))
        self.rows.append(dict(self.rows[-1], 科目="其他",keyfrom="demo"))
        self.assertEqual(run(self.rows)["账本"]["A"]["原始行"],20)

    def test_duplicates(self):
        self.rows.append(dict(self.rows[0], 订单分层="B"))
        report = run(self.rows)
        self.assertEqual(report["账本"]["A"]["去除重复行"],1)
        self.assertEqual(report["总体"]["基准"]["有效单"],50)
        self.rows[-1]["是否激活"]="0"
        with self.assertRaises(ValueError):
            run(self.rows)

    def test_window(self):
        for r,delay in zip(self.rows,[13,14,-1]):
            r["续报日期"] = str(date.fromisoformat(r["开课日期"])+timedelta(days=delay))
        self.assertEqual(run(self.rows)["逐期"][0]["续报单"],4)
        with self.assertRaises(ValueError):
            run(self.rows,date(2099,1,27))

    def test_refunds_and_delays(self):
        self.rows[0]["订单状态"]="0"
        self.rows[1]["开课日期"]="2099-01-08"
        self.assertEqual(run(self.rows)["逐期"][0]["有效单"],18)

    def test_missing_and_precision(self):
        self.rows[0]["广告id"]=""
        self.assertEqual(run(self.rows)["账本"]["A"]["缺广告ID"],1)
        self.rows[0]["广告id"]="1.0E+23"
        with self.assertRaises(ValueError):
            run(self.rows)

    def test_no_sample(self):
        for row in self.rows:
            row["截止结课周体验课完成率"]="1"
        self.assertIsNone(a.bridge(run(self.rows)))
        with self.assertRaises(ValueError):
            run(self.rows[:10])

    def test_guard(self):
        with self.assertRaises(ValueError):
            a.save({}, a.ROOT/"generated")

if __name__=="__main__":
    unittest.main()
