"""Regenerate data-driven audit plots from execution summaries, not manuscript image files."""
from pathlib import Path
import argparse
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from prepare_data import Y
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
COL={'MLP':'#0072B2','GBR':'#D55E00','RF':'#009E73','HM1':'#CC79A7','HM2':'#56B4E9','OLS':'#777777','Quadratic':'#E69F00','GPR':'#000000'}
def draw(input_paths,out):
    p=pd.concat([pd.read_csv(x) for x in input_paths],ignore_index=True);fig,axs=plt.subplots(1,2,figsize=(11,4.3));out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    for ax,target,unit in zip(axs,Y,['Mscf','stb']):
        z=p[p.target==target];labels=sorted(z.config.astype(str).unique(),key=lambda x:(not x.isdigit(),int(x) if x.isdigit() else x));mapping={k:i for i,k in enumerate(labels)}
        for (d,m,part),g in z.groupby(['design','model','partition']):
            g=g.assign(x=g.config.astype(str).map(mapping)).sort_values('x');ax.errorbar(g.x,g.rmse_mean,yerr=g.rmse_std.fillna(0),marker='o' if d=='Random' else 'D',linestyle='-' if part!='test' else '--',capsize=3,color=COL.get(m),label=f'{d} {m} {part}')
        ax.set_xticks(range(len(labels)),labels,rotation=35 if len(labels)>5 else 0);ax.set_ylabel(f'RMSE ({unit})');ax.set_title('Cumulative gas retention' if target==Y[0] else 'Cumulative oil production');ax.grid(alpha=.2);ax.legend(fontsize=7)
    fig.tight_layout();fig.savefig(out.with_suffix('.png'),dpi=300);fig.savefig(out.with_suffix('.pdf'));plt.close(fig)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--summaries',nargs='+',required=True);p.add_argument('--out',required=True);a=p.parse_args();draw(a.summaries,a.out)
