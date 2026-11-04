"""Focused Part 3 curves; each error bar is SD of six-category means over seeds."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results', type=Path, default=Path('results_supplement'))
    args = ap.parse_args()
    labels = {'anomalydino': 'Baseline 448', 'anomalydino_A_res448_672': 'A: 448 + 672',
              'anomalydino_A_res672': 'Control: 672 only', 'anomalydino_B_refpca': 'B: reference PCA'}
    rows = []
    for method in labels:
        files = list((args.results / 'visa' / method).glob('*/shot*/metrics.json'))
        assert len(files) == 72
        for p in files:
            r = json.loads(p.read_text())
            rows.append(dict(method=method, category=r['category'], shots=r['shots'], seed=r['seed'], **r['metrics']))
    frame = pd.DataFrame(rows)
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
    for ax, metric, title in zip(axes, ['image_auroc', 'pixel_auroc', 'aupro'],
                                ['Image AUROC', 'Pixel AUROC', 'AUPRO (FPR <= 0.3)']):
        per_seed = frame.groupby(['method', 'shots', 'seed'])[metric].mean().reset_index()
        values = per_seed.groupby(['method', 'shots'])[metric].agg(['mean', 'std']).reset_index()
        for method, label in labels.items():
            group = values[values.method == method].sort_values('shots')
            ax.errorbar(group.shots, 100 * group['mean'], yerr=100 * group['std'],
                        marker='o', markersize=4, capsize=3, label=label)
        ax.set_xscale('log', base=2)
        ax.set_xticks([1, 2, 4, 8], ['1', '2', '4', '8'])
        ax.set_xlabel('Normal reference images')
        ax.set_title(title, fontsize=11)
        ax.set_ylabel('Score (%)')
        ax.grid(alpha=.25)
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc='upper center', ncol=4, frameon=False, fontsize=9)
    fig.text(.5, .01, 'Same references and 20 calibration normals; six categories; mean +/- SD across 3 seeds. Y axes are truncated.',
             ha='center', fontsize=8)
    fig.tight_layout(rect=(0, .05, 1, .9))
    target = args.results / 'summary' / 'part3_focused.png'
    fig.savefig(target, dpi=200)
    plt.close(fig)
    print(target)


if __name__ == '__main__':
    main()
