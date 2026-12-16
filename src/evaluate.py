"""Independent R3 reconstruction; not the original execution scripts.
All generated results must be reconciled with archived R3 results before publication.
"""
import os
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import argparse,sys,json,platform,time,warnings
from pathlib import Path
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import TransformedTargetRegressor as TTR
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import MinMaxScaler,StandardScaler,PolynomialFeatures
from sklearn.neural_network import MLPRegressor
from sklearn.ensemble import GradientBoostingRegressor,RandomForestRegressor,StackingRegressor
from sklearn.linear_model import LinearRegression,Ridge,RidgeCV
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel,Matern,WhiteKernel
from sklearn.model_selection import KFold,train_test_split,cross_val_score
from sklearn.metrics import mean_squared_error,r2_score
from sklearn.exceptions import ConvergenceWarning
from prepare_data import ROOT,X,Y,AUX,PATCHES
SEEDS=[7,8,10,21,42]; BASE=['MLP','GBR','RF']; MODELS=['OLS','Quadratic','GPR']+BASE+['HM1','HM2']
def model(name,params=None):
    p=params or {}
    if name=='MLP':
        c=dict(hidden_layer_sizes=(100,),activation='relu',solver='lbfgs',alpha=1e-4,max_iter=200,max_fun=15000,tol=1e-4,random_state=7);c.update(p);est=make_pipeline(MinMaxScaler(),MLPRegressor(**c))
    elif name=='GBR':
        c=dict(n_estimators=100,max_depth=3,learning_rate=.1,random_state=7);c.update(p);est=make_pipeline(StandardScaler(),GradientBoostingRegressor(**c))
    elif name=='RF':est=make_pipeline(StandardScaler(),RandomForestRegressor(n_estimators=100,random_state=7,n_jobs=1,**p))
    elif name=='OLS':return LinearRegression()
    elif name=='Quadratic':return make_pipeline(MinMaxScaler(),PolynomialFeatures(2,include_bias=False),LinearRegression())
    elif name=='GPR':
        # Recovered earlier R3 repeated_evaluation.py kernel settings; confirm final R3 equivalence.
        kernel=ConstantKernel(1.,(1e-3,1e4))*Matern([1.,1.,1.],(1e-2,1e3),nu=2.5)+WhiteKernel(1e-4,(1e-10,1.))
        return make_pipeline(MinMaxScaler(),GaussianProcessRegressor(kernel=kernel,alpha=1e-10,normalize_y=True,n_restarts_optimizer=3,random_state=7))
    elif name in ('HM1','HM2'):
        return StackingRegressor(estimators=[('mlp',model('MLP')),('tree',model('GBR' if name=='HM1' else 'RF'))],final_estimator=RidgeCV(alphas=[.1,1.,10.]),cv=5,n_jobs=1)
    else:raise ValueError(name)
    return TTR(regressor=est,transformer=StandardScaler())
def load(d,n,raw=False):
    a=pd.read_csv(ROOT/f'data/analysis/{d}_{n}.csv')
    if raw:
        h=pd.read_csv(ROOT/f'data/historical/{d}_{n}.csv');h.insert(0,'case_id',a.case_id);return h
    return a
def folds(n,s,k):return KFold(k,shuffle=True,random_state=s).split(np.arange(n))
def maximin(a,k,seed=None,lower=None,span=None):
    v=(a[X].to_numpy()-(np.array([600.,200.,.1]) if lower is None else lower))/(np.array([900.,300.,9.9]) if span is None else span);j=int(np.argmin(((v-.5)**2).sum(axis=1))) if seed is None else int(np.random.RandomState(seed).randint(len(a)))
    ids=[];dist=np.full(len(a),np.inf)
    for _ in range(k):
        ids.append(j);dist=np.minimum(dist,((v-v[j])**2).sum(axis=1));dist[ids]=-np.inf;j=int(np.argmax(dist))
    return np.array(ids)
class Run:
    def __init__(self,out):
        self.out=Path(out);self.out.mkdir(parents=True,exist_ok=False);self.pred=[];self.split=[];self.log=[];self.tune=[]
    def fit(self,exp,d,c,s,f,tr,ev,names,targets=Y,part='evaluation',params=None,features=X,est=None):
        assert not set(tr.case_id)&set(ev.case_id)
        assert not set(map(tuple,tr[X].values))&set(map(tuple,ev[X].values)), 'duplicate inputs across fit/evaluation'
        key=[exp,d,c,s,f,part]
        self.split.extend([*key,role,i] for role,b in [('fit',tr),('eval',ev)] for i in b.case_id)
        for target in targets:
            for name in names:
                m=model(name,params) if est is None else est
                start=time.perf_counter()
                with warnings.catch_warnings(record=True) as ws:
                    warnings.simplefilter('always');m.fit(tr[features],tr[target]);p=m.predict(ev[features])
                assert np.isfinite(p).all()
                self.log.append([*key,target,name,len(tr),time.perf_counter()-start,sum(issubclass(w.category,ConvergenceWarning) for w in ws),' | '.join(str(w.message) for w in ws)])
                self.pred.extend([*key,target,name,i,float(y),float(yp)] for i,y,yp in zip(ev.case_id,ev[target],p))
    def save(self,status):
        c=['experiment','design','config','seed','fold','partition','target','model','case_id','actual','predicted'];p=pd.DataFrame(self.pred,columns=c);p.to_csv(self.out/'predictions.csv',index=False)
        pd.DataFrame(self.split,columns=c[:6]+['role','case_id']).drop_duplicates().to_csv(self.out/'split_ids.csv',index=False)
        pd.DataFrame(self.log,columns=c[:8]+['n_fit','seconds_fit_and_predict','convergence_warnings','warnings']).to_csv(self.out/'fit_log.csv',index=False)
        if self.tune:pd.DataFrame(self.tune).to_csv(self.out/'tuning_scores.csv',index=False)
        keys=['experiment','design','config','seed','partition','target','model'];rows=[]
        for k,g in p.groupby(keys):
            assert not g.case_id.duplicated().any(),f'duplicate predictions {k}'
            rows.append([*k,len(g),np.sqrt(mean_squared_error(g.actual,g.predicted)),r2_score(g.actual,g.predicted)])
        m=pd.DataFrame(rows,columns=keys+['n_eval','rmse','r2']);m.to_csv(self.out/'repetition_metrics.csv',index=False)
        if len(m):
            a=m.groupby([k for k in keys if k!='seed'])[['rmse','r2']].agg(['mean','std','count']);a.columns=['_'.join(x) for x in a.columns];a.reset_index().to_csv(self.out/'summary_metrics.csv',index=False)
        (self.out/'environment.json').write_text(json.dumps({'python':sys.version,'platform':platform.platform(),'scikit_learn':sklearn.__version__,'numpy':np.__version__,'pandas':pd.__version__,'status':status,'provenance':'independent reconstruction'},indent=2))
def execute(r,w,seeds,names):
    if w in ('sizes','nested','ofat'):
        sizes=[50,100,200,300] if w=='sizes' else [300] if w=='nested' else [50,300]
        cfg={'Adam':{'solver':'adam'},'L-BFGS':{},'width50':{'hidden_layer_sizes':(50,)},'width200':{'hidden_layer_sizes':(200,)},'tanh':{'activation':'tanh'},'iter100':{'max_iter':100},'iter400':{'max_iter':400},'alpha1e-5':{'alpha':1e-5},'alpha1e-3':{'alpha':1e-3}}
        for n in sizes:
            a=load('LHS',n)
            for s in seeds:
                for f,(tr,te) in enumerate(folds(n,s,5),1):
                    if w=='sizes':r.fit(w,'LHS',str(n),s,f,a.iloc[tr],a.iloc[te],names)
                    elif w=='nested':
                        order=np.random.RandomState(s+f).permutation(tr)
                        for m in [40,80,160,240]:r.fit(w,'LHS',str(m),s,f,a.iloc[order[:m] if m<240 else tr],a.iloc[te],names)
                    else:
                        for k,p in cfg.items():r.fit(w,'LHS',f'{n}_{k}',s,f,a.iloc[tr],a.iloc[te],['MLP'],params=p)
    elif w=='flagged':
        for n in [200,300]:
            a=load('LHS',n);h=load('LHS',n,True);bad=np.array([i-1 for d,nn,i in PATCHES if nn==n]);good=np.setdiff1d(np.arange(n),bad)
            for s in seeds:
                order=np.random.RandomState(s).permutation(good);te=order[:n//10];tr=np.r_[bad,order[n//10:n//10+int(.72*n)-len(bad)]]
                for k in ['historical','omitted','corrected']:
                    b=h if k=='historical' else a;ids=np.setdiff1d(tr,bad) if k=='omitted' else tr;r.fit(w,'LHS',f'{n}_{k}',s,1,b.iloc[ids],a.iloc[te],['MLP'])
    elif w in ('matched','fixed'):
        a={d:load(d,300) for d in ['Random','LHS']}
        for size in ([30,60] if w=='fixed' else [60]):
            for s in ([7] if w=='fixed' else seeds):
                pooled=pd.concat(a.values())[X];lo=pooled.min().to_numpy() if w=='fixed' and size==30 else None;span=(pooled.max()-pooled.min()).to_numpy() if lo is not None else None
                ix={d:maximin(b,size//2,None if w=='fixed' else s,lo,span) for d,b in a.items()};ev=pd.concat([b.iloc[ix[d]] for d,b in a.items()])
                for d,b in a.items():
                    tr=np.setdiff1d(np.arange(300),ix[d])
                    if w=='fixed':
                        for f,(fit,_) in enumerate(folds(len(tr),7,5),1):r.fit(w,d,str(size),f,1,b.iloc[tr[fit]],ev,names)
                    else:
                        order=np.random.RandomState(s).permutation(tr)
                        for n in [162,189,216,243]:r.fit(w,d,str(n),s,1,b.iloc[order[:n]],ev,names)
    elif w=='stacking':
        a=load('LHS',300)
        for s in seeds:
            dev,val=train_test_split(np.arange(300),test_size=30,random_state=s)
            for n in [189,216,243]:
                tr,te=train_test_split(dev,train_size=n,random_state=s)
                for k,ix in [('test',te),('validation',val)]:r.fit(w,'LHS',str(n),s,1,a.iloc[tr],a.iloc[ix],names,part=k)
    elif w in ('comparative','tuning','gas_balance'):
        for d in (['LHS'] if w=='tuning' else ['LHS','Random']):
            a=load(d,300)
            for s in seeds:
                for f,(dev,te) in enumerate(folds(300,s,10),1):
                    tr=np.sort(np.random.default_rng(np.random.SeedSequence([s,f,215])).permutation(dev)[:216]);train,ev=a.iloc[tr].copy(),a.iloc[te].copy()
                    if w=='comparative':r.fit(w,d,'216',s,f,train,ev,names)
                    elif w=='gas_balance':
                        r.fit(w,d,'qg_only',s,f,train,ev,['OLS'],targets=[Y[0]],features=[X[0]])
                        if a[AUX].isna().any().any():continue # never impute missing endpoints
                        for b in [train,ev]:b['Retention Fraction']=b[Y[0]]/b[AUX[0]]
                        r.fit(w,d,'quadratic',s,f,train,ev,['Quadratic'],targets=[AUX[1],'Retention Fraction'])
                    else: tune(r,s,f,train,ev)
    else:raise ValueError(w)
def tune(r,s,f,tr,ev):
    from itertools import product
    inner=list(KFold(3).split(np.arange(len(tr))));spaces={'MLP':[dict(hidden_layer_sizes=h,alpha=a) for h,a in product([(30,),(100,),(30,30)],[1e-4,1e-2])], 'GBR':[dict(max_depth=d,n_estimators=n) for d,n in product([2,3,5],[100,200])]}
    for target in Y:
        xx,yy=tr[X],tr[target];best={};rng=np.random.default_rng(7)
        for name,cands in spaces.items():
            scores=[];idx=rng.choice(6,3,replace=False)
            for i,p in enumerate(cands):
                v=float(cross_val_score(model(name,p),xx,yy,cv=inner,scoring='r2',error_score='raise').mean());scores.append(v);r.tune.append(dict(seed=s,fold=f,target=target,stage=name,candidate=i,parameters=json.dumps(p),score=v,criterion='mean_inner_R2',random_candidate=i in idx))
            best[name]={'grid':cands[int(np.argmax(scores))],'random':cands[int(idx[np.argmax(np.array(scores)[idx])])]}
        r.fit('tuning','LHS','fixed',s,f,tr,ev,['HM1'],targets=[target])
        for strategy in ['random','grid']:
            est=[('mlp',model('MLP',best['MLP'][strategy])),('gbr',model('GBR',best['GBR'][strategy]))];alphas=[.0001,.001,.01,.1,1,10,100];ss=[]
            for alpha in alphas:
                m=StackingRegressor(estimators=est,final_estimator=Ridge(alpha=alpha),cv=5,n_jobs=1);v=-float(cross_val_score(m,xx,yy,cv=inner,scoring='neg_root_mean_squared_error',error_score='raise').mean());ss.append(v);r.tune.append(dict(seed=s,fold=f,target=target,stage=strategy,candidate=alpha,parameters=json.dumps({'mlp':best['MLP'][strategy],'gbr':best['GBR'][strategy]}),score=v,criterion='mean_inner_RMSE'))
            m=StackingRegressor(estimators=est,final_estimator=Ridge(alpha=alphas[int(np.argmin(ss))]),cv=5,n_jobs=1);r.fit('tuning','LHS',strategy,s,f,tr,ev,['HM1'],targets=[target],est=m)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--experiment',choices=['sizes','nested','flagged','matched','fixed','stacking','ofat','comparative','tuning','gas_balance'],required=True);p.add_argument('--out',required=True);p.add_argument('--seeds',nargs='+',type=int,default=SEEDS);p.add_argument('--models',nargs='+',choices=MODELS);a=p.parse_args();names=a.models or (MODELS if a.experiment=='comparative' else BASE+['HM1','HM2'] if a.experiment=='stacking' else BASE);r=Run(a.out)
    try:execute(r,a.experiment,a.seeds,names)
    except BaseException:r.save('INCOMPLETE');raise
    else:r.save('completed requested reconstruction; manuscript agreement not established')
