# Sub-project 2 Design Spec: Chunked / Streaming Video Upload & Progressive Analysis

**Date:** 2026-11-20  
**Status:** Draft for User Review  
**Scope:** Backend chunked upload API, `PyAV`-backed `ProgressiveVideoReader` (`GrowingFileIO`), `AnalysisWorker` / `pipeline.py` integration, and Wizard (`app_modern.html` / `app_wizard.js`) background-chunked upload flow.

---

## 1. Goal & Background

Currently, `POST /sessions/{id}/upload` buffers the entire video upload to disk before the session becomes `video_uploaded=True`, preventing the user from calibrating or starting analysis until 100% of the file has transferred. For large tennis practice videos, this adds avoidable waiting time before `RoboflowCloudDetector`, `MediaPipePoseEstimator`, and `StreamingSessionAnalyzer` can begin processing early frames.

This design enables **progressive upload + analysis**:
1. As soon as the user selects a video in Step 1 of the Wizard (`/`), the client begins uploading it in 4 MB sequential chunks (`PUT /sessions/{id}/upload-chunk`).
2. Once the first chunk is written (`offset == 0`), the session is marked `video_uploaded=True` and the user can immediately proceed through Step 2/3 wall calibration (using the browser's local `<video>` frame preview) without waiting for the rest of the upload.
3. When the user clicks **"שמירת כיול והמשך"** in Step 3, `POST /sessions/{id}/analyze` starts `AnalysisWorker` immediately—even while the remaining chunks are still uploading in the background.
4. `ProgressiveVideoReader` (backed by `PyAV` + `GrowingFileIO`) decodes frames progressively as chunks arrive for `faststart` MP4/MOV/AVI files, and transparently blocks until the `moov` atom arrives for `moov`-at-end MP4s.
5. The classic UI (`/classic`) and `POST /sessions/{id}/upload` remain 100% backward compatible.

---

## 2. Architecture & Data Flow

```text
Browser (Wizard)                          FastAPI + SessionStore                     AnalysisWorker
─────────────────                         ──────────────────────                     ──────────────
1. Select video file
   ├─ Extract local frame (<video>)
   └─ PUT /upload-chunk (0..4MB) ───────► Create video.<ext>, set video_uploaded=True
                                          Notify UploadState.condition
2. User calibrates wall (Step 2/3)
   └─ Background loop sends chunks 4..N   Append & flush chunks, notify condition

3. Click "שמירת כיול והמשך"
   ├─ POST /calibration ────────────────► Save calibration.json (skip strict cv2 size
   │                                      check if header unreadable & !upload_complete)
   └─ POST /analyze ────────────────────► Enqueue job ─────────────────────────────► Open ProgressiveVideoReader
                                                                                      (av.open(GrowingFileIO))
                                                                                      ├─ faststart: decode & analyze
                                                                                      │  chunks as they arrive
                                                                                      └─ moov-at-end: wait cleanly
                                                                                         until final chunk arrives
4. Step 4 (Live Progress)
   ├─ SSE /events ◄────────────────────── LiveShotEvent + progress ◄────────────────── StreamingSessionAnalyzer
   └─ Background chunks finish ─────────► upload_complete=True, notify EOF ──────────► Finish scan -> render -> done
```

---

## 3. Backend Components

### 3.1 `SessionStore` & `schemas.py` (`src/tennis_ai_coach/api/schemas.py`, `store.py`)

Add optional upload-tracking fields to `SessionResponse` (with defaults so existing `session.json` files deserialize cleanly):
- `upload_complete: bool = False`
- `uploaded_bytes: int = 0`
- `upload_total_bytes: int | None = None`

Add an in-memory `UploadState` registry inside `SessionStore` (keyed by `session_id`, protected by `threading.Condition`):
- `bytes_written: int`
- `total_bytes: int | None`
- `complete: bool`
- `aborted: bool`
- `error_message: str | None`
- `last_activity_at: float` (monotonic timestamp, updated on every chunk write)
- `condition: threading.Condition`

Behavior:
- `POST /sessions/{id}/upload` (legacy single-shot) sets `video_uploaded=True`, `upload_complete=True`, `uploaded_bytes=received`, `upload_total_bytes=received`, and marks any `UploadState` complete.
- `mark_ready_if_possible(session_id)` continues to mark `SessionStatus.READY` whenever `data.video_uploaded and data.calibration_complete` (so analysis can start while `upload_complete=False`).
- `store.get_upload_state(session_id)` returns the `UploadState` (or creates a completed one if `session.upload_complete` is already `True` on disk, e.g., after process restart).

### 3.2 Chunked Upload & Abort Endpoints (`src/tennis_ai_coach/api/app.py`)

#### `PUT /sessions/{session_id}/upload-chunk`
- **Headers:**
  - `X-Upload-Offset`: non-negative integer byte offset (`0` for first chunk).
  - `X-Upload-Total-Size`: positive integer total file size in bytes (must be `<= MAX_UPLOAD_BYTES`, else `413`).
  - `X-Upload-Filename`: original filename; suffix validated against `ALLOWED_EXTENSIONS` (`.mp4`, `.mov`, `.m4v`, `.avi`, else `415`).
- **Body:** Raw binary chunk stream (enforced max chunk size `16 MB` per request, `413` if exceeded; empty chunk rejected with `400`).
- **Sequential & State Validation:**
  - If `offset == 0`:
    - If `store.video_path(session_id)` already exists and `session.upload_complete` is `True`, return `409 Conflict` ("This session already has a video").
    - If `offset == 0` and an incomplete partial file exists from a prior aborted/stale attempt with no active job, replace it cleanly.
    - Open target `paths["input"] / f"video{extension}"` and write chunk 0, flush to OS (`f.flush()`).
    - Set `video_uploaded=True`, `uploaded_bytes=len(chunk)`, `upload_total_bytes=total_size`, `upload_complete=(len(chunk) == total_size)`, and call `store.mark_ready_if_possible(session_id)`.
  - If `offset > 0`:
    - Require existing `UploadState` with `not state.aborted` and `not state.complete`.
    - Require `offset == state.bytes_written` and `total_size == state.total_bytes` (else return `409 Conflict` with detail including expected `bytes_written`).
    - Reject if `offset + len(chunk) > total_size` (`400 Bad Request`).
    - Append chunk to `video{extension}`, `f.flush()`, update `state.bytes_written += len(chunk)`, `state.last_activity_at = time.monotonic()`.
    - If `state.bytes_written == state.total_bytes`, set `state.complete = True`, `upload_complete=True`.
    - Notify `state.condition.notify_all()` on every chunk.
- **Response:** `SessionResponse` (`200 OK`).

#### `DELETE /sessions/{session_id}/upload`
- Marks `state.aborted = True`, `state.error_message = "Upload aborted by client"`, and calls `state.condition.notify_all()` to immediately wake any blocked reader in `AnalysisWorker`.
- If no analysis job is actively reading the file, deletes the partial `video.*` file and resets `video_uploaded=False`, `uploaded_bytes=0`, `upload_total_bytes=None`, `upload_complete=False`. If a worker job is running, the worker catches `UploadAbortedError`, closes its reader, cleans up or marks the session `FAILED`, and releases the executor slot.
- **Response:** `SessionResponse` (`200 OK`).

#### Calibration Validation (`POST /sessions/{session_id}/calibration`)
- Currently `save_calibration` opens `cv2.VideoCapture(str(video_path))` and requires exact `(width, height)` match.
- When `not session.upload_complete`, `cv2.VideoCapture` may report `0x0` (for example on a `moov`-at-end MP4 whose header has not arrived yet).
- Rule:
  - Attempt `cv2.VideoCapture(str(video_path))` as today.
  - If `width > 0 and height > 0`, enforce exact `(payload.frame_width, payload.frame_height) == (width, height)` (`422` on mismatch).
  - If `width == 0 or height == 0`:
    - If `session.upload_complete` is `True`, return `422` (unreadable video).
    - If `session.upload_complete` is `False`, allow calibration to save using `(payload.frame_width, payload.frame_height)` (already validated `> 0` by `CalibrationRequest` + `WallHomography.validate_for_frame`).
  - `AnalysisWorker._run` will cross-check `(reader.width, reader.height)` against `calibration.json` once `ProgressiveVideoReader` opens the container, failing cleanly with a clear error if they differ.

### 3.3 `GrowingFileIO` & `ProgressiveVideoReader` (`src/tennis_ai_coach/video/io.py`)

Create two focused, framework-agnostic classes in `video/io.py`:

- **`UploadWaitError(RuntimeError)`** (with subclasses `UploadAbortedError`, `UploadTimeoutError`) and **`UploadStreamCancelled(RuntimeError)`** (or reuse a cancel callback/event).
- **`GrowingFileIO(io.RawIOBase)`**:
  - Initialized with `path: Path`, `condition: threading.Condition`, `get_state: Callable[[], tuple[int, int | None, bool, bool, str | None, float]]` (returns `(bytes_written, total_bytes, complete, aborted, error_msg, last_activity_at)`), `cancel_event: threading.Event | None = None`, `idle_timeout_s: float = 120.0`.
  - Holds its own open binary file handle `open(path, "rb")` and tracks logical cursor `self._pos = 0`.
  - `_wait_for_bytes(min_pos: int) -> tuple[int, bool]`:
    - Under `condition`: loops while `bytes_written < min_pos` and `not complete` and `not aborted`:
      - If `cancel_event is not None and cancel_event.is_set()`: raises `UploadStreamCancelled`.
      - If `time.monotonic() - last_activity_at > idle_timeout_s`: raises `UploadTimeoutError("Chunk upload stalled")`.
      - `condition.wait(timeout=0.5)`
    - If `aborted`: raises `UploadAbortedError(error_msg or "Upload aborted")`.
    - Returns `(bytes_written, complete)`.
  - `readinto(b)` / `read(size=-1)`:
    - Waits via `_wait_for_bytes(self._pos + 1)` when `self._pos >= bytes_written` and `not complete`.
    - If `self._pos >= bytes_written` and `complete`, returns `0` / `b""` (EOF).
    - Reads at most `min(requested, bytes_written - self._pos)` so FFmpeg/PyAV never observes a torn/unflushed tail.
  - `seek(offset, whence=io.SEEK_SET)`:
    - `SEEK_SET`: `target = offset`.
    - `SEEK_CUR`: `target = self._pos + offset`.
    - `SEEK_END`: if `total_bytes is not None`, `target = total_bytes + offset`; otherwise waits until `complete` so `bytes_written` is final, then `target = bytes_written + offset`.
    - Clamps `target >= 0` (`ValueError` if negative).
    - If `target > bytes_written` and `not complete`: waits via `_wait_for_bytes(target)` so `moov`-at-end MP4 seeks block transparently until the trailing bytes arrive.
    - Updates `self._pos = target` and seeks the underlying file handle (capped to `bytes_written` when `target == bytes_written`).
- **`ProgressiveVideoReader`**:
  - Same public surface as `VideoReader`: `.fps`, `.width`, `.height`, `.frame_count`, `.frames(max_frames=None)`, `.close()`.
  - Opens `av.open(GrowingFileIO(...), mode="r")` lazily or on `__init__` (if `moov` is at the end, `av.open` blocks inside `GrowingFileIO.seek`/`read` until the final chunk arrives, then immediately returns valid stream metadata).
  - Decodes video stream frames via `container.decode(video=0)` and converts to BGR numpy arrays via `frame.to_ndarray(format="bgr24")`.
  - `frame_count`: `int(stream.frames or 0)` (note: may be `0` for streams without header frame count; `pipeline.py` handles `0` gracefully).

### 3.4 `pipeline.py` & `AnalysisWorker` (`src/tennis_ai_coach/pipeline.py`, `api/worker.py`)

- **`analyze_video(..., video_reader: VideoReader | ProgressiveVideoReader | None = None)`**:
  - Add optional `video_reader` parameter (defaults to `None`, preserving `VideoReader(video_path)` for all existing callers).
  - Ownership rule: if `video_reader` is passed in by `AnalysisWorker`, `analyze_video` uses it for the analysis pass and does **not** close `video_path` prematurely; if `video_reader` is `None`, `analyze_video` creates and closes `VideoReader(video_path)` as before.
  - When `reader.frame_count == 0` (unknown total frames in a growing stream), `pipeline.py` passes `total = 0` (or `max_frames`) to `progress_callback("analysis", frame_idx + 1, total, ...)`.
  - Note on `render_video=True`: rendering happens in `pipeline.py` *after* the analysis loop completes (which only happens after `ProgressiveVideoReader` hits EOF, meaning `upload_complete` is `True`). Rendering therefore opens the complete file on disk with `VideoReader(video_path)` as usual.
- **`AnalysisWorker._run`**:
  - Checks `session.upload_complete`:
    - If `True`: opens normal `VideoReader(video_path)` (or lets `analyze_video` open it).
    - If `False`: opens `ProgressiveVideoReader` backed by `self.store.get_upload_state(session_id)` and `cancel_event`.
  - Validates `(reader.width, reader.height)` against `wall.frame_size` (from `calibration.json`); if mismatched, raises `ValueError` with a clear calibration-dimension mismatch message.
  - Progress calculation in `on_progress` when `stage == "analysis"` and `total == 0`:
    - Compute a monotonic fallback ratio using `upload_state.bytes_written / upload_state.total_bytes` (or asymptotic curve on `current` frames) capped at `64.0%`, jumping to `65.0%` when `stage == "events"` begins.
  - Catches `UploadStreamCancelled` -> transitions to `SessionStatus.CANCELLED`; catches `UploadAbortedError` / `UploadTimeoutError` -> transitions to `SessionStatus.FAILED` with clear `JobError` message.

---

## 4. Frontend Wizard Flow (`web/app_modern.html`, `web/app_wizard.js`, `web/app_wizard.css`)

- **Chunked Uploader (`CHUNK_SIZE = 4 * 1024 * 1024`)**:
  - In `upload()` (`web/app_wizard.js`):
    - Stores `state.uploadAbortController = new AbortController()`.
    - Sends chunk 0 (`0 .. min(4MB, file.size)`) via `PUT /sessions/{id}/upload-chunk` with headers `X-Upload-Offset`, `X-Upload-Total-Size`, `X-Upload-Filename`.
    - Once chunk 0 succeeds (`session.video_uploaded === true`), immediately unlocks calibration (`setVideoReady` / advances to Step 2) and spawns an async background loop `continueChunkedUpload()` for chunks `1..N`.
    - Each chunk retries up to 3 times with short exponential backoff (`500ms`, `1000ms`, `2000ms`) on transient network errors (`TypeError` / 5xx). On permanent failure or user abort, sets upload error state and calls `DELETE /sessions/{id}/upload`.
- **Immediate Analysis on Step 3**:
  - Clicking **"שמירת כיול והמשך"** calls `saveCalibration()` -> `startAnalysis()` -> transitions to Step 4 (`#step-4`) regardless of whether `continueChunkedUpload()` is still running.
- **Step 4 Background Upload Indicator**:
  - Add a subtle status line `#bg-upload-status` in Step 4 (hidden when `upload_complete === true` or idle) showing e.g. `"מעלה וידאו ברקע: 42% (18 / 43 MB)"` while chunks are still transferring.
- **Abort / Cleanup**:
  - Clicking "בטל ניתוח" or "התחל מחדש" or `beforeunload` aborts `state.uploadAbortController` and sends `DELETE /sessions/{id}/upload` (`keepalive: true` on `beforeunload`) if an upload is active.
- **Classic UI (`/classic`):** Untouched; continues using `POST /sessions/{id}/upload`.

---

## 5. Edge Cases & Safeguards

1. **`moov`-at-end MP4 files:** `av.open(GrowingFileIO)` seeks to EOF to locate `moov`. `GrowingFileIO.seek()` blocks on `Condition` until the final chunk is flushed, then `av.open` succeeds and decodes all frames cleanly without crashing.
2. **Client tab closed mid-upload without `DELETE`:** `GrowingFileIO` enforces `idle_timeout_s` (default 120s without chunk activity), raising `UploadTimeoutError` so the single-worker `ThreadPoolExecutor` is never deadlocked indefinitely.
3. **Session restore (`restore()`) after page reload:** If `session.video_uploaded && !session.upload_complete` and the client no longer holds the `File` object in memory, the Wizard informs the user that the previous partial upload was interrupted and lets them re-select the video or start a fresh session.
4. **Concurrency & Locking:** `UploadState.condition` is separate from `SessionStore._lock` so slow disk/network I/O or waiting readers never hold `SessionStore._lock`.

---

## 6. Testing Plan

1. **Unit tests (`tests/unit/test_progressive_video_reader.py`):**
   - `faststart` MP4 generated via `VideoWriter` (which uses `+faststart`): feed chunks from a background thread with small delays while `ProgressiveVideoReader` decodes all frames concurrently; verify exact frame count, dimensions, FPS, and pixel parity with `VideoReader`.
   - `moov`-at-end MP4 (written via `av.open` without `faststart`): verify `ProgressiveVideoReader` waits cleanly until the final chunk arrives and decodes all frames with zero errors.
   - `aborted` state and `cancel_event.set()` immediately unblock a waiting `read()`/`seek()` with `UploadAbortedError` / `UploadStreamCancelled`.
   - `idle_timeout_s` triggers `UploadTimeoutError` when chunk writer stalls.
2. **API & Worker integration tests (`tests/unit/test_app_api.py`):**
   - `PUT /sessions/{id}/upload-chunk`: sequential append, `409` on wrong offset, `413` on oversized chunk/file, `415` on invalid extension.
   - Start calibration + `POST /sessions/{id}/analyze` after chunk 0 only; feed remaining chunks asynchronously while worker runs; verify job reaches `completed` with full result.
   - `DELETE /sessions/{id}/upload` mid-stream aborts active worker cleanly with `failed` status.
   - Calibration dimension mismatch discovered after `moov` arrives fails job cleanly.
   - Legacy `POST /sessions/{id}/upload` tests continue passing unchanged.
