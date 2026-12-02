# Analyzed Video Latency Reduction (Improvements 1–4) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `subagent-driven-development` (recommended) or `executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reduce both perceived and actual latency in the analyzed tennis dashboard video across two phases: (Phase 1 / Tasks 1–3) snap late wall impacts back to initial wall contact, hold event badges with impact pulse rings, and surface unpaired wall impacts cleanly; (Phase 2 / Tasks 4–5) eliminate the 12.5–58.6s server MP4 rendering delay after `results_ready` via a DPR-scaled HTML5 `<canvas>` overlay and dashboard player synchronized with `requestVideoFrameCallback`.

**Architecture:** Phase 1 refines `detect_wall_impulses` (`wall_impact.py`) with a guarded `k -> k-1` onset snap that stays reversible (`onset_snap_min_impulse_ratio=None`) and keeps batch/streaming parity in `streaming.py`, then updates `overlay.py`, `pipeline.py`, and `/classic` (`web/classic/app.js`) so contact/wall badges persist (`10`/`12` frames), impacts emit expanding pulse rings (`10` frames), and `unpaired_walls` appear visually without affecting speed stats. Phase 2 serializes compact per-frame overlay geometry (`overlay.json` via `reporting/overlay_data.py`) alongside `result.json` before `results_ready`, exposes `GET /sessions/{id}/overlay`, `GET /sessions/{id}/source-video`, and on-demand `POST /sessions/{id}/render` (`pipeline.py`, `worker.py`, `app.py`), and renders the live synchronized overlay + telemetry dashboard directly in the browser (`web/canvas_player.js`, `web/app_wizard.js`). When a browser cannot decode the uploaded codec locally, the Wizard automatically falls back to server-side H.264 rendering (`render_video: true`).

**Tech Stack:** Python 3.11+ (`.venv\Scripts\python.exe`), FastAPI, Pydantic v2, OpenCV (`cv2`), PyAV (`av`), vanilla JS (`web/canvas_player.js`, `web/app_wizard.js`, `web/classic/app.js`), HTML5 `<canvas>` + `requestVideoFrameCallback`, `pytest`, `ruff`, Node.js.

## Empirical Baseline Verified Against Codebase & Sessions

- **Post-analysis rendering wait (`outputs/sessions/*/session.json`):** `render_ms` currently adds **12.5–58.6 seconds** (`467–1,246` frames) of blocking wait after `results_ready` before the annotated MP4 becomes playable.
- **Wall-impact onset snap (`session01, 02, 03, 04, 06` — 37 wall events; sealed `session05` untouched):**
  - Naive snap (`dvy <= -4.0` and `box_min_side_px(k-1) < box_min_side_px(k)`) regressed exact matches from `30/37` to `23/37` (`MAE: 0.216 -> 0.486` frames) because symmetric window shoulders (`22%–41%` impulse ratio) coincide with smaller unblurred boxes at `k-1`.
  - Adding **`onset_snap_min_impulse_ratio = 0.60`** (`dvy(k-1) / dvy(k) >= 0.60`), `box_min_side_px(k-1) <= box_min_side_px(k)`, same `segment_id`, and full wall ROI/size/speed guards yields **0 regressions**, raises exact matches from **`30/37` to `32/37`** (fixing both `session06 k=66->65` and `session03 k=228->227`), preserves **`0 FP`**, and reduces MAE from **`0.216` to `0.162`** frames.

## Global Constraints

- Always run Python tests and linters via `.venv\Scripts\python.exe` (bare `python` lacks `av`).
- Keep `WallImpulseConfig(onset_snap_min_impulse_ratio=None)` able to reproduce the frozen report baseline bit-for-bit; never tune thresholds against sealed `session05`.
- Keep existing signatures of `dashboard_events`, `draw_wall_impacts`, `render_annotated_frame`, `render_dashboard_frame`, and `POST /sessions/{id}/analyze` (`render_video=True` default) backward compatible.
- Preserve `/classic` (`web/classic/app.html`, `web/classic/app.js`) functionality and preserve `"/app_wizard.js?v=20261120"` in `web/app_modern.html` (asserted in `tests/unit/test_app_api.py:477`).
- Git repository root is the parent directory of `tennis-ai-coach`; scope `git add` / `git commit` strictly to modified files under `tennis-ai-coach`, and run `.venv\Scripts\python.exe -m ruff check` on touched Python files before committing each task.

## Review Focus

1. **Badge collision on short flights (`6–9` frames):** Active `CONTACT` badge clears immediately once its paired `WALL` arrives (`wall_impact_frame <= frame_index`), or stacks cleanly on `row=1` if a new contact overlaps a still-visible previous `WALL` badge.
2. **Snap-back non-regression & streaming parity:** Weak shoulders (`ratio = 0.40 < 0.60`), cross-segment neighbors, `box(k-1) > box(k)`, or out-of-ROI `k-1` frames never snap; `"snapped_from_frame"` is shifted in `StreamingSessionAnalyzer` so streaming equals batch output.
3. **Unpaired wall isolation:** `unpaired_walls` with `inside_wall is False` or invalid `wall_uv` are ignored; valid unpaired walls render subtly without altering `peak_ball_speed_kmh`, current speed, or speed history bars.
4. **Page reload (`restore()`) & unsupported local codecs (`.avi` / HEVC):** After reload, live canvas player streams `/sessions/{id}/source-video` (with HTTP Range support); if `<video>` fails to decode source or `!state.localPreview`, UI transparently falls back to server H.264 `/sessions/{id}/video`.
5. **Portrait/letterbox & fullscreen (`#wide-player`) resizing:** `computeVideoContentRect` + `ResizeObserver` + DPR scaling keep overlay alignment exact when toggling `#wide-player`, and `player.destroy()` cancels pending `requestVideoFrameCallback` / `requestAnimationFrame` handles.

---

# Phase 1 — Improvements 1–3 (Detection Timing, Visual Feedback & Unpaired Walls)

### Task 1 (Improvement 2): Wall-Impact Onset Snap-Back (`k -> k-1`)

**Files:**
- Modify: `src/tennis_ai_coach/events/wall_impact.py:42-76,198-293`
- Modify: `src/tennis_ai_coach/streaming.py:24-35`
- Test: `tests/unit/test_wall_impact_events.py`
- Test: `tests/unit/test_streaming_analyzer.py`

**Interfaces:**
- Produces in `wall_impact.py`:
  - `WallImpulseConfig.onset_snap_min_impulse_ratio: float | None = 0.60`
  - `_wall_guard_rejection(item: dict, config: WallImpulseConfig) -> str | None`
  - Candidate dict optional field `"snapped_from_frame": k` when `k -> k-1` fires.
- Produces in `streaming.py`:
  - `_SHIFT_FRAME_KEYS = ("frame_index", "before_frame", "after_frame", "group_start", "group_end", "snapped_from_frame")`

- [ ] **Step 1: Write failing tests in `tests/unit/test_wall_impact_events.py` and `tests/unit/test_streaming_analyzer.py`**

Add tests verifying:
1. `test_wall_impulse_snaps_back_when_previous_frame_meets_impulse_ratio_and_guards`: Construct a 6-frame trajectory inside calibrated wall ROI where frame `k=3` has `dvy=-20.0`, frame `k-1=2` has `dvy=-14.0` (`ratio=0.70 >= 0.60`), `box_min_side_px` at frame 2 `<=` frame 3 (`28 <= 30`), and all ROI/speed guards pass. Assert `events[0]["frame_index"] == 2` and `events[0]["snapped_from_frame"] == 3`; assert with `WallImpulseConfig(onset_snap_min_impulse_ratio=None)` that `events[0]["frame_index"] == 3`.
2. `test_wall_impulse_does_not_snap_back_on_weak_shoulder_larger_box_or_cross_segment`: Parametrized/multi-case test confirming no snap (`events[0]["frame_index"] == 3`) when `ratio=0.40 < 0.60`, when `box_min_side_px` is larger at `k-1` (`34 > 30`), when `k-1` falls outside wall ROI, or when `k-1` is in a different `segment_id`.
3. `test_invalid_wall_impulse_settings_raise`: Extend existing parametrized config test with `{"onset_snap_min_impulse_ratio": 0.0}`, `{"onset_snap_min_impulse_ratio": 1.1}`, and `{"onset_snap_min_impulse_ratio": float("nan")}` expecting `ValueError`.
4. In `tests/unit/test_streaming_analyzer.py`: add `test_streaming_analyzer_matches_batch_with_onset_snap_back` using a shifted window (shot starting around frame 60 after a quiet-gap commit) where `k -> k-1` triggers so `"snapped_from_frame"` shifting is exercised and `stream_result == batch_result`.

- [ ] **Step 2: Run tests to verify they fail**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_wall_impact_events.py tests/unit/test_streaming_analyzer.py -v`
Expected: Failures (`TypeError: unexpected keyword argument 'onset_snap_min_impulse_ratio'`).

- [ ] **Step 3: Implement onset snap-back in `wall_impact.py` and update `_SHIFT_FRAME_KEYS` in `streaming.py`**

1. In `src/tennis_ai_coach/events/wall_impact.py`:
   - Add `onset_snap_min_impulse_ratio: float | None = 0.60` to `WallImpulseConfig`, validating in `__post_init__` that when not `None`, `math.isfinite(val) and 0.0 < val <= 1.0`.
   - Extract `_wall_guard_rejection(item: dict, config: WallImpulseConfig) -> str | None` returning `"large_near_camera_ball"`, `"racket_acceleration"`, `"outside_horizontal_wall_roi"`, `"above_wall_roi"`, `"floor_or_low_seam"`, or `None`. Note: floor items still append to `floor_rejections`.
   - When an impulse `item` at `index` passes NMS and `_wall_guard_rejection`, store `"segment_id"` in `impulses[index]` (from `point["segment_id"]`), and check `_maybe_snap_to_onset(index, item, impulses, points, candidates, config)`:
     - Only if `config.onset_snap_min_impulse_ratio is not None`, `prev = impulses.get(index - 1)` exists with `prev["segment_id"] == impulses[index]["segment_id"]`, `prev["dvy_px"] <= config.min_vertical_impulse_px`, `prev["dvy_px"] <= config.onset_snap_min_impulse_ratio * item["dvy_px"]`, `points[index - 1]["box_min_side_px"] <= points[index]["box_min_side_px"]`, `_wall_guard_rejection(prev, config) is None`, and `(not candidates or candidates[-1]["frame_index"] < index - 1)`.
     - Return `{**prev, "snapped_from_frame": index}` when snapping, else `item` (strip helper `"segment_id"` key if unwanted or keep candidate keys consistent cleanly).
2. In `src/tennis_ai_coach/streaming.py`:
   - Add `"snapped_from_frame"` to `_SHIFT_FRAME_KEYS`.

- [ ] **Step 4: Run tests and `ruff check`**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_wall_impact_events.py tests/unit/test_streaming_analyzer.py -v`
`.venv\Scripts\python.exe -m ruff check src/tennis_ai_coach/events/wall_impact.py src/tennis_ai_coach/streaming.py tests/unit/test_wall_impact_events.py tests/unit/test_streaming_analyzer.py`
Expected: All pass, 0 ruff issues.

- [ ] **Step 5: Commit Task 1**

```bash
git add src/tennis_ai_coach/events/wall_impact.py src/tennis_ai_coach/streaming.py tests/unit/test_wall_impact_events.py tests/unit/test_streaming_analyzer.py
git commit -m "feat(events): snap wall impact frame to initial contact when plateau guard holds" -- src/tennis_ai_coach/events/wall_impact.py src/tennis_ai_coach/streaming.py tests/unit/test_wall_impact_events.py tests/unit/test_streaming_analyzer.py
```

---

### Task 2 (Improvement 1): Persistent Event Badges & Impact Pulse Rings in `overlay.py`

**Files:**
- Modify: `src/tennis_ai_coach/reporting/overlay.py:17-27,87-171,274-291`
- Create: `tests/unit/test_overlay_rendering.py`

**Interfaces:**
- Produces in `src/tennis_ai_coach/reporting/overlay.py`:
  - Constants: `CONTACT_BADGE_HOLD_FRAMES = 10`, `WALL_BADGE_HOLD_FRAMES = 12`, `IMPACT_PULSE_FRAMES = 10`
  - `draw_event_badge(frame: Any, message: str, accent: tuple[int, int, int] = EMERALD, *, row: int = 0) -> None`
  - `_draw_pulse_ring(canvas: Any, center: tuple[int, int], base_radius: int, max_extra_radius: int, age: int, pulse_frames: int, color: tuple[int, int, int], *, clip_rect: tuple[int, int, int, int] | None = None) -> None`
  - `draw_wall_impacts(frame, wall, shots, frame_index, *, pulse_frames: int = IMPACT_PULSE_FRAMES) -> None`
  - `render_annotated_frame(frame_bgr, *, pose, wall, shots, trail, contact_map, impact_map, frame_index, contact_badge_frames: int = CONTACT_BADGE_HOLD_FRAMES, wall_badge_frames: int = WALL_BADGE_HOLD_FRAMES, pulse_frames: int = IMPACT_PULSE_FRAMES) -> Any`
  - `_draw_shot_placement(canvas, rect, shots, *, frame_index: int | None = None, pulse_frames: int = IMPACT_PULSE_FRAMES) -> None`

- [ ] **Step 1: Write failing tests in `tests/unit/test_overlay_rendering.py`**

Create `tests/unit/test_overlay_rendering.py` covering:
1. `test_wall_and_contact_badges_persist_across_hold_window_and_avoid_collision`:
   - Blank dark BGR frame `(480, 360, 3)`, shot with `contact_frame=5`, `wall_impact_frame=12`.
   - At `frame_index=5`: top-left badge region (`row=0`, `y=18..52`) is non-zero (`CONTACT` rendered).
   - At `frame_index=10` (5 frames after contact, before wall): `CONTACT` badge is still present (`row=0` non-zero).
   - At `frame_index=12`: `WALL` badge is drawn on `row=0`; paired `CONTACT` for the same shot does NOT duplicate onto `row=1` (`y=60..94` remains background).
   - Add a second shot `contact_frame=15` while first shot's `WALL` badge (`12..23`) is still active: at `frame_index=15`, BOTH `row=0` (`WALL #1`) and `row=1` (`CONTACT #2`, `y=60..94`) are non-zero.
   - At `frame_index=24` (`12 + 12`): top badge area returns clean.
2. `test_wall_impact_emits_expanding_pulse_ring_within_window_then_settles`:
   - Call `draw_wall_impacts` at `age=2` (`frame_index=14`), `age=8` (`frame_index=20`), and `age=12` (`frame_index=24`, outside `IMPACT_PULSE_FRAMES=10`) with calibrated wall and impact at `(0.5, 0.5)`.
   - Assert pixels in the ring band at radius `r=22..30` around center `(cx, cy)` differ from background at `age=2`/`age=8`, and return to exact background outside the `r=16` steady circle at `age=12`.
3. `test_dashboard_wall_placement_pulses_during_impact_window`:
   - Render dashboard with `render_dashboard_frame` at `frame_index=14` (`age=2`) vs `frame_index=26` (`age=14`): assert pixel annulus around placement dot shows pulse pixels at `age=2` and settles at `age=14`.

- [ ] **Step 2: Run test file to verify it fails**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_overlay_rendering.py -v`
Expected: Failures (badges only draw on exact frame; `pulse_frames` / `row` / pulse ring missing).

- [ ] **Step 3: Implement badge persistence, collision stacking, and local ROI pulse rings in `overlay.py`**

In `src/tennis_ai_coach/reporting/overlay.py`:
- Add `CONTACT_BADGE_HOLD_FRAMES = 10`, `WALL_BADGE_HOLD_FRAMES = 12`, `IMPACT_PULSE_FRAMES = 10`.
- Implement `_draw_pulse_ring(...)` using a clamped ROI slice around `center` (`max_r = base_radius + max_extra_radius + 4`, clipped to `clip_rect` or image bounds) + `cv2.circle` + `cv2.addWeighted` back into the ROI so per-frame overhead stays tiny; scale radius smoothly across `age` (`[0, pulse_frames)`), fade `alpha` from `0.85` down to `0.20`, and use `thickness=2` for `age < 3` else `1`.
- Update `draw_event_badge(..., *, row: int = 0)` with `y0 = 18 + max(0, row) * 42` clamped safely above image bottom.
- In `draw_wall_impacts`: compute `age = frame_index - int(impact_frame)` and invoke `_draw_pulse_ring(frame, center, 14, 18, age, pulse_frames, color)` before drawing the steady `r=14` circle when `0 <= age < pulse_frames`.
- In `render_annotated_frame`:
  - Find active wall event from `impact_map`: latest key `f` with `0 <= frame_index - f < wall_badge_frames`. Draw on `row=0`.
  - Find active contact event from `contact_map`: latest key `f` with `0 <= frame_index - f < contact_badge_frames`; hide it early if its own `shot.get("wall_impact_frame")` is an `int`/`float` `<= frame_index` (when that wall event is already shown). Otherwise draw at `row=1` if a wall badge occupies `row=0`, else `row=0`.
- In `_draw_shot_placement`: accept `frame_index: int | None = None, pulse_frames: int = IMPACT_PULSE_FRAMES` and pass `frame_index=frame_index` from `render_dashboard_frame`; draw `_draw_pulse_ring(..., clip_rect=(wx0, wy0, wx1, wy1))` around recent dots.

- [ ] **Step 4: Run tests and `ruff check`**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_overlay_rendering.py tests/unit/test_app_pipeline.py -v`
`.venv\Scripts\python.exe -m ruff check src/tennis_ai_coach/reporting/overlay.py tests/unit/test_overlay_rendering.py`
Expected: All pass, 0 ruff issues.

- [ ] **Step 5: Commit Task 2**

```bash
git add src/tennis_ai_coach/reporting/overlay.py tests/unit/test_overlay_rendering.py
git commit -m "feat(overlay): persist event badges and add impact pulse rings" -- src/tennis_ai_coach/reporting/overlay.py tests/unit/test_overlay_rendering.py
```

---

### Task 3 (Improvement 3): Render Unpaired Wall Impacts (`unpaired_walls`) Without Speed Contamination

**Files:**
- Modify: `src/tennis_ai_coach/reporting/overlay.py:120-291`
- Modify: `src/tennis_ai_coach/pipeline.py:335-398,543-568`
- Modify: `web/classic/app.js:6,336,407,480-509`
- Modify: `web/classic/app.css:8`
- Test: `tests/unit/test_overlay_rendering.py`
- Test: `tests/unit/test_app_pipeline.py`

**Interfaces:**
- Produces in `overlay.py`:
  - `_valid_unpaired_walls(unpaired_walls: Sequence[Mapping[str, Any]], frame_index: int) -> list[dict[str, Any]]` (filters `wall_frame <= frame_index`, `inside_wall is not False`, finite `0 <= u,v <= 1`)
  - Optional keyword parameter `unpaired_walls: Sequence[Mapping[str, Any]] = ()` on `draw_wall_impacts`, `render_annotated_frame`, `render_dashboard_frame`, and `_draw_shot_placement`.
- Consumes in `pipeline.py`: passes `unpaired_walls = result.get("debug", {}).get("unpaired_walls", [])` to `_render_output_video`.

- [ ] **Step 1: Write failing tests in `tests/unit/test_overlay_rendering.py` and `tests/unit/test_app_pipeline.py`**

1. In `tests/unit/test_overlay_rendering.py`:
   - `test_unpaired_walls_render_secondary_markers_and_never_change_speed_metrics`:
     - `shots = []` (no paired contacts), `unpaired_walls = [{"wall_frame": 10, "wall_uv": [0.5, 0.5], "inside_wall": True}, {"wall_frame": 11, "wall_uv": [1.4, 0.2], "inside_wall": False}]`.
     - Verify `dashboard_events(shots, 12)` still returns `([], [], [], None)` (signature & return preserved).
     - Verify `draw_wall_impacts` at `frame_index=12` draws the valid `inside_wall=True` marker (and pulse ring) at `(0.5, 0.5)` while skipping the `inside_wall=False` marker.
     - Verify `render_annotated_frame` shows top badge `WALL HIT (UNPAIRED)` during hold window `10..21` when no paired impact is active.
     - Verify `render_dashboard_frame` draws the secondary placement dot on the mini wall while `valid_impacts` remains empty (`No paired wall estimates yet` path preserved; peak/current speed unaffected).
2. In `tests/unit/test_app_pipeline.py`:
   - `test_render_output_video_surfaces_unpaired_wall_impacts(tmp_path, monkeypatch)`: Assert `_render_output_video` forwards `result["debug"]["unpaired_walls"]` into `render_annotated_frame` and `render_dashboard_frame`.

- [ ] **Step 2: Run tests to verify failure**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_overlay_rendering.py tests/unit/test_app_pipeline.py -k "unpaired" -v`
Expected: `TypeError: unexpected keyword argument 'unpaired_walls'`.

- [ ] **Step 3: Implement `unpaired_walls` rendering in `overlay.py`, `pipeline.py`, and `/classic`**

1. `src/tennis_ai_coach/reporting/overlay.py`:
   - Implement `_valid_unpaired_walls(unpaired_walls, frame_index)` normalizing `wall_uv` -> `(u, v)`.
   - In `draw_wall_impacts`: draw valid unpaired walls first (hollow/secondary `r=11` `INK` fill + `MUTED` 2px border + 3px `MUTED` center dot, no stroke number + `_draw_pulse_ring(..., MUTED)` while `0 <= age < pulse_frames`), then draw paired `shots` on top.
   - In `render_annotated_frame`: include active unpaired wall badge `"WALL HIT (UNPAIRED)"` with accent `MUTED` if no active paired wall badge is already winning `row=0` (compare latest frame timestamp among paired vs unpaired active walls so the newest wall impact wins `row=0`).
   - In `render_dashboard_frame`: count `visible_unpaired = _valid_unpaired_walls(unpaired_walls, frame_index)`; if `visible_unpaired` is non-empty, set contact box subtitle to `f"walls: {len(impacted)} paired (+{len(visible_unpaired)})"` (keeping `"paired wall impacts: N"` unchanged when 0 unpaired), pass `unpaired_walls` only to `_draw_shot_placement`, NEVER to `speeds`/`current`/`_draw_speed_history`.
   - In `_draw_shot_placement`: draw valid unpaired walls at `r=6` (`MUTED` ring + `INK` fill + pulse) underneath paired dots.
2. `src/tennis_ai_coach/pipeline.py`:
   - Accept `unpaired_walls: Sequence[Mapping[str, Any]] = ()` in `_render_output_video`, pass `unpaired_walls` from `result.get("debug", {}).get("unpaired_walls", [])` in `analyze_video`, and forward `unpaired_walls=unpaired_walls` into `render_annotated_frame` and `render_dashboard_frame`.
3. `web/classic/app.js` & `web/classic/app.css`:
   - Track `state.unpairedWalls = result.debug?.unpaired_walls || []` in `loadResult()`.
   - In `updateSynchronizedDashboard()`: include `validUnpaired` inside `#live-wall` with class `impact-marker is-unpaired` (and `is-recent` when `0 <= frame - wall_frame < 10`) while leaving `#live-strokes`, `#live-impacts`, `#live-speed` strictly on paired shots. Style `.impact-marker.is-unpaired` and `.impact-marker.is-recent` pulse in `web/classic/app.css`.

- [ ] **Step 4: Run tests, JS checks, and `ruff check`**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_overlay_rendering.py tests/unit/test_app_pipeline.py -v`
`.venv\Scripts\python.exe -m ruff check src/tennis_ai_coach/reporting/overlay.py src/tennis_ai_coach/pipeline.py tests/unit/test_overlay_rendering.py tests/unit/test_app_pipeline.py`
Expected: All pass, 0 ruff issues.

- [ ] **Step 5: Commit Task 3**

```bash
git add src/tennis_ai_coach/reporting/overlay.py src/tennis_ai_coach/pipeline.py web/classic/app.js web/classic/app.css tests/unit/test_overlay_rendering.py tests/unit/test_app_pipeline.py
git commit -m "feat(reporting): surface unpaired wall impacts cleanly without altering speed metrics" -- src/tennis_ai_coach/reporting/overlay.py src/tennis_ai_coach/pipeline.py web/classic/app.js web/classic/app.css tests/unit/test_overlay_rendering.py tests/unit/test_app_pipeline.py
```

---

# Phase 2 — Improvement 4 (Instant Browser `<canvas>` Player Synchronized via `requestVideoFrameCallback`)

### Task 4 (Improvement 4 — Backend): Compact `overlay.json`, Source Streaming & On-Demand MP4 Export

**Files:**
- Create: `src/tennis_ai_coach/reporting/overlay_data.py`
- Modify: `src/tennis_ai_coach/reporting/__init__.py`
- Modify: `src/tennis_ai_coach/api/schemas.py:85-107`
- Modify: `src/tennis_ai_coach/api/store.py:71-88`
- Modify: `src/tennis_ai_coach/pipeline.py:400-572`
- Modify: `src/tennis_ai_coach/api/worker.py`
- Modify: `src/tennis_ai_coach/api/app.py`
- Test: `tests/unit/test_app_pipeline.py`
- Test: `tests/unit/test_app_api.py`

**Interfaces:**
- Produces in `src/tennis_ai_coach/reporting/overlay_data.py`:
  - `build_overlay_payload(*, fps: float, width: int, height: int, total_frames: int, wall: WallHomography, poses: Mapping[int, PoseFrame], ball_xy_map: Mapping[int, tuple[float, float]]) -> dict[str, Any]`
  - `poses_from_overlay_payload(payload: Mapping[str, Any]) -> tuple[dict[int, PoseFrame], dict[int, tuple[float, float]]]`
  - JSON schema keys: `version`, `fps`, `frame_width`, `frame_height`, `total_frames`, `wall_points` (`4x2`), `wall_inverse_matrix` (`3x3`), `pose_joint_names` (14 body joints excluding `FACE_LANDMARKS`), `pose_connections` (index pairs matching `POSE_CONNECTIONS`), `ball_xy` (`{frame_str: [round_x, round_y]}`), `poses` (`{frame_str: [[round_x, round_y] | None, ...]}` for visible joints `visibility >= MIN_VISIBILITY`).
- Produces in `pipeline.py`:
  - `analyze_video(..., output_overlay: str | Path | None = None)` writing `overlay.json` atomically **before** `_notify(..., "events", 1, 1, ...)`.
  - `render_video_from_artifacts(video_path: str | Path, calibration_path: str | Path, result_path: str | Path, overlay_path: str | Path, output_video: str | Path, settings: AppSettings, *, progress_callback: ProgressCallback | None = None, cancellation_check: CancellationCheck | None = None) -> Path`
- Produces in `api/`:
  - `SessionStore.paths()["overlay"] = output_dir / "overlay.json"`
  - `SessionResponse.overlay_url: str | None = None`, `source_video_url: str | None = None`
  - `AnalysisWorker.start_render(session_id: str) -> JobProgress`
  - FastAPI routes: `GET /canvas_player.js`, `GET /sessions/{session_id}/overlay`, `GET /sessions/{session_id}/source-video`, `POST /sessions/{session_id}/render` (`status_code=202`).

- [ ] **Step 1: Write failing pipeline and API contract tests**

1. In `tests/unit/test_app_pipeline.py`:
   - `test_analyze_video_writes_compact_overlay_payload_before_events_complete_and_reconstructs_for_render`: Run `analyze_video(..., output_video=None, output_overlay=tmp_path / "overlay.json")`. Assert `overlay.json` exists BEFORE the `"events"` stage completes, verify `wall_inverse_matrix` shape `3x3`, `pose_connections` edges match visible landmarks without face landmarks, `render_video=False` skips `"rendering"`, and `render_video_from_artifacts(...)` renders a valid 720x720 MP4 matching `total_frames` without invoking `FakeDetector` or `FakePose`.
2. In `tests/unit/test_app_api.py`:
   - Update `test_serves_wizard_classic_and_research_routes` to also `GET /canvas_player.js`.
   - `test_overlay_source_video_and_on_demand_render_endpoints`:
     - Verify `GET /sessions/{id}/overlay` returns `409` before analysis and `200` right at `results_ready` (while rendering hasn't finished or when `render_video=False`), plus `session.overlay_url` & `session.source_video_url` are populated on `results_ready`.
     - Verify `GET /sessions/{id}/source-video` returns `409` when upload incomplete and `200` (`FileResponse` with `accept-ranges: bytes` support) when uploaded.
     - Verify `POST /sessions/{id}/render` renders `annotated.mp4` from `overlay.json` + `result.json` + `calibration.json` + source video and transitions `/sessions/{id}/video` from `409` -> `200`.

- [ ] **Step 2: Run targeted pytest to confirm failures**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_app_pipeline.py tests/unit/test_app_api.py -k "overlay_payload or on_demand_render or canvas_player" -v`
Expected: Failures (`ImportError` / 404).

- [ ] **Step 3: Implement `overlay_data.py` and wire `store.py`, `schemas.py`, `pipeline.py`, `worker.py`, `app.py`**

1. `src/tennis_ai_coach/reporting/overlay_data.py` & `reporting/__init__.py`:
   - Implement `build_overlay_payload(...)` using ordered body joint tuple (`tuple(sorted(joint for pair in POSE_CONNECTIONS for joint in pair))`, ordered cleanly without duplicates and excluding `FACE_LANDMARKS`), mapping `POSE_CONNECTIONS` to `[idx_a, idx_b]` pairs, serializing visible joints as `[round(px, 1), round(py, 1)]` or `None`, and serializing `ball_xy_map` and `wall.inverse_matrix`.
   - Implement `poses_from_overlay_payload(payload)` rebuilding `dict[int, PoseFrame]` (normalizing pixel coords back by `/ frame_width, / frame_height` with `visibility=1.0`) and `dict[int, tuple[float, float]]` `ball_xy_map`.
2. `src/tennis_ai_coach/api/schemas.py` & `store.py`:
   - Add `overlay_url: str | None = None`, `source_video_url: str | None = None` to `SessionResponse`.
   - Add `"overlay": output_dir / "overlay.json"` to `SessionStore.paths()`.
3. `src/tennis_ai_coach/pipeline.py`:
   - Add `output_overlay: str | Path | None = None` to `analyze_video`; when set, build and write `overlay.json` before `target_json.write_text(...)` and BEFORE `_notify(progress_callback, "events", 1, 1, ...)`.
   - Implement `render_video_from_artifacts(...)` reading `result.json`, `calibration.json`, and `overlay.json` (falling back gracefully if `poses`/`ball_xy` sparse), calling `_render_output_video(...)`.
4. `src/tennis_ai_coach/api/worker.py` & `src/tennis_ai_coach/api/app.py`:
   - In `worker.start()`: reset `overlay_url=None` and clear stale `paths["overlay"]` alongside `result_url=None, video_url=None`.
   - In `worker._run()`: pass `output_overlay=paths["overlay"]` to `analyze_video`; when `stage == "events"` and `current == total` (`results_ready`), update `store.update(session_id, result_url=..., overlay_url=f"/sessions/{session_id}/overlay", source_video_url=f"/sessions/{session_id}/source-video")` before publishing `results_ready`. At completion set `source_video_url`, `overlay_url`, `result_url`, and `video_url` if `options.render_video`.
   - Add `worker.start_render(session_id)`: checks `result.json`, `overlay.json`, `calibration.json`, and `video_path` exist; if `paths["video"].exists()`, updates `video_url` and returns `completed`; otherwise submits `_run_render` on `self.executor` reusing `_publish(..., "rendering", ...)` and `render_video_from_artifacts`.
   - In `app.py`: add `GET /canvas_player.js`, `GET /sessions/{session_id}/overlay`, `GET /sessions/{session_id}/source-video` (checking `session.upload_complete` + `video_path`, returning `FileResponse` with inferred video MIME type), and `POST /sessions/{session_id}/render` returning `202` `JobProgress`.

- [ ] **Step 4: Run pytest + `ruff check`**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_app_pipeline.py tests/unit/test_app_api.py -v`
`.venv\Scripts\python.exe -m ruff check src/tennis_ai_coach/reporting/overlay_data.py src/tennis_ai_coach/reporting/__init__.py src/tennis_ai_coach/api/schemas.py src/tennis_ai_coach/api/store.py src/tennis_ai_coach/pipeline.py src/tennis_ai_coach/api/worker.py src/tennis_ai_coach/api/app.py tests/unit/test_app_pipeline.py tests/unit/test_app_api.py`
Expected: All pass, 0 ruff issues.

- [ ] **Step 5: Commit Task 4**

```bash
git add src/tennis_ai_coach/reporting/overlay_data.py src/tennis_ai_coach/reporting/__init__.py src/tennis_ai_coach/api/schemas.py src/tennis_ai_coach/api/store.py src/tennis_ai_coach/pipeline.py src/tennis_ai_coach/api/worker.py src/tennis_ai_coach/api/app.py tests/unit/test_app_pipeline.py tests/unit/test_app_api.py
git commit -m "feat(api): emit overlay.json before results_ready and add source-video + on-demand MP4 render" -- src/tennis_ai_coach/reporting/overlay_data.py src/tennis_ai_coach/reporting/__init__.py src/tennis_ai_coach/api/schemas.py src/tennis_ai_coach/api/store.py src/tennis_ai_coach/pipeline.py src/tennis_ai_coach/api/worker.py src/tennis_ai_coach/api/app.py tests/unit/test_app_pipeline.py tests/unit/test_app_api.py
```

---

### Task 5 (Improvement 4 — Frontend): Synchronized `<canvas>` Player via `requestVideoFrameCallback` & Wizard Wiring

**Files:**
- Create: `web/canvas_player.js`
- Create: `tests/canvas_player_checks.cjs`
- Modify: `web/app_modern.html:11-12,151-183`
- Modify: `web/app_wizard.js:27-40,98-115,519-815`
- Modify: `web/app_wizard.css:2575-2802`
- Modify: `tests/unit/test_app_api.py:466-486`

**Interfaces:**
- Produces in `web/canvas_player.js` (UMD/CommonJS + `window.TennisCanvasPlayer` export):
  - `wallToImage(inverseMatrix, u, v) -> [number, number] | null`
  - `computeVideoContentRect(videoWidth, videoHeight, boxWidth, boxHeight) -> { x, y, width, height, scale }`
  - `frameIndexFromMediaTime(mediaTime, fps, totalFrames) -> number`
  - `ballTrailAtFrame(sortedFrames, ballXy, frameIndex, length = 15) -> Array<[number, number]>`
  - `computeFrameDashboardState(shots, unpairedWalls, frameIndex, opts) -> { contacted, impacted, validImpacts, visibleUnpaired, forehands, backhands, currentSpeed, peakSpeed, activeContact, activeWall, wallUnpairedOnly }`
  - `class TennisCanvasPlayer({ video, overlayCanvas, dashboardCanvas, result, overlay })` with `.renderAtFrame(frameIndex)` and `.destroy()`.

- [ ] **Step 1: Write failing Node checks in `tests/canvas_player_checks.cjs` and HTML/JS contract assertion in `tests/unit/test_app_api.py`**

1. Create `tests/canvas_player_checks.cjs` testing:
   - `wallToImage`: identity homography `(u=0.5, v=0.25)` and perspective matrix mapping accurately, guarding `w === 0`.
   - `computeVideoContentRect`: portrait `720x1280` inside square `720x480` box yields centered pillarboxed rect (`x=225, y=0, width=270, height=480, scale=0.375`).
   - `frameIndexFromMediaTime`: `mediaTime=1.0`, `fps=30`, `totalFrames=100` -> `30`; clamps `[0, totalFrames - 1]`.
   - `ballTrailAtFrame`: returns up to 15 trailing `(x, y)` coordinates with frame `<= frameIndex` in ascending order using binary search.
   - `computeFrameDashboardState`:
     - Paired `wall_impact_frame=14`, `contact_frame=4`: at `frame=10` shows `activeContact`, no `activeWall`, speed `null`; at `frame=14` hides paired `activeContact`, activates `activeWall` (`age=0`); at `frame=26` (`age=12`) expires `activeWall`.
     - Valid `unpaired_walls` entries increment `visibleUnpaired` without changing `peakSpeed` or `currentSpeed`, while `inside_wall: false` entries are excluded.
2. In `tests/unit/test_app_api.py`: add assertions inside `test_wizard_html_and_js_expose_live_shot_status_line` (or a sibling test) verifying `web/app_modern.html` includes `<script src="/canvas_player.js?v=20261120"`, `#result-overlay-canvas`, and `#result-dashboard-canvas`.

- [ ] **Step 2: Run checks to confirm they fail**

Run:
`node tests/canvas_player_checks.cjs`
Expected: Error `Cannot find module '../web/canvas_player.js'`.

- [ ] **Step 3: Implement `web/canvas_player.js` and wire `web/app_modern.html`, `web/app_wizard.js`, and `web/app_wizard.css`**

1. `web/canvas_player.js`:
   - Export pure geometry/state helpers under `if (typeof module !== 'undefined' && module.exports)` and expose `{ TennisCanvasPlayer, ...helpers }` on `window`.
   - Match `overlay.py` visual hierarchy on both canvases with `devicePixelRatio` backing store scaling:
     - `overlayCanvas`: draws skeleton connections (`#34d399`, white joints), calibrated `wall_points` polygon (`#add8f4`), recent ball trail + lead circle (`#059669`), paired & unpaired wall markers + expanding 10-frame pulse rings via `wallToImage(wall_inverse_matrix, u, v)`, and persistent `row=0`/`row=1` `CONTACT` / `WALL` / `WALL HIT (UNPAIRED)` event badges mapped cleanly to the `computeVideoContentRect` video box inside the stage.
     - `dashboardCanvas`: draws responsive 3 KPI tiles (`DETECTED CONTACTS`, `FOREHAND / BACKHAND`, `ESTIMATED SPEED`), `ESTIMATED SPEED HISTORY` bar chart (paired valid impacts only), and `WALL PLACEMENT` mini-court with paired dots, unpaired muted rings, and pulse animation while `0 <= age < 10`.
   - Sync loop in `TennisCanvasPlayer`:
     - When `typeof video.requestVideoFrameCallback === 'function'`, register callback reading `metadata.mediaTime` -> `frameIndexFromMediaTime(metadata.mediaTime, fps, totalFrames)` and re-arm ONLY while `this.destroyed === false`.
     - Fallback to `requestAnimationFrame` when `!video.requestVideoFrameCallback`.
     - Also redraw immediately on `loadeddata`, `seeked`, `pause`, `timeupdate`, and `ResizeObserver` on `.live-player-stage` / `video`.
     - `.destroy()` disconnects `ResizeObserver`, cancels `cancelVideoFrameCallback` / `cancelAnimationFrame`, and clears canvases cleanly.
2. `web/app_modern.html`:
   - Add `<script src="/canvas_player.js?v=20261120" defer></script>` before `/app_wizard.js?v=20261120`.
   - Wrap `#result-video` + `<canvas id="result-overlay-canvas" aria-hidden="true"></canvas>` inside `.live-video-viewport` above `<canvas id="result-dashboard-canvas" aria-label="דשבורד ניתוח מסונכרן"></canvas>` inside `<div id="live-player-stage" class="live-player-stage" hidden>` inside `#result-video-home`. Keep `#video-placeholder` as sibling inside `#result-video-home`.
3. `web/app_wizard.js`:
   - Track `state.overlay`, `state.canvasPlayer`, `state.exportingMp4`.
   - `startAnalysis()`: set `state.render = !state.localPreview`, send `POST /sessions/${state.sessionId}/analyze` with `{ render_video: state.render }`.
   - `handleProgress`: trigger `loadResult()` on `['results_ready', 'rendering', 'complete']`; when `update.stage === 'results_ready'` and `!state.render`, keep waiting on `complete` (which arrives milliseconds later) OR switch immediately once `loadResult()` finishes; when `update.status === 'completed'`: if `state.exportingMp4` finished, trigger browser download of `/sessions/${state.sessionId}/video?download=true`.
   - `loadResult()`: fetch `/sessions/${state.sessionId}/result` and `/sessions/${state.sessionId}/overlay` in parallel (`Promise.allSettled` on overlay so old cached sessions without `overlay.json` still work cleanly using server MP4). When `overlay` and a playable source URL (`state.sourceUrl || '/sessions/' + state.sessionId + '/source-video'`) exist, mount `TennisCanvasPlayer` immediately, set `state.livePlayerActive = true`, show `#download-video` button (clicking it triggers direct download if `state.videoReady`, or `POST /sessions/${state.sessionId}/render` with live `%` status on `#result-state` if MP4 hasn't been encoded yet!).
   - Codec error fallback on `#result-video` error event: if `state.livePlayerActive` fails to decode source video locally, destroy `TennisCanvasPlayer`, hide `.live-player-stage` dashboard canvas, and call `POST /sessions/${state.sessionId}/render` (or load existing `/video`) to display server H.264 MP4 transparently.
   - `openWidePlayer()` & `#wide-player` `close`: move `#live-player-stage` (instead of bare `#result-video`) into `#wide-video-host` and back to `#result-video-home`, calling `resize()` so the `<canvas>` overlay re-aligns cleanly at fullscreen size.
4. `web/app_wizard.css`:
   - Style `.live-player-stage` (grid `2fr 1fr` video-viewport + dashboard canvas, responsive inside both `#result-video-home` and `#wide-video-host`), `.live-video-viewport` (`position: relative; min-height: 0`), `#result-overlay-canvas` (`position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none`), `#result-dashboard-canvas` (`width: 100%; height: 100%; display: block`).

- [ ] **Step 4: Run all Node and Python test suites + `ruff check`**

Run:
`node tests/canvas_player_checks.cjs`
`node tests/wizard_upload_checks.cjs`
`node tests/coach_insights_checks.cjs`
`.venv\Scripts\python.exe -m pytest -q tests/unit/test_wall_impact_events.py tests/unit/test_streaming_analyzer.py tests/unit/test_overlay_rendering.py tests/unit/test_app_pipeline.py tests/unit/test_app_api.py tests/unit/test_wall_impact_experiment.py`
`.venv\Scripts\python.exe -m ruff check src tests`
Expected: Every Node check prints `passed`, all pytest tests pass with 0 failures, and ruff exits 0.

- [ ] **Step 5: Commit Task 5**

```bash
git add web/canvas_player.js web/app_modern.html web/app_wizard.js web/app_wizard.css tests/canvas_player_checks.cjs tests/unit/test_app_api.py
git commit -m "feat(wizard): add requestVideoFrameCallback live canvas overlay and dashboard player" -- web/canvas_player.js web/app_modern.html web/app_wizard.js web/app_wizard.css tests/canvas_player_checks.cjs tests/unit/test_app_api.py
```

---

## End-to-End Verification Gate

After all selected tasks finish, run the complete check suite from `tennis-ai-coach`:

```powershell
cd "d:\michal hardisk\development\AI Engineering Course\tennis-ai-coach"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check src tests
node tests/wizard_upload_checks.cjs
node tests/coach_insights_checks.cjs
node tests/canvas_player_checks.cjs
```

## Open Decisions Before Execution

1. **Execution Scope:** Execute **Phase 1 + Phase 2 (Tasks 1–5)** together in sequence, or implement and verify **Phase 1 (Tasks 1–3)** first before starting Phase 2?
2. **MP4 Export Default:** Confirm skipping automatic background MP4 rendering when local playback succeeds and generating MP4 strictly **on-demand** via `POST /sessions/{id}/render` on download click (recommended — saves 12.5–58.6s CPU per run), vs. rendering MP4 in the background after `results_ready`.
