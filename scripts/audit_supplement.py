"""Audit corrective runs against the user's branch, fixed splits and official outputs."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fsad import settings  # noqa: E402
from fsad.data import VISA_COURSE, load_category, load_references

GROUPS = ['anomalydino', 'anomalydino_A_res448_672', 'anomalydino_A_res672',
          'anomalydino_B_refpca', 'template_diff', 'template_diff_noalign_open3',
          'anomalydino_official']


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results', type=Path, default=Path('results_supplement'))
    ap.add_argument('--data-root', default=settings.DATA_ROOT)
    ap.add_argument('--previous-results', type=Path)
    args = ap.parse_args()
    args.data_root = settings.require_data_root(args.data_root)
    provenance = json.loads((args.results/'provenance.json').read_text())
    for name, expected in provenance['unchanged_entrypoint_and_method_hashes'].items():
        data = (ROOT/name).read_bytes().replace(b'\r\n', b'\n')
        assert hashlib.sha256(data).hexdigest() == expected, name
    rows, score_rows, counts = {}, {}, Counter()
    test_predictions = 0
    image_delta = pixel_delta = 0.0
    for p in sorted((args.results/'visa').glob('*/*/shot*/metrics.json')):
        r = json.loads(p.read_text())
        method = p.parts[-4]
        key = (method, r['category'], r['shots'], r['seed'])
        assert method in GROUPS and key not in rows, key
        assert p.parts[-3] == r['category'] and p.parent.name == f"shot{r['shots']}_seed{r['seed']}", key
        assert method == r['method'] + (f"_{r['tag']}" if r['tag'] else ''), key
        assert r['eval_size'] == 256 and r['calib_percentile'] == 95.0 and r['pro_limit'] == 0.3, key
        refs, calib = load_references(str(ROOT/'splits/visa'), args.data_root,
                                      r['category'], r['shots'], r['seed'])
        assert r['references'] == refs and r['calibration'] == calib, key
        assert r['n_calib'] == 20 and not set(refs) & set(calib), key
        _, test = load_category(args.data_root, r['category'])
        assert len(test) == r['n_test'] and all(s.label == 0 or s.mask_path for s in test), key
        with (p.parent/'scores.csv').open() as f:
            scores = list(csv.DictReader(f))
        assert [x['path'] for x in scores] == [s.path for s in test], key
        assert [int(x['label']) for x in scores] == [s.label for s in test], key
        auc = roc_auc_score([int(x['label']) for x in scores], [float(x['score']) for x in scores])
        assert abs(auc-r['metrics']['image_auroc']) < 1e-12, key
        assert all(np.isfinite(r['metrics'][m]) and 0 <= r['metrics'][m] <= 1
                   for m in ['image_auroc', 'pixel_auroc', 'pixel_ap', 'aupro']), key
        if method != 'anomalydino_official':
            assert np.isfinite(r['image_threshold']), key
            assert all(int(x['pred']) == int(float(x['score']) > r['image_threshold']) for x in scores), key
        with np.load(p.parent/'maps.npz') as z:
            maps = z['maps']
            assert maps.shape == (len(test), 256, 256) and np.isfinite(maps).all(), key
            assert list(z['paths']) == [s.path for s in test], key
        info = r['model_info']
        if method == 'anomalydino_A_res448_672': assert info['resolution'] == [448,672]
        if method == 'anomalydino_A_res672': assert info['resolution'] == 672
        if method == 'anomalydino_B_refpca':
            assert info['mask_source'] == 'reference' and not info['mask_ref_images']
        if method.startswith('template_diff'):
            assert info['open_size'] == 3 and info['n_templates'] == 1
            assert info['align'] == ('ecc' if method == 'template_diff' else 'none')
        if method == 'anomalydino' and args.previous_results:
            old = args.previous_results/'visa/official_anomalydino'/r['category']/p.parent.name/'metrics.json'
            old = json.loads(old.read_text())
            image_delta = max(image_delta, abs(r['metrics']['image_auroc']-old['metrics']['image_auroc']))
            pixel_delta = max(pixel_delta, abs(r['metrics']['pixel_auroc']-old['metrics']['pixel_auroc']))
        rows[key] = r
        score_rows[key] = scores
        counts[method] += 1
        test_predictions += len(test)
    for method in GROUPS:
        for cat in VISA_COURSE:
            for k in [1,2,4,8]:
                for seed in [0,1,2]: assert (method,cat,k,seed) in rows, (method,cat,k,seed)
    assert len(rows) == 504 and all(v == 72 for v in counts.values())
    assert image_delta < 1e-12 and pixel_delta < 1e-5
    shared_delta = {m: 0.0 for m in ['image_auroc', 'pixel_auroc', 'pixel_ap', 'aupro']}
    score_delta = 0.0
    for cat in VISA_COURSE:
        for k in [1,2,4,8]:
            for seed in [0,1,2]:
                a, b = ('anomalydino',cat,k,seed), ('anomalydino_official',cat,k,seed)
                for metric in shared_delta:
                    shared_delta[metric] = max(shared_delta[metric], abs(rows[a]['metrics'][metric]-rows[b]['metrics'][metric]))
                score_delta = max(score_delta, max(abs(float(x['score'])-float(y['score']))
                                                   for x,y in zip(score_rows[a],score_rows[b])))
    assert score_delta < 1e-5 and shared_delta['image_auroc'] < 1e-12
    assert all(v < 1e-5 for v in shared_delta.values())
    report = {'status':'passed','source_commit':'aa9b546','source_hashes_verified':True,
              'configurations':dict(counts),'new_configurations':432,'reused_official_re_evaluations':72,
              'test_predictions':test_predictions,'reference_pairs_checked':504,
              'control_max_image_auroc_delta':image_delta,'control_max_pixel_auroc_delta':pixel_delta,
              'user_baseline_vs_reimported_official_max_metric_delta':shared_delta,
              'user_baseline_vs_reimported_official_max_image_score_delta':score_delta,
              'official_calibration_note':'Imported upstream outputs have no calibrated OK/NG threshold; baseline and variants do.'}
    (args.results/'audit.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))


if __name__ == '__main__': main()
