[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="TurnSlicePlanner · 保留对话的依赖链" width="100%">

**按词元预算保留完整对话轮次，同时计入固定轮次依赖的历史消息。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

3 个词元的前缀加上 8 个词元的最新轮次刚好放得下。但最新轮次已固定且依赖更早的 5 个词元。完整保留需要 16 个词元，预算还差 5 个。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python turnsliceplanner.py examples/dependencies.json --json
```

[输入](examples/dependencies.json) → [完整报告](examples/dependencies.report.json)，`REVIEW`，退出码 `1`。

<img src="assets/concept.zh-CN.svg" alt="前缀与最新一轮合计 11 个词元。最新一轮依赖的历史轮次再占 5 个，最低可行预算为 16。" width="100%">

> 把预算提高 5，或重新检查固定轮次及其依赖。当前方案只保留前缀，避免保留不完整的轮次。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

```json
{
  "budget": 11,
  "prefix_tokens": 3,
  "used_tokens": 3,
  "retained_turns": 0,
  "dropped_turns": 2,
  "dependency_drops": 1
}
```

</details>

## 如何确定满足依赖的切分点

在轮次的 `depends_on` 中填写互不重复的**更早轮次 ID**。反向扫描找出所有保留轮次的前置项都在场的切分点，再选预算内最长的连续后缀。这可能比只计算词元多删几轮，额外舍弃的轮次列在 `details.dependency_drops`。

需强制保留的轮次应设 `pinned: true`。最小预算包括全部前置轮次、中间轮次与更晚的轮次。没有固定轮次时，舍弃所有轮次也可能可行。永久前缀仍计入预算。依赖由调用方声明，工具不根据消息文字推断。

## 为什么用 TurnSlicePlanner

- 工具结果与调用分离。
- 固定轮次被挤出窗口。
- 前缀消耗全部词元预算。

## 工作原理

先预留前缀，再按完整轮次计算可保留的连续后缀。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python turnsliceplanner.py examples/clean.json
python -m pip install .
turnsliceplanner examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
turnsliceplanner examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="TurnSlicePlanner 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from turnsliceplanner import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["turns"][0]["pinned"] = True
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "budget": 11,
  "prefix_tokens": 3,
  "used_tokens": 11,
  "retained_turns": 1,
  "dropped_turns": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
turnsliceplanner examples/clean.json --json > report.json
```

## 输入与输出

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `budget` | `11` | `11` |
| `prefix` | 数组 (1) | 数组 (1) |
| `turns` | 数组 (2) | 数组 (2) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `budget` | `11` | `11` |
| `prefix_tokens` | `3` | `3` |
| `used_tokens` | `11` | `11` |
| `retained_turns` | `1` | `1` |
| `dropped_turns` | `1` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
turnsliceplanner [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

具体假设和边界条件见下方使用详解。

## 使用详解

### 安装

需要 Python 3.11+；从源码安装：

```bash
git clone https://github.com/llwwx/TurnSlicePlanner.git
cd TurnSlicePlanner
python -m pip install .
```

### 解决什么问题？

上下文截断不能只保留工具结果、却丢弃对应工具调用，也不能随意在多条消息组成的轮次中间截断。TurnSlicePlanner 在固定前缀之后，计算预算内最长的**连续完整轮次后缀**。

| 能力 | 行为 |
| --- | --- |
| 固定前缀 | 优先保留，并明确报告预算溢出 |
| 原子轮次 | 仅完整保留或完整删除调用方提供的轮次 |
| 固定轮次 | 不无声舍弃受保护轮次，而是标记不可行 |
| 修复诊断 | 给出精确的最小可行预算及所需额外 token |
| 原始顺序 | 返回按原始顺序排列的保留消息 ID |

**不需要网络、模型调用、分词器、GPU 或额外依赖。** token 数及原子轮次定义由调用方提供。

### 快速开始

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

### 输入协议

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

### Python 接口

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

### 退出码与适用边界

| 退出码 | 含义 |
| --- | --- |
| 0 | 获得满足策略的连续后缀 |
| 1 | 固定前缀溢出或固定轮次丢失 |
| 2 | 输入无效 |

工具不解析模型供应商专用消息格式、不验证工具调用语义、不跳过更新轮次、不拆分轮次，也不执行摘要。token 数需要包含实际应用中的序列化开销。它进行截断前的规划，而非截断后的完整性验证。

测试通过枚举候选后缀核验选取结果及最小可行预算。若任务是独立片段的效用选取（不要求保留连续对话后缀），可参考 [ContextKnapsackLab](https://github.com/llwwx/ContextKnapsackLab)。

### 开发与验证

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

[GitHub Actions](https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml) 验证 Linux、Windows、macOS 上的构建与测试。查看[贡献指南](CONTRIBUTING.md)、[更新记录](CHANGELOG.md)及[开源许可证](LICENSE)。

欢迎提交可独立复现的缺陷与最小测试样例；请勿附带私有数据、密钥或敏感工件。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
