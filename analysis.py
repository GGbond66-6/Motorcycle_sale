# -*- coding: utf-8 -*-
"""
Analyzing Motorcycle Part Sales — 可复现数据分析脚本
=====================================================

数据来源：
    DataCamp 项目 "Analyzing Motorcycle Part Sales" 的 sales 数据集
    （摩托车配件销售订单，2021-06-01 ~ 2021-08-28，共 1000 条）

运行方式：
    python analysis.py

输出：
    数据质量检查结果 + 多维度聚合指标（打印到控制台）
    并将核心结果写入 analysis_results.csv

依赖：
    仅标准库（csv / collections），无需额外安装第三方包
"""

import csv
import os
from collections import defaultdict, Counter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_FILE = os.path.join(BASE_DIR, "sales_raw.csv")
OUT_FILE = os.path.join(BASE_DIR, "analysis_results.csv")

MONTH_NAME = {6: "June", 7: "July", 8: "August"}


def load_rows(path):
    """读取 CSV，返回 list[dict]。兼容带 BOM 的 UTF-8。"""
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def net_revenue(row):
    """净收入 = total * (1 - payment_fee)。payment_fee 是费率（0/0.01/0.03）。"""
    return float(row["total"]) * (1 - float(row["payment_fee"]))


def quality_check(rows):
    """数据质量与异常检查。返回一个 dict 汇总。"""
    fields = list(rows[0].keys())
    result = {"总行数": len(rows), "字段": fields}

    # 缺失值
    result["缺失值"] = {
        col: sum(1 for r in rows if r[col].strip() == "") for col in fields
    }

    # 重复值
    order_numbers = [r["order_number"] for r in rows]
    result["order_number_重复"] = len(order_numbers) - len(set(order_numbers))
    seen, dup = set(), 0
    for r in rows:
        t = tuple(r.values())
        if t in seen:
            dup += 1
        seen.add(t)
    result["整行重复"] = dup

    # 枚举值分布
    result["枚举值"] = {
        col: dict(Counter(r[col] for r in rows))
        for col in ["warehouse", "client_type", "payment", "product_line"]
    }

    # 日期范围
    dates = [r["date"][:10] for r in rows]
    result["日期范围"] = (min(dates), max(dates))
    result["月份分布"] = dict(sorted(Counter(d[:7] for d in dates).items()))

    # 支付方式 vs 费率 交叉校验
    cross = defaultdict(set)
    for r in rows:
        cross[r["payment"]].add(r["payment_fee"])
    result["支付费率对应"] = {k: sorted(v) for k, v in cross.items()}

    # total = quantity * unit_price 校验（发现 unit_price 是四舍五入的展示值）
    mismatch = 0
    max_diff = 0.0
    for r in rows:
        q = int(r["quantity"])
        up = float(r["unit_price"])
        tot = float(r["total"])
        diff = abs(tot - q * up)
        if diff > 0.01:
            mismatch += 1
            max_diff = max(max_diff, diff)
    result["total_quantity_unitprice_不符"] = mismatch
    result["total_偏差最大"] = round(max_diff, 4)

    # 负值检查
    result["负值"] = {
        col: sum(1 for r in rows if float(r[col]) < 0)
        for col in ["quantity", "unit_price", "total", "payment_fee"]
    }

    return result


def aggregate_analysis(rows):
    """多维度聚合分析。返回一个 dict 汇总。"""
    out = {}

    total_sales = sum(float(r["total"]) for r in rows)
    total_fee = sum(float(r["total"]) * float(r["payment_fee"]) for r in rows)
    net = total_sales - total_fee
    out["总销售额"] = round(total_sales, 2)
    out["总手续费"] = round(total_fee, 2)
    out["总净收入"] = round(net, 2)
    out["平均手续费率_pct"] = round(total_fee / total_sales * 100, 2)

    # 客户类型
    d = defaultdict(lambda: [0, 0.0])
    for r in rows:
        d[r["client_type"]][0] += 1
        d[r["client_type"]][1] += net_revenue(r)
    out["客户类型"] = {
        t: {
            "订单数": d[t][0],
            "订单占比_pct": round(d[t][0] / len(rows) * 100, 2),
            "净收入": round(d[t][1], 2),
            "净收入占比_pct": round(d[t][1] / net * 100, 2),
            "单笔净收入": round(d[t][1] / d[t][0], 2),
        }
        for t in sorted(d)
    }

    # 产品线（全部客户）
    pl = defaultdict(float)
    for r in rows:
        pl[r["product_line"]] += net_revenue(r)
    out["产品线净收入"] = {
        k: round(v, 2) for k, v in sorted(pl.items(), key=lambda x: -x[1])
    }

    # 月份
    mo = defaultdict(float)
    for r in rows:
        mo[int(r["date"][5:7])] += net_revenue(r)
    out["月份净收入"] = {MONTH_NAME[m]: round(v, 2) for m, v in sorted(mo.items())}

    # 仓库
    wa = defaultdict(float)
    for r in rows:
        wa[r["warehouse"]] += net_revenue(r)
    out["仓库净收入"] = {
        k: round(v, 2) for k, v in sorted(wa.items(), key=lambda x: -x[1])
    }

    # 支付方式
    pay = defaultdict(lambda: [0, 0.0])
    for r in rows:
        pay[r["payment"]][0] += 1
        pay[r["payment"]][1] += net_revenue(r)
    out["支付方式"] = {
        p: {"订单数": pay[p][0], "净收入": round(pay[p][1], 2)} for p in sorted(pay)
    }

    # 产品线量价关系
    pq = defaultdict(lambda: [0, 0.0, 0])
    for r in rows:
        pq[r["product_line"]][0] += 1
        pq[r["product_line"]][1] += net_revenue(r)
        pq[r["product_line"]][2] += int(r["quantity"])
    out["产品线量价"] = {
        k: {
            "订单数": v[0],
            "销量件数": v[2],
            "净收入": round(v[1], 2),
            "平均单价": round(v[1] / v[2], 2),
        }
        for k, v in sorted(pq.items(), key=lambda x: -x[1][1])
    }

    # Wholesale 净收入矩阵（官方任务核心）
    wh = [r for r in rows if r["client_type"] == "Wholesale"]
    wh_net = sum(net_revenue(r) for r in wh)
    out["Wholesale净收入"] = round(wh_net, 2)
    out["Wholesale净收入占比_pct"] = round(wh_net / net * 100, 2)

    key = defaultdict(float)
    for r in wh:
        m = int(r["date"][5:7])
        key[(r["product_line"], m, r["warehouse"])] += net_revenue(r)
    out["Wholesale矩阵行数"] = len(key)
    out["Wholesale矩阵"] = [
        {
            "product_line": p,
            "month": MONTH_NAME[m],
            "warehouse": w,
            "net_revenue": round(v, 2),
        }
        for (p, m, w), v in sorted(key.items(), key=lambda x: (x[0][0], x[0][1], -x[1]))
    ]

    return out


def write_results_csv(out):
    """把核心结果扁平化写入 CSV，便于查看。"""
    rows_out = [["维度", "类别", "数值"]]
    rows_out.append(["全局", "总销售额", out["总销售额"]])
    rows_out.append(["全局", "总手续费", out["总手续费"]])
    rows_out.append(["全局", "总净收入", out["总净收入"]])
    rows_out.append(["全局", "平均手续费率(%)", out["平均手续费率_pct"]])

    for t, info in out["客户类型"].items():
        rows_out.append(["客户类型", f"{t}-订单数", info["订单数"]])
        rows_out.append(["客户类型", f"{t}-净收入", info["净收入"]])
        rows_out.append(["客户类型", f"{t}-净收入占比(%)", info["净收入占比_pct"]])

    for k, v in out["产品线净收入"].items():
        rows_out.append(["产品线净收入", k, v])

    for k, v in out["月份净收入"].items():
        rows_out.append(["月份净收入", k, v])

    for k, v in out["仓库净收入"].items():
        rows_out.append(["仓库净收入", k, v])

    with open(OUT_FILE, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerows(rows_out)
    print(f"[结果已写入] {OUT_FILE}")


def main():
    rows = load_rows(RAW_FILE)
    print("=" * 60)
    print("摩托车配件销售数据分析")
    print("=" * 60)

    # 1. 数据质量
    q = quality_check(rows)
    print("\n【1. 数据质量检查】")
    print(f"  总行数: {q['总行数']}")
    print(f"  字段: {', '.join(q['字段'])}")
    print(f"  缺失值: {q['缺失值']}")
    print(f"  order_number 重复: {q['order_number_重复']}，整行重复: {q['整行重复']}")
    print(f"  日期范围: {q['日期范围'][0]} ~ {q['日期范围'][1]}")
    print(f"  支付方式→费率: {q['支付费率对应']}")
    print(f"  负值: {q['负值']}")
    print(f"  total 与 quantity*unit_price 不符: {q['total_quantity_unitprice_不符']} 条"
          f"（最大偏差 {q['total_偏差最大']}，根因: unit_price 为四舍五入展示值）")

    # 2. 多维分析
    a = aggregate_analysis(rows)
    print("\n【2. 全局指标】")
    print(f"  总销售额: ${a['总销售额']:,.2f}")
    print(f"  总手续费: ${a['总手续费']:,.2f}")
    print(f"  总净收入: ${a['总净收入']:,.2f}")
    print(f"  平均手续费率: {a['平均手续费率_pct']}%")

    print("\n【3. 客户类型】")
    for t, info in a["客户类型"].items():
        print(f"  {t}: 订单{info['订单数']}({info['订单占比_pct']}%) "
              f"净收入${info['净收入']:,.2f}({info['净收入占比_pct']}%) "
              f"单笔${info['单笔净收入']:,.2f}")

    print("\n【4. 产品线净收入（全部客户）】")
    for k, v in a["产品线净收入"].items():
        print(f"  {k}: ${v:,.2f}")

    print("\n【5. 月份净收入】")
    for k, v in a["月份净收入"].items():
        print(f"  {k}: ${v:,.2f}")

    print("\n【6. 仓库净收入】")
    for k, v in a["仓库净收入"].items():
        print(f"  {k}: ${v:,.2f}")

    print("\n【7. 支付方式】")
    for p, info in a["支付方式"].items():
        print(f"  {p}: 订单{info['订单数']} 净收入${info['净收入']:,.2f}")

    print("\n【8. 产品线量价关系】")
    for k, info in a["产品线量价"].items():
        print(f"  {k}: 订单{info['订单数']} 销量{info['销量件数']}件 "
              f"净收入${info['净收入']:,.2f} 平均单价${info['平均单价']:,.2f}")

    print("\n【9. Wholesale 净收入（官方任务核心）】")
    print(f"  Wholesale 总净收入: ${a['Wholesale净收入']:,.2f}"
          f"（占总净收入 {a['Wholesale净收入占比_pct']}%）")

    write_results_csv(a)
    print("\n分析完成。")


if __name__ == "__main__":
    main()
