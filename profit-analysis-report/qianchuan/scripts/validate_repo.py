#!/usr/bin/env python3
"""仓库结构 / 占位符 / 敏感信息 / 章节完整性自检。退出码 0 = 通过。"""
import os, re, sys, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = [
    "AGENTS.md",
    "START_HERE.md",
    "scripts/start.py",
    "scripts/summary.py",
    "examples/sample.csv",
    "tests/test_start.py",
    "requirements-analysis.txt",
    "README.md", "CHANGELOG.md",
    "ssot/01-收益分析-SSOT.md", "ssot/02-收益分析方法论-SSOT.md", "ssot/03-取数入口与工具-SSOT.md",
    "templates/收益分析报告-模板.md",
    "prompts/收益分析报告-提示词.md",
    "workflow/完整流程.md",
    "references/agentmd-引用清单.md", "references/API-接口清单.md", "references/工具与数据源.md",
]
# 模板 54 个章节标题（与飞书模板一致）
TEMPLATE_HEADINGS = [
 "# 1. 整体续报","## 1.1 逐期总览","## 1.2 漏斗总览","# 2. 各维度续报","## 2.1 流量维度","### 直播间",
 "### 广告账户","### 广告计划","### 流量版位","## 2.2 订单维度","### 兑换方式（主动 vs 被动）","### 兑换入口",
 "### 订单金额","### 订单时间","## 2.3 用户维度","### 购课标签（新/老用户）","### 用户级别（S1/S2/S3）",
 "### 用户年龄","### 用户地域（城市级别）","### 用户设备","## 2.4 销售维度","### 服务模式","### 服务地域",
 "### 服务销售（leader 级）","### SABC 占比","# 3. 交叉分析","## 3.1 问题项罗列","## 3.2 共线性排查",
 "## 3.3 二维交叉分析","### ① 服务地域 × 完课","### ② 服务地域 × 级别","### ③ 服务地域 × SABC",
 "### ④ 直播间 × 兑换入口","### ⑤ 服务地域 × 下单时段","### ⑥ 服务地域 × 购课标签","### ⑦ 直播间 × 服务地域",
 "## 3.4 三维交叉分析","## 3.5 放弃的交叉组合","# 4. 归因分析","## 4.1 多维度权重图","## 4.2 自身效应分析",
 "## 4.3 结构效应分析","## 4.4 问题归因","### 4.4.1 确定性结论","### 4.4.2 无确定结论的假设","### 4.4.3 异常事件排查",
 "## 4.5 P0 - P1 - P2优先级","## 4.5 P0 - P1 - P2 优先级","# 5. 建议&Todo","## 5.1 结论汇总与建议","## 5.2 Todo 清单","# 6. 附录",
 "## 6.1 数据源说明","## 6.2 口径说明","## 6.3 置信度说明",
]
SENSITIVE = {
 "ldap_like": re.compile(r"(?<![\"\w])(?!(?:tansuo2?|ren13|dt1|dt2|pay_dt|buy_num|buy_season_rate|run_dt|is_bundled|start_class_dt|adgroupid|accountid|skuid|goods_id)\b)[a-z]{3,}\d{2}[a-z]{0,4}(?![\"\w])"),
 "feishu_file_token": re.compile(r"feishu\.cn/file/[A-Za-z0-9]+"),
 "webhook": re.compile(r"qyapi\.weixin\.qq\.com"),
 "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
 "queryId_digits": re.compile(r"queryId[` ]*\d{5,}"),
 "abs_home_path": re.compile(r"/Users/[A-Za-z0-9_]+/"),
 "raw_board_id": re.compile(r"\b[0-9]{15,}\b"),
 "named_ldap": re.compile(r"LDAP `[a-zA-Z0-9_.-]+`"),
 "docz": re.compile(r"docz\.zhenguanyu\.com/"),
}

def rd(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f: return f.read()

errs, warns = [], []
for p in REQUIRED:
    if not os.path.isfile(os.path.join(ROOT, p)): errs.append(f"缺文件 {p}")

# 模板章节
if os.path.isfile(os.path.join(ROOT, "templates/收益分析报告-模板.md")):
    t = rd("templates/收益分析报告-模板.md")
    heads = set(re.findall(r"^#{1,3} .+$", t, re.M))
    for h in TEMPLATE_HEADINGS:
        if h.startswith("## 4.5 "): continue
        if h not in heads: errs.append(f"模板缺章节 {h}")
    if not ({"## 4.5 P0 - P1 - P2优先级","## 4.5 P0 - P1 - P2 优先级"} & heads): errs.append("模板缺章节 4.5")

# SSOT 14 条
if os.path.isfile(os.path.join(ROOT, "ssot/01-收益分析-SSOT.md")):
    s1 = rd("ssot/01-收益分析-SSOT.md")
    for i in range(1, 15):
        if f"### R{i} " not in s1: errs.append(f"SSOT01 缺 R{i}")
    if "[rule:" not in s1: warns.append("SSOT01 无 [rule:…] 标记")

# 敏感信息（全仓 .md）
for dp, dirs, fs in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in {".git", ".venv", "__pycache__"}]
    for fn in fs:
        if not fn.endswith(".md"): continue
        p = os.path.join(dp, fn); rel = os.path.relpath(p, ROOT)
        try: txt = open(p, encoding="utf-8").read()
        except: continue
        for name, pat in SENSITIVE.items():
            m = pat.findall(txt)
            if m: errs.append(f"{rel}: 疑似敏感 {name}")

# 断链（相对链接）
for dp, dirs, fs in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in {".git", ".venv", "__pycache__"}]
    for fn in fs:
        if not fn.endswith(".md"): continue
        p = os.path.join(dp, fn); txt = open(p, encoding="utf-8").read()
        for link in re.findall(r"\]\((?!https?://|mailto:|#|<)([^)#]+)", txt):
            if not os.path.exists(os.path.normpath(os.path.join(dp, link))):
                errs.append(f"{os.path.relpath(p, ROOT)}: 断链 {link}")

print(json.dumps({"errors": errs, "warnings": warns}, ensure_ascii=False, indent=1))
print("PASS" if not errs else f"FAIL ({len(errs)})")
sys.exit(0 if not errs else 1)
