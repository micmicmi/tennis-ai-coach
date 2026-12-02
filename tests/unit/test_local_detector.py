import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from tennis_ai_coach.detection.local import DetectorCancelled, LocalDetector


def make_detector(tmp_path, worker_source):
    worker = tmp_path / "worker.py"
    worker.write_text(worker_source, encoding="utf-8")
    weights = tmp_path / "weights.pth"
    weights.write_bytes(b"test weights")
    return LocalDetector(Path(sys.executable), worker, weights, "cpu", 0.5)


def test_local_detector_returns_framed_predictions(tmp_path):
    detector = make_detector(tmp_path, '''
import json, struct, sys
stream = sys.stdin.buffer
n = struct.unpack("!I", stream.read(4))[0]
payload = stream.read(n)
height, width = struct.unpack("!II", payload[:8])
assert (height, width) == (10, 10)
assert payload[8:] == bytes(range(250)) + bytes(range(50))
data = json.dumps([["tennis_ball", 0.9, 1, 2, 5, 8]]).encode()
sys.stdout.buffer.write(struct.pack("!I", len(data)) + data)
sys.stdout.buffer.flush()
''')
    try:
        pixels = np.array(list(range(250)) + list(range(50)), dtype=np.uint8).reshape(10, 10, 3)
        result = detector.predict(pixels, 7)
        assert result.frame_index == 7
        assert result.detections[0].label == "tennis_ball"
    finally:
        detector.close()


def test_cancel_interrupts_unresponsive_detector(tmp_path):
    detector = make_detector(tmp_path, "import time\ntime.sleep(30)\n")
    cancelled = threading.Event()
    detector.cancellation_check = cancelled.is_set
    timer = threading.Timer(0.3, cancelled.set)
    timer.start()
    started = time.monotonic()
    try:
        with pytest.raises(DetectorCancelled):
            detector.predict(np.zeros((10, 10, 3), dtype=np.uint8))
        assert time.monotonic() - started < 5
    finally:
        timer.cancel()
        detector.close()


def test_local_detector_supports_custom_threshold_framing(tmp_path):
    detector = make_detector(tmp_path, '''
import json, struct, sys
stream = sys.stdin.buffer
n = struct.unpack("!I", stream.read(4))[0]
payload = stream.read(n)
assert payload[:4] == b"THR\\x00"
thr, height, width = struct.unpack("!fII", payload[4:16])
assert abs(thr - 0.25) < 1e-6
assert (height, width) == (8, 6)
assert len(payload[16:]) == 8 * 6 * 3
data = json.dumps([["tennis_ball", 0.31, 1, 1, 4, 4]]).encode()
sys.stdout.buffer.write(struct.pack("!I", len(data)) + data)
sys.stdout.buffer.flush()
''')
    try:
        pixels = np.zeros((8, 6, 3), dtype=np.uint8)
        result = detector.predict(pixels, 3, threshold=0.25)
        assert result.frame_index == 3
        assert result.detections[0].confidence == pytest.approx(0.31)
    finally:
        detector.close()

