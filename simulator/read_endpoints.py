"""Read field-level endpoints from OPM Flow unformatted summary files.
No well-level identifiers or original geographic metadata are required.
"""
import argparse, struct, csv, math
from pathlib import Path

def records(path):
    with open(path,'rb') as f:
        while h:=f.read(4):
            if len(h)!=4: raise ValueError('Incomplete binary record')
            n=struct.unpack('>i',h)[0]
            if not 0<=n<100000000: raise ValueError('Invalid record length')
            data=f.read(n); tail=f.read(4)
            if len(data)!=n or len(tail)!=4 or struct.unpack('>i',tail)[0]!=n: raise ValueError('Corrupt binary record')
            yield data

def keywords(path):
    rs=iter(records(path))
    for h in rs:
        if len(h)!=16: raise ValueError('Invalid Eclipse keyword header')
        k=h[:8].decode().strip(); n=struct.unpack('>i',h[8:12])[0]; typ=h[12:].decode()
        width=8 if typ in ('CHAR','DOUB') else 4
        if typ.startswith('C0'): width=int(typ[2:])
        if n<0 or width<=0: raise ValueError('Invalid keyword size')
        data=bytearray()
        while len(data)<n*width: data.extend(next(rs))
        if len(data)!=n*width: raise ValueError('Wrong keyword record length')
        if typ=='CHAR' or typ.startswith('C0'):
            vals=[data[i:i+width].decode().strip() for i in range(0,len(data),width)]
        else: vals=struct.unpack('>'+str(n)+{'INTE':'i','REAL':'f','DOUB':'d','LOGI':'i'}[typ],data)
        yield k,vals

def read(base):
    base=Path(base); spec=dict(keywords(str(base)+'.SMSPEC')); names=spec['KEYWORDS']
    indices={k:names.index(k) for k in ('TIME','FGIT','FGPT','FOPT')}
    if any(names.count(k)!=1 for k in indices): raise ValueError('Ambiguous field summary keyword')
    units=spec['UNITS']
    if any(units[indices[k]].upper()!='MSCF' for k in ('FGIT','FGPT')) or units[indices['FOPT']].upper()!='STB' or units[indices['TIME']].upper()!='DAYS':
        raise ValueError('Unexpected summary units; inspect the file before comparing')
    last=None; prev=-math.inf
    for k,v in keywords(str(base)+'.UNSMRY'):
        if k!='PARAMS': continue
        if len(v)!=len(names): raise ValueError('Inconsistent summary length')
        if not all(math.isfinite(v[j]) for j in indices.values()): raise ValueError('Nonfinite field summary values')
        if v[indices['TIME']]<prev: raise ValueError('Nonmonotonic summary time')
        prev=v[indices['TIME']];last=v
    if last is None or last[indices['TIME']]!=755: raise ValueError('Day 755 not reached')
    if 'End of simulation' not in Path(str(base)+'.PRT').read_text(errors='replace'): raise ValueError('Completion banner missing')
    gi=last[indices['FGIT']];gp=last[indices['FGPT']]
    return dict(day=last[indices['TIME']],gas_retained_Mscf=gi-gp,oil_produced_stb=last[indices['FOPT']],gas_injected_Mscf=gi,gas_produced_Mscf=gp)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',required=True,help='Path without .SMSPEC/.UNSMRY suffix');p.add_argument('--case-id',required=True);p.add_argument('--reference',default=str(Path(__file__).resolve().parent/'expected_endpoints.csv'));a=p.parse_args()
    actual=read(a.base)
    with open(a.reference,newline='') as f: expected={r['case_id']:r for r in csv.DictReader(f)}
    print('Field-level endpoints:',actual)
    if a.case_id in expected:
        print('Metric, original reference, replay, signed difference, relative difference (%)')
        for k,v in actual.items():
            ref=float(expected[a.case_id][k]);print(k,ref,v,v-ref,(100*(v-ref)/ref if ref else 'undefined'),sep=', ')
        print('No automatic equivalence claim: review endpoint differences and numerical diagnostics.')
