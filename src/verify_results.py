"""Compare independently recalculated metrics with reported manuscript values, no tolerance inflation."""
from pathlib import Path
import pandas as pd
import numpy as np
from prepare_data import ROOT,Y,AUX

def compare(output=None):
    checks=[]
    def add(ref,design,target,model,config,stat,reported,value,digits=2):
        status='match' if round(value,digits)==round(reported,digits) else 'differs'
        checks.append(dict(reference=ref,design=design,target=target,model=model,config=config,statistic=stat,reported=reported,recomputed=value,difference=value-reported,decimals=digits,status=status))
    p=pd.read_csv(ROOT/'validation/sizes_mlp/summary_metrics.csv');exp={50:(851.94,35.40),100:(544.84,46.31),200:(434.69,44.73),300:(377.15,44.93)}
    for _,r in p.iterrows():add('Figure 6 / Section 3.2',r.design,r.target,r.model,r.config,'mean RMSE',exp[int(r.config)][Y.index(r.target)],r.rmse_mean)
    for size in (30,60):
        p=pd.read_csv(ROOT/'validation/fixed/summary_metrics.csv');t=pd.read_csv(ROOT/'reference/reported_table_3.csv');t=t[t.iloc[:,0].str.strip().str.startswith(str(size)+' /')]
        for _,r in p[p.config==size].iterrows():
            line=t[t.iloc[:,1].str.strip()==r.model].iloc[0];col=2+(0 if r.design=='Random' else 2)+Y.index(r.target);mean,sd=map(float,str(line.iloc[col]).replace(',','').split('±'))
            add('Table 3',r.design,r.target,r.model,size,'mean RMSE',mean,r.rmse_mean);add('Table 3',r.design,r.target,r.model,size,'sample SD',sd,r.rmse_std)
    p=pd.concat([pd.read_csv(x) for x in sorted((ROOT/'validation').glob('comparative_*/summary_metrics.csv'))]);t=pd.read_csv(ROOT/'reference/reported_table_5.csv')
    for _,r in p.iterrows():
        name={'OLS':'OLS linear regression','Quadratic':'Full quadratic','GPR':'Matérn-5/2 GPR','HM1':'HM1 (MLP + GBR)','HM2':'HM2 (MLP + RF)'}.get(r.model,r.model);line=t[t.iloc[:,0].str.strip()==name].iloc[0];col=1+(0 if r.design=='LHS' else 2)+Y.index(r.target);mean,sd=map(float,str(line.iloc[col]).replace(',','').split('±'))
        add('Table 5',r.design,r.target,r.model,r.config,'mean RMSE',mean,r.rmse_mean);add('Table 5',r.design,r.target,r.model,r.config,'sample SD',sd,r.rmse_std)
    p=pd.read_csv(ROOT/'validation/gas_balance/summary_metrics.csv');expected={'LHS':(1711.22,282.24,.00055),'Random':(1798.30,283.47,.00050)}
    for _,r in p.iterrows():
        i=[Y[0],AUX[1],'Retention Fraction'].index(r.target);add('Section 3.6 / Supplementary S2',r.design,r.target,r.model,r.config,'mean RMSE',expected[r.design][i],r.rmse_mean,5 if i==2 else 2)
        if i==0:add('Section 3.6',r.design,r.target,r.model,r.config,'mean R2',.99899 if r.design=='LHS' else .99891,r.r2_mean,5)
    for design in ['LHS','Random']:
        a=pd.read_csv(ROOT/f'data/analysis/{design}_300.csv');add('Section 3.6',design,AUX[0],'Pearson r','300','correlation',.999997,a['Gas Rate'].corr(a[AUX[0]]),6)
        sub=p[p.design==design]
        for target,norm in [(Y[0],3.18 if design=='LHS' else 3.30),(AUX[1],8.66 if design=='LHS' else 9.06)]:
            q=sub[sub.target==target].iloc[0];add('Section 3.6',design,target,q.model,q.config,'SD-normalized RMSE (%)',norm,100*q.rmse_mean/a[target].std(ddof=1))
    out=pd.DataFrame(checks)
    if output is not None:
        output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
        if output.exists():raise FileExistsError(output)
        out.to_csv(output,index=False)
    print(out.status.value_counts().to_string());print(out[out.status!='match'].to_string(index=False));return out
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out');compare(p.parse_args().out)
