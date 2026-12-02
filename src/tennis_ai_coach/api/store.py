# מטרת הקובץ: שמירת מצב הסשנים וקישורו לקבצים ולתוצרים המקומיים.
"""Thread-safe filesystem-backed store for uploaded sessions and outputs."""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from threading import Condition, RLock
from uuid import UUID, uuid4

from tennis_ai_coach.api.schemas import JobProgress, SessionCreate, SessionResponse, SessionStatus
from tennis_ai_coach.video import UploadStateSnapshot


class SessionNotFound(KeyError):
    """Raised when a requested session ID is invalid or missing on disk."""


class UploadState:
    """In-memory upload coordination state for progressive chunked readers."""

    def __init__(
        self,
        *,
        bytes_written: int = 0,
        total_bytes: int | None = None,
        complete: bool = False,
        aborted: bool = False,
        error_message: str | None = None,
    ) -> None:
        self.condition = Condition()
        self.bytes_written = bytes_written
        self.total_bytes = total_bytes
        self.complete = complete
        self.aborted = aborted
        self.error_message = error_message
        self.last_activity_at = time.monotonic()

    def snapshot(self) -> UploadStateSnapshot:
        """Copy upload state under the condition lock for readers."""
        with self.condition:
            return UploadStateSnapshot(
                bytes_written=self.bytes_written,
                total_bytes=self.total_bytes,
                complete=self.complete,
                aborted=self.aborted,
                error_message=self.error_message,
                last_activity_at=self.last_activity_at,
            )


class SessionStore:
    """Persist session metadata and coordinate in-memory upload state across threads."""
    def __init__(self, root: str | Path = "outputs/sessions") -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._uploads: dict[str, UploadState] = {}

    def _id(self, session_id: str) -> str:
        """Normalize a UUID or raise SessionNotFound for an invalid identifier."""
        try:
            return str(UUID(session_id))
        except ValueError as error:
            raise SessionNotFound(session_id) from error

    def directory(self, session_id: str) -> Path:
        """Return an existing session directory or raise SessionNotFound."""
        path = self.root / self._id(session_id)
        if not path.is_dir():
            raise SessionNotFound(session_id)
        return path

    def paths(self, session_id: str) -> dict[str, Path]:
        """Create the artifact directories as needed and return their paths."""
        base = self.directory(session_id)
        input_dir = base / "input"
        output_dir = base / "output"
        cache_dir = base / "cache"
        input_dir.mkdir(exist_ok=True)
        output_dir.mkdir(exist_ok=True)
        cache_dir.mkdir(exist_ok=True)
        return {
            "base": base,
            "metadata": base / "session.json",
            "input": input_dir,
            "calibration": base / "calibration.json",
            "result": output_dir / "result.json",
            "overlay": output_dir / "overlay.json",
            "video": output_dir / "annotated.mp4",
            "cache": cache_dir / "detections.json",
        }

    def create(self, payload: SessionCreate) -> SessionResponse:
        """Create a session directory and persist its initial metadata."""
        session_id = str(uuid4())
        now = datetime.now(UTC)
        (self.root / session_id).mkdir(parents=True)
        data = SessionResponse(
            session_id=session_id,
            status=SessionStatus.CREATED,
            handedness=payload.handedness,
            wall_distance_m=payload.wall_distance_m,
            video_uploaded=False,
            calibration_complete=False,
            created_at=now,
            updated_at=now,
        )
        self._write(data)
        return data

    def get(self, session_id: str) -> SessionResponse:
        """Read and validate the persisted metadata for a session."""
        metadata = self.paths(session_id)["metadata"]
        with self._lock:
            return SessionResponse.model_validate_json(metadata.read_text(encoding="utf-8"))

    def update(self, session_id: str, **changes: object) -> SessionResponse:
        """Update session fields and timestamp while holding the store lock."""
        with self._lock:
            data = self.get(session_id).model_copy(
                update={**changes, "updated_at": datetime.now(UTC)}
            )
            self._write(data)
            return data

    def set_progress(self, session_id: str, progress: JobProgress) -> SessionResponse:
        """Persist progress and synchronize the session status with the job."""
        return self.update(session_id, status=progress.status, progress=progress)

    def video_path(self, session_id: str) -> Path | None:
        """Find the uploaded source video, or return None if it is missing."""
        candidates = sorted(self.paths(session_id)["input"].glob("video.*"))
        return candidates[0] if candidates else None

    def mark_ready_if_possible(self, session_id: str) -> SessionResponse:
        """Mark a newly created session ready once video and calibration are available."""
        with self._lock:
            data = self.get(session_id)
            if data.status != SessionStatus.CREATED:
                return data
            if data.video_uploaded and data.calibration_complete:
                return self.update(session_id, status=SessionStatus.READY)
            return data

    def _write(self, data: SessionResponse) -> None:
        """Replace session metadata via a temporary file."""
        target = self.root / data.session_id / "session.json"
        temporary = target.with_suffix(".tmp")
        # Replace the complete file so readers do not see partially written JSON.
        temporary.write_text(data.model_dump_json(indent=2), encoding="utf-8")
        temporary.replace(target)

    def write_calibration(self, session_id: str, payload: dict) -> Path:
        """Write calibration data to the session artifact directory."""
        target = self.paths(session_id)["calibration"]
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return target

    def get_upload_state(self, session_id: str) -> UploadState:
        """Return shared upload state, initializing it from persisted metadata if needed."""
        with self._lock:
            existing = self._uploads.get(session_id)
            if existing is not None:
                return existing
        session = self.get(session_id)
        # Another thread may have initialized the state while metadata was read.
        with self._lock:
            existing = self._uploads.get(session_id)
            if existing is not None:
                return existing
            state = UploadState(
                bytes_written=session.uploaded_bytes or session.video_size_bytes or 0,
                total_bytes=session.upload_total_bytes or session.video_size_bytes,
                complete=session.upload_complete,
            )
            self._uploads[session_id] = state
            return state

    def reset_upload_state(self, session_id: str, total_bytes: int | None) -> UploadState:
        """Reset upload counters and wake readers waiting on the previous state."""
        state = self.get_upload_state(session_id)
        with state.condition:
            state.bytes_written = 0
            state.total_bytes = total_bytes
            state.complete = False
            state.aborted = False
            state.error_message = None
            state.last_activity_at = time.monotonic()
            state.condition.notify_all()
        return state

    def advance_upload_state(
        self,
        session_id: str,
        bytes_written: int,
        total_bytes: int | None,
        complete: bool,
    ) -> UploadState:
        """Update upload progress and notify readers waiting for more bytes."""
        state = self.get_upload_state(session_id)
        with state.condition:
            state.bytes_written = bytes_written
            if total_bytes is not None:
                state.total_bytes = total_bytes
            state.complete = complete
            state.aborted = False
            state.error_message = None
            state.last_activity_at = time.monotonic()
            state.condition.notify_all()
        return state

    def mark_upload_complete(self, session_id: str, total_bytes: int) -> None:
        """Mark all bytes available and notify waiting readers."""
        state = self.get_upload_state(session_id)
        with state.condition:
            state.bytes_written = total_bytes
            state.total_bytes = total_bytes
            state.complete = True
            state.aborted = False
            state.error_message = None
            state.last_activity_at = time.monotonic()
            state.condition.notify_all()

    def abort_upload(self, session_id: str, reason: str = "Upload aborted by client") -> UploadState:
        """Record the abort reason and wake readers waiting for upload data."""
        state = self.get_upload_state(session_id)
        with state.condition:
            state.aborted = True
            state.error_message = reason
            state.last_activity_at = time.monotonic()
            state.condition.notify_all()
        return state
