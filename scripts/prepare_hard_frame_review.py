"""Prepare unlabelled hard-frame review candidates from verified saved detections."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'outputs/youtube_01_03_comparison_20261129'
DEST = ROOT / 'outputs/hard_frame_review_20261129'


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(path: Path) -> list[list[dict]]:
    with path.open(encoding='utf-8') as stream:
        return [json.loads(line)['predictions']['predictions'] for line in stream]


def center_inside_shoe_area(ball: dict, player: dict) -> bool:
    left = player['x'] - .55 * player['width']
    right = player['x'] + .55 * player['width']
    top = player['y'] + .25 * player['height']
    bottom = player['y'] + .58 * player['height']
    return left <= ball['x'] <= right and top <= ball['y'] <= bottom


def select(old: list[list[dict]], trained: list[list[dict]]) -> list[dict]:
    # Grid persistence suggests fixed background; it is a review cue, not a label.
    grid = Counter()
    for detections in old:
        cells = {(round(b['x'] / 30), round(b['y'] / 30)) for b in detections if b['class'] == 'tennis_ball'}
        grid.update(cells)
    candidates: dict[str, list[tuple[float, int]]] = {k: [] for k in ('shoe_area', 'persistent_location', 'multiple_balls', 'no_ball')}
    for index, (detections, other) in enumerate(zip(old, trained, strict=True)):
        balls = [d for d in detections if d['class'] == 'tennis_ball']
        players = [d for d in detections if d['class'] == 'player']
        shoes = [b for b in balls if any(center_inside_shoe_area(b, p) for p in players)]
        static = [b for b in balls if grid[(round(b['x']/30), round(b['y']/30))] >= 8]
        if shoes:
            candidates['shoe_area'].append((max(b['confidence'] for b in shoes), index))
        if static:
            candidates['persistent_location'].append((max(grid[(round(b['x']/30), round(b['y']/30))] for b in static), index))
        if len(balls) > 1:
            candidates['multiple_balls'].append((len(balls) + max(b['confidence'] for b in balls), index))
        if not balls and any(d['class'] == 'tennis_ball' for d in other):
            candidates['no_ball'].append((1, index))
    selected: list[dict] = []
    for group, values in candidates.items():
        # Greedy spacing reduces near-duplicate frames, including across categories.
        for score, index in sorted(values, key=lambda item: (-item[0], item[1])):
            if all(abs(index - item['frame']) >= 12 for item in selected):
                selected.append({'frame': index, 'reason': group, 'selection_score': score})
                if sum(item['reason'] == group for item in selected) == 4:
                    break
    return sorted(selected, key=lambda item: item['frame'])


def draw(frame: np.ndarray, detections: list[dict], index: int, reason: str) -> np.ndarray:
    canvas = frame.copy()
    balls = sorted((d for d in detections if d['class'] == 'tennis_ball'), key=lambda d: -d['confidence'])
    for rank, ball in enumerate(balls):
        x, y = round(ball['x']), round(ball['y'])
        color = (0, 0, 255) if rank == 0 else (0, 255, 255)
        radius = max(15, round(max(ball['width'], ball['height']) / 2) + 4)
        cv2.circle(canvas, (x, y), radius, color, 3)
        cv2.putText(canvas, f'{rank+1} {ball["confidence"]:.2f}', (max(0, x-25), max(30, y-20)), cv2.FONT_HERSHEY_SIMPLEX, .75, color, 2, cv2.LINE_AA)
    cv2.rectangle(canvas, (0, 0), (min(canvas.shape[1], 650), 65), (0, 0, 0), -1)
    cv2.putText(canvas, f'frame {index} / {reason}', (8, 43), cv2.FONT_HERSHEY_SIMPLEX, .85, (255, 255, 255), 2, cv2.LINE_AA)
    return canvas


def main() -> None:
    if DEST.exists():
        raise FileExistsError(f'Refusing to overwrite {DEST}')
    manifest = json.loads((SOURCE / 'manifest.json').read_text(encoding='utf-8'))
    for record in (*manifest['videos'].values(), *manifest['weights'].values()):
        if digest(ROOT / record['path']) != record['sha256']:
            raise ValueError(f'Input hash mismatch: {record["path"]}')
    report = {'status': 'review_candidates_not_ground_truth', 'model': manifest['weights'], 'confidence': manifest['confidence'],
              'split_policy': {'01': 'training source; edited clip', '02': 'training source', '03': 'validation source; keep out of training'}, 'videos': {}}
    DEST.mkdir(parents=True)
    for name, video in manifest['videos'].items():
        original_path = SOURCE / f'original_{name}.jsonl'
        trained_path = SOURCE / f'youtube_trained_{name}.jsonl'
        old, trained = load(original_path), load(trained_path)
        if len(old) != len(trained):
            raise ValueError('Detection counts differ')
        picked = select(old, trained)
        folder = DEST / f'youtube_{name}'
        folder.mkdir()
        cap = cv2.VideoCapture(str(ROOT / video['path']))
        if not cap.isOpened() or int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) != len(old):
            raise ValueError(f'Video frame count mismatch for {name}')
        fps = cap.get(cv2.CAP_PROP_FPS)
        tiles = []
        for item in picked:
            idx = item['frame']
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame = cap.read()
            if not ok:
                raise ValueError(f'Unable to decode {name} frame {idx}')
            clean = folder / f'frame_{idx:06d}.png'
            marked = folder / f'frame_{idx:06d}_review.jpg'
            if not cv2.imwrite(str(clean), frame) or not cv2.imwrite(str(marked), draw(frame, old[idx], idx, item['reason'])):
                raise OSError('Unable to write review image')
            item.update({'time_seconds': round(idx / fps, 3), 'clean_image': str(clean.relative_to(ROOT)),
                         'review_image': str(marked.relative_to(ROOT)), 'original_model_ball_predictions': [d for d in old[idx] if d['class'] == 'tennis_ball'],
                         'previous_youtube_model_ball_predictions': [d for d in trained[idx] if d['class'] == 'tennis_ball']})
            if name == '01':
                item['source_frame_before_edit'] = idx if idx < 543 else idx + 3
            tile = cv2.resize(draw(frame, old[idx], idx, item['reason']), (270, 480))
            tiles.append(tile)
        cap.release()
        for start in range(0, len(tiles), 8):
            batch = tiles[start:start+8]
            while len(batch) < 8:
                batch.append(np.zeros_like(tiles[0]))
            sheet = np.vstack((np.hstack(batch[:4]), np.hstack(batch[4:])))
            if not cv2.imwrite(str(folder / f'overview_{start//8+1}.jpg'), sheet):
                raise OSError('Unable to write overview')
        report['videos'][name] = {'video': video, 'fps': fps, 'total_frames': len(old),
                                  'detection_sha256': {'original': digest(original_path), 'previous_youtube': digest(trained_path)},
                                  'selection_counts': dict(Counter(i['reason'] for i in picked)), 'candidates': picked}
        print(name, len(picked), report['videos'][name]['selection_counts'], flush=True)
    (DEST / 'manifest.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
