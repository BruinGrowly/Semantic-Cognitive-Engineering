# Relational composition protocol v0.2

## Question and order of work

Does explicit conditional routing improve observed outcomes when a fixed model receives the same individual cognitive operations? Complete or report the status of the sealed v0.1 A–D pilot first. Keep its original tasks, keys and condition texts. Phase 2 uses a separate suite, analysis and result record.

## Conditions

| Arm | Instructions |
| --- | --- |
| O | The published operations-only activation, byte-for-byte equivalent to v0.1 D after rendering. |
| R | The same activation with all nine conditional handoffs from the public JSON. |
| H | R with the ambiguity-to-inquiry and inquiry-to-analysis handoffs withheld. Their triggering conditions remain as general checkpoints. |
| V | R with the integration-to-retention and integration-to-reframing handoffs withheld. Their triggering conditions remain as general checkpoints. |
| B | A conventional procedure with explicit hypotheses, discriminating tests, selective repair, verification and transfer. Match full prompt length to R with the selected model's tokenizer. |

Each ablation changes two explicit routing statements. The operations themselves contain related advice, and a receiver can still perform the omitted transition. The comparison estimates the effect of specifying the handoff in this carrier.

## Freeze

Use six sealed challenges and two independent repetitions per condition, for 60 planned sessions. Stage facts and response requirements are identical within each task across arms. Freeze the task and rubric files, complete rendered inputs, exact model or local weight fingerprint, tokenizer and chat template, system message, output and reasoning budgets, tool policy, randomized order and assessment criteria before collection. Use one fresh session per trial. Record the submitted prompt bytes independently of the planned hash when capturing a trial.

[The proposed configurations](../configurations/composition-v0.2-proposed.json) include a substantive B draft. Use `python -B -m experiments.token_audit` from the repository root with a local token counter for the actual model and chat wrapper. The counter reads UTF-8 prompt bytes on stdin, applies the same fixed chat wrapper and prints one integer. Keep a separate evaluator copy of the generated config and audit. Align B, H and V within eight tokens of R on every sealed case. O stays byte-for-byte v0.1 D, so its shorter length is a known difference. If matching fails, revise conventional wording or generic checkpoint wording before freezing, rerun the audit, and use newly versioned artifacts for any later change. Preserve comparable instruction content rather than padding with examples or task hints. A provider alias or a character count cannot certify token matching.

Build a research config with `python cognition/build_composition.py --control PATH` and record the chosen B text. If you change checkpoint wording, version the renderer and rerun its equivalence checks. Bind the protocol, setup, final config, token audit, tasks, rubric and plan in the evaluator's freeze record. No comparative collection under this protocol starts until that freeze is complete.

## Outcomes and reading the comparison

Score each task and repetition on the frozen exact-answer contract and the blinded rubric. Record recognition, the unresolved distinction, selective correction, scope of the reusable operation, and transfer where a task tests them. Reward a justified abstention where the distinction remains unavailable. A supported final result and an observed developmental transition are different endpoints.

Primary description is R versus O on exact task pass paired by item and repetition. Report planned totals and pairs with both valid observations, with wins, ties, losses and missing counts. This comparison bundles routing with additional instructions. To investigate the contribution of routing, report R versus H and R versus V on exact and targeted blinded criteria, and R versus B on exact and blinded criteria. Higher R performance against O alone does not identify a contribution of composition. Keep negative-control results and any adverse outcome alongside the aggregate. On this small authored suite, report counts and effects with uncertainty about generalization rather than treating repetitions as independent new items.

## Chronology and failure preservation

The sealed first comparison uses single-prompt trials with labelled evidence stages. This lets us test stage-conditional responses and a transfer exercise at fixed cost. Later facts are visible during generation. Independently observing discovery before evidence arrives requires holding back each stage, preserving the original responses, and testing a fresh receiver against an unseen transfer case. The [public exercise](../../demonstrations/06-relational-composition/README.md) supports that sequence as a practice workflow.

Capture transport errors, malformed outputs, refusals, prompts with missing submission evidence, and metadata mismatches. Retain failed and superseded records. Quarantine integrity failures from scoring until resolved and record their impact on coverage. Keep unexpected outcomes and cost changes visible. Use the [runner](../runner/README.md) and [blinded review workflow](../runner/review-workflow.md) to hold condition labels from reviewers until scoring and adjudication are fixed.
