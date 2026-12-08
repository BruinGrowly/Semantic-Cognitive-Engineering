# Replication guide

Use the [quickstart](../QUICKSTART.md) to inspect the procedure. Use the [protocol](../experiments/protocols/pilot-v0.1.md) and [offline runner](../experiments/runner/README.md) for a controlled run. Python 3.10 or newer is the suggested local runtime. The manual path needs only Python and an existing assistant. Use separately authorized model access for automated collection.

For an independent replication, have an evaluator create or commission 12 unseen cases and verify their keys, or request a sealed suite from the research owner. Keep the questions and scoring material evaluator-side until the freeze. Send only the selected configuration and task to each fresh model session. Mask the condition from reviewers using the blinded export. If a provider exposes a model alias only, record it and classify the run accordingly.

Keep the frozen plan, condition assignments, model and tool metadata, prompt hashes, raw responses, score sheets, deviations and judge disagreements. Review raw records before any sharing. Report every planned session and separate model results from calibration or test fixtures.

Use one immutable snapshot of the captured records for blinded export and subsequent unblinding so review IDs stay aligned. Include the task prompt in a reviewer's reference packet, without any condition instructions or assignment information. Reviewers should mark each criterion independently before adjudication and record likely unblinding.

## Use a model API with the runner

For an authorized API run, use the runner as the local recorder and your provider client as the transport. Read the next trial ID from the frozen plan. Render its input with the runner and send it verbatim in a fresh request, with the same system prompt, model version, tool policy and generation limits for all conditions. Save the assistant output text exactly as returned and capture it against that trial ID. Keep the full provider envelope under evaluator control if needed to verify usage or retries. Do not save access credentials in study records.

Use the provider's response identifier and usage counts where available. Capture HTTP errors or refusals against the original trial. Record actual retries as separate observations. Score the collected outputs using the same frozen rubric and blind review workflow as for manual collection. The local runner has no provider dependency.

