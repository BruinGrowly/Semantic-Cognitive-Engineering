# Core comparison protocol v0.1

## Design

The unit of comparison is an answer to the same task in a fresh session. Plan 12 challenges, two each in logical and mathematical reasoning, unfamiliar system diagnosis, structural transfer, creative problem-solving, epistemic correction and generative learning. Run each under A, B, C and D with two fresh repetitions. This gives 96 planned sessions. Reserve E for a separately approved specification and study. Public calibration is outside the 96.

| Condition | Instruction |
| --- | --- |
| A | Ordinary task instruction |
| B | Structured decomposition, alternatives, verification and explicit error correction |
| C | Intent, Context and Execution |
| D | ICE plus explicit relation grounding, ambiguity witnesses, bounded variation, recovery and conditional retention |

The task, target answer shape and common instructions are identical across conditions. Model, exact version, system prompt, tool policy, maximum output and reasoning budget should match across sessions. Treat unknown provider settings as unknown. Use no task-specific examples in the configuration. Record prompt lengths, input, output and reasoning tokens when exposed, elapsed time, tool use and operator time. Report actual consumption and budget deviations separately.

## Freeze and collection

An evaluator freezes the task suite, keys, configurations, protocol and review rubric before collection. Record their versions or SHA-256 digests along with a seeded, randomized order. Store keys separately from model prompts and keep public calibration out of the core suite. Use fresh independent sessions with memory and history off. Lock the condition before each session and preserve its first output or error. Keep any rerun as a separate, disclosed observation with the reason. Do not replace a failed session. Stop for a compromised key, mismatched model version or protocol deviation and preserve the affected records.

## Scoring

Score exact answer fields using the frozen key. For each item, a reviewer marks every criterion pass or fail from the explanation and evidence. Missing criteria or unsupported certainty fail the corresponding criterion. Reviewers do not receive configurations, condition labels or repetitions while scoring. Record likely unblinding, disagreements and adjudication. Technical failures, malformed output and missing runs remain visible. Report the number planned, captured, valid, exact-pass and rubric-pass per condition. Provide both planned-denominator and observed-valid views. Preserve per-task scores and failures.

Primary comparison is D versus B on exact correctness, paired by challenge and repetition. Also show D versus C, C versus A, criterion results, and resource usage. Summarize paired wins, ties and losses by item or repeat while acknowledging the repeats share each challenge. Treat per-domain and subset patterns as exploratory. Evaluate recovery, transfer and later capability with the relevant staged protocols before making claims about developmental performance.

## Follow-up controls

After the core collection, freeze a separate diagnostic extension before viewing its outcomes. Use fresh cases and compare intact D, each [predefined D edit](../configurations/diagnostic-edits-v0.1.json) applied separately, and a conventional structured control matched with the model's tokenizer. Each edit substitutes exactly one passage. Its original passage must occur exactly once. Keep task text, available tools and response limits fixed. Record full prompt digests and actual token lengths. Interpret an edit as a test of specific instruction wording because a receiver can still produce a witness or recover without explicit prompting. Compare adversarial or underdetermined cases separately so justified abstention and unsupported commitment stay visible. Held-out answers and the locations of negative controls remain evaluator-side during execution.

[Runner and command reference](../runner/README.md) · [Frozen configurations](../configurations/pilot-v0.1.json)

