# Offline experiment runner

The runner records experiment state without making model or network calls. A
plan is frozen from versioned task and configuration files. A researcher can
copy the rendered prompt into an existing assistant, save the assistant's
response as JSON text, and capture it with `capture`.

```powershell
python experiments/runner/runner.py plan `
  --tasks benchmarks/development/tasks.json `
  --config experiments/configurations/pilot-v0.1.json `
  --rubric benchmarks/verification/rubrics.json `
  --seed 20261209 --repetitions 2 `
  --output experiments/protocols/pilot-plan.json

python experiments/runner/runner.py render `
  --tasks benchmarks/development/tasks.json `
  --config experiments/configurations/pilot-v0.1.json `
  --plan experiments/protocols/pilot-plan.json `
  --task-id cal-01-indistinguishable-pump --condition A

python experiments/runner/runner.py capture `
  --plan experiments/protocols/pilot-plan.json `
  --trial-id cal-01-indistinguishable-pump__A__r1 --response-file response.json `
  --output-dir results/raw --model "manual" --model-version "recorded-by-researcher" `
  --submitted-prompt-file submitted-prompt.txt `
  --input-tokens 0 --output-tokens 0 --reasoning-tokens 0 --elapsed-seconds 0

python experiments/runner/runner.py score `
  --records-dir results/raw --plan experiments/protocols/pilot-plan.json `
  --rubric benchmarks/verification/rubrics.json `
  --output results/verified/pilot-scores.json

python experiments/runner/runner.py blind-review `
  --records-dir results/raw --plan experiments/protocols/pilot-plan.json `
  --rubric benchmarks/verification/rubrics.json `
  --output results/verified/blind-review.json

python experiments/runner/runner.py unblind `
  --records-dir results/raw --plan experiments/protocols/pilot-plan.json `
  --output results/verified/unblind.json

python experiments/runner/runner.py summarize `
  --plan experiments/protocols/pilot-plan.json --records-dir results/raw `
  --rubric benchmarks/verification/rubrics.json `
  --output results/reports/pilot-summary.json
```

`score`, `blind-review`, and `summarize` produce write-once JSON artifacts.
Only exact expected fields are scored automatically. Rubric criteria remain
available for blinded human review. The runner does not claim that a response
reflects an internal model mechanism. The `unblind` command is a deliberate,
separate export of review IDs and condition labels after blind review is closed
and requires the same frozen plan.

To obtain the exact prompt for a manual session, use `render` with the task
file, configuration, frozen plan, task ID, and one of `A`, `B`, `C`, or `D`.
The plan checks the task/configuration digests and the rendered prompt digest.

The configuration condition names are read from the configuration file. The
published pilot uses `A` through `D`. The Phase 2 composition configuration
uses `O`, `R`, `H`, `V`, and `B` with the same runner.

Capture records the planned prompt hash separately from the exact submitted
prompt hash. If `--submitted-prompt-file` is omitted, the submitted prompt is
recorded as `unknown`. A mismatch is preserved and reported. The plan carries
its own canonical digest. v0.1 plans without that field remain readable as
legacy plans, while new captures and scoring require the v0.2 fingerprint.

Scoring and blinded review stop on duplicate trial IDs, unexpected files,
filename mismatches, malformed records, altered records, changed plan inputs,
or a changed rubric. Summaries retain these findings in `record_audit` and
report duplicate sessions, mixed model/version/tool metadata, submitted-prompt
status, and known versus unknown resource measurements. Missing trials remain
part of the planned denominator. The summary also counts responses that meet
the format contract and shows which pairs have two such responses.

Use the [blinded rubric workflow](review-workflow.md) to freeze a packet,
import votes, adjudicate disagreements, and aggregate after unblinding.
