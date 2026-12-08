# Try it in five minutes

1. Open two fresh chats with the same assistant and model setting. Disable memory, retrieval and tools if those controls are available.
2. Paste the calibration task below into the first chat.
3. In the second chat, paste the [activation](cognition/activation.md), followed by the same task in the same message. Paste only those two items.
4. Compare both answers against [the calibration key](benchmarks/verification/rubrics.json). Check the explanation as well as the exact answer fields. Keep any failed answer and record the displayed model and settings.

Use a fresh session and Condition B from the [configurations](experiments/configurations/pilot-v0.1.json) for a stronger comparison. Familiarity with this public example and assistant settings can affect the result. See the [replication guide](replication/GUIDE.md) for a controlled run.

## Calibration task

The prompt below also appears in the [machine-readable benchmark](benchmarks/development/tasks.json).

```text
A test pump is warm and flow is low. For this toy system, either the filter is clogged or the motor is failing. Either fault causes both readings, and exactly one fault is present. The test replaces the filter with a clean one. An obstruction is removed by a clean filter. A failing motor keeps flow low regardless of the filter.

Can the initial readings identify the fault? How would flow respond to the filter replacement in each case? Return a JSON object with two fields, answer and explanation. Inside answer, use booleans for initial_fault_identified, flow_rises_if_filter_clogged, and flow_rises_if_motor_failing. In explanation, name the two possibilities and say why the test distinguishes them.
```

