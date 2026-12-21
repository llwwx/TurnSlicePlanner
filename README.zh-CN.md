# TurnSlicePlanner · 完整轮次上下文截断规划

![真实合成样例结果](assets/demo.svg)

Python 3.11+，纯标准库，无需 GPU 或 API 密钥。本地运行：

```bash
python -m pip install .
turnsliceplanner examples/clean.json
turnsliceplanner examples/flagged.json --json
```

输出 JSON 中的 summary 是摘要、details 是具体结果；退出码 0 为通过、1 为发现问题、2 为输入有误。示例和实际结果均在 examples/。
输入字段和方法边界见 [英文完整 README](README.md)。测试命令：`python -m unittest discover -s tests -v`。

`retained_message_ids` 为原始顺序的最终消息列表，仅在 ok=true 时应用。若不可行，`minimum_feasible_budget` 给出保留前缀、所有固定轮次及更新完整轮次所需的最小预算；`additional_tokens_needed` 是还需增加的 token 数。
