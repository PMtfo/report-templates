# API 接口清单

> 收益分析报告会用到的全部接口 / 模板 / 工具调用，按数据流顺序。
> 原则：**只读查询**；写操作（文档写入、评论回复）走各自工具的受控命令；凭证不落文档。

## 1. BigData MCP（`bigdata-mcp-server`）—— Mario 取数

| 工具 | 入参 | 出参 | 用途 | 边界 |
|---|---|---|---|---|
| `sqlTemplate_getDetail` | `templateId` | `data.paramsDefaultValue[]`（name / aliasName / operator / value）、`sqlCode`、`columnAliases[]`、`dataBaseType`/`catalog`/`database` | 取模板参数定义与 SQL | 只读 |
| `sqlTemplate_run` | `templateId`, `runName`, `params[]` | `queryId` | 提交运行 | **`operator` 置空**，`value` 填绝对日期；同窗口只提交一次 |
| `adhoc_getQueryResult` | `queryId`, `timeoutSeconds`（≤20） | `status`（就绪/运行中/失败/取消）、`rows`（前 100）、`rowCount`、`notFull` | 轮询 | 只返前 100 行，全量必须下载 |
| `adhoc_getQueryDownloadUrl` | `queryId`, `convertToExcel=false` | 下载 URL（10 分钟有效） | 下载 CSV | 未就绪返回 `status=HINT` |
| `adhoc_submitQuery` | `sql`（渲染后 DQL）, `engine`, `catalog`, `database` | `queryId` | 维护窗口降级 | 去 SET 语句；只 DQL |
| `adhoc_getQueryInfo` | `queryId` | SQL / 状态 / 提交时间 | 审计 | 只读 |
| `adhoc_cancelQuery` | `queryId` | — | 取消误提交 | — |
| `adhoc_getUserQueries` | `page`, `callerSystem=BIGDATA_MCP` | 查询列表 | 找回已受理查询 | 只读 |
| `auth_whoami` | — | LDAP 身份 | 首次连接确认身份 | 不是用户本人 → 停 |

**模板 9465 元数据**

| 项 | 值 |
|---|---|
| 名称 | 抖音体验课购买明细（含千川和信息流） |
| 参数 | `dt1`（购买日期·开始）/ `dt2`（购买日期·结束），均 required |
| 默认 operator | 「昨天」→ **必须覆盖为空** |
| 引擎 | Spark / `hive_f04` / `default` |
| 列数 | 65 |

**MCP 调用注意**：返回是 `content[0].text` 里的 JSON 字符串，需二次 `JSON.parse`；`mcpScript` 单次 30s 超时，轮询用 `timeoutSeconds ≤ 20`。

## 2. lark-cli —— 飞书

| 命令 | 关键入参 | 用途 | 风险 |
|---|---|---|---|
| `wiki +node-get --node-token <url>` | | wiki URL → `obj_token` / `obj_type` | read |
| `sheets +workbook-info --spreadsheet-token <token>` | | `revision` + `sheets[].sheet_id` | read |
| `sheets +csv-get --spreadsheet-token <token> --sheet-id <id> --range A1:AH38` | | 读映射表（`annotated_csv`） | read |
| `docs +fetch --doc <url> --doc-format xml\|markdown --scope full\|outline\|keyword --detail with-ids` | | 读文档 / 取 block-id | read |
| `docs +update --command block_insert_after\|block_replace\|block_move_after\|block_delete --block-id <id> --content <xml> --doc-format xml` | | block 级写入 | write；`block_replace` 后旧 id 失效 |
| `docs +update --command str_replace --pattern <text> --content <text>` | | 行内文本替换 | write |
| `docs +create --title … --doc-format xml\|markdown --content @file` | | 新建文档 | write |
| `docs +update --command overwrite` | | **禁用** | 丢评论与用户改动 |
| `drive +list-comments --url <url> --solved-status all\|false\|true` | | 评论列表（含 quote / reply_list / 锚点） | read |
| `drive +add-reply --comment-id <id> --content '[{"type":"text","text":"…"}]'` | | 回复评论 | write |
| `drive +resolve-comment --comment-id <id>` | | 标已解决 | write |

**DocxXML 片段**（写入内容用）：
```xml
<callout emoji="📉" background-color="light-red" border-color="red"><p><b>结论：…</b></p></callout>
<table><thead>
  <tr><th rowspan="2"><p>维度</p></th><th colspan="2"><p>订单数</p></th>…</tr>
  <tr><th><p>基准期</p></th><th><p>目标期</p></th>…</tr>
</thead><tbody>…</tbody></table>
<img path="@./权重图.png" caption="图 4.1 …"/>
<blockquote><p>· 证明放这里</p></blockquote>
```

## 3. cookie-store MCP —— 登录态

| 工具 | 入参 | 用途 |
|---|---|---|
| `cookie-store_list_domains` | — | 查哪些域有登录态 |
| `cookie-store_get_cookies` | `domain`（如 `<团队 Pipe 域名>`） | 取 cookie（**不输出原文**，只拼进请求头） |

## 4. 本地脚本

| 脚本 | 命令 | 用途 |
|---|---|---|
| Mario 预检 | `python3 <mario-skill>/scripts/preflight.py --template 9465 [--query-id <id>]` | 分层预检（工具注册 / 服务端登记 / 模板只读 / 查询列表），不提交不下载 |
| 时间上下文 | `python3 ~/.codex/skills/time-context/scripts/time_context.py resolve --timezone Asia/Shanghai --format json` | 权威日期 |
| shift-share 引擎 | `python3 <data-attribution-skill>/scripts/run_funnel_attribution.py --input <csv> --output <json> --subject 英语` 或直接 import `attribution.py` | 结构/自身效应 |
| manifest-guard | `python3 ~/.codex/skills/manifest-guard/scripts/manifest_guard.py --root <docs> --bounded --files <ssot>` | SSOT 写前写后检查 |
| SSOT 登记 | `python3 ~/.pi/agent/scripts/check_ssot_registry.py [--json]` | 四道登记核对 |
| 收尾门禁 | `python3 ~/.pi/agent/scripts/check_gate.py` | 交付前 |

## 5. 不用 / 禁用的接口

| 接口 | 原因 |
|---|---|
| `sqlTemplate_run` 在 23:00–08:00 | 维护窗口必失败 → 走 `adhoc_submitQuery` |
| `adhoc_getQueryDownloadUrl(convertToExcel=true)` | 禁止 XLSX |
| `docs +update --command overwrite` | 丢评论与用户改动 |
| 千川写接口（计划 / 调控 / 预算） | 本报告只读，不碰投放写操作 |
