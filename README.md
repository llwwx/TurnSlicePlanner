<h1 align="center">TurnSlicePlanner</h1>

<p align="center"><strong>Truncate conversations without breaking complete turns.</strong></p>

<p align="center">
  <a href="https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB">
  <a href="LICENSE"><img alt="License: 0BSD" src="https://img.shields.io/badge/License-0BSD-27A07D"></a>
</p>

<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="examples/">Examples</a> · <a href="tests/">Tests</a></p>

<p align="center"><img src="assets/demo.svg" alt="Actual local verification results" width="850"></p>

## Install

Requires Python 3.11+. Install from source:

```bash
git clone https://github.com/llwwx/TurnSlicePlanner.git
cd TurnSlicePlanner
python -m pip install .
```

## What problem does it solve?

Conversation truncation must not retain a tool result while dropping its call, or split a multi-message exchange at an arbitrary token boundary. TurnSlicePlanner plans the longest **contiguous suffix of complete turns** that fits after a permanent prefix.

| Capability | Behavior |
| --- | --- |
| Permanent prefix | Always reserved, with explicit overflow reporting |
| Atomic turns | Only complete caller-supplied turns are retained or dropped |
| Pinned turns | Flag infeasibility rather than silently discard protected turns |
| Repair witness | Exact minimum feasible budget and additional tokens required |
| Original order | Retained message IDs are returned in original sequence |

**No network, model calls, tokenizer, GPU or third-party runtime dependencies.** The caller supplies token counts and constructs complete atomic turns.

## Quick start

```bash
turnsliceplanner examples/clean.json --json
turnsliceplanner examples/flagged.json --json
```

Or run directly: `python turnsliceplanner.py examples/clean.json --json`.

### Worked example: protect complete tool blocks

The [clean fixture](examples/clean.json) contains:

| Block | Message IDs | Tokens |
| --- | --- | ---: |
| Permanent prefix | sys | 3 |
| Older turn | a | 5 |
| Latest turn | call, result | 8 |
| **Budget** | | **11** |

The prefix and latest tool-call/result pair fit exactly (3 + 8). The older turn is removed atomically. Actual output:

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

The [flagged fixture](examples/flagged.json) pins the older turn. It must be kept together with the newer suffix, requiring 3 + 5 + 8 = 16 tokens. The same 11-token budget is infeasible:

```json
{"lost_pinned": ["old"], "minimum_feasible_budget": 16, "additional_tokens_needed": 5}
```

The excerpt above is from the actual `details` report. See both [complete JSON reports](examples/).

## Input contract

| Field | Type and limits |
| --- | --- |
| `budget` | Integer 0–1,000,000,000 |
| `prefix` | Message objects, may be empty |
| `turns` | Complete turns in chronological order (oldest first) |
| `turns[].id` | Unique nonempty turn ID |
| `turns[].pinned` | Optional Boolean, false by default |
| `turns[].messages` | Nonempty list of message objects |
| Message `id`, `tokens` | Globally unique nonempty message ID; integer token count 0–1,000,000,000 |

The application must group tool calls and corresponding results together before calling the planner.

## Python API

```python
import json
from pathlib import Path
from turnsliceplanner import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
if result["ok"]:
    print(result["details"]["retained_message_ids"])
else:
    print("Extra budget:", result["details"]["additional_tokens_needed"])
```

Only apply the proposed `retained_message_ids` when `ok` is true. A failed report is diagnostic evidence, not an authorized truncation plan.

## Exit codes and scope

| Exit | Meaning |
| --- | --- |
| 0 | Policy-feasible contiguous suffix |
| 1 | Prefix overflow or discarded pinned turn |
| 2 | Invalid input |

The planner does not parse provider-specific chat formats, validate tool-call semantics, skip newer turns, split a turn or summarize messages. The supplied token counts must include any relevant serialization overhead. It operates before truncation; it is not a post-compaction fidelity checker.

The tests enumerate candidate suffixes to verify selection and minimum-feasible-budget results. For value-based selection of independent chunks (instead of preserving a contiguous conversation suffix), see [ContextKnapsackLab](https://github.com/llwwx/ContextKnapsackLab).

## Development and verification

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

[GitHub Actions](https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml) checks builds and tests on Linux, Windows, and macOS. See [Contributing](CONTRIBUTING.md), [Changelog](CHANGELOG.md), and the [0BSD license](LICENSE).

Issues with reproducible counterexamples are welcome; please do not share private datasets, keys, or sensitive artifacts.
