# 从第一次下载到交第一份报告

## 1　准备一个本地目录

能用桌面 Agent 的同事，可以直接复制 [首页](README.md) 的整段话。只用浏览器聊天的同事，请自己完成以下离线操作，再把合成结果交给 Agent 对答案。真实文件须留在允许处理业务数据的环境。

1. 打开 [完整 ZIP](https://github.com/PMtfo/report-templates/archive/refs/heads/main.zip)，右键解压。进入能同时看见 `scripts` 和三个报告目录的那一层。不要直接在压缩包里运行。已有 Git 可改用 `git clone https://github.com/PMtfo/report-templates.git`。
2. macOS 打开终端，输入 `cd `（末尾留空格），把解压后的文件夹拖进去并按回车。Windows 在文件夹地址栏输入 `powershell` 回车。Linux 可在文件管理器选择在终端打开。
3. 运行 `python3 --version`，Windows 用 `py -3 --version`。需要 Python 3.9 或更新版本。找不到命令时，从 [Python 官网](https://www.python.org/downloads/) 或公司软件中心安装当前受支持的 Python 3，重开终端再试。无安装权限请找设备管理员。演练无需 Git、第三方包、登录、Token 或数据权限。

## 2　用合成订单核对环境

在刚才的窗口依次运行。Windows 把每行开头的 `python3` 换成 `py -3`。

```sh
python3 -X utf8 scripts/reports.py all --doctor
python3 -X utf8 scripts/reports.py all --demo --output "../我的首次演练"
```

第二行会在解压目录旁边新建一个文件夹。再次运行要换一个新名字，省略 `--output` 则自动选临时目录。只试一种可将 `all` 换为下表英文代号。找不到脚本先执行 `ls` 或 `dir`，确认当前层级。报缺文件请重新完整解压，别单独复制脚本。

| 代号 | 打开的结果 | 至少对上这些数 |
|---|---|---|
| ad | ad.md | 消耗 1200.00、单成本 30.00，ROI 1.33 |
| qianchuan | qianchuan.md | 基准 17.00% → 本期 13.00%，下降 4.00 个百分点 |
| tencent | tencent/evidence.json、bridge.svg | 10/50 → 6/40，下降 5.00 个百分点 |
| loss | loss/report.md、daily.csv、heat.svg、trend.svg | 32 单退 9 单，首周次日累计 2/14，次周 4/14 |

Markdown 可在编辑器预览，SVG 可用浏览器打开。命令结束出现“合成演练已回读”后，再逐份核对上表。缺任一文件或答案不符时保留错误末尾几行、Python 版本和模块名，勿贴真实订单或凭据。

## 3　第一次接业务任务

| 所需能力 | 怎么确认 | 缺少时怎么继续 |
|---|---|---|
| 项目口径 | 先读 [规则表](docs/SSOT.md)，请业务负责人确认渠道、排除项、对照期、数据截止日 | 先交待确认字段表，暂停受影响的计算 |
| 取数 | 用本人账号在公司网络打开模块指定的看板，核验模板编号、可见字段、日期和导出权限 | 可用获授权的同口径 CSV，核对行数、导出时间、筛选条件。不借用他人登录态 |
| 本地分析 | 进入对应模块，按该模块指南核对正式依赖、表头、粒度与合计 | 原表只读，结果写仓库外新目录。有扩展建模需求时再按模块安装 |
| 飞书交付 | 需要在线编辑时，用本人已授权的飞书工具读取目标标题、版本和权限，确认新建或原文修改范围 | 仅生成本地 Markdown 与 SVG。线上写完要重新打开检查，不自动分享或发消息 |

正式任务可复制下句，替换方括号。没有提供的项请 Agent 先列明影响。

> 请按 [项目与渠道] 的 [报告类型] 分析 [日期或开课期]，比较 [基准]。数据在 [受控目录]，截至 [完整日期]。先读模块规则，列字段、筛选和可比范围，复算总数后再分层。给出结论、证据、下一步验证和未能回答的问题。先交本地草稿和 SVG 到 [新目录]。

[投放](ad-analysis-report/START_HERE.md) · [收益](profit-analysis-report/START_HERE.md) · [折损](loss-analysis-report/START_HERE.md)

## 给报告配同一套图

从仓库顶层运行 `python3 -B -X utf8 svg/render.py --demo --output "../报告演练图01"`。Windows 把 `python3` 换成 `py -3`。进入新目录，用 `图册.html` 浏览全套示例。先打开 `ad/daily.svg` 看缺日断线，再打开两份 `bridge.svg` 比较相同的起止柱、字体和差值标注。最后看 `loss/heat.svg` 的灰格。已有目录不会覆盖。

[公共工具包](svg/README.md)列出输入字段和演练答案。模块演练和配图演练是两套独立合成数据。正式配图用自己的汇总，不能把练习图直接插到成稿。若缺中文字体，在有本地中文字体的设备复核。
