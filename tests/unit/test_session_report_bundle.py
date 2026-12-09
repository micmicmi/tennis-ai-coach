"""Unit tests for standalone session training report and ZIP bundle download."""

from __future__ import annotations

import json
import zipfile
from io import BytesIO

from fastapi.testclient import TestClient

from tennis_ai_coach.api.app import app, store
from tennis_ai_coach.api.schemas import SessionCreate, SessionStatus
from tennis_ai_coach.coaching.report import build_session_report_html


def _sample_result() -> dict:
    return {
        "summary": {
            "total_shots": 4,
            "forehand_count": 3,
            "backhand_count": 1,
            "valid_wall_impacts": 3,
            "avg_speed_kmh": 28.5,
            "fps": 30.0,
        },
        "shots": [
            {
                "contact_frame": 30,
                "stroke_type": "forehand",
                "wall_impact_status": "paired",
                "speed_kmh": 26.0,
                "wall_x": 0.50,
                "wall_y": 0.60,
                "pose_quality": {"source": "measured", "coordinate_space": "image_2d", "min_visibility": 0.9},
                "pose_metrics": {"right_knee_angle_deg": 145.0, "right_elbow_angle_deg": 110.0},
            },
            {
                "contact_frame": 75,
                "stroke_type": "forehand",
                "wall_impact_status": "paired",
                "speed_kmh": 31.0,
                "wall_x": 0.52,
                "wall_y": 0.58,
                "pose_quality": {"source": "measured", "coordinate_space": "image_2d", "min_visibility": 0.9},
                "pose_metrics": {"right_knee_angle_deg": 148.0, "right_elbow_angle_deg": 112.0},
            },
            {
                "contact_frame": 120,
                "stroke_type": "backhand",
                "wall_impact_status": "paired",
                "speed_kmh": 28.5,
                "wall_x": 0.49,
                "wall_y": 0.61,
                "pose_quality": {"source": "measured", "coordinate_space": "image_2d", "min_visibility": 0.9},
                "pose_metrics": {"right_knee_angle_deg": 144.0, "right_elbow_angle_deg": 108.0},
            },
            {
                "contact_frame": 165,
                "stroke_type": "forehand",
                "wall_impact_status": "unpaired",
                "speed_kmh": None,
                "pose_quality": {"source": "measured", "coordinate_space": "image_2d", "min_visibility": 0.9},
                "pose_metrics": {"right_knee_angle_deg": 146.0, "right_elbow_angle_deg": 111.0},
            },
        ],
    }


def test_build_session_report_html_he_and_en() -> None:
    res = _sample_result()
    html_he = build_session_report_html(res, lang="he", handedness="right", wall_distance_m=3.5)
    assert 'dir="rtl"' in html_he
    assert "דוח אימון" in html_he
    assert "ניתוח רצפים (ראלים)" in html_he
    assert "כף יד (FH)" in html_he

    html_en = build_session_report_html(res, lang="en", handedness="right", wall_distance_m=3.5)
    assert 'dir="ltr"' in html_en
    assert "Training Report" in html_en
    assert "Rally &amp; Sequence Analysis" in html_en
    assert "Forehand" in html_en


def test_session_bundle_and_report_endpoints(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(store, "root", tmp_path)
    session = store.create(SessionCreate(handedness="right", wall_distance_m=3.0))
    sid = session.session_id
    paths = store.paths(sid)
    paths["result"].parent.mkdir(parents=True, exist_ok=True)
    paths["result"].write_text(json.dumps(_sample_result()), encoding="utf-8")
    paths["video"].write_bytes(b"FAKE_MP4_WITH_AUDIO")
    store.update(
        sid,
        status=SessionStatus.COMPLETED,
        result_url=f"/sessions/{sid}/result",
        video_url=f"/sessions/{sid}/video",
    )

    client = TestClient(app)

    rep_resp = client.get(f"/sessions/{sid}/report?lang=he")
    assert rep_resp.status_code == 200
    assert "דוח אימון" in rep_resp.text

    bundle_resp = client.get(f"/sessions/{sid}/bundle?lang=he")
    assert bundle_resp.status_code == 200
    assert bundle_resp.headers["content-type"] == "application/zip"
    assert "tennis-ai-coach-session.zip" in bundle_resp.headers.get("content-disposition", "")

    with zipfile.ZipFile(BytesIO(bundle_resp.content)) as zf:
        names = set(zf.namelist())
        assert names == {"tennis-analysis.mp4", "training-report.html", "session-result.json"}
        assert zf.read("tennis-analysis.mp4") == b"FAKE_MP4_WITH_AUDIO"
        report_txt = zf.read("training-report.html").decode("utf-8")
        assert "דגשים מהאימון" in report_txt
        assert "ניתוח רצפים (ראלים)" in report_txt
        parsed = json.loads(zf.read("session-result.json").decode("utf-8"))
        assert parsed["summary"]["total_shots"] == 4
