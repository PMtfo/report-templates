# 运行时 · AgentMD / SSOT / Skill 引用清单

> 下列宿主与个人路径只用于定位，不能代替本机核验。先读[准备步骤](../START_HERE.md)。仓库不会安装企业工具、授予账号权限或授权发布。

> 跑一份收益分析报告要引用哪些规则文件、SSOT、Skill、工具，各自职责与必读时机。
> 这是**可迁移清单**：左侧「角色」是通用名，右侧「本机路径」换成你环境的真实路径即可。
> 规则分层：用户本轮要求 > 项目/角色 AgentMD > 业务 SSOT > Skill > 模板 > 记忆。冲突时上一级覆盖下一级。

## 1. 规则分层

```text
用户本轮明确要求（含文档评论）
  > 项目 / 角色 AgentMD（身份、边界、权限底线）
    > 业务 SSOT（口径、方法、取数）
      > Skill（执行顺序、命令、验收）
        > 模板（章节结构）
          > 记忆 / 日志（历史经验）
```

## 2. AgentMD（规则文件，按需读不全量加载）

| 角色 | 本机路径 | 读什么 | 何时读 |
|---|---|---|---|
| 全局输出规则 | `~/.pi/agent/AGENTS.d/08-内容输出规则.md` | 语言、交付范式、收尾四项 + 读取依据五段、交接产物落盘 | 每轮收尾前 |
| 结果验证规则 | `~/.pi/agent/AGENTS.d/09-结果验证规则.md` | 时间上下文门禁、证据等级（E2 以下不写「已验证」）、收尾回读依据、数据分析前置分流、结构验证 12 字段 | 开工 + 收尾 |
| 工具调用规则 | `~/.pi/agent/AGENTS.d/05-工具调用规则.md` | Git/GitHub 范式（push 需明确指令、PR 可选、`G` 快捷授权）、命令超时 | 涉及 git / push 时 |
| data-assistant AgentMD | `~/agent-bootstrap/agents/data-assistant.md` | 数据助手身份、口径真源声明（含收益分析 SSOT 指针）、权限边界 | 开工 |

## 3. 业务 SSOT（口径与方法真源）

| # | 文件 | 本机路径 | 读什么 |
|---|---|---|---|
| 1 | 收益分析 SSOT（写作） | `~/agent-bootstrap/agents/data-assistant/docs/收益分析-ssot.md` | 14 条硬规则 + 结构/自身效应读法 + 必查 16 维度 |
| 2 | 数据口径 SSOT | `…/docs/数据口径-ssot.md` | 续报率剔折损、基准期 `renewal-baseline-1m`、观察期、维度展示顺序、Pipe 漏斗字段定义 |
| 3 | 千川续报分析 SSOT | `…/docs/千川续报分析-ssot.md` | keyfrom 一律查映射表、禁用短子串、直播间默认全部、5 项特有排查 |
| 4 | project-data SSOT | `…/docs/project-data-ssot.md` | 9465 项目筛选固定规则、Mario 三模板统一预取 |
| 5 | 数据分析方法 SSOT | `…/docs/数据分析方法-ssot.md` | 方法选择判据、缺列即停、引擎契约 7 类、置信度三档 |
| 6 | 数据源与取数通道 SSOT | `…/docs/数据源与取数通道-ssot.md` | Mario CSV 禁令、T-1 边界、留痕合同、失败四分类 |
| 7 | 续报进度预测口径 | `数据口径-ssot.md`「续报进度预测口径」节 | 仅当用户问「能到多少」时（本报告不预测） |

本仓内的可迁移版本：`ssot/01`（=1）、`ssot/02`（方法提炼自 2/5）、`ssot/03`（取数提炼自 6）。

## 4. Skill（执行入口）

| Skill | 本机路径 | 用途 | 关键入口 |
|---|---|---|---|
| renewal-analysis-skill | `~/Desktop/AI/数据分析/Skill/renewal-analysis-skill/SKILL.md` | 编排：Level 0–3 顺序、Step 0 范围确认、场景路由 | 读 SKILL.md |
| data-attribution-skill | `~/plugins/data-workflow/skills/data-attribution-skill/` | shift-share 引擎 | `scripts/lib/attribution.py::build_funnel_data → calculate_attribution`；CLI `run_funnel_attribution.py` |
| mario-skill | `~/plugins/data-workflow/skills/mario-skill/` | 9465 取数 | `scripts/preflight.py --template 9465`；`references/mcp-flow.md` |
| pipe-skill | `~/plugins/data-workflow/skills/pipe-skill/` | 渠道级对数（可选） | `scripts/query_pipe_board.py` |
| time-context | `~/.codex/skills/time-context/` | 权威日期 | `scripts/time_context.py resolve` |
| intranet-login | `~/.codex/skills/intranet-login/` | 内网可达 / CAS 验证 | 读 SKILL.md |
| lark-doc（lark-cli 内置） | `lark-cli skills read lark-doc` | 飞书文档写入 | `docs +update` 的 block 命令；`references/lark-doc-xml.md`（callout / rowspan / colspan / img） |
| manifest-guard | `~/.codex/skills/manifest-guard/` | 写 SSOT 前后检查 | `scripts/manifest_guard.py --root … --bounded --files …` |

## 5. 工具与 MCP

| 工具 | 名称 / 命令 | 用途 |
|---|---|---|
| BigData MCP | `bigdata-mcp-server`（`sqlTemplate_*` / `adhoc_*`） | Mario 模板取数与下载 |
| lark-cli | `lark-cli docs / sheets / drive / wiki` | 映射表、飞书文档、评论 |
| cookie-store MCP | `cookie-store_get_cookies(domain=…)` | 内网登录态（不输出原文） |
| python 栈 | pandas / numpy / mpmath / matplotlib | 分析与作图 |

## 6. 读取时机矩阵

| 阶段（见 workflow） | 必读 |
|---|---|
| P0 | time-context |
| P1 | 收益分析 SSOT §1、千川续报分析 §1/§3 |
| P2 | 全部 7 份（提示词 A 节） |
| P3 | lark-cli sheets 用法 |
| P4 | mario-skill SKILL + mcp-flow、数据源与取数通道 SSOT |
| P5 | 数据口径 SSOT（续报率 / 基准期） |
| P6 | 收益分析方法论 §3–§7、数据口径「维度展示顺序」 |
| P7 | 收益分析方法论 §8–§11、data-attribution-skill |
| P8 | 收益分析 SSOT R8/R9 |
| P9 | lark-doc XML 参考、08 输出规则 |
| P10 | 09 验证规则、manifest-guard、check_ssot_registry |
