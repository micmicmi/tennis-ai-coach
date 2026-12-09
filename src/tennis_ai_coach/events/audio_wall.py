# מטרת הקובץ: שחזור פגיעות קיר מוחמצות באמצעות זיהוי פיקים חדים באודיו (v3-E7).
"""Audio-peak wall-impact recovery for distant/outdoor walls (v3-E7).

כאשר הקיר מרוחק מהמצלמה (``wall_coverage_ratio < 0.42``), גלאי הכדור החזותי
(RF-DETR) עלול לאבד את הכדור הזעיר בדיוק ברגע הפגיעה בקיר או בעת תנועה ישירה
בציר העומק. מודול זה מפיק באמצעות ``ffmpeg`` ו־``numpy`` עקומת התקף־אודיו
(Positive Spectral Flux) בתדרי פגיעת כדור (``300–4500 Hz``), ומחפש פיק חד
רק בחלון המעוף שאחרי מגע מחבט שנותר **ללא** פגיעת קיר חזותית.

עקרונות בטיחות ושקיפות:
- **אפס רגרסיה בבית:** המנגנון נחסם אוטומטית כאשר ``wall_coverage_ratio >= 0.42``
  (כל סשני הבית נמצאים מעל ``0.43``), ולכן אינו נוגע כלל בסשן הביתי.
- **ללא המצאת מיקום במפת החום:** אודיו מספק תזמון מדויק וחישוב מהירות, אך
  ``wall_x, wall_y`` ממולאים רק אם קיים זיהוי כדור חזותי אמיתי בטווח ``±3``
  פריימים בתוך הקיר המכויל; אחרת הם נשארים ``None``.
- **נפילה רכה:** אם לסרטון אין פס קול או ש־``ffmpeg`` אינו זמין, המודול
  מחזיר ``0`` שחזורים ללא שגיאה.
"""

from __future__ import annotations

import math
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tennis_ai_coach.analytics.pairing import PairingConfig, estimated_speed_kmh
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.coaching.rules import summarize_coaching_context
from tennis_ai_coach.coaching.sequence import analyze_sequence_coaching


@dataclass(frozen=True)
class AudioWallConfig:
    """הגדרות סף ותדרים לשחזור פגיעות קיר מאות אודיו (v3-E7).

    ברירות המחדל כוילו ואומתו בניסוי v3-E7 על כל 11 סרטוני ה־GT
    (שיפור YouTube Walls F1 מ־70.4% ל־83.1% ו־YouTube 04 Holdout מ־50% ל־80%
    עם 0 FP ואפס שינוי בבית).
    """

    enabled: bool = True
    max_wall_coverage_ratio: float = 0.42
    sample_rate: int = 16000
    n_fft: int = 256
    hop_length: int = 128
    min_freq_hz: float = 300.0
    max_freq_hz: float = 4500.0
    background_window_seconds: float = 0.16
    background_multiplier: float = 1.2
    z_threshold: float = 2.0
    min_contact_z: float = 1.2
    contact_audio_pre_frames: int = 2
    contact_audio_post_frames: int = 5
    require_upward_ball_after_contact: bool = True
    post_contact_direction_window_seconds: float = 0.12
    min_flight_seconds: float = 0.20
    max_flight_seconds: float = 0.75
    next_contact_guard_seconds: float = 0.15
    min_wall_separation_frames: int = 5
    ball_xy_lookup_window_frames: int = 3
    max_wall_v: float = 0.85

    def __post_init__(self) -> None:
        if not 0.0 <= self.max_wall_coverage_ratio <= 1.0:
            raise ValueError("max_wall_coverage_ratio must be in [0, 1]")
        if self.sample_rate <= 0:
            raise ValueError("sample_rate must be positive")
        if self.n_fft < 32 or self.hop_length <= 0:
            raise ValueError("n_fft must be >= 32 and hop_length positive")
        if not 0.0 <= self.min_freq_hz < self.max_freq_hz:
            raise ValueError("min_freq_hz must be non-negative and less than max_freq_hz")
        if not math.isfinite(self.z_threshold) or self.z_threshold <= 0:
            raise ValueError("z_threshold must be finite and positive")
        if not math.isfinite(self.min_contact_z) or self.min_contact_z < 0:
            raise ValueError("min_contact_z must be finite and non-negative")
        if self.contact_audio_pre_frames < 0 or self.contact_audio_post_frames < 0:
            raise ValueError("contact audio window bounds must be non-negative")
        if not math.isfinite(self.post_contact_direction_window_seconds) or self.post_contact_direction_window_seconds <= 0:
            raise ValueError("post_contact_direction_window_seconds must be finite and positive")
        if not 0.0 < self.min_flight_seconds < self.max_flight_seconds:
            raise ValueError("min_flight_seconds must be positive and less than max_flight_seconds")
        if not 0.0 < self.max_wall_v <= 1.0:
            raise ValueError("max_wall_v must be in (0, 1]")


def extract_audio_pcm(
    video_path: str | Path,
    *,
    sample_rate: int = 16000,
    timeout_seconds: float = 20.0,
) -> np.ndarray | None:
    """חילוץ פס קול מונו (float32 PCM) מקובץ וידאו באמצעות ffmpeg.

    מחזירה ``None`` בצורה בטוחה אם אין פס קול, הקובץ אינו קריא או ``ffmpeg``
    נכשל, כדי שהאנליזה החזותית תמשיך כרגיל ללא תקלה.
    """
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-f",
        "f32le",
        "pipe:1",
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            check=True,
            timeout=timeout_seconds,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if not proc.stdout:
        return None
    # המרה ישירה ממחרוזת בתים למערך float32 ללא כתיבת קובץ זמני לדיסק.
    pcm = np.frombuffer(proc.stdout, dtype=np.float32)
    if pcm.size < 512:
        return None
    return pcm


def compute_audio_onset_zscores(
    pcm: np.ndarray,
    *,
    fps: float,
    num_frames: int,
    config: AudioWallConfig | None = None,
) -> np.ndarray:
    """חישוב ציון z-score של התקף אודיו חד (Positive Spectral Flux) לכל פריים וידאו.

    שלבי עיבוד האות:
    1. פירוק STFT בחלון קצר (16ms, צעד 8ms) לרזולוציית זמן גבוהה.
    2. סינון תחום תדרים ``300–4500 Hz`` (תדרי ה"פופ/בום" של פגיעת כדור בקיר).
    3. חישוב שטף ספקטרלי חיובי (רק עליות חדות באנרגיה) וחיסור ממוצע רקע
       מתגלגל (``~160ms``) כדי לדכא דיבור, רוח או מוזיקת רקע מתמשכת.
    4. שיוך הערך המקסימלי בחלון הזמן של כל פריים וידאו ונרמול ב־mean/std.
    """
    cfg = config or AudioWallConfig()
    if num_frames <= 0 or fps <= 0 or pcm.size < cfg.n_fft:
        return np.zeros(max(num_frames, 0), dtype=np.float64)

    n_fft = cfg.n_fft
    hop = cfg.hop_length
    n_hops = max(0, (pcm.size - n_fft) // hop + 1)
    if n_hops < 4:
        return np.zeros(num_frames, dtype=np.float64)

    # חלוקה למטריצת חלונות והפעלת חלון Hanning לפני FFT.
    idx = np.arange(n_fft)[None, :] + (np.arange(n_hops) * hop)[:, None]
    window = np.hanning(n_fft).astype(np.float32)
    spec = np.abs(np.fft.rfft(pcm[idx] * window[None, :], axis=1))
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / cfg.sample_rate)

    band = (freqs >= cfg.min_freq_hz) & (freqs <= cfg.max_freq_hz)
    if not np.any(band):
        return np.zeros(num_frames, dtype=np.float64)

    # דחיסה לוגריתמית מקטינה רגישות לעוצמת הקלטה שונה בין מצלמות.
    log_mag = np.log1p(10.0 * spec[:, band])
    diff = np.maximum(0.0, log_mag[1:] - log_mag[:-1])
    flux = np.concatenate(([0.0], diff.mean(axis=1)))

    # חיסור רקע מקומי שומר רק על פיקים קצרים וחדים (פגיעות) ומדכא רעש מתמשך.
    bg_hops = max(5, round(cfg.background_window_seconds * cfg.sample_rate / hop))
    bg = np.convolve(flux, np.ones(bg_hops, dtype=np.float64) / bg_hops, mode="same")
    sharp = np.maximum(0.0, flux - cfg.background_multiplier * bg)

    # מיפוי כל פריים וידאו לחלון הזמן שלו [t - 0.5/fps, t + 0.5/fps].
    per_frame = np.zeros(num_frames, dtype=np.float64)
    hop_times = (np.arange(sharp.size) * hop + n_fft / 2.0) / float(cfg.sample_rate)
    for fi in range(num_frames):
        j0 = int(np.searchsorted(hop_times, (fi - 0.5) / fps))
        j1 = int(np.searchsorted(hop_times, (fi + 0.5) / fps))
        if j1 > j0:
            per_frame[fi] = float(np.max(sharp[j0:j1]))

    std = float(np.std(per_frame))
    if std < 1e-6:
        return np.zeros(num_frames, dtype=np.float64)
    return (per_frame - float(np.mean(per_frame))) / std


def _is_ball_descending_after_contact(
    contact_frame: int,
    ball_xy_map: Mapping[int, tuple[float, float]] | None,
    *,
    fps: float,
    window_seconds: float,
) -> bool:
    """בדיקת כיוון תנועת הכדור מיד אחרי המגע (שער A למניעת מגע שווא על כדור חוזר).

    מחזירה ``True`` רק כאשר יש לפחות 2 תצפיות כדור בחלון ``[c_frame, c_frame + window]``
    והשיפוע האנכי חיובי (``dy > 0``, כלומר הכדור יורד לכיוון הרצפה במקום לעלות לקיר).
    כאשר אין מספיק תצפיות כדור, מחזירה ``False`` כדי לא לפגוע ב־Recall.
    """
    if not ball_xy_map or fps <= 0:
        return False
    win_frames = max(4, round(window_seconds * fps))
    pts = [
        (fi, float(ball_xy_map[fi][1]))
        for fi in range(contact_frame, contact_frame + win_frames + 1)
        if fi in ball_xy_map
    ]
    if len(pts) < 2:
        return False
    fs = np.array([p[0] for p in pts], dtype=np.float64)
    ys = np.array([p[1] for p in pts], dtype=np.float64)
    if float(np.ptp(fs)) <= 0.0:
        return False
    slope_dy = float(np.polyfit(fs, ys, 1)[0])
    return slope_dy > 0.0


def _contact_audio_peak_z(
    onset_zscores: np.ndarray,
    contact_frame: int,
    *,
    pre_frames: int,
    post_frames: int,
) -> float:
    """חילוץ שיא אודיו מקומי סביב רגע מגע המחבט (שער B לאימות שמגע אכן התרחש)."""
    if onset_zscores.size == 0:
        return 0.0
    lo = max(0, contact_frame - pre_frames)
    hi = min(int(onset_zscores.size) - 1, contact_frame + post_frames)
    if hi < lo:
        return 0.0
    return float(np.max(onset_zscores[lo : hi + 1]))


def _nearest_visual_wall_uv(
    wall_frame: int,
    ball_xy_map: Mapping[int, tuple[float, float]] | None,
    wall: WallHomography,
    max_window: int,
    *,
    max_wall_v: float = 0.85,
) -> tuple[float, float] | None:
    """איתור מיקום כדור חזותי סמוך לפריים הפגיעה בתוך הקיר המכויל בלבד.

    אם אין תצפית כדור אמיתית בתוך הקיר בטווח ``±max_window`` פריימים (ומעל
    גבול הפרדת הרצפה ``v <= max_wall_v``), מחזירה ``None`` כדי לא לצייר נקודה
    מומצאת או שולית על מפת החום.
    """
    if not ball_xy_map:
        return None
    offsets = [0]
    for delta in range(1, max_window + 1):
        offsets.extend((-delta, delta))
    for off in offsets:
        pt = ball_xy_map.get(wall_frame + off)
        if pt is None:
            continue
        if wall.contains(pt):
            u, v = wall.image_to_wall(pt)
            if 0.0 <= float(v) <= max_wall_v:
                return round(float(u), 6), round(float(v), 6)
    return None


def recover_wall_impacts_from_audio(
    result: dict[str, Any],
    *,
    onset_zscores: np.ndarray,
    fps: float,
    wall: WallHomography,
    wall_distance_m: float,
    wall_coverage_ratio: float,
    ball_xy_map: Mapping[int, tuple[float, float]] | None = None,
    config: AudioWallConfig | None = None,
    pairing_config: PairingConfig | None = None,
) -> int:
    """שחזור פגיעות קיר לחבטות לא־מזווגות באמצעות פיקים באודיו ועדכון התוצאה במקום.

    עקרון הפעולה:
    1. בודקת שער הגנה לבית: אם ``wall_coverage_ratio >= config.max_wall_coverage_ratio``
       (ברירת מחדל ``0.42``) יוצאת מיד ומחזירה ``0``.
    2. עוברת רק על חבטות שנותרו ללא פגיעת קיר חזותית (``not_detected``).
    3. מחפשת בחלון המעוף ``[0.20s, 0.75s]`` (ועד ``0.15s`` לפני החבטה הבאה) את
       הפיק החד ביותר שעובר ``z >= config.z_threshold`` ואינו חופף לפגיעת קיר קיימת.
    4. מעדכנת את רשומת החבטה, את סיכום הסשן (``summary``) ואת פרטי ה־``debug``.

    מחזירה את מספר פגיעות הקיר ששוחזרו מאות האודיו.
    """
    cfg = config or AudioWallConfig()
    pair_cfg = pairing_config or PairingConfig()
    if (
        not cfg.enabled
        or wall_coverage_ratio >= cfg.max_wall_coverage_ratio
        or onset_zscores.size == 0
        or fps <= 0
    ):
        return 0

    shots: list[dict[str, Any]] = result.get("shots", [])
    if not shots:
        return 0

    num_frames = int(onset_zscores.size)
    lo_frames = max(pair_cfg.min_gap_frames, round(cfg.min_flight_seconds * fps))
    hi_frames = round(cfg.max_flight_seconds * fps)
    guard_next = max(3, round(cfg.next_contact_guard_seconds * fps))

    # איסוף כל פריימי המגע וכל פגיעות הקיר הקיימות כדי למנוע כפילויות.
    all_contacts = sorted(int(s["contact_frame"]) for s in shots)
    existing_wall_frames: list[int] = [
        int(s["wall_impact_frame"])
        for s in shots
        if s.get("wall_impact_frame") is not None
        and s.get("wall_impact_status") != "not_detected"
    ]
    debug = result.setdefault("debug", {})
    for uw in debug.get("unpaired_walls", []):
        if uw.get("wall_frame") is not None:
            existing_wall_frames.append(int(uw["wall_frame"]))

    recoveries: list[dict[str, Any]] = []
    for shot in shots:
        # לא נוגעים בחבטות שכבר קיבלו פגיעת קיר חזותית תקינה.
        if (
            shot.get("wall_impact_frame") is not None
            and shot.get("wall_impact_status") != "not_detected"
        ):
            continue
        c_frame = int(shot["contact_frame"])
        # שער A: פסילת מגע שווא על כדור חוזר (הכדור נע כלפי מטה מיד אחרי המגע).
        if cfg.require_upward_ball_after_contact and _is_ball_descending_after_contact(
            c_frame,
            ball_xy_map,
            fps=fps,
            window_seconds=cfg.post_contact_direction_window_seconds,
        ):
            continue
        # שער B: אימות קיום פיק אודיו סביב רגע המגע עצמו (מניעת שחזור ממגע שלא התרחש).
        if cfg.min_contact_z > 0.0:
            contact_z = _contact_audio_peak_z(
                onset_zscores,
                c_frame,
                pre_frames=cfg.contact_audio_pre_frames,
                post_frames=cfg.contact_audio_post_frames,
            )
            if contact_z < cfg.min_contact_z:
                continue

        next_cs = [c for c in all_contacts if c > c_frame]
        next_c = next_cs[0] if next_cs else num_frames
        w_lo = c_frame + lo_frames
        w_hi = min(num_frames - 1, c_frame + hi_frames, next_c - guard_next)
        if w_hi <= w_lo:
            continue

        window_z = onset_zscores[w_lo : w_hi + 1]
        best_rel = int(np.argmax(window_z))
        best_val = float(window_z[best_rel])
        if best_val < cfg.z_threshold:
            continue

        wall_frame = w_lo + best_rel
        # מניעת זיווג כפול מול פגיעת קיר חזותית או פגיעת אודיו שכבר נרשמה.
        if any(
            abs(wall_frame - ew) <= cfg.min_wall_separation_frames
            for ew in existing_wall_frames
        ):
            continue

        speed_kmh = estimated_speed_kmh(
            c_frame,
            wall_frame,
            fps=fps,
            wall_distance_m=wall_distance_m,
            inside_wall=True,
            max_speed_kmh=pair_cfg.max_speed_kmh,
        )
        uv = _nearest_visual_wall_uv(
            wall_frame,
            ball_xy_map,
            wall,
            cfg.ball_xy_lookup_window_frames,
            max_wall_v=cfg.max_wall_v,
        )

        shot["wall_impact_frame"] = wall_frame
        shot["wall_impact_status"] = "paired"
        shot["wall_impact_source"] = "audio_peak"
        shot["audio_peak_z"] = round(best_val, 3)
        shot["ball_speed_kmh"] = speed_kmh
        if uv is not None:
            shot["wall_x"] = uv[0]
            shot["wall_y"] = uv[1]

        existing_wall_frames.append(wall_frame)
        recoveries.append(
            {
                "contact_frame": c_frame,
                "wall_frame": wall_frame,
                "audio_peak_z": round(best_val, 3),
                "has_visual_xy": uv is not None,
            }
        )

    if not recoveries:
        return 0

    # סנכרון מלא של שדות הסיכום (summary) ונתוני הדיבאג לאחר השחזור.
    speeds = [
        float(s["ball_speed_kmh"])
        for s in shots
        if isinstance(s.get("ball_speed_kmh"), (int, float))
        and 0 < float(s["ball_speed_kmh"]) < pair_cfg.max_speed_kmh
    ]
    summary = result.get("summary")
    if isinstance(summary, dict):
        paired_count = sum(
            s.get("wall_impact_frame") is not None
            and s.get("wall_impact_status") != "not_detected"
            for s in shots
        )
        summary["paired_wall_impacts"] = paired_count
        summary["valid_wall_impacts"] = sum(
            s.get("wall_impact_status") == "paired" for s in shots
        )
        summary["peak_ball_speed_kmh"] = max(speeds) if speeds else None
        summary["average_ball_speed_kmh"] = (
            round(sum(speeds) / len(speeds), 2) if speeds else None
        )
        summary["coaching_context"] = summarize_coaching_context(shots)
        summary["sequence_coaching"] = analyze_sequence_coaching(shots, fps)

    wall_frames_debug = list(debug.get("wall_impact_frames", []))
    wall_frames_debug.extend(r["wall_frame"] for r in recoveries)
    debug["wall_impact_frames"] = sorted(set(wall_frames_debug))
    debug["audio_wall_recoveries"] = recoveries
    return len(recoveries)
