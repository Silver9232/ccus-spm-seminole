import sys,unittest,json,hashlib
from pathlib import Path
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from prepare_data import X,Y,AUX,PATCHES
class Integrity(unittest.TestCase):
    def test_historical_hashes(self):
        for a in json.loads((ROOT/'reference/source_manifest.json').read_text())['datasets']:
            self.assertEqual(hashlib.sha256((ROOT/a['file']).read_bytes()).hexdigest(),a['sha256'])
    def test_data(self):
        total=0
        for d in ['Random','LHS']:
            for n in [50,100,200,300]:
                a=pd.read_csv(ROOT/f'data/analysis/{d}_{n}.csv');h=pd.read_csv(ROOT/f'data/historical/{d}_{n}.csv');total+=len(a)
                self.assertEqual(len(a),n);self.assertTrue(a.case_id.is_unique);self.assertFalse(a[X].duplicated().any());np.testing.assert_array_equal(a[X],h[X]);np.testing.assert_allclose(a[AUX[0]]-a[AUX[1]],a[Y[0]],rtol=0,atol=1e-8)
                changed=np.flatnonzero(np.any(a[Y+AUX].values!=h[Y+AUX].values,axis=1))+1;self.assertEqual(list(changed),[i for dd,nn,i in PATCHES if (dd,nn)==(d,n)])
        self.assertEqual(total,1300)
    def test_saved_predictions(self):
        for f in (ROOT/'validation').glob('*/predictions.csv'):
            p=pd.read_csv(f);m=pd.read_csv(f.parent/'repetition_metrics.csv');keys=['experiment','design','config','seed','partition','target','model'];self.assertFalse(p.duplicated(keys+['case_id']).any())
            r=p.assign(sq=(p.actual-p.predicted)**2).groupby(keys).sq.mean().pow(.5).reset_index(name='recomputed');q=m.merge(r,on=keys,validate='one_to_one');self.assertEqual(len(q),len(m));np.testing.assert_allclose(q.rmse,q.recomputed,rtol=1e-9,atol=1e-10)
    def test_disjoint_splits(self):
        keys=['experiment','design','config','seed','fold','partition']
        for f in (ROOT/'validation').glob('*/split_ids.csv'):
            a=pd.read_csv(f)
            for key,g in a.groupby(keys):
                tr=set(g[g.role=='fit'].case_id);te=set(g[g.role=='eval'].case_id);self.assertFalse(tr&te)
                if key[0] in ('comparative','gas_balance'):self.assertEqual(len(tr),216);self.assertEqual(len(te),30)
    def test_reported_checks(self):
        a=pd.read_csv(ROOT/'validation/manuscript_comparison.csv');self.assertEqual(len(a),110);self.assertEqual(int((a.status=='match').sum()),106)
    def test_simulator(self):
        from verify_opm import verify
        self.assertEqual(verify(),4)
    def test_rebuild_analysis_data(self):
        from prepare_data import prepare
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'analysis';prepare(out)
            for f in sorted(out.glob('*.csv')):
                pd.testing.assert_frame_equal(pd.read_csv(f),pd.read_csv(ROOT/'data/analysis'/f.name),check_exact=False,rtol=1e-12,atol=1e-10)
    def test_recomputed_aggregate_metrics(self):
        from sklearn.metrics import r2_score
        keys=['experiment','design','config','seed','partition','target','model']
        grouped=keys[:3]+keys[4:]
        for f in (ROOT/'validation').glob('*/predictions.csv'):
            p=pd.read_csv(f);m=pd.read_csv(f.parent/'repetition_metrics.csv');summ=pd.read_csv(f.parent/'summary_metrics.csv')
            rows=[]
            for key,g in p.groupby(keys):
                rows.append([*key,len(g),np.sqrt(np.mean((g.actual-g.predicted)**2)),r2_score(g.actual,g.predicted)])
            derived=pd.DataFrame(rows,columns=keys+['n_eval','rmse','r2'])
            q=m.merge(derived,on=keys,suffixes=('_saved','_calc'),validate='one_to_one');self.assertEqual(len(q),len(m));self.assertEqual(len(q),len(derived))
            for k in ['n_eval','rmse','r2']:np.testing.assert_allclose(q[k+'_saved'],q[k+'_calc'],rtol=1e-9,atol=1e-10)
            agg=derived.groupby(grouped)[['rmse','r2']].agg(['mean','std','count']);agg.columns=['_'.join(k) for k in agg.columns];agg=agg.reset_index()
            q=summ.merge(agg,on=grouped,suffixes=('_saved','_calc'),validate='one_to_one');self.assertEqual(len(q),len(summ));self.assertEqual(len(q),len(agg))
            for k in ['rmse_mean','rmse_std','rmse_count','r2_mean','r2_std','r2_count']:np.testing.assert_allclose(q[k+'_saved'],q[k+'_calc'],rtol=1e-9,atol=1e-10)
    def test_prediction_targets_and_fold_membership(self):
        data=pd.concat([pd.read_csv(f) for f in (ROOT/'data/analysis').glob('*_*.csv') if f.stem.split('_')[0] in ('LHS','Random')],ignore_index=True)
        data['Retention Fraction']=data[Y[0]]/data[AUX[0]]
        data=data.set_index('case_id');self.assertTrue(data.index.is_unique)
        keys=['experiment','design','config','seed','fold','partition','case_id']
        for f in (ROOT/'validation').glob('*/predictions.csv'):
            p=pd.read_csv(f);s=pd.read_csv(f.parent/'split_ids.csv');ev=s[s.role=='eval'][keys].drop_duplicates()
            for t,g in p.groupby('target'):
                np.testing.assert_allclose(g.actual,data.loc[g.case_id,t].to_numpy(),rtol=1e-12,atol=1e-9)
            for (_, _),g in p.groupby(['model','target']):
                # Each prediction must correspond to an evaluation ID; no fit-only predictions are accepted.
                self.assertEqual(len(g.merge(ev,on=keys,validate='many_to_one')),len(g))
    def test_comparison_consistency(self):
        from verify_results import compare
        q=compare();p=pd.read_csv(ROOT/'validation/manuscript_comparison.csv')
        # The CSV records the same checks; do not replace them to obtain a favorable match.
        self.assertEqual(list(q.status),list(p.status));np.testing.assert_allclose(q.recomputed,p.recomputed,rtol=1e-11,atol=1e-10)
