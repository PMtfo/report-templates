"""四条路线共用的离线入口。不会读取业务 CSV 或调用网络。"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MODULES = {"ad":"ad-analysis-report", "qianchuan":"profit-analysis-report/qianchuan",
           "tencent":"profit-analysis-report/tencent","loss":"loss-analysis-report"}
ANSWERS = {"ad":["1200.00","30.00","1.33"],"qianchuan":["17.00%","13.00%","4.00"],
           "tencent":["20.00%","15.00%","-5.00pp"],"loss":["32 单","9 单","28.12%","2/14","4/14"]}


def run(key, dest):
    folder=ROOT/MODULES[key]
    for name in ("AGENTS.md","START_HERE.md","README.md"):
        if not (folder/name).is_file():
            raise ValueError(f"{key} 缺少 {name}，请下载完整 ZIP")
    exe=folder/"scripts"/("onboard.py" if key=="tencent" else "start.py")
    command=[sys.executable,"-B","-X","utf8",str(exe)]
    print("\n---",key,"---",flush=True)
    subprocess.run(command+["--doctor"],cwd=folder,check=True)
    if dest is None:
        return
    directory=key in ("loss","tencent")
    target=dest/key if directory else dest/(key+".md")
    subprocess.run(command+["--demo","--output",str(target)],cwd=folder,check=True)
    result={"loss":target/"report.md","tencent":target/"evidence.json"}.get(key,target)
    content=result.read_text(encoding="utf-8")
    if key=="tencent":
        content=json.dumps(json.loads(content),ensure_ascii=False)
    if not all(token in content for token in ANSWERS[key]):
        raise ValueError(f"{key} 演练值不匹配，请先核对模拟表和程序版本")
    print("回读通过",result,flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("module",choices=["all",*MODULES],default="all",nargs="?")
    group=ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--doctor",action="store_true")
    group.add_argument("--demo",action="store_true")
    ap.add_argument("--output",type=Path,help="演练专用，仓库外的新目录")
    args=ap.parse_args()
    if sys.version_info<(3,9):
        ap.error("请使用 Python 3.9 及以上")
    if args.doctor and args.output:
        ap.error("只检查时请移除 --output")
    dest=None
    if args.demo:
        if args.output:
            dest=args.output.expanduser().resolve()
            if ROOT==dest or ROOT in dest.parents:
                ap.error("请使用仓库外的新目录")
            dest.mkdir(parents=True,mode=0o700,exist_ok=False)
        else:
            dest=Path(tempfile.mkdtemp(prefix="report-demo-"))
    for key in MODULES if args.module=="all" else [args.module]:
        run(key,dest)
    print("\n本地检查通过。业务权限尚未验证。")
    if dest:
        print("合成演练已回读，目录",dest)


if __name__=="__main__":
    try:
        main()
    except FileExistsError:
        sys.exit("目标已存在，未覆盖。请改用新目录")
    except subprocess.CalledProcessError as e:
        sys.exit("子流程未通过，请检查上方提示。退出码 "+str(e.returncode))
    except (OSError,ValueError) as e:
        sys.exit("未完成。"+str(e))
