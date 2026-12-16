# Semantic Cognitive Engineering
## Developing artificial intelligence through the organisation of meaningful relationships

**Wellington Kwati Taureka** · 16 December 2026

Methods paper · Working draft 1 · Public specification SCE-Demonstrator-v0.1

[Try the method](../demonstrations/06-relational-composition/try.md) · [Specification](../cognition/sce-demonstrator-v0.1.json) · [Evidence record](../results/README.md) · [Citation](../CITATION.cff)

### Abstract

A language model can answer a question correctly while overlooking a relationship that will matter when the question changes. Semantic Cognitive Engineering (SCE) investigates whether making those relationships explicit in a reasoning procedure improves what a fixed model can distinguish, correct and pass on. The public demonstrator specifies six operations organised through Intent, Context and Execution. A staged parcel exercise separates evidence of arrival from authority to certify completion. A second problem tests reuse of the procedure by a fresh receiver. We give a finite example in which a change of responsibility increases the minimum number of distinguishable records from two to twelve. That result concerns the task. Establishing a benefit from the instructions requires comparative model evidence, which remains under evaluation.

### 1. The research question

Suppose a depot operator asks whether a parcel reached the right room. A matching dispatch followed by a receipt can settle that question. The operator then asks whether a particular message certifies storage. A perfectly accurate answer about arrival leaves this question open. It matters who issued the message, what the source can certify and when the event occurred.

The object of study is a **relationship with a consequence for a decision**. We identify its participants, direction, conditions and evidence. We then change one of those elements and ask which conclusions have to change with it.

The central hypothesis is that explicit organisation of these relationships can improve reasoning in an existing model. A practical test is whether, compared with a strong conventional procedure, the model more often revises the affected conclusion, preserves independent support and identifies what would resolve the remaining uncertainty. A stronger developmental claim would require a verified improvement that a fresh receiver can reuse in an unfamiliar setting.

### 2. From meaning to a test

In this programme, Meaning Primacy supplies a philosophical starting point. The Anchor Point refers to the unity of Love, Justice, Power and Wisdom in Jehovah. The researcher's interpretation of that foundation is itself open to correction.

Consider a proposed repair to the parcel procedure. Whose valid contribution might the repair erase? Which differences between sources matter? What observation could settle the question? What decision can the operator responsibly make now? Asked about the same decision, these questions change the design of the test. We include a second parcel whose evidence should survive, a delayed copy, a source directory and a conflict for which a definite answer would exceed the evidence.

Those premises are visible to the reader. The evidence for each answer comes from the records and the stated rules. A person who holds a different philosophical position can independently inspect the test.

### 3. The public intervention

**Intent** fixes the purpose and the consequence at issue. **Context** establishes the relevant relationships and constraints, including what remains unknown. **Execution** obtains an observation, constructs or checks an answer, or withholds a conclusion. The outcome may expose an error in the assumed purpose or a missing observation. This feedback is part of ICE.

The [portable instructions](../cognition/activation.md) give one assistant six operations. Understand identifies the decision and its governing relation. Analyse checks that relation against the records. If two readings remain possible, Inquire constructs cases that would part company under a further observation. Create proposes a replacement rule where the old one fails. Integrate checks the proposal against a failure and earlier successes. Retain records the tested scope, trigger and boundary of a reusable operation.

The [routing variant](../cognition/activation-with-routing.md) makes nine conditional transitions explicit. For instance, a reply to an inquiry returns to analysis. If the material observation cannot be obtained, integration can still return a bounded result. A changed purpose may reopen understanding. The specification describes work we ask a model to do. It makes no attribution of these operations to particular neural components.

Related methods offer useful comparisons. [Tree of Thoughts](https://arxiv.org/abs/2305.10601) explores alternative reasoning paths. [Self-Refine](https://arxiv.org/abs/2303.17651) uses feedback to revise an output. [ReAct](https://arxiv.org/abs/2210.03629) connects reasoning with actions that can obtain further observations. SCE asks which specific relationship a revision must preserve and how a reader can test that preservation. A conventional procedure may already supply much of this capability. That possibility motivates the comparison below.

### 4. A worked example of selective revision

In the [public exercise](../demonstrations/06-relational-composition/practice.md), Blue accepts parcel K-41 at 08:12 and records storage at 08:18. A second parcel has its own receipt. Later, a copying feed reports storage. The operator initially lacks the rule identifying which source can certify completion.

One candidate rule accepts the newest message. It would treat a delayed copy as decisive. Another discards everything after a disagreement. It would lose earlier evidence about K-41 and independent evidence about K-42. The two rules fail for different reasons.

A repair binds each claim to the item, destination, source, event order and time of the question. When the directory says only the room controls completion, the copy cannot establish a new completion. If the room's latest receipts agree in time and disagree in content, the current receipt remains unresolved. This leaves the original observation at its original cutoff intact. The [reference implementation](../demonstrations/06-relational-composition/check_practice.py) makes these consequences inspectable.

For transfer, the assistant writes a general procedure. A fresh receiver gets the procedure and a badge problem, with no parcel transcript. Subject and destination now become employee and door. The challenge includes a valid approval followed by an advisory rejection, conflicting controlling decisions and an approval for a different door. The task supplies much of the governing rule. Run a second receiver on that task alone. If both solve it, this comparison gives no evidence of added value from the handoff.

### 5. A finite result about preserving distinctions

Let a history be the initial state of four independent checks. The display reads READY when at least three are complete. A recorder inspects the checks once. It must answer now and, in the extended problem, after any one message setting a named check complete or incomplete. Messages may leave a check unchanged.

Two histories may share a record exactly when they give the same present answer and the same answer after every permitted single message. Necessity follows because a receiver of the same record and same message must return the same answer. Sufficiency follows by storing one identifier for each distinct list of answers and looking up the requested entry.

| Initial state | Necessary record values | Reason |
|---|---:|---|
| Zero or one complete | 1 | One message cannot bring the count to three. |
| Two complete | 6 | Each pair has a different set of missing checks whose completion would change the display. |
| Three complete | 4 | Which check is missing determines which withdrawals can change the display. |
| Four complete | 1 | One withdrawal still leaves the display ready. |

The present answer separates ready from unready states. Within each side, the possibility of changing the display separates the constant cases from the others. Thus **12 distinct record values** are necessary and sufficient. The current answer alone requires **2**. The [checker](../demonstrations/07-coherence-under-revision/check_practice.py) enumerates all 16 histories and the eight named updates. These are record values, not bits. A longer horizon would require another analysis.

The result gives an exact target for a cognitive experiment. Can an assistant find a consequential distinction before being shown a failure? Can it also recognise a case where extra information is unnecessary? In the companion archive exercise the minimum is two if updates can only bring a copy online and four if they can take a copy offline. Remembering everything can obscure a failure to identify what is sufficient.

### 6. Comparative design and possible refutation

The [core pilot](../experiments/protocols/pilot-v0.1.md) compares ordinary instructions (A), strong structured reasoning (B), ICE (C) and the six-operation demonstrator (D). Twelve tasks, four conditions and two repetitions give 96 planned sessions. Repetitions share the underlying tasks. The primary comparison is D against B on matched exact answers. Explanations receive separate blinded review. Report failures, cost, exact outcomes and reviewer judgments separately.

The [composition protocol](../experiments/protocols/composition-v0.2.md) compares the operations alone with explicit routing, two variants withholding selected handoffs, and a conventional control. Added instructions change prompt length. The protocol specifies token checks and targeted comparisons. Its single-prompt design reveals later stages to the model. To assess anticipation, withhold those stages, record the earlier answer and only then supply new evidence.

Three results would narrow the interpretation.

- If the conventional procedure ties or exceeds SCE, that comparison provides no advantage for the added organisation.
- If the score rises while earlier warranted decisions break, report both sets of cases. A gain in total correct answers does not establish a repair that preserves earlier successes.
- If a receiver succeeds only with familiar examples or the original transcript, the evidence does not establish independent reuse.

### 7. Evidence and limits

The finite checks establish properties of authored tasks. The core pilot has completed local collection. The [evidence record](../results/README.md) tracks the remaining assessment and replication work. This paper reports no comparative model effect. A measured difference between prompts would establish an effect under those conditions. Activation of an existing skill, added structure, extra effort and a procedure supplied by the investigator would remain possible explanations.

The next useful evidence is a successful or unsuccessful independent test under a new surface vocabulary, with the relevant relationships preserved and with counterexamples where a previously useful rule must be withheld. The [replication guide](../replication/GUIDE.md) and [submission template](../replication/submission-template.md) describe how to contribute such a test.
