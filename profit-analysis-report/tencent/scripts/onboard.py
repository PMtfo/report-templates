"""离线新手入口，不访问网络和真实数据。"""
import argparse
import shutil
import sys
from datetime import date, timedelta
import csv
try:
    import analyze as module
except ImportError:
    sys.exit("缺少 scripts/analyze.py，请重新解压完整目录")

REQUIRED = ("AGENTS.md", "README.md", "START_HERE.md", "scripts/analyze.py",
            "templates/report.md", "prompts/run.md", "references/tools.md",
            "workflow/process.md", "ssot/01-scope.md", "ssot/02-analysis.md",
            "ssot/03-tools.md", "tests/test_tencent.py", "examples/README.md")


def demo_rows():
    for p, n, renewals in [("A", 20, 6), ("B", 30, 4), ("C", 40, 6)]:
        day = date(2099, 1, 1) + timedelta(days=7 * "ABC".index(p))
        for i in range(n):
            room = "ROOM-EXAMPLE" if i < n-2 else ""
            acct = "ACCT-EXAMPLE" if i < n-5 else ""
            ad = ("AD-SMALL" if i < 5 else "AD-SECOND") if acct else ""
            r = dict(zip(module.FIELDS, [
                "演练", "demo", p+"-"+day.strftime("%Y/%m/%d"), str(day),
                str(day-timedelta(days=3+i%6)), f"order-{p}-{i}", f"user-{p}-{i}", "1",
                str(int(i < renewals)), str(day+timedelta(days=i%14)) if i < renewals else "",
                room, acct, ad, "SABC"[i%4], "1" if i%3 else "0.5"]))
            r.update({k: "1" for k in module.STEPS})
            r.update(老师城市="演练城市", 老师leader的ldap="demo-team")
            yield r


def doctor():
    if sys.version_info < (3, 9):
        raise ValueError("需要 Python 3.9 或更高版本")
    missing = [p for p in REQUIRED if not (module.ROOT/p).is_file()]
    if missing:
        raise ValueError("缺文件，请重新解压完整目录 " + "、".join(missing))
    print("Python", sys.version.split()[0], "本地文件检查通过")
    for name in ("git", "lark-cli"):
        print(name, "已找到，权限未验证" if shutil.which(name) else "未找到，离线分析可跳过")
    print("正式数据、导出和文档权限未验证。")


def simulate(output):
    rows = list(demo_rows())
    result = module.analyze(rows, "演练", "demo", "C", ["A","B"], date(2099,2,10))
    if result["总体"]["差值"] != "-5.00pp":
        raise ValueError("模拟值不匹配，请核对版本")
    result["数据标记"] = "合成演练，禁止业务使用"
    print(result["数据标记"], result["总体"])
    if output:
        module.save(result,output)
        with (module.Path(output).expanduser()/"synthetic.csv").open("x", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print("演练文件 synthetic.csv、evidence.json 和 bridge.svg 已生成")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    task = parser.add_mutually_exclusive_group(required=True)
    task.add_argument("--doctor", action="store_true")
    task.add_argument("--demo", action="store_true")
    parser.add_argument("--output", help="仅演练使用，指定仓库外尚不存在的新目录")
    args = parser.parse_args()
    if args.doctor and args.output:
        parser.error("--output 仅用于 --demo")
    try:
        doctor()
        if args.demo:
            simulate(args.output)
    except (ValueError,OSError) as exc:
        parser.exit(2, ("请使用可写且不存在的新目录" if isinstance(exc,OSError) else str(exc))+"\n")
