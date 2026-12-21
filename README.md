# TurnSlicePlanner

[![CI](https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/llwwx/TurnSlicePlanner/actions/workflows/ci.yml)

**Keep the newest complete turns without splitting atomic tool blocks.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Compute the longest contiguous suffix of completed conversation turns that fits the budget after a permanent prefix. If an explicitly pinned turn is discarded or the prefix overflows, return an infeasibility witness rather than silently dropping it.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
turnsliceplanner examples/clean.json
turnsliceplanner examples/flagged.json --json
```

Or run without installing: `python turnsliceplanner.py examples/clean.json`.

## Input contract

budget integer tokens; prefix list of unique id/tokens; turns chronological list of {id, pinned optional, messages:[{id,tokens}]}. Caller constructs atomic complete turns including all tool calls/results. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from turnsliceplanner import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
budget: 11
prefix_tokens: 3
used_tokens: 11
retained_turns: 1
dropped_turns: 1
exit: 0
```
### Flagged fixture

```text
budget: 11
prefix_tokens: 3
used_tokens: 11
retained_turns: 1
dropped_turns: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Does not parse provider-specific message formats or select semantic importance. No partial turn, no skipping newer turns, no automatic summarization. Unlike a compaction regression checker it plans before truncation.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

The `retained_message_ids` list provides the actual message selection, in original order; apply it only if `ok` is true. If the plan is infeasible, `minimum_feasible_budget` is the exact cost required to retain the prefix and every pinned turn without splitting or skipping newer turns. `additional_tokens_needed` gives the increase over the supplied budget (zero when feasible).
