# מטרת הקובץ: סכמות הבקשות והתשובות המשמשות כחוזה בין הלקוח לשרת.
"""Pydantic request/response schemas for the local analysis API."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class SessionStatus(str, Enum):
    """Lifecycle states exposed for an analysis session."""
    CREATED = "created"
    READY = "ready"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SessionCreate(BaseModel):
    """Player settings supplied when creating a session; distance is in meters."""
    handedness: Literal["right", "left"] = "right"
    wall_distance_m: float = Field(default=3.0, ge=2.0, le=6.0)


class CalibrationPoint(BaseModel):
    """One non-negative pixel coordinate in the source frame."""
    x: float = Field(ge=0)
    y: float = Field(ge=0)


class CalibrationRequest(BaseModel):
    """Four distinct wall corners and the dimensions of the source frame."""
    points: list[CalibrationPoint] = Field(min_length=4, max_length=4)
    frame_width: int = Field(gt=0, le=16384)
    frame_height: int = Field(gt=0, le=16384)

    @field_validator("points")
    @classmethod
    def validate_polygon(cls, points: list[CalibrationPoint]) -> list[CalibrationPoint]:
        """Reject repeated corners; further geometric validation happens during calibration."""
        pairs = [(point.x, point.y) for point in points]
        if len(set(pairs)) != 4:
            raise ValueError("Calibration requires four distinct points")
        return points


class AnalyzeRequest(BaseModel):
    """Options for cache reuse, frame limit and annotated video rendering."""
    reuse_detections: bool = False
    max_frames: int | None = Field(default=None, gt=0)
    render_video: bool = True


class JobError(BaseModel):
    """Machine-readable error code and message for a failed job."""
    code: str
    message: str


class LiveSummary(BaseModel):
    """Frame and stroke counts and the available peak estimated speed."""
    analyzed_frames: int = Field(ge=0)
    total_strokes: int = Field(ge=0)
    paired_wall_impacts: int = Field(ge=0)
    forehands: int = Field(ge=0)
    backhands: int = Field(ge=0)
    peak_ball_speed_kmh: float | None = None


class LiveShotEvent(BaseModel):
    """Incremental shot addition, revision or removal at a contact frame."""
    action: Literal["added", "updated", "removed"]
    contact_frame: int = Field(ge=0)
    shot: dict[str, Any] | None = None


class LiveFrameSample(BaseModel):
    """Compact ball and body-pose telemetry for a single scanned video frame."""
    frame_index: int = Field(ge=0)
    ball_xy: list[float] | None = None
    pose: list[list[float] | None] | None = None


class LiveFrameBatch(BaseModel):
    """Batched per-frame preview data streamed over SSE during live upload scan."""
    fps: float = Field(gt=0)
    frame_width: int = Field(gt=0)
    frame_height: int = Field(gt=0)
    total_frames: int = Field(ge=0)
    wall_points: list[list[float]] = Field(default_factory=list)
    wall_inverse_matrix: list[list[float]] = Field(default_factory=list)
    pose_connections: list[list[int]] = Field(default_factory=list)
    frames: list[LiveFrameSample] = Field(default_factory=list)


class JobProgress(BaseModel):
    """Current job state, percentage and optional live analysis update."""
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
    live_frames: LiveFrameBatch | None = None


class SessionResponse(BaseModel):
    """Persisted session state, artifact URLs and optional performance metadata."""
    session_id: str
    status: SessionStatus
    handedness: Literal["right", "left"]
    wall_distance_m: float
    video_uploaded: bool
    upload_complete: bool = False
    uploaded_bytes: int = 0
    upload_total_bytes: int | None = None
    calibration_complete: bool
    created_at: datetime
    updated_at: datetime
    progress: JobProgress | None = None
    result_url: str | None = None
    overlay_url: str | None = None
    source_video_url: str | None = None
    video_url: str | None = None
    video_size_bytes: int | None = None
    analyzed_frames: int | None = None
    detection_cache_used: bool | None = None
    pose_inferences: int | None = None
    pose_stride: int | None = None
    detection_workers: int | None = None
    performance_ms: dict[str, float] = Field(default_factory=dict)


class AnalysisResult(BaseModel):
    """Analysis summary, individual shots and diagnostic details."""
    summary: dict[str, Any]
    shots: list[dict[str, Any]]
    debug: dict[str, Any]
