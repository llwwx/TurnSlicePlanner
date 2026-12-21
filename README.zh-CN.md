<h1 align="center">TurnSlicePlanner</h1>

<p align="center"><strong>以完整轮次为单位安全规划对话截断。</strong></p>

<p align="center">
  <a href="https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB">
  <a href="LICENSE"><img alt="License: 0BSD" src="https://img.shields.io/badge/License-0BSD-27A07D"></a>
</p>

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong> · <a href="examples/">示例</a> · <a href="tests/">测试</a></p>

<p align="center"><img src="assets/demo.svg" alt="真实本地验证结果" width="850"></p>

## 安装

需要 Python 3.11+；从源码安装：

```bash
git clone https://github.com/llwwx/TurnSlicePlanner.git
cd TurnSlicePlanner
python -m pip install .
```

## 解决什么问题？

上下文截断不能只保留工具结果、却丢弃对应工具调用，也不能随意在多条消息组成的轮次中间截断。TurnSlicePlanner 在固定前缀之后，计算预算内最长的**连续完整轮次后缀**。

| 能力 | 行为 |
| --- | --- |
| 固定前缀 | 优先保留，并明确报告预算溢出 |
| 原子轮次 | 仅完整保留或完整删除调用方提供的轮次 |
| 固定轮次 | 不无声舍弃受保护轮次，而是标记不可行 |
| 修复诊断 | 给出精确的最小可行预算及所需额外 token |
| 原始顺序 | 返回按原始顺序排列的保留消息 ID |

**不需要网络、模型调用、分词器、GPU 或额外依赖。** token 数及原子轮次定义由调用方提供。

## 快速开始

```bash
turnsliceplanner examples/clean.json --json
turnsliceplanner examples/flagged.json --json
```

也可直接运行源码：`python turnsliceplanner.py examples/clean.json --json`。

### 真实样例：完整保留工具调用与结果

[正常样例](examples/clean.json)包括：

| 区块 | 消息 ID | Token |
| --- | --- | ---: |
| 固定前缀 | sys | 3 |
| 较早轮次 | a | 5 |
| 最新轮次 | call、result | 8 |
| **总预算** | | **11** |

固定前缀和最新的工具调用/结果组合恰好适配 11 token（3 + 8），较早轮次被完整舍弃。实际输出：

```json
{
  "schema_version": 1,
  "ok": true,
  "summary": {
    "budget": 11,
    "prefix_tokens": 3,
    "used_tokens": 11,
    "retained_turns": 1,
    "dropped_turns": 1
  },
  "details": {
    "retained": ["latest"],
    "dropped": ["old"],
    "retained_message_ids": ["sys", "call", "result"],
    "lost_pinned": [],
    "prefix_overflow": 0,
    "minimum_feasible_budget": 3,
    "additional_tokens_needed": 0,
    "feasible": true
  }
}
```

[异常样例](examples/flagged.json)将较早轮次设置为固定轮次。基于连续后缀约束，它必须与全部更新轮次共同保留，因此需要 3 + 5 + 8 = 16 token。原 11-token 预算不可行，实际报告包含：

```json
{"lost_pinned": ["old"], "minimum_feasible_budget": 16, "additional_tokens_needed": 5}
```

上例是 `details` 字段节选。两份[完整 JSON 报告](examples/)均附在仓库内。

## 输入协议

| 字段 | 类型及限制 |
| --- | --- |
| `budget` | 整数，0–1,000,000,000 |
| `prefix` | 消息对象数组，可为空 |
| `turns` | 按时间顺序排列（从旧到新）的完整轮次 |
| `turns[].id` | 唯一非空轮次 ID |
| `turns[].pinned` | 可选布尔值，默认 false |
| `turns[].messages` | 非空的消息对象列表 |
| 消息 `id`、`tokens` | 全局唯一的非空消息 ID；整数 token 数，0–1,000,000,000 |

调用方需在使用前将工具调用和对应结果组成同一个原子轮次。

## Python 接口

```python
import json
from pathlib import Path
from turnsliceplanner import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
if result["ok"]:
    print(result["details"]["retained_message_ids"])
else:
    print("还需 token：", result["details"]["additional_tokens_needed"])
```

只有 `ok=true` 时才能应用 `retained_message_ids`。不可行报告是诊断证据，不是可直接执行的截断方案。

## 退出码与适用边界

| 退出码 | 含义 |
| --- | --- |
| 0 | 获得满足策略的连续后缀 |
| 1 | 固定前缀溢出或固定轮次丢失 |
| 2 | 输入无效 |

工具不解析模型供应商专用消息格式、不验证工具调用语义、不跳过更新轮次、不拆分轮次，也不执行摘要。token 数需要包含实际应用中的序列化开销。它进行截断前的规划，而非截断后的完整性验证。

测试通过枚举候选后缀核验选取结果及最小可行预算。若任务是独立片段的效用选取（不要求保留连续对话后缀），可参考 [ContextKnapsackLab](https://github.com/llwwx/ContextKnapsackLab)。

## 开发与验证

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

[GitHub Actions](https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml) 验证 Linux、Windows、macOS 上的构建与测试。查看[贡献指南](CONTRIBUTING.md)、[更新记录](CHANGELOG.md)及[开源许可证](LICENSE)。

欢迎提交可独立复现的缺陷与最小测试样例；请勿附带私有数据、密钥或敏感工件。
