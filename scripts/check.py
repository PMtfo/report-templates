"""离线检查公开包、四个测试套件和演练答案。"""
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote
from reports import ROOT, MODULES

def check():
    links=0
    issues=[]
    for path in ROOT.rglob("*"):
        rel=path.relative_to(ROOT)
        if set(rel.parts) & {".git","__pycache__",".venv",".pytest_cache"} or not path.is_file():
            continue
        if path.name==".DS_Store":
            continue
        if (path.is_symlink() or (path.name!=".gitignore" and path.suffix not in {".md",".py",".txt",".csv"})
                or (path.suffix==".csv" and (path.parent.name!="examples" or path.name not in {"sample.csv","service.csv"}))):
            issues.append(f"需人工核对文件 {rel}")
            continue
        content=path.read_text(encoding="utf-8")
        if re.search(r"/Users/[A-Za-z0-9_.-]+/|https?://[^/\s]*feishu\.cn/|(?:gh[pousr]_|github_pat_)[\w-]{16,}|-----BEGIN [\w ]*PRIVATE KEY-----|\b\d{13,}\b|[\w.+-]+@[\w-]+\.[a-zA-Z]+",content):
            issues.append(f"检查敏感内容 {rel}")
        if path.suffix==".md":
            for target in re.findall(r"\]\(([^)]+)\)",content):
                if target in {"<链接>","<图占位：权重图>","<图占位：桥接图>"} or target.startswith(("https://","http://","#")):
                    continue
                dest=(path.parent/unquote(target.split("#")[0])).resolve()
                links+=1
                if ROOT not in dest.parents or not dest.exists():
                    issues.append(f"断链 {rel} → {target}")
    if issues:
        sys.exit("\n".join(issues))
    print(f"本地链接 {links} 项通过。提交前仍需人工核对数据来源。",flush=True)
    args=[sys.executable,"-B","-X","utf8"]
    for key,base in MODULES.items():
        print("测试",key,flush=True)
        subprocess.run(args+["-m","unittest","discover","-s","tests"],cwd=ROOT/base,check=True)
    subprocess.run(args+["scripts/reports.py","all","--demo"],cwd=ROOT,check=True)

if __name__=="__main__":
    check()
