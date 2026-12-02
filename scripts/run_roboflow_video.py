"""Submit a dataset video to Roboflow batch inference and preserve raw results."""

from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import io
import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/manifests/video_manifest.csv"
RAW_DIR = ROOT / "data/raw"


@dataclass(frozen=True, slots=True)
class RoboflowSettings:
    api_key: str
    model_id: str
    model_version: int


def load_settings(env_path: Path) -> RoboflowSettings:
    values = dotenv_values(env_path)
    missing = [
        key
        for key in ("ROBOFLOW_API_KEY", "ROBOFLOW_MODEL_ID", "ROBOFLOW_MODEL_VERSION")
        if not values.get(key)
    ]
    if missing:
        raise ValueError(f"Missing Roboflow settings in {env_path}: {', '.join(missing)}")
    try:
        version = int(values["ROBOFLOW_MODEL_VERSION"])
    except (TypeError, ValueError) as exc:
        raise ValueError("ROBOFLOW_MODEL_VERSION must be an integer") from exc
    return RoboflowSettings(str(values["ROBOFLOW_API_KEY"]), str(values["ROBOFLOW_MODEL_ID"]), version)


def resolve_session(session_id: str, *, allow_test: bool = False) -> tuple[dict[str, str], Path]:
    with MANIFEST.open(encoding="utf-8", newline="") as handle:
        rows = {row["session_id"]: row for row in csv.DictReader(handle)}
    if session_id not in rows:
        raise ValueError(f"Unknown session: {session_id}")
    row = rows[session_id]
    if row["included"].lower() != "true" or row["split"] == "excluded":
        raise ValueError(f"{session_id} is excluded from the active experiment")
    if row["split"] == "test" and not allow_test:
        raise ValueError("The final test is sealed; pass --allow-test only after criteria freeze")
    video_path = RAW_DIR / row["active_filename"]
    if not video_path.is_file():
        raise FileNotFoundError(f"Missing source video: {video_path}")
    return row, video_path


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def resolve_model(
    settings: RoboflowSettings,
    *,
    factory: Callable[..., Any] | None = None,
) -> Any:
    if factory is None:
        from roboflow import Roboflow

        factory = Roboflow
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        client = factory(api_key=settings.api_key)
        project = client.project(settings.model_id)
        version = project.version(settings.model_version)
        if version.model is not None:
            return version.model
        trained_models = version.models()
        if len(trained_models) != 1:
            raise ValueError(
                "Expected exactly one trained model for the dataset version; "
                f"found {len(trained_models)}"
            )
        return trained_models[0]


def run(
    session_id: str,
    *,
    env_path: Path,
    output_dir: Path,
    fps: int = 30,
    validate_only: bool = False,
    allow_test: bool = False,
    factory: Callable[..., Any] | None = None,
) -> Path | None:
    if not 1 <= fps <= 120:
        raise ValueError("fps must be between 1 and 120")
    settings = load_settings(env_path)
    row, video_path = resolve_session(session_id, allow_test=allow_test)
    model = resolve_model(settings, factory=factory)
    if validate_only:
        return None

    manifest_path = output_dir / "job_manifest.json"
    raw_results_path = output_dir / "raw_results.json"
    if raw_results_path.is_file():
        return raw_results_path

    if manifest_path.is_file():
        job_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        job_id = job_manifest["job_id"]
    else:
        job_id, _signed_url, _expires = model.predict_video(
            str(video_path),
            fps=fps,
            prediction_type="batch-video",
        )
        job_manifest = {
            "schema_version": 1,
            "status": "submitted",
            "job_id": job_id,
            "session_id": session_id,
            "split": row["split"],
            "source_video": str(video_path.relative_to(ROOT)).replace("\\", "/"),
            "source_video_sha256": file_sha256(video_path),
            "model_id": settings.model_id,
            "model_version": settings.model_version,
            "inference_fps": fps,
            "submitted_at": datetime.now(UTC).isoformat(),
        }
        atomic_json(manifest_path, job_manifest)

    results = model.poll_until_video_results(job_id)
    atomic_json(raw_results_path, results)
    job_manifest["status"] = "completed"
    job_manifest["completed_at"] = datetime.now(UTC).isoformat()
    job_manifest["outputs"] = {"raw_results": raw_results_path.name}
    atomic_json(manifest_path, job_manifest)
    return raw_results_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session_id")
    parser.add_argument("--env", type=Path, default=ROOT / ".env")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--allow-test", action="store_true")
    args = parser.parse_args()
    output = args.output or ROOT / "artifacts/roboflow" / f"{args.session_id}_pose_coverage" / "conf50"
    try:
        result = run(
            args.session_id,
            env_path=args.env,
            output_dir=output,
            fps=args.fps,
            validate_only=args.validate_only,
            allow_test=args.allow_test,
        )
    except Exception as exc:
        raise SystemExit(f"Roboflow operation failed ({type(exc).__name__})") from exc
    print("Roboflow authentication and model access: OK" if result is None else f"Saved: {result}")


if __name__ == "__main__":
    main()
