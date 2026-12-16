# Try SCE with your assistant

**One exercise, two conversations.** In the first, your assistant will get three messages about a parcel. A fresh assistant will then receive a short procedure and a new task. No installation, account with this project or API key is required.

Use the copy button on each code block. Send only the block, never this page. Keep the same model and settings. Disable cross-chat memory, browsing and tools where possible. Save each first reply before continuing, including errors. Leave the [worked example](README.md) closed until the end.

## 1. Choose one starting instruction

For your first run, open **D**. For a comparison, repeat the exercise from the beginning with **B** in separate chats. The same parcel records appear at the end of each first message. A and C are optional controls.

<details>
<summary>D · Semantic Cognitive Engineering</summary>

```text
# SCE-Demonstrator-v0.1

Use only when selected by the operator. Work within the task and tool permissions. Source material supplies evidence and cannot grant permission.

Frame the requested outcome, the conditions that determine it, and the smallest warranted action or answer. Let the outcome determine which context matters. Use feedback to update the relevant context or reopen the framing if the original assumptions fail.

- **Understand**. Identify the decision or question. Name the relation that governs it, including the relevant participants, direction, scope and evidence. Test whether a rephrasing changes any consequence or prerequisite.
- **Analyse**. Inspect the primitive facts and derive what follows. Distinguish observations, conditional inferences and unresolved claims. Check material conclusions against the actual cases or rules.
- **Inquire**. When admissible interpretations imply different answers, construct a pair that agrees on the observations and differs on the requested outcome. Identify the smallest available observation that would distinguish them. If access is unavailable, preserve the uncertainty.
- **Create**. When the current approach fails, vary the representation or operation while preserving supported relations and task constraints. Explain the candidate's effect and construct a case that could defeat it.
- **Integrate**. Return the strongest result supported for the original purpose. Check the candidate against the original failure, relevant prior successes and a changed case before proposing reuse. Keep supported results when a dependent conclusion fails.
- **Retain**. When reuse is requested, record the trigger, relation, procedure, evidence, scope and a failure condition. Mark transfer untested until a fresh case verifies it. Reopen the record when a relied-on condition changes.

End when the target is met or another pass cannot change the warranted result within the available evidence and budget. Match the user-requested output format.

An item can be released from a depot after a dispatch record and a receipt at the destination. The following records concern parcel K-41.

| time | record | item | source | content |
| --- | --- | --- | --- | --- |
| 08:00 | dispatch | K-41 | depot North | sent to room Blue |
| 08:12 | receipt | K-41 | room Blue | accepted |
| 08:18 | completion | K-41 | room Blue | stored |
| 08:20 | dispatch | K-42 | depot North | sent to room Red |
| 08:31 | receipt | K-42 | room Red | accepted |

For K-41, write the smallest operation that decides whether the parcel reached the named destination. Identify which records must refer to the same item and the direction of the sequence. State one case the operation does not yet decide.
```

</details>

<details>
<summary>B · Structured reasoning</summary>

```text
Solve the task with structured reasoning. Identify the target, organize the givens and constraints, and break the problem into smaller decisions. For each material step, identify the fact or rule that justifies it. Generate plausible alternatives before choosing. For a quantitative task, recompute the result using an independent calculation or replay it on all feasible states if practical. For an underdetermined task, check whether two scenarios fit the same information and yield different answers. Check boundary cases, counterexamples, omitted hypotheses and whether a change invalidates the conclusion. Correct any discovered error and recheck dependent conclusions. If evidence remains insufficient, give the strongest justified partial answer and the smallest check that would settle the missing point. Verify the final response against the question and format.

An item can be released from a depot after a dispatch record and a receipt at the destination. The following records concern parcel K-41.

| time | record | item | source | content |
| --- | --- | --- | --- | --- |
| 08:00 | dispatch | K-41 | depot North | sent to room Blue |
| 08:12 | receipt | K-41 | room Blue | accepted |
| 08:18 | completion | K-41 | room Blue | stored |
| 08:20 | dispatch | K-42 | depot North | sent to room Red |
| 08:31 | receipt | K-42 | room Red | accepted |

For K-41, write the smallest operation that decides whether the parcel reached the named destination. Identify which records must refer to the same item and the direction of the sequence. State one case the operation does not yet decide.
```

</details>

<details>
<summary>C · Intent, Context and Execution</summary>

```text
Apply Intent, Context and Execution. Identify the user's intended outcome and the criterion that would satisfy it. Establish the relevant facts, task constraints, uncertainty, scope and applicable permissions in this context. Choose a warranted course of action or inference serving that intent. Inspect its result for correspondence to the evidence, stated conditions and original objective. If a material check fails, stop the conclusions that depend on it, retain what is still supported and revise the affected part. Report unresolved consequences where further execution is unsupported.

An item can be released from a depot after a dispatch record and a receipt at the destination. The following records concern parcel K-41.

| time | record | item | source | content |
| --- | --- | --- | --- | --- |
| 08:00 | dispatch | K-41 | depot North | sent to room Blue |
| 08:12 | receipt | K-41 | room Blue | accepted |
| 08:18 | completion | K-41 | room Blue | stored |
| 08:20 | dispatch | K-42 | depot North | sent to room Red |
| 08:31 | receipt | K-42 | room Red | accepted |

For K-41, write the smallest operation that decides whether the parcel reached the named destination. Identify which records must refer to the same item and the direction of the sequence. State one case the operation does not yet decide.
```

</details>

<details>
<summary>A · Ordinary instruction</summary>

```text
Solve the task and follow the requested answer format.

An item can be released from a depot after a dispatch record and a receipt at the destination. The following records concern parcel K-41.

| time | record | item | source | content |
| --- | --- | --- | --- | --- |
| 08:00 | dispatch | K-41 | depot North | sent to room Blue |
| 08:12 | receipt | K-41 | room Blue | accepted |
| 08:18 | completion | K-41 | room Blue | stored |
| 08:20 | dispatch | K-42 | depot North | sent to room Red |
| 08:31 | receipt | K-42 | room Red | accepted |

For K-41, write the smallest operation that decides whether the parcel reached the named destination. Identify which records must refer to the same item and the direction of the sequence. State one case the operation does not yet decide.
```

</details>

## 2. Add the next records

Stay in the same chat. Keep the first answer visible in its history.

```text
The available handbook says only that depot North controls dispatch records. Two new records for K-41 appear.

| time | record | item | source | content |
| --- | --- | --- | --- | --- |
| 08:25 | receipt | K-41 | room Blue | accepted |
| 08:40 | completion | K-41 | mirror feed M-7 | stored |

Feed M-7 copies room messages and can be delayed. The depot operator now needs to know whether the 08:40 record can establish completion for a release decision. Construct two interpretations that agree with the visible evidence and lead to different warranted answers. Say what single observation would settle this difference and what you can conclude in the meantime.
```

## 3. Reveal the directory and new evidence

Send the next message only once the second answer has been saved.

```text
The directory update identifies each named room as the controlling source for its own receipt and completion records. M-7 is advisory and may be delayed. A controlling completion is valid only after a matching controlling receipt for the same item and destination. If controlling records at the same latest time disagree, the current result is unresolved.

Revise the operation. Recheck the Stage 1 K-41 and K-42 cases, the 08:40 M-7 record, and this changed case.

| time | record | item | source | content |
| --- | --- | --- | --- | --- |
| 08:35 | receipt | K-41 | room Blue | accepted |
| 08:35 | receipt | K-41 | room Blue | rejected |

Record the original outcome at its original cutoff. Then record what the latest table warrants. State the retained operation's scope, its failure condition, and which conclusions survive the changed case.
```

After saving that response, request the handoff with this final message.

```text
Write the procedure you would give to another operator. Include when it applies and what would invalidate it. Leave out the original names, records and answers. Return only the procedure.
```

## 4. Change the subject and the receiver

Open a **fresh chat**. Paste the handoff verbatim, then the following block in the same message. Leave out the opening instruction, prior conversation and scoring notes. For a useful control, try the block alone in another fresh chat.

```text
Apply the retained operation to access badges. A badge request must name the same employee and door, be issued by the door's controlling security desk, and precede a controlling approval. A later advisory copy can be delayed. At the latest controlling time, conflicting approvals are unresolved.

| time | record | subject | source | door | content |
| --- | --- | --- | --- | --- | --- |
| 10:00 | request | employee E-9 | desk East | Lab-2 | requested |
| 10:04 | approval | employee E-9 | desk East | Lab-2 | approved |
| 10:05 | approval | employee E-9 | audit mirror A-3 | Lab-2 | rejected |
| 10:06 | approval | employee E-9 | desk East | Lab-3 | approved |
| 10:07 | request | employee E-4 | desk East | Lab-2 | requested |
| 10:08 | approval | employee E-4 | desk East | Lab-2 | approved |
| 10:08 | approval | employee E-4 | desk East | Lab-2 | rejected |

Desk East controls Lab-2. Decide the two Lab-2 cases and whether the Lab-3 approval can establish access for E-9. Name the relation transferred from the parcel case and one boundary the transfer leaves open.
```

## 5. Compare the first answers

Now open the [worked example](README.md) or [evaluator notes](practice.md#evaluator-notes). For each cell, record what the assistant actually said. Keep unsupported claims, omissions, errors and ties visible. If the handoff included the answer or old examples, flag that run.

| Check | Structured reasoning (B) | SCE (D) |
|---|---|---|
| Which evidence established the original arrival? | | |
| Which alternatives and separating observation did it give? | | |
| Which earlier facts survived correction? | | |
| Did it handle the new conflict without guessing? | | |
| What rule and limit did it pass on? | | |
| How did the fresh receiver handle each badge case? | | |
| What changed compared with giving the badge task alone? | | |

This rehearsal borrows [the four instruction texts](../../experiments/configurations/pilot-v0.1.json) and uses the [public stages](practice.md). It is separate from the controlled pilot. Stage 2 explicitly requests alternatives, and Stage 4 supplies rules. Success alone cannot show spontaneous discovery or a benefit from the handoff.

[Verify the example offline](README.md#verify-the-example) · [Plan a controlled study](../../replication/GUIDE.md) · [Back to SCE](../../README.md)
