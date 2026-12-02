from __future__ import annotations

import threading
import time
from fractions import Fraction
from pathlib import Path

import av
import numpy as np
import pytest

from tennis_ai_coach.video import (
    GrowingFileIO,
    ProgressiveVideoReader,
    UploadAbortedError,
    UploadStateSnapshot,
    UploadStreamCancelled,
    UploadTimeoutError,
    VideoWriter,
)


class _TestUploadState:
    def __init__(self, total_bytes: int | None = None) -> None:
        self.condition = threading.Condition()
        self.bytes_written = 0
        self.total_bytes = total_bytes
        self.complete = False
        self.aborted = False
        self.error_message: str | None = None
        self.last_activity_at = time.monotonic()

    def snapshot(self) -> UploadStateSnapshot:
        return UploadStateSnapshot(
            bytes_written=self.bytes_written,
            total_bytes=self.total_bytes,
            complete=self.complete,
            aborted=self.aborted,
            error_message=self.error_message,
            last_activity_at=self.last_activity_at,
        )


def _write_faststart_mp4(path: Path, *, num_frames: int = 24, width: int = 320, height: int = 240, fps: float = 25.0) -> bytes:
    writer = VideoWriter(path, fps=fps, width=width, height=height)
    try:
        for i in range(num_frames):
            frame = np.full((height, width, 3), (i * 8) % 255, dtype=np.uint8)
            writer.write(frame)
    finally:
        writer.close()
    return path.read_bytes()


def _write_moov_at_end_mp4(path: Path, *, num_frames: int = 24, width: int = 320, height: int = 240, fps: int = 25.0) -> bytes:
    container = av.open(str(path), mode="w")
    try:
        stream = container.add_stream("libx264", rate=Fraction(str(fps)).limit_denominator(100000))
        stream.width = width
        stream.height = height
        stream.pix_fmt = "yuv420p"
        stream.options = {"preset": "ultrafast", "crf": "23"}
        for i in range(num_frames):
            frame_bgr = np.full((height, width, 3), (i * 9) % 255, dtype=np.uint8)
            image = av.VideoFrame.from_ndarray(frame_bgr, format="bgr24")
            for packet in stream.encode(image):
                container.mux(packet)
        for packet in stream.encode():
            container.mux(packet)
    finally:
        container.close()
    return path.read_bytes()


def test_progressive_reader_faststart_streams_concurrently(tmp_path: Path) -> None:
    src = tmp_path / "src_faststart.mp4"
    payload = _write_faststart_mp4(src, num_frames=24, width=320, height=240, fps=25.0)

    growing = tmp_path / "growing_faststart.mp4"
    growing.write_bytes(b"")
    state = _TestUploadState(total_bytes=len(payload))

    chunk_size = max(1024, len(payload) // 6)
    first_chunk = payload[:chunk_size]
    with growing.open("r+b") as fh:
        fh.write(first_chunk)
        fh.flush()
    with state.condition:
        state.bytes_written = len(first_chunk)
        state.last_activity_at = time.monotonic()
        state.condition.notify_all()

    allow_final_chunk = threading.Event()

    def _writer() -> None:
        offset = len(first_chunk)
        with growing.open("r+b") as fh:
            fh.seek(offset)
            while offset < len(payload):
                if offset + chunk_size >= len(payload):
                    if not allow_final_chunk.wait(timeout=5.0):
                        return
                else:
                    time.sleep(0.03)
                chunk = payload[offset : offset + chunk_size]
                fh.write(chunk)
                fh.flush()
                offset += len(chunk)
                with state.condition:
                    state.bytes_written = offset
                    state.last_activity_at = time.monotonic()
                    if offset >= len(payload):
                        state.complete = True
                    state.condition.notify_all()

    thread = threading.Thread(target=_writer, daemon=True)
    thread.start()

    reader = ProgressiveVideoReader(growing, state.condition, state.snapshot, idle_timeout_s=5.0)
    try:
        assert reader.width == 320
        assert reader.height == 240
        assert pytest.approx(reader.fps, rel=0.05) == 25.0
        frame_iter = reader.frames()
        first_frame = next(frame_iter)
        assert not state.snapshot().complete
        allow_final_chunk.set()
        frames = [first_frame, *frame_iter]
    finally:
        allow_final_chunk.set()
        reader.close()
        thread.join(timeout=5.0)

    assert len(frames) == 24
    for idx, (frame_idx, frame) in enumerate(frames):
        assert frame_idx == idx
        assert frame.shape == (240, 320, 3)


def test_progressive_reader_moov_at_end_waits_for_final_chunk(tmp_path: Path) -> None:
    src = tmp_path / "src_moov_end.mp4"
    payload = _write_moov_at_end_mp4(src, num_frames=20, width=320, height=240, fps=30.0)

    growing = tmp_path / "growing_moov_end.mp4"
    initial_size = min(10 * 1024, len(payload) // 2)
    growing.write_bytes(payload[:initial_size])

    state = _TestUploadState(total_bytes=len(payload))
    state.bytes_written = initial_size
    state.last_activity_at = time.monotonic()

    def _delayed_rest() -> None:
        time.sleep(0.15)
        with growing.open("r+b") as fh:
            fh.seek(initial_size)
            fh.write(payload[initial_size:])
            fh.flush()
        with state.condition:
            state.bytes_written = len(payload)
            state.complete = True
            state.last_activity_at = time.monotonic()
            state.condition.notify_all()

    thread = threading.Thread(target=_delayed_rest, daemon=True)
    thread.start()

    reader = ProgressiveVideoReader(growing, state.condition, state.snapshot, idle_timeout_s=5.0)
    try:
        assert reader.width == 320
        assert reader.height == 240
        frames = list(reader.frames())
    finally:
        reader.close()
        thread.join(timeout=5.0)

    assert len(frames) == 20
    for idx, (frame_idx, frame) in enumerate(frames):
        assert frame_idx == idx
        assert frame.shape == (240, 320, 3)


def test_growing_file_io_aborted_wakes_blocked_reader(tmp_path: Path) -> None:
    growing = tmp_path / "aborted.mp4"
    growing.write_bytes(b"abc")
    state = _TestUploadState(total_bytes=100)
    state.bytes_written = 3

    bio = GrowingFileIO(growing, state.condition, state.snapshot, idle_timeout_s=5.0)
    try:
        assert bio.read(3) == b"abc"

        def _abort() -> None:
            time.sleep(0.05)
            with state.condition:
                state.aborted = True
                state.error_message = "Client aborted upload"
                state.condition.notify_all()

        thread = threading.Thread(target=_abort, daemon=True)
        thread.start()

        started = time.monotonic()
        with pytest.raises(UploadAbortedError, match="Client aborted upload"):
            bio.read(10)
        elapsed = time.monotonic() - started
        assert elapsed < 0.5
        thread.join(timeout=2.0)
    finally:
        bio.close()


def test_growing_file_io_cancel_event_wakes_blocked_reader(tmp_path: Path) -> None:
    growing = tmp_path / "cancelled.mp4"
    growing.write_bytes(b"")
    state = _TestUploadState(total_bytes=100)
    cancel_event = threading.Event()

    bio = GrowingFileIO(
        growing,
        state.condition,
        state.snapshot,
        cancel_event=cancel_event,
        idle_timeout_s=5.0,
    )
    try:
        def _cancel() -> None:
            time.sleep(0.05)
            cancel_event.set()

        thread = threading.Thread(target=_cancel, daemon=True)
        thread.start()

        started = time.monotonic()
        with pytest.raises(UploadStreamCancelled):
            bio.read(16)
        elapsed = time.monotonic() - started
        assert elapsed < 1.0
        thread.join(timeout=2.0)
    finally:
        bio.close()


def test_growing_file_io_idle_timeout_raises_timeout_error(tmp_path: Path) -> None:
    growing = tmp_path / "stalled.mp4"
    growing.write_bytes(b"")
    state = _TestUploadState(total_bytes=100)

    bio = GrowingFileIO(growing, state.condition, state.snapshot, idle_timeout_s=0.15)
    try:
        with pytest.raises(UploadTimeoutError):
            bio.read(16)
    finally:
        bio.close()


def test_growing_file_io_seek_end_and_readinto_partial_and_eof(tmp_path: Path) -> None:
    import io as stdlib_io

    growing = tmp_path / "partial.bin"
    growing.write_bytes(b"hello")
    state = _TestUploadState(total_bytes=10)
    state.bytes_written = 5

    bio = GrowingFileIO(growing, state.condition, state.snapshot, idle_timeout_s=0.2)
    try:
        # SEEK_END with known total_bytes must not block even though bytes_written < total_bytes
        assert bio.seek(0, stdlib_io.SEEK_END) == 10
        assert bio.seek(-20, stdlib_io.SEEK_END) == 0

        buf = bytearray(8)
        n = bio.readinto(buf)
        assert n == 5
        assert buf[:n] == b"hello"

        with state.condition:
            state.complete = True
            state.condition.notify_all()

        assert bio.readinto(buf) == 0
        assert bio.read(4) == b""
        assert bio.read(-1) == b""
    finally:
        bio.close()
