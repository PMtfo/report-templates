# 报告模板

一份仓库，三类报告。先按业务问题选入口。每条路线都提供给新手的操作步骤、给 Agent 的执行说明、规则来源、工具、样例和模板。

| 想回答的问题 | 报告 | 直接开始 | 写作模板 |
|---|---|---|---|
| 钱花在哪里？单量和成本为什么变？ | [📊 投放分析](ad-analysis-report/README.md) | [新手指南](ad-analysis-report/START_HERE.md) | [投放模板](ad-analysis-report/templates/投放分析报告-模板.md) |
| 千川体验课哪一批人少续了？ | [📈 收益分析 · 千川](profit-analysis-report/qianchuan/README.md) | [新手指南](profit-analysis-report/qianchuan/START_HERE.md) | [千川模板](profit-analysis-report/qianchuan/templates/收益分析报告-模板.md) |
| 腾讯各类流量、账户和计划的续报表现如何？ | [📈 收益分析 · 腾讯](profit-analysis-report/tencent/README.md) | [新手指南](profit-analysis-report/tencent/START_HERE.md) | [腾讯模板](profit-analysis-report/tencent/templates/report.md) |
| 哪些订单更容易退？问题发生在哪个环节？ | [📉 折损分析](loss-analysis-report/README.md) | [新手指南](loss-analysis-report/START_HERE.md) | [折损模板](loss-analysis-report/templates/折损分析报告-模板.md) |

[公共 SVG 工具包](svg/README.md) · [完整入门](START_HERE.md) · [收益渠道选择](profit-analysis-report/README.md) · [Agent 执行说明](AGENTS.md) · [SSOT 来源和适用范围](docs/SSOT.md) · [下载完整 ZIP](https://github.com/PMtfo/report-templates/archive/refs/heads/main.zip)

## 第一次用，直接发给 Agent

```text
请帮我试用 https://github.com/PMtfo/report-templates 里的报告模板。
优先用当前目录已有的完整项目，否则在新的本地目录下载解压。
读根目录的 AGENTS.md、START_HERE.md 和我需要的模块指南。
先检查 Python，运行 python3 -X utf8 scripts/reports.py all --demo。
Windows 请换成 py -3。遇到错误先解释缺什么，不改系统设置。
打开生成的四份结果逐项对答案，给我文件路径。
说明做正式报告还需要哪些导出表、查询权限、工具和文档权限。
本次只演练，不登录业务系统、不读取真实订单、不发布或发消息。
```

本地演练只用 Python 3.9 以上的标准库。可以先试一条路线，比如 `python3 -X utf8 scripts/reports.py loss --demo`。成功后终端会打印输出路径。脚本负责核数和准备证据，正式结论由 Agent 或分析人根据证据完成。

## 正式工作怎么衔接

1. **确定范围。** 明确项目、渠道、时间、比较期和交付位置。续报按开课期，退款按支付日，投放先对齐账户和消耗。多个渠道分开跑。
2. **核对来源。** 每个目录的 `ssot/` 解释计算和写作规则，`references/` 提供工具与字段。数据负责人确认项目映射和导出权限，文档所有者确认目标位置。
3. **按流程出稿。** 用 `prompts/` 的任务说明和 `workflow/` 的步骤先核分母，后找异常，再决定做哪些交叉分析。用 `templates/` 检查结构。
4. **验收。** 合计可复算、时窗可比、表图一致、有证据的结论和待验证的解释分开。对线上写入另行核实授权，写完回读原文。

三类报告同在 `main` 下维护。子目录是独立入口，下载一次即可使用，无需切换 Git 分支。旧库中投放后的放量评估仍在投放模块。完整续报归因统一从收益模块进入，退款与兑换诊断统一从折损模块进入。

演练数据均为合成样例。千川写作模板保留原公开版脱敏示例，正式使用须逐项替换。真实订单、业务映射、员工姓名、账户与广告 ID、原始报告和访问凭据留在受控工作区。

## 四份报告共用一套图

从仓库顶层运行，Python 3.9+ 即可，Windows 将 `python3` 换成 `py -3`。输出放在仓库旁边的新文件夹中。重复运行换一个名字。

```sh
python3 -B -X utf8 svg/render.py --demo --output "../报告配图01"
```

打开新目录中的 `图册.html`，可按报告筛选、查看示例数据、逐张下载 SVG。会得到投放 3 张、千川 3 张、腾讯 4 张、折损 8 张。每张图保留可选中的文字、窗口与来源。要改数据，按[输入格式和配图位置](svg/README.md)另存一份汇总。要改视觉，只改[公共主题](svg/theme.py)。[设计依据](docs/SSOT.md)说明了颜色、字体和验收要求。
