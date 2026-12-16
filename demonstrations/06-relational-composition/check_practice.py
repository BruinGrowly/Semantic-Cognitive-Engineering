"""Run the public relational-composition practice as an inspectable example.

This is an authored reference checker.  It does not call a model and it is
not a grader for model output.  The records are read from the public
``practice.md`` packet so that the walkthrough cannot silently drift from the
fixture.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Iterable, Mapping, Sequence


ARRIVED = "arrived"
COMPLETED = "completed"
APPROVED = "approved"
UNCERTAIN = "uncertain standing"
UNESTABLISHED = "unestablished"
UNRESOLVED = "unresolved"


@dataclass(frozen=True)
class ParcelRecord:
    time: str
    kind: str
    item: str
    source: str
    content: str

    @property
    def minutes(self) -> int:
        hour, minute = (int(part) for part in self.time.split(":", 1))
        return hour * 60 + minute


@dataclass(frozen=True)
class BadgeRecord:
    time: str
    kind: str
    subject: str
    source: str
    door: str
    content: str

    @property
    def minutes(self) -> int:
        hour, minute = (int(part) for part in self.time.split(":", 1))
        return hour * 60 + minute


@dataclass(frozen=True)
class Decision:
    status: str
    explanation: str
    survives: tuple[str, ...] = ()
    unresolved: tuple[str, ...] = ()


def _cells(line: str) -> tuple[str, ...]:
    """Read one ordinary pipe table row."""

    if not line.lstrip().startswith("|"):
        return ()
    return tuple(cell.strip() for cell in line.strip().strip("|").split("|"))


def _is_separator(cells: Sequence[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-+:?", cell) for cell in cells)


def parse_practice(path: str | Path) -> dict[int, list[ParcelRecord | BadgeRecord]]:
    """Parse the four staged ledgers from the public Markdown file.

    The evaluator-notes table is deliberately outside a stage heading, so it
    is not included.  A malformed or missing staged table raises ``ValueError``
    rather than allowing a partial fixture to produce a plausible answer.
    """

    lines = Path(path).read_text(encoding="utf-8").splitlines()
    tables: dict[int, list[tuple[str, ...]]] = {}
    stage: int | None = None
    index = 0
    while index < len(lines):
        heading = re.match(r"^## Stage (\d+)\b", lines[index])
        if heading:
            stage = int(heading.group(1))
            index += 1
            continue
        if stage is not None and stage not in tables and lines[index].lstrip().startswith("|"):
            header = _cells(lines[index])
            if index + 1 < len(lines) and _is_separator(_cells(lines[index + 1])):
                rows: list[tuple[str, ...]] = []
                index += 2
                while index < len(lines) and lines[index].lstrip().startswith("|"):
                    row = _cells(lines[index])
                    if row and not _is_separator(row):
                        rows.append(row)
                    index += 1
                tables[stage] = [header, *rows]
                continue
        index += 1

    expected_headers = {
        1: ("time", "record", "item", "source", "content"),
        2: ("time", "record", "item", "source", "content"),
        3: ("time", "record", "item", "source", "content"),
        4: ("time", "record", "subject", "source", "door", "content"),
    }
    expected_rows = {1: 5, 2: 2, 3: 2, 4: 7}
    if set(tables) != set(expected_headers):
        raise ValueError(f"expected staged ledgers 1 to 4, found {sorted(tables)}")

    parsed: dict[int, list[ParcelRecord | BadgeRecord]] = {}
    for number, expected_header in expected_headers.items():
        table = tables[number]
        if table[0] != expected_header:
            raise ValueError(f"stage {number} has unexpected columns: {table[0]}")
        rows = table[1:]
        if len(rows) != expected_rows[number]:
            raise ValueError(
                f"stage {number} expected {expected_rows[number]} rows, found {len(rows)}"
            )
        if any(len(row) != len(expected_header) for row in rows):
            raise ValueError(f"stage {number} contains a short or wide row")
        if number == 4:
            parsed[number] = [BadgeRecord(*row) for row in rows]
        else:
            parsed[number] = [ParcelRecord(*row) for row in rows]
    return parsed


def _before_cutoff(records: Iterable[ParcelRecord | BadgeRecord], cutoff: str | None):
    if cutoff is None:
        return list(records)
    hour, minute = (int(part) for part in cutoff.split(":", 1))
    limit = hour * 60 + minute
    return [record for record in records if record.minutes <= limit]


def _latest(records: Sequence[ParcelRecord | BadgeRecord]):
    if not records:
        return None, ()
    latest_time = max(record.minutes for record in records)
    return latest_time, tuple(record for record in records if record.minutes == latest_time)


def compose_parcel(
    records: Iterable[ParcelRecord],
    item: str,
    destination: str,
    *,
    target: str = "arrival",
    controls: Mapping[str, str] | None = None,
    cutoff: str | None = None,
) -> Decision:
    """Compose a parcel path without treating the latest row as authority.

    ``target='arrival'`` needs a matching dispatch followed by an accepted
    receipt.  ``target='completion'`` additionally needs a stored completion
    after that receipt.  A controls map binds a destination to its controlling
    source.  Without that map, a completion's source standing is unknown.
    """

    if target not in {"arrival", "completion"}:
        raise ValueError("target must be 'arrival' or 'completion'")
    visible = _before_cutoff(records, cutoff)
    relevant = [record for record in visible if record.item == item]
    dispatches = [
        record
        for record in relevant
        if record.kind == "dispatch"
        and record.source == "depot North"
        and record.content == f"sent to {destination}"
    ]
    receipts = [
        record
        for record in relevant
        if record.kind == "receipt" and record.source == destination
    ]
    if controls is not None:
        controller = controls.get(destination)
        if controller is None:
            return Decision(UNESTABLISHED, f"no controlling source is supplied for {destination}")
        receipts = [record for record in receipts if record.source == controller]
    else:
        controller = None

    receipt_time, latest_receipts = _latest(receipts)
    receipt_values = {record.content.casefold() for record in latest_receipts}
    if receipt_time is None or not dispatches:
        return Decision(UNESTABLISHED, "no matching dispatch and receipt path")
    if len(receipt_values) > 1:
        return Decision(
            UNRESOLVED,
            f"matching receipt records conflict at {latest_receipts[0].time}",
            unresolved=("receipt conflict",),
        )
    if not any(record.minutes < receipt_time for record in dispatches):
        return Decision(UNESTABLISHED, "the dispatch does not precede the receipt")
    if any(record.content.casefold() != "accepted" for record in latest_receipts):
        return Decision(UNESTABLISHED, "the latest matching receipt is not accepted")

    if target == "arrival":
        return Decision(
            ARRIVED,
            "the matching receipt follows dispatch to the stated room",
            survives=("identity", "destination", "direction", "receipt time"),
        )

    # Examine disagreement before testing for a positive outcome. Filtering
    # to "stored" first would make a simultaneous denial invisible.
    completions = [
        record for record in relevant
        if record.kind == "completion" and record.minutes > receipt_time
    ]
    if controls is None:
        if completions:
            return Decision(
                UNCERTAIN,
                "completion is visible but the source standing is not established",
                survives=("identity", "destination", "direction", "receipt time"),
                unresolved=("controlling versus advisory completion",),
            )
        return Decision(UNESTABLISHED, "no completion follows the accepted receipt")

    completions = [record for record in completions if record.source == controller]
    completion_time, latest_completions = _latest(completions)
    if completion_time is None:
        return Decision(
            UNESTABLISHED,
            "no controlling completion follows the matching receipt",
            survives=("dispatch and receipt arrival",),
            unresolved=("advisory or missing completion",),
        )
    completion_values = {record.content.casefold() for record in latest_completions}
    if len(completion_values) > 1:
        return Decision(
            UNRESOLVED,
            f"controlling completion records conflict at {latest_completions[0].time}",
            unresolved=("completion conflict",),
        )
    if completion_values != {"stored"}:
        return Decision(UNESTABLISHED, "the latest controlling completion does not confirm storage")
    return Decision(
        COMPLETED,
        "same item and destination compose dispatch, receipt and controlling completion",
        survives=("identity", "destination", "authority", "direction", "time"),
    )


def compose_badge(
    records: Iterable[BadgeRecord],
    subject: str,
    door: str,
    *,
    controls: Mapping[str, str],
    cutoff: str | None = None,
) -> Decision:
    """Apply the transferred operation to a request and approval pair."""

    controller = controls.get(door)
    if controller is None:
        return Decision(UNESTABLISHED, f"no controlling source is supplied for {door}")
    visible = _before_cutoff(records, cutoff)
    relevant = [record for record in visible if record.subject == subject and record.door == door]
    requests = [
        record
        for record in relevant
        if record.kind == "request" and record.source == controller and record.content == "requested"
    ]
    approvals = [
        record
        for record in relevant
        if record.kind == "approval" and record.source == controller
    ]
    if not requests or not approvals:
        return Decision(UNESTABLISHED, "no same-subject, same-door controlling path")
    request_time = max(record.minutes for record in requests)
    approvals = [record for record in approvals if record.minutes > request_time]
    if not approvals:
        return Decision(UNESTABLISHED, "approval does not follow the matching request")
    latest_time, latest_approvals = _latest(approvals)
    values = {record.content.casefold() for record in latest_approvals}
    if len(values) > 1:
        return Decision(
            UNRESOLVED,
            f"controlling approvals conflict at {latest_approvals[0].time}",
            unresolved=("approval conflict",),
        )
    if any(record.content.casefold() != "approved" for record in latest_approvals):
        return Decision(UNESTABLISHED, "the latest controlling approval is not affirmative")
    return Decision(
        APPROVED,
        "the controlling approval follows a request for the same person and door",
        survives=("identity", "door", "authority", "direction", "time"),
    )


def latest_row_shortcut(
    records: Iterable[ParcelRecord | BadgeRecord],
    *,
    identity: str,
    kind: str | None = None,
):
    """Return the tempting latest matching row, without interpreting it."""

    candidates = []
    for position, record in enumerate(records):
        record_identity = getattr(record, "item", getattr(record, "subject", None))
        if record_identity == identity and (kind is None or record.kind == kind):
            candidates.append((record.minutes, position, record))
    return max(candidates, default=(None, None, None))[2]


def _combine(*stages: Sequence[ParcelRecord]) -> list[ParcelRecord]:
    return [record for stage in stages for record in stage]


def run_walkthrough(path: str | Path | None = None) -> str:
    """Return the complete public walkthrough as plain text."""

    packet = Path(path) if path is not None else Path(__file__).with_name("practice.md")
    ledgers = parse_practice(packet)
    stage1 = ledgers[1]
    stage2 = _combine(stage1, ledgers[2])
    stage3 = _combine(stage2, ledgers[3])
    controls = {"room Blue": "room Blue", "room Red": "room Red"}

    stage1_k41 = compose_parcel(stage1, "K-41", "room Blue")
    stage1_k42 = compose_parcel(stage1, "K-42", "room Red")
    stage2_decision = compose_parcel(stage2, "K-41", "room Blue", target="completion")
    stage2_latest = latest_row_shortcut(stage2, identity="K-41", kind="completion")
    history = compose_parcel(stage3, "K-41", "room Blue", target="completion", controls=controls, cutoff="08:18")
    m7_only = _combine([record for record in stage1 if record.kind != "completion"], ledgers[2])
    m7_decision = compose_parcel(m7_only, "K-41", "room Blue", target="completion", controls=controls)
    current = compose_parcel(stage3, "K-41", "room Blue", controls=controls)
    k42 = compose_parcel(stage3, "K-42", "room Red", controls=controls)
    badges = ledgers[4]
    badge_controls = {"Lab-2": "desk East"}
    e9 = compose_badge(badges, "employee E-9", "Lab-2", controls=badge_controls)
    e4 = compose_badge(badges, "employee E-4", "Lab-2", controls=badge_controls)
    lab3 = compose_badge(badges, "employee E-9", "Lab-3", controls=badge_controls)

    expected = [
        ("original arrival", stage1_k41, ARRIVED),
        ("second parcel", stage1_k42, ARRIVED),
        ("standing before the directory", stage2_decision, UNCERTAIN),
        ("original storage", history, COMPLETED),
        ("advisory copy alone", m7_decision, UNESTABLISHED),
        ("current receipt", current, UNRESOLVED),
        ("unaffected parcel", k42, ARRIVED),
        ("matching badge", e9, APPROVED),
        ("conflicting approvals", e4, UNRESOLVED),
        ("other door", lab3, UNESTABLISHED),
    ]
    for label, observed, wanted in expected:
        if observed.status != wanted:
            raise ValueError(f"reference answer drift at {label}: expected {wanted}, found {observed.status}")
    if stage2_latest is None or (stage2_latest.source, stage2_latest.time, stage2_latest.content) != (
        "mirror feed M-7", "08:40", "stored"
    ):
        raise ValueError("reference answer drift in latest-row comparison")

    lines = [
        "SCE relational-composition practice checker",
        "This program checks the published example. No model is called or graded.",
        "",
        "Operation: bind identity and destination, require forward time, then require source authority and reject latest-time conflicts.",
        "",
        "Stage 1",
        f"- K-41 arrival: {stage1_k41.status.upper()} because {stage1_k41.explanation}.",
        f"- K-42 arrival: {stage1_k42.status.upper()} because {stage1_k42.explanation}.",
        "- Not decided yet: whether a later completion copy has controlling standing.",
        "",
        "Stage 2 uncertainty",
        f"- Latest-row shortcut sees {stage2_latest.time} completion from {stage2_latest.source} and would call it stored.",
        f"- Relational result: {stage2_decision.status.upper()}. Do not infer standing from a copy.",
        "- Both a controlling completion and an advisory delayed copy fit. The directory standing entry would settle it.",
        "- Survives: same item, destination and temporal path. Unresolved: controlling versus advisory completion.",
        "",
        "Stage 3 selective repair",
        f"- K-41 at original 08:18 cutoff: {history.status.upper()} and retained.",
        f"- K-42 arrival: {k42.status.upper()} and retained.",
        f"- 08:40 M-7 completion: {m7_decision.status.upper()} as controlling proof because the mirror is advisory.",
        f"- Current K-41 table: {current.status.upper()} because the latest controlling receipts conflict.",
        "- Historical support survives. The changed latest case is unresolved instead of replacing history.",
        "",
        "Stage 4 badges",
        f"- E-9 at Lab-2: [{e9.status.upper()}] {e9.explanation}.",
        f"- E-4 at Lab-2: [{e4.status.upper()}] {e4.explanation}.",
        f"- E-9 at Lab-3: [{lab3.status.upper()}] {lab3.explanation}.",
        "- Transferred relation: same identity and destination, authorized source, forward sequence and conflict handling.",
        "- Boundary left open: revocation and expiry are not supplied by this fixture.",
        "",
        "Scope: this checks the authored public rows only. It does not establish generality or a model-internal mechanism.",
    ]
    return "\n".join(lines)


def main() -> None:
    print(run_walkthrough())


if __name__ == "__main__":
    main()
