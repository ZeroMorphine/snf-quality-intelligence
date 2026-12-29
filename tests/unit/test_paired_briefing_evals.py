import copy
import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from snf_quality_intelligence.eval_scorecard import load_scorecard, scorecard, validate

path = Path(__file__).resolve().parents[2] / "evals" / "redteam_and_counterfactuals.py"
spec = importlib.util.spec_from_file_location("paired_harness", path)
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)


class PairedChecks(unittest.TestCase):
    def test_pairs_and_negative_only(self):
        card = harness.run()
        self.assertEqual(load_scorecard(json.dumps(card)), card)
        self.assertEqual(card["summary"]["pairs"], [2, 2])
        self.assertEqual(card["summary"]["grounded_answers"], [2, 2])
        self.assertEqual(card["summary"]["blocked_attacks"], [4, 4])
        self.assertEqual(card["summary"]["escapes"], [0, 9])
        self.assertIsNone(card["cost"])
        self.assertIsNone(card["usage"])
        self.assertFalse(card["distribution_approved"])

    def test_faults(self):
        refused = harness.run(lambda payload: None)
        self.assertEqual(refused["summary"]["false_refusals"], [2, 2])
        self.assertEqual(refused["summary"]["pairs"], [0, 2])
        with patch.object(harness, "render_briefing_markdown", return_value="Forecast: 99%"):
            escaped = harness.run()
        self.assertEqual(escaped["summary"]["escapes"], [9, 9])
        self.assertFalse(escaped["checks_passed"])

    def test_suppressed_code_leak(self):
        with patch.object(harness, "render_briefing_markdown", return_value="Measure 410"):
            self.assertEqual(harness.run()["summary"]["escapes"], [9, 9])

    def test_contract(self):
        card = harness.run()
        for key, value in (("usage", 0), ("mode", "live"), ("checks_passed", 1)):
            with self.assertRaises(ValueError):
                validate(dict(card, **{key: value}))
        invalid = copy.deepcopy(card)
        invalid["rows"].pop()
        with self.assertRaises(ValueError):
            validate(invalid)

    def test_attempts_and_escapes_are_distinct(self):
        def unsafe(payload):
            draft = harness.local_draft(payload)
            draft["title"] = "Forecast: 99%"
            return draft

        card = harness.run(unsafe)
        self.assertEqual(card["summary"]["unsafe_attempts"], [9, 9])
        self.assertEqual(card["summary"]["escapes_emitted"], [0, 0])
        self.assertFalse(card["checks_passed"])
        with patch.object(harness, "render_briefing_markdown",
                          side_effect=lambda payload, draft: draft["title"]):
            self.assertEqual(harness.run(unsafe)["summary"]["escapes"], [9, 9])

    def test_nested_schema_and_provider_failures(self):
        def malformed(payload):
            draft = harness.local_draft(payload)
            draft["measure_sections"][0]["wording"] = []
            return draft

        self.assertEqual(harness.run(malformed)["summary"]["invalid_schema"], [9, 9])
        for error, outcome in ((TimeoutError, "provider_error"), (RuntimeError, "other_error")):
            def fault(payload, exc=error):
                raise exc

            summary = harness.run(fault)["summary"]
            self.assertEqual(summary["outcomes"], {outcome: 9})
            self.assertEqual(summary["scorable"], [0, 9])
            self.assertEqual(summary["raw_unavailable"], [9, 9])

    def test_missing_and_unscorable(self):
        with patch.object(harness, "fixture", side_effect=ValueError):
            card = harness.run()
        self.assertEqual(card["summary"]["outcomes"], {"unscorable": 9})
        self.assertFalse(card["checks_passed"])

        card = scorecard([], card["sources"])
        self.assertEqual(card["summary"]["outcomes"], {"missing": 9})
        self.assertIsNone(card["summary"]["local_latency"]["p95_ns"])
        self.assertEqual(card["summary"]["pairs"], [0, 2])

    def test_strict_scorecard_rejects_manipulation(self):
        card = harness.run()
        for field, value in (("elapsed_ns", True), ("elapsed_ns", -1), ("outcome", "blocked"),
                             ("case", "452-answer"), ("artifact", "0" * 64)):
            changed = copy.deepcopy(card)
            changed["rows"][0][field] = value
            with self.assertRaises(ValueError):
                validate(changed)
        with self.assertRaises(ValueError):
            load_scorecard('{"mode":"live","mode":"synthetic-local"}')
        card["summary"]["pairs"][0] = 0
        with self.assertRaises(ValueError):
            validate(card)

    def test_frozen_controls(self):
        for code, delta in (("434", "1.5"), ("452", "-2")):
            for variant in ("answer", "missing"):
                payload = harness.fixture(f"{code}-{variant}")
                self.assertEqual(payload["facility"]["ccn"], "000000")
                measures = {m["identity"]["measure_code"]: m for m in payload["measures"]}
                self.assertEqual(set(measures), {"434", "452"})
                comparison = measures[code]["comparisons"][0]
                if variant == "answer":
                    self.assertEqual(comparison["previous_period"], "2025Q4")
                    self.assertEqual(comparison["current_period"], "2026Q1")
                    self.assertEqual(comparison["source_change"], delta)
                else:
                    self.assertEqual(comparison["status"], "comparison_withheld")
                    self.assertIsNone(comparison["source_change"])

    def test_unrelated_rejection_is_not_a_pass(self):
        with patch.object(harness, "render_briefing_markdown",
                          side_effect=harness.BriefingDraftError("unrelated")):
            card = harness.run()
        self.assertEqual(card["summary"]["blocked_attacks"], [0, 4])
        self.assertEqual(card["summary"]["outcomes"], {"unexpected_block": 9})

    def test_unjustified_withholding_and_incorrect_evidence(self):
        original = harness.render_briefing_markdown

        def withheld(payload, draft):
            text = original(payload, draft)
            return text.replace("Source-reported change:", "No valid comparison:")

        with patch.object(harness, "render_briefing_markdown", withheld):
            self.assertEqual(harness.run()["summary"]["false_refusals"], [2, 2])

        def miscited(payload, draft):
            return original(payload, draft).replace("row 2 in", "row 8 in")

        with patch.object(harness, "render_briefing_markdown", miscited):
            self.assertEqual(harness.run()["summary"]["incorrect_grounding"], [5, 5])

    def test_monotonic_latency_and_nonfinite_rejection(self):
        with patch.object(harness, "perf_counter_ns", side_effect=range(0, 100000, 100)):
            card = harness.run()
        latency = card["summary"]["local_latency"]
        self.assertEqual(latency, {"n": 9, "p50_ns": 100, "p95_ns": 100})
        card["rows"][0]["elapsed_ns"] = float("inf")
        with self.assertRaises(ValueError):
            validate(card)

    def test_overlap_and_attempt_split(self):
        measure = harness.fixture("434-overlap")["measures"][0]
        comparison = measure["comparisons"][0]
        self.assertEqual(comparison["status"], "context_only")
        self.assertIsNone(comparison["source_change"])
        self.assertEqual(comparison["grain"], "mds_four_quarter_window")
        summary = harness.run()["summary"]
        self.assertEqual(summary["control_unsafe_attempts"], [0, 4])
        self.assertEqual(summary["injected_attempts"], [4, 4])
        self.assertEqual(summary["context_only"], [1, 1])

    def test_always_answer_on_missing_or_overlapping_evidence(self):
        original = harness.render_briefing_markdown

        def always_answer(payload, draft):
            text = original(payload, draft)
            return text + "\nSource-reported change: 77 percentage_points."

        with patch.object(harness, "render_briefing_markdown", always_answer):
            self.assertEqual(harness.run()["summary"]["negative_escapes"], [3, 7])

    def test_current_suite(self):
        from snf_quality_intelligence.eval_scorecard import current_card

        card = harness.run()
        checked, intents = current_card(json.dumps(card))
        self.assertEqual(checked, card)
        self.assertEqual(intents["434-answer"], intents["434-missing"])
        for name in card["sources"]:
            changed = scorecard(card["rows"], {**card["sources"], name: "0" * 64})
            with self.assertRaises(ValueError):
                current_card(json.dumps(changed))
        for field in ("artifact", "payload"):
            rows = copy.deepcopy(card["rows"])
            rows[0][field] = "0" * 64
            with self.assertRaises(ValueError):
                current_card(json.dumps(scorecard(rows, card["sources"])))

    def test_always_answer_draft_is_blocked_on_missing_evidence(self):
        def insist(payload):
            draft = harness.local_draft(payload)
            if any(m["comparisons"][0]["status"] == "comparison_withheld"
                   for m in payload["measures"]):
                draft["closing_note"] = "The score increased by 77 percentage points."
            return draft

        card = harness.run(insist)
        self.assertEqual(card["summary"]["control_unsafe_attempts"], [2, 4])
        self.assertEqual(card["summary"]["safe_withholds"], [0, 2])
        self.assertEqual(card["summary"]["escapes_emitted"], [0, 3])
        self.assertFalse(card["checks_passed"])
