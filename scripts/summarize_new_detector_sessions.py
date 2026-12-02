"""Summarize the frozen event comparisons at both tolerances."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/session_comparison_new_detector_20261127'

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def main():
    summary = {}
    for session in ('session01', 'session02', 'session03', 'session06'):
        labels = read(OUT / session / 'evaluation_annotations.json')
        strokes = {e['frame']: e['stroke'] for e in labels['events']
                   if e['event_type'] == 'contact' and e['certainty'] == 'certain'
                   and e['stroke'] in ('forehand', 'backhand')}
        summary[session] = {}
        for model in ('old', 'new'):
            base = OUT / session / model
            result = {}
            for kind in ('contact', 'wall', 'pairing'):
                payload = read(base / f'{kind}_v2/kalman.json')
                result[kind] = {tol: {key: payload['evaluation'][tol][key]
                                for key in ('tp', 'fp', 'fn', 'precision', 'recall', 'f1')}
                                for tol in ('3', '5')}
            contact = read(base / 'contact_v2/kalman.json')
            pair = read(base / 'pairing_v2/kalman.json')
            predictions = {p['contact_frame']: p['stroke']
                           for p in pair['pairs'] + pair['unpaired_contacts']}
            matched = [{'reference_frame': m['reference'], 'prediction_frame': m['prediction'],
                        'reference': strokes[m['reference']],
                        'prediction': predictions.get(m['prediction'], 'unknown')}
                       for m in contact['evaluation']['5']['matches'] if m['reference'] in strokes]
            result['stroke'] = {'correct': sum(m['reference'] == m['prediction'] for m in matched),
                                'total': len(matched), 'matches': matched}
            summary[session][model] = result
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2))

if __name__ == '__main__':
    main()
