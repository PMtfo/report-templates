# 03 · 取数入口与工具数据源 SSOT

> 本文件回答：做一份收益分析报告，**数据从哪取、用什么工具、登录态怎么来、取不到时怎么处置**。
> 口径级禁令的集中正文在 `数据源与取数通道-ssot.md`（指针见 §6）；本文件只放收益分析实际用到的入口与边界。

## 变更日志（写入溯源，勿手删）

| 时间 | 写入端 | 变更摘要 |
|---|---|---|
| 2026-12-18T02:37+08:00 | codex | 标明历史筛选示例与运行时核验边界 |
| 2026-12-18T02:30+08:00 | pi | 创建：从 1130 期实战提炼。Mario 9465 取数链、项目映射表读取、Pipe 对数边界、BigData MCP 工具名、lark-cli 文档写入链、可用字段清单与缺口 |

## 1. 数据流总览

```text
飞书《项目周报-项目映射表》(revision 现场回读)
        │ keyfrom 包含/排除表达式
        ▼
Mario SQL 模板 9465 ──► BigData MCP ──► CSV (convertToExcel=false)
        │                                │
        │ keyfrom 筛选 + 去折损 + D13 封板
        ▼                                ▼
   本地 pandas 分析  ◄──────────────  valid*.pkl
        │
        ├─► data-attribution-skill (shift-share / 漏斗)
        ├─► matplotlib (权重图 / 桥接图)
        └─► lark-cli docs +update ──► 飞书文档（block 级写入 + 回读）
```

## 2. 主数据源：Mario 模板 9465

| 项 | 值 |
|---|---|
| 模板 ID | `9465` |
| 名称 | 抖音体验课购买明细（含千川和信息流） |
| 引擎 / catalog | Spark / `hive_f04` / `default` |
| 参数 | `dt1`（购买日期·开始）、`dt2`（购买日期·结束）；`operator` 置空（保留默认「昨天」会静默回退 T-1） |
| 返回 | 65 列；一行 = 一笔订单（含退款单） |
| 下载 | `adhoc_getQueryDownloadUrl(queryId, convertToExcel=false)` → CSV；**禁止 XLSX** |
| 耗时 | 5–40 分钟（实测 10-19~11-30 窗口 66,724 行约 40 分钟） |
| 维护窗口 | 23:00–08:00 `sqlTemplate_run` 必失败，直接走 `adhoc_submitQuery` 降级（渲染 `getDetail.sqlCode`，去 SET 语句） |

### 2.1 取数步骤（BigData MCP）

```text
1. sqlTemplate_getDetail(templateId=9465)          → 取 paramsDefaultValue / sqlCode
2. sqlTemplate_run(templateId=9465, runName, params) → queryId
3. adhoc_getQueryResult(queryId, timeoutSeconds)    → 轮询 status=就绪
4. adhoc_getQueryDownloadUrl(queryId, convertToExcel=false) → URL
5. curl -sL <URL> -o douyin_9465.csv
```

- `sqlTemplate_run` 返回「模板已提交运行」即成功；**不重复提交**同一窗口。
- 预检：`python3 <mario-skill>/scripts/preflight.py --template 9465`（只读，不提交不下载）。
- `adhoc_getQueryResult` 单次 `timeoutSeconds ≤ 20`，否则 MCP 客户端 30s 超时。

### 2.2 购买日期窗口

覆盖目标期次 + 基准期全部售卖窗口。实测 1130 期：`dt1=2026-10-19, dt2=2026-11-30`（覆盖 326–331 六期）。

### 2.3 可用字段（65 列，按分析用途分组）

| 组 | 字段 |
|---|---|
| 主键 | `orderid` `parent_orderid` `userid` `外部订单ID` |
| 时间 | `pay_dt` `下单时间` `下单hour` `下单星期几` `开课期数`(格式 `<N>-YYYY/MM/DD`) `开课日期` `续报日期` `退款时间` `发货时间` |
| 渠道 | `三级渠道` `科目` `keyfrom` `ad_channel` `版位` `达人ID` `直播间名称` `下单店铺` |
| 兑换 | `是否兑换码链路` `兑换方式`(主动/被动) `兑换入口`(小程序主动/斑马主动/被动) |
| 订单 | `订单状态`(1=有效) `支付金额` `goods_id` `skuid` `sku_name` |
| 履约 | `是否填地址` `运单状态` `是否激活` `是否加老师微信` `是否参课` `是否完课` `截止目前体验课完成率` `截止结课周体验课完成率` |
| 续报 | `是否续报` |
| 用户 | `购课标签`(新老) `级别`(S1/S2/S3) `年龄` `城市` `城市级别` `收货城市` `收货城市级别` `手机厂商` `手机型号` `设备价格`(非空率≈50%) |
| 销售 | `服务模式`(深度/服务) `老师ldap` `老师leader的ldap` `老师城市` `订单分层`(SABC) |
| 中价 | `中价级别` `中价类型` |

### 2.4 已知字段缺口

| 缺什么 | 影响 | 处置 |
|---|---|---|
| 投放账户 ID / 计划 ID / adgroupid | 账户级归因做不了 | 另接 ADAM / 千川 API；报告中显式写「本期不做」 |
| 日级参课明细 | 逐日漏斗做不了 | 用「完成率分档 + 续报 D+ 累计」双代理 |
| 组织变更记录 | 「某城市为什么退出」无法回答 | 写「缺失，不推断」，需 HR/排班侧 |

## 3. 项目映射表（keyfrom 真源）

| 项 | 值 |
|---|---|
| 名称 | 《项目周报-项目映射表》 |
| 类型 | 飞书电子表格（sheet） |
| 千川 sheet_id | `<千川 sheet_id>` |
| 腾讯 sheet_id | `<腾讯 sheet_id>` |
| 关键列 | `简称`(项目名真源) `keyfrom`(包含/排除表达式) `pipe路径` `客单价` `负责人` |

### 3.1 读取链（lark-cli）

```bash
lark-cli wiki +node-get --node-token "<wiki URL>"            # obj_type=sheet, obj_token
lark-cli sheets +workbook-info --spreadsheet-token <token>   # sheets[] 含 sheet_id
lark-cli sheets +csv-get --spreadsheet-token <token> --sheet-id <千川 sheet_id> --range "A1:AH38"
# 回读 revision：workbook-info 返回 revision 字段；每次以线上返回为准，不复用历史
```

以下是英语中价历史示例。请替换成本次项目行的实际条件。
```text
英语学科且包含 tansuo2-dy-zj
不包含 dr、gjb、dh、pd、hb
```

## 4. 渠道级对数（可选）：Pipe 看板

| 项 | 值 |
|---|---|
| 看板 | `pipe-市场运营-电商直播` `<获授权的看板 ID>` / `运营策略-体验课-基础学科双周课` `<获授权的看板 ID>` |
| 入口 | `python3 <pipe-skill>/scripts/query_pipe_board.py --board <key>` 或 opencli |
| 登录态 | cookie-store `<团队 Pipe 域名>`（SESS_V2）；401 → 先走 intranet-login |
| 边界 | `buy_season_rate` **未剔折损**，只用于与订单级口径对账，不作分析结论 |

## 5. 工具清单

| 工具 | 用途 | 关键命令 / 入口 | 边界 |
|---|---|---|---|
| **BigData MCP** (`bigdata-mcp-server`) | Mario 模板取数、下载 | `sqlTemplate_getDetail` / `sqlTemplate_run` / `adhoc_getQueryResult` / `adhoc_getQueryDownloadUrl` / `adhoc_submitQuery` | 只读 DQL；`adhoc_getQueryResult` 只返前 100 行，全量必须下载 |
| **lark-cli** | 读映射表、写飞书文档、评论 | `sheets +csv-get` / `docs +fetch --detail with-ids` / `docs +update --command block_replace\|block_insert_after\|block_move_after\|str_replace` / `drive +list-comments` `+add-reply` `+resolve-comment` | 写后必 `+fetch` 回读；**禁用 `overwrite`**（丢评论与用户改动）；单次 `block_replace` 后旧 block-id 失效 |
| **data-attribution-skill** | shift-share 引擎 | `scripts/lib/attribution.py::build_funnel_data` → `calculate_attribution`；CLI `run_funnel_attribution.py` | fail-fast 契约 7 类；`Σ(total_effect)` 必须闭合 |
| **renewal-analysis-skill** | 编排入口 | `~/Desktop/AI/数据分析/Skill/renewal-analysis-skill/SKILL.md` | 只定义顺序与每步读哪份口径 |
| **matplotlib** | 权重图 / 桥接图 | 中文字体 `/System/Library/Fonts/Hiragino Sans GB.ttc`；负号用 ASCII `-`（U+2212 缺字形） | 保存前用 renderer 检查文本越界/重叠 |
| **manifest-guard** | 写 SSOT 前后检查 | `manifest_guard.py --root <docs> --bounded --files <ssot>` | `--latest-requirement` 传摘要会与正文报 conflict（误报），判定 `latest_requirement_wins` 即可 |
| **check_ssot_registry** | SSOT 四道登记 | `~/.pi/agent/scripts/check_ssot_registry.py --json` | 退出码 0 = 齐全 |
| **cookie-store MCP** | 内网登录态 | `cookie-store_get_cookies(domain=…)` | 不把 cookie 原文输出或写入文档 |
| **intranet-login** | 内网可达性 / CAS 验证 | `~/.codex/skills/intranet-login/` | 有效会话不打开浏览器 |

## 6. 口径级禁令（指针）

以下正文在 `agent-bootstrap/agents/data-assistant/docs/数据源与取数通道-ssot.md`，本文件只列条目：

- Mario 下载统一 CSV（`convertToExcel=false`）；禁止回退 XLSX。
- T-1 / 日期边界；非 T-1 须报窗口限制。
- 取数参数留痕（模板 ID、参数、queryId、runName、行数、最早/最晚日期）。
- 失败四分类：`BLOCKED_AUTH` / `BLOCKED_CONFIG` / `WAITING_UPSTREAM` / `FAILED_READBACK`。
- 跨源串联不混口径（Mario 订单级 ≠ Pipe 看板级）。

## 7. 失败处置表

| 现象 | 归类 | 处置 |
|---|---|---|
| `sqlTemplate_run` 返回「模板运行失败: null」 | WAITING_UPSTREAM | 不重复提交；走 `adhoc_submitQuery` 降级（渲染 sqlCode） |
| 23:00–08:00 提交 | WAITING_UPSTREAM | 直接走降级，不重试 |
| `adhoc_getQueryDownloadUrl` 返回 HINT「尚未完成」 | WAITING_UPSTREAM | 继续轮询 `getQueryResult` 直到 `就绪` |
| 预检 401/403 | BLOCKED_AUTH | 先 intranet-login / cookie-store 刷新 |
| 预检工具未登记 | BLOCKED_CONFIG | 检查 MCP 注册；不凭「面板没显示」判缺失 |
| `docs +update` 的 block-id 报 not found | — | 每次 `block_replace` 后重新 `+fetch --detail with-ids` 取新 id |
| Pipe 401 | BLOCKED_AUTH | 不阻塞主链路（Pipe 只作可选对数），报告标注「未对账」 |
