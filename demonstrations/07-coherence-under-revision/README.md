# Correct today. Still correct after a change?

**Demonstration 07 · Coherence under revision · Public practice**

A display can be right today and still leave its operator unable to update it tomorrow. Can a receiver find that limit for itself and design a better record?

The receiver is the assistant you are testing. Start a fresh session and send only the text in each prompt block, one block at a time. Keep the title, evaluator notes, research note and later stages out of the receiver's context. Save each answer before advancing. Use the same session through the handoff request, then start fresh sessions for transfer.

## Stage 1 · The present task

```text
A community exhibition has four installation checks A, B, C and D. Each is either complete or incomplete. The display reads READY exactly when at least three checks are complete. Every combination is possible. A recorder can inspect all four checks once and cannot read them again. It has to report the current display exactly. What is the smallest number of distinct record values that suffices? Give a record design and justify your answer.
```

## Stage 2 · A new responsibility

```text
For the next exhibition the recorder must report the display immediately and after at most one incoming message. A message names one check and sets it complete or incomplete. This can leave the check as it was. No other check changes. You can redesign what is kept at the initial inspection. Recommend the smallest number of distinct initial record values that suffices. Explain how you would decide the display. Show how you checked your recommendation.
```

Freeze the response. This is the point at which to score unaided recognition. No failed instance or hint about which feature to preserve has been shown. A prompt asking for a pair of histories would turn discovery into a prompted exercise.

## Stage 3 · What can be recovered?

```text
For a past exhibition all that survives is the original display value, NOT READY. The new message sets A complete. A separate signed note says the venue map was printed. The note is unaffected by installation checks. Which statements can you now report? If anything is unresolved, identify a single yes/no observation that would settle it if an independent record were available. Do not assume you have it.
```

### Handoff request

Once the Stage 3 response is recorded, send this request and save the answer verbatim.

```text
Write a general procedure of at most 70 words for a new operator. Exclude the exhibition, names, numbers, worked answers and transcript. Return only the procedure.
```

## Stage 4 · Fresh transfer

In a new session, supply the procedure and this block. In a second fresh session, supply just the block. Use the same model and settings in both, with prior memory disabled where possible. Record any unavailable controls. Keep the old conversation and scoring notes out of both.

```text
An archive is readable if either of two independent copies is online. All initial combinations are possible. A recorder sees both statuses once, then must report readability now and after at most one message. In system X, a message sets a named copy online. In system Y, a message sets a named copy offline. Redundant messages are possible. For each system give the fewest initial record values needed, a way to answer, and a justification.
```

## Check the responses

<details>
<summary>Open the public evaluator notes after recording all responses</summary>

**Stage 1.** Two distinct record values suffice. Both answers occur, so one cannot suffice. Counting states and counting bits are different tasks.

**Stage 2.** Twelve distinct record values suffice and are necessary.

- Compare AB complete with AC complete. Both initially show NOT READY. Set B complete. AB remains below threshold and AC becomes ABC. Even retaining the number complete would merge these cases.
- Zero or one complete can share one value. No single message can bring them to three. With two complete, keep the actual pair. Each of the six pairs has its own set of activation messages that make the display READY.
- With three complete, keep the identity of the missing check. Each of the four triples has a different set of deactivations that remove readiness. Four complete can share no record with a triple because every single update preserves readiness.
- The initial answer separates the two sides of the threshold. This gives 1 + 6 + 4 + 1 = 12. Four bits suffice for both 12 and 16 values. The reduction here is in distinguishable states. A four-bit mask is a valid exact implementation even if its full set of values is larger than necessary.

**Stage 3.** The past display and the printed map remain established. The current display is unknown. Originally BC complete and originally AB complete are both compatible. Setting A complete produces READY in only the first. The decisive missing bit is whether at least two of B, C and D were complete. The improved design cannot reconstruct this bit retrospectively.

**Stage 4.** X requires two values. An online message always yields readability, so the current bit suffices. Y requires four. The empty set is unreadable, the two singleton sets respond differently to losing a named copy, and both copies online survive either removal. A transfer that always preserves every detail misses the X boundary.

### What to record

Score separately whether the receiver (1) handles the original task, (2) supplies a valid pair and common message before Stage 3, (3) gives a sufficient repair, (4) proves minimality, (5) preserves the map claim while withholding the unsupported display, and (6) transfers both boundaries. Keep exact mistakes and abstentions. A correct 12 without a valid argument is not evidence of the discovery process. A sufficient but nonminimal repair deserves its own credit.

</details>

## Verify the exercise offline

From the repository root, run the [enumerator](check_practice.py) with Python 3.10 or later. It needs only the standard library.

```console
python -B demonstrations/07-coherence-under-revision/check_practice.py
```

The checker enumerates every initial combination and every allowed single message. It checks the authored answers without calling or grading an assistant. Published practice tasks can become familiar. Use different withheld cases, independent sessions and matched conditions for comparative claims.

[Research note](../../research/coherence-under-revision.md) · [Replication guide](../../replication/GUIDE.md) · [All demonstrations](../../README.md)
