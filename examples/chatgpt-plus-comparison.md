# 示例 1：AI 订阅智能比价（ChatGPT Plus 月付代充）

> 本示例基于离线演示样本（`--demo`）生成，结果标注为模拟数据。配置环境变量 `SHANHAI_QUOTE_KEY` 后去掉 `--demo` 即可查询山海知序线上公开报价。

## 自然语言提问

> 「帮我查一下山海知序上 ChatGPT Plus 月付代充的公开报价，按价格从低到高排前 5 个，顺便给我商家详情和原商品链接。」

## 对应命令

```bash
python skills/shanhai-nexus/scripts/shanhai_quotes.py compare \
  --category ai \
  --product ChatGPT \
  --tier Plus \
  --period month \
  --delivery topup \
  --sort price_asc \
  --limit 5 \
  --demo
```

## 预期输出示例（离线演示样本）

> **[离线演示数据 / Offline Demo Data]** 以下结果为内置脱敏模拟样本，仅用于功能演示，并非山海知序实时行情。

- 筛选条件：`category=ai`, `product=ChatGPT`, `tier=Plus`, `period=month`, `delivery=topup`, `sort=price_asc` | 匹配总数：**5** | 当前展示：第 1 页（本页 5 条，每页上限 5 条）

| 商家 | 商品/套餐 | 交付方式 | 周期/单位 | 人民币报价 | 观测时间 | 备注 | 链接 |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| 示例商家 A（模拟） | ChatGPT Plus 月付代充（演示样本） | 代充 | 月 | ¥118.00 | 2026-12-28T08:30:00Z | 第三方参考价 | [商家页](https://shanhainexus.com/sites/demo-merchant-a) · [原商品页](https://example.com/demo/chatgpt-plus-topup-a) |
| 示例商家 B（模拟） | ChatGPT Plus 官方直充 1 个月（演示样本） | 代充 | 月 | ¥124.50 | 2026-12-28T10:15:00Z | 常规观测 | [商家页](https://shanhainexus.com/sites/demo-merchant-b) · [原商品页](https://example.com/demo/chatgpt-plus-topup-b) |
| 示例商家 C（模拟） | ChatGPT Plus 个人账号代充月卡（演示样本） | 代充 | 月 | ¥129.00 | 2026-12-28T12:00:00Z | 第三方参考价 | [商家页](https://shanhainexus.com/sites/demo-merchant-c) · [原商品页](https://example.com/demo/chatgpt-plus-topup-c) |
| 示例商家 D（模拟） | ChatGPT Plus 月付代充（演示样本） | 代充 | 月 | ¥135.00 | 2026-12-28T13:20:00Z | 常规观测 | [商家页](https://shanhainexus.com/sites/demo-merchant-d) |
| 示例商家 E（模拟） | ChatGPT Plus 正规卡代充月付（演示样本） | 代充 | 月 | ¥142.00 | 2026-12-28T14:00:00Z | 第三方参考价 | [商家页](https://shanhainexus.com/sites/demo-merchant-e) · [原商品页](https://example.com/demo/chatgpt-plus-topup-e) |

## 说明

- 如果查询时未指定 `--delivery`，返回结果会严格按「代充」「成品号」「共享席位」「官方订阅」自动分桶展示，避免把不同交付方式混为一谈。
- 如需结构化结果供程序处理，可追加 `--format json`。
