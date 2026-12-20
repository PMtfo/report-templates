"""将支付日计数对接到仓库共用 SVG，兼容旧版两个函数。"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"svg"))
from render import render


def charts(series, cutoff, demo=False):
    pages = {}
    for start in range(0, len(series), 20):
        part = series[start:start+20]
        if not any(n for _, n, _ in part):
            continue
        payload = dict(type="loss", cutoff=str(cutoff),
                       source="合成演练 · 支付队列" if demo else "25761 · 支付队列",
                       period=f"{part[0][0]}至{part[-1][0]} · 截至{cutoff}",
                       daily=[[day, n, *counts] for day, n, counts in part])
        suffix = "" if not pages else f"-{start//20+1}"
        for key, svg in render(payload).items():
            pages[key+suffix] = svg
    return pages


def heat(series, cutoff=None):
    return charts(series, cutoff or series[-1][0])["heat"]


def trend(series, cutoff=None):
    return charts(series, cutoff or series[-1][0])["trend"]
