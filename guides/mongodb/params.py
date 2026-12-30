"""Collects the server parameters from the MongoDB source into params.json. It reads the whole tree, so it needs a full clone of
mongodb/mongo at the version in srclib.py, in .sources/mongodb/mongo."""
import yaml,glob,re,json,os
HERE=os.path.dirname(os.path.abspath(__file__))
R=os.path.join(HERE,'..','..','.sources','mongodb','mongo','')
class L(yaml.SafeLoader):pass
L.add_multi_constructor('',lambda l,s,n:None)
out=[]
CAT=[('storage/wiredtiger','WiredTiger'),('storage','Storage'),('repl','Replication'),('query','Query'),('exec','Query'),('pipeline','Query'),('index','Indexes'),('ttl','Indexes'),('timeseries','Time series'),('/s/','Sharding'),('shard','Sharding'),('global_catalog','Sharding'),('router','Sharding'),('auth','Security'),('crypto','Security'),('ssl','Security'),('net/','Network'),('transport','Network'),('client','Network'),('rpc','Network'),('executor','Network'),('admission','Admission and flow control'),('ftdc','Diagnostics'),('logv2','Diagnostics'),('otel','Diagnostics'),('process_health','Diagnostics'),('session','Sessions and transactions'),('transaction','Sessions and transactions')]
for f in sorted(glob.glob(R+'src/mongo/**/*.idl',recursive=True)):
    if '/test' in f or f.endswith('_test.idl') or 'unittest' in f: continue
    raw=open(f).read()
    if 'server_parameters:' not in raw: continue
    try: d=yaml.load(raw,L)
    except Exception as e: print('ERR',f,str(e)[:80]);continue
    for n,p in (d.get('server_parameters') or {}).items():
        if not isinstance(p,dict): continue
        if p.get('test_only'): continue
        rel=f[len(R):]
        ln=next((i+1 for i,l in enumerate(raw.split('\n')) if re.match(r'\s+["\']?'+re.escape(str(n))+r'["\']?\s*:',l)),1)
        df=p.get('default'); 
        if isinstance(df,dict): df=df.get('expr') or df.get('constant') or str(df)
        v=p.get('validator') or {}
        rg=[]
        for k,s in (('gt','>'),('gte','≥'),('lt','<'),('lte','≤')):
            if k in v:
                x=v[k]; x=x.get('expr') if isinstance(x,dict) else x
                rg.append(f'{s} {x}')
        sa=p.get('set_at'); sa=[sa] if isinstance(sa,str) else (sa or [])
        if p.get('condition',{}) and 'feature_flag' in str(p.get('condition')): pass
        cat=next((c for k,c in CAT if k in rel.replace('src/mongo/','')),'General')
        if cat=='Indexes' and 'index' not in rel and 'ttl' not in rel: cat='General'
        desc=re.sub(r'\s+',' ',str(p.get('description') or '')).strip()
        out.append(dict(n=str(n),d=desc,df=None if df is None else str(df).lower() if isinstance(df,bool) else str(df),r=', '.join(rg),s=[str(x) for x in sa],c=cat,f=rel,l=ln))
out.sort(key=lambda x:(x['c'],x['n'].lower()))
json.dump(out,open(HERE+'/params.json','w'),ensure_ascii=False,indent=0)
from collections import Counter
print(len(out),Counter(x['c'] for x in out),sum(not x['d'] for x in out))
