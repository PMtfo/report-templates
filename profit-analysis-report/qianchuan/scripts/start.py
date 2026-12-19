"""离线入门。只使用 Python 标准库，不取数或发布。"""
import argparse
import csv
import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

try:
    import summary
    from summary import InputError
except ImportError:
    sys.exit("缺少配套脚本，请重新解压完整项目，不要只复制 start.py")

CHECKS = ["validate_repo.py"]

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples/sample.csv"
TEMPLATE = ROOT / "templates" / (summary.TITLE + "报告-模板.md")


def doctor():
    print("Python", sys.version.split()[0])
    for command, usage in (("git", "ZIP 用户可跳过"), ("lark-cli", "正式读取映射表需要")):
        state = "已找到，权限未验证" if shutil.which(command) else "未找到，请查入门指南"
        print(command, state, usage)
    for package in summary.MODULES:
        state = "已发现，仍需试导入" if importlib.util.find_spec(package) else "缺少，请查 requirements-analysis.txt"
        print(package, state)
    print("正式环境未验证。请按 START_HERE.md 第 4 步逐项确认。")
    for item in summary.MANUAL:
        print("  [待核验]", item)
    sys.stdout.flush()
    for script in CHECKS:
        command = [sys.executable, "-X", "utf8", str(ROOT / "scripts" / script)]
        code = subprocess.run(command).returncode
        if code:
            raise InputError("仓库自检失败，请重新解压完整项目或检查所列文件")
    print("仅仓库自检通过。请继续演练，正式权限另查。")


def headings(text):
    return [s.rstrip() for s in text.splitlines() if re.match(r"^#{1,3} ", s)]


def outline():
    lines = headings(TEMPLATE.read_text(encoding="utf-8"))
    if summary.FIRST not in lines:
        raise InputError("模板缺少首章，请重新获取完整模板")
    return lines[lines.index(summary.FIRST):]


def check_outline(path):
    expected = outline()
    actual = headings(path.read_text(encoding="utf-8-sig"))
    if actual and actual[0].startswith("# ") and actual[0] != expected[0]:
        actual = actual[1:]  # 允许一个文档标题
    if actual != expected:
        i = next((i for i, pair in enumerate(zip(expected, actual))
                  if pair[0] != pair[1]), min(len(expected), len(actual)))
        want = expected[i] if i < len(expected) else "文档结束"
        raise InputError(f"第 {i+1} 个正文标题不匹配，应为 {want}。请核对顺序、层级和缺项")
    print(f"标题顺序与模板一致（{len(expected)} 项）。未检查正文、图表、数据和结论。")


def build_report(path, demo):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        if next(reader, None) != summary.HEADER:
            raise InputError("请按 examples/sample.csv 的列名和顺序提供 UTF-8 汇总表")
        rows = []
        for row in reader:
            if len(row) != len(summary.HEADER) or any(not v.strip() for v in row):
                raise InputError(f"第 {reader.line_num} 行缺值或列数不符，请核对来源，勿补零")
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", row[0]):
                raise InputError(f"第 {reader.line_num} 行日期请用 YYYY-MM-DD")
            rows.append(row)
    if not rows:
        raise InputError("汇总表无数据行")
    kind = "模拟演练" if demo else "本地汇总草稿"
    return [f"# {summary.TITLE}｜{kind}", "", "> 仅供核对，未经正式取数和完整流程验收。", "",
            *summary.summarize(rows), "", "来源为" + ("仓内模拟 CSV" if demo else "用户提供的汇总 CSV") + "。"]


def write_new(lines, path, filename):
    if path is None:
        path = Path(tempfile.mkdtemp(prefix="profit-analysis-report-")) / filename
    base = next((p for p in ROOT.parents if (p / "scripts" / "reports.py").is_file()), ROOT)
    if path.suffix.lower() != ".md" or base in path.resolve().parents:
        raise InputError("请选择仓库外的新 .md 文件，避免将数据带入代码库")
    text = "\n".join(lines) + "\n"
    with path.open("x", encoding="utf-8") as f:
        f.write(text)
    if path.read_text(encoding="utf-8") != text:
        raise InputError("文件写后回读不一致，请检查磁盘")
    print("已生成并回读", path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--doctor", action="store_true", help="检查本机工具线索与仓库，不检查账号")
    group.add_argument("--demo", action="store_true", help="运行模拟演练（默认）")
    group.add_argument("--csv", type=Path, help="使用与样例同结构的汇总 CSV")
    group.add_argument("--outline", action="store_true", help="从模板提取空白 Markdown 骨架")
    group.add_argument("--check-outline", type=Path, help="仅核对 Markdown 标题")
    group.add_argument("--check-export", type=Path, help="仅检查 Mario 原始 CSV 结构")
    parser.add_argument("--output", type=Path, help="仓库外的新 .md 文件，默认使用临时目录")
    args = parser.parse_args()
    if sys.version_info < (3, 9):
        parser.error("需要 Python 3.9 或更高版本")
    if args.output and (args.doctor or args.check_outline or args.check_export):
        parser.error("检查模式不写文件，请移除 --output")
    if args.doctor:
        doctor()
    elif args.check_outline:
        check_outline(args.check_outline)
    elif args.check_export:
        with args.check_export.open(encoding="utf-8-sig", newline="") as f:
            summary.check_export(csv.reader(f, strict=True))
    elif args.outline:
        write_new(["待填写，未验收。\n", *[h + "\n" for h in outline()]], args.output, "outline.md")
    else:
        path = args.csv or SAMPLE
        demo = path.resolve() == SAMPLE.resolve()
        report = build_report(path, demo)
        write_new(report, args.output, "demo.md" if demo else "draft.md")
        if demo:
            print(report[4])


if __name__ == "__main__":
    try:
        main()
    except FileExistsError:
        sys.exit("未覆盖已有文件，请改用新文件名")
    except (UnicodeError, csv.Error):
        sys.exit("请另存为 UTF-8 逗号分隔的 CSV 或 UTF-8 Markdown，并检查引号")
    except OSError:
        sys.exit("文件读写失败，请检查路径、父目录和权限")
    except InputError as exc:
        sys.exit("未通过。" + str(exc))
    except ValueError:
        sys.exit("日期无效，请检查年月日")
