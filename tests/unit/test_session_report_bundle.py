"""Unit tests for standalone session training report and ZIP bundle download."""

from __future__ import annotations

import json
import zipfile
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

from tennis_ai_coach.api.app import app, store
from tennis_ai_coach.api.schemas import SessionCreate, SessionStatus
from tennis_ai_coach.coaching.report import (
    build_session_report_html,
    extract_session_snapshot_data_uri,
)


def _sample_result() -> dict:
    return {
        "summary": {
            "total_strokes": 4,
            "forehands": 3,
            "backhands": 1,
            "valid_wall_impacts": 3,
            "paired_wall_impacts": 3,
            "average_ball_speed_kmh": 28.5,
            "peak_ball_speed_kmh": 31.4,
            "fps": 30.0,
        },
        "shots": [
            {
                "contact_frame": 2,
                "wall_impact_frame": 4,
                "stroke_type": "forehand",
                "wall_impact_status": "paired",
                "ball_speed_kmh": 26.0,
                "wall_x": 0.50,
                "wall_y": 0.60,
                "pose_quality": {"source": "measured", "coordinate_space": "image_2d", "min_visibility": 0.9},
                "pose_metrics": {"right_knee_angle_deg": 145.0, "right_elbow_angle_deg": 110.0},
            },
            {
                "contact_frame": 6,
                "wall_impact_frame": 8,
                "stroke_type": "forehand",
                "wall_impact_status": "paired",
                "ball_speed_kmh": 31.4,
                "wall_x": 0.52,
                "wall_y": 0.58,
                "pose_quality": {"source": "measured", "coordinate_space": "image_2d", "min_visibility": 0.9},
                "pose_metrics": {"right_knee_angle_deg": 148.0, "right_elbow_angle_deg": 112.0},
            },
            {
                "contact_frame": 10,
                "wall_impact_frame": 12,
                "stroke_type": "backhand",
                "wall_impact_status": "paired",
                "ball_speed_kmh": 28.1,
                "wall_x": 0.49,
                "wall_y": 0.61,
                "pose_quality": {"source": "measured", "coordinate_space": "image_2d", "min_visibility": 0.9},
                "pose_metrics": {"right_knee_angle_deg": 144.0, "right_elbow_angle_deg": 108.0},
            },
            {
                "contact_frame": 14,
                "wall_impact_frame": None,
                "stroke_type": "forehand",
                "wall_impact_status": "not_detected",
                "ball_speed_kmh": None,
                "pose_quality": {"source": "measured", "coordinate_space": "image_2d", "min_visibility": 0.9},
                "pose_metrics": {"right_knee_angle_deg": 146.0, "right_elbow_angle_deg": 111.0},
            },
        ],
    }


def _write_tiny_video(path: Path, frames: int = 16) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (160, 120))
    try:
        for i in range(frames):
            img = np.full((120, 160, 3), (30, 80 + i * 5, 40), dtype=np.uint8)
            writer.write(img)
    finally:
        writer.release()


def test_build_session_report_html_he_and_en() -> None:
    res = _sample_result()
    html_he = build_session_report_html(res, lang="he", handedness="right", wall_distance_m=3.5)
    assert 'dir="rtl"' in html_he
    assert 'class="insights-grid"' in html_he
    assert "דוח אימון" in html_he
    assert "ניתוח רצפים (ראלים)" in html_he
    assert "כף יד (FH)" in html_he
    assert "28 / 31 קמ״ש" in html_he
    assert "26 קמ״ש" in html_he
    assert "31 קמ״ש" in html_he
    assert "לא זוהתה" in html_he

    html_en = build_session_report_html(res, lang="en", handedness="right", wall_distance_m=3.5)
    assert 'dir="ltr"' in html_en
    assert "Training Report" in html_en
    assert "Rally &amp; Sequence Analysis" in html_en
    assert "Forehand" in html_en
    assert "28 / 31 km/h" in html_en
    assert "26 km/h" in html_en


def test_session_bundle_and_report_endpoints(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(store, "root", tmp_path)
    session = store.create(SessionCreate(handedness="right", wall_distance_m=3.0))
    sid = session.session_id
    paths = store.paths(sid)
    paths["result"].parent.mkdir(parents=True, exist_ok=True)
    paths["result"].write_text(json.dumps(_sample_result()), encoding="utf-8")
    _write_tiny_video(paths["video"])
    store.update(
        sid,
        status=SessionStatus.COMPLETED,
        result_url=f"/sessions/{sid}/result",
        video_url=f"/sessions/{sid}/video",
    )

    uri, cap = extract_session_snapshot_data_uri(paths["video"], _sample_result(), is_en=False)
    assert uri is not None and uri.startswith("data:image/jpeg;base64,")
    assert cap is not None and "חבטה #4" in cap

    client = TestClient(app)

    rep_resp = client.get(f"/sessions/{sid}/report?lang=he")
    assert rep_resp.status_code == 200
    assert "דוח אימון" in rep_resp.text
    assert "פריים מהאימון" in rep_resp.text
    assert "data:image/jpeg;base64," in rep_resp.text
    assert "28 / 31 קמ״ש" in rep_resp.text

    bundle_resp = client.get(f"/sessions/{sid}/bundle?lang=he")
    assert bundle_resp.status_code == 200
    assert bundle_resp.headers["content-type"] == "application/zip"
    assert "tennis-ai-coach-session.zip" in bundle_resp.headers.get("content-disposition", "")

    with zipfile.ZipFile(BytesIO(bundle_resp.content)) as zf:
        names = set(zf.namelist())
        assert names == {"tennis-analysis.mp4", "training-report.html", "session-result.json"}
        assert len(zf.read("tennis-analysis.mp4")) > 0
        report_txt = zf.read("training-report.html").decode("utf-8")
        assert "דגשים מהאימון" in report_txt
        assert "ניתוח רצפים (ראלים)" in report_txt
        assert "פריים מהאימון" in report_txt
        assert "data:image/jpeg;base64," in report_txt
        assert "28 / 31 קמ״ש" in report_txt
        parsed = json.loads(zf.read("session-result.json").decode("utf-8"))
        assert parsed["summary"]["total_strokes"] == 4
