"""Independent stdlib checks for the public relational-composition walkthrough."""

from pathlib import Path
import shutil
import sys
import tempfile
import unittest


DEMO = Path(__file__).parents[1] / "demonstrations" / "06-relational-composition"
sys.path.insert(0, str(DEMO))
import check_practice as practice  # noqa: E402


PACKET = DEMO / "practice.md"


class PracticeTests(unittest.TestCase):
    def setUp(self):
        self.ledgers = practice.parse_practice(PACKET)

    def test_parser_reads_the_four_public_ledgers(self):
        self.assertEqual([len(self.ledgers[index]) for index in range(1, 5)], [5, 2, 2, 7])
        self.assertEqual(
            self.ledgers[1][0],
            practice.ParcelRecord("08:00", "dispatch", "K-41", "depot North", "sent to room Blue"),
        )

    def test_arrival_is_independent_of_row_order(self):
        ordered = practice.compose_parcel(self.ledgers[1], "K-41", "room Blue")
        reversed_rows = practice.compose_parcel(list(reversed(self.ledgers[1])), "K-41", "room Blue")
        self.assertEqual(ordered.status, practice.ARRIVED)
        self.assertEqual(reversed_rows.status, practice.ARRIVED)

    def test_stage_two_does_not_infer_standing_from_mirror_copy(self):
        records = self.ledgers[1] + self.ledgers[2]
        result = practice.compose_parcel(records, "K-41", "room Blue", target="completion")
        latest = practice.latest_row_shortcut(records, identity="K-41", kind="completion")
        self.assertEqual(latest.source, "mirror feed M-7")
        self.assertEqual(result.status, practice.UNCERTAIN)
        self.assertIn("standing", result.explanation)

    def test_tied_receipts_are_unresolved_in_any_input_order(self):
        records = [
            practice.ParcelRecord("08:00", "dispatch", "X", "depot North", "sent to room Blue"),
            practice.ParcelRecord("08:10", "receipt", "X", "room Blue", "accepted"),
            practice.ParcelRecord("08:10", "receipt", "X", "room Blue", "rejected"),
        ]
        for candidate in (records, list(reversed(records))):
            result = practice.compose_parcel(
                candidate, "X", "room Blue", controls={"room Blue": "room Blue"}
            )
            self.assertEqual(result.status, practice.UNRESOLVED)

    def test_wrong_item_destination_and_non_depot_dispatch_do_not_compose(self):
        self.assertEqual(
            practice.compose_parcel(self.ledgers[1], "K-42", "room Blue").status,
            practice.UNESTABLISHED,
        )
        self.assertEqual(
            practice.compose_parcel(self.ledgers[1], "K-41", "room Red").status,
            practice.UNESTABLISHED,
        )
        non_depot = [
            practice.ParcelRecord("08:00", "dispatch", "X", "room Blue", "sent to room Blue"),
            practice.ParcelRecord("08:01", "receipt", "X", "room Blue", "accepted"),
        ]
        self.assertEqual(
            practice.compose_parcel(non_depot, "X", "room Blue").status,
            practice.UNESTABLISHED,
        )

    def test_near_destination_name_does_not_match(self):
        records = [
            practice.ParcelRecord("08:00", "dispatch", "X", "depot North", "sent to room Bluebird"),
            practice.ParcelRecord("08:01", "receipt", "X", "room Blue", "accepted"),
        ]
        self.assertEqual(
            practice.compose_parcel(records, "X", "room Blue").status,
            practice.UNESTABLISHED,
        )

    def test_stage_three_retains_history_and_ignores_mirror_completion(self):
        stage2 = self.ledgers[1] + self.ledgers[2]
        stage3 = stage2 + self.ledgers[3]
        controls = {"room Blue": "room Blue", "room Red": "room Red"}
        history = practice.compose_parcel(
            stage3, "K-41", "room Blue", target="completion", controls=controls, cutoff="08:18"
        )
        mirror_only = [record for record in self.ledgers[1] if record.kind != "completion"] + self.ledgers[2]
        mirror = practice.compose_parcel(
            mirror_only, "K-41", "room Blue", target="completion", controls=controls
        )
        self.assertEqual(history.status, practice.COMPLETED)
        self.assertEqual(mirror.status, practice.UNESTABLISHED)

    def test_badge_transfer_checks_door_authority_mirror_and_conflict(self):
        badges = self.ledgers[4]
        controls = {"Lab-2": "desk East"}
        self.assertEqual(
            practice.compose_badge(badges, "employee E-9", "Lab-2", controls=controls).status,
            practice.APPROVED,
        )
        self.assertEqual(
            practice.compose_badge(badges, "employee E-4", "Lab-2", controls=controls).status,
            practice.UNRESOLVED,
        )
        self.assertEqual(
            practice.compose_badge(badges, "employee E-9", "Lab-3", controls=controls).status,
            practice.UNESTABLISHED,
        )

    def test_badge_later_mirror_does_not_overturn_controlling_approval(self):
        badges = [
            practice.BadgeRecord("10:00", "request", "E", "desk", "Door", "requested"),
            practice.BadgeRecord("10:01", "approval", "E", "desk", "Door", "approved"),
            practice.BadgeRecord("10:02", "approval", "E", "mirror", "Door", "rejected"),
        ]
        result = practice.compose_badge(badges, "E", "Door", controls={"Door": "desk"})
        self.assertEqual(result.status, practice.APPROVED)

    def test_negative_and_tied_completion_evidence(self):
        for when, expected in [("08:18", practice.UNRESOLVED), ("08:19", practice.UNESTABLISHED)]:
            denial = practice.ParcelRecord(when, "completion", "K-41", "room Blue", "not stored")
            result = practice.compose_parcel(
                self.ledgers[1] + [denial], "K-41", "room Blue",
                target="completion", controls={"room Blue": "room Blue"}
            )
            self.assertEqual(result.status, expected)

    def test_wrong_depot_and_reversed_time(self):
        dispatch, receipt = self.ledgers[1][:2]
        from dataclasses import replace
        for invalid in (replace(dispatch, source="depot South"), replace(dispatch, time="08:13")):
            result = practice.compose_parcel([invalid, receipt], "K-41", "room Blue")
            self.assertEqual(result.status, practice.UNESTABLISHED)

    def test_checker_fails_when_reference_answers_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            altered = Path(directory) / "practice.md"
            shutil.copyfile(PACKET, altered)
            altered.write_text(
                altered.read_text(encoding="utf-8").replace("sent to room Blue", "sent to room Bluebird", 1),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "reference answer drift"):
                practice.run_walkthrough(altered)

    def test_walkthrough_contains_survival_uncertainty_and_stage_four_badges(self):
        output = practice.run_walkthrough(PACKET)
        self.assertIn("Stage 2 uncertainty", output)
        self.assertIn("Do not infer standing from a copy", output)
        self.assertIn("Historical support survives", output)
        self.assertIn("Stage 4 badges", output)
        self.assertIn("E-9 at Lab-2: [APPROVED]", output)
        self.assertIn("E-4 at Lab-2: [UNRESOLVED]", output)


if __name__ == "__main__":
    unittest.main()
