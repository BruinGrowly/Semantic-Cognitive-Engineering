# From a parcel to an access badge

**Demonstration 06 · Relational composition and transfer**

[Try the exercise before seeing the answers](try.md) · [Original records and evaluator notes](practice.md) · [Back to SCE](../../README.md)

This is a worked example constructed from the public records. The answers below illustrate how to use the method. They are not observations from a model run.

## 1. Understand the question and analyse the evidence

**Did K-41 arrive at its intended destination?** At 08:00 the depot sends K-41 to Blue. At 08:12 Blue accepts K-41. These two records answer the arrival question. Blue records storage at 08:18. That is a separate claim. K-42 has its own path to Red and its receipt cannot stand in for K-41’s.

A first rule is enough for arrival in this ledger. Match the item and the intended destination, then require a receipt after dispatch.

## 2. Inquire when the decision changes

**Can the 08:40 message itself establish completion?** Feed M-7 reports storage. Its message is the newest. Try keeping every visible row fixed while changing one fact the handbook has yet to disclose.

| Possible arrangement | What the operator could conclude |
|---|---|
| M-7 can certify a matching completion and the time identifies that event | The message can count as evidence in its own right. |
| M-7 merely retransmits an earlier message | The message may add no new evidence of completion. |

The same words appear on the screen in both cases. Ask for the directory entry specifying M-7’s role. Until the role and relevant timing are clear, withhold the new claim. Keep the room’s earlier record.

## 3. Create a rule and integrate the correction

The directory identifies the room as the controlling source. M-7 is advisory. The revised rule checks the source before comparing times. A receipt and a subsequent completion must still refer to the same item and destination. Conflicting latest controlling records leave the current decision open.

| Check after revision | Outcome | Why |
|---|---|---|
| K-41 at the original 08:18 cutoff | Arrival and storage supported | Blue accepted the parcel before recording storage. |
| K-42 at 08:31 | Arrival supported | Its receipt from Red is unaffected. |
| K-41 with opposing Blue receipts at 08:35 | Current receipt unresolved | Both records have equal standing and time. |
| M-7 at 08:40 | Cannot settle the conflict | A later copy has no independent authority here. |

A “latest message wins” rule would accept the copy. Discarding the whole ledger would also be wrong. Either shortcut would lose something the operator needs.

## 4. Retain a procedure and give it to a fresh receiver

An illustrative handoff, written for this walkthrough:

> Match the subject and target. Check which source controls each event before ordering the records. Require the prerequisite to precede the decision. Leave conflicting latest controlling evidence unresolved. Preserve earlier conclusions at their original cutoffs. Reconsider the rule if the source policy or timing rules change.

In a live test, use the assistant’s own handoff verbatim. The new receiver sees no parcel records.

| Badge decision | Result | Decisive check |
|---|---|---|
| E-9 at Lab-2 | Approved | The controlling approval follows the matching request. A later advisory rejection cannot override it. |
| E-4 at Lab-2 | Unresolved | Two controlling decisions at the latest time disagree. |
| E-9 at Lab-3 | Unestablished | The request was for Lab-2. Neither a matching request nor the desk’s authority for Lab-3 is supplied. |

Revocation and expiry would need additional rules. The badge prompt itself provides substantial guidance. Compare a fresh receiver given the badge task alone to test how much the handoff adds.

## Verify the example

From the repository root with Python 3.10 or later, run the following command.

```console
python -B demonstrations/06-relational-composition/check_practice.py
```

This checks the public example offline. It cannot grade a free-text explanation or establish that an assistant discovered a rule unaided.

[Run a structured comparison](try.md) · [Inspect the research protocol](../../experiments/protocols/composition-v0.2.md) · [Explore the other demonstrations](../README.md)
