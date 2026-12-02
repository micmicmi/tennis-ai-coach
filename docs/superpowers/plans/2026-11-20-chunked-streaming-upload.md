# Chunked / Streaming Video Upload & Progressive Analysis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `subagent-driven-development` (recommended) or `executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Enable sequential 4 MB chunked video uploads (`PUT /sessions/{id}/upload-chunk`) and progressive frame decoding (`PyAV` + `GrowingFileIO`) so users can calibrate and start analysis immediately after chunk 0 arrives, while remaining chunks continue uploading in the background.

**Architecture:** `SessionStore` maintains an in-memory `UploadState` with a `threading.Condition` per `session_id` alongside the persisted `SessionResponse` fields (`upload_complete`, `uploaded_bytes`, `upload_total_bytes`). `GrowingFileIO` wraps the growing file on disk and blocks `read()`/`seek()` cleanly on `Condition` (supporting both `faststart` progressive decoding and `moov`-at-end MP4 seeks, plus `cancel`, `abort`, and `idle_timeout_s`). `ProgressiveVideoReader` wraps `av.open(GrowingFileIO)` with the same interface as `VideoReader`, and `AnalysisWorker` passes it into `analyze_video(..., video_reader=...)` whenever `not session.upload_complete`. The Wizard (`app_wizard.js`) uploads chunk 0, immediately unlocks calibration and analysis, and continues uploading remaining chunks in the background.

**Tech Stack:** Python 3.11+ (`.venv\Scripts\python.exe`), `PyAV` (`av>=14.0`), FastAPI, Pydantic v2, OpenCV (`cv2`), vanilla JS (`web/app_wizard.js`), `pytest`, `ruff`, Node.js.

**Global Constraints:**
- Always run Python tests/tools via `.venv\Scripts\python.exe` (never bare `python`, which lacks `av`).
- Keep `/classic` (`web/app.html`, `web/app.js`) and `POST /sessions/{id}/upload` 100% backward compatible.
- Git root is the parent directory of `tennis-ai-coach`; always scope `git add` / `git commit` to `tennis-ai-coach` files only.
- Run `ruff check` on modified Python files before committing each task.

**Review Focus:**
- No lock-inversion or deadlock between `SessionStore._lock` and `UploadState.condition` (`condition` waits must never hold `SessionStore._lock`).
- `GrowingFileIO` never reads past `bytes_written` and wakes immediately on `cancel_event`, `abort`, or `idle_timeout_s`.
- `ProgressiveVideoReader` handles both `faststart` and `moov`-at-end MP4s cleanly.
- `AnalysisWorker` cleans up `ProgressiveVideoReader` in `finally` and validates `(reader.width, reader.height)` against `calibration.json`.

---

### Task 1: `GrowingFileIO` and `ProgressiveVideoReader`

**Files:**
- Modify: `src/tennis_ai_coach/video/io.py`
- Modify: `src/tennis_ai_coach/video/__init__.py`
- Create: `tests/unit/test_progressive_video_reader.py`

- [ ] **Step 1: Write the failing unit tests for `GrowingFileIO` and `ProgressiveVideoReader`**

Create `tests/unit/test_progressive_video_reader.py` covering:
1. `test_progressive_reader_faststart_streams_concurrently`: Write a short synthetic MP4 via `VideoWriter` (`+faststart`), copy it byte-chunk-by-chunk from a background thread into a growing file while `ProgressiveVideoReader` decodes all frames concurrently; verify exact frame count, `width`, `height`, `fps`, and BGR frame shapes.
2. `test_progressive_reader_moov_at_end_waits_for_final_chunk`: Write a short MP4 using `av.open` *without* `faststart` (so `moov` is at EOF); start `ProgressiveVideoReader` after only the first 10 KB are written, delay the remaining chunks by 0.15s in a background thread, and verify `ProgressiveVideoReader` waits cleanly without error and decodes all frames.
3. `test_growing_file_io_aborted_wakes_blocked_reader`: Start reading at EOF when `complete=False`; call `notify_all()` with `aborted=True`; verify `UploadAbortedError` is raised promptly (<0.5s).
4. `test_growing_file_io_cancel_event_wakes_blocked_reader`: Start reading at EOF when `complete=False`; set `cancel_event.set()`; verify `UploadStreamCancelled` is raised promptly (<1.0s).
5. `test_growing_file_io_idle_timeout_raises_timeout_error`: Use `idle_timeout_s=0.15` on a stalled upload; verify `UploadTimeoutError` is raised.

- [ ] **Step 2: Run the new test file to confirm it fails (symbols don't exist yet)**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_progressive_video_reader.py -v`
Expected: `ImportError` for `ProgressiveVideoReader` / `GrowingFileIO`.

- [ ] **Step 3: Implement `GrowingFileIO` and `ProgressiveVideoReader` in `src/tennis_ai_coach/video/io.py` and export in `video/__init__.py`**

In `src/tennis_ai_coach/video/io.py`:
- Add `UploadWaitError(RuntimeError)`, `UploadAbortedError(UploadWaitError)`, `UploadTimeoutError(UploadWaitError)`, `UploadStreamCancelled(RuntimeError)`.
- Define `UploadStateSnapshot` (NamedTuple or dataclass: `bytes_written: int`, `total_bytes: int | None`, `complete: bool`, `aborted: bool`, `error_message: str | None`, `last_activity_at: float`).
- Implement `GrowingFileIO(io.RawIOBase)`:
  - `readable() -> True`, `seekable() -> True`, `writable() -> False`.
  - `_wait_until(min_bytes: int | None = None, wait_complete: bool = False) -> UploadStateSnapshot`: acquires `self._condition`, loops checking `cancel_event`, `aborted`, `idle_timeout_s`, and `condition.wait(timeout=0.25)` until satisfied.
  - `readinto(b)` and `read(size=-1)`: wait for `self._pos + 1` if `self._pos >= snap.bytes_written and not snap.complete`; return `0` / `b""` at EOF when `complete`; otherwise seek underlying `self._fh` to `self._pos` and read at most `min(requested, snap.bytes_written - self._pos)`.
  - `seek(offset, whence=io.SEEK_SET)`: support `SEEK_SET`, `SEEK_CUR`, `SEEK_END` (using `snap.total_bytes` if known, else waiting for `wait_complete=True`). If `target > snap.bytes_written and not snap.complete`, wait for `min_bytes=target` (or `complete` if `target` is past actual EOF). Update `self._pos = target`.
  - `close()`: closes `self._fh` and calls `super().close()`.
- Implement `ProgressiveVideoReader`:
  - Opens `GrowingFileIO` and `av.open(self._bio, mode="r")`, inspects `self._container.streams.video[0]`.
  - Exposes `.fps` (from `stream.average_rate or stream.guessed_rate or 30.0`), `.width`, `.height`, `.frame_count` (`int(stream.frames or 0)`).
  - `frames(max_frames: int | None = None) -> Iterator[tuple[int, np.ndarray]]`: iterates `self._container.decode(video=0)` yielding `(index, frame.to_ndarray(format="bgr24"))`.
  - `close()`: closes `self._container` and `self._bio`.
- Export `ProgressiveVideoReader`, `GrowingFileIO`, `UploadStateSnapshot`, `UploadWaitError`, `UploadAbortedError`, `UploadTimeoutError`, `UploadStreamCancelled` in `src/tennis_ai_coach/video/__init__.py`.

- [ ] **Step 4: Run unit tests and ruff check**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_progressive_video_reader.py -v`
`.venv\Scripts\python.exe -m ruff check src/tennis_ai_coach/video/io.py src/tennis_ai_coach/video/__init__.py tests/unit/test_progressive_video_reader.py`
Expected: All 5 tests pass, 0 ruff issues.

- [ ] **Step 5: Commit Task 1**

```bash
git add src/tennis_ai_coach/video/io.py src/tennis_ai_coach/video/__init__.py tests/unit/test_progressive_video_reader.py
git commit -m "feat(video): add GrowingFileIO and ProgressiveVideoReader" -- src/tennis_ai_coach/video/io.py src/tennis_ai_coach/video/__init__.py tests/unit/test_progressive_video_reader.py
```

---

### Task 2: `SessionStore` Upload Coordination + Chunked Upload & Abort API

**Files:**
- Modify: `src/tennis_ai_coach/api/schemas.py`
- Modify: `src/tennis_ai_coach/api/store.py`
- Modify: `src/tennis_ai_coach/api/app.py`
- Modify: `tests/unit/test_app_api.py`

- [ ] **Step 1: Write failing API tests in `tests/unit/test_app_api.py`**

Add tests covering:
1. `test_chunked_upload_sequential_and_calibration_before_complete`: Create session, upload chunk 0 (`offset=0`) of a valid video, verify `video_uploaded=True`, `upload_complete=False`, `uploaded_bytes=len(chunk0)`, `upload_total_bytes=total`; save calibration before remaining chunks arrive; upload remaining chunk(s) and verify `upload_complete=True` and `status == "ready"`.
2. `test_chunked_upload_validation_errors`:
   - `415` on unsupported extension in `X-Upload-Filename`.
   - `413` when `X-Upload-Total-Size` > `MAX_UPLOAD_BYTES` or single chunk > `16 MB`.
   - `409` on out-of-order `X-Upload-Offset` != `uploaded_bytes`.
   - `409` when `offset=0` on a session that already has a completed video.
3. `test_delete_upload_aborts_and_resets_partial_upload`: Upload chunk 0, call `DELETE /sessions/{id}/upload`, verify `video_uploaded=False`, `upload_complete=False`, `uploaded_bytes=0`, and partial file removed from disk when no job is running.
4. `test_calibration_allows_unreadable_partial_moov_at_end_upload`: Create a `moov`-at-end MP4, upload only chunk 0 (where `cv2.VideoCapture` reports `0x0`), call `POST /sessions/{id}/calibration` with valid `(width, height)`, verify HTTP `200` and `calibration_complete=True`.

- [ ] **Step 2: Run the new tests to confirm failure**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_app_api.py -k "chunked_upload or delete_upload or partial_moov" -v`
Expected: 404/405/AttributeError failures.

- [ ] **Step 3: Implement schemas, `SessionStore` `UploadState`, and FastAPI routes**

1. **`src/tennis_ai_coach/api/schemas.py`**:
   Add to `SessionResponse`:
   ```python
   upload_complete: bool = False
   uploaded_bytes: int = 0
   upload_total_bytes: int | None = None
   ```
2. **`src/tennis_ai_coach/api/store.py`**:
   - Add `UploadState` class holding `condition: threading.Condition`, `bytes_written`, `total_bytes`, `complete`, `aborted`, `error_message`, `last_activity_at`, and `snapshot() -> UploadStateSnapshot`.
   - In `SessionStore.__init__`: add `self._uploads: dict[str, UploadState] = {}`.
   - Add helper methods:
     - `get_upload_state(session_id: str) -> UploadState`: returns existing `UploadState` or initializes one from `session.json` (`complete=session.upload_complete`, `bytes_written=session.uploaded_bytes or session.video_size_bytes or 0`, `total_bytes=session.upload_total_bytes or session.video_size_bytes`).
     - `mark_upload_complete(session_id: str, total_bytes: int) -> None`: updates `UploadState` (under `state.condition`, outside `self._lock` or without waiting) and `notify_all()`.
     - `abort_upload(session_id: str, reason: str = "Upload aborted by client") -> UploadState`: sets `state.aborted = True`, `state.error_message = reason`, `state.condition.notify_all()`.
   - Note: keep `UploadState.condition` acquisition **separate** from `SessionStore._lock` to avoid lock ordering issues.
3. **`src/tennis_ai_coach/api/app.py`**:
   - Add `MAX_CHUNK_BYTES = 16 * 1024 * 1024`.
   - In `upload_video` (`POST /sessions/{session_id}/upload`): update `store.update(..., video_uploaded=True, upload_complete=True, uploaded_bytes=received, upload_total_bytes=received, video_size_bytes=received)` and `store.mark_upload_complete(session_id, received)`.
   - Add `PUT /sessions/{session_id}/upload-chunk`:
     - Parse & validate `X-Upload-Offset`, `X-Upload-Total-Size`, `X-Upload-Filename`.
     - Read raw body (reject empty or `> MAX_CHUNK_BYTES`).
     - Handle `offset == 0` (create/truncate partial file if no active completed video/job) and `offset > 0` (verify sequential `offset == state.bytes_written` and `total_size == state.total_bytes`, else `409`).
     - Write & `flush()` bytes, update `UploadState` + `notify_all()`, update `SessionStore`, and call `store.mark_ready_if_possible(session_id)`.
   - Add `DELETE /sessions/{session_id}/upload`:
     - Call `store.abort_upload(session_id)`.
     - If `not worker.is_active(session_id)` (add `is_active(session_id: str) -> bool` on `AnalysisWorker`), unlink partial `video.*` and reset `video_uploaded=False, upload_complete=False, uploaded_bytes=0, upload_total_bytes=None, video_size_bytes=None`.
     - Return `store.get(session_id)`.
   - In `save_calibration`: if `cv2.VideoCapture` yields `width == 0 or height == 0`: raise `422` if `session.upload_complete` is `True`, otherwise accept `(payload.frame_width, payload.frame_height)` and let `AnalysisWorker` cross-check once `ProgressiveVideoReader` opens the container.

- [ ] **Step 4: Run `tests/unit/test_app_api.py` and `ruff check`**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_app_api.py -v`
`.venv\Scripts\python.exe -m ruff check src/tennis_ai_coach/api/schemas.py src/tennis_ai_coach/api/store.py src/tennis_ai_coach/api/app.py src/tennis_ai_coach/api/worker.py tests/unit/test_app_api.py`
Expected: All tests pass, 0 ruff issues.

- [ ] **Step 5: Commit Task 2**

```bash
git add src/tennis_ai_coach/api/schemas.py src/tennis_ai_coach/api/store.py src/tennis_ai_coach/api/app.py src/tennis_ai_coach/api/worker.py tests/unit/test_app_api.py
git commit -m "feat(api): add chunked upload and upload abort endpoints" -- src/tennis_ai_coach/api/schemas.py src/tennis_ai_coach/api/store.py src/tennis_ai_coach/api/app.py src/tennis_ai_coach/api/worker.py tests/unit/test_app_api.py
```

---

### Task 3: `pipeline.py` & `AnalysisWorker` Progressive Reader Integration

**Files:**
- Modify: `src/tennis_ai_coach/pipeline.py`
- Modify: `src/tennis_ai_coach/api/worker.py`
- Modify: `tests/unit/test_app_api.py`

- [ ] **Step 1: Write failing integration tests in `tests/unit/test_app_api.py`**

Add tests covering:
1. `test_analysis_starts_after_first_chunk_and_completes_as_chunks_arrive`:
   - Generate a small valid MP4 (e.g., 12 frames).
   - Upload chunk 0 via `PUT /upload-chunk`, save calibration, and call `POST /sessions/{id}/analyze` immediately while `upload_complete=False`.
   - From a background thread, feed the remaining chunk(s) after a short delay (0.1s).
   - Poll session until `completed` (using fake/stub detector & pose as in existing `test_app_api.py` tests) and verify `result` has `analyzed_frames == 12`.
2. `test_delete_upload_mid_analysis_fails_job_cleanly`:
   - Start analysis after chunk 0 on a multi-chunk `moov`-at-end or incomplete video.
   - Call `DELETE /sessions/{id}/upload` while worker is blocked waiting for chunk 1.
   - Verify worker exits promptly with `status == "failed"` and `error.code == "UploadAbortedError"`.
3. `test_calibration_dimension_mismatch_after_moov_arrives_fails_job`:
   - Upload chunk 0 of a `moov`-at-end MP4, save calibration with mismatched dimensions (e.g., `640x480` when video is `320x240`), start analysis, upload remaining chunks, and verify job fails with clear `ValueError` message.

- [ ] **Step 2: Run the new tests to confirm failure**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_app_api.py -k "starts_after_first_chunk or mid_analysis or dimension_mismatch_after_moov" -v`
Expected: Failures because `AnalysisWorker` / `pipeline.py` still use `VideoReader(video_path)` unconditionally.

- [ ] **Step 3: Wire `ProgressiveVideoReader` into `pipeline.py` and `AnalysisWorker`**

1. **`src/tennis_ai_coach/pipeline.py`**:
   - Add optional keyword parameter `video_reader: VideoReader | ProgressiveVideoReader | None = None` to `analyze_video(...)`.
   - When `video_reader is not None`, use it directly (`owns_reader = False`) instead of opening `VideoReader(video_path)`, and only close `reader` in `finally` if `owns_reader` is `True`.
   - Ensure `total_frames = min(reader.frame_count, max_frames) if max_frames and reader.frame_count else (max_frames or reader.frame_count or 0)` works cleanly when `reader.frame_count == 0`.
2. **`src/tennis_ai_coach/api/worker.py`**:
   - In `_run`:
     - `reader: ProgressiveVideoReader | None = None`
     - If `not session.upload_complete`:
       - `upload_state = self.store.get_upload_state(session_id)`
       - `reader = ProgressiveVideoReader(video_path, upload_state.condition, upload_state.snapshot, cancel_event=cancel)`
       - Verify `(reader.width, reader.height) == wall.frame_size` (else raise `ValueError(f"Calibration is {wall.frame_size[0]}x{wall.frame_size[1]}, but the video is {reader.width}x{reader.height}")`).
     - In `on_progress` when `stage == "analysis"` and `total == 0`:
       - Compute fallback ratio from `upload_state.snapshot()` (`bytes_written / total_bytes` if `total_bytes`, else `min(0.95, current / (current + 120))`) capped so `percent` stays in `[5.0, 64.0]`.
     - Pass `video_reader=reader` to `analyze_video(...)`.
     - Catch `UploadStreamCancelled` alongside `AnalysisCancelled` -> `SessionStatus.CANCELLED`.
     - Catch `UploadWaitError` (and general `Exception`) -> `SessionStatus.FAILED`.
     - In `finally`: close `reader` if not `None`.

- [ ] **Step 4: Run full `tests/unit/test_app_api.py` and `tests/unit/test_app_pipeline.py` + `ruff check`**

Run:
`.venv\Scripts\python.exe -m pytest tests/unit/test_app_api.py tests/unit/test_app_pipeline.py tests/unit/test_progressive_video_reader.py -v`
`.venv\Scripts\python.exe -m ruff check src/tennis_ai_coach/pipeline.py src/tennis_ai_coach/api/worker.py tests/unit/test_app_api.py`
Expected: All tests pass, 0 ruff issues.

- [ ] **Step 5: Commit Task 3**

```bash
git add src/tennis_ai_coach/pipeline.py src/tennis_ai_coach/api/worker.py tests/unit/test_app_api.py
git commit -m "feat(worker): stream progressive uploads into analyze_video" -- src/tennis_ai_coach/pipeline.py src/tennis_ai_coach/api/worker.py tests/unit/test_app_api.py
```

---

### Task 4: Wizard Background Chunked Upload UI

**Files:**
- Modify: `web/app_modern.html`
- Modify: `web/app_wizard.css`
- Modify: `web/app_wizard.js`
- Create: `tests/wizard_upload_checks.cjs`

- [ ] **Step 1: Add unit checks for Wizard chunk/progress formatting in `tests/wizard_upload_checks.cjs`**

Create `tests/wizard_upload_checks.cjs` (matching `tests/coach_insights_checks.cjs` style) testing `formatBackgroundUploadStatus(uploadedBytes, totalBytes, uploadComplete, uploadError)`:
- Returns `""` when `uploadComplete === true` or `!totalBytes`.
- Returns Hebrew status string with percentage and MB progress (e.g. `"מעלה וידאו ברקע: 50% (20.0 / 40.0 MB)"`) when uploading in background.
- Returns Hebrew error notice if `uploadError` is set.

Run `node tests/wizard_upload_checks.cjs` to confirm it fails before implementation.

- [ ] **Step 2: Update `web/app_modern.html` and `web/app_wizard.css`**

- In `web/app_modern.html`: add `<p id="bg-upload-status" class="live-status" hidden></p>` inside Step 3 (`#step-3` calibration status area) and/or Step 4 (`#step-4` below `#live-shot-status`)—or a single shared `#bg-upload-status` in Step 4 + status text in `#calibration-status` for Step 3. Putting `#bg-upload-status` in Step 4 right under `#live-shot-status` keeps Step 3 clean (`#calibration-status` already updates there!).
- Ensure any styling fits `.live-status` in `web/app_wizard.css` cleanly.

- [ ] **Step 3: Implement chunked background upload in `web/app_wizard.js`**

- Export/attach pure helper `formatBackgroundUploadStatus` (also `module.exports` guarded if run under Node, or keep testable via `window` / `globalThis` like `app_insights.js`).
- Add `CHUNK_SIZE = 4 * 1024 * 1024` constant and `state.uploadComplete`, `state.uploadedBytes`, `state.uploadTotalBytes`, `state.uploadController`, `state.uploadPromise`.
- Refactor `upload()`:
  - Sends chunk 0 (`file.slice(0, CHUNK_SIZE)`) via `PUT /sessions/${state.sessionId}/upload-chunk` with `X-Upload-Offset: 0`, `X-Upload-Total-Size: file.size`, `X-Upload-Filename: file.name`.
  - On chunk 0 success: sets `state.uploaded = true`, `state.uploadComplete = session.upload_complete`, `state.uploadedBytes = session.uploaded_bytes`, `state.uploadTotalBytes = file.size`, `state.maxStep = 3`, `go(3, true)`, and if `!state.uploadComplete` launches `continueChunkedUpload(file, session.uploaded_bytes, controller, generation)` in the background without `await`ing it!
  - `continueChunkedUpload(...)`: loops `offset < file.size`, slicing `CHUNK_SIZE`, retrying transient network/5xx errors up to 3 times (`500ms`, `1000ms`, `2000ms`), updating `#calibration-status` and `#bg-upload-status` via `renderBackgroundUploadStatus()`. On final chunk, sets `state.uploadComplete = true`, clears `#bg-upload-status`, updates `#calibration-status` if on Step 3, and calls `persist()`.
  - On unrecoverable error (not `AbortError`): marks `state.uploadError`, updates `#bg-upload-status` / message, and sends `DELETE /sessions/${state.sessionId}/upload`.
- Update `cancel()`, `reset()`, and `window.addEventListener('beforeunload', ...)` to abort `state.uploadController` and send `DELETE /sessions/${state.sessionId}/upload` (`keepalive: true` on `beforeunload`) if `!state.uploadComplete && state.uploaded`.
- Update `restore()`: if `session.video_uploaded && !session.upload_complete`, treat as interrupted partial upload (inform user to re-select the local file or start a new session, rather than pretending the full file is ready).

- [ ] **Step 4: Run JS checks and full Python test suite**

Run:
`node tests/wizard_upload_checks.cjs`
`node tests/coach_insights_checks.cjs`
`.venv\Scripts\python.exe -m pytest`
Expected: Both Node checks pass, full pytest suite passes with 0 failures.

- [ ] **Step 5: Commit Task 4**

```bash
git add web/app_modern.html web/app_wizard.css web/app_wizard.js tests/wizard_upload_checks.cjs
git commit -m "feat(wizard): upload video chunks in background during calibration and analysis" -- web/app_modern.html web/app_wizard.css web/app_wizard.js tests/wizard_upload_checks.cjs
```
