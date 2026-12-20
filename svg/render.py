"""用可核对的汇总数据生成独立 SVG。只用 Python 标准库。"""
import argparse
from collections import defaultdict
from datetime import date
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from theme import (AXIS, BG, BLUE, DOWN, Figure, GREEN, GRID, INK, MUTED,
                   NAMES, ORANGE, RULE, SCALE, UP)

HERE = Path(__file__).resolve().parent
DAYS = [*range(8), 10, 14, 15]


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def number(v, integer=True, low=0, high=10**8):
    require(type(v) in ((int,) if integer else (int, float)) and low <= v <= high,
            "数值非法，请检查整数、非负数及分子分母关系")
    return v


def label(s, limit=16):
    require(isinstance(s, str) and 0 < len(s.strip()) <= limit and s.isprintable(),
            f"标签为空、含不可见字符或超过 {limit} 字")
    return s.strip()


def items(table, cols, low=1, high=20):
    require(isinstance(table, list) and low <= len(table) <= high, f"需要 {low} 至 {high} 行")
    require(all(isinstance(r, list) and len(r) == cols for r in table), f"每行须含 {cols} 个值")
    return table


def unique(values):
    require(len(set(values)) == len(values), "分组或日期重复")


def dates(rows):
    seq = [date.fromisoformat(r[0]) for r in rows]
    require(all((b-a).days == 1 for a, b in zip(seq, seq[1:])), "日期须连续升序，缺日请保留日期并标注")
    return seq


def pct(x):
    return "—" if x is None else f"{x:.2%}"


def delta(x):
    return "持平 0.00pp" if abs(x) < 1e-12 else ("升 " if x > 0 else "降 ") + f"{100*x:+.2f}pp"


def plot_days(data, days, a, b, reasons, ad=False, hourly=False):
    """首末有效点在图上方标记。连续缺失会切断折线。"""
    labels = days if hourly else [d.strftime("%m/%d") for d in days]
    xs = [161+i*1140/(len(days)-1) for i in range(len(days))] if len(days)>1 else [731]
    total = sum(v or 0 for v in a)
    if ad:
        title = "分时成交单量与成交成本" if hourly else "逐日成交单量与成交成本"
        summary = f"完整日成交 {total:,} 单    ·    合计消耗 {sum(r[2] or 0 for r in data['daily'] if not r[3]):,.2f} 元"
        summary += f"    ·    整体成交成本 {sum(r[2] or 0 for r in data['daily'])/total:,.2f} 元"
        names = ("成交单量  ·  左轴 / 单", "成交成本  ·  右轴 / 元")
        note = "橙柱为单量，蓝线为消耗 ÷ 成交单量。零单日成本无定义，缺日与未完日不参与合计。"
        if hourly:
            note = "按支付时段排列。橙柱为成交单量，蓝线为消耗 ÷ 成交单量。零单时段成本无定义。"
        fmt = (lambda v: f"{v:,}", lambda v: f"{v:,.2f}")
    else:
        title = "按支付日观察累计退款率"
        summary = f"支付单为分母    ·    当日可比 {sum(v is not None for v in a)} 天    ·    次日可比 {sum(v is not None for v in b)} 天"
        names = ("支付当天 D0  ·  圆点", "累计至次日 D1  ·  方点")
        note = "按自然日累计。折线在缺数或未满观察窗处断开，首末数值取各自有效日期。"
        fmt = (pct, pct)
    f = Figure(data, 735, title, summary)
    scales = [max((v or 0 for v in g), default=0) or 1 for g in (a, b)]
    if ad:
        scales[0] = 4*math.ceil(scales[0]/4)
    else:
        scales = [max(scales)] * 2
    for j in range(5):
        y = 525-70*j
        f.rect(110, y, 1240, RULE, GRID)
        f.text(22, y+6, str(round(scales[0]*j/4)) if ad else pct(scales[0]*j/4), 17, MUTED)
        if ad:
            f.text(1363, y+6, f"{scales[1]*j/4:.2f}", 17, MUTED)
    for i, (series, color) in enumerate(zip((a, b), (ORANGE if ad else GREEN, BLUE))):
        x = 36+i*728
        f.rect(x, 151, 24, 10, color)
        f.text(x+38, 163, names[i], 20, INK, 600)
        pts = [(xs[j], 525-v/scales[i]*280) if v is not None else None for j, v in enumerate(series)]
        if ad and i == 0:
            for p in filter(None, pts):
                f.rect(p[0]-17, p[1], 34, 525-p[1], color)
        else:
            f.line(pts, color, i == 1)
        valid = [j for j, v in enumerate(series) if v is not None]
        note2 = "无可用观测" if not valid else "   →   ".join(
            labels[j] + "  " + fmt[i](series[j]) for j in dict.fromkeys([valid[0], valid[-1]]))
        f.text(x+38, 201, note2, 21)
    for i, x in enumerate(xs):
        f.text(x-(min(39, len(labels[i])*6) if hourly else 22), 563, labels[i], AXIS)
        if reasons[i]:
            f.text(x-23, 598, reasons[i], 15, MUTED)
    return f.finish(note)


def ad_charts(d):
    rows = items(d["daily"], 4, 1, 20)
    days = dates(rows)
    units, costs, marks = [], [], []
    for _, n, amount, status in rows:
        require(status in ("", "缺数", "未完", "未投"), "日状态须为留空、缺数、未完或未投")
        if status:
            require(n is None and amount is None, "非完整日请保留 null")
        else:
            number(n, high=999999)
            number(amount, False, high=9999999)
        units.append(n)
        costs.append(amount/n if n else None)
        marks.append(status or ("零单" if not n else ""))
    require(sum(n or 0 for n in units), "需要至少一笔完整日成交")
    charts = {"daily": plot_days(d, days, units, costs, marks, True)}
    for key, title in [("hours", "分时成交成本"), ("creative", "素材类型与成交单量")]:
        groups = items(d[key], 3, 2, 24 if key == "hours" else 12)
        unique([label(r[0]) for r in groups])
        for _, n, amount in groups:
            number(n)
            number(amount, False)
        orders = sum(r[1] for r in groups)
        spend = sum(r[2] for r in groups)
        require(orders == sum(n or 0 for n in units) and
                abs(spend-sum(r[2] or 0 for r in rows)) < .005, "分组单量或消耗与完整日合计不一致")
        if key == "hours":
            for name, _, _ in groups:
                label(name, 3 if len(groups)>16 else 4 if len(groups)>12 else 7)
            charts[key] = plot_days(d, [r[0] for r in groups], [r[1] for r in groups],
                                    [cost/n if n else None for _,n,cost in groups],
                                    ["" if n else "零单" for _,n,_ in groups], True, True)
            continue
        groups = sorted(groups, key=lambda r: -r[1])
        ceiling = max(r[1] for r in groups)
        f = Figure(d, 326+60*len(groups), "素材类型与成交单量",
                   f"合计 {orders:,} 单    ·    消耗 {spend:,.2f} 元    ·    整体成交成本 {spend/orders:,.2f} 元")
        for x, name in [(32, "素材类型"), (398, "成交单量 / 单"),
                        (956, "成交单量"), (1100, "消耗 / 元"), (1303, "成本 / 元")]:
            f.text(x, 163, name, 18, MUTED)
        for i, (name, n, cost) in enumerate(groups):
            y = 211+60*i
            f.text(32, y, name)
            f.bar(398, y, n/ceiling*505, ORANGE)
            f.text(956, y, f"{n:,}")
            f.text(1100, y, f"{cost:,.2f}")
            f.text(1303, y, f"{cost/n:,.2f}" if n else "—")
        charts[key] = f.finish("按成交单量降序。成本取对应消耗除以成交单量。零单组保留消耗，成本留空。")
    return charts


def completion(d):
    rows = items(d["completion"], 4, 2, 2)
    effects = [0.0]
    totals = []
    for n, y, m, z in rows:
        number(n, low=1)
        number(m, low=1)
        number(y, high=n)
        number(z, high=m)
        totals.append((n+m, y+z))
    for k in (0, 2):
        (n, y), (m, z) = (r[k:k+2] for r in rows)
        w, u = n/totals[0][0], m/totals[1][0]
        p, q = y/n, z/m
        effects[0] += (u-w)*(p+q)/2
        effects.append((q-p)*(u+w)/2)
    base, now = (y/n for n, y in totals)
    require(abs(now-base-sum(effects)) < 1e-9, "分解未闭合")
    return base, now, effects, totals


def bridge(d):
    base, now, effects, totals = completion(d)
    stage = "满完课" if d["type"] == "tencent" else "完课"
    title = f"{stage}占比与两组续报变化"
    f = Figure(d, 690, title, f"基准 {pct(base)}    →    本期 {pct(now)}    ·    续报率{delta(now-base)}")
    starts = [0, base, base+effects[0], base+effects[0]+effects[1], 0]
    lengths = [base, *effects, now]
    ends = [s+v for s, v in zip(starts, lengths)]
    top, bottom = max(ends) or .1, min(ends+[0])
    def yy(v):
        return 440 - (v-bottom)/(top-bottom)*240
    f.rect(46, yy(0), 1376, RULE, MUTED)
    for i, name in enumerate(("基准续报率", "占比变化", stage+"组内", "未"+stage+"组内", "本期续报率")):
        x = 76+282*i
        v = lengths[i]
        color = MUTED if i in (0, 4) else (UP if v > 0 else DOWN)
        h = yy(starts[i])-yy(ends[i])
        if v:
            f.rect(x, min(yy(ends[i]), yy(starts[i])), 177, max(1, abs(h)), color)
        if i < 4:
            f.rect(x+177, yy(ends[i]), 105, RULE, MUTED)
        f.text(x, 167, pct(v) if i in (0, 4) else delta(v), 24, INK, 600)
        f.text(x, 500, name, 22)
        if i in (0, 4):
            n, y = totals[i//4]
            f.text(x, 543, f"{y:,}/{n:,}", 18, MUTED)
    return f.finish("两期按同一窗口统计。占比效应用两期平均组内率加权，组内效应用两期平均占比加权。")


def renewal(d):
    _, _, _, totals = completion(d)
    charts = {"bridge": bridge(d)}
    if d.get("weights") is not None:
        number(d["model_n"], low=1, high=sum(n for n, _ in totals))
        ws = items(d["weights"], 3, 2, 12)
        unique([label(r[0]) for r in ws])
        for _, change, p in ws:
            number(change, False, high=1)
            if p is not None:
                number(p, False, high=1)
        den = sum(r[1] for r in ws)
        require(den > 0, "模型增量全零，不能计算权重")
        ws = sorted(ws, key=lambda r: -r[1])
        f = Figure(d, 314+57*len(ws), "区分基准期与本期的维度权重",
                   f"最高权重    {ws[0][0]}   {pct(ws[0][1]/den)}    ·    共同样本 {number(d['model_n'], low=1):,} 单")
        for x, title in [(32, "维度"), (395, "归一化权重"), (1100, "伪 R² 降幅"), (1290, "检验 p 值")]:
            f.text(x, 163, title, 18, MUTED)
        for i, (name, v, p) in enumerate(ws):
            y = 210+i*57
            f.text(32, y, name)
            f.bar(395, y, 505*v/ws[0][1], BLUE if d["type"] == "tencent" else ORANGE)
            f.text(945, y, pct(v/den), 22, INK, 600)
            f.text(1100, y, f"{v:.5f}")
            f.text(1290, y, "—" if p is None else ("<0.001" if p < .001 else f"{p:.3f}"))
        charts["weights"] = f.finish("按逐项剔除后的 McFadden 伪 R² 降幅排序。权重刻画期次差异，不能解读为续报变化的因果份额。")
    if d["type"] == "qianchuan" and d.get("funnel") is not None:
        funnel = items(d["funnel"], 3, 2, 9)
        unique([label(r[0]) for r in funnel])
        f = Figure(d, 313+65*len(funnel), "课程履约漏斗",
                   f"基准 {totals[0][0]:,} 单    ·    本期 {totals[1][0]:,} 单    ·    各环节占该期全部有效单的比例")
        for x, title in [(32, "环节"), (400, "基准"), (924, "本期")]:
            f.text(x, 163, title, 18, MUTED)
        for i, (name, a, b) in enumerate(funnel):
            y = 215+i*65
            f.text(32, y, name)
            for k, v in enumerate((a, b)):
                n = totals[k][0]
                number(v, high=funnel[i-1][k+1] if i else n)
                if i == len(funnel)-1:
                    require(v == d["completion"][k][0], "末层完课单量与分组不一致")
                x = 400+524*k
                f.bar(x, y, 260*v/n, ORANGE if k else MUTED)
                f.text(x+280, y, f"{pct(v/n)}  ({v:,})", 19)
        charts["funnel"] = f.finish("按课程环节排列，括号为单量。续报含未完课订单，单独在分解图展示。")
    elif d["type"] == "tencent" and d.get("adq") is not None:
        charts.update(bands(d, totals))
    return charts


def bands(d, totals):
    records = items(d["adq"], 5, 1, 100000)
    unique([tuple(label(k, 40) for k in row[:3]) for row in records])
    current = label(d["target"], 40)
    charts = {}
    for key, entity in (("accounts", "账户"), ("plans", "计划")):
        groups = defaultdict(lambda: [0, 0])
        for period, account, plan, n, y in records:
            number(n, low=1)
            number(y, high=n)
            idx = (period, account, plan if key == "plans" else "")
            groups[idx][0] += n
            groups[idx][1] += y
        cells = [[[0, 0, 0] for _ in range(3)] for _ in range(2)]
        for (period, _, _), (n, y) in groups.items():
            slot = cells[int(period == current)][(n >= 10) + (n >= 30)]
            slot[0] += 1
            slot[1] += n
            slot[2] += y
        for g, (n, y) in zip(cells, totals):
            count, paid, renew = map(sum, zip(*g))
            require(count and renew <= y and paid-renew <= n-y, "ADQ 样本缺期或大于总样本")
        f = Figure(d, 675, f"ADQ {entity}分档续报率",
                   f"逐期开课分档    ·    基准 {sum(r[0] for r in cells[0])} 个{entity}期次    ·    本期 {sum(r[0] for r in cells[1])} 个{entity}")
        for x, title in [(32, "有效单量"), (252, "范围"), (380, "组内续报率"), (932, "续报率"),
                         (1098, "续报 / 有效单"), (1342, "个数")]:
            f.text(x, 165, title, 18, MUTED)
        peak = max(y/n if n else 0 for g in cells for _, n, y in g) or 1
        for i, band in enumerate(("不足 10 单", "10–29 单", "至少 30 单")):
            f.text(32, 241+i*125, band, 22, INK, 600)
            for j in range(2):
                k, n, count = cells[j][i]
                y = 219+i*125+j*45
                f.text(252, y, "本期" if j else "基准")
                f.bar(380, y, 485*count/n/peak if n else 0, BLUE if j else MUTED)
                f.text(932, y, pct(count/n if n else None), 21)
                f.text(1098, y, f"{count:,}/{n:,}" if n else "—", 19)
                f.text(1342, y, k)
        charts[key] = f.finish("仅含可识别账户与广告的 ADQ。按账户与广告 ID 定位计划。空档留横杠，小样本不单独判断优劣。")
    return charts


def contribution(d):
    """按互斥组拆解 D1 的总变化，输入两期支付、退款单数。"""
    groups = items(d["groups"], 5, 2, 8)
    unique([label(r[0], 12) for r in groups])
    for name, n, y, m, v in groups:
        number(n, low=1)
        number(m, low=1)
        number(y, high=n)
        number(v, high=m)
    n0, y0, n1, y1 = map(sum, zip(*(row[1:] for row in groups)))
    require([[n0,y0], [n1,y1]] == d["comparison"], "互斥组支付与 D1 退款合计不一致")
    rows = []
    for name, n, y, m, v in groups:
        mix = (m/n1-n/n0)*(v/m+y/n)/2
        within = (v/m-y/n)*(m/n1+n/n0)/2
        rows.append((name, n, y, m, v, mix, within, mix+within))
    diff = y1/n1-y0/n0
    require(abs(sum(r[-1] for r in rows)-diff)<1e-9, "D1 贡献未闭合")
    height = 365+90*len(rows)
    summary = (f"基准 {pct(y0/n0)}（{y0:,}/{n0:,}）    →    本期 {pct(y1/n1)}（{y1:,}/{n1:,}）"
               f"    ·    合计 {delta(diff)}")
    f = Figure(d, height, "各组对项目 D1 退款率变化的贡献", summary)
    for x, title in [(32,"互斥分组"),(329,"基准退 / 单"),(519,"本期退 / 单"),
                     (714,"结构影响"),(851,"组内影响"),(1036,"拉低       /       拉高"),(1294,"净贡献")]:
        f.text(x, 170, title, 19, MUTED)
    scale = max(abs(r[-1]) for r in rows) or 1
    f.rect(1124, 193, RULE, 90*len(rows), MUTED)
    signed = lambda r: f"{r*100:+.2f}pp" if abs(r) >= .00005 else "0.00pp"
    for i, (name, n, y, m, v, mix, within, net) in enumerate(rows):
        pos = 244+90*i
        f.text(32, pos, name, 22, INK, 600)
        f.text(329, pos, f"{y:,}/{n:,}", 19)
        f.text(519, pos, f"{v:,}/{m:,}", 19)
        f.text(714, pos, signed(mix))
        f.text(851, pos, signed(within))
        width = 145*net/scale
        f.bar(1124+min(0, width), pos, abs(width), DOWN if net>0 else UP)
        f.text(1294, pos, signed(net), 24, INK, 600)
    f.text(32, height-131, "各组净贡献相加等于项目变化。分项按未舍入数计算。", 20)
    return f.finish("D1 为支付日至次日累计。结构影响反映订单占比变化，组内影响反映该组退款率变化。")



def cohort(d):
    rows = items(d["daily"], len(DAYS)+2, 1, 20)
    days = dates(rows)
    cutoff = date.fromisoformat(d["cutoff"])
    require(cutoff >= days[-1], "支付日超过快照")
    a, b, notes = [], [], []
    f = Figure(d, 317+45*len(rows), "支付日与累计退款率",
               f"截至 {cutoff}    ·    各行以当日支付单为分母，D14+ 单列第 15 天起的新增退款")
    f.text(32, 160, "支付日", 19, MUTED)
    f.text(132, 160, "支付单", 19, MUTED)
    for j, k in enumerate(DAYS):
        f.text(266+110*j, 160, f"D{k}" if k < 15 else "D14+", 19, MUTED)
    for i, (day, (_, n, *counts)) in enumerate(zip(days, rows)):
        y = 181+i*45
        if n is not None:
            number(n, high=999999)
        f.text(32, y+27, day.strftime("%m/%d"))
        f.text(132, y+27, "缺数" if n is None else f"{n:,}")
        last = 0
        ratios = []
        for j, (k, v) in enumerate(zip(DAYS, counts)):
            x = 224+j*110
            if not n or (cutoff-day).days < k:
                require(v is None, "无支付或观察不足时对应天数必须填 null")
                f.rect(x, y, 106, 41, GRID)
                f.text(x+43, y+27, "—", 19, MUTED)
                ratios.append(None)
                continue
            if k == 15:
                number(v, high=n-last)
            else:
                last = number(v, low=last, high=n)
            r = v/n
            ratios.append(r)
            idx = sum(r >= t for t in (.2, .3, .4, .5))
            f.rect(x, y, 106, 41, SCALE[idx])
            f.text(x+10, y+27, pct(r), 18, BG if idx >= 2 else INK, 600)
        a.append(ratios[0])
        b.append(ratios[1])
        notes.append("缺数" if n is None else "零单" if not n else "缺 D1" if b[-1] is None else "")
    require(any(v is not None for v in a), "没有可用支付日")
    charts = {"heat": f.finish("深色表示比例高，分界为 20.00%、30.00%、40.00%、50.00%。灰格为未满观察窗、缺数或无支付。"),
              "trend": plot_days(d, days, a, b, notes)}
    return charts


def focus(d):
    rows = items(d["focus"], 5, 2, 12)
    hours = [number(r[0], high=23) for r in rows]
    require(hours == sorted(set(hours)), "支付小时须递增且不重复")
    name = label(d["focus_name"], 12)
    for _, n, y, m, z in rows:
        number(y, high=number(n))
        number(z, high=number(m))
    totals = list(map(sum, zip(*(r[1:] for r in rows))))
    if "groups" in d:
        require([name, *totals] in d["groups"], "各小时合计必须等于对应重点组")
    for (n, y), (m, z) in zip(d["comparison"], (totals[:2], totals[2:])):
        require(m and z <= y and m-z <= n-y, "重点组样本超出项目或缺期")
    f = Figure(d, 310+62*len(rows), "重点入口分小时 D1 退款率",
               f"{name}    ·    基准 {totals[1]:,}/{totals[0]:,}    →    本期 {totals[3]:,}/{totals[2]:,}")
    for x, title in [(32, "支付小时"), (185, "基准 · 退 / 单"), (715, "本期 · 退 / 单"), (1250, "变化")]:
        f.text(x, 164, title, 18, MUTED)
    for i, (hour, n, y, m, z) in enumerate(rows):
        pos = 211+i*62
        f.text(32, pos, f"{hour:02d} 时")
        for x, count, paid, color in [(185,y,n,MUTED), (715,z,m,ORANGE)]:
            if paid:
                f.bar(x, pos, 245*count/paid, color)
            f.text(x+260, pos, f"{pct(count/paid)}  ({count:,}/{paid:,})" if paid else "—", 18)
        f.text(1250, pos, delta(z/m-y/n) if n and m else "—")
    return f.finish("按支付小时排列。每行分母为该时段本组支付单。零单留空，局部异常需再用其他日期验证。")


def exchange_timing(d):
    """3.2 全期已兑退款。输入互斥档，不能复用两期 D1 主动退款的分母。"""
    counts = d["exchange_timing"]
    labels = ["5 分钟", "15 分钟", "30 分钟", "1 小时", "3 小时", "6 小时",
              "12 小时", "24 小时", "2 天", "3 天", "7 天", "全部"]
    require(isinstance(counts, list) and len(counts)==len(labels), "全期兑换时效需要 12 个互斥档")
    n = number(d["timed_refunds"], low=1)
    require(sum(number(x, high=n) for x in counts)==n, "全期时效分档合计与可计时已兑退款数不符")
    hour, day = sum(counts[:4]), sum(counts[:8])
    f = Figure(d, 916, "全期已兑换退款的累计时间分布",
               f"精确计时 {n:,} 单    ·    1 小时内 {hour:,} 单（{pct(hour/n)}）"
               f"    ·    24 小时内 {day:,} 单（{pct(day/n)}）")
    for x, name in [(32,"兑换后经过时间"),(270,"累计占比"),(1050,"累计退款单"),(1300,"占比")]:
        f.text(x, 163, name, 18, MUTED)
    total = 0
    for i, (label, count) in enumerate(zip(labels, counts)):
        y = 210+i*51
        total += count
        f.text(32, y, label if i==11 else "≤"+label)
        f.bar(270, y, 720*total/n, BLUE)
        f.text(1050, y, f"{total:,}")
        f.text(1300, y, pct(total/n), 20, INK, 600)
    return f.finish("从实际兑换时刻起算。分母为全期有精确时间的已兑退款，含主动与被动。累计值不相加。")


def loss_charts(d):
    charts = cohort(d) if "daily" in d else {}
    if "exchange_timing" in d or "timed_refunds" in d:
        require("exchange_timing" in d and "timed_refunds" in d, "请同时提供全期时效分档和计时总数")
        charts["latency"] = exchange_timing(d)
    keys = {"states", "d0", "latency", "chain", "focus", "groups"}
    if not keys.intersection(d):
        require(charts, "缺少支付日或比较数据")
        return charts
    # comparison 是同一批支付单的 D1 统计，和最终状态快照分开。
    pairs = items(d["comparison"], 2, 2, 2)
    for n, y in pairs:
        number(y, high=number(n, low=1))
    if "week_start" in d:
        start = date.fromisoformat(d["week_start"])
        weeks = [r for r in d["daily"] if 0 <= (date.fromisoformat(r[0])-start).days < 14]
        require(len(weeks)==14 and all(r[1] and r[3] is not None for r in weeks), "两周须完整走完 D1")
        if "d0" in d:
            items(d["d0"], 3, 2, 2)
        for i, week in enumerate((weeks[:7], weeks[7:])):
            require([sum(r[j] for r in week) for j in (1,3)] == pairs[i], "两周汇总与日表不一致")
            if "d0" in d:
                require(sum(d["d0"][i]) == sum(r[2] for r in week), "D0 与日表不一致")
    specs = {
        "states": (["退款", "撞库", "待兑换", "失败"], "D1 四类折损对总折损率变化的贡献",
                   "四项互斥，合计为折损率。两期均取截至支付次日的历史状态。"),
        "d0": (["未兑先退", "主动兑换后退", "被动兑换后退"], "支付当天退款的兑换路径",
               "D0 为支付自然日。各路径均除以同期全部支付单，三项合计为 D0 退款率。"),
        "latency": (["≤5 分钟", "5–15 分钟", "15–30 分钟", "30–60 分钟", "1–3 小时", "3–6 小时", "6–24 小时", ">24 小时"],
                    "主动兑换后至 D1 的退款时效", "从兑换时间起算，区间含上限。分母是有精确时间的 D1 主动兑后退款单。"),
        "chain": (["未兑先退", "主动兑后 ≤1 小时", "主动兑后 >1 小时", "被动兑换后退"],
                  "兑换路径对 D1 退款率变化的贡献", "各路径除以同期全部支付单。首小时从兑换时刻起算，四项合计为 D1 退款率。")
    }
    for key, (names, title, note) in specs.items():
        if key not in d:
            continue
        offset = int(key=="states")
        groups = items(d[key], len(names)+offset, 2, 2)
        if offset:
            require(all(row[:2]==pair for row,pair in zip(groups,pairs)), "D1 状态与支付、退款单不符")
            groups = [row[1:] for row in groups]
        old, now = [pair[0] for pair in pairs]
        for i, (row, (n, y)) in enumerate(zip(groups, pairs)):
            for v in row:
                number(v, high=n)
            require(sum(row) <= (n if offset else y), "路径或状态超出总量")
            if key == "chain":
                if "d0" in d:
                    path = d["d0"][i]
                    require(path[0] <= row[0] and path[1] <= row[1]+row[2] and path[2] <= row[3],
                            "各路径 D0 不能超过 D1")
                require(sum(row)==y, "D1 四路径须闭合")
                if "latency" in d:
                    bins = d["latency"][i]
                    require([sum(bins[:4]),sum(bins[4:])] == row[1:3], "主动退款首小时分组与时效不符")
        if key == "latency" and "exchange_timing" in d:
            # D1 主动退款只用于核对链路和填写表格，正文图已用全期数据。
            continue
        if key == "latency":
            old, now = map(sum, groups)
            require(old and now, "没有可比的退款时效")
            summary = f"基准 {old:,} 单    →    本期 {now:,} 单    ·    首小时占比 {pct(sum(groups[0][:4])/old)} → {pct(sum(groups[1][:4])/now)}"
        else:
            va, vb = sum(groups[0])/old, sum(groups[1])/now
            summary = (f"基准 {pct(va)}  ({sum(groups[0]):,}/{old:,})    →    "
                       f"本期 {pct(vb)}  ({sum(groups[1]):,}/{now:,})    ·    {delta(vb-va)}")
        f = Figure(d, 350+83*len(names), title, summary)
        unit = "占退款" if key == "latency" else "占支付"
        for x, title2 in [(32, "节点"), (336, "基准"+unit), (542, "本期"+unit), (841, "下降     /     上升"), (1200, "变化（百分点）")]:
            f.text(x, 170, title2, 19, MUTED)
        diffs = [v/now-u/old for u, v in zip(*groups)]
        limit = max(map(abs, diffs)) or 1
        f.rect(918, 190, RULE, len(names)*83, MUTED)
        for i, (name, v) in enumerate(zip(names, diffs)):
            y = 241+i*83
            f.text(32, y, name, 22, INK, 600)
            f.text(336, y, pct(groups[0][i]/old))
            f.text(542, y, pct(groups[1][i]/now))
            bar = 196*v/limit
            color = MUTED if key == "latency" else (DOWN if bar > 0 else UP)
            f.bar(918+min(0, bar), y, abs(bar), color)
            f.text(1200, y, delta(v), 22, INK, 600)
        charts["latency_d1" if key=="latency" else key] = f.finish(note)
    if "groups" in d:
        charts["contribution"] = contribution(d)
    if "focus" in d:
        charts["focus"] = focus(d)
    return charts


def render(payload):
    require(isinstance(payload, dict) and isinstance(payload.get("type"), str) and payload["type"] in NAMES, "请选择 ad、qianchuan、tencent 或 loss")
    label(payload["period"], 38)
    label(payload["source"], 30)
    charts = {"ad": ad_charts, "loss": loss_charts}.get(payload["type"], renewal)(payload)
    for svg in charts.values():
        ET.fromstring(svg)
    return charts


def load(path):
    def pairs(rows):
        require(len(rows) == len(dict(rows)), "JSON 字段重复")
        return dict(rows)
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="单份汇总 JSON")
    source.add_argument("--demo", action="store_true", help="四套合成演练")
    parser.add_argument("--output", required=True, type=Path, help="尚不存在的本地目录")
    args = parser.parse_args()
    files = {}
    base = args.output.expanduser().resolve()
    roots = [HERE] + [p for p in HERE.parents if (p/"scripts/reports.py").is_file()]
    require(not any(p == base or p in base.parents for p in roots), "请把输出放到模板仓库外")
    for name in (NAMES if args.demo else [""]):
        src = HERE/"examples"/(name+".json") if args.demo else args.input.expanduser()
        obj = load(src)
        require(isinstance(obj, dict), "请输入 JSON 对象")
        if obj.get("type") in ("qianchuan", "tencent") and obj.get("weights") is None:
            print("未提供期次模型结果，已跳过 weights.svg")
        for stem, svg in render(obj).items():
            files[base/name/(stem+".svg")] = svg
    base.mkdir(parents=True, mode=0o700, exist_ok=False)
    for path, text in files.items():
        path.parent.mkdir(mode=0o700, exist_ok=True)
        with path.open("x", encoding="utf-8") as out:
            out.write(text)
        require(path.read_text(encoding="utf-8") == text, "写后回读不一致")
        print(path)
    if args.demo:
        from gallery import write_gallery
        write_gallery(base, HERE)
        print(base/"图册.html")
    print(f"已生成并回读 {len(files)} 张 SVG")


if __name__ == "__main__":
    try:
        main()
    except FileExistsError:
        sys.exit("输出已存在，请指定新目录")
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, ET.ParseError) as e:
        sys.exit(f"生成未完成，请检查路径与字段。{e}")
