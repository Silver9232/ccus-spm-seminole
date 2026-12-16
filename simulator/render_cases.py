"""Render generic model decks from the archived input rows, preserving case IDs."""
from pathlib import Path
from decimal import Decimal
import argparse, csv, hashlib, re, shutil
from mako.template import Template
MODEL = Path(__file__).resolve().parent

def render(inputs, design, n, output, selected=None):
    with Path(inputs).open(newline='', encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != n:
        raise ValueError(f'Expected {n} rows, found {len(rows)}')
    ids = [f'{design}_{n}_{i:03d}' for i in range(1, n+1)]
    if selected and not set(selected) <= set(ids):
        raise ValueError('Requested case IDs do not belong to this design')
    out = Path(output).resolve()
    out.mkdir(parents=True, exist_ok=False)
    (out/'cases').mkdir()
    shutil.copytree(MODEL/'include',out/'include')
    t = Template(filename=str(MODEL/'generic_sag.mako'))
    manifest = []
    for cid,row in zip(ids,rows):
        if 'case_id' in row and row['case_id'] != cid:
            raise ValueError('Input case IDs do not agree with archived row order')
        if selected and cid not in selected:
            continue
        qg, qs, fc = [Decimal(row[k]) for k in ('Gas Rate','Water Rate','Foam Concentration')]
        if qg != int(qg) or qs != int(qs) or not (600<=qg<=1500 and 200<=qs<=500 and Decimal('0.1')<=fc<=10):
            raise ValueError(f'Invalid input row: {cid}')
        deck = out/'cases'/f'{cid}.DATA'
        deck.write_text(t.render(flow='flow',grate=int(qg),wrate=int(qs),foamcon=float(fc)),encoding='ascii',newline='\n')
        refs = re.findall(r"(?im)^\s*INCLUDE\s*\n\s*'([^']+)'", deck.read_text())
        if len(refs)!=8 or not all((deck.parent/r).is_file() for r in refs):
            raise ValueError(f'Incomplete include paths: {cid}')
        manifest.append({'case_id':cid,'qg_Mscf_per_d':qg,'qs_stb_per_d':qs,'fc_lb_per_Mscf':fc,'deck':deck.relative_to(out).as_posix(),'sha256':hashlib.sha256(deck.read_bytes()).hexdigest()})
    with (out/'case_manifest.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(manifest[0]));w.writeheader();w.writerows(manifest)
    print(f'Rendered {len(manifest)} input decks; no simulation executed.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs',required=True)
    p.add_argument('--design',choices=['LHS','Random'],required=True)
    p.add_argument('--n',type=int,choices=[50,100,200,300],required=True)
    p.add_argument('--out',required=True)
    p.add_argument('--cases',nargs='+')
    a=p.parse_args();render(a.inputs,a.design,a.n,a.out,a.cases)
