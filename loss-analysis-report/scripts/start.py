"""离线复算英语中价常规千川的支付队列。"""
import argparse
import csv
import shutil
import tempfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
from charts import charts
from metrics import STEPS, DIMENSIONS, counted, daily, day, decomposition, load, rate, weekly

ROOT=Path(__file__).resolve().parents[1]
SAMPLE=ROOT/"examples"/"sample.csv"


def write_csv(path, rows):
    with path.open("x",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        for row in rows:
            writer.writerow(["'"+v if isinstance(v,str) and v.startswith(("=","+","-","@")) and
                             not v[1:].replace(".","",1).isdigit() else v for v in row])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo",action="store_true")
    mode.add_argument("--doctor",action="store_true")
    mode.add_argument("--csv",type=Path)
    p.add_argument("--service",type=Path)
    p.add_argument("--start",type=day)
    p.add_argument("--end",type=day)
    p.add_argument("--cutoff",type=day)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if not a.csv and any([a.start,a.end,a.cutoff,a.service]):
        p.error("正式参数只适用于 --csv")
    if a.doctor:
        for name in ("README.md","START_HERE.md","AGENTS.md","examples/sample.csv",
                     "examples/service.csv","templates/折损分析报告-模板.md",
                     "workflow/完整流程.md","ssot/口径.md","references/字段.md",
                     "prompts/折损分析报告-提示词.md"):
            if not (ROOT/name).is_file():
                raise ValueError("缺少 "+name+"，请重新解压完整项目")
        print("本地结构通过。lark-cli", "已发现" if shutil.which("lark-cli") else "未发现",
              "。需单独核对映射、Mario 导出权限和飞书编辑权限。")
        return
    if a.demo:
        a.csv=SAMPLE
        a.service=ROOT/"examples"/"service.csv"
        a.start,a.end,a.cutoff=map(day,["2025-01-01","2025-01-16","2025-01-16"])
    elif not (a.start and a.end and a.cutoff):
        p.error("正式 CSV 需要 --start、--end、--cutoff")
    rows,ledger=load(a.csv,a.start,a.end,a.cutoff,a.service)
    groups=Counter(r["state"] for r in rows)
    nodes=Counter(r["node"] for r in rows)
    refunds=groups["退款"]
    if sum(groups.values())!=len(rows) or sum(v for k,v in nodes.items() if "退款" in k)!=refunds:
        raise ValueError("状态合计或退款链路不闭合")
    series=list(daily(rows,a.start,a.end,a.cutoff))
    weeks=weekly(rows,a.start,a.end,a.cutoff)
    mix=[["维度","分组","首周单","首周退","首周率","次周单","次周退","次周率","结构pp","组内pp","净贡献pp"]]
    demo=a.csv.resolve()==SAMPLE.resolve()
    title="模拟演练" if demo else "原表复算草稿"
    lines=["# 折损分析｜"+title,"",f"支付 {a.start} 至 {a.end}，快照 {a.cutoff}。",
           f"支付 {len(rows)} 单，退款 {refunds} 单，快照退款率 {rate(refunds,len(rows))}。",
           "", "## 折损构成", "", "|互斥状态|行数|占支付|","|---|---:|---:|"]
    for label in ("成功","退款","撞库","待兑换","失败"):
        lines.append(f"|{label}|{groups[label]}|{rate(groups[label],len(rows))}|")
    lines+=["","## 兑换链路","","|节点|行数|占支付|","|---|---:|---:|"]
    for label,n in sorted(nodes.items()):
        lines.append(f"|{label}|{n}|{rate(n,len(rows))}|")
    lines+=["","## 同窗比较",""]
    if weeks:
        for i,g in enumerate(weeks):
            c=counted(g,1)
            lines.append(f"- 第 {i+1} 周至支付次日 {c}/{len(g)}，退款率 {rate(c,len(g))}。")
        for dim in DIMENSIONS:
            if dim in rows[0]["raw"]:
                mix.extend(decomposition(weeks,dim))
        for k in ("未兑换退款","主动兑换后退款","被动兑换退款"):
            nums=[counted([r for r in z if r["node"]==k],1) for z in weeks]
            delta=100*(nums[1]/len(weeks[1])-nums[0]/len(weeks[0]))
            lines.append(f"- {k}占支付比例变化 {delta:+.2f}pp。")
    else:
        lines.append("起始两周缺日或次日观察期不足，暂停周间比较。")
    images = charts(series, a.cutoff, demo)
    for name in sorted(images, key=lambda key: not key.startswith("trend")):
        caption = "每日趋势" if name.startswith("trend") else "支付队列"
        lines.extend(["", f"![{caption}]({name}.svg)"])
    lines+=["","## 校验",""]
    lines += [f"- {key} {v} 行" for key,v in ledger.items()]
    lines+=["","空格和横杠不补零。结构表按维度分别解释同一个差额。请逐项验证异常后再形成正式结论。"]
    doc="\n".join(lines)+"\n"
    if demo and (len(rows),refunds)!=(32,9):
        raise ValueError("样例答案异常")
    if a.output:
        out=a.output.resolve()
        parent=next((r for r in ROOT.parents if (r/"scripts/reports.py").exists()),ROOT)
        if out==parent or parent in out.parents:
            raise ValueError("输出请放在仓库外的新目录")
        out.mkdir(mode=0o700,parents=True,exist_ok=False)
    else:
        out=Path(tempfile.mkdtemp(prefix="loss-"))
    for name,svg in images.items():
        ET.fromstring(svg)
        (out/(name+".svg")).write_text(svg,encoding="utf-8")
    write_csv(out/"daily.csv",[["支付日","支付单",*["D"+str(i) if i is not None else "D14+新增" for i in STEPS]]]+
              [[d,n,*["—" if j is None else rate(j,n) for j in v]] for d,n,v in series])
    if len(mix)>1:
        write_csv(out/"structure.csv",mix)
    (out/"report.md").write_text(doc,encoding="utf-8")
    if (out/"report.md").read_text(encoding="utf-8")!=doc:
        raise ValueError("回读失败")
    print(title,lines[3],out/"report.md")


if __name__=="__main__":
    try:
        main()
    except FileExistsError:
        raise SystemExit("目标已存在，改用新目录，不覆盖")
    except (OSError,UnicodeError,csv.Error):
        raise SystemExit("请核对文件路径、读写权限及 CSV 的 UTF-8 编码")
    except ValueError as e:
        raise SystemExit(str(e))
