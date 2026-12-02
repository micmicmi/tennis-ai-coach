"""Freeze reviewed YouTube 04 boxes and compare both fixed checkpoints."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/youtube04_heldout_test_20261127'
PROTOCOL = ROOT / 'data/manifests/youtube04_heldout_test_20261127.json'
DRAFTS = ROOT / 'data/annotations/youtube_training_v1/drafts/test/video_04_test_target'
TRAIN = ROOT / 'data/processed/youtube_round_combined_v1/train/_annotations.coco.json'

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def prepare():
    if OUT.exists():
        raise FileExistsError('Refusing to overwrite an existing held-out test')
    protocol = json.loads(PROTOCOL.read_text(encoding='utf-8'))
    if protocol['status'] != 'frames_prepared_unlabeled':
        raise ValueError('Unexpected protocol state')
    categories = json.loads(TRAIN.read_text(encoding='utf-8'))['categories']
    cat_ids = {c['name']: c['id'] for c in categories}
    images, annotations, frozen = [], [], []
    samples = {x['frame_index']: x for x in protocol['frames']}
    for index in protocol['frame_indices']:
        draft = DRAFTS / f'frame_{index:06d}.json'
        raw = draft.read_bytes()
        d = json.loads(raw)
        image = ROOT / d['source_image']
        if (index != d['frame_index'] or d['split'] != 'test' or
                sha(image) != d['source_image_sha256'] or sha(image) != samples[index]['sha256']):
            raise ValueError(f'Annotation provenance mismatch at frame {index}')
        image_id = len(images) + 1
        images.append({'id': image_id, 'file_name': image.name, 'width': 1080, 'height': 1920})
        for box in d['boxes']:
            x1, y1, x2, y2 = box['xyxy']
            if box['class'] not in cat_ids or not (0 <= x1 < x2 <= 1080 and 0 <= y1 < y2 <= 1920):
                raise ValueError(f'Invalid box at frame {index}')
            annotations.append({'id': len(annotations) + 1, 'image_id': image_id,
                'category_id': cat_ids[box['class']], 'bbox': [x1, y1, x2-x1, y2-y1],
                'area': (x2-x1)*(y2-y1), 'iscrowd': 0, 'segmentation': []})
        frozen.append((draft, raw, image))
    for spec in protocol['weights'].values():
        if sha(ROOT / spec['path']) != spec['sha256']:
            raise ValueError('Checkpoint does not match frozen test protocol')
    (OUT / 'approved_annotations').mkdir(parents=True)
    for draft, raw, _ in frozen:
        (OUT / 'approved_annotations' / draft.name).write_bytes(raw)
    coco = {'info': {'description': 'YouTube 04 held-out test; approved visual estimate'},
            'licenses': [], 'images': images, 'annotations': annotations, 'categories': categories}
    for label, category_id in [('all', None)] + [(c['name'], c['id']) for c in categories]:
        target = OUT / 'datasets' / label
        (target / 'train').mkdir(parents=True)
        (target / 'valid').mkdir()
        shutil.copy2(TRAIN, target / 'train/_annotations.coco.json')
        for _, _, image in frozen:
            shutil.copy2(image, target / 'valid' / image.name)
        subset = dict(coco)
        if category_id is not None:
            subset['annotations'] = [a for a in annotations if a['category_id'] == category_id]
        (target / 'valid/_annotations.coco.json').write_text(json.dumps(subset), encoding='utf-8')
    receipt = {'status': 'labels_frozen_before_inference', 'approved_at_utc': datetime.now(UTC).isoformat(),
               'approval': 'User confirmed proposed boxes are accurate in conversation.',
               'annotation_method': 'Assistant visual estimates without detector predictions; user approved',
               'frozen_draft_sha256': {f.name: hashlib.sha256(raw).hexdigest() for f, raw, _ in frozen},
               'images': len(images), 'boxes_by_class': {c['name']: sum(a['category_id'] == c['id'] for a in annotations) for c in categories},
               'protocol_sha256': sha(PROTOCOL), 'weights': protocol['weights']}
    (OUT / 'labels_receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print(f'Frozen {len(images)} approved images and {len(annotations)} boxes.', flush=True)

def evaluate():
    os.environ.setdefault('HF_HUB_OFFLINE', '1')
    os.environ.setdefault('DO_NOT_TRACK', '1')
    from rfdetr import RFDETRSmall
    receipt = json.loads((OUT / 'labels_receipt.json').read_text(encoding='utf-8'))
    results = {}
    for label, spec in receipt['weights'].items():
        if sha(ROOT / spec['path']) != spec['sha256']:
            raise ValueError('Frozen checkpoint has changed')
        model = RFDETRSmall(pretrain_weights=str(ROOT / spec['path']), num_classes=3, device='cuda')
        results[label] = {}
        for group in ('all', 'player', 'tennis_ball', 'tennis_racket'):
            print(f'Evaluating {label}: {group}', flush=True)
            metric = model.evaluate(split='val', dataset_dir=str(OUT / 'datasets' / group),
                device='cuda', batch_size=1, num_workers=0, multi_scale=False, use_ema=False,
                tensorboard=False, run_test=False)
            results[label][group] = float(metric['val/mAP_50'])
        del model
    (OUT / 'results_map50.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    print('Evaluation complete; results_map50.json written.', flush=True)

if __name__ == '__main__':
    prepare()
    evaluate()
