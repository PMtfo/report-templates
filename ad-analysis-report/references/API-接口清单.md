# API 接口清单（千川投放分析）

> 所有接口均为**只读查询**；写入类动作（创建/修改/暂停/删计划、调价、改预算、上传素材）默认关闭，需明确授权与审批门禁。
> 基址：`https://qianchuan.jinritemai.com`。取数入口口径：[`../ssot/03-取数入口-SSOT.md`](../ssot/03-取数入口-SSOT.md)。

## 0. 通用约定

- 认证：Cookie store 注入（按域名合并），每 run 独立会话，不输出 Cookie 原文。
- 查询统一走 `POST /ad/api/data/v1/common/statQuery`（含 `DataSetKey` / `Metrics` / `Dimensions` / `StartTime` / `EndTime` / `Filters` / `PageParams`）。
- URL query 常带：`gfversion`、`aavid`、`reqFrom`、`msToken`（页面签发，打开目标页抓真实请求模板最稳）。
- 错误码：`997` 多个直客账户（缺账户 id）；`40002` 路径权限校验失败（接口不可用）；`next_click_failed`（分页控件失效）。

## 1. 页面查询 API（首选）

| 接口 | 方法 | 用途 | 关键参数 / 说明 |
|---|---|---|---|
| `/ad/api/data/v1/common/statQuery` | POST | 通用指标查询（数据集） | 见下方 DataSetKey 表 |
| `/ad/api/v1/account/user/info` | GET | 账户 / 组织信息 | — |
| `/ad/api/v1/account/user/get-whitelist` | GET | 全域能力开关 | — |
| `/ad/api/pmc/v1/uni-promotion/ad/list-required` | POST/GET | 计划层列表 + 指标 | 按账户 + 区间 |
| `/ad/api/pmc/v1/uni-promotion/ad/list-summary` | POST/GET | 计划层摘要 | — |
| `/ad/api/pmc/v1/uni-promotion/material/list-required` | POST/GET | 素材层列表 | 分页；注意 `next_click_failed` |
| `/ad/api/pmc/v1/ad/get_opt_log` | POST | **投放操作日志**（操作人/类型/内容/时间） | 按账户 + 区间分页 |
| `/ad/api/data/v1/board/roi2Log` | POST | 直播大屏调控日志（素材追投/调整） | 按账户 + room |
| `/ad/api/pmc/v1/get_uni_prom_roi_opt_log` | POST | 全域 ROI 操作日志 | 部分账户返回空 |

### 1.1 `statQuery` 常用 DataSetKey

| DataSetKey | 用途 | 关键 Metrics / Dimensions |
|---|---|---|
| `board_room_detail` | 单场次列表（`room_id`、开播/结束、主播） | Dim `room_id, room_start_time, room_end_time, room_with_anchor_name` |
| `board_roi2_overview_conf_next` | 单场次核心指标 | `stat_cost_for_overall_roi2, total_pay_order_count_realtime_for_roi2, total_cost_per_pay_order_realtime_for_roi2, live_watch_to_pay_rate_for_roi2, total_show_to_watch_rate_for_roi2, total_refund_order_gmv_for_roi2_1h_rate, live_watch_ucount_for_roi2` |
| `board_roi2_funnel_core` | 单场次漏斗 | `live_show_count_for_roi2, live_watch_count_for_roi2, live_product_click_count_for_roi2, total_pay_order_count_for_roi2, total_watch_to_product_click_rate_for_roi2, total_product_click_to_pay_rate_realtime_for_roi2` |
| `board_roi2_source` | 单场次**流量来源渠道** | Dim `combined_first_compass_entrance_code`；Metrics `total_live_watch_cnt_for_roi2, total_live_pay_amt_for_roi2`；`PageParams.Limit=-1`；加 `ignore_zero_dimension_with_fill_dimension=on` |
| `data_roi2_live_analysis_summary` | 直播数据模块汇总（68 指标） | GPM / 曝光观看 / 商品曝光点击 / 互动 / 1h·7d 退款 等 |
| `board_roi2_total_trend_next` | 单场次 5 分钟趋势 | `total_order_settle_amount_realtime_for_roi2_1h`、`real_total_prepay_and_pay_settle_realtime_overall_roi2_1h` |

**`board_roi2_*` 请求体注意**：需带 `refer` 与 `Base.Extra.refer`（形如 `ecp,<teamId>,<moduleId>,<dataset>`），该值由页面签发；**推荐打开 `board-next` 页面抓真实请求模板再复用**。

**Live 大屏页入口**：

```text
https://qianchuan.jinritemai.com/board-next?live_room_id=<room_id>&anchorId=<anchor>&aavid=<advertiser_id>
```

## 2. 千川 Open API / MCP

| 接口 | 用途 | 关键约束 |
|---|---|---|
| `qianchuan_report_uni_promotion_get_v1` | 全域推广账户级聚合 | 无时间粒度 |
| `qianchuan_report_advertiser_get_v1` | 标准推广账户级（98 字段） | `filtering` 必填（`marketing_goal=ALL`）；只跑全境的账户返回 0 行 |
| `qianchuan_report_live_get_v1` | 今日直播数据 | 时间格式 `YYYY-MM-DD HH:MM:SS` 且跨自然日 |
| `qianchuan_aweme_authorized_get_v1` | 已授权抖音号清单 | 含 `aweme_has_uni_prom` |

## 3. Doris 表（二级源 / 交叉校验）

| 表 | 粒度 | 关键字段 |
|---|---|---|
| `conan_promotion.advert_live_qianchuan_chengfang_course_panel` | 小时 × 账户 × 抖音号 | `stat_cost_for_overall_roi2, total_pay_order_count_for_roi2, total_pay_order_gmv_include_coupon_for_roi2, total_order_settle_count_rate_for_roi2_7d/14d` |
| `conan_promotion.material_video_live_qianchuan_chengfang_course_panel` | 小时 × 素材 | `live_show_count_for_roi2_v2, live_watch_count_for_roi2_v2, material_online_days, material_name, total_cpc_for_roi2, total_ecpm_for_roi2` |
| `conan_promotion.material_live_qianchuan_chengfang_course_panel` | 小时 × 画面 | 同上（画面通道无曝光/看播） |
| `conan_promotion.advert_live_qianchuan_quanyu_panel` | 小时 × room_id | 自播账户消耗常为 0，不做场次归因 |

> 字段口径与取值要点（CPM 实算、均值字段不能求和、点击反算、稳定窗口）**只看** [`../ssot/03-取数入口-SSOT.md`](../ssot/03-取数入口-SSOT.md) §3，此处不复写。

## 4. 其他入口

| 需求 | 入口 |
|---|---|
| 素材链接 | Adam 素材库 `materialLibrary/query?materialId=<ID>` |
| 商品分析（曝光点击率/点击转化率） | 千川「数据」页 → 商品分析（Doris 无表） |
| 人群画像 / 流量版位 | 千川「数据」页 → 人群画像、巨量云图 |
| 后端兑换 / 参课 / 续报 | 后端明细库（按模板导 CSV）；不在投放平台内 |
| 项目映射 / 阈值 / 直播时长 | 项目映射表（表格：`<项目映射表 token>` / `k81bkG` 等，用实时 revision） |
| 项目管理 / 任务 | 视协作平台（如 lark-cli / docz / mcp），按环境实际 |

## 5. 确认取不到（勿反复试）

| 项 | 说明 |
|---|---|
| 观众停留时长 | 投放报表不提供 |
| 真实场次明细（仅靠 Doris 时） | 改用 `board_room_detail` / `board-next` |
| 后端兑换 / 参课 / 续报 | 需后端明细库 |
| 部分账号的投放日志 | 无开放 API，走页面截图/人工；有 `get_opt_log` 则用接口 |
