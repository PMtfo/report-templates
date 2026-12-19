# 规则来源和适用范围

SSOT 指一项口径以哪份规则为准。下表给出可在公开库直接使用的判断和内部规则名称。持有权限的维护者可按文件名在共享源 `PMtfo/Agent-knowledge` 的 `shared-ssot` 分支检索，合并时核对版本 `1e69f8835aaabcff0a4c51922a4d774bdb84205e`。公开版保留方法和来源索引，项目映射、原始正文与业务导出留在受控环境。

| 什么时候查 | 对应规则名（省略 .md） | 影响执行的判断 |
|---|---|---|
| 选表和项目 | project-data-ssot、数据资产-ssot、数据源与取数通道-ssot | 先定项目映射、日期类型、快照和原表。不同渠道的近似名称不通用，不拼不同快照 |
| 清洗和分母 | 数据清洗-ssot、数据口径-ssot | 保留原始粒度、空值和异常清单。看板对数与去重分析分列，基准用相同范围的分子和分母加总 |
| 选择分析方法 | 数据分析方法-ssot、数据结论与报告-ssot | 先看单因素和样本量，再检验交叉。结论附分子、分母、百分点变化和可证伪的验证方法 |
| 投放 | ad-ssot、投放账户关系-ssot、qianchuan-analysis-ssot | 按账户 ID 对归属，注明消耗与订单来源，平台转化和业务支付分别核对，金额和订单退款不互换 |
| 千川续报 | 千川续报分析-ssot、数据口径-ssot | 按开课期比较相同观察窗，核验去折损分母、双线漏斗与近月基准 |
| 腾讯续报 | project-data-ssot、微信小店-ssot、投放账户关系-ssot | 23995 的项目精确匹配优先。按直播间与账户有无分层是本模块业务约定，不能把无账户组再武断细分。仅对可归属投放做账户和计划诊断 |
| 退款和兑换 | daily-report-field-ssot、exchange-weekly-report-ssot | 25761 统一退款与新版兑换状态闭合。三段退款占支付，条件退款率另列。只复用定义 |
| 折损时序 | qianchuan-methodology-ssot、数据清洗-ssot | 先排支付和退款时间，再排履约。26871 未命中不能判为未服务 |
| 图表 | 数据可视化-ssot、数据结论与报告-ssot | 比较要有同窗、基准、单位、样本及缺失说明。SVG 导入后回读数字、标签和图例，检查裁切和遮挡 |

**模块正文**　[投放](../ad-analysis-report/ssot/01-投放分析-SSOT.md) · [千川](../profit-analysis-report/qianchuan/ssot/01-收益分析-SSOT.md) · [腾讯](../profit-analysis-report/tencent/ssot/01-scope.md) · [折损](../loss-analysis-report/ssot/口径.md)

**版本维护**　投放从 [原公开版](https://github.com/PMtfo/ad-analysis-report/tree/04d42ade73ca4c265855ae00d2db056ccc05ddf6) 迁入，千川从 [原公开版](https://github.com/PMtfo/profit-analysis-report/tree/b9749158a720d2e0ec3e7afdbb86c38bc0dedfc8) 迁入。新规则在这里按模块维护。正式执行记录所用版本、映射版本、筛选与截止日期。共享口径变更时，比较受影响字段和样例，先复算再改对应模块与测试。若两种定义影响结论，标明差异并向口径负责人核实，保留不受影响的分析。
