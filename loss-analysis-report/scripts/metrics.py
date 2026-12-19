"""按支付日复算。只使用标准库。禁止将明细写入代码库。"""
import csv
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

COLS = "支付时间 学科 渠道来源标识 是否退款（统一口径） 第三方退款日期 新版兑换漏斗节点 新版兑换最终状态 斑马订单编号".split()
NODES = {
    "未兑换退款":"退款", "主动兑换后退款":"退款", "被动兑换退款":"退款",
    "主动兑换成功":"成功", "被动兑换成功":"成功", "主动兑换撞库":"撞库",
    "被动兑换撞库":"撞库", "待兑换":"待兑换", "解密失败":"失败"
}
STEPS = [*range(8), 10, 14, None]
DIMENSIONS = ["版位", "达人编号", "订单级别", "实际支付金额（元）", "用户身份", "兑换入口"]


def records(path, required):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f, strict=True)
        header = rd.fieldnames or []
        if len(set(header)) != len(header) or not set(required).issubset(header):
            raise ValueError("表头重复或缺列。请对照字段表核验导出版本。")
        for n, row in enumerate(rd, 2):
            if None in row or None in row.values():
                raise ValueError(f"第 {n} 行列数异常")
            yield {k:v.strip() for k,v in row.items()}


def day(text):
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValueError("日期须为 YYYY-MM-DD，退款标记为 1 时必须有第三方退款日期") from None


def load(path, start, end, cutoff, service=None):
    if not start <= end <= cutoff:
        raise ValueError("要求开始日 ≤ 结束日 ≤ 快照日")
    rows, keys, duplicates = [], set(), 0
    for r in records(path, COLS):
        k = r["渠道来源标识"].lower()
        if r["学科"] != "英语" or "tansuo2-dy-zj" not in k or any(s in k for s in ("dr","gjb","dh","pd","hb")):
            continue
        paid = day(r["支付时间"])
        if not start <= paid <= end:
            continue
        flag, node, state = r["是否退款（统一口径）"], r["新版兑换漏斗节点"], r["新版兑换最终状态"]
        if flag not in ("0","1") or NODES.get(node) != state or (flag=="1") != (state=="退款"):
            raise ValueError("统一退款、节点或最终状态不一致，先核对漏斗版本")
        delay = None
        if flag == "1":
            refund = day(r["第三方退款日期"])
            if not paid <= refund <= cutoff:
                raise ValueError("退款日早于支付或超过快照，核对导出日期")
            delay = (refund-paid).days
        key = r["斑马订单编号"]
        if key:
            duplicates += key in keys
            keys.add(key)
        rows.append(dict(raw=r, paid=paid, delay=delay, state=state, node=node, key=key))
    if not rows:
        raise ValueError("日期范围内无英语中价常规千川支付，请检查学科与渠道")
    stats = Counter({"主表行数":len(rows), "内部单号重复超首行":duplicates})
    if service:
        sub = {}
        for s in records(service, ["orderid","是否退款","是否开课前退款"]):
            key = s["orderid"]
            if not key or key not in keys:
                continue
            if key in sub:
                raise ValueError("26871 命中键重复，不能联表。去掉 --service 后可单独核对主表")
            sub[key] = s
        for row in rows:
            s = sub.get(row["key"])
            if s is None:
                stats["无辅助记录"] += 1
                continue
            stats["已匹配"] += 1
            if row["raw"].get("用户编号") and s.get("userid") and row["raw"]["用户编号"] != s["userid"]:
                raise ValueError("关联用户标识不一致，暂停辅助分析")
            if row["delay"] is not None and s["是否退款"]=="1":
                label = {"1":"开课前","0":"非开课前"}.get(s["是否开课前退款"],"时间未知")
                stats["主辅均退款 · "+label] += 1
            elif (row["delay"] is not None) != (s["是否退款"] == "1"):
                stats["主辅退款标记差异"] += 1
        if stats["已匹配"] + stats["无辅助记录"] != len(rows):
            raise ValueError("联表行数异常")
    return rows, stats


def rate(y,n):
    return f"{y/n:.2%}" if n else "—"


def by(rows, key):
    result = defaultdict(list)
    for row in rows:
        result[key(row)].append(row)
    return result


def counted(rows, horizon):
    return sum(r["delay"] is not None and r["delay"] <= horizon for r in rows)


def daily(rows, start, end, cutoff):
    groups = by(rows,lambda r:r["paid"])
    for i in range((end-start).days+1):
        dt = start + timedelta(days=i)
        age = (cutoff-dt).days
        g = groups[dt]
        # D14+ 只统计第 15 天及以后到快照日的新增，不能与 D14 累计混读。
        vals = [counted(g,n) if g and age>=n else None for n in STEPS[:-1]]
        vals.append(counted(g,age)-counted(g,14) if g and age>14 else None)
        yield dt.isoformat(),len(g),vals


def decomposition(weeks, dim):
    groups = [by(z,lambda r:r["raw"].get(dim) or "未记录") for z in weeks]
    labels = set(groups[0])|set(groups[1])
    total, out = 0.0, []
    for key in sorted(labels):
        a,b = (g[key] for g in groups)
        u,v = counted(a,1),counted(b,1)
        effect = v/len(weeks[1])-u/len(weeks[0])
        total += effect
        mix = within = "—"
        if a and b:
            x,y = len(a)/len(weeks[0]),len(b)/len(weeks[1])
            p,q = u/len(a),v/len(b)
            mix, within = (y-x)*(p+q)/2,(q-p)*(x+y)/2
            if abs(mix+within-effect)>1e-10:
                raise ValueError("分组贡献未闭合")
        fmt = lambda a: a if isinstance(a,str) else f"{a*100:+.2f}"
        out.append([dim,key,len(a),u,rate(u,len(a)),len(b),v,rate(v,len(b)),fmt(mix),fmt(within),fmt(effect)])
    if abs(total-counted(weeks[1],1)/len(weeks[1])+counted(weeks[0],1)/len(weeks[0]))>1e-10:
        raise ValueError("总差值未闭合")
    return out


def weekly(rows,start,end,cutoff):
    # 只比较区间起点的两组完整七天。缺日、未成熟时不推断趋势。
    if (end-start).days<13 or (cutoff-start).days<14:
        return []
    if not {start+timedelta(days=i) for i in range(14)} <= {r["paid"] for r in rows}:
        return []
    return [[r for r in rows if i*7 <= (r["paid"]-start).days < (i+1)*7] for i in (0,1)]
