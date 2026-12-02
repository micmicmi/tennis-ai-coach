"""Write visually estimated review drafts, without running either test model."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / 'data/processed/youtube_training_frames_v1/test/video_04_test_target'
OUT = ROOT / 'data/annotations/youtube_training_v1/drafts/test/video_04_test_target'
# Approximate visual estimates in original 1080x1920 pixels; all require review.
# A missing ball is not a verified negative and a partly obscured racket needs inspection.
BOXES = {
    0:   {'player': [755, 846, 989, 1428], 'tennis_racket': [675, 1141, 831, 1272]},
    30:  {'player': [742, 862, 1014, 1420], 'tennis_racket': [708, 1127, 893, 1231], 'tennis_ball': [700, 764, 725, 790]},
    60:  {'player': [760, 891, 907, 1379], 'tennis_racket': [766, 852, 803, 1076], 'tennis_ball': [539, 1221, 561, 1243]},
    90:  {'player': [580, 902, 741, 1353], 'tennis_racket': [617, 833, 676, 982], 'tennis_ball': [268, 955, 282, 970]},
    120: {'player': [650, 886, 849, 1439], 'tennis_racket': [673, 930, 722, 1064], 'tennis_ball': [397, 1281, 423, 1307]},
    150: {'player': [780, 843, 1080, 1490], 'tennis_racket': [660, 1045, 846, 1150], 'tennis_ball': [249, 990, 262, 1004]},
    180: {'player': [583, 953, 906, 1387], 'tennis_racket': [696, 1155, 826, 1249], 'tennis_ball': [388, 1073, 409, 1096]},
    210: {'player': [629, 885, 791, 1376], 'tennis_racket': [512, 975, 648, 1080], 'tennis_ball': [329, 993, 344, 1007]},
    240: {'player': [750, 902, 980, 1399], 'tennis_racket': [827, 879, 874, 973], 'tennis_ball': [374, 991, 392, 1009]},
    270: {'player': [573, 895, 818, 1442], 'tennis_racket': [610, 916, 660, 1057], 'tennis_ball': [260, 1174, 283, 1196]},
    300: {'player': [516, 849, 729, 1455], 'tennis_racket': [455, 932, 580, 1083], 'tennis_ball': [264, 971, 280, 989]},
    330: {'player': [838, 839, 1080, 1519], 'tennis_racket': [702, 916, 875, 1027], 'tennis_ball': [486, 1007, 512, 1034]},
    360: {'player': [681, 809, 954, 1502], 'tennis_racket': [556, 900, 708, 1060], 'tennis_ball': [265, 1164, 283, 1183]},
}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    targets = [OUT / f'frame_{n:06d}.json' for n in BOXES]
    if any(path.exists() for path in targets):
        raise FileExistsError('Existing annotation detected; refusing to overwrite')
    for n, objects in BOXES.items():
        image = IMAGES / f'frame_{n:06d}.png'
        payload = {'status': 'visual_estimate_needs_review', 'annotator': 'assistant_visual_estimate',
                   'reviewer': None, 'source_image': image.relative_to(ROOT).as_posix(),
                   'source_image_sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
                   'split': 'test', 'video': 'video_04_test_target.mp4', 'frame_index': n,
                   'image_width': 1080, 'image_height': 1920, 'coordinate_format': 'xyxy_pixels',
                   'boxes': [{'class': kind, 'xyxy': coords} for kind, coords in objects.items()],
                   'note': 'Approximate visual draft; inspect every box and missing/uncertain objects before evaluation. No detector predictions used.'}
        (OUT / f'frame_{n:06d}.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {len(BOXES)} draft annotations requiring review.')

if __name__ == '__main__':
    main()
