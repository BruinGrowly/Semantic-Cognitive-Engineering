# Evidence record

**16 December 2026** · [Methods paper](../research/semantic-cognitive-engineering.md) · [Study limits](../LIMITATIONS.md)

## What can I check today?

| Material | Checkable result | What remains open |
|---|---|---|
| [Parcel and badge walkthrough](../demonstrations/06-relational-composition/README.md) | A delayed copy cannot settle a conflict between controlling sources. Earlier support for a different parcel survives. | Can an assistant revise just the affected part and transfer the rule? |
| [Coherence under revision](../demonstrations/07-coherence-under-revision/README.md) | The display requires 2 record values today and 12 with a named update. The archive variants require 2 and 4. | Will a model anticipate which distinctions matter without a hint? |
| [Five-minute calibration](../QUICKSTART.md) | Two explanations fit the initial readings. The filter change distinguishes them. | Does either instruction improve performance on unfamiliar tasks? |

From the repository root, use Python 3.10 or later. These checks run offline without model access.

```console
python -B demonstrations/06-relational-composition/check_practice.py
python -B demonstrations/07-coherence-under-revision/check_practice.py
python -B -m unittest discover -s tests -v
```

The checks exercise authored cases and software contracts. They do not measure a model’s reasoning ability.

## What has been evaluated?

| Study | Status | Comparison |
|---|---|---|
| [Core pilot v0.1](../experiments/protocols/pilot-v0.1.md) | Local collection complete. Blinded explanation review pending. | Ordinary instructions, structured reasoning, ICE and SCE. The primary comparison is SCE versus structured reasoning. |
| [Relational composition v0.2](../experiments/protocols/composition-v0.2.md) | Comparative results pending. | Do explicit handoffs add value beyond the same operations? |
| [Independent replication](../replication/GUIDE.md) | Pending. | New evaluators and unseen challenges. |

Sealed cases, raw captures and assessment records remain with the evaluator. No comparative advantage is claimed here. A developmental claim requires observing correction after new evidence arrives and transfer to a fresh receiver.

When reporting a comparison, distinguish authored fixtures, exploratory assistant observations and controlled model runs. Preserve first answers, failures, missing cases, resource use and reviewer disagreements. Report which earlier successes changed, even if the total improved.

[Submit a replication or counterexample](../replication/submission-template.md) · [Back to SCE](../README.md)
