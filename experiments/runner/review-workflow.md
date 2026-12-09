# Blinded rubric review workflow

The runner's `blind-review` command exports response packets without condition labels. The review workflow freezes that export before human scoring and binds every later artifact to the packet digest and each response snapshot.

## Freeze the packet

```powershell
python -m experiments.runner.review_scores packet `
  --blind results/verified/blind-review.json `
  --plan experiments/protocols/pilot-plan.json `
  --output results/verified/review-packet.json
```

The packet assigns stable criterion IDs (`c001`, `c002`, and so on) within each review. Keep the packet immutable. Reviewers should receive the packet and the scoring form, while the condition mapping remains with the evaluator.

## Import independent reviews

Create one JSON input per reviewer. The format is intentionally small:

```json
{
  "packet_digest": "<exact digest copied from review-packet.json>",
  "ballot_id": "ballot-reviewer-01-v1",
  "reviewer_id": "reviewer-01",
  "scores": [
    {
      "review_id": "review-0001",
      "criterion_votes": {"c001": true, "c002": false}
    }
  ]
}
```

Every packet review and every criterion must appear exactly once. The importer rejects duplicate IDs, missing criteria, unexpected reviews, non-boolean values, missing or incorrect packet digests, and missing ballot identity. It writes each imported artifact once.

## Adjudicate disagreements

An independent adjudicator submits decisions with a rationale for every criterion they decide:

```json
{
  "packet_digest": "<exact digest copied from review-packet.json>",
  "score_artifacts": [
    {"filename": "reviewer-01.json", "sha256": "<sha256>"},
    {"filename": "reviewer-02.json", "sha256": "<sha256>"}
  ],
  "adjudicator_id": "adjudicator-01",
  "decisions": [
    {
      "review_id": "review-0001",
      "criterion_decisions": {
        "c002": {"verdict": true, "rationale": "The response supplies the required boundary check."}
      }
    }
  ]
}
```

Omitted decisions remain unknown. The adjudicator ID must differ from all reviewer IDs. The adjudication artifact is bound to the packet and the exact imported score artifact set. Editing, replacing, or adding a score file after adjudication invalidates the artifact.

## Aggregate after unblinding

Only after scoring and adjudication are closed, pass the existing runner's explicit `unblind` mapping to `aggregate`.

```powershell
python -m experiments.runner.review_scores aggregate `
  --packet results/verified/review-packet.json `
  --scores results/verified/reviewer-01.json results/verified/reviewer-02.json `
  --mapping results/verified/unblind.json `
  --adjudication results/verified/adjudication.json `
  --output results/reports/rubric-aggregate.json
```

Aggregation verifies that each review maps to exactly one trial and that every packet review is covered. It reports per-condition coverage, criterion vote counts, agreement and disagreement, adjudicated pass, fail and unknown counts, and per-review provenance. It cannot infer a verdict for a missing adjudication. Keep the packet, reviewer files, adjudication, mapping, and aggregate together as the auditable chain.

The mapping must contain the authenticated runner `plan_sha256`, a `snapshot_sha256` equal to the digest of its `mapping` list, and exact `task_id`, `condition`, and integer `repetition` values for every packet review. The unblind row must open the assignment commitment carried by the frozen packet. The commitment binds the trial identity, condition, repetition and the capture digest while reviewers see only the commitment. Two or more unanimous reviewers establish a criterion verdict. Adjudication can resolve a disagreement or supply a missing verdict. Missing second-reviewer evidence remains unknown.

No reviewer or adjudicator output is evidence of model capability by itself. The aggregate must be interpreted with the frozen protocol, raw responses, exact checks, resource records, failures, and limitations.
