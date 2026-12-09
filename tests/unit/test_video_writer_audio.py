"""Unit tests for VideoWriter audio muxing from source video."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

import av
import numpy as np

from tennis_ai_coach.video.io import VideoWriter


def _make_source_mp4(path: Path, *, with_audio: bool, frames: int = 15, fps: int = 15) -> None:
    container = av.open(str(path), mode="w")
    try:
        vstream = container.add_stream("libx264", rate=Fraction(fps, 1))
        vstream.width = 64
        vstream.height = 64
        vstream.pix_fmt = "yuv420p"

        astream = None
        if with_audio:
            astream = container.add_stream("aac", rate=44100)
            astream.layout = "mono"

        frame_bgr = np.zeros((64, 64, 3), dtype=np.uint8)
        for _ in range(frames):
            vframe = av.VideoFrame.from_ndarray(frame_bgr, format="bgr24")
            for pkt in vstream.encode(vframe):
                container.mux(pkt)
        for pkt in vstream.encode():
            container.mux(pkt)

        if astream is not None:
            samples_per_frame = 1024
            t = np.arange(samples_per_frame, dtype=np.float32) / 44100.0
            tone = (0.2 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32)
            # ~1 second of audio (~43 frames of 1024 samples at 44100 Hz)
            for idx in range(44):
                aframe = av.AudioFrame.from_ndarray(tone.reshape(1, -1), format="fltp", layout="mono")
                aframe.sample_rate = 44100
                aframe.pts = idx * samples_per_frame
                for pkt in astream.encode(aframe):
                    container.mux(pkt)
            for pkt in astream.encode(None):
                container.mux(pkt)
    finally:
        container.close()


def test_video_writer_preserves_audio_from_source(tmp_path: Path) -> None:
    source = tmp_path / "source_with_audio.mp4"
    output = tmp_path / "annotated_with_audio.mp4"
    _make_source_mp4(source, with_audio=True, frames=15, fps=15)

    writer = VideoWriter(output, 15.0, 64, 64, audio_source=source)
    frame_bgr = np.full((64, 64, 3), 120, dtype=np.uint8)
    for _ in range(15):
        writer.write(frame_bgr)
    writer.close()

    with av.open(str(output), mode="r") as out_container:
        assert len(out_container.streams.video) == 1
        assert len(out_container.streams.audio) == 1
        assert out_container.streams.audio[0].codec_context.name == "aac"
        decoded_audio = list(out_container.decode(audio=0))
        assert len(decoded_audio) > 0


def test_video_writer_handles_silent_source_gracefully(tmp_path: Path) -> None:
    source = tmp_path / "source_silent.mp4"
    output = tmp_path / "annotated_silent.mp4"
    _make_source_mp4(source, with_audio=False, frames=10, fps=15)

    writer = VideoWriter(output, 15.0, 64, 64, audio_source=source)
    frame_bgr = np.full((64, 64, 3), 80, dtype=np.uint8)
    for _ in range(10):
        writer.write(frame_bgr)
    writer.close()

    with av.open(str(output), mode="r") as out_container:
        assert len(out_container.streams.video) == 1
        assert len(out_container.streams.audio) == 0
