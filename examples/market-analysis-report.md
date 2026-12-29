# 示例 2：市场行情分析与报价评估

> 本示例基于离线演示样本（`--demo`）生成。配置环境变量 `SHANHAI_QUOTE_KEY` 后去掉 `--demo` 即可查询山海知序线上公开报价。

## 自然语言提问

> 「有人报价 125 元帮我代充一个月 ChatGPT Plus，帮我查一下山海知序的市场行情，看看最低价、最高价、中位数、四分位区间是多少，125 元算贵还是便宜？」

## 对应命令

```bash
python skills/shanhai-nexus/scripts/shanhai_quotes.py analyze \
  --category ai \
  --product ChatGPT \
  --tier Plus \
  --period month \
  --delivery topup \
  --compare-price 125 \
  --demo
```

## 预期输出示例（离线演示样本）

> **[离线演示数据 / Offline Demo Data]** 以下结果为内置脱敏模拟样本，仅用于功能演示，并非山海知序实时行情。

- 筛选条件：`category=ai`, `product=ChatGPT`, `tier=Plus`, `period=month`, `delivery=topup`
- 数据覆盖：已获取 **5 / 5** 条（1/1 页，完整覆盖）

### AI 订阅 / ChatGPT / Plus / 月 / 代充

| 指标 | 数值 |
| --- | ---: |
| 有效报价数 | 5 |
| 去重商家数 | 5 |
| 第三方参考价条数 | 3 |
| 最低价 | ¥118.00 |
| 四分位区间 (Q1–Q3) | ¥124.50 – ¥135.00 |
| 中位数 | ¥129.00 |
| 平均价 | ¥129.70 |
| 最高价 | ¥142.00 |

- 最低价来源：示例商家 A（模拟）（[商家页](https://shanhainexus.com/sites/demo-merchant-a)） · ChatGPT Plus 月付代充（演示样本） · 观测时间 2026-12-28T08:30:00Z（第三方参考价）
- 最高价来源：示例商家 E（模拟）（[商家页](https://shanhainexus.com/sites/demo-merchant-e)） · ChatGPT Plus 正规卡代充月付（演示样本） · 观测时间 2026-12-28T14:00:00Z（第三方参考价）
- 指定报价对比（¥125.00）：较中位数 -¥4.00（-3.10%），处于约 **40.0%** 分位，常见四分位区间（Q1–Q3 内）。

## 严谨性说明

- 如果线上某类目匹配总数超出分页上限导致未完整覆盖，脚本会自动跳过全市场统计并提示缩小筛选范围，绝不拿价格升序的前几条结果冒充全市场行情。
- 低价不代表更可靠；下单前请点击商家详情页核查历史口碑与原商品页条款。
