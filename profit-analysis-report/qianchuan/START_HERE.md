# 第一次用 Agent 做收益分析报告

这里的收益指体验课续报。想查消耗、成交成本、计划或素材，请用[投放分析模块](https://github.com/PMtfo/report-templates/tree/main/ad-analysis-report)。

| 你手里有什么 | 从哪里开始 | 能得到什么 |
|---|---|---|
| 只有链接，暂时没权限 | 第 1、2 步 | 一份有正确答案的模拟报告 |
| 有经批准的脱敏汇总表 | 第 3 步 | 本地指标草稿，供核对 |
| 要追查原因并交付 | 第 4、5 步 | 环境和数据验收通过后，由 Agent 按模板完成报告 |

## 1. 打开项目

1. 优先用能打开文件夹、读写文件和执行终端命令的桌面 Agent。把 [首页](README.md) 的指令发给它即可。只有网页聊天时，请手动下载，在获准的本地环境运行下列命令。不要把业务文件上传到普通聊天。
2. 手动下载可点 [ZIP](https://github.com/PMtfo/report-templates/archive/refs/heads/main.zip)，解压后进入 `profit-analysis-report/qianchuan`。选择“打开文件夹”，在该目录打开终端。Git 用户也可用下面两行，已有同名目录时先用新目录。

```sh
git clone https://github.com/PMtfo/report-templates.git
cd report-templates/profit-analysis-report/qianchuan
```

3. 演练只需 Python 3.9 或更高版本及临时目录写权限。没有 Python 时优先使用公司软件中心或请 IT 安装受支持的 Python 3，也可从 [Python 官网](https://www.python.org/downloads/) 获取。重开终端再查版本。ZIP 用户不需要 Git，离线步骤无需账号、内网、额外 Python 包或全局插件。

## 2. 跑第一次，看到数字才算成功

macOS / Linux 在终端逐行执行

```sh
python3 --version
python3 -X utf8 scripts/start.py --doctor
python3 -X utf8 scripts/start.py --demo
```

Windows 在 PowerShell 逐行执行

```powershell
py -3 --version
py -3 -X utf8 scripts/start.py --doctor
py -3 -X utf8 scripts/start.py --demo
```

后文用 `python3` 表示上面能运行的 Python，Windows 可换成 `py -3` 或已确认版本的 `python`。

- `--doctor` 检查仓库和本机工具线索。退出码 0 只表示仓库自检通过。命令或包存在仍须验证可用性与权限。
- `--demo` 读取[模拟表](examples/sample.csv)，打印新建的 `demo.md` 路径。用文本编辑器打开它，应看到 **基准加权续报率 17.00%、目标期 13.00%、相差 -4.00 个百分点**。临时目录可能被系统清理，请把要保留的文件另存到个人工作区。
- 两步均不联网。重复运行会生成新文件。换电脑或更新后在新文件夹重做这两步，保留旧文件夹直到核对通过。

## 3. 拿自己的汇总表试算（可跳过）

在仓库旁建一个仅本人可访问的“私有目录”，与仓库文件夹同级。复制模拟表到那里，保留表头顺序，删净示例行，填入获准使用的汇总值，另存为 UTF-8 逗号分隔 CSV。不要填账号、姓名或订单号。

一行对应同一项目、同一渠道的一个完整期次。开课日期为周一，角色填“基准”或“目标”。仅使用已去折损、已去重、已核实观察期覆盖至结课周日的汇总数。有效订单须为正整数，D13 续报单不能超过有效订单。目标恰好一期，基准至少两期，填齐目标前一个月内的全部开课期。未封板请停下，走正式流程标 partial。

样例两期基准合计 400 单、68 单续报，目标期 200 单、26 单续报。先汇总分子和分母再算基准。此处无法核验原始订单、筛选、快照或显著性。**不要把 Mario 原始明细传给 --csv。**

```sh
python3 -X utf8 scripts/start.py --csv "../私有目录/汇总.csv" --output "../私有目录/收益分析草稿.md"
```

把文件名替换成你的实际路径，保留引号。核对总数与源表。核对时保留原表，若不一致，先查日期、筛选和重复行。汇总草稿无法代替正式报告，也不会自动写入飞书。

## 4. 准备正式分析环境

**只把下面这段发给 Agent 也可以。**

> 请读本仓 AGENTS.md 和新手指南第 4 步。先只做环境盘点，不取数、不登录、不写线上文档。每项告诉我是否已验证、还缺什么、找谁申请、如何验证。把需要我确认的信息合成一条消息。

MCP 是 Agent 连接业务系统的工具接口，CLI 是终端命令，SSOT 是团队确认的口径或规范。工具名、路径和平台示例以你所在团队的登记为准。向管理员获取受控安装源，在当前 Agent 的工具设置里启用，重开会话并确认能列出需要的只读工具。禁止从网上安装同名未知包。下表中的在线核验仅在获准后执行。

| 谁来准备 | 需要什么 | Agent 如何确认 |
|---|---|---|
| 项目负责人 | 《项目周报-项目映射表》、目标期、售卖窗口、口径版本 | 用自己的飞书身份读取工作表、当前 revision、项目唯一行及包含和排除条件。在线 revision 读不到就停 |
| 工具管理员 | 团队批准的 lark-cli、内网会话、BigData MCP 与 Mario 模板 9465 的查询下载权限 | 按团队说明接入，重启 Agent 会话。确认 `lark-cli auth status` 身份及映射表可读，MCP 用 `auth_whoami` 核本人、`sqlTemplate_getDetail` 核模板，运行 Mario 只读预检。不要在预检提交查询 |
| 分析负责人 | P0 时间工具、提示词 A.5 的四份口径、A.6 归因引擎、A.7 编排入口及 Mario 预检脚本 | 请提供受控安装源、版本和本机路径。逐一打开文件并用团队测试数据验证引擎行数、闭合。缺任何必需项就暂停正式流程 |
| Agent | Python 分析包、支持中文的字体 | 在同一解释器试导入并试画中文。检查图片无缺字、文字不重叠。Pipe 仅按需对账 |
| 交付人 | 本地 HTML 或已授权的飞书目标 | 本地打开核图。写飞书、回复和关闭评论需单独授权，按块更新并回读 |

**仅在做正式分析且没有团队现成 Python 环境时**，经同意使用项目虚拟环境。依赖文件仅列通用包，团队版本约束优先。安装失败请核对公司包源，勿关闭证书校验。

macOS / Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-analysis.txt
.venv/bin/python -c "import pandas,numpy,mpmath"
.venv/bin/python -X utf8 scripts/start.py --doctor
```

Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-analysis.txt
.\.venv\Scripts\python.exe -c "import pandas,numpy,mpmath"
.\.venv\Scripts\python.exe -X utf8 scripts/start.py --doctor
```

后续分析使用同一虚拟环境。项目内不要保存订单明细。正式流程 P4 拿到授权下载的原始文件后，在受控目录用 `python3 -X utf8 scripts/start.py --check-export "../私有目录/原始.csv"` 检查 65 列、八个关键列名及行宽。该检查不打印行内容。P5 仍要核对映射筛选、去重和封板。

**给管理员的申请草稿**

> 我需要按期次做续报归因。请提供映射表只读权限、飞书 CLI 和 BigData MCP 接入说明、Mario 9465 只读查询下载权限、时间与 Mario 预检工具，以及团队口径文件、续报编排和归因引擎的受控安装源。请告知对应版本和验收样例。

## 5. 发起正式任务，检查交付

填好空白后发给 Agent，内部位置只在公司批准的环境提供。

```text
请做收益分析。渠道为____，项目简称为____，目标期及开课日为____，数据完整截至____，直播间范围为____。请列出前一个月内的基准期，按去折损有效订单加权，统一 D13。
按 AGENTS.md、完整提示词和工作流程执行。先列出需确认的参数、工具与只读范围。
仅使用已授权数据。必需项不齐就告诉我准确缺口和恢复步骤。不要套用示例条件或示例结论。
先在仓库外生成本地 HTML，回读核对后给我路径、关键证据、缺口和下一步。不要对外发送或修改线上文档。
```

Agent 可用 `python3 -X utf8 scripts/start.py --outline` 生成只含标题的 Markdown 骨架，清掉首行提示再填内容。用 `python3 -X utf8 scripts/start.py --check-outline "../私有目录/成稿.md"` 检查 Markdown 正文标题，允许一个文档总标题。只比较一至三级井号标题，不检查内容，代码示例也不要用行首井号。HTML 和飞书请直接回读最终载体。

### 交付时请核对

54 节齐全。核基准和观察窗口、行数账本、结课周快照、归因闭合、每表结论、4.1 权重图和 5.1 桥接图。遇到无法验证的结论，要求 Agent 给出缺项及其影响。不要拿标题检查通过代替数据复核。

## 遇到问题

| 现象 | 处理 |
|---|---|
| 无法读取 GitHub 或没有终端 | 手动下载 ZIP，打开解压后的项目，切换到获准的本地 Agent 或自己运行第 2 步 |
| 找不到 Python 或 scripts/start.py | 重开终端查版本。用 `ls` 或 `dir` 确认能看到 scripts，检查是否进错层级或使用了旧版 |
| 提示缺文件、断链、结果不符 | 在新文件夹重新解压完整项目。重跑第 2 步，仍失败就提供系统、Python 版本、失败步骤和脱敏错误类别 |
| CSV 失败、文件已存在 | 对照样例检查编码、表头、日期、空值和重复项。确认输出父目录存在，改用新文件名 |
| 工具已安装但看不到 | 在当前 Agent 会话核对工具清单和解释器。重开后仍无则找工具管理员核对注册位置 |
| 401、403 或业务页面空白 | 本人在官方入口核对登录、组织和只读范围。由管理员补齐权限后重做该步。不要粘贴 Cookie、令牌、带签名的链接或业务明细 |
| 只想再做一期 | 新建独立输出目录，更新目标和日期，重读映射表和数据截止点，按第 5 步再跑 |

维护者可运行 `python3 -X utf8 -m unittest discover -s tests` 复测离线流程。

## 试画本报告的图

保持完整仓库结构，在本模块目录运行。仅需 Python 3.9+。Windows 使用 `py -3`。

```sh
python3 -B -X utf8 ../../svg/render.py --input ../../svg/examples/qianchuan.json --output "../../../qianchuan-svg-01"
```

打开输出目录核对 `funnel.svg`、`weights.svg`、`bridge.svg`。核对基准 24.20%、本期 18.56%、变化 -5.64pp。这是独立的合成练习。汇总演练未提供模型。没有共同样本或模型未收敛时跳过权重图，在 4.1 记录原因。正式使用前按[公共 SVG 工具包](../../svg/README.md)把汇总放到仓库外，目录已存在就换新名。若找不到 `render.py` 或 `theme.py`，请重新下载整个报告模板仓库。
