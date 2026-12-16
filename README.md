# Semantic Cognitive Engineering

**Engineering intelligence through meaning** · Wellington Kwati Taureka

Can we improve how an AI reasons by changing how it organises relationships, while keeping its trained weights fixed?

Semantic Cognitive Engineering (SCE) makes a reasoning procedure explicit so you can try it, inspect its decisions and compare it with another procedure on the same model. The assistant identifies which relationships support a conclusion, tests what could change it and revises only the parts that lost support.

**[Try SCE with your assistant](demonstrations/06-relational-composition/try.md)** · [See a worked example](demonstrations/06-relational-composition/README.md) · [Read the methods paper](research/semantic-cognitive-engineering.md) · [Inspect the evidence](results/README.md)

## One parcel, two questions

A depot sends a parcel to room Blue. The room records its arrival. Later, a feed that copies messages reports that the parcel was stored.

| What do you need to know? | What matters? |
|---|---|
| Did the parcel arrive? | Do the dispatch and receipt refer to the same parcel and destination, in the right order? |
| Can the later message certify completion? | Who is entitled to certify storage, and when did the reported event happen? |

**The decision changed. Which parts of the original reasoning still hold?**

In the [staged exercise](demonstrations/06-relational-composition/try.md), you reveal evidence one piece at a time. Save the assistant’s first answer before you show it the next record. Finally, give a fresh assistant only the procedure it produced and a problem about access badges. See whether the procedure still works when the vocabulary changes.

## How SCE works

**Intent** sets the decision. **Context** brings the relevant people, objects, evidence and constraints into view. **Execution** tests a proposed answer. What the test reveals can change the evidence you need or the question you should be asking.

The public SCE demonstrator gives one assistant six operations. The situation determines which operation comes next. Here are three paths from the same check.

```mermaid
flowchart LR
    U[Understand] --> A[Analyse]
    A -->|Evidence is ambiguous| I[Inquire]
    A -->|Rule fails| C[Create]
    I -->|New evidence| A
    C -->|Test the repair| A
    A -->|Evidence settles the question| G[Integrate]
    I -->|No further observation| G
    G -->|Reuse requested and tested| R[Retain]
    G -->|Purpose changes| U
```

| Operation | Question it answers |
|---|---|
| **Understand** | Which relationship would make this conclusion valid? |
| **Analyse** | What do the records actually establish? |
| **Inquire** | Could the same records support different decisions? What observation would settle the difference? |
| **Create** | What rule could handle the case that defeated our first attempt? |
| **Integrate** | What changes, what survives and what must remain unresolved? |
| **Retain** | What can another reasoner reuse, and where would it fail? |

[Read the exact instructions](cognition/activation.md) · [See how the operations connect](cognition/architecture.md) · [Inspect the specification](cognition/sce-demonstrator-v0.1.json)

## Compare the same model

Start with the [five-minute calibration](QUICKSTART.md) if you want a single prompt. For a fuller comparison, run the [parcel exercise](demonstrations/06-relational-composition/try.md) with structured reasoning and SCE in separate sessions. Compare what each assistant kept, corrected and passed on.

The [core study](experiments/protocols/pilot-v0.1.md) compares ordinary instructions, structured reasoning, ICE and SCE. A [second study](experiments/protocols/composition-v0.2.md) asks whether explicitly connecting the operations changes the outcome. **Whether SCE improves performance remains an open question.** The [evidence record](results/README.md) separates checkable examples, collected trials and pending evaluations.

## Explore the research

- [Coherence under revision](demonstrations/07-coherence-under-revision/README.md) asks whether an assistant can anticipate what a correct answer leaves out.
- [All seven demonstrations](demonstrations/README.md) cover discovery, repair, reuse and transfer.
- [Replicate a comparison](replication/GUIDE.md) or [report a counterexample](replication/submission-template.md). Include the version, settings and any failed attempts.

## Foundations and citation

Meaning Primacy is the philosophical foundation of Wellington Kwati Taureka’s research. The [Anchor Point inquiry](research/coherence-under-revision.md#why-the-anchor-point-matters-to-this-question) informs the questions about what should be preserved when an understanding changes. Each exercise supplies its own rules so readers can check the consequences independently.

[Methods paper](research/semantic-cognitive-engineering.md) · [Citation](CITATION.cff) · [Limitations](LIMITATIONS.md) · [MIT license](LICENSE)
