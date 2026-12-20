import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import render as renderer
import theme


def example(name):
    return renderer.load(ROOT/"examples"/(name+".json"))


class Charts(unittest.TestCase):
    def test_all_templates_are_self_contained(self):
        counts = dict(ad=3, qianchuan=3, tencent=4, loss=8)
        for key, number in counts.items():
            data = example(key)
            files = renderer.render(data)
            self.assertEqual(len(files), number)
            self.assertEqual(files, renderer.render(data))
            for svg in files.values():
                root = ET.fromstring(svg)
                self.assertIn(data["source"], svg)
                self.assertIn(data["period"], svg)
                self.assertNotIn("href=", svg)
                self.assertNotIn("base64", svg)
                for el in root:
                    self.assertIn(el.tag.split("}")[-1], ["text", "rect", "circle", "polyline"])

    def test_shared_design(self):
        for key in renderer.NAMES:
            for svg in renderer.render(example(key)).values():
                root = ET.fromstring(svg)
                self.assertEqual(int(root.get("width")), theme.WIDTH)
                texts = root.findall("{*}text")
                self.assertEqual(texts[1].text, theme.NAMES[key])
                self.assertEqual(texts[0].get("font-size"), str(theme.TITLE))
                self.assertEqual(texts[0].get("x"), str(theme.MARGIN))
                for text in texts:
                    self.assertEqual(text.get("font-family"), theme.FONT)
                    self.assertIn(text.get("font-weight"), ("400", "600"))
                    self.assertEqual(text.get("font-variant-numeric"), "tabular-nums")
                for el in root:
                    for attr in ["fill", "stroke"]:
                        self.assertIn(el.get(attr, "none"), theme.PALETTE | {"none"})
                for line in root.findall("{*}polyline"):
                    self.assertEqual(line.get("stroke-width"), str(theme.STROKE))
                for y in (120, int(root.get("height"))-99):
                    rule = root.find(f"{{*}}rect[@y='{y}']")
                    self.assertEqual(rule.get("height"), str(theme.RULE))
                    self.assertEqual(rule.get("fill"), theme.GRID)

    def test_optional_inputs(self):
        d = example("loss")
        del d["states"]
        self.assertNotIn("states", renderer.render(d))
        self.assertEqual(set(renderer.render({k:d[k] for k in
            ["type", "period", "source", "cutoff", "daily"]})), {"trend", "heat"})
        for key in ("tencent", "qianchuan"):
            d = example(key)
            only = {k:d[k] for k in ["type","period","source","completion"]}
            self.assertEqual(set(renderer.render(only)), {"bridge"})

    def test_cohort_reconciliation(self):
        for field, index in [("comparison",1), ("latency",0), ("chain",1),
                             ("focus",1), ("d0",0), ("states",1)]:
            with self.subTest(field=field):
                d = example("loss")
                d[field][0][index] += 1
                with self.assertRaises(ValueError):
                    renderer.render(d)

    def test_approved_loss_figures(self):
        d = example("loss")
        del d["states"], d["d0"]
        charts = renderer.render(d)
        self.assertEqual(set(charts), {"trend","heat","latency","chain","focus","contribution"})
        self.assertIn("1 小时内 136 单", charts["latency"])
        self.assertIn("24 小时内 257 单", charts["latency"])
        self.assertIn("100.00%", charts["latency"])
        d["timed_refunds"] += 1
        with self.assertRaises(ValueError):
            renderer.render(d)
        del d["exchange_timing"], d["timed_refunds"]
        old = renderer.render(d)
        self.assertNotIn("latency", old)
        self.assertIn("latency_d1", old)

    def test_one_day(self):
        d = example("loss")
        single = {k:d[k] for k in ["type", "period", "source", "cutoff"]}
        single["daily"] = d["daily"][-1:]
        self.assertNotIn("<polyline", renderer.render(single)["trend"])

    def test_text_boxes(self):
        # 未安装浏览器时用保守字宽近似检查示例，不替代交付前的客户端检查。
        for key in renderer.NAMES:
            for svg in renderer.render(example(key)).values():
                root = ET.fromstring(svg)
                boxes = []
                for el in root.findall("{*}text"):
                    x, y, size = [float(el.get(k)) for k in ("x", "y", "font-size")]
                    self.assertTrue(el.text)
                    units = sum(1 if ord(c)>127 else (.3 if c in " -./:," else .64) for c in el.text)
                    right = x+size*units
                    self.assertLess(right, int(root.get("width")))
                    self.assertLess(y+size*.23, int(root.get("height")))
                    self.assertTrue(x >= 0 and y-size > 0)
                    for l, r, t, b in boxes:
                        self.assertFalse(x < r and right > l and y-size < b and y > t, el.text)
                    boxes.append((x, right, y-size, y))

    def test_loss_contribution(self):
        d = example("loss")
        self.assertIn("2.29pp", renderer.render(d)["contribution"])
        d["groups"][0][1] += 1
        with self.assertRaises(ValueError):
            renderer.render(d)
        del d["groups"]
        self.assertNotIn("contribution", renderer.render(d))

    def test_ad_gap(self):
        d = example("ad")
        daily = renderer.render(d)["daily"]
        self.assertIn("未投", daily)
        self.assertEqual(daily.count("<polyline"), 2)
        self.assertIn("416 单", daily)
        self.assertIn("37.42 元", renderer.render(d)["hours"])
        d["daily"].pop(5)
        with self.assertRaises(ValueError):
            renderer.render(d)

    def test_bad_totals(self):
        d = example("ad")
        d["creative"][0][1] += 1
        with self.assertRaises(ValueError):
            renderer.render(d)

    def test_loss_clock(self):
        d = example("loss")
        files = renderer.render(d)
        self.assertIn("D14+", files["heat"])
        self.assertIn("缺 D1", files["trend"])
        self.assertIn("+2.71pp", files["states"])
        self.assertIn("+2.29pp", files["d0"])
        d["daily"][-1][3] = 0
        with self.assertRaises(ValueError):
            renderer.render(d)

    def test_loss_invalid(self):
        for group, index, value in (("states", 4, 700), ("d0", 1, 450), ("daily", 4, 1),
                                    ("daily", -1, 100), ("daily", 1, True)):
            d = example("loss")
            d[group][0][index] = value
            with self.assertRaises(ValueError):
                renderer.render(d)

    def test_renewal_bridge(self):
        for name, expected in [("tencent", "-1.02pp"), ("qianchuan", "-5.64pp")]:
            d = example(name)
            base, now, effects, totals = renderer.completion(d)
            self.assertAlmostEqual(sum(effects), now-base)
            self.assertIn(expected, renderer.render(d)["bridge"])
            del d["weights"]
            self.assertNotIn("weights", renderer.render(d))
            d["completion"][0][0] = 0
            with self.assertRaises(ValueError):
                renderer.render(d)

    def test_adq_per_period(self):
        d = example("tencent")
        charts = renderer.render(d)
        self.assertIn("8 个账户期次", charts["accounts"])
        self.assertIn("12 个计划期次", charts["plans"])
        self.assertIn("9/44", charts["accounts"])
        self.assertIn("—", charts["plans"])
        d["adq"].append(d["adq"][0])
        with self.assertRaises(ValueError):
            renderer.render(d)

    def test_unsafe_labels(self):
        d = example("qianchuan")
        d["source"] = "<script>&"
        self.assertIn("&lt;script&gt;&amp;", renderer.render(d)["funnel"])
        d["funnel"][0][0] = "过长"*10
        with self.assertRaises(ValueError):
            renderer.render(d)

    def test_no_false_weights(self):
        d = example("tencent")
        d["weights"][0][-1] = float("nan")
        with self.assertRaises(ValueError):
            renderer.render(d)
        d["weights"] = [["甲", 0, None], ["乙", 0, None]]
        with self.assertRaises(ValueError):
            renderer.render(d)


if __name__ == "__main__":
    unittest.main()
