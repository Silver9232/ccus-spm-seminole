"""Build analysis copies without modifying historical inputs. All replacements use recovered full-precision diagnostic endpoints."""
from pathlib import Path
import pandas as pd
import numpy as np
import json
ROOT=Path(__file__).resolve().parents[1]
X=['Gas Rate','Water Rate','Foam Concentration']; Y=['Gas Retained','Oil Produced Volume']; AUX=['Gas Injected Volume','Gas Produced Volume']
PATCHES={('LHS',200,3):(1432,283,1.63,260575.83,42417.48,404464.52,51253.77),('LHS',200,133):(1201,316,8.85,276116.20,46386.93,361242.20,51069.04),('LHS',300,279):(1195,435,7.26,274550.55,46513.86,360462.03,51286.70)}
def prepare(output):
    out=Path(output); out.mkdir(parents=True,exist_ok=False)
    audit=[]; replacements=[]; stats=[]
    endpoints=pd.read_csv(ROOT/"data/diagnostics/diagnostic_endpoints.csv").set_index("case_id")
    for d in ('LHS','Random'):
        for n in (50,100,200,300):
            a=pd.read_csv(ROOT/f'data/historical/{d}_{n}.csv'); assert len(a)==n
            assert list(a.columns)==X+Y+AUX and np.isfinite(a.to_numpy()).all()
            a.insert(0,'case_id',[f'{d}_{n}_{i+1:03d}' for i in range(n)])
            a['auxiliary_status']='historical'
            hist=a.copy(); z=(a[X+Y]-a[X+Y].mean())/a[X+Y].std(ddof=1)
            for j in np.where(z.abs().max(axis=1)>3)[0]:
                audit.append({'case_id':a.loc[j,'case_id'],**{f'Z_{k}':v for k,v in z.loc[j].items()}})
            for (design,size,i),p in PATCHES.items():
                if (d,n)!=(design,size):continue
                j=i-1
                assert np.allclose(a.loc[j,X].astype(float),p[:3],rtol=0,atol=1e-8)
                assert np.allclose(a.loc[j,Y].astype(float),p[3:5],rtol=0,atol=.011)
                e=endpoints.loc[a.loc[j,'case_id']]
                assert e.final_day==755
                assert np.allclose(a.loc[j,Y+AUX].astype(float),e[['historical_'+k for k in Y+AUX]].astype(float),rtol=0,atol=1e-8)
                new=e[['diagnostic_'+k for k in Y+AUX]].astype(float).to_numpy()
                assert abs(new[2]-new[3]-new[0])<1e-8
                assert np.allclose(new[:2],p[5:],rtol=0,atol=.0051)
                replacements.append({'case_id':a.loc[j,'case_id'],**{'historical_'+k:a.loc[j,k] for k in Y+AUX},**{'diagnostic_'+k:float(v) for k,v in zip(Y+AUX,new)},'source':'data/diagnostics/diagnostic_endpoints.csv; OPM Flow 2026.04; full precision'})
                a.loc[j,Y+AUX]=new; a.loc[j,'auxiliary_status']='verified day755 diagnostic endpoints'
            a.to_csv(out/f'{d}_{n}.csv',index=False)
            for treatment,b in [('historical',hist),('corrected',a)]:
                for target in Y:
                    stats.append({'design':d,'n':n,'treatment':treatment,'target':target,'mean':b[target].mean(),'sd':b[target].std(ddof=1),'min':b[target].min(),'max':b[target].max()})
            for q in replacements:
                if q['case_id'].startswith(f'{d}_{n}_'):
                    j=int(q['case_id'].split('_')[-1])-1
                    for k in Y:q['diagnostic_Z_'+k]=(a.loc[j,k]-a[k].mean())/a[k].std(ddof=1)
            print(d,n,'duplicate input rows',int(a[X].duplicated().sum()),'historical max balance difference',float((hist[AUX[0]]-hist[AUX[1]]-hist[Y[0]]).abs().max()))
    pd.DataFrame(audit).to_csv(out/'flagged_historical.csv',index=False)
    pd.DataFrame(replacements).to_csv(out/'endpoint_replacements.csv',index=False)
    pd.DataFrame(stats).to_csv(out/'target_statistics.csv',index=False)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',default=str(ROOT/'runs/prepared_data'));prepare(p.parse_args().out)
