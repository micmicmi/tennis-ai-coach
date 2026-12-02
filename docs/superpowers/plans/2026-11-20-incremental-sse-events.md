# Incremental Real-Time Shot Events via SSE Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Compute and publish shot detections (`added`, `updated`, `removed`) and live summary counts incrementally over SSE while a video is being scanned, using a single-pass streaming engine that preserves 100% parity with the locked research pipeline.

**Architecture:** Extract a pure, file- and HTTP-independent `StreamingSessionAnalyzer` (`src/tennis_ai_coach/streaming.py`) that ingests `FrameDetections` + optional `PoseFrame` frame-by-frame, evaluates the active rolling window with the locked functions (`detect_contacts`, `detect_wall_impulses`, `pair_contacts_and_impacts`), and commits finalized history at exact quiet-gap boundaries (or an optional `max_window_frames` cap for future Live Camera). Wire `analyze_video` (`pipeline.py`) to run inline `MediaPipePoseEstimator` during a single detection pass, broadcast `JobProgress` deltas via multi-subscriber pub/sub in `AnalysisWorker` (`worker.py` + `app.py`), and display a single live Hebrew status line under the Step 4 progress bar in the Wizard (`/`).

**Tech Stack:** Python 3.11+, Pydantic v2, FastAPI, Server-Sent Events (`StreamingResponse` / `EventSource`), OpenCV, MediaPipe, vanilla HTML/CSS/JS, `pytest`, `ruff`, Node.js.

**Spec:** `docs/superpowers/specs/2026-11-19-incremental-sse-events-design.md`

## Global Constraints

- Preserve **100% deterministic parity** on finite videos with the locked research pipeline (`ADR-027` Contact NMS, `ADR-028` Wall Impulse + Pairing + Pose + handedness); do not modify thresholds or rules in `contact.py`, `wall_impact.py`, `pairing.py`, or `coaching/rules.py`.
- `StreamingSessionAnalyzer` must have zero FastAPI, filesystem, or OpenCV dependencies.
- Preserve existing `analyze_video` positional parameters and `progress_callback(stage, current, total, message)` signature; new parameters are keyword-only/optional.
- Keep `JobProgress` additions (`revision`, `live_summary`, `live_events`) optional with `None` defaults so `/classic` and existing consumers remain 100% backward-compatible.
- Persist compact `live_summary` and `revision` in `session.json` (`live_events=None` on disk) while streaming full `live_events` deltas to SSE subscribers.
- Step 4 Wizard UI follows Option C: single minimal `#live-shot-status` line beneath `#progress` inside `#progress-wrap`; `/classic` UI remains unchanged.

## Review Focus

- **Raw ball observation parity with `BallTracker`:** `_build_raw_tracks` uses `TrackerConfig(recovery_enabled=False)` (`minimum_confidence=0.5`, bounds `0 <= x < frame_width` and `0 <= y < frame_height` when dimensions are present), whereas `ContactConfig` / `WallImpulseConfig` may use a custom `minimum_confidence`; `StreamingSessionAnalyzer.ingest` must use the `TrackerConfig().minimum_confidence` (`0.5`) rule for raw ball extraction so it never diverges from `_build_raw_tracks`.
- **Wall-impact left/right context across commit boundaries:** Filtering evaluated events to `frame_index >= self._committed_until` while keeping `overlap = max(wall_lookahead, contact_config.neighbor_gap_frames)` prior frames as read-only context ensures local box medians and `nms_window_frames` comparisons at `commit_before` match batch execution.
- **Monotonic stage/progress ordering on zero-player fallback:** Running the zero-player sparse pose pass and final `poll_updates()` inside the `"analysis"` stage *before* notifying `progress_callback("events", 0, 1, ...)` prevents `"analysis"` SSE events from arriving after `"events"` / `"results_ready"`.
- **SSE reconnect & multi-tab isolation:** Disconnecting one tab must only remove that connection's queue in `finally`, and reconnecting must immediately receive the latest `live_summary` from `store.get(session_id).progress`.
- **Empty / zero-stroke videos:** A video with `0` detected shots must emit `"סורק את הסרטון… טרם זוהו חבטות"` during scanning once `analyzed_frames > 0` and finalize cleanly with `shots == []`.

---

### Task 1: `StreamingSessionAnalyzer` Core Engine

**Files:**
- Create: `src/tennis_ai_coach/streaming.py`
- Test: `tests/unit/test_streaming_analyzer.py`

**Interfaces:**
- Consumes:
  - `tennis_ai_coach.calibration.WallHomography`, `validate_player_wall_distance`
  - `tennis_ai_coach.detection.FrameDetections`
  - `tennis_ai_coach.pose.MIN_VISIBILITY`, `PoseFrame`, `pose_metrics`
  - `tennis_ai_coach.tracking.kalman.TrackerConfig`
  - `tennis_ai_coach.events.contact.ContactConfig`, `detect_contacts`
  - `tennis_ai_coach.events.wall_impact.WallImpulseConfig`, `detect_wall_impulses`
  - `tennis_ai_coach.analytics.pairing.PairingConfig`, `classify_stroke`, `flight_window_frames`, `heuristic_quality_score`, `pair_contacts_and_impacts`
  - `tennis_ai_coach.coaching.rules.summarize_coaching_context`, `technique_flags`
- Produces:
  - `StreamingSessionAnalyzer(wall, fps, wall_distance_m, handedness, contact_config=None, wall_config=None, pairing_config=None, max_window_frames=None)`
  - `.ingest(frame_detections: FrameDetections, pose_frame: PoseFrame | None = None) -> None`
  - `.attach_pose(frame_index: int, pose_frame: PoseFrame) -> None`
  - `.poll_updates() -> dict[str, Any]` returning `{"revision": int, "analyzed_frames": int, "live_summary": dict, "live_events": list[dict], "changed": bool}`
  - `.finalize(*, video_sha256: str | None = None) -> dict[str, Any]` returning `{"summary": dict, "shots": list[dict], "debug": dict}`

- [ ] **Step 1: Write failing unit tests for `StreamingSessionAnalyzer` (`tests/unit/test_streaming_analyzer.py`)**

Include four focused test functions covering:
1. `test_streaming_analyzer_matches_batch_pipeline_parity`: feed a 75-frame synthetic multi-shot sequence (two shots separated by a quiet gap so quiet-gap commit triggers) frame-by-frame into `StreamingSessionAnalyzer` and assert `finalize(video_sha256="abc")` equals the batch `detect_contacts` + `detect_wall_impulses` + `pair_contacts_and_impacts` output (`shots`, `summary`, `debug`).
2. `test_streaming_analyzer_emits_incremental_added_updated_removed`:
   - Ingest up to frame 8 (contact at frame 4, no wall yet) -> `poll_updates()` returns `changed=True`, `live_events` has `action == "added"`, `contact_frame == 4`, `wall_impact_frame is None`.
   - Ingest frames 9..20 (wall impact at frame 14) -> `poll_updates()` returns `live_events` with `action == "updated"`, `contact_frame == 4`, `wall_impact_frame == 14`, `ball_speed_kmh is not None`.
   - In a second small sequence where frame 5 has a weak contact (`distance_px=90`) and frame 7 has a stronger contact (`distance_px=10` within `grouping_frames=25`), polling at frame 6 emits `"added"` for `5`, and polling at frame 10 emits `"removed"` for `5` and `"added"` for `7`.
3. `test_streaming_analyzer_bounded_hard_cap_over_500_frames`: construct with `max_window_frames=60`, ingest 500 frames containing periodic shots without quiet gaps, verify `len(analyzer._window_frames) <= 60 + analyzer._overlap` throughout, and verify `finalize()` retains all shots.
4. `test_streaming_analyzer_validation_and_empty_stream`: assert `ValueError` on non-contiguous `frame_index`, invalid `fps <= 0`, invalid `handedness`, invalid `max_window_frames < 1`, and verify 0-shot stream emits `total_strokes == 0` on first `poll_updates()` and empty `shots` on `finalize()`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/unit/test_streaming_analyzer.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'tennis_ai_coach.streaming'`.

- [ ] **Step 3: Implement `StreamingSessionAnalyzer` in `src/tennis_ai_coach/streaming.py`**

Key implementation details per spec Section 3:
- Validate `fps` (`math.isfinite(fps) and fps > 0`), `wall_distance_m` (`validate_player_wall_distance`), `handedness in {"right", "left"}`, and `max_window_frames` (`None` or `type(v) is int and v >= 1`).
- Compute `self._lower_flight, self._upper_flight = flight_window_frames(self.fps, self.pairing_config)`, `self._wall_lookahead = max(self.wall_config.window_frames + 1, self.wall_config.box_window_frames) + self.wall_config.nms_window_frames`, and `self._overlap = max(self._wall_lookahead, self.contact_config.neighbor_gap_frames)`.
- In `ingest`: enforce `frame_detections.frame_index == self._next_frame_index`, extract raw ball observation using `TrackerConfig(recovery_enabled=False).minimum_confidence` (`0.5`) and frame bounds check, store `pose_frame` if `pose_frame is not None and pose_frame.landmarks`, mark `self._dirty = True`.
- Re-index active window `[window_start .. latest_frame]` to `0..W-1` via shallow `FrameDetections(frame_index=i, frame_width=..., frame_height=..., detections=...)` and track dict copies; shift output frame indices (`frame_index`, `before_frame`, `after_frame`, `group_start`, `group_end`) back by `+ window_start`.
- Filter out contacts suppressed by `self._committed_contact_frames` (only populated in hard-cap mode) and walls in `self._consumed_wall_frames`.
- Implement `_find_quiet_gap_boundary(...)` checking the 3 exact decoupling conditions from spec Section 3.3, and `_commit_before(commit_before, ...)` freezing records `< commit_before` into `self._committed_*` and trimming buffers `< commit_before - self._overlap`.
- In `poll_updates()`: evaluate window, attempt commit, combine committed + active shots sorted by `contact_frame` with sequential `stroke_id = 1..N`, diff against `self._published_shots` for `added`/`updated`/`removed`, build `live_summary`, increment `self._revision` when `live_events` is non-empty or summary changed (or on the first poll with `analyzed_frames > 0`), and return the update dict.
- In `finalize(*, video_sha256=None)`: evaluate active window, merge committed + active records, and return `{"summary": ..., "shots": ..., "debug": ...}` matching `pipeline.py` schema exactly.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/unit/test_streaming_analyzer.py -v`
Expected: PASS (all 4 tests green).

- [ ] **Step 5: Commit Task 1**

```bash
git add src/tennis_ai_coach/streaming.py tests/unit/test_streaming_analyzer.py
git commit -m "feat: add StreamingSessionAnalyzer rolling-window event engine"
```

---

### Task 2: Single-Pass Pipeline Integration (`src/tennis_ai_coach/pipeline.py`)

**Files:**
- Modify: `src/tennis_ai_coach/pipeline.py`
- Test: `tests/unit/test_app_pipeline.py`

**Interfaces:**
- Consumes: `StreamingSessionAnalyzer` from `tennis_ai_coach.streaming`
- Produces:
  - `EventCallback = Callable[[dict[str, Any]], None]`
  - `analyze_video(..., *, progress_callback=None, cancellation_check=None, performance_metrics=None, event_callback: EventCallback | None = None, event_poll_interval: int = 16) -> dict[str, Any]`

- [ ] **Step 1: Add failing tests to `tests/unit/test_app_pipeline.py`**

Add tests verifying:
1. `test_analyze_video_emits_live_events_during_analysis_single_pass`: using the synthetic video & `FakeDetector` + `FakePose` (counting `VideoReader` opens or `pose.predict` calls), assert `event_callback` is invoked **during** `"analysis"` (before `"events"` and `"rendering"` appear in `stages`), that `live_summary["total_strokes"]` reaches `1` during `"analysis"`, and that final `res` matches expected output.
2. `test_analyze_video_reuse_detections_emits_live_events_and_zero_player_fallback`: run once to populate `detection_cache`, run again with `reuse_detections=True` and assert `event_callback` still emits during `"analysis"`; also test a detector returning zero `player` detections and verify the sparse pose fallback populates `pose_quality["source"] == "measured"` before `finalize()`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/unit/test_app_pipeline.py -v`
Expected: FAIL (`TypeError: analyze_video() got an unexpected keyword argument 'event_callback'`).

- [ ] **Step 3: Refactor `analyze_video` in `src/tennis_ai_coach/pipeline.py` to single-pass streaming**

Implementation notes per spec Section 4:
- Validate `event_poll_interval >= 1`.
- Probe video (`fps`, `width`, `height`, `frame_count`), validate `wall.validate_for_frame(width, height)` and `validate_player_wall_distance(wall_distance_m)`.
- Instantiate `StreamingSessionAnalyzer` with `ContactConfig(suppression=settings.contact_suppression, minimum_confidence=settings.detector_confidence)`, `WallImpulseConfig(minimum_confidence=settings.detector_confidence)`, `PairingConfig()`, `max_window_frames=None`.
- For `reuse_detections=False`: read frames in bounded batches up to `min(settings.detection_workers, 4) * 4` (max 16 frames), submit to `ThreadPoolExecutor` when `worker_count > 1`, consume in strictly ascending `idx` order, run `pose_estimator.predict` immediately when `det.has_class(settings.player_class)`, drop `frame_bgr` reference immediately, call `analyzer.ingest(det, pose)`, poll `analyzer.poll_updates()` every `event_poll_interval` frames (and at batch end) invoking `event_callback(update)` when `update["changed"]`, and notify `progress_callback("analysis", ...)`.
- For `reuse_detections=True`: stream cached frames via `VideoReader.sparse_frames` for player-detected indices, run inline pose, ingest, and poll `event_callback`.
- If `player_frames_seen == 0` and `len(frames) > 0`, run sparse pose pass over all frames, call `analyzer.attach_pose(idx, pose)`, and store in `poses`.
- Run a final `analyzer.poll_updates()` (invoking `event_callback` if `changed`) while still in `"analysis"` before calling `progress_callback("events", 0, 1, ...)`.
- Persist `detections.json` when `detection_cache and max_frames is None and not cache_used`, populate all `performance_metrics` keys (`detection_ms`, `pose_ms`, `analysis_ms`, `events_ms`, `render_ms`, `_analyzed_frames`, `_detection_cache_used`, `_pose_inferences`, `_pose_stride`, `_detection_workers`), call `analyzer.finalize(...)`, write `output_json`, notify `"events" (1, 1)`, and render `output_video` if requested.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/unit/test_app_pipeline.py -v`
Expected: PASS (all tests in `test_app_pipeline.py` green).

- [ ] **Step 5: Commit Task 2**

```bash
git add src/tennis_ai_coach/pipeline.py tests/unit/test_app_pipeline.py
git commit -m "feat: wire single-pass streaming analysis and live event callbacks in pipeline"
```

---

### Task 3: API Schemas, Multi-Subscriber Worker Pub/Sub & SSE Endpoint

**Files:**
- Modify: `src/tennis_ai_coach/api/schemas.py`
- Modify: `src/tennis_ai_coach/api/worker.py`
- Modify: `src/tennis_ai_coach/api/app.py`
- Test: `tests/unit/test_app_api.py`

**Interfaces:**
- Consumes: `analyze_video(..., event_callback=...)` from `tennis_ai_coach.pipeline`
- Produces:
  - `LiveSummary`, `LiveShotEvent`, extended `JobProgress` in `schemas.py`
  - `AnalysisWorker.subscribe(session_id) -> queue.Queue[JobProgress]` and `AnalysisWorker.unsubscribe(session_id, subscriber)` in `worker.py`
  - `GET /sessions/{session_id}/events` SSE stream emitting `JobProgress` JSON with optional `revision`, `live_summary`, `live_events`

- [ ] **Step 1: Add failing API and pub/sub tests to `tests/unit/test_app_api.py`**

Add tests covering:
1. `test_sse_streams_live_summary_and_events_and_cleans_up_subscribers`: monkeypatch `analyze_video` to invoke `event_callback` with `added` and `updated` shot events during `"analysis"` while a gate holds completion, subscribe two concurrent `worker.subscribe(session_id)` queues (and read `/sessions/{id}/events` via `TestClient`), verify both subscribers receive `live_summary` and `live_events`, verify `store.get(session_id).progress.live_summary` is populated while `store.get(session_id).progress.live_events is None`, and verify `unsubscribe` removes queues cleanly.
2. `test_job_progress_backward_compatible_defaults`: verify `JobProgress` without `revision`/`live_summary`/`live_events` serializes/validates with `None` defaults.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/unit/test_app_api.py -v`
Expected: FAIL (`ImportError` for `LiveSummary`/`LiveShotEvent` or `AttributeError: 'AnalysisWorker' object has no attribute 'subscribe'`).

- [ ] **Step 3: Implement schemas, worker pub/sub, and SSE endpoint**

- In `src/tennis_ai_coach/api/schemas.py`: add `LiveSummary`, `LiveShotEvent`, and optional `revision`, `live_summary`, `live_events` fields on `JobProgress` per spec Section 5.1.
- In `src/tennis_ai_coach/api/worker.py`:
  - Replace single `self._events[session_id]` with `self._subscribers: dict[str, set[queue.Queue[JobProgress]]]` + `subscribe` / `unsubscribe` (keep `event_queue` calling `subscribe` for compatibility).
  - Track per-run `_latest_live_summary`, `_latest_revision`, `_latest_analysis_percent` protected by `self._lock`; reset them in `start()`.
  - In `_publish`: attach latest `live_summary` and `revision` to ongoing/terminal updates when not overridden; persist compact copy (`live_events=None`) to `self.store.set_progress(...)`; push full `JobProgress` to every subscriber queue in `self._subscribers.get(session_id, ())`.
  - Pass `event_callback=on_live_event` to `analyze_video(...)` publishing `stage="analysis"`, monotonic progress in `[5.0, 65.0]`, `revision`, `live_summary`, and `live_events`.
- In `src/tennis_ai_coach/api/app.py`: update `analysis_events` to call `subscriber = worker.subscribe(session_id)` and wrap the SSE generator in `try ... finally: worker.unsubscribe(session_id, subscriber)`, yielding current `store.get(session_id).progress` immediately on connect/reconnect.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/unit/test_app_api.py -v`
Expected: PASS (all tests in `test_app_api.py` green).

- [ ] **Step 5: Commit Task 3**

```bash
git add src/tennis_ai_coach/api/schemas.py src/tennis_ai_coach/api/worker.py src/tennis_ai_coach/api/app.py tests/unit/test_app_api.py
git commit -m "feat: add multi-subscriber SSE pub/sub and live_summary/live_events schemas"
```

---

### Task 4: Minimal Wizard UI Update (Option C) & Full Verification

**Files:**
- Modify: `web/app_modern.html`
- Modify: `web/app_wizard.css`
- Modify: `web/app_wizard.js`
- Test: `tests/unit/test_app_api.py` (Wizard DOM/script contract check)

**Interfaces:**
- Consumes: `update.live_summary` from `GET /sessions/{session_id}/events` (`JobProgress`)
- Produces: `#live-shot-status` element in Step 4 and `formatLiveShotStatus(summary)` / `renderLiveShotStatus(summary)` in `web/app_wizard.js`

- [ ] **Step 1: Add failing UI contract test in `tests/unit/test_app_api.py`**

Add `test_wizard_html_and_js_expose_live_shot_status_line` checking that `GET /` contains `id="live-shot-status"` inside `#progress-wrap` and `GET /app_wizard.js` contains `formatLiveShotStatus` and the exact Hebrew status phrases (`"טרם זוהו חבטות"`, `"זוהתה עד כה חבטה אחת"`, `"זוהו עד כה "`).

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/unit/test_app_api.py::test_wizard_html_and_js_expose_live_shot_status_line -v`
Expected: FAIL (`AssertionError`).

- [ ] **Step 3: Update `web/app_modern.html`, `web/app_wizard.css`, and `web/app_wizard.js`**

- `web/app_modern.html`: add `<p id="live-shot-status" class="live-shot-status muted" role="status" aria-live="polite" hidden></p>` inside `#progress-wrap` below `<progress id="progress" ...>`, and bump `/app_wizard.js?v=20261120`.
- `web/app_wizard.css`: add `.live-shot-status { margin-top: 8px; font-size: 13px; text-align: center; min-height: 20px; }`.
- `web/app_wizard.js`:
  - Add `liveSummary: null` to `state`.
  - Implement `formatLiveShotStatus(summary)` and `renderLiveShotStatus(summary)` with the exact Hebrew strings from spec Section 6.
  - Reset `state.liveSummary = null` and hide/clear `#live-shot-status` in `clearResults()` and `startAnalysis()`.
  - In `handleProgress(update)`: update `state.liveSummary` and call `renderLiveShotStatus(update.live_summary)` whenever `update.live_summary` is present.
  - In `restore()`: if `state.jobBusy && session.progress?.live_summary`, call `renderLiveShotStatus(session.progress.live_summary)`.

- [ ] **Step 4: Run full verification suite**

Run:
```bash
python -m pytest
ruff check src tests scripts
node tests/coach_insights_checks.cjs
```
Expected: All unit/integration tests PASS, `ruff check` exits `0` with no errors, and `node tests/coach_insights_checks.cjs` exits `0`.

- [ ] **Step 5: Commit Task 4**

```bash
git add web/app_modern.html web/app_wizard.css web/app_wizard.js tests/unit/test_app_api.py
git commit -m "feat: show live incremental shot count status in Wizard step 4"
```
