**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="TurnSlicePlanner · Keep the whole conversation chain" width="100%">

**Plan which complete conversation turns fit a token budget, including earlier turns required by pinned messages.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

The 3-token prefix and the 8-token latest turn fit exactly. But that pinned turn refers to an earlier 5-token turn. Keeping the whole exchange requires 16 tokens, five more than the budget.

From the checkout with Python 3.11 or later

```bash
python turnsliceplanner.py examples/dependencies.json --json
```

[Input](examples/dependencies.json) → [Full report](examples/dependencies.report.json) · `REVIEW` · exit `1`.

<img src="assets/concept.svg" alt="The prefix and latest turn use 11 tokens. The earlier turn they need adds 5, making 16 the minimum feasible budget." width="100%">

> Raise the budget by five or review the pin and dependency. The current plan preserves only the prefix to avoid an incomplete turn.

<details>
<summary>Inspect the JSON example</summary>

Reported `summary`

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

## How dependency-aware cuts work

Use `depends_on` on a turn to list distinct **earlier turn IDs**. A reverse scan finds cuts that keep all prerequisites of retained turns. The planner chooses the longest such contiguous suffix that fits. A cut may therefore drop more turns than a token-only calculation. `details.dependency_drops` lists these additional omissions.

Pin required turns with `pinned: true`. The minimum budget includes all prerequisites, intervening turns and newer turns. Without a pin, dropping every turn may be feasible. The permanent prefix still counts. Dependencies are explicit and never inferred from message text.

## Why TurnSlicePlanner?

- A tool result loses its call.
- A pinned turn falls out of context.
- A prefix consumes the available tokens.

## How it works

Keep the newest complete turns without splitting atomic tool blocks.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python turnsliceplanner.py examples/clean.json
python -m pip install .
turnsliceplanner examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
turnsliceplanner examples/flagged.json
```

<img src="assets/demo.svg" alt="TurnSlicePlanner terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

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

Expected summary

```json
{
  "budget": 11,
  "prefix_tokens": 3,
  "used_tokens": 11,
  "retained_turns": 1,
  "dropped_turns": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
turnsliceplanner examples/clean.json --json > report.json
```

## Input and output

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `budget` | `11` | `11` |
| `prefix` | array (1) | array (1) |
| `turns` | array (2) | array (2) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `budget` | `11` | `11` |
| `prefix_tokens` | `3` | `3` |
| `used_tokens` | `11` | `11` |
| `retained_turns` | `1` | `1` |
| `dropped_turns` | `1` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
turnsliceplanner [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

The field guide below describes the assumptions and edge cases for this calculation.

## Field guide

### Install

Requires Python 3.11+. Install from source:

```bash
git clone https://github.com/llwwx/TurnSlicePlanner.git
cd TurnSlicePlanner
python -m pip install .
```

### What problem does it solve?

Conversation truncation must not retain a tool result while dropping its call, or split a multi-message exchange at an arbitrary token boundary. TurnSlicePlanner plans the longest **contiguous suffix of complete turns** that fits after a permanent prefix.

| Capability | Behavior |
| --- | --- |
| Permanent prefix | Always reserved, with explicit overflow reporting |
| Atomic turns | Only complete caller-supplied turns are retained or dropped |
| Pinned turns | Flag infeasibility rather than silently discard protected turns |
| Repair witness | Exact minimum feasible budget and additional tokens required |
| Original order | Retained message IDs are returned in original sequence |

**No network, model calls, tokenizer, GPU or third-party runtime dependencies.** The caller supplies token counts and constructs complete atomic turns.

### Quick start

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

### Input contract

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

### Python API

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

### Exit codes and scope

| Exit | Meaning |
| --- | --- |
| 0 | Policy-feasible contiguous suffix |
| 1 | Prefix overflow or discarded pinned turn |
| 2 | Invalid input |

The planner does not parse provider-specific chat formats, validate tool-call semantics, skip newer turns, split a turn or summarize messages. The supplied token counts must include any relevant serialization overhead. It operates before truncation; it is not a post-compaction fidelity checker.

The tests enumerate candidate suffixes to verify selection and minimum-feasible-budget results. For value-based selection of independent chunks (instead of preserving a contiguous conversation suffix), see [ContextKnapsackLab](https://github.com/llwwx/ContextKnapsackLab).

### Development and verification

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

[GitHub Actions](https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml) checks builds and tests on Linux, Windows, and macOS. See [Contributing](CONTRIBUTING.md), [Changelog](CHANGELOG.md), and the [0BSD license](LICENSE).

Issues with reproducible counterexamples are welcome; please do not share private datasets, keys, or sensitive artifacts.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
