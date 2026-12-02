"""Compare frozen detector on labeled train/validation sessions, excluding session04."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import cv2
from rfdetr import RFDETRSmall

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.evaluate_new_detector_session05 import LABELS, WEIGHTS, sha256

OUT = ROOT / 'outputs/session_comparison_new_detector_20261127'
SESSIONS = {
    'session01': ('20261114T194135Z', '20261114T132556Z', 'right'),
    'session02': ('kalman-baseline-v1', 'train-v1', 'right'),
    'session03': ('kalman-baseline-v1', 'validation-v1', 'left'),
    'session06': ('kalman-baseline-v1', 'train-v1', 'left'),
}

def main() -> None:
    os.environ.setdefault('HF_HUB_OFFLINE', '1')
    os.environ.setdefault('DO_NOT_TRACK', '1')
    model = RFDETRSmall(pretrain_weights=str(WEIGHTS), num_classes=3, device='cuda')
    for session, (baseline_id, pose_id, hand) in SESSIONS.items():
        print(f'Processing {session}', flush=True)
        baseline = ROOT / 'artifacts/runs/tracking' / session / baseline_id
        old = json.loads((baseline / 'manifest.json').read_text(encoding='utf-8'))
        video = ROOT / 'data/raw' / f'{session}.mp4'
        labels = json.loads((ROOT / 'data/annotations' / f'{session}.annotations.v2.json').read_text(encoding='utf-8'))
        if sha256(video).upper() != old['video_sha256'] or labels['video_sha256'] != old['video_sha256']:
            raise ValueError(f'{session}: video identity mismatch')
        dest = OUT / session / 'new'
        dest.mkdir(parents=True, exist_ok=True)
        # Keep all labels for pairing; contacts explicitly exclude non-certain references.
        evaluation_labels = OUT / session / 'evaluation_annotations.json'
        evaluation_labels.write_text(json.dumps(labels, ensure_ascii=False, indent=2), encoding='utf-8')
        final = dest / 'detections.jsonl'
        manifest = dest / 'manifest.json'
        if not manifest.exists():
            partial = dest / 'detections.partial.jsonl'
            cap = cv2.VideoCapture(str(video))
            if not cap.isOpened():
                raise RuntimeError(f'Cannot open {video}')
            count = 0
            with partial.open('w', encoding='utf-8') as stream:
                while True:
                    ok, frame = cap.read()
                    if not ok:
                        break
                    h, w = frame.shape[:2]
                    pred = model.predict(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), threshold=0.5)
                    rows = []
                    for box, confidence, class_id in zip(pred.xyxy, pred.confidence, pred.class_id):
                        category = int(class_id)
                        if category not in range(len(LABELS)):
                            raise ValueError(f'Unexpected class {category}')
                        x1, y1, x2, y2 = map(float, box)
                        rows.append({'class': LABELS[category], 'confidence': float(confidence),
                                     'x': (x1+x2)/2, 'y': (y1+y2)/2,
                                     'width': x2-x1, 'height': y2-y1})
                    stream.write(json.dumps({'predictions': {'image': {'width': w, 'height': h},
                                 'predictions': rows}}, separators=(',', ':')) + '\n')
                    count += 1
                    if count % 100 == 0:
                        print(f'{session}: {count} frames', flush=True)
            cap.release()
            if count != labels['total_frames']:
                raise ValueError(f'{session}: expected {labels["total_frames"]}, decoded {count}')
            partial.replace(final)
            old.update({'detections': str(final), 'detections_sha256': sha256(final).upper(),
                        'run_id': f'{session}_new_detector_frozen_20261127',
                        'model_sha256': sha256(WEIGHTS).upper(), 'status': 'completed',
                        'scope': 'new_local_detector_comparison_no_event_tuning',
                        'completed_at': datetime.now(UTC).isoformat()})
            manifest.write_text(json.dumps(old, indent=2), encoding='utf-8')
        allow = ['--allow-validation'] if session == 'session03' else []
        pose = ROOT / 'artifacts/runs/pose' / session / pose_id
        python = ROOT / '.venv/Scripts/python.exe'
        for name, source in [('old', baseline), ('new', dest)]:
            base = OUT / session / name
            contact, wall, pair = (base / p for p in ('contact_v2', 'wall_v2', 'pairing_v2'))
            if not (contact / 'manifest.json').exists():
                subprocess.run([str(python), str(ROOT / 'scripts/experiment_contacts.py'), '--baseline', str(source), '--output', str(contact), '--annotations', str(evaluation_labels), '--ignore-non-certain', *allow], check=True, stdout=subprocess.DEVNULL)
            if not (wall / 'manifest.json').exists():
                subprocess.run([str(python), str(ROOT / 'scripts/experiment_wall_impacts.py'), '--baseline', str(source), '--contact-experiment', str(contact), '--output', str(wall), '--annotations', str(evaluation_labels), '--direction-rule', 'impulse', *allow], check=True, stdout=subprocess.DEVNULL)
            if not (pair / 'manifest.json').exists():
                subprocess.run([str(python), str(ROOT / 'scripts/experiment_pairing.py'), '--contact-experiment', str(contact), '--wall-experiment', str(wall), '--output', str(pair), '--baseline', str(source), '--pose', str(pose), '--handedness', hand, *allow], check=True, stdout=subprocess.DEVNULL)
        print(f'{session}: complete', flush=True)

if __name__ == '__main__':
    main()
