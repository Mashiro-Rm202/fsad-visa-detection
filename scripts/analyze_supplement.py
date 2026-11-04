"""Controlled A/B/template comparisons and a fixed small-area defect analysis."""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from fsad.data import VISA_COURSE, find_mask


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results',type=Path,default=Path('results_supplement'))
    args=ap.parse_args()
    out=args.results/'summary';out.mkdir(exist_ok=True)
    records={};rows=[]
    for p in (args.results/'visa').glob('*/*/shot*/metrics.json'):
        r=json.loads(p.read_text());method=p.parts[-4]
        records[(method,r['category'],r['shots'],r['seed'])]=(p,r)
        rows.append({'method':method,'category':r['category'],'shots':r['shots'],'seed':r['seed'],
                     **r['metrics'],'bank_mb':r['model_info'].get('bank_mb',0)})
    df=pd.DataFrame(rows)
    comparisons=[('anomalydino_A_res448_672','anomalydino','A_fusion_vs_448'),
                 ('anomalydino_A_res672','anomalydino','A_672_vs_448'),
                 ('anomalydino_A_res448_672','anomalydino_A_res672','A_fusion_vs_672'),
                 ('anomalydino_B_refpca','anomalydino','B_reference_pca_vs_448'),
                 ('template_diff','template_diff_noalign_open3','ECC_vs_noalign_same_opening')]
    summaries=[]
    for variant,baseline,label in comparisons:
        a=df[df.method==variant];b=df[df.method==baseline]
        paired=a.merge(b,on=['category','shots','seed'],suffixes=('_variant','_baseline'))
        assert len(paired)==72,label
        item={'comparison':label,'pairs':len(paired)}
        for metric in ['image_auroc','pixel_auroc','aupro']:
            col='delta_'+metric+'_pp'
            paired[col]=100*(paired[metric+'_variant']-paired[metric+'_baseline'])
            item[col]=float(paired[col].mean())
        paired.to_csv(out/(label+'.csv'),index=False)
        summaries.append(item)
    pd.DataFrame(summaries).to_csv(out/'controlled_comparisons.csv',index=False)
    # Exploratory stratification fixed by a physical interpretation of patch area,
    # not by selecting a threshold that maximises any candidate's test metric.
    cohort=[];details=[];area_by_path={}
    methods=['anomalydino','anomalydino_A_res448_672','anomalydino_A_res672','anomalydino_B_refpca']
    for cat in VISA_COURSE:
        base_path,_=records[('anomalydino',cat,4,0)]
        with (base_path.parent/'scores.csv').open() as f: samples=list(csv.DictReader(f))
        areas={}
        for s in samples:
            if s['label']=='0': continue
            with Image.open(s['path']) as im: w,h=im.size
            with Image.open(find_mask(s['path'])) as im: mask=np.asarray(im.convert('L'))>0
            area=float(mask.sum())*(448/min(h,w))**2/(14**2)
            areas[s['path']]=area
            area_by_path[s['path']]=area
            details.append({'category':cat,'path':s['path'],'equivalent_448_patch_area':area,
                            'cohort':'small_area' if area<=1 else 'larger_area'})
        for method in methods:
            path,meta=records[(method,cat,4,0)]
            with (path.parent/'scores.csv').open() as f: scores=list(csv.DictReader(f))
            for group in ['small_area','larger_area']:
                subset=[s for s in scores if s['label']=='0' or (areas[s['path']]<=1)==(group=='small_area')]
                defects=[s for s in subset if s['label']=='1']
                if not defects: continue
                auc=roc_auc_score([int(s['label']) for s in subset],[float(s['score']) for s in subset])
                fnr=np.mean([float(s['score'])<=meta['image_threshold'] for s in defects])
                cohort.append({'method':method,'category':cat,'cohort':group,'shots':4,'seed':0,
                               'anomalies':len(defects),'image_auroc':float(auc),'fnr':float(fnr)})
    pd.DataFrame(details).to_csv(out/'defect_area_cohorts.csv',index=False)
    pd.DataFrame(cohort).to_csv(out/'small_area_analysis.csv',index=False)
    transitions=[]
    for cat in VISA_COURSE:
        base_path,base_meta=records[('anomalydino',cat,4,0)]
        with (base_path.parent/'scores.csv').open() as f:
            baseline={r['path']:r for r in csv.DictReader(f)}
        for method in methods[1:]:
            path,meta=records[(method,cat,4,0)]
            with (path.parent/'scores.csv').open() as f:
                for s in csv.DictReader(f):
                    b=baseline[s['path']];label=int(s['label'])
                    bp=int(float(b['score'])>base_meta['image_threshold'])
                    vp=int(float(s['score'])>meta['image_threshold'])
                    transitions.append(dict(method=method,category=cat,path=s['path'],label=label,
                        cohort='normal' if not label else 'small_area' if area_by_path[s['path']]<=1 else 'larger_area',
                        baseline_score=float(b['score']),variant_score=float(s['score']),
                        baseline_pred=bp,variant_pred=vp,
                        fixed=int(bp!=label and vp==label),regressed=int(bp==label and vp!=label)))
    trans=pd.DataFrame(transitions)
    trans.to_csv(out/'prediction_transitions_4shot_seed0.csv',index=False)
    trans.groupby(['method','category','cohort']).agg(samples=('label','size'),fixed=('fixed','sum'),regressed=('regressed','sum')).reset_index().to_csv(out/'prediction_transitions_summary.csv',index=False)
    report={'source_commit':'aa9b546','primary_direction_fixed_in_advance':'A_res448_672',
            'comparisons':summaries,'cohort_definition':'At 448 shorter edge, defect area <= 14*14 pixels (area equivalent, not a claim about geometric patch intersections)',
            'cohort_scope':'Exploratory 4-shot seed-0 analysis, all available normal test images; category counts disclosed; no parameter tuning',
            'interpretation':'Compare fusion with both 448 and 672 single-scale before attributing gains to fusion. Negative results must be retained.'}
    (out/'supplement_analysis.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))


if __name__=='__main__': main()
