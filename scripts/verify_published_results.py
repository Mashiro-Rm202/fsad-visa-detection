"""Verify the compact 504-run evidence without model weights or a GPU."""
import argparse
import csv
import gzip
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = ('candle', 'capsules', 'cashew', 'chewinggum', 'fryum', 'pipe_fryum')
METHODS = ('anomalydino', 'anomalydino_A_res448_672', 'anomalydino_A_res672',
           'anomalydino_B_refpca', 'anomalydino_official', 'template_diff',
           'template_diff_noalign_open3')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def names(paths):
    return [PurePosixPath(p.replace('\\', '/')).name for p in paths]


def read_list(path):
    return path.read_text(encoding='utf-8').splitlines()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path,
                        default=ROOT / 'experiments/visa6_userplan_2026-11-04')
    parser.add_argument('--data-root', type=Path,
                        help='Optional local 1cls root: check file IDs, labels and mask presence.')
    args = parser.parse_args()
    folder = args.evidence.resolve()
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    for name, expected in manifest['files'].items():
        path = (folder / name).resolve()
        require(path.is_relative_to(folder), f'Manifest path escapes evidence: {name}')
        data = path.read_bytes()
        require(len(data) == expected['bytes'], f'Size mismatch: {name}')
        require(hashlib.sha256(data).hexdigest() == expected['sha256'], f'Hash mismatch: {name}')
    provenance = json.loads((folder / 'provenance.json').read_text(encoding='utf-8'))
    # The source that produced the results is checked at its recorded commit; later
    # commits may extend these files (e.g. round-2 switches), which is reported, not failed.
    commit = provenance.get('source_commit')
    for name, expected in provenance['unchanged_entrypoint_and_method_hashes'].items():
        recorded = None
        if commit:
            shown = subprocess.run(['git', 'show', f'{commit}:{name}'], cwd=ROOT, capture_output=True)
            recorded = shown.stdout.replace(b'\r\n', b'\n') if shown.returncode == 0 else None
        current = (ROOT / name).read_bytes().replace(b'\r\n', b'\n')
        if recorded is not None:
            require(hashlib.sha256(recorded).hexdigest() == expected,
                    f'Source hash mismatch at {commit}: {name}')
            if hashlib.sha256(current).hexdigest() != expected:
                print(f'note: {name} changed after {commit} (results were produced by {commit})')
        else:  # no git history (e.g. downloaded archive): only the working copy can be checked
            require(hashlib.sha256(current).hexdigest() == expected,
                    f'Source hash mismatch: {name} (commit {commit} not available in git)')

    records = {}
    for line in (folder / 'runs.jsonl').read_text(encoding='utf-8').splitlines():
        record = json.loads(line)
        method = record['method'] + ('_' + record['tag'] if record['tag'] else '')
        key = (method, record['category'], record['shots'], record['seed'])
        require(key not in records, f'Duplicate run: {key}')
        records[key] = record
        refs = read_list(ROOT / 'splits/visa' / f'shot{key[2]}_seed{key[3]}' / f'{key[1]}.txt')
        calib = read_list(ROOT / 'splits/visa/calibration' / f'{key[1]}.txt')
        require(names(record['references']) == refs, f'Reference mismatch: {key}')
        require(names(record['calibration']) == calib, f'Calibration mismatch: {key}')
        require(len(refs) == key[2] and len(calib) == 20, f'Split size mismatch: {key}')
        require(not set(refs) & set(calib), f'Calibration leakage: {key}')
        require(record['eval_size'] == 256 and record['pro_limit'] == 0.3,
                f'Evaluation protocol mismatch: {key}')
        for metric in ('image_auroc', 'image_ap', 'pixel_auroc', 'pixel_ap', 'aupro'):
            value = record['metrics'][metric]
            require(np.isfinite(value) and 0 <= value <= 1, f'Invalid {metric}: {key}')
    expected_keys = {(m, c, k, s) for m in METHODS for c in CATEGORIES
                     for k in (1, 2, 4, 8) for s in (0, 1, 2)}
    require(set(records) == expected_keys, 'Incomplete or unexpected experiment matrix')

    grouped = defaultdict(list)
    with gzip.open(folder / 'predictions.csv.gz', 'rt', encoding='utf-8', newline='') as source:
        for row in csv.DictReader(source):
            key = (row['method'], row['category'], int(row['shots']), int(row['seed']))
            require(key in records, f'Unknown prediction run: {key}')
            grouped[key].append(row)
    require(set(grouped) == expected_keys, 'Missing prediction groups')
    canonical = {}
    for key, rows in grouped.items():
        record = records[key]
        identifiers = [(PurePosixPath(r['path']).name, int(r['label'])) for r in rows]
        require(len(identifiers) == len(set(identifiers)) == record['n_test'],
                f'Duplicate or missing predictions: {key}')
        require(all(label in (0, 1) for _, label in identifiers), f'Invalid label: {key}')
        require(sum(label for _, label in identifiers) == 100, f'Anomaly count mismatch: {key}')
        canonical.setdefault(key[1], set(identifiers))
        require(set(identifiers) == canonical[key[1]], f'Test IDs differ: {key}')
        labels = [int(r['label']) for r in rows]
        scores = [float(r['score']) for r in rows]
        require(np.isfinite(scores).all(), f'Nonfinite score: {key}')
        for metric, value in (('image_auroc', roc_auc_score(labels, scores)),
                              ('image_ap', average_precision_score(labels, scores))):
            require(abs(value - record['metrics'][metric]) < 1e-12, f'{metric} mismatch: {key}')
        if key[0] != 'anomalydino_official':
            threshold = record['image_threshold']
            require(np.isfinite(threshold), f'Missing threshold: {key}')
            require(all(int(r['pred']) == int(float(r['score']) > threshold) for r in rows),
                    f'OK/NG mismatch: {key}')

    if args.data_root:
        import sys
        sys.path.insert(0, str(ROOT))
        from fsad.data import load_category, sample_references
        for category in CATEGORIES:
            train, samples = load_category(str(args.data_root), category)
            require({(Path(s.path).name, s.label) for s in samples} == canonical[category],
                    f'Local test IDs or labels differ: {category}')
            require(all(s.label == 0 or s.mask_path for s in samples), f'Missing masks: {category}')
            for k in (1, 2, 4, 8):
                for seed in (0, 1, 2):
                    refs, calib = sample_references(train, k, seed)
                    record = records[('anomalydino', category, k, seed)]
                    require(names(refs) == names(record['references']), f'Local refs differ: {category}')
                    require(names(calib) == names(record['calibration']), f'Local calib differs: {category}')
    count = sum(map(len, grouped.values()))
    require(count == manifest['test_predictions'] == 80640, 'Prediction total differs')
    require(len(records) == manifest['configurations'] == 504, 'Run total differs')
    print(json.dumps({'runs': len(records), 'predictions': count,
                      'file_hashes': len(manifest['files']), 'source_hashes': 4,
                      'split_lists': 78, 'image_auroc_and_ap': 'verified',
                      'calibrated_decisions': 'verified (432 runs)',
                      'local_ids_labels_masks_and_splits': bool(args.data_root),
                      'pixel_metrics': 'range checked; no full maps in public evidence',
                      'methods': dict(Counter(k[0] for k in records))}, indent=2))


if __name__ == '__main__':
    main()
