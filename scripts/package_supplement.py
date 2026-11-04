"""Copy compact corrective-run evidence into the repository, excluding maps/data."""
import argparse
import csv
import gzip
import hashlib
import json
import shutil
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results', type=Path, default=Path('results_supplement'))
    ap.add_argument('--out', type=Path, default=Path('experiments/visa6_userplan_2026-11-04'))
    args = ap.parse_args()
    audit = json.loads((args.results / 'audit.json').read_text())
    assert audit['status'] == 'passed' and sum(audit['configurations'].values()) == 504
    closing = json.loads((args.results / '_control/closing.json').read_text())
    assert closing['stage'] in ['ready_for_visual_review', 'publishing']
    review = json.loads((args.results / 'visual_review.json').read_text())
    notes = {(r['category'], r['filename']): r for r in review['cases']}
    figure_csv = args.results / 'figures/difficult_examples.csv'
    with figure_csv.open() as f:
        reader = csv.DictReader(f)
        fields, selected = reader.fieldnames, list(reader)
    assert [r['path'] for r in selected] == [r[3] for r in review['selection']]
    for row in selected:
        row['explanation'] = notes[(row['category'], Path(row['path']).name)]['notes']
    with figure_csv.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(selected)
    failure_csv = args.results / 'failure_analysis/failure_cases.csv'
    with failure_csv.open() as f:
        reader = csv.DictReader(f)
        fields, failures = reader.fieldnames, list(reader)
    for row in failures:
        note = notes.get((row['category'], Path(row['path']).name))
        if note and row['type'] == note['type']:
            row['cause'], row['notes'] = note['cause'], note['notes']
    with failure_csv.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(failures)
    args.out.mkdir(parents=True, exist_ok=True)
    configs = sorted((args.results / 'visa').glob('*/*/shot*/metrics.json'))
    assert len(configs) == 504
    prediction_count = 0
    with (args.out / 'runs.jsonl').open('w') as runs:
        with gzip.open(args.out / 'predictions.csv.gz', 'wt', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['method', 'category', 'shots', 'seed',
                                                  'path', 'defect_type', 'label', 'score', 'pred'])
            writer.writeheader()
            for p in configs:
                r = json.loads(p.read_text())
                runs.write(json.dumps(r, separators=(',', ':')) + '\n')
                with (p.parent / 'scores.csv').open() as source:
                    for row in csv.DictReader(source):
                        writer.writerow(dict(method=p.parts[-4], category=r['category'],
                                             shots=r['shots'], seed=r['seed'], **row))
                        prediction_count += 1
    assert prediction_count == audit['test_predictions'] == 80640
    for name in ['audit.json', 'provenance.json', 'environment.json', 'visual_review.json']:
        shutil.copy2(args.results / name, args.out / name)
    for name in ['summary', 'benchmark', 'failure_analysis', 'figures']:
        shutil.copytree(args.results / name, args.out / name, dirs_exist_ok=True)
    shutil.copytree(args.results / 'anomaly_demo', args.out / 'demo_examples', dirs_exist_ok=True)
    state = json.loads((args.results / '_control/status.json').read_text())
    execution = dict(source_commit='aa9b546', matrix_status=state['status'],
                     scheduling_note=state.get('scheduling_note'), jobs=state['jobs'],
                     closing=closing,
                     diagnostic=json.loads((args.results / '_control/serial_diagnostic.json').read_text()),
                     local_result_root=str(args.results.resolve()),
                     large_files_excluded='Full anomaly maps, dataset, model weights, and demo archive stay local')
    (args.out / 'execution.json').write_text(json.dumps(execution, indent=2))
    # Use LF in compact textual evidence before hashing. The -text Git attribute
    # then preserves those exact bytes across Windows and Linux checkouts.
    for p in args.out.rglob('*'):
        if p.is_file() and p.suffix in ['.csv', '.json', '.jsonl', '.md', '.txt']:
            original = p.read_bytes()
            normalized = original.replace(b'\r\n', b'\n')
            if original != normalized:
                p.write_bytes(normalized)
    manifest = dict(source_commit='aa9b546', configurations=504, new_configurations=432,
                    reused_official_re_evaluations=72, test_predictions=prediction_count, files={})
    for p in sorted(args.out.rglob('*')):
        if p.is_file() and p.name not in ['manifest.json', 'README.md']:
            manifest['files'][str(p.relative_to(args.out)).replace('\\', '/')] = dict(
                bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    (args.out / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(f'Packaged {len(configs)} configurations, {prediction_count} predictions into {args.out}')


if __name__ == '__main__':
    main()
