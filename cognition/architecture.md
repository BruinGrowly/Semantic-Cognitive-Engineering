# How the SCE demonstrator works

An assistant can recognise a true statement and still use it for the wrong purpose. A copying feed may repeat exactly what a room reported. The accuracy of the copy alone cannot establish its authority to certify storage. SCE makes that relationship an explicit part of the task.

## Intent, Context and Execution

**Intent** determines the question and which consequences matter. **Context** binds the evidence to a subject, a source and a time. **Execution** applies a rule, tests it or asks for a missing observation. Feedback can change both the relevant context and the purpose of the next step.

In the [parcel example](../demonstrations/06-relational-composition/README.md), the intent changes from confirming arrival to judging a completion message. That change brings the directory of controlling sources into context. Looking up the entry is an execution step. If the entry is unavailable, the assistant can still report the arrival.

## Six operations, nine conditional handoffs

The diagram shows the [explicit routing variant](activation-with-routing.md). Each arrow gives a reason to move. A routine check can finish as soon as the evidence settles the question.

```mermaid
flowchart TD
    understand[Understand] -->|Question and evidence identified| analyse[Analyse]
    analyse -->|Material ambiguity| inquire[Inquire]
    analyse -->|Current rule fails| create[Create]
    inquire -->|New evidence| analyse
    create -->|Candidate ready| analyse
    inquire -->|Observation unavailable| integrate[Integrate]
    analyse -->|Result or justified uncertainty| integrate
    integrate -->|Tested rule needed again| retain[Retain]
    integrate -->|Purpose reopened| understand
```

- **Understand and analyse.** Identify the decision, then check the participants, direction, time, source and scope of the relationship. A fact can be correct yet irrelevant to this decision.
- **Inquire or create.** If the evidence supports competing decisions, seek a separating observation. If the rule fails on available evidence, propose a better rule and a case that could defeat it. Both routes return to analysis when there is something new to check.
- **Integrate and retain.** Keep claims with independent support. Withdraw the affected claim when its support fails. If reuse is requested, record the tested rule, when it applies and where it may fail. Check it again in a fresh case before claiming transfer.

These operations describe one reasoner. Analysis, creative construction and integration can cooperate within a single response. The diagram specifies proposed instructions. It gives no direct observation of the model’s internal processing.

## What changes between experiments?

| Version | What the assistant receives | Research use |
|---|---|---|
| [SCE-Demonstrator-v0.1](activation.md) | Framing, six operations and a stopping rule | Condition D in the core pilot and O in the composition study |
| [Explicit routing](activation-with-routing.md) | The same text with nine conditional handoffs | Condition R in the composition study |
| [Targeted variants](../experiments/configurations/composition-v0.2-proposed.json) | Selected handoffs replaced by general checkpoints | Conditions H and V probe whether specifying particular transitions matters |

The [machine-readable specification](sce-demonstrator-v0.1.json) supplies the operations and routes. The [composition protocol](../experiments/protocols/composition-v0.2.md) defines the conventional control and token checks. Condition letters are local to each study.

## Scope

The demonstrator addresses task-level reasoning with fixed weights. A supported conclusion and permission to act on it are separate matters. Reusing a written procedure tests what a receiver can recover from it. It cannot establish persistent model learning.

[Try the comparison](../demonstrations/06-relational-composition/try.md) · [Read the paper](../research/semantic-cognitive-engineering.md) · [Back to SCE](../README.md)
