# Design Specification: Incremental Real-Time Shot Event Publishing via SSE

**Date:** 2026-11-19
**Status:** Draft for Review
**Scope:** Sub-project 1 of 4 — Incremental SSE Shot Events During Video Scanning

---

## 1. Overview & Roadmap Context

This specification defines **Sub-project 1** of a four-part product roadmap for the Tennis AI Coach web application:

1. **Incremental real-time shot event publishing via SSE during scanning** *(this specification)*.
2. **Chunked / streaming video upload + analysis** *(future — feeds decoded chunk frames into the streaming analyzer defined here)*.
3. **Full-video Wizard validation and detection accuracy/coverage improvements** *(future)*.
4. **Live Camera mode** *(future — feeds live camera frames into the streaming analyzer with a bounded rolling window)*.

### Core Objectives

- Compute and emit shot detections (`added`, `updated`, `removed`) and live summary counts incrementally over Server-Sent Events (`/sessions/{session_id}/events`) **while** the video is being scanned, instead of computing events only after all frames are scanned.
- Introduce a standalone, frame-by-frame streaming analysis engine (`StreamingSessionAnalyzer`) that decouples event inference from file I/O and HTTP transport, establishing the shared core for chunked uploads and Live Camera.
- Run `MediaPipePoseEstimator` in a single video scan pass alongside object detection rather than performing a second pass over the video file.
- Guarantee **100% deterministic parity** on finite videos with the locked research pipeline (`ADR-027` Contact NMS, `ADR-028` Wall Impulse + Pairing + Pose + handedness).
- Keep the Step 4 UI in the Wizard (`/`) clean and minimal per product choice (Option C: a single live status line beneath the progress bar) while preserving full backward compatibility for `/classic` and existing API consumers.

### Non-Goals

- No chunked upload endpoints or client chunking (Sub-project 2).
- No Live Camera capture UI or WebRTC/WebSocket transport (Sub-project 4).
- No modifications to locked research thresholds, heuristics, or configurations (`ContactConfig`, `WallImpulseConfig`, `PairingConfig`, `AppSettings` defaults).
- No visual redesign of `/classic` or Step 5 results panels.

---

## 2. Architecture & Component Boundaries

```
VideoReader / Frame Source (File now; Chunks & Live Camera later)
   │
   ▼  (batches up to 16 frames, strictly ascending frame_index)
Detection (RoboflowCloudDetector / Cache) + Inline Pose (MediaPipePoseEstimator)
   │
   ▼  ingest(frame_detections, pose_frame)
StreamingSessionAnalyzer (src/tennis_ai_coach/streaming.py)
   ├── Active Rolling Window -> detect_contacts() + detect_wall_impulses() + pair_contacts_and_impacts()
   ├── Exact Quiet-Gap Commit (or optional max_window_frames hard cap)
   └── poll_updates() -> {revision, analyzed_frames, live_summary, live_events, changed}
   │
   ▼  event_callback(update)
AnalysisWorker (src/tennis_ai_coach/api/worker.py)
   ├── Multi-subscriber pub/sub fan-out
   └── Persists compact live_summary + revision in SessionStore
   │
   ▼  GET /sessions/{id}/events (SSE)
Wizard UI (web/app_modern.html, web/app_wizard.js) & /classic (unchanged)
```

---

## 3. Streaming Event Engine (`src/tennis_ai_coach/streaming.py`)

`StreamingSessionAnalyzer` is a pure Python component with no FastAPI, filesystem, or OpenCV dependencies.

### 3.1 Configuration & Construction

```python
class StreamingSessionAnalyzer:
    def __init__(
        self,
        *,
        wall: WallHomography,
        fps: float,
        wall_distance_m: float,
        handedness: Literal["right", "left"],
        contact_config: ContactConfig | None = None,
        wall_config: WallImpulseConfig | None = None,
        pairing_config: PairingConfig | None = None,
        max_window_frames: int | None = None,
    ) -> None: ...
```

Validation enforced at construction:
- `fps` must be finite and `> 0`.
- `wall_distance_m` is validated via `validate_player_wall_distance(wall_distance_m)`.
- `handedness` must be `"right"` or `"left"`.
- `contact_config` defaults to `ContactConfig()` (with `suppression="nms"` per `ADR-027`); `wall_config` defaults to `WallImpulseConfig()`; `pairing_config` defaults to `PairingConfig()`.
- `max_window_frames`, when provided, must be an integer `>= 1` (recommended for unbounded Live Camera streams; `None` for finite video analysis where only exact decoupling commits occur).

### 3.2 Ingestion & Pose Attachment

- **`ingest(frame_detections: FrameDetections, pose_frame: PoseFrame | None = None) -> None`**
  - Enforces strictly contiguous zero-based frame ordering: raises `ValueError` if `frame_detections.frame_index != self._next_frame_index`.
  - Extracts the frame's raw ball track entry using the **exact** observation rule used by `_build_raw_tracks` / `BallTracker(TrackerConfig(recovery_enabled=False))`:
    - Filter `frame_detections.detections` to `label == "tennis_ball"` with `confidence >= 0.5` (`TrackerConfig().minimum_confidence`) and center `(x, y)` inside `[0, frame_width) x [0, frame_height)` when frame dimensions are non-None.
    - Select `max(candidates, key=lambda d: d.confidence, default=None)`.
    - Record `{"frame_index": frame_index, "x": raw.x if raw else None, "y": raw.y if raw else None, "observed": raw is not None, "confidence": raw.confidence if raw else None, "segment_id": 0}`.
  - Appends `frame_detections` and the track record to the active rolling window.
  - Stores `pose_frame` (when non-None and containing landmarks) keyed by `frame_index`, and updates `self._ball_x_map[frame_index]` whenever `observed` is True.

- **`attach_pose(frame_index: int, pose_frame: PoseFrame) -> None`**
  - Validates `0 <= frame_index < self._next_frame_index`.
  - Stores or updates `pose_frame` for that frame if `pose_frame.landmarks` is non-empty.
  - Exists explicitly to support the single-pass zero-player-detection fallback before `finalize()`, as well as delayed pose enrichment.

### 3.3 Rolling-Window Evaluation & Re-Indexing

`detect_contacts` and `detect_wall_impulses` require contiguous, zero-based `frame_index` inputs (`frame.frame_index == index`). To reuse those exact locked functions on a sliding window starting at global frame `window_start`:

1. Create shallow frame views re-indexed to `local_idx = global_idx - window_start` (`0 .. W - 1`) for both `FrameDetections` and raw track dicts.
2. Call `detect_contacts(local_frames, local_tracks, self.contact_config)` and `detect_wall_impulses(local_frames, local_tracks, self.wall, self.wall_config)`.
3. Shift all emitted frame indices (`frame_index`, `before_frame`, `after_frame`, `group_start`, `group_end`) back to global coordinates by adding `+ window_start`.
4. Filter window outputs to frames `>= self._committed_until` (using the prefix `[window_start, self._committed_until - 1]` strictly as read-only left context so boundary points retain identical neighbor offsets, local box-size medians, and NMS comparisons).

#### Left-Context Overlap & Exact Quiet-Gap Commit Invariant

Define:
- `lower_flight, upper_flight = flight_window_frames(self.fps, self.pairing_config)`
- `wall_lookahead = max(self.wall_config.window_frames + 1, self.wall_config.box_window_frames) + self.wall_config.nms_window_frames`
- `overlap = max(wall_lookahead, self.contact_config.neighbor_gap_frames)`

Let `latest_frame = self._next_frame_index - 1`. A candidate boundary `commit_before` (`self._committed_until < commit_before <= latest_frame - overlap`) is an **exact quiet-gap decoupling point** if and only if all three conditions hold:

1. **Causal completeness for all events `< commit_before`:** Because `commit_before <= latest_frame - overlap`, every frame `< commit_before` already has its complete right-side neighbor lookahead for both `detect_contacts` (`neighbor_gap_frames`) and `detect_wall_impulses` (`wall_lookahead`).
2. **Disjoint contact windows across `commit_before`:**
   - Zero racket+ball samples exist in `[commit_before - contact_config.neighbor_gap_frames, commit_before + contact_config.neighbor_gap_frames]`, preventing any sample triple from spanning `commit_before`.
   - Zero contact candidates exist in `[commit_before - contact_config.grouping_frames, commit_before]`, guaranteeing every contact candidate `< commit_before` is separated by strictly more than `grouping_frames` from any candidate `>= commit_before` (decoupling both `"nms"` and `"legacy"` suppression identically).
3. **Closed pairing horizon across `commit_before`:** Every contact event `< commit_before` has either already paired with a wall impact `< commit_before`, or satisfies `contact_frame + upper_flight < commit_before`, guaranteeing no future wall impact `>= commit_before` can ever pair with an earlier contact.

When one or more valid decoupling points exist, the engine commits up to the **latest** valid `commit_before`:
- All shots, unpaired contacts, unpaired walls, floor rejections, floor-blocked attempts, contact candidate counts, and debug frame lists strictly `< commit_before` are frozen into `self._committed_*` state.
- Buffer elements strictly `< commit_before - overlap` (frames, raw tracks, and old `pose_frame` / `ball_x` entries no longer needed for window evaluation) are discarded.
- `self._committed_until` advances to `commit_before`.

#### Bounded Hard-Cap Mode (`max_window_frames is not None`)

For unbounded Live Camera sessions where a continuous rally might exceed `max_window_frames` without a quiet gap:
- The engine first attempts the exact quiet-gap commit above.
- Only if the active window length still exceeds `max_window_frames`, it force-commits up to `commit_before = max(self._committed_until + 1, latest_frame - upper_flight - wall_lookahead)`:
  - Any contact peak committed `< commit_before` within `contact_config.grouping_frames` is recorded so NMS does not emit a duplicate peak on the right side of the cut.
  - Any wall impact `>= commit_before` consumed by a committed pair is recorded in `self._consumed_wall_frames` so future evaluations exclude it from re-pairing.
  - Buffers `< commit_before - overlap` are discarded, keeping active memory strictly bounded to `O(max_window_frames)`.
- When `max_window_frames is None` (file analysis default), force-commit is never used, ensuring exact mathematical equivalence to full-video batch execution.

### 3.4 Shot Construction & Incremental Diffing (`poll_updates`)

- **`poll_updates() -> dict[str, Any]`**
  1. If no new frames have been ingested since the last evaluation and no poses were newly attached, return `{"revision": self._revision, "analyzed_frames": self._next_frame_index, "live_summary": self._last_summary, "live_events": [], "changed": False}`.
  2. Evaluate the active window (`window_frames`, `window_tracks`) via `detect_contacts` and `detect_wall_impulses`, keeping events with `frame_index >= self._committed_until`.
  3. Run `pair_contacts_and_impacts` on window contacts, window walls (excluding any `self._consumed_wall_frames`), and window floor events, using the exact same `fps`, `wall`, `wall_distance_m`, and `pairing_config`.
  4. Build window shot dicts using `classify_stroke`, `pose_metrics`, `heuristic_quality_score`, `technique_flags`, and `wall_impact_status` (`"paired"`, `"outside_calibrated_wall"`, `"not_detected"`) identically to `pipeline.py`.
  5. Attempt quiet-gap commit (and hard-cap commit if configured and triggered), merging newly committed shots into `self._committed_shots` and removing them from active window shots.
  6. Combine committed shots + active window shots, sorted by `contact_frame` and numbered sequentially `stroke_id = 1..N`.
  7. Diff current shots against `self._published_shots` (keyed by `contact_frame`):
     - New `contact_frame`: emit `{"action": "added", "contact_frame": cf, "shot": shot}`.
     - Existing `contact_frame` whose serialized shot payload changed (for example, `wall_impact_frame`, `ball_speed_kmh`, `wall_impact_status`, `quality_score`, `stroke_id`, or `stroke_type` updated when its wall bounce arrived): emit `{"action": "updated", "contact_frame": cf, "shot": shot}`.
     - Previously emitted `contact_frame` absent from current shots (for example, a tentative contact near the scanning edge superseded by a higher-scoring NMS neighbor within `grouping_frames`): emit `{"action": "removed", "contact_frame": cf, "shot": None}`.
  8. Build `live_summary`:
     ```python
     {
         "analyzed_frames": self._next_frame_index,
         "total_strokes": len(all_shots),
         "paired_wall_impacts": total_paired_count,
         "forehands": sum(s["stroke_type"] == "forehand" for s in all_shots),
         "backhands": sum(s["stroke_type"] == "backhand" for s in all_shots),
         "peak_ball_speed_kmh": max(speeds) if speeds else None,
     }
     ```
  9. If `live_events` is non-empty or `live_summary` changed (excluding `analyzed_frames`-only bumps when zero events changed—except on the very first poll so clients see scanning started), increment `self._revision += 1` and mark `changed = True`.
  10. Return `{"revision": self._revision, "analyzed_frames": self._next_frame_index, "live_summary": live_summary, "live_events": live_events, "changed": changed}`.

### 3.5 Finalization (`finalize`)

- **`finalize(*, video_sha256: str | None = None) -> dict[str, Any]`**
  - Evaluates the active window with full pose availability (including any `attach_pose` additions) and merges committed + active records sorted by `frame_index`.
  - Produces the exact `{"summary": ..., "shots": ..., "debug": ...}` schema currently returned by `analyze_video`, including `coaching_context`, `accepted_contact_frames`, `wall_impact_frames`, `floor_rejected_frames`, `unpaired_walls`, `floor_blocked_attempts`, and `contact_candidates`.

---

## 4. Single-Pass Pipeline Integration (`src/tennis_ai_coach/pipeline.py`)

`analyze_video` retains its positional signature and backward compatibility, adding optional keyword parameters:
- `event_callback: EventCallback | None = None` (`Callable[[dict[str, Any]], None]`)
- `event_poll_interval: int = 16` (must be `>= 1`)

### Execution Flow

1. **Video Probe & Analyzer Initialization:**
   - Open `VideoReader` briefly to read `fps`, `width`, `height`, `frame_count`, then validate `wall.validate_for_frame(width, height)` and `validate_player_wall_distance(wall_distance_m)`.
   - Construct `StreamingSessionAnalyzer` with `ContactConfig(suppression=settings.contact_suppression, minimum_confidence=settings.detector_confidence)`, `WallImpulseConfig(minimum_confidence=settings.detector_confidence)`, and `PairingConfig()`. (Note: `max_window_frames=None` so file analysis uses exact decoupling commits only.)

2. **Single-Pass Detection + Inline Pose:**
   - **Live Detection (`reuse_detections=False`):**
     - `worker_count = min(settings.detection_workers, 4)` if `detector` provides `.clone()`, else `1`.
     - Read frames in bounded batches of up to `worker_count * 4` (max 16 frames held in memory).
     - When `worker_count > 1`, submit the batch frames round-robin to cloned detector clients in a `ThreadPoolExecutor`.
     - Consume batch futures in **strictly ascending `frame_index` order**:
       1. Check cancellation (`_check_cancelled`).
       2. Await `det = fut.result()` (or call `detector.predict(frame_bgr, idx)` directly when `worker_count == 1`).
       3. If `det.has_class(settings.player_class)`, immediately run `pose = pose_estimator.predict(frame_bgr, frame_index=idx, fps=fps)` inline while `frame_bgr` is in memory; record non-empty poses in `poses[idx]`.
       4. Drop the reference to `frame_bgr` so memory stays bounded to at most one batch.
       5. Call `analyzer.ingest(det, pose)`.
       6. Every `event_poll_interval` frames (and at the end of each batch when new frames arrived), call `update = analyzer.poll_updates()`; invoke `event_callback(update)` when `update["changed"]` is True or on the initial non-empty poll.
       7. Notify `progress_callback("analysis", idx + 1, total_target, f"Detecting frame {idx + 1}")` every 10 frames (and at frame 0 / final frame).
   - **Cached Detection (`reuse_detections=True`):**
     - Load cached `FrameDetections` via `load_detection_cache` (sliced to `max_frames` if set).
     - Stream the video once via `VideoReader.sparse_frames` selecting frames where `det.has_class(settings.player_class)`, running `pose_estimator.predict` on player frames and feeding `(det, pose)` in ascending `frame_index` order into `analyzer.ingest(det, pose)`, polling `analyzer.poll_updates()` at `event_poll_interval` intervals.
   - **Zero-Player Fallback & End-of-Scan Poll:**
     - If `player_frames_seen == 0` and `len(frames) > 0`, perform a single sparse pass over all frames to extract poses (matching existing behavior when the detector reports zero `player` boxes cleanly), call `analyzer.attach_pose(idx, pose)`, and store in `poses`.
     - Run a final `analyzer.poll_updates()` (and invoke `event_callback` if `update["changed"]` is True) while still in the `"analysis"` stage before advancing to `"events"`, guaranteeing monotonic progress percentages and clean stage transitions.
   - **Cache Persistence & Metrics:**
     - Save `detections.json` when `detection_cache and max_frames is None and not cache_used`.
     - Populate all existing `performance_metrics` keys (`detection_ms`, `pose_ms`, `analysis_ms`, `events_ms`, `render_ms`, `_analyzed_frames`, `_detection_cache_used`, `_pose_inferences`, `_pose_stride`, `_detection_workers`).

3. **Finalization & Rendering:**
   - Notify `progress_callback("events", 0, 1, "Detecting strokes and wall impacts")`.
   - Call `result = analyzer.finalize(video_sha256=_file_sha256(video_path))`.
   - Write `output_json`, notify `progress_callback("events", 1, 1, "Metrics and events are ready")` (preserving the existing `results_ready` worker transition), then render `output_video` if requested.

---

## 5. API Schemas, Worker Pub/Sub & SSE Streaming

### 5.1 Schemas (`src/tennis_ai_coach/api/schemas.py`)

Add two additive models and three optional fields on `JobProgress` (all defaulting to `None`, preserving full backward compatibility):

```python
class LiveSummary(BaseModel):
    analyzed_frames: int = Field(ge=0)
    total_strokes: int = Field(ge=0)
    paired_wall_impacts: int = Field(ge=0)
    forehands: int = Field(ge=0)
    backhands: int = Field(ge=0)
    peak_ball_speed_kmh: float | None = None


class LiveShotEvent(BaseModel):
    action: Literal["added", "updated", "removed"]
    contact_frame: int = Field(ge=0)
    shot: dict[str, Any] | None = None


class JobProgress(BaseModel):
    session_id: str
    status: SessionStatus
    stage: str
    progress: float = Field(ge=0, le=100)
    message: str
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    error: JobError | None = None
    revision: int | None = None
    live_summary: LiveSummary | None = None
    live_events: list[LiveShotEvent] | None = None
```

### 5.2 Multi-Subscriber Pub/Sub (`src/tennis_ai_coach/api/worker.py`)

- Replace the single shared `self._events[session_id]` queue with per-connection subscriber sets (`self._subscribers: dict[str, set[queue.Queue[JobProgress]]]`) protected by `self._lock`:
  - `subscribe(session_id: str) -> queue.Queue[JobProgress]` validates the session via `self.store.get(session_id)` and registers a dedicated `queue.Queue`.
  - `unsubscribe(session_id: str, subscriber: queue.Queue[JobProgress]) -> None` removes the queue cleanly.
  - `event_queue(session_id: str) -> queue.Queue[JobProgress]` remains as a compatibility wrapper calling `subscribe(session_id)`.
- In `start(session_id, options)`: reset per-session live snapshot state (`_latest_live_summary`, `_latest_revision`, `_latest_percent`), without purging active subscriber queues unnecessarily unless cleanly starting a new run.
- In `_publish(...)`:
  - Build `JobProgress` with `live_summary` and `revision` attached (defaulting to the run's latest `live_summary` / `revision` when not overridden, so `"results_ready"`, `"rendering"`, and `"complete"` frames also preserve the live counts).
  - Persist a compact copy to `SessionStore` with `live_events=None` so `session.json` on disk stays small and fast to write.
  - Fan out the full `JobProgress` (including `live_events` deltas when present) to every registered subscriber queue for `session_id`.
- Wire `on_live_event(payload: dict[str, Any]) -> None` into `analyze_video(..., event_callback=on_live_event)`:
  - Updates the run's latest `LiveSummary` and `revision`.
  - Publishes a `JobProgress` frame with `status=SessionStatus.RUNNING`, `stage="analysis"`, the current monotonic scan percentage (`max(5.0, min(65.0, last_analysis_percent))`), `revision=payload["revision"]`, `live_summary=LiveSummary(**payload["live_summary"])`, and `live_events=[LiveShotEvent(**e) for e in payload["live_events"]]`.

### 5.3 SSE Endpoint (`src/tennis_ai_coach/api/app.py`)

In `GET /sessions/{session_id}/events`:
- Register `subscriber = worker.subscribe(session_id)` inside `analysis_events` and wrap the async generator in `try ... finally: worker.unsubscribe(session_id, subscriber)` so disconnected clients never leak queues.
- Immediately yield the current `store.get(session_id).progress` snapshot on connect/reconnect (carrying the latest `live_summary` and `revision` if a job is already running), returning immediately if the job is already in a terminal state (`COMPLETED`, `FAILED`, `CANCELLED`).
- Continue yielding `data: {update.model_dump_json()}\n\n` (default unnamed SSE `message` events so both Wizard and `/classic` `EventSource.onmessage` handlers continue working seamlessly) and `: keep-alive\n\n` every 15 seconds on idle.

---

## 6. Minimal Wizard UI Update — Option C (`web/`)

Per user selection (Option C), Step 4 keeps its existing layout and displays a single minimal live status line under the progress bar. `/classic` requires no UI changes.

- **`web/app_modern.html`:**
  - Inside `#progress-wrap` below `<progress id="progress" ...>`, add:
    ```html
    <p id="live-shot-status" class="live-shot-status muted" role="status" aria-live="polite" hidden></p>
    ```
  - Update the cache-busting query string on `/app_wizard.js` (e.g., `/app_wizard.js?v=20261119`).

- **`web/app_wizard.css`:**
  - Add `.live-shot-status` styling beneath the progress bar (`margin-top: 8px; font-size: 13px; text-align: center; min-height: 20px;`) consistent with `#progress-wrap` and existing design tokens.

- **`web/app_wizard.js`:**
  - Add `liveSummary: null` to `state`.
  - Add pure formatter `formatLiveShotStatus(summary)`:
    - If `!summary || !summary.analyzed_frames`, return `""`.
    - If `summary.total_strokes === 0`, return `'סורק את הסרטון… טרם זוהו חבטות'`.
    - Base phrase: `summary.total_strokes === 1 ? 'זוהתה עד כה חבטה אחת' : 'זוהו עד כה ' + summary.total_strokes + ' חבטות'`.
    - Wall impact suffix when `summary.paired_wall_impacts > 0`:
      `summary.paired_wall_impacts === 1 ? ' · פגיעת קיר אחת' : ' · ' + summary.paired_wall_impacts + ' פגיעות קיר'`.
  - Helper `renderLiveShotStatus(summary)` updates `#live-shot-status` text and sets `hidden = !text`.
  - Reset `state.liveSummary = null` and hide/clear `#live-shot-status` in `clearResults()` and `startAnalysis()`.
  - In `handleProgress(update)`: when `update.live_summary` is present, store `state.liveSummary = update.live_summary` and call `renderLiveShotStatus(update.live_summary)` (also works automatically during `restore()` reconnect/polling).

---

## 7. Error Handling, Edge Cases & Verification Plan

### Error Handling & Edge Cases

- **Out-of-order frames:** `StreamingSessionAnalyzer.ingest` validates `frame_detections.frame_index == self._next_frame_index` and raises `ValueError` on gaps or backward indices.
- **Zero-player video:** If the detector reports no `player` class throughout the entire video, the post-scan sparse pose fallback attaches poses via `attach_pose` before `finalize()`, preserving existing behavior.
- **Zero-stroke video:** `poll_updates()` emits a clean `live_summary` with `total_strokes=0` so the UI displays `"סורק את הסרטון… טרם זוהו חבטות"` and `finalize()` returns valid empty `shots`.
- **Cooperative cancellation:** `_check_cancelled` runs before every batch, every detection future, and every inline pose call so cancellation stops promptly without hanging.
- **SSE reconnects & multiple tabs:** Every subscriber receives an independent queue; reconnects immediately read `store.get(session_id).progress.live_summary`; disconnects remove the queue in `finally`.
- **Bounded memory:** `analyze_video` retains at most 16 raw BGR frames in flight (`worker_count * 4`), freeing each frame immediately after inline pose. `StreamingSessionAnalyzer` compacts buffers on every quiet-gap commit (and respects `max_window_frames` when set for Live Camera).

### Testing & Verification Strategy (TDD)

1. **`tests/unit/test_streaming_analyzer.py` (new):**
   - Exact parity against `pipeline.analyze_video` on single-shot and multi-shot synthetic sequences separated by quiet gaps (`shots`, `summary`, `debug` identical).
   - Incremental lifecycle: `poll_updates()` emits `"added"` on contact before wall arrival, `"updated"` once the wall impact pairs and computes `ball_speed_kmh`, and `"removed"` if a stronger nearby NMS contact peak supersedes an earlier tentative peak.
   - Unbounded rolling-window test with `max_window_frames` over 500 frames verifying bounded active buffer length and complete `shots` retention in `finalize()`.
   - Validation tests for out-of-order frame indices, invalid config/handedness/fps, and empty (0-shot) sequences.
2. **`tests/unit/test_app_pipeline.py` (extended):**
   - Verify `event_callback` receives incremental updates **during** the `"analysis"` stage prior to `"events"` and `"rendering"`.
   - Verify single-pass execution with inline pose (only one pass of video decoding when `player` is detected, plus fallback when zero players are detected) and parity when `reuse_detections=True`.
3. **`tests/unit/test_app_api.py` (extended):**
   - Verify `GET /sessions/{id}/events` streams `JobProgress` frames containing `live_summary` and `live_events` mid-analysis, while preserving backward compatibility for callers expecting standard `JobProgress`.
   - Verify multiple concurrent SSE subscribers receive identical events and unsubscribe cleanly when disconnected or completed.
   - Verify `session.json` stores compact `live_summary`/`revision` without bloating disk state with historical `live_events`.
4. **Full Regression Suite:**
   - `python -m pytest`
   - `ruff check src tests scripts`
   - `node tests/coach_insights_checks.cjs`
