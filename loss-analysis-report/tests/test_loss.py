import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from xml.etree import ElementTree as ET

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/"scripts"))
from metrics import load, daily, decomposition, weekly, counted, rate
from charts import heat, trend

main=BASE/"examples"/"sample.csv"
aux=BASE/"examples"/"service.csv"
a,b=date(2025,1,1),date(2025,1,16)


class TestLoss(unittest.TestCase):
    def setUp(self):
        self.rows,self.stats=load(main,a,b,b,aux)
        self.series=list(daily(self.rows,a,b,b))
        self.weeks=weekly(self.rows,a,b,b)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work=Path(tmp.name)/"核对.csv"

    def test_join(self):
        self.assertEqual((len(self.rows),self.stats["已匹配"],self.stats["无辅助记录"]),(32,28,4))
        self.assertEqual(sum(r["delay"] is not None for r in self.rows),9)
        self.assertEqual(load(main,a,b,b)[0],self.rows)

    def test_no_false_zero(self):
        self.assertEqual(self.series[-1][-1][1:], [None]*10)
        self.assertEqual(rate(0,0),"—")
        self.assertEqual(self.series[0][-1][-1],1)
        self.assertIsNone(self.series[1][-1][-1])

    def test_pair(self):
        self.assertEqual([(len(w),counted(w,1)) for w in self.weeks], [(14,2),(14,4)])
        self.assertFalse(weekly(self.rows[2:],a,b,b))
        self.assertFalse(weekly(self.rows,a,b,date(2025,1,14)))

    def test_explain(self):
        for key in ("达人编号","版位","订单级别","兑换入口"):
            parts=decomposition(self.weeks,key)
            self.assertAlmostEqual(sum(float(r[-1]) for r in parts),100*2/14,delta=.02)
        self.weeks[0][0]["raw"]["版位"]="只首周"
        row=next(r for r in decomposition(self.weeks,"版位") if r[1]=="只首周")
        self.assertEqual(row[-3:-1],["—","—"])

    def test_duplicate(self):
        text=aux.read_text(encoding="utf-8")
        self.work.write_text(text.rstrip()+"\n"+text.splitlines()[1]+"\n",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"命中键重复"):
            load(main,a,b,b,self.work)

    def test_flag(self):
        self.work.write_text(main.read_text(encoding="utf-8").replace("被动兑换退款","被动兑换成功",1),encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"不一致"):
            load(self.work,a,b,b)

    def test_time(self):
        with self.assertRaisesRegex(ValueError,"超过快照"):
            load(main,a,a,a)

    def test_svg(self):
        for make in (trend,heat):
            self.assertTrue(ET.fromstring(make(self.series)).tag.endswith("svg"))
