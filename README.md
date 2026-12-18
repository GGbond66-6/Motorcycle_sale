# Analyzing Motorcycle Part Sales — 数据分析项目

基于 DataCamp「Analyzing Motorcycle Part Sales」项目的数据分析实战，覆盖数据质量检查、净收入多维分析、结论提炼与可复现脚本。

## 项目简介

某摩托车配件公司运营 3 个仓库，面向零售与批发两类客户，销售 6 类配件，支持 3 种支付方式（现金 0% / 转账 1% / 信用卡 3% 手续费）。本项目通过 SQL 思路 + Python 实现，拆解「批发业务净收入」在产品线、月份、仓库三个维度上的分布，输出可指导资源配置与营销决策的结论。

**核心指标**：净收入 = `total × (1 − payment_fee)`

## 目录结构

```
.
├── sales_raw.csv          # 原始数据集（1000 条订单）
├── sales.csv              # 规范化数据集（去除冗余 index 列，日期标准化）
├── analysis.py            # 可复现分析脚本（标准库，无第三方依赖）
├── analysis_results.csv   # 分析结果汇总表
├── 分析报告.md             # 完整分析报告
└── README.md              # 本文件
```

## 快速开始

```bash
# 运行完整分析（数据质量 + 多维聚合，结果打印到控制台并写入 analysis_results.csv）
python analysis.py
```

> 依赖：仅 Python 标准库（`csv`、`collections`），无需安装第三方包。

## 数据集字段

| 字段 | 含义 |
|------|------|
| `order_number` | 唯一订单号 |
| `date` | 下单日期（2021-06-01 ~ 2021-08-28） |
| `warehouse` | 仓库（North / Central / West） |
| `client_type` | 客户类型（Retail / Wholesale） |
| `product_line` | 产品线（6 类） |
| `quantity` | 购买数量 |
| `unit_price` | 单价（美元，四舍五入展示值） |
| `total` | 成交总额（美元，精确值） |
| `payment` | 支付方式（Cash / Credit card / Transfer） |
| `payment_fee` | 支付手续费率（0 / 0.01 / 0.03） |

## 核心结论

1. **批发客户是关键少数**：仅占 22.5% 订单量，却贡献 55.6% 净收入，单笔价值是零售的 4.3 倍。
2. **产品线双主力格局**：Suspension & traction + Frame & body 合计贡献近 49% 净收入。
3. **仓库资源失衡**：Central 贡献 49.1% 净收入，West 仅 16.2%。
4. **8 月是旺季**：净收入 $98,653，为三个月最高。

## 数据质量说明

- 数据整体干净：无缺失、无重复、无负值、日期连续、枚举规范。
- 唯一异常：`total ≠ quantity × unit_price`（556 条）。根因为 `unit_price` 是四舍五入到 2 位的展示值，`total` 才是精确成交额。**不影响净收入分析**（净收入只依赖精确字段 `total` 和 `payment_fee`）。

## 许可证

本项目数据来自 DataCamp 公开练习项目，仅用于学习与技能展示。
