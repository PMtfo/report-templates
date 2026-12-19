"""腾讯体验课按期续报。只读 UTF-8 CSV，生成本地汇总证据，不连接服务。"""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import date, timedelta
from html import escape
import json
from pathlib import Path
import re
import sys

FIELDS = "科目 keyfrom 开课期数 开课日期 下单日期 orderid userid 订单状态 是否续报 续报日期 达人id 账户id 广告id 订单分层 截止结课周体验课完成率".split()
STEPS = "是否填地址 运单状态 是否激活 是否加老师微信 是否参课".split()
BANDS = ("<10", "10–29", "≥30")
RANK = {"S": 0, "A": 1, "B": 2, "C": 3, "": 4}
ROOT = Path(__file__).resolve().parents[1]


def band(n):
    return BANDS[int(n >= 10) + int(n >= 30)]


def channel(room, account):
    return { (True, True): "ADQ", (True, False): "微信豆及小店直播",
             (False, False): "自然流及小店商品", (False, True): "仅账户异常" }[bool(room), bool(account)]


def parse_date(s):
    try:
        return date.fromisoformat(s.replace("/", "-"))
    except ValueError:
        raise ValueError("日期无效，请保留 YYYY-MM-DD 或 YYYY/MM/DD 格式") from None


def read(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        header = reader.fieldnames or []
        missing = set(FIELDS) - set(header)
        if missing:
            raise ValueError("缺字段 " + "、".join(sorted(missing)))
        if len(set(header)) != len(header) or "" in header:
            raise ValueError("列名为空或重复，请核对原始导出")
        for r in reader:
            if None in r or None in r.values():
                raise ValueError("CSV 列数不一致")
            yield {k: v.strip() for k, v in r.items()}


def rate(y, n):
    return f"{y/n:.2%}" if n else "—"


def summary(rows):
    n = len(rows)
    y = sum(x["y"] for x in rows)
    return {"有效单": n, "续报单": y, "续报率": rate(y, n)}


def group(rows, *keys):
    out = defaultdict(list)
    for r in rows:
        out[tuple(r[k] for k in keys)].append(r)
    return out


def compare(rows, *keys):
    result = []
    for values, g in group(rows, *keys).items():
        a, b = [summary([x for x in g if x["target"] == t]) for t in (False, True)]
        n, m = a["有效单"], b["有效单"]
        diff = (b["续报单"]/m - a["续报单"]/n)*100 if n and m else None
        result.append({**dict(zip(keys, values)), "基准": a, "本期": b,
                       "差值": "—" if diff is None else f"{diff:+.2f}pp"})
    return sorted(result, key=lambda r: -r["本期"]["有效单"])


def bands(rows, *keys):
    # 同一实体跨期出现多次，先判每期单量档，再按档合并订单。
    by_size = defaultdict(list)
    for (t, period, *ids), g in group(rows, "target", "期次", *keys).items():
        by_size[t, band(len(g))].append(g)
    return [{"范围": "本期" if t else "基准", "单量档": b, "实体期次": len(by_size[t, b]),
             **summary([x for g in by_size[t, b] for x in g])}
            for t in (False, True) for b in BANDS]


def effects(rows):
    base, target = [[r for r in rows if r["target"] == t] for t in (False, True)]
    changes = []
    for done in (True, False):
        a, b = [[r for r in g if r["满完课"] == done] for g in (base, target)]
        if not a or not b:
            return None
        s, t = len(a)/len(base), len(b)/len(target)
        y, z = sum(r["y"] for r in a)/len(a), sum(r["y"] for r in b)/len(b)
        changes.append({"满完课": done, "结构pp": (t-s)*(y+z)*50, "自身pp": (z-y)*(s+t)*50})
    expected = (sum(r["y"] for r in target)/len(target) - sum(r["y"] for r in base)/len(base))*100
    if abs(sum(r["结构pp"]+r["自身pp"] for r in changes) - expected) > 1e-9:
        raise ValueError("分解与总差值不一致")
    return changes


def funnel(rows):
    chains = [STEPS[:2], STEPS[2:]+["满完课", "y"]]
    result = []
    for t in (False, True):
        g = [r for r in rows if r["target"] == t]
        for chain in chains:
            prev = g
            for k in chain:
                if any(r[k] is None for r in g):
                    return None
                hit = [r for r in g if r[k]]
                both = sum(bool(r[k]) for r in prev)
                result.append({"范围": "本期" if t else "基准", "节点": k if k != "y" else "续报",
                               "达成": len(hit), "累计率": rate(len(hit), len(g)),
                               "相邻达成": both, "上一步": len(prev), "相邻率": rate(both, len(prev))})
                prev = hit
    return result


def analyze(source, subject, keyfrom, target, baseline, as_of):
    periods = [*baseline, target]
    if not all([subject, keyfrom, target, *baseline]) or not baseline or len(set(periods)) != len(periods):
        raise ValueError("项目、期次不能为空，基准和本期不得重复")
    ledger = {p: Counter() for p in periods}
    dates, orders, users = {}, {}, set()
    total = 0
    for r in source:
        total += 1
        if (r["科目"], r["keyfrom"]) != (subject, keyfrom):
            continue
        match = re.fullmatch(r"(.+?)-(\d{4}[-/]\d\d[-/]\d\d)", r["开课期数"])
        if not match:
            raise ValueError("项目期次格式异常，预期 期号-YYYY/MM/DD")
        p, expected = match.groups()
        if p not in ledger:
            continue
        day = parse_date(expected)
        if dates.setdefault(p, day) != day:
            raise ValueError("同一期号对应多个开课日")
        if day + timedelta(days=13) > as_of:
            raise ValueError("截至日未满 D13，不能用未成熟期次做正式比较")
        count = ledger[p]
        count["原始行"] += 1
        if not r["orderid"] or r["订单状态"] not in ("0", "1"):
            raise ValueError("缺少订单号或订单状态异常")
        if r["订单状态"] == "1":
            count["有效行"] += 1
            if r["是否续报"] not in ("0", "1") or bool(r["续报日期"]) != (r["是否续报"] == "1"):
                raise ValueError("有效单的续报标记与日期缺失或冲突")
            if r["是否续报"] == "1":
                count["快照续报行"] += 1
                delta = (parse_date(r["续报日期"])-parse_date(r["开课日期"])).days
                count["D0–13续报行"] += int(0 <= delta <= 13)
        if r["订单分层"] not in RANK:
            raise ValueError("未知分层，请先核实映射")
        prior = orders.get(r["orderid"])
        if prior:
            if any(prior[k] != r[k] for k in r if k != "订单分层"):
                raise ValueError("同一订单的非分层字段冲突，请回源核对")
            count["去除重复行"] += 1
            if RANK[prior["订单分层"]] <= RANK[r["订单分层"]]:
                continue
        orders[r["orderid"]] = r
    rows = []
    for r in orders.values():
        p = r["开课期数"].split("-")[0]
        c = ledger[p]
        c["唯一订单"] += 1
        if r["订单状态"] == "0":
            c["剔除无效单"] += 1
            continue
        if not r["userid"] or r["userid"] in users:
            raise ValueError("有效单用户缺失或出现多单，请先确认人数和订单口径")
        users.add(r["userid"])
        day = parse_date(r["开课日期"])
        if day != dates[p]:
            c["剔除错期开课"] += 1
            continue
        delay = (parse_date(r["续报日期"])-day).days if r["续报日期"] else None
        if delay is not None and delay < 0:
            c["开课前续报"] += 1
        if delay is not None and delay > 13:
            c["超窗续报"] += 1
        c["同期开课"] += 1
        room, account, ad = [r[k] for k in ("达人id", "账户id", "广告id")]
        for code in (room, account, ad):
            if code and (code in {"0", "-", "null", "NULL"} or re.fullmatch(r"\d+\.0+|\d+(\.\d+)?[eE][+-]?\d+", code)):
                raise ValueError("ID 发现占位符或精度损失，请核对原始文本列")
        if room and account and not ad:
            c["缺广告ID"] += 1
        if account and not room:
            c["仅账户异常"] += 1
        try:
            finish = float(r["截止结课周体验课完成率"])
        except ValueError:
            raise ValueError("结课周完成率须为 0 到 1 之间的小数") from None
        if not 0 <= finish <= 1:
            raise ValueError("结课周完成率超范围")
        y = delay is not None and 0 <= delay <= 13
        phase = ("D0–6" if delay <= 6 else "D7–9" if delay <= 9 else "D10–13") if y else "无窗内续报"
        steps = {}
        for k in STEPS:
            v = r.get(k)
            if k == "运单状态" and v == "":
                v = "0"
            steps[k] = v == "1" if v in ("0", "1") else None
        rows.append(dict(target=p==target, 期次=p, 渠道=channel(room, account),
                         达人ID=room, 账户ID=account, 广告ID=ad, y=y, 满完课=finish==1,
                         下单提前天数=(day-parse_date(r["下单日期"])).days,
                         服务城市=r.get("老师城市", ""), 组长=r.get("老师leader的ldap", ""),
                         分层=r["订单分层"], 阶段=phase, **steps))
    if any(not c["同期开课"] for c in ledger.values()):
        raise ValueError("某期无同期开课有效单，核对项目、期号和导出范围")
    if any(dates[p] >= dates[target] for p in baseline) or len(set(dates.values())) != len(dates):
        raise ValueError("基准期须早于本期，各期开课日期不能重复")
    adq = [r for r in rows if r["渠道"] == "ADQ"]
    known = [r for r in adq if r["广告ID"]]
    phase = []
    for p in periods:
        g = [r for r in rows if r["期次"] == p]
        phase.append({"期次": p, **summary(g), **{k: sum(x["阶段"] == k for x in g) for k in ("D0–6", "D7–9", "D10–13")}})
    return {"源文件行数": total, "截至日": str(as_of), "账本": ledger, "逐期": phase,
            "总体": compare(rows)[0], "渠道": compare(rows, "渠道"), "漏斗": funnel(rows),
            "单因素": {k: compare(rows, k) for k in ("达人ID", "下单提前天数", "满完课", "分层", "服务城市", "组长") if any(r[k] != "" for r in rows)},
            "账户": compare(adq, "账户ID"), "广告检索": compare(known, "账户ID", "广告ID"),
            "账户分档": bands(adq, "账户ID"), "计划分档": bands(known, "账户ID", "广告ID"),
            "账户内计划分档": {a: bands(g, "广告ID") for (a,),g in group(known,"账户ID").items()},
            "备查交叉": {"渠道×分层": compare(rows, "渠道", "分层"),
                         "账户×提前天数": compare(adq, "账户ID", "下单提前天数"),
                         "城市×分层×完课": compare(rows, "服务城市", "分层", "满完课") if any(r["服务城市"] for r in rows) else None},
            "满完课分解": effects(rows)}


def bridge(data):
    """用两个端点和三项贡献绘制矢量瀑布。"""
    if not data["满完课分解"]:
        return None
    base = data["总体"]["基准"]
    now = data["总体"]["本期"]
    s, f = data["满完课分解"]
    start, end = [r["续报单"]*100/r["有效单"] for r in (base, now)]
    delta = [s["结构pp"]+f["结构pp"], s["自身pp"], f["自身pp"]]
    levels = [start]
    for value in delta:
        levels.append(levels[-1]+value)
    low, high = min(0, *levels), max(1, *levels)
    def pos(y):
        return 350 - (y-low)*240/(high-low)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="440" viewBox="0 0 1000 440">',
           '<text x="28" y="42" font-size="25" fill="#172B4D">满完课占比与组内续报变化 · D0–13</text>']
    names = ["基准", "占比变化", "满完课组内", "未满完课组内", "本期"]
    for i,(a,b) in enumerate(zip([0]+levels[:3]+[0],levels+[end])):
        x = i*194+45
        y = pos(max(a,b))
        label = f"{b:.2f}%" if i in (0,4) else f"{b-a:+.2f}pp"
        fill = "#4A6FA5" if i in (0,4) else "#2E6B4F" if b>=a else "#C0563F"
        svg.extend([f'<rect x="{x}" y="{y}" width="134" height="{abs(pos(a)-pos(b))}" fill="{fill}"/>',
                    f'<text x="{x}" y="{y-15}" font-size="21" fill="{fill}">{escape(label)}</text>',
                    f'<text x="{x}" y="402" font-size="21">{names[i]}</text>'])
        if i<4:
            svg.append(f'<line x1="{x+134}" x2="{x+194}" y1="{pos(b)}" y2="{pos(b)}" stroke="#667788"/>')
    return "\n".join(svg+["</svg>"])


def save(result, output):
    path = Path(output).expanduser().resolve()
    base = next((p for p in ROOT.parents if (p/"scripts/reports.py").is_file()), ROOT)
    if base == path or base in path.parents or any((p/".git").exists() for p in [path,*path.parents]):
        raise ValueError("输出须位于代码仓库之外")
    path.mkdir(parents=True, exist_ok=False, mode=0o700)
    (path/"evidence.json").write_text(json.dumps(result, ensure_ascii=False, indent=2),encoding="utf-8")
    svg = bridge(result)
    if svg:
        (path/"bridge.svg").write_text(svg,encoding="utf-8")
    else:
        print("缺少共同完课分组，已跳过分解与 SVG。")
    if json.loads((path/"evidence.json").read_text(encoding="utf-8")) != result:
        raise ValueError("回读校验失败，请勿使用结果")
    print("汇总已回读。请核对账本和缺失项后再成文。")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("csv", "subject", "keyfrom", "target", "as-of", "output"):
        cli.add_argument("--"+name, required=True)
    cli.add_argument("--baseline", nargs="+", required=True)
    args = cli.parse_args()
    try:
        result = analyze(read(args.csv), args.subject, args.keyfrom, args.target,
                         args.baseline, parse_date(args.as_of))
        save(result, args.output)
        print("同期开课 D0–13", result["总体"])
    except (ValueError, OSError, csv.Error) as exc:
        cli.exit(2, ("输出目录已存在，请换一个新目录" if isinstance(exc, FileExistsError)
                     else "检查权限、路径和 UTF-8 CSV 格式" if isinstance(exc,(OSError,UnicodeError,csv.Error))
                     else str(exc)) + "\n")
