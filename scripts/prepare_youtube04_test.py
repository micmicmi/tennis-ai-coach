"""Freeze held-out detector protocol and sample frames before seeing predictions."""
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
VIDEO = ROOT / 'data/processed/youtube_wall_20s_/video_04_test_target.mp4'
IMAGES = ROOT / 'data/processed/youtube_training_frames_v1/test/video_04_test_target'
PROTOCOL = ROOT / 'data/manifests/youtube04_heldout_test_20261127.json'
WEIGHTS = {
    'existing': ('models/roboflow_existing_rfdetr_small/weights_zero_based.pt', '5a032fae8cf3c4ab49d9a37df41142a314c40e9c2df9e8888f0dd0dac3aa868f'),
    'candidate': ('outputs/youtube_local_rfdetr_round2/checkpoint_best_total.pth', '595f07e5fc15061b34a242e99bd46af150b2d223e445e1647a66f778b206b2e2'),
}

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def main():
    if PROTOCOL.exists() or IMAGES.exists():
        raise FileExistsError('Held-out protocol or frames already exist; do not overwrite')
    entries = json.loads((VIDEO.parent / 'manifest.json').read_text(encoding='utf-8'))
    row = next(x for x in entries if x['output'] == VIDEO.name)
    if row['proposed_split'] != 'test' or digest(VIDEO) != row['output_sha256']:
        raise ValueError('Test video identity or split mismatch')
    for path, expected in WEIGHTS.values():
        if digest(ROOT / path) != expected:
            raise ValueError(f'Checkpoint mismatch: {path}')
    protocol = {'status': 'prepared_unlabeled', 'created_at_utc': datetime.now(UTC).isoformat(),
                'split': 'test', 'video': str(VIDEO.relative_to(ROOT)), 'video_sha256': digest(VIDEO),
                'weights': {k: {'path': p, 'sha256': h} for k, (p, h) in WEIGHTS.items()},
                'sampling': 'every 30th decoded frame, starting at 0',
                'frame_indices': list(range(0, row['video_frames'], 30)),
                'annotation': 'blind manual labeling and review before model inference',
                'metrics': 'COCO mAP@50 aggregate and per-class, same evaluation for both checkpoints',
                'evaluation_purpose': 'held-out assessment, no tuning or model selection on test',
                'event_metrics': 'pending independent event labels and appropriate wall calibration'}
    PROTOCOL.parent.mkdir(parents=True, exist_ok=True)
    PROTOCOL.write_text(json.dumps(protocol, indent=2), encoding='utf-8')
    IMAGES.mkdir(parents=True)
    capture = cv2.VideoCapture(str(VIDEO))
    if not capture.isOpened():
        raise ValueError('Cannot open test video')
    samples = []
    count = 0
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        if count in protocol['frame_indices']:
            path = IMAGES / f'frame_{count:06d}.png'
            if not cv2.imwrite(str(path), frame):
                raise ValueError(f'Could not save {path}')
            samples.append({'frame_index': count, 'path': str(path.relative_to(ROOT)), 'sha256': digest(path)})
        count += 1
    capture.release()
    if count != row['video_frames'] or len(samples) != len(protocol['frame_indices']):
        raise ValueError(f'Unexpected frame count: {count}, sampled {len(samples)}')
    protocol.update({'status': 'frames_prepared_unlabeled', 'decoded_frames': count, 'frames': samples})
    PROTOCOL.write_text(json.dumps(protocol, indent=2), encoding='utf-8')
    print(f'Prepared {len(samples)} frames from {count}; no model predictions generated.')

if __name__ == '__main__':
    main()
