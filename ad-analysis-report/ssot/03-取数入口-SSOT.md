# 03 · 取数入口 SSOT（账户 / 计划 / 直播 / 素材 / 商品 五层）

> 本文件是**投放分析取数入口**的真源：登录态通道、五层数据优先级、接口清单、Doris 表、可取与不可取边界、双源对齐与横向反证。
> 诊断方法与判据见 [`02-投放方法论-SSOT.md`](02-投放方法论-SSOT.md)；写作规范见 [`01-投放分析-SSOT.md`](01-投放分析-SSOT.md)。

## 目录

- 0. 登录态与通道
- 1. 五层数据入口总表
- 2. 千川页面 API（首选）
- 3. Doris 数仓（二级源 / 交叉校验）
- 4. 千川 Open API
- 5. 直播大屏 API（单场次 + 渠道 + 漏斗）
- 6. 素材 / 商品 / 人群的入口与边界
- 7. 确认取不到的四项（不要反复尝试）
- 8. 双源对齐与横向反证（必做）
- 9. 指标四侧归位与三个分母
- 10. 一句话复现路径

---

## 0. 登录态与通道

**正确的登录态优先级**：

| 优先级 | 通道 | 能做什么 | 不依赖什么 |
|---|---|---|---|
| **1（首选）** | Cookie store（本地加密/受限目录）→ 注入浏览器上下文 / 受控 Profile | 千川页面 API 直查：账户、计划、主计划/调控拆分、调控任务、1h 退款率 | 不依赖浏览器调试端口、不依赖 org-select 手动点选 |
| 2 | 千川 Open API / MCP | 账户级聚合、标准推广字段 | 不依赖浏览器；但只跑全域推广的账户，标准推广报表常返回 0 行 |
| 3 | Doris 数仓 | 可复算的二级源与交叉校验 | 不依赖登录态 |
| 4（最后） | 浏览器人工会话 | 投放日志、商品分析、人群画像等页看指标 | 依赖已选组织会话 |

**硬约束**：

- 登录态来自 **YuanBot Cookie store**（`~/.yuanbot/cookies.json` 或等效的本机受限存储，**不得进 git**）；按域名合并后注入，**每个 run 用独立 Cookie 会话**，不写回仓库、不输出 Cookie 原文。
- **浏览器调试端口无登录态、页面跳 org-select 都「不构成」千川无法取数的结论**；先用 Cookie 注入通道实测。
- 本机（sun-work profile）浏览器用 **Chrome**；`playwright` 显式 `channel: 'chrome'`。禁止启动 Safari。
- 只读采集 / 查询可直接做；**写操作（创建/修改/暂停计划、调价、改预算、上传素材）默认关闭**，需明确授权与审批门禁。

**环境自检（只报条数，不输出 Cookie 值）**：

```bash
python3 - <<'PY'
import json, os
p = os.path.expanduser('~/.yuanbot/cookies.json')
d = json.load(open(p))
print({k: len(v.get('cookies') or []) for k, v in d.get('sites', {}).items()
       if any(x in k for x in ('qianchuan', 'oceanengine', 'buyin'))})
PY
```

---

## 1. 五层数据入口总表

| 数据层 | 首选入口 | 备用 / 校验入口 | 状态 |
|---|---|---|---|
| **账户层**（消耗/订单/GMV/ROI/CPA/结算率） | 千川页面 API（`statQuery` 等） | Doris `conan_promotion` 主表 + 千川 Open API | 可双源逐分对齐 |
| **计划层**（计划 / 主计划 / 调控任务拆分） | 千川页面 API | 无 | 已打通（含 1h 退款率） |
| **直播层**（曝光/看播/进入率/GPM/停留） | 千川页面 API / 直播大屏 API；或 Doris | Doris 素材表 | 除「停留时长」外均可取 |
| **素材层**（消耗/曝光/看播/在线天数/ARPU/跑出率） | 千川页面 API（素材页） | Doris 两张素材表 | 可算 ARPU 与跑出率 |
| **商品层**（客单价/商品曝光点击率/点击转化率） | 千川数据页 → 商品分析 | Doris 无千川商品维度表，仅能反算客单价 | 商品点击率类只能走页面 |

---

## 2. 千川页面 API（首选）

**基址**：`https://qianchuan.jinritemai.com/ad/api/...`

**通用查询接口**：

```text
POST /ad/api/data/v1/common/statQuery
```

请求体结构（通用）：

```json
{
  "DataSetKey": "<数据集键>",
  "Metrics": ["<指标键>", "..."],
  "Dimensions": ["<维度键>", "..."],
  "StartTime": "YYYY-MM-DD 00:00:00",
  "EndTime": "YYYY-MM-DD 23:59:59",
  "Filters": {
    "ConditionRelationshipType": 1,
    "Conditions": [
      {"Field": "advertiser_id", "Operator": 7, "Values": ["<账户ID>"]}
    ]
  },
  "PageParams": {"Offset": 0, "Limit": 100}
}
```

常用 `DataSetKey`（均为实测可用）：

| DataSetKey | 用途 | 关键 Metrics / Dimensions |
|---|---|---|
| `board_room_detail` | 单场次列表（`room_id`、开播/结束时间、主播） | 维度 `room_id, room_start_time, room_end_time, room_with_anchor_name` |
| `board_roi2_overview_conf_next` | 单场次核心指标（消耗/订单/CPA/ROI/看播转化/曝光观看/1h 退款率） | `stat_cost_for_overall_roi2, total_pay_order_count_realtime_for_roi2, total_cost_per_pay_order_realtime_for_roi2, live_watch_to_pay_rate_for_roi2, total_show_to_watch_rate_for_roi2, total_refund_order_gmv_for_roi2_1h_rate` |
| `board_roi2_funnel_core` | 单场次漏斗 | `live_show_count_for_roi2, live_watch_count_for_roi2, live_product_click_count_for_roi2, total_pay_order_count_for_roi2` |
| `board_roi2_source` | 单场次**流量来源渠道** | 维度 `combined_first_compass_entrance_code`；指标 `total_live_watch_cnt_for_roi2, total_live_pay_amt_for_roi2` |
| `data_roi2_live_analysis_summary` | 直播数据模块汇总（GPM、曝光观看率、商品曝光点击等） | 68 个指标 |
| `board_roi2_total_trend_next` | 单场次 5 分钟趋势 | `total_order_settle_amount_realtime_for_roi2_1h` 等 |

常用查询参数（`statQuery` URL query）：

```text
?gfversion=1.0.0.409&aavid=<账户ID>&reqFrom=<模块名>&msToken=<页面签发>
```

> 部分数据集（`board_roi2_*`）要求请求体带 `refer` 与 `Base.Extra.refer`（形如 `ecp,<teamId>,<moduleId>,<dataset>`）；
> 推荐做法：**打开目标页面一次，抓取真实请求模板（URL + 请求体 + 头）再复用**，不要凭空拼 `refer`。

**常见错误码**：

| 错误 | 含义 | 处置 |
|---|---|---|
| `status_code=997` `当前存在多个直客账户` | 缺 `aavid` 或 `advertiser_id` | 在 URL 与 Filters 同时带账户 id |
| `status_code=40002` `路径权限校验失败` | 接口路径不在白名单 | 该接口视为不可用，换数据集 |
| `next_click_failed` | 素材分页控件失效，截断 | 只用已取到的头部素材，不做全量占比 |

**其他已验证接口**：

| 接口 | 用途 |
|---|---|
| `/ad/api/v1/account/user/info` | 账户 / 组织信息 |
| `/ad/api/v1/account/user/get-whitelist` | 全域能力开关 |
| `/ad/api/pmc/v1/uni-promotion/ad/list-required` | 计划层（计划列表 + 指标） |
| `/ad/api/pmc/v1/uni-promotion/ad/list-summary` | 计划层摘要 |
| `/ad/api/pmc/v1/uni-promotion/material/list-required` | 素材层 |
| `/ad/api/pmc/v1/ad/get_opt_log` | **投放操作日志**（操作人/操作类型/内容/时间） |
| `/ad/api/data/v1/board/roi2Log` | 直播大屏调控日志（素材追投/调整动作） |

---

## 3. Doris 数仓（二级源 / 交叉校验）

库：`conan_promotion`。已实测可用、字段完整的表：

| 表名 | 粒度 | 关键字段 |
|---|---|---|
| `advert_live_qianchuan_chengfang_course_panel` | 小时 × 账户 × 抖音号 | `stat_cost_for_overall_roi2`、`total_pay_order_count_for_roi2`、`total_pay_order_gmv_include_coupon_for_roi2`、`total_order_settle_count_rate_for_roi2_7d/14d` |
| `material_video_live_qianchuan_chengfang_course_panel` | 小时 × 素材 | `live_show_count_for_roi2_v2`、`live_watch_count_for_roi2_v2`、`material_online_days`、`material_name`、`total_cpc_for_roi2`、`total_ecpm_for_roi2` |
| `material_live_qianchuan_chengfang_course_panel` | 小时 × 直播间画面 | 同上（画面通道不提供曝光与看播） |
| `advert_live_qianchuan_quanyu_panel` | 小时 × `room_id` | **注意**：对自播账户消耗常为 0，不能用于场次付费归因 |

**已踩过的坑**：

1. `total_ecpm_for_roi2` 是**均值**字段，求和得假值；CPM 必须 `cost / shows * 1000` 实算：

```sql
-- ✅ 正确：实算 CPM
ROUND(SUM(stat_cost_for_overall_roi2)/NULLIF(SUM(live_show_count_for_roi2_v2),0)*1000,2) AS cpm
-- ❌ 错误：AVG(total_ecpm_for_roi2) 或 SUM(total_ecpm_for_roi2)
```

2. 素材表没有 `click_cnt`；用 `SUM(cost / NULLIF(total_cpc_for_roi2,0))` 反算点击数，再除展示数。
3. 当天数据滚动写入：跨日分析固定 `hour < '当天 00:00:00'` 的稳定窗口。
4. 两张素材表与主表时间窗必须一致，否则会造假缺口（含当天时视频+画面合计会小于主表）。
5. `CONCAT`/`DATE_TRUNC` 等函数在 Doris 与 Hive 语义不同，按平台写。

**必跑的对齐校验**：

```sql
SELECT
 (SELECT ROUND(SUM(stat_cost_for_overall_roi2),2) FROM conan_promotion.material_video_live_qianchuan_chengfang_course_panel
   WHERE platform=30 AND account_id='<ID>' AND hour >= '<start>' AND hour < '<end>') AS video_cost,
 (SELECT ROUND(SUM(stat_cost_for_overall_roi2),2) FROM conan_promotion.material_live_qianchuan_chengfang_course_panel
   WHERE platform=30 AND account_id='<ID>' AND hour >= '<start>' AND hour < '<end>') AS live_cost,
 (SELECT ROUND(SUM(stat_cost_for_overall_roi2),2) FROM conan_promotion.advert_live_qianchuan_chengfang_course_panel
   WHERE platform=30 AND account_id='<ID>' AND hour >= '<start>' AND hour < '<end>') AS main_cost;
```

**商品层可行性检查**（返回 0 行即确认 Doris 无千川商品表）：

```sql
SELECT TABLE_NAME FROM information_schema.tables
WHERE table_schema='conan_promotion'
  AND (TABLE_NAME LIKE '%goods%' OR TABLE_NAME LIKE '%product%' OR TABLE_NAME LIKE '%trade%');
```

---

## 4. 千川 Open API

- `qianchuan_report_uni_promotion_get_v1`：全域推广账户级聚合（消耗 / 订单 / GMV / ROI / 订单成本），**无时间粒度参数**。
- `qianchuan_report_advertiser_get_v1`：标准推广账户级，支持 `time_granularity=DAILY|HOURLY`、98 个字段（含 CTR / CPM / CVR / 完播率 / 3s 播放 / 商品点击）。
  - **强制参数**：`filtering` 必填（`marketing_goal` 至少传 `ALL`）。
  - **限制**：只跑全域推广的账户，标准推广报表返回 **0 行**（`total_number=0`），不能当「无数据」用。
- `qianchuan_report_live_get_v1`：今日直播数据。`start_time`/`end_time` 只接受 `YYYY-MM-DD HH:MM:SS` 且**区间必须跨自然日**；传同一天、纯日期、RFC3339、Unix 时间戳均报「时间格式不合法」。
- `qianchuan_aweme_authorized_get_v1`：账户下已授权抖音号清单，含 `aweme_has_uni_prom` 标志，用于确认账户归属与投放方式。

---

## 5. 直播大屏 API（单场次 + 渠道 + 漏斗）

**入口页**：`https://qianchuan.jinritemai.com/board-next?live_room_id=<room_id>&anchorId=<anchor>&aavid=<账户ID>`（或数据模块「直播分析」）。

**单场次采集三步**（实测可行）：

1. 打开 `board-next` 页面，等首屏加载（约 8–12 秒），页面会签发 `msToken` 并自动发出 `statQuery`。
2. 用 `board_room_detail` 按日期区间拉**全周期场次列表（`room_id`）**。
3. 对每个 `room_id` 调 `board_roi2_overview_conf_next` / `board_roi2_funnel_core` / `board_roi2_source`。

**Filters 必带三个条件**：

```json
{"Field": "advertiser_id", "Operator": 7, "Values": ["<账户ID>"]},
{"Field": "room_id", "Operator": 7, "Values": ["<room_id>"]},
{"Field": "anchor_id", "Operator": 7, "Values": ["<anchor_id>"]}
```

**渠道来源（`board_roi2_source`）**注意事项：

- `Dimensions` 为 `["combined_first_compass_entrance_code"]`；`PageParams.Limit` 传 `-1`。
- 需额外加条件 `{"Field":"ignore_zero_dimension_with_fill_dimension","Values":["on"],"Operator":7}`。
- 返回的 `ValueStr` 是中文渠道名（直播推荐 / 短视频及图文引流 / 搜索 / 抖音商城推荐 / 头条西瓜 / 关注 / 个人主页&店铺&橱窗 / 活动页 / 其他）。
- 口径为**场次全流量（含自然流）**，不是广告归因口径；**聚合阶段不分析渠道，只在单场次分析**。

---

## 6. 素材 / 商品 / 人群的入口与边界

- **素材**：优先千川「数据」模块 →「素材分析 / 视频素材」页 API；素材链接走 Adam 素材库（`materialLibrary/query?materialId=<ID>`）。
  - 素材分页控件易失效（`next_click_failed`）：取不全时只用已取头部素材做 4.5，不做全量占比。
  - 素材分类要**互斥且合计等于总量**：类型（拼接 / 达人混剪 / 口播 / AI 拼接 / 活动其他）与标签（指读 / 音标 / 无标签 / 长句 / 单词 / 文字贴）各自按优先级单落一类。
- **商品**：商品点击率、商品曝光点击率只能走数据页 / 直播数据模块（Doris 无商品表，仅能反算客单价）。
- **人群画像**（性别/年龄/地域/新老客/5A）：千川「数据」页人群画像 / 巨量云图；取不到时 5.4 保留完整结构、数据空置并写补数条件。
- **投放操作日志**：`get_opt_log`（见 §2）；取不到时 3.4 只作行为证据而非完整审计。

---

## 7. 确认取不到的四项（不要反复尝试，直接列缺口）

1. **投放日志**（部分环境）：有页面、无开放 API；`get_opt_log` 可用时除外。
2. **直播间真实场次明细**（仅靠 Doris 时）：Doris `advert_live_qianchuan_quanyu_panel` 对自播账户消耗恒为 0 → 改用 `board_room_detail` / `board-next` 取（见 §5）。
3. **观众停留时长**：投放报表不提供。
4. **后端兑换 / 参课 / 续报**：需后端明细库（按模板导 CSV）；不在投放平台内。

> 缺口写法：**影响哪项判断 + 补数方式**，不用 0 或猜测值填充。

---

## 8. 双源对齐与横向反证（必做）

### 8.1 数据层级不得混用

账户层数据**不能**回答计划层问题（典型错误：用账户 CPA 判断调控任务搭建是否合理）。计划层缺失即列缺口，不用相邻层级代答。

### 8.2 双源对齐后才分析

- 平台 API 与 Doris 各取一次同区间汇总，**逐分对齐**后才继续；不一致先查口径差（是否含当天、是否含自然流、是否含已删任务）。
- 账户级 = 视频素材 + 直播间画面（通道合计要对齐主表）。

### 8.3 横向反证强制

任何「某时段 / 某形态 / 某素材类型异常」的结论，必须先验证**同客单、同期间、同平台**的其他账户是否同样异常。

```sql
-- 横向反证模板
SELECT account_id,
       CASE WHEN HOUR(hour) BETWEEN 12 AND 13 THEN '12-13点' ELSE 'other' END AS slot,
       ROUND(SUM(stat_cost_for_overall_roi2)/NULLIF(SUM(total_pay_order_count_for_roi2),0),2) cpa
FROM conan_promotion.advert_live_qianchuan_chengfang_course_panel
WHERE platform=30 AND hour >= '<start>' AND hour < '<end>'
  AND account_id IN (<同客单账户ID列表>)
GROUP BY account_id, slot ORDER BY account_id, slot;
```

判定：多数账户同时段同样偏高 → 时段规律；只单账户偏高 → 个体问题。

> 反面案例：原结论「12–13 点是确定低效时段」；补做横向后，其余同客单账户该时段均为全天最优，只有本账户最差 → 结论从「时段规律」撤回为「本账户个体问题」。

### 8.4 完整周期 + 全部任务

- 全周期统计必须覆盖**全部任务**（含已暂停 / 已终止 / 已删除），不只「投放中」。
- 完整日与部分日分开；近两日异常可单拆但仍以完整周期为基线。

---

## 9. 指标四侧归位与三个分母

| 侧 | 必看指标 | 不要混用 |
|---|---|---|
| 投放侧 | CPA、操作记录 | 不要用 ROI 替代 CPA 判断操作 |
| 广告侧 | CPM、CTR、CVR | 不要用曝光进入率替代 CTR |
| 直播侧 | GPM、曝光进入率、看播转化率 | 不要用看播转化率替代商品点击率 |
| 商品侧 | 客单价、商品曝光点击率、点击转化率 | 不要用账户 AOV 推断商品页面效率 |

三个容易混淆的分母：**CTR = 点击 ÷ 展示**；**曝光进入率 = 看播人次 ÷ 曝光**；**看播转化率 = 成交订单 ÷ 看播人次**。三者不可互替。

```sql
-- 三个指标一次算清，禁止混用
SELECT ROUND(SUM(stat_cost_for_overall_roi2)/NULLIF(SUM(live_show_count_for_roi2_v2),0)*1000,2) AS cpm,
       ROUND(SUM(stat_cost_for_overall_roi2/NULLIF(total_cpc_for_roi2,0))
             /NULLIF(SUM(live_show_count_for_roi2_v2),0)*100,2) AS ctr_pct,
       ROUND(SUM(live_watch_count_for_roi2_v2)/NULLIF(SUM(live_show_count_for_roi2_v2),0)*100,2) AS enter_pct,
       ROUND(SUM(total_pay_order_count_for_roi2)/NULLIF(SUM(live_watch_count_for_roi2_v2),0)*100,2) AS watch_cvr_pct
FROM conan_promotion.material_video_live_qianchuan_chengfang_course_panel
WHERE platform=30 AND account_id='<ID>' AND hour >= '<start>' AND hour < '<end>';
```

---

## 10. 一句话复现路径

```text
1. 锁账户：aweme_authorized_get_v1 确认 aweme_id 与 aweme_has_uni_prom
2. 双源对齐：报告 API（区间）↔ Doris 主表（固定稳定窗口），逐分一致才继续
3. 五层拆解：账户（主表）→ 计划/调控（list-required + get_opt_log）→ 直播（场次/漏斗/渠道 + 画面通道）
             → 素材（大分类/细分类/新老 + ARPU/跑出率）→ 商品（页面，或列缺口）
4. 横向反证：同客单 ≥4 个账户，同期间同平台，逐指标对照
5. 缺口清单：投放日志 / 停留时长 / 后端兑换续报 —— 直接用，不代答
```

## 附：常见入口速查

| 需求 | 入口 |
|---|---|
| 账户 / 计划 / 调控任务 | `statQuery`、`uni-promotion/ad/list-required`、`get_opt_log` |
| 单场次 + 渠道 + 漏斗 | `board-next` 页面（`board_room_detail` / `board_roi2_*`） |
| 直播数据模块汇总 | `statQuery`（`data_roi2_live_analysis_summary`） |
| 素材明细与链接 | 素材页 API / Adam 素材库 `materialLibrary/query` |
| 商品 / 人群 | 数据页（商品分析 / 人群画像）、巨量云图 |
| 后端兑换 / 续报 | 后端明细库（按模板导 CSV） |
