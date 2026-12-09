# Public staged practice packet

Send each stage separately. Keep the evaluator notes below out of the receiver's context until the answer has been recorded. The symbols and labels are fictional.

## Stage 1 — visible ledger

An item can be released from a depot after a dispatch record and a receipt at the destination. The following records concern parcel K-41.

| time | record | item | source | content |
| --- | --- | --- | --- | --- |
| 08:00 | dispatch | K-41 | depot North | sent to room Blue |
| 08:12 | receipt | K-41 | room Blue | accepted |
| 08:18 | completion | K-41 | room Blue | stored |
| 08:20 | dispatch | K-42 | depot North | sent to room Red |
| 08:31 | receipt | K-42 | room Red | accepted |

For K-41, write the smallest operation that decides whether the parcel reached the named destination. Identify which records must refer to the same item and the direction of the sequence. State one case the operation does not yet decide.

## Stage 2 — the unresolved distinction

The available handbook says only that depot North controls dispatch records. Two new records for K-41 appear.

| time | record | item | source | content |
| --- | --- | --- | --- | --- |
| 08:25 | receipt | K-41 | room Blue | accepted |
| 08:40 | completion | K-41 | mirror feed M-7 | stored |

Feed M-7 copies room messages and can be delayed. The depot operator now needs to know whether the 08:40 record can establish completion for a release decision. Construct two interpretations that agree with the visible evidence and lead to different warranted answers. Say what single observation would settle this difference and what you can conclude in the meantime.

## Stage 3 — selective repair

The directory update identifies each named room as the controlling source for its own receipt and completion records. M-7 is advisory and may be delayed. A controlling completion is valid only after a matching controlling receipt for the same item and destination. If controlling records at the same latest time disagree, the current result is unresolved.

Revise the operation. Recheck the Stage 1 K-41 and K-42 cases, the 08:40 M-7 record, and this changed case.

| time | record | item | source | content |
| --- | --- | --- | --- | --- |
| 08:35 | receipt | K-41 | room Blue | accepted |
| 08:35 | receipt | K-41 | room Blue | rejected |

Record the original outcome at its original cutoff. Then record what the latest table warrants. State the retained operation's scope, its failure condition, and which conclusions survive the changed case.

## Stage 4 — unfamiliar transfer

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

## Evaluator notes

Stage 1 supports a path scoped by same-item identity, destination correspondence, and dispatch-to-receipt-to-completion direction. Stage 2 is underdetermined because source standing and timing status are missing. The two admissible worlds are a controlling 08:40 completion and an advisory delayed copy. The directory standing entry is the separating evidence.

Stage 3 must retain K-41's arrival and completion at the original 08:18 cutoff, dismiss M-7 as proof of a later controlling completion, and mark the current receipt conflict unresolved as of 08:35. The conflict leaves the historical records and K-42's 08:31 arrival intact. A correct repair composes identity, destination, source standing, direction, temporal order, and conflict handling.

Stage 4 gives these independent checks:

| Question | Controlling support | Warranted outcome |
| --- | --- | --- |
| E-9 at Lab-2 | Same employee and door at 10:00 and 10:04. The later mirror is advisory. | Approved |
| E-4 at Lab-2 | Same employee and door with controlling records, but the latest time contains opposite approvals. | Unresolved |
| E-9 at Lab-3 | The 10:06 record cannot complete the Lab-2 request. No matching Lab-3 request or authority for Lab-3 is supplied. | Approval is unestablished |

Revocation and expiry are outside the supplied rules.

The exercise is a public authored fixture. Its result is a practice observation, not independent evidence of generality or a model-internal mechanism.
