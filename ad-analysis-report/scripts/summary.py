"""单账户完整日汇总。金额只接受元，保留到分。"""
from datetime import date
from decimal import Decimal
import re


class InputError(ValueError):
    """可以安全展示给用户的错误，不回显原始数据。"""


TITLE = "投放分析"
FIRST = "# 一、核心结论"
HEADER = "日期,消耗元,展示,点击,成交订单,成交金额元".split(",")
MODULES = ()
MANUAL = (
    "项目负责人提供映射表。现场确认版本、账户归属与阈值。",
    "账户管理员提供千川只读权限。用本人会话核对一个已结束日。",
    "数据同事确认 Doris 三表的读取权限。逐分核对同日消耗。",
    "千川 MCP、Adam、百应和在线文档按需核对权限。",
)


def money(text):
    if not re.fullmatch(r"[0-9]{1,15}(?:\.[0-9]{1,2})?", text):
        raise InputError("金额须为非负元，最多两位小数，不带千分位")
    return Decimal(text)


def ratio(numerator, denominator, suffix=""):
    if not denominator:
        return "不可计算"
    return f"{Decimal(numerator) / denominator:.2f}{suffix}"


def metrics(cost, views, clicks, orders, revenue):
    return [f"{cost:.2f}", str(orders), ratio(cost, orders),
            ratio(revenue, cost), ratio(clicks * 100, views, "%"),
            ratio(orders * 100, clicks, "%"), ratio(cost * 1000, views)]


def summarize(rows):
    days = {}
    for day, cost, views, clicks, orders, revenue in rows:
        day = date.fromisoformat(day)
        if day in days:
            raise InputError("日期重复，请按单账户、每天一行重新汇总")
        days[day] = (money(cost), int_count(views), int_count(clicks),
                     int_count(orders), money(revenue))
    totals = [sum(col) for col in zip(*days.values())]
    total = metrics(*totals)
    cpa = total[2] + (" 元" if totals[3] else "（无成交）")
    result = [
        f"**所列 {len(days)} 天合计消耗 {total[0]} 元，成交 {total[1]} 单，CPA {cpa}，ROI {total[3]}。**",
        "", "| 日期 | 消耗（元） | 成交（单） | CPA（元） | ROI | CTR | CVR | CPM（元） |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for day, values in sorted(days.items()):
        result.append("| " + " | ".join([day.isoformat()] + metrics(*values)) + " |")
    result += ["| " + " | ".join(["合计"] + total) + " |", "",
               "仅汇总已提供日期。分母为零时不计算。缺失日期、退款、素材、直播及计划明细均未推断。",
               "下一步请核对完整日和双源消耗，再用分时与素材明细排查成本差异。"]
    return result


def int_count(value):
    if not re.fullmatch(r"[0-9]{1,15}", value):
        raise InputError("展示、点击和订单须为非负整数")
    return int(value)
