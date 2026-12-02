"""Regression tests for the generated process report."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "process"


class ProcessReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = (REPORT / "index.html").read_text(encoding="utf-8")
        cls.data = json.loads((REPORT / "report_data.json").read_text(encoding="utf-8"))

    def test_modern_report_links_to_local_app_and_describes_backend(self) -> None:
        modern = (REPORT / "index_new.html").read_text(encoding="utf-8")
        header = modern.split('<header class="fixed-header">', 1)[1].split('</header>', 1)[0]
        hero = modern.split('<section class="hero">', 1)[1].split('</section>', 1)[0]
        for section in (header, hero):
            self.assertIn('href="/"', section)
            self.assertIn('לאפליקציה', section)
        self.assertIn('href="#executive"', modern)
        self.assertIn('שרת האפליקציה מריץ זמנית את מודל זרוע המקור בלבד מקומית',
                      next(s for s in self.data['stages'] if s['id'] == '22')['decision'])

    def test_latest_comparisons_match_recorded_evidence(self) -> None:
        event_path = ROOT / "outputs/youtube04_event_comparison_v1/results.json"
        ablation_path = ROOT / "outputs/youtube_ablation_v1/session05_evaluation/summary.json"
        if not event_path.exists() or not ablation_path.exists():
            self.skipTest("Local experiment outputs are not available")
        events = json.loads(event_path.read_text(encoding="utf-8"))
        ablation = json.loads(ablation_path.read_text(encoding="utf-8"))
        self.assertEqual(events["existing"]["metrics"]["contact"]["5"]["tp"], 1)
        self.assertEqual(events["candidate"]["metrics"]["contact"]["5"]["tp"], 4)
        for arm in ("existing", "candidate"):
            self.assertEqual(events[arm]["metrics"]["wall"]["5"]["tp"], 0)
            self.assertEqual(events[arm]["metrics"]["pairing"]["5"]["tp"], 0)
        self.assertEqual(ablation["original_only"]["contact"]["5"]["tp"], 6)
        self.assertEqual(ablation["original_plus_youtube"]["contact"]["5"]["tp"], 5)
        for arm in ("original_only", "original_plus_youtube"):
            self.assertEqual(ablation[arm]["wall"]["5"]["tp"], 4)
            self.assertEqual(ablation[arm]["pairing"]["5"]["tp"], 4)
        stage = next(item for item in self.data["stages"] if item["id"] == "22")
        for value in ("1/6", "4/6", "6/9", "5/9"):
            self.assertIn(value, stage["decision"])
        # These figures belong to the archived pre-retraining chapter, not the
        # new comparison based on the exact original checkpoint.
        archived_report = REPORT / "archive/index_new_before_exact_original_stage09_20261130.html"
        historic = archived_report.read_text(encoding="utf-8") if archived_report.exists() else None
        if historic is not None:
            self.assertIn('id="youtube-event-ablation-20261128"', historic)
            for value in ("1 / 1 / 5", "4 / 1 / 2", "6 / 1 / 3", "5 / 1 / 4"):
                self.assertIn(value, historic)
        session07_path = ROOT / "outputs/session07_holdout_v1/results.json"
        if session07_path.exists():
            session07 = json.loads(session07_path.read_text(encoding="utf-8"))
            self.assertEqual(session07["original_only"]["metrics"]["contact"]["5"]["tp"], 7)
            self.assertEqual(session07["original_plus_youtube"]["metrics"]["contact"]["5"]["tp"], 6)
            for arm in ("original_only", "original_plus_youtube"):
                self.assertEqual(session07[arm]["metrics"]["wall"]["5"]["tp"], 6)
                self.assertEqual(session07[arm]["metrics"]["pairing"]["5"]["tp"], 5)
            if historic is not None:
                for value in ("7 / 2 / 3", "6 / 2 / 4", "6 / 0 / 2", "5 / 1 / 3"):
                    self.assertIn(value, historic)

    def test_youtube_round_status_matches_dataset_and_both_reports(self) -> None:
        manifest_path = ROOT / "data/processed/youtube_round_combined_v1/manifest.json"
        if manifest_path.exists():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["summary"]["train"]["images"], 149)
            self.assertEqual(manifest["summary"]["valid"]["images"], 48)
            self.assertEqual(set(manifest["excluded"]), {"session04", "session05", "youtube_video_04"})
        stage = next(item for item in self.data["stages"] if item["id"] == "22")
        self.assertIn("149", stage["status"])
        self.assertIn("48", stage["status"])
        for filename in ("index.html", "index_new.html"):
            content = (REPORT / filename).read_text(encoding="utf-8")
            self.assertIn("149", content)
            self.assertIn("48", content)
            self.assertIn("session04", content)

    def test_session_tracking_runs_use_matching_inputs_and_settings(self) -> None:
        coverage = {s["session_id"]: s for s in self.data["ball_detection_coverage"]["sessions"]}
        for session_id, runs in self.data["tracking_test_review"]["session_runs"].items():
            manifests = []
            for method, folder in runs.items():
                manifest = json.loads((ROOT / folder / "manifest.json").read_text(encoding="utf-8"))
                metrics = json.loads((ROOT / folder / "metrics.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["status"], "completed")
                self.assertEqual(manifest["session_id"], session_id)
                self.assertEqual(manifest["settings"].get("recovery_enabled", False), method == "recovery")
                self.assertEqual(metrics["raw_frames"], coverage[session_id]["detected_frames"])
                self.assertEqual(metrics["processed_frames"], coverage[session_id]["total_frames"])
                self.assertEqual(metrics["observed_frames"] + metrics["predicted_frames"],
                                 metrics["track_available_frames"])
                manifests.append(manifest)
            self.assertEqual(manifests[0]["detections_sha256"], manifests[1]["detections_sha256"])
            self.assertEqual(manifests[0]["video_sha256"], manifests[1]["video_sha256"])
            self.assertEqual(
                {k: v for k, v in manifests[0]["settings"].items() if k != "recovery_enabled"},
                {k: v for k, v in manifests[1]["settings"].items() if k != "recovery_enabled"},
            )

    def test_mathjax_and_formula_cards_are_present(self) -> None:
        self.assertIn('id="MathJax-script"', self.html)
        self.assertIn('class="formula-card"', self.html)

    def test_contact_summary_matches_frozen_event_evidence(self) -> None:
        evidence = json.loads(
            (REPORT / "stages/11-contact-baseline/results.json").read_text(encoding="utf-8")
        )
        rows = self.data["contact_event_review"]["rows"]
        self.assertIn("מגעי מחבט", self.data["contact_event_review"]["title"])
        for row, key in zip(rows, ("raw", "kalman", "recovery"), strict=True):
            result = evidence[key]
            self.assertEqual(row["candidates"], result["candidates"])
            self.assertEqual(row["events"], len(result["event_frames"]))
            for name in ("tp", "fp", "fn"):
                self.assertEqual(row[name], result["evaluation"]["3"][name])
        modern = (REPORT / "index_new.html").read_text(encoding="utf-8")
        for content in (self.html, modern):
            self.assertIn('id="contact-event-review"', content)
            self.assertNotIn("__CONTACT_EVENT_REVIEW__", content)

    def test_pipeline_order_keeps_pose_before_kalman(self) -> None:
        steps = [step["title"] for step in self.data["temporal_pipeline"]["flow"]]
        pose = next(index for index, title in enumerate(steps) if "MediaPipe" in title)
        kalman = next(index for index, title in enumerate(steps) if "Kalman" in title)
        self.assertLess(pose, kalman)

    def test_rejected_wall_algorithms_are_not_rendered_as_tables(self) -> None:
        evidence = json.loads(
            (REPORT / "stages/12-wall-turn-baseline/results.json").read_text(encoding="utf-8")
        )
        rows = self.data["wall_event_review"]["rows"]
        self.assertEqual(len(rows), 6)
        for row in rows:
            result = evidence[row["key"]]
            self.assertEqual(row["events"], len(result["event_frames"]))
            self.assertEqual(row["candidates"], result["candidates"])
            for metric in ("tp", "fp", "fn"):
                self.assertEqual(row[metric], result["evaluation"]["3"][metric])
            self.assertEqual(result["evaluation"]["3"]["tp"] + result["evaluation"]["3"]["fn"], 5)
        for filename in ("index.html", "index_new.html"):
            content = (REPORT / filename).read_text(encoding="utf-8")
            self.assertNotIn('id="wall-tests-details"', content)
            self.assertNotIn('id="wall-event-review"', content)
            self.assertNotIn('id="wall-adjudicated-results"', content)
            self.assertNotIn("__WALL_EVENT_REVIEW__", content)

    def test_all_rendered_tables_exclude_rejected_wall_algorithms(self) -> None:
        for filename in ("index.html", "index_new.html"):
            content = (REPORT / filename).read_text(encoding="utf-8")
            tables = re.findall(r"<table\b.*?</table>", content, flags=re.IGNORECASE | re.DOTALL)
            self.assertTrue(tables)
            for table in tables:
                self.assertNotRegex(table, r"(?i)\b(?:cosine|vertical)\b")
                self.assertNotIn("קוסינוס", table)
                self.assertNotIn("אנכי", table)

    def test_historical_cosine_summary_preserves_original_denominator(self) -> None:
        evidence = json.loads(
            (REPORT / "stages/13-wall-cosine/results.json").read_text(encoding="utf-8")
        )
        followup = self.data["wall_event_review"]["followups"][0]
        self.assertEqual(len(followup["rows"]), 6)
        for row in followup["rows"]:
            result = evidence[row["key"]]
            for metric in ("tp", "fp", "fn"):
                self.assertEqual(row[metric], result["evaluation"]["3"][metric])
            self.assertEqual(row["tp"] + row["fn"], 5)
            self.assertEqual(result["evaluation"]["3"]["matches"][0]["reference"], 613)
        for filename in ("index.html", "index_new.html"):
            content = (REPORT / filename).read_text(encoding="utf-8")
            self.assertNotIn('id="wall-cosine-results"', content)
            self.assertNotIn('class="wall-summary-table"', content)
            self.assertNotIn('id="wall-adjudicated-results"', content)

    def test_floor_adjudication_preserves_contacts_and_original_annotations(self) -> None:
        original_path = ROOT / "data/annotations/session01.annotations.v2.json"
        original = json.loads(original_path.read_text(encoding="utf-8"))
        revised = json.loads((ROOT / "data/annotations/revisions/session01.annotations.r3.json").read_text(encoding="utf-8"))
        identity = lambda event: (event["event_id"], event["shot_id"], event["frame"])
        self.assertEqual(
            [identity(e) for e in original["events"] if e["event_type"] == "contact"],
            [identity(e) for e in revised["events"] if e["event_type"] == "contact"],
        )
        self.assertEqual([e["frame"] for e in revised["events"] if e["event_type"] == "wall_impact"],
                         [374, 415, 525, 579])
        self.assertIn(613, [e["frame"] for e in original["events"] if e["event_type"] == "wall_impact"])

    def test_event_timeline_uses_frozen_kalman_frames(self) -> None:
        timeline = self.data["contact_event_review"]["visual_timeline"]
        contact = json.loads(
            (REPORT / "stages/11-contact-baseline/results.json").read_text(encoding="utf-8")
        )
        wall = json.loads(
            (REPORT / "stages/15-wall-impulse/results.json").read_text(encoding="utf-8")
        )
        self.assertEqual(timeline["contact"]["prediction_frames"], contact["kalman"]["event_frames"])
        self.assertEqual(timeline["wall"]["prediction_frames"], wall["session01"]["results"]["raw"]["event_frames"])
        self.assertEqual(
            [session["session_id"] for session in timeline["sessions"]],
            [f"session0{index}" for index in range(1, 7)],
        )
        for key in ("session_runs", "wall_session_runs"):
            for session_id, folder in self.data["contact_event_review"][key].items():
                manifest = json.loads((ROOT / folder / "manifest.json").read_text(encoding="utf-8"))
                results = json.loads((ROOT / folder / "results.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["status"], "completed")
                self.assertEqual(manifest["session_id"], session_id)
                self.assertEqual(
                    manifest["split"],
                    "test" if session_id == "session05" else (
                        "validation" if session_id in ("session03", "session04") else "train"
                    ),
                )
                for method in ("raw", "kalman", "recovery"):
                    ev = results[method]["evaluation"]["3"]
                    self.assertEqual(ev["tp"] + ev["fn"], len(manifest["reference_frames"]))
                    self.assertEqual(ev["tp"] + ev["fp"], len(results[method]["event_frames"]))
        for filename in ("index.html", "index_new.html"):
            content = (REPORT / filename).read_text(encoding="utf-8")
            self.assertIn('id="event-detection-timeline"', content)
            self.assertIn('id="event-timeline-session-select"', content)
            if filename == "index.html":
                self.assertIn('id="wall-impulse-details"', content)
                self.assertIn('id="wall-impulse-methodology"', content)
            self.assertLess(
                content.index('</details>', content.index('id="contact-tests-details"')),
                content.index('id="event-session-results-dialog"'),
            )
            for session_id in (f"session0{index}" for index in range(1, 7)):
                self.assertIn(f'value="{session_id}"', content)
            self.assertNotIn("ניסוי המגע והקיר עם Kalman טרם הורץ עליו", content)
            self.assertNotIn("סשן הבדיקה הסופי נעול", content)
            self.assertNotIn('value="session07"', content.lower())
            self.assertNotIn("session 07", content.lower())
            if filename == "index.html":
                self.assertIn('id="event-session-results"', content)
            self.assertIn('id="wall-session-results"', content)
            self.assertIn("מועמדים לפני קיבוץ", content)
            self.assertIn("חיזוי אחרי קיבוץ", content)
            self.assertNotIn("פתיחת טבלת המדדים המלאה", content)
            self.assertNotIn("האירוע סביב 613 סווג כרצפה לפי הכרעת מיכל", content)

        for legacy_marker in (
            'id="pairing-session-summary"',
            'id="pairing-session-summary-link"',
            'id="pairing-session-summary-dialog"',
            'class="review-table-block review-table-scroll pair-table-scroll"',
            'class="pair-workspace"',
            'class="pair-visual-card pair-wall-card"',
            "pair-mirror-card",
            'id="pair-session-select"',
        ):
            self.assertIn(legacy_marker, self.html)

    def test_ball_detection_coverage_matches_saved_runs(self) -> None:
        coverage = self.data["ball_detection_coverage"]
        sessions = {session["session_id"]: session for session in coverage["sessions"]}
        self.assertEqual(list(sessions), [f"session0{index}" for index in range(1, 7)])

        metrics = json.loads(
            (ROOT / "artifacts/runs/tracking/session01/20261114T194135Z/metrics.json")
            .read_text(encoding="utf-8")
        )
        self.assertEqual(sessions["session01"]["total_frames"], metrics["processed_frames"])
        self.assertEqual(sessions["session01"]["detected_frames"], metrics["raw_frames"])

        session05_summary = json.loads(
            (ROOT / "artifacts/roboflow/session05_external_test/conf50/"
                    "session05_rfdetr_conf50.summary.json").read_text(encoding="utf-8")
        )
        self.assertEqual(sessions["session05"]["total_frames"], session05_summary["frames"])
        self.assertEqual(
            sessions["session05"]["detected_frames"],
            session05_summary["frames_with_class"]["tennis_ball"],
        )
        self.assertAlmostEqual(
            sessions["session05"]["coverage"], session05_summary["ball_frame_coverage"], places=4
        )

        session02_summary = json.loads(
            (ROOT / "artifacts/roboflow/session02_ball_coverage/conf50/"
                    "session02_rfdetr_conf50.summary.json").read_text(encoding="utf-8")
        )
        self.assertEqual(session02_summary["minimum_confidence"], 0.5)
        self.assertEqual(sessions["session02"]["total_frames"], session02_summary["frames"])
        self.assertEqual(
            sessions["session02"]["detected_frames"],
            session02_summary["frames_with_class"]["tennis_ball"],
        )
        self.assertAlmostEqual(
            sessions["session02"]["coverage"], session02_summary["ball_frame_coverage"], places=4
        )

        session06_summary = json.loads(
            (ROOT / "artifacts/roboflow/session06_ball_coverage/conf50/"
                    "session06_rfdetr_conf50.summary.json").read_text(encoding="utf-8")
        )
        self.assertEqual(session06_summary["minimum_confidence"], 0.5)
        self.assertEqual(sessions["session06"]["total_frames"], session06_summary["frames"])
        self.assertEqual(
            sessions["session06"]["detected_frames"],
            session06_summary["frames_with_class"]["tennis_ball"],
        )
        self.assertAlmostEqual(
            sessions["session06"]["coverage"], session06_summary["ball_frame_coverage"], places=4
        )

        session03_summary = json.loads(
            (ROOT / "artifacts/roboflow/session03_ball_coverage/conf50/"
                    "session03_rfdetr_conf50.summary.json").read_text(encoding="utf-8")
        )
        self.assertEqual(session03_summary["minimum_confidence"], 0.5)
        self.assertEqual(sessions["session03"]["total_frames"], session03_summary["frames"])
        self.assertEqual(sessions["session03"]["detected_frames"],
                         session03_summary["frames_with_class"]["tennis_ball"])
        self.assertEqual(sessions["session03"]["coverage"], session03_summary["ball_frame_coverage"])
        self.assertEqual(sessions["session03"]["longest_gap_frames"],
                         session03_summary["longest_gap_without_reported_ball_frames"])

        session04_summary = json.loads(
            (ROOT / "artifacts/roboflow/session04_ball_coverage/conf50/"
                    "session04_rfdetr_conf50.summary.json").read_text(encoding="utf-8")
        )
        self.assertEqual(session04_summary["minimum_confidence"], 0.5)
        self.assertEqual(sessions["session04"]["total_frames"], session04_summary["frames"])
        self.assertEqual(sessions["session04"]["detected_frames"],
                         session04_summary["frames_with_class"]["tennis_ball"])
        self.assertEqual(sessions["session04"]["coverage"], session04_summary["ball_frame_coverage"])
        self.assertEqual(sessions["session04"]["longest_gap_frames"],
                         session04_summary["longest_gap_without_reported_ball_frames"])

        for session_id in ("session01", "session02", "session03", "session04", "session05", "session06"):
            session = sessions[session_id]
            run_frames = sum(end - start + 1 for start, end in session["detected_runs"])
            self.assertEqual(run_frames, session["detected_frames"])

        self.assertIn('id="ball-detection-coverage"', self.html)
        self.assertIn('id="ball-coverage-session-select"', self.html)
        self.assertIn("זהו Coverage של פלט המודל ולא Recall", self.html)
        self.assertNotIn("__BALL_DETECTION_COVERAGE__", self.html)

    def test_current_wall_report_uses_corrected_four_event_denominator(self) -> None:
        results = json.loads((REPORT / "stages/14-floor-adjudication/results.json").read_text(encoding="utf-8"))
        review = self.data["wall_event_review"]["current_review"]
        self.assertEqual(review["reference_count"], 4)
        for row in review["rows"]:
            metrics = results[row["key"]]["evaluation"]["3"]
            for metric in ("tp", "fp", "fn"):
                self.assertEqual(row[metric], metrics[metric])
            self.assertEqual(row["tp"] + row["fn"], 4)

    def test_rejected_wall_rules_are_not_active_methodology_cards(self) -> None:
        methodology = self.data["ball_tracking_methodology"]
        self.assertEqual(
            [item["label"] for item in methodology["event_detection_flow"]],
            ["Tracking", "Contact", "Event Pairing"],
        )
        self.assertEqual(
            [item["tag"] for item in methodology["cards"]],
            ["Tracking", "Contact", "Event Pairing"],
        )

    def test_tracking_comparison_uses_common_frame_denominators(self) -> None:
        review = self.data["tracking_test_review"]
        evidence = json.loads(
            (REPORT / "stages/10-kalman-baseline/recovery.json").read_text(encoding="utf-8")
        )
        for row, count, key in zip(review["comparisons"], (8, 22), (
            "uniform_common_8_frames_mean_error_px", "failure_common_22_frames_mean_error_px"
        )):
            self.assertEqual(row["frames"], count)
            self.assertEqual(row["baseline"], f'{evidence[key]["baseline"]:.2f}px')
            self.assertEqual(row["recovery"], f'{evidence[key]["recovery"]:.2f}px')

    def test_both_reports_contain_shared_tracking_review(self) -> None:
        modern = (REPORT / "index_new.html").read_text(encoding="utf-8")
        for marker in (
            'id="tracking-test-review"',
            'id="ball-session01-dialog"',
            'id="ball-session02-dialog"',
            'id="ball-session03-dialog"',
            'id="ball-session04-dialog"',
            'id="ball-session05-dialog"',
            'id="ball-session06-dialog"',
            'class="review-decision-list"',
            'class="review-number">47.51</span>',
            'class="review-unit">px</span>',
        ):
            self.assertIn(marker, self.html)
        self.assertNotIn("__TRACKING_TEST_REVIEW__", self.html)

        self.assertIn("Tennis AI Coach | דוח מחקר והנדסה מאוחד", modern)
        chapter_ids = [
            "goal",
            "readiness",
            "architecture",
            "physics",
            "results",
            "diagnostics",
            "executive",
            "youtube-training",
            "product-ux",
            "roadmap",
            "journey",
        ]
        positions = [modern.index(f'id="{cid}"') for cid in chapter_ids]
        self.assertEqual(positions, sorted(positions))
        for cid in chapter_ids:
            self.assertIn(f'href="#{cid}"', modern)
        self.assertIn('id="journey-log-details"', modern)

        lab_start = modern.index('id="lab-impulse"')
        lab_end = modern.index("</section>", lab_start)
        lab_block = modern[lab_start:lab_end]
        self.assertIn('id="concept-wall-impulse"', lab_block)
        self.assertIn("כדרור והכנה", lab_block)
        self.assertNotIn("<table", lab_block)

        res_start = modern.index('id="results"')
        res_end = modern.index('id="diagnostics"', res_start)
        res_block = modern[res_start:res_end]
        self.assertIn('<details class="accordion test-review-details" id="contact-tests-details">', res_block)
        self.assertIn('id="wall-session-results"', res_block)
        self.assertIn("פריימים 11, 262 ו־344", res_block)

        exec_start = modern.index('id="executive"')
        exec_end = modern.index('id="roadmap"', exec_start)
        exec_block = modern[exec_start:exec_end]
        self.assertNotIn("פייפליין נעול · אפליקציה חיה", exec_block)
        self.assertNotIn("Future Work", exec_block)

        self.assertIn("Blind Final Test", modern)
        self.assertNotIn("עיוור", modern)
        self.assertNotIn("מבחן הגמר", modern)
        self.assertNotIn('value="session07"', modern.lower())
        self.assertIn("StreamingSessionAnalyzer", modern)
        self.assertIn("tennis-analysis.mp4", modern)
        self.assertIn('id="videoModal"', modern)
        self.assertIn('id="videoModalPlayer"', modern)

    def test_train_ball_center_comparisons_match_frozen_evaluations(self) -> None:
        for session_id in ("session02", "session06"):
            evidence = json.loads(
                (ROOT / f"artifacts/runs/tracking/{session_id}/recovery-v1/common_frame_comparison.json")
                .read_text(encoding="utf-8")
            )
            eval_data = self.data["tracking_test_review"][f"{session_id}_evaluation"]
            for row, stratum in zip(eval_data["comparisons"], ("uniform", "raw_not_associated"), strict=True):
                base = evidence["baseline"]["strata"][stratum]
                rec = evidence["recovery"]["strata"][stratum]
                self.assertEqual(row["frames"], base["paired_raw"]["count"])
                self.assertEqual(row["raw"], f'{base["paired_raw"]["mean_error_px"]:.2f}px')
                self.assertEqual(row["baseline"], f'{base["paired_kalman"]["mean_error_px"]:.2f}px')
                self.assertEqual(row["recovery"], f'{rec["paired_kalman"]["mean_error_px"]:.2f}px')

    def test_fresh_sample_row_matches_frozen_evaluation(self) -> None:
        evidence = json.loads(
            (REPORT / "stages/10-kalman-baseline/fresh_sample.json").read_text(encoding="utf-8")
        )
        row = self.data["tracking_test_review"]["comparisons"][-1]
        self.assertEqual(row["frames"], evidence["common_visible_frames"])
        for column, key in (
            ("raw", "raw_mean_error_px"), ("baseline", "baseline_mean_error_px"),
            ("recovery", "recovery_mean_error_px"),
        ):
            self.assertEqual(row[column], f'{evidence[key]:.2f}px')

    def test_metrics_methodology_contains_four_required_topics(self) -> None:
        titles = {card["title"] for card in self.data["metrics_methodology"]["cards"]}
        self.assertEqual(
            titles,
            {
                "מתודולוגיית חישוב מהירות הכדור",
                "סיווג Forehand לעומת Backhand",
                "ששת מדדי מנח הגוף",
                "ציון אמינות משוקלל",
            },
        )

    def test_report_has_no_em_or_en_dash(self) -> None:
        self.assertNotIn("—", self.html)
        self.assertNotIn("–", self.html)

    def test_no_filled_progress_track_visuals(self) -> None:
        self.assertNotIn("bar-track", self.html)

    def test_modern_shell_is_accessible_and_interactive(self) -> None:
        self.assertIn("color-scheme: dark", self.html)
        self.assertIn('class="scroll-progress"', self.html)
        self.assertIn('class="formula-copy"', self.html)
        self.assertIn("IntersectionObserver", self.html)
        self.assertIn("prefers-reduced-motion", self.html)
        self.assertIn("@media print", self.html)

    def test_measured_scoreboard_renders_four_cards_and_matches_artifacts(self) -> None:
        scoreboard = self.data["measured_scoreboard"]
        self.assertEqual([card["id"] for card in scoreboard["cards"]], ["contact", "wall", "pairing", "detector"])

        def sum_raw(pattern: str, tol: str, eval_key: str = "evaluation") -> tuple[int, int, int]:
            tp = fp = fn = 0
            for sid in (f"session0{i}" for i in range(1, 7)):
                ev = json.loads((ROOT / pattern.format(sid=sid)).read_text(encoding="utf-8"))["raw"][eval_key][tol]
                tp += ev["tp"]
                fp += ev["fp"]
                fn += ev["fn"]
            return tp, fp, fn

        c_tp3, c_fp3, c_fn3 = sum_raw("artifacts/runs/events/{sid}/contact-nms-v1/results.json", "3")
        c_tp5, c_fp5, c_fn5 = sum_raw("artifacts/runs/events/{sid}/contact-nms-v1/results.json", "5")
        w_tp3, w_fp3, w_fn3 = sum_raw("artifacts/runs/events/{sid}/wall-impulse-v1/results.json", "3")
        p_tp3, _p_fp3, p_fn3 = sum_raw("artifacts/runs/analytics/{sid}/pairing-nms-v1/results.json", "3")
        p_tp5, p_fp5, p_fn5 = sum_raw("artifacts/runs/analytics/{sid}/pairing-nms-v1/results.json", "5")

        c_r3 = f"{c_tp3 / (c_tp3 + c_fn3):.1%}"
        c_r5 = f"{c_tp5 / (c_tp5 + c_fn5):.1%}"
        w_r3 = f"{w_tp3 / (w_tp3 + w_fn3):.1%}"
        w_p3 = f"{w_tp3 / (w_tp3 + w_fp3):.1%}"
        p_r5 = f"{p_tp5 / (p_tp5 + p_fn5):.1%}"

        self.assertIn(c_r3, scoreboard["cards"][0]["hero_value"])
        self.assertIn(c_r5, scoreboard["cards"][0]["hero_value"])
        self.assertIn(w_r3, scoreboard["cards"][1]["hero_value"])
        self.assertEqual(w_fp3, 0)
        self.assertIn("100%", scoreboard["cards"][1]["hero_value"])
        self.assertEqual(w_p3, "100.0%")
        self.assertIn(p_r5, scoreboard["cards"][2]["hero_value"])
        self.assertIn(f"{p_tp3}/{p_tp3 + p_fn3}", scoreboard["cards"][2]["rows"][0]["value"])
        self.assertIn(f"{c_fp3} FP", scoreboard["cards"][0]["rows"][0]["value"])
        self.assertIn(f"{c_fp5} FP", scoreboard["cards"][0]["rows"][1]["value"])
        self.assertIn(f"{p_fp5} FP", scoreboard["cards"][2]["rows"][1]["value"])

        self.assertIn('id="measured-results-summary"', self.html)
        self.assertNotIn("__MEASURED_RESULTS_SUMMARY__", self.html)
        section_start = self.html.index('id="measured-results-summary"')
        section_end = self.html.index("</section>", section_start)
        self.assertEqual(self.html[section_start:section_end].count('class="score-rect '), 4)
        self.assertLess(
            self.html.index('id="metrics-methodology"'),
            self.html.index('id="measured-results-summary"'),
        )

        modern = (REPORT / "index_new.html").read_text(encoding="utf-8")
        for token in (c_r5, w_r3, "100%", p_r5, "0 FP", "41/65"):
            self.assertIn(token, modern)

    def test_frame_evidence_gallery_has_real_images_and_diagnostics(self) -> None:
        gallery = self.data["frame_evidence_gallery"]
        self.assertEqual([card["frame"] for card in gallery["cards"]], [111, 240, 252, 262])
        for card in gallery["cards"]:
            img_path = REPORT / card["image"]
            self.assertTrue(img_path.exists(), f"Missing evidence image: {img_path}")
        self.assertIn('id="frame-evidence-gallery"', self.html)
        self.assertIn('id="frame-failure-diagnostics"', self.html)
        self.assertNotIn("__FRAME_EVIDENCE_GALLERY__", self.html)
        self.assertEqual(self.html.count('class="frame-evidence-card"'), 4)

        modern = (REPORT / "index_new.html").read_text(encoding="utf-8")
        self.assertIn('id="diagnostics"', modern)
        for card in gallery["cards"]:
            self.assertIn(card["image"], modern)


if __name__ == "__main__":
    unittest.main()
