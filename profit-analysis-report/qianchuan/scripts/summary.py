"""只比较已去折损、已封板的期次汇总，不能代替订单级归因。"""
import calendar
from datetime import date
from decimal import Decimal
import re


class InputError(ValueError):
    """可以安全展示给用户的错误，不回显原始数据。"""


TITLE = "收益分析"
FIRST = "# 1. 整体续报"
HEADER = "开课日期,角色,有效订单,D13续报单".split(",")
MODULES = ("pandas", "numpy", "mpmath", "matplotlib")
MANUAL = (
    "项目负责人提供映射表和项目范围。确认可回读最新版本。",
    "工具管理员确认本人 BigData MCP 身份、Mario 9465 模板和预检脚本。",
    "分析负责人提供时间工具、四份口径、编排入口及归因引擎。",
    "分析环境试导入四个包，试画中文图。在线交付另查编辑权限。",
)


def previous_month(day):
    month = day.month - 1 or 12
    year = day.year - int(day.month == 1)
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def summarize(rows):
    periods = {}
    for day, role, valid, renewed in rows:
        day = date.fromisoformat(day)
        if day.weekday() or day in periods:
            raise InputError("每期一行，开课日为周一且不能重复")
        if role not in ("基准", "目标"):
            raise InputError("角色只能是基准或目标")
        if not all(re.fullmatch(r"[0-9]{1,15}", n) for n in (valid, renewed)):
            raise InputError("订单数和续报单须为非负整数")
        if int(valid) == 0 or int(renewed) > int(valid):
            raise InputError("有效订单须大于零，续报单不得超过有效订单")
        periods[day] = (role, int(valid), int(renewed))
    targets = [d for d in periods if periods[d][0] == "目标"]
    if len(targets) != 1 or len(periods) < 3:
        raise InputError("需要恰好一个目标期和至少两个基准期")
    target = targets[0]
    baseline = [d for d in periods if d != target]
    if not all(previous_month(target) <= d < target for d in baseline):
        raise InputError("基准开课日须在目标前一个月内，且早于目标")
    valid = sum(periods[d][1] for d in baseline)
    renewed = sum(periods[d][2] for d in baseline)
    base_rate = Decimal(renewed * 100) / valid
    rate = Decimal(periods[target][2] * 100) / periods[target][1]
    result = [
        f"**目标期续报率 {rate:.2f}%，基准加权续报率 {base_rate:.2f}%，相差 {rate-base_rate:+.2f} 个百分点。**",
        "", "| 开课日期 | 角色 | 有效订单（单） | D13 续报（单） | 续报率 |", "|---|---|---:|---:|---:|",
    ]
    for day, (role, orders, count) in sorted(periods.items()):
        result.append(f"| {day} | {role} | {orders} | {count} | {100 * Decimal(count) / orders:.2f}% |")
    result += [f"| 基准合计 | 加权 | {valid} | {renewed} | {base_rate:.2f}% |", "",
               "假设各期已去折损且 D13 已封板。汇总表无法证明期次齐全、订单去重或映射正确。",
               "下一步请回查映射表与订单快照，再做漏斗、显著性检验和归因。差值本身不能证明原因。"]
    return result


def check_export(reader):
    required = {"开课期数", "是否填地址", "运单状态", "是否激活", "是否加老师微信",
                "是否参课", "是否完课", "是否续报"}
    head = next(reader, [])
    missing = sorted(required.difference(head))
    if len(set(head)) != 65 or len(head) != 65 or any(not h.strip() for h in head) or missing:
        raise InputError("请确认 Mario 9465 原始 CSV 有 65 个不同的非空列名，八列缺失项为 "
                         + ("、".join(missing) or "无"))
    count = 0
    for row in reader:
        if len(row) != len(head) or not any(x.strip() for x in row):
            raise InputError(f"CSV 第 {reader.line_num} 行为空或列数不符")
        count += 1
    if not count:
        raise InputError("只有表头，请检查查询状态和购买日期范围")
    print(f"CSV 结构通过，65 列，关键列 8/8，共 {count} 行。未校验字段取值、业务筛选和封板。")
