# 示例 3：API 中转月费估算（DeepSeek V3）

> 本示例基于离线演示样本（`--demo`）生成。配置环境变量 `SHANHAI_QUOTE_KEY` 后去掉 `--demo` 即可查询山海知序线上公开报价。

## 自然语言提问

> 「我每个月大约消耗 1500 万输入 Token、500 万输出 Token 跑 DeepSeek V3，帮我查山海知序的 API 中转报价并按预计月费排序，列出每家的计算过程。」

## 对应命令

```bash
python skills/shanhai-nexus/scripts/shanhai_quotes.py relay-cost \
  --model "DeepSeek V3" \
  --input-millions 15 \
  --output-millions 5 \
  --demo
```

## 预期输出示例（离线演示样本）

> **[离线演示数据 / Offline Demo Data]** 以下结果为内置脱敏模拟样本，仅用于功能演示，并非山海知序实时行情。

- 查询模型：`DeepSeek V3` | 月用量：输入 **15M** Token，输出 **5M** Token
- 数据覆盖：已拉取 **5 / 5** 条原始报价（完整覆盖） | 成功配对方案：**2** 个 | 信息不全/待核对：**1** 个

| 排名 | 商家 | 计价方案 | 输入单价(/1M) | 输出单价(/1M) | 计算过程 | 预计月费 | 观测时间 | 链接 |
| ---: | --- | --- | ---: | ---: | --- | ---: | --- | --- |
| 1 | 示例 API 中转站甲（模拟） | DeepSeek V3 | ¥1.60 | ¥6.40 | 15M × ¥1.60 + 5M × ¥6.40 | **¥56.00** | 2026-12-28T09:00:00Z | [商家页](https://shanhainexus.com/sites/demo-relay-alpha) · [来源](https://example.com/demo/relay-alpha/pricing) |
| 2 | 示例 API 中转站乙（模拟） | DeepSeek V3 | ¥2.00 | ¥8.00 | 15M × ¥2.00 + 5M × ¥8.00 | **¥70.00** | 2026-12-28T10:00:00Z | [商家页](https://shanhainexus.com/sites/demo-relay-beta) · [来源](https://example.com/demo/relay-beta/pricing) |

### 缺失报价或存在冲突的商家方案（未参与排序，未自动补全）

| 商家 | 方案 | 已知输入(/1M) | 已知输出(/1M) | 原因 | 链接 |
| --- | --- | ---: | ---: | --- | --- |
| 示例 API 中转站丙（仅输入报价模拟） | DeepSeek V3 | ¥1.20 | 缺失 | 缺失「每百万输出 Token」报价 | [商家页](https://shanhainexus.com/sites/demo-relay-gamma) |
