# מטרת הקובץ: קריאת פריימי וידאו, תמיכה בקובץ שעדיין מועלה וכתיבת תוצאות.
"""Video frame reading and browser-compatible H.264 MP4 encoding."""

from __future__ import annotations

import io
import logging
import threading
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

import av
import cv2
import numpy as np

logger = logging.getLogger(__name__)


class VideoReader:
    """קורא פריימים באמצעות OpenCV, ברצף או עם פענוח רק לפריימים נדרשים."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.cap = cv2.VideoCapture(str(self.path))
        if not self.cap.isOpened():
            raise RuntimeError(f"Could not open video: {self.path}")
        # אם הקובץ אינו מדווח FPS חיובי, ברירת המחדל היא 30 פריימים לשנייה.
        raw_fps = float(self.cap.get(cv2.CAP_PROP_FPS) or 0.0)
        self.fps = raw_fps if raw_fps > 0 else 30.0
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.frame_count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

    def frames(self, max_frames: int | None = None) -> Iterator[tuple[int, Any]]:
        """מחולל זוגות של מספר פריים ותמונה עד סוף הקובץ או המגבלה המבוקשת."""
        index = 0
        while max_frames is None or index < max_frames:
            ok, frame = self.cap.read()
            if not ok:
                break
            yield index, frame
            index += 1

    def sparse_frames(
        self, required_indices: Iterable[int], max_frames: int | None = None
    ) -> Iterator[tuple[int, Any | None]]:
        """מתקדם בכל הפריימים ומפענח תמונה רק לאינדקסים שהתבקשו.

        ביתר הפריימים מוחזר None כדי לשמר התאמה בין רצף התוצאות לציר הזמן.
        """
        needed = set(required_indices)
        index = 0
        while max_frames is None or index < max_frames:
            if not self.cap.grab():
                break
            frame = None
            if index in needed:
                ok, frame = self.cap.retrieve()
                if not ok:
                    raise RuntimeError(f"Could not decode required frame {index}")
            yield index, frame
            index += 1

    def close(self) -> None:
        """שחרור משאב פתיחת הווידאו של OpenCV."""
        self.cap.release()


class VideoWriter:
    """כותב MP4 עם H.264 ו־faststart כדי לאפשר תחילת ניגון מהירה בדפדפן, עם אפשרות לשילוב פס קול מקורי."""

    def __init__(
        self,
        path: str | Path,
        fps: float,
        width: int,
        height: int,
        *,
        audio_source: str | Path | None = None,
    ) -> None:
        # פורמט הפיקסלים המשמש לקידוד מצריך מידות זוגיות; מעגלים כלפי מטה.
        width = int(width) - (int(width) % 2)
        height = int(height) - (int(height) % 2)
        if width <= 0 or height <= 0:
            raise ValueError("Video dimensions must be positive")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.width = width
        self.height = height
        self._fps = float(fps) if float(fps) > 0 else 30.0
        self._frames_written = 0
        self._audio_input: Any = None
        self._in_audio_stream: Any = None
        self._audio_stream: Any = None
        self.container = av.open(str(path), mode="w", options={"movflags": "+faststart"})
        try:
            self.stream = self.container.add_stream(
                "libx264", rate=Fraction(str(fps)).limit_denominator(100000)
            )
            self.stream.width = width
            self.stream.height = height
            self.stream.pix_fmt = "yuv420p"
            self.stream.options = {"preset": "ultrafast", "crf": "23"}
            if audio_source is not None:
                self._setup_audio_stream(Path(audio_source))
        except Exception:
            self._close_audio_input()
            self.container.close()
            raise

    def _close_audio_input(self) -> None:
        if self._audio_input is None:
            return
        try:
            self._audio_input.close()
        except (av.FFmpegError, OSError, RuntimeError) as exc:
            logger.debug("Failed closing audio source container: %s", exc)
        finally:
            self._audio_input = None

    def _setup_audio_stream(self, source_path: Path) -> None:
        """פתיחת פס הקול המקורי והגדרת זרם AAC בפלט (נפילה רכה אם אין אודיו)."""
        if not source_path.is_file():
            return
        try:
            audio_in = av.open(str(source_path), mode="r")
        except (av.FFmpegError, OSError, ValueError, RuntimeError) as exc:
            logger.debug("Could not open audio source %s: %s", source_path, exc)
            return
        if not audio_in.streams.audio:
            audio_in.close()
            return
        in_audio = audio_in.streams.audio[0]
        try:
            sample_rate = int(in_audio.rate or 44100)
            out_audio = self.container.add_stream("aac", rate=sample_rate)
            layout_name = getattr(getattr(in_audio, "layout", None), "name", None)
            if layout_name in ("mono", "stereo"):
                out_audio.layout = layout_name
            self._audio_input = audio_in
            self._in_audio_stream = in_audio
            self._audio_stream = out_audio
        except (av.FFmpegError, OSError, ValueError, RuntimeError) as exc:
            logger.warning("Skipping audio mux from %s: %s", source_path, exc)
            audio_in.close()

    def _mux_audio(self) -> None:
        """קידוד ושילוב פס הקול המקורי לקובץ הפלט עד אורך הווידאו שנכתב."""
        if self._audio_input is None or self._audio_stream is None or self._in_audio_stream is None:
            return
        max_duration = (self._frames_written / self._fps) if self._frames_written > 0 else None
        try:
            resampler = av.AudioResampler(
                format=self._audio_stream.format,
                layout=self._audio_stream.layout,
                rate=self._audio_stream.rate,
            )
            for frame in self._audio_input.decode(self._in_audio_stream):
                if (
                    max_duration is not None
                    and frame.time is not None
                    and float(frame.time) > max_duration + 0.05
                ):
                    break
                for resampled in resampler.resample(frame):
                    resampled.pts = None
                    for packet in self._audio_stream.encode(resampled):
                        self.container.mux(packet)
            for packet in self._audio_stream.encode(None):
                self.container.mux(packet)
        except (av.FFmpegError, OSError, ValueError, RuntimeError) as exc:
            logger.warning("Audio muxing failed; continuing with video-only output: %s", exc)

    def write(self, frame_bgr: Any) -> None:
        """התאמת גודל הפריים בעת הצורך, קידודו והוספת החבילות לקובץ."""
        h, w = frame_bgr.shape[:2]
        if (w, h) != (self.width, self.height):
            frame_bgr = cv2.resize(frame_bgr, (self.width, self.height), interpolation=cv2.INTER_AREA)
        image = av.VideoFrame.from_ndarray(frame_bgr, format="bgr24")
        for packet in self.stream.encode(image):
            self.container.mux(packet)
        self._frames_written += 1

    def close(self) -> None:
        """ריקון הפריימים שנותרו במקודד, שילוב אודיו וסגירת קובץ הפלט גם במקרה שגיאה."""
        try:
            for packet in self.stream.encode():
                self.container.mux(packet)
            self._mux_audio()
        finally:
            self._close_audio_input()
            self.container.close()


class UploadWaitError(RuntimeError):
    """Base error raised when waiting for growing upload bytes fails."""


class UploadAbortedError(UploadWaitError):
    """Raised when the client or server aborts an in-progress upload."""


class UploadTimeoutError(UploadWaitError):
    """Raised when an in-progress upload stalls past the idle timeout."""


class UploadStreamCancelled(RuntimeError):
    """Raised when stream reading is cancelled via cancel_event."""


@dataclass(frozen=True, slots=True)
class UploadStateSnapshot:
    """תמונת מצב בלתי ניתנת לשינוי של העלאה: כמות בתים, סיום ושגיאות."""

    bytes_written: int
    total_bytes: int | None
    complete: bool
    aborted: bool
    error_message: str | None
    last_activity_at: float


class GrowingFileIO(io.RawIOBase):
    """קורא מקובץ העלאה שעדיין גדל, וממתין לבתים הדרושים לפי מצב ההעלאה."""

    def __init__(
        self,
        path: str | Path,
        condition: threading.Condition,
        get_snapshot: Callable[[], UploadStateSnapshot],
        cancel_event: threading.Event | None = None,
        idle_timeout_s: float = 30.0,
    ) -> None:
        super().__init__()
        self._path = Path(path)
        self._condition = condition
        self._get_snapshot = get_snapshot
        self._cancel_event = cancel_event
        self._idle_timeout_s = idle_timeout_s
        self._fh = self._path.open("rb")
        self._pos = 0

    def readable(self) -> bool:
        """Declare that the stream supports reads."""
        return True

    def seekable(self) -> bool:
        """Declare that the stream supports seeking."""
        return True

    def writable(self) -> bool:
        """Declare that the upload stream cannot be written through this reader."""
        return False

    def tell(self) -> int:
        """Return the current logical byte position."""
        if self.closed:
            raise ValueError("I/O operation on closed file")
        return self._pos

    def _wait_until(
        self,
        min_bytes: int | None = None,
        wait_complete: bool = False,
    ) -> UploadStateSnapshot:
        """המתנה לבתים או לסיום ההעלאה תוך בדיקת ביטול, כשל ופסק זמן."""
        with self._condition:
            while True:
                if self._cancel_event is not None and self._cancel_event.is_set():
                    raise UploadStreamCancelled("Upload stream reading cancelled")

                snap = self._get_snapshot()
                if snap.aborted:
                    raise UploadAbortedError(snap.error_message or "Upload aborted")

                if wait_complete:
                    if snap.complete:
                        return snap
                elif min_bytes is not None:
                    if snap.bytes_written >= min_bytes or snap.complete:
                        return snap
                else:
                    return snap

                # Timeout tracks upload inactivity rather than total analysis duration.
                elapsed = time.monotonic() - snap.last_activity_at
                if elapsed >= self._idle_timeout_s:
                    raise UploadTimeoutError(
                        f"Upload stalled for {elapsed:.2f}s (timeout {self._idle_timeout_s:.2f}s)"
                    )

                wait_for = max(0.01, min(0.25, self._idle_timeout_s - elapsed))
                self._condition.wait(timeout=wait_for)

    def readinto(self, b: Any) -> int:
        """Read available bytes into a buffer, waiting for at least one byte or completion."""
        if self.closed:
            raise ValueError("I/O operation on closed file")
        mv = memoryview(b).cast("B")
        if len(mv) == 0:
            return 0

        snap = self._wait_until(min_bytes=self._pos + 1)
        available = snap.bytes_written - self._pos
        if available <= 0:
            return 0

        to_read = min(len(mv), available)
        self._fh.seek(self._pos)
        data = self._fh.read(to_read)
        n = len(data)
        mv[:n] = data
        self._pos += n
        return n

    def read(self, size: int = -1) -> bytes:
        """Read available bytes; an unbounded read waits for upload completion."""
        if self.closed:
            raise ValueError("I/O operation on closed file")
        if size is None or size < 0:
            snap = self._wait_until(wait_complete=True)
            available = snap.bytes_written - self._pos
            if available <= 0:
                return b""
            self._fh.seek(self._pos)
            data = self._fh.read(available)
            self._pos += len(data)
            return data

        if size == 0:
            return b""

        snap = self._wait_until(min_bytes=self._pos + 1)
        available = snap.bytes_written - self._pos
        if available <= 0:
            return b""

        to_read = min(size, available)
        self._fh.seek(self._pos)
        data = self._fh.read(to_read)
        self._pos += len(data)
        return data

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        """Move the logical position; seeking from the end uses the declared or final size."""
        if self.closed:
            raise ValueError("I/O operation on closed file")

        if whence == io.SEEK_SET:
            target = offset
            if target < 0:
                raise OSError(f"Invalid seek position: {target}")
        elif whence == io.SEEK_CUR:
            target = self._pos + offset
            if target < 0:
                raise OSError(f"Invalid seek position: {target}")
        elif whence == io.SEEK_END:
            snap = self._wait_until()
            # Some decoders seek from EOF before the final bytes have arrived.
            if snap.total_bytes is not None:
                base = snap.total_bytes
            else:
                snap = self._wait_until(wait_complete=True)
                base = snap.bytes_written
            target = max(0, base + offset)
        else:
            raise ValueError(f"Unsupported whence: {whence}")

        self._pos = target
        return self._pos

    def close(self) -> None:
        """Close the underlying file and the stream."""
        if not self.closed:
            try:
                self._fh.close()
            finally:
                super().close()


class ProgressiveVideoReader:
    """PyAV-backed video reader that streams frames from an actively growing file."""

    def __init__(
        self,
        path: str | Path,
        condition: threading.Condition,
        get_snapshot: Callable[[], UploadStateSnapshot],
        cancel_event: threading.Event | None = None,
        idle_timeout_s: float = 30.0,
    ) -> None:
        self.path = Path(path)
        self._bio = GrowingFileIO(
            self.path,
            condition,
            get_snapshot,
            cancel_event=cancel_event,
            idle_timeout_s=idle_timeout_s,
        )
        self._container: av.container.InputContainer | None = None
        try:
            self._container = av.open(self._bio, mode="r")
            video_streams = self._container.streams.video
            if not video_streams:
                raise RuntimeError(f"No video stream found in {self.path}")
            stream = video_streams[0]
            rate = stream.average_rate or stream.guessed_rate
            self.fps = float(rate) if rate and float(rate) > 0 else 30.0
            self.width = int(stream.codec_context.width or 0)
            self.height = int(stream.codec_context.height or 0)
            self.frame_count = int(stream.frames or 0)
        except Exception:
            self.close()
            raise

    def frames(self, max_frames: int | None = None) -> Iterator[tuple[int, np.ndarray]]:
        """Decode indexed BGR frames from the growing upload up to the optional limit."""
        if self._container is None:
            raise RuntimeError("ProgressiveVideoReader is closed")
        for index, frame in enumerate(self._container.decode(video=0)):
            if max_frames is not None and index >= max_frames:
                break
            yield index, frame.to_ndarray(format="bgr24")

    def close(self) -> None:
        """Close the decoder and its underlying growing-file stream."""
        try:
            if self._container is not None:
                self._container.close()
                self._container = None
        finally:
            self._bio.close()
