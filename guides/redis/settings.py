"""Collects the settings of the Redis server into settings.json. Names, default values and whether a setting can change at run time come from
src/config.c, the descriptions from the comments in redis.conf. Both files are in .sources/redis after tools/fetch_sources.py."""
import re,json,os,sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from srclib import S,RD
src=open(S+'redis/src/config.c').read(); conf=open(S+'redis/redis.conf').read().split('\n')
DEF={}
for f in('server.h','sparsearray.h','config.h'):
    p=S+'redis/src/'+f
    if os.path.exists(p):
        for m in re.finditer(r'(?m)^#define\s+(\w+)\s+(.+?)\s*(?:/\*.*)?$',open(p).read()): DEF.setdefault(m[1],m[2])
ENUM={}
for m in re.finditer(r'(?s)configEnum\s+(\w+)\[\]\s*=\s*\{(.*?)\n\};',src):
    for n,v in re.findall(r'\{\s*"([^"]+)",\s*([\w|]+)\s*\}',m[2]): ENUM.setdefault(m[1],{}).setdefault(v,n)
def args(s):
    out=[''];d=0;q=False
    for c in s:
        if c=='"': q=not q
        if not q:
            if c in '({': d+=1
            if c in ')}': d-=1
            if c==',' and d==0: out.append('');continue
        out[-1]+=c
    return [x.strip() for x in out]
def size(n):
    for s,f in(('gb',1024**3),('mb',1024**2),('kb',1024)):
        if n>=f and n%f==0: return f'{n//f}{s}'
    return str(n)
def num(v):
    for _ in range(4): v=re.sub(r'\b[A-Z_]{4,}\w*\b',lambda m:DEF.get(m[0],m[0]),v)
    v=re.sub(r'(?<=\d)(?:ll|LL|l|L|u|U)+\b','',v)
    return eval(v,{}) if re.fullmatch(r'[\d+\-*/ ()<]+',v) else None
# ---------- redis.conf: the comment above a setting and the heading above the comment ----------
def head(i):
    while i>=0:
        m=re.match(r'^#{4,}\s*(\S.*?\S)\s*#{4,}$',conf[i])
        if m: return m[1].capitalize()
        i-=1
    return 'General'
ALL=set(re.findall(r'create\w+Config\("([^"]+)"',src))|set(re.findall(r'create\w+Config\("[^"]+", "([^"]+)"',src))
def setter(l):
    """the name, if this line of redis.conf sets something, also when the line is switched off with a #"""
    m=re.match(r'^(?:# ?)?([a-z][a-z0-9-]+)(?: (.+))?$',l)
    if m and m[1] in ALL and (m[2] is None or not l.startswith('#') or len(m[2].split())<8 and not re.search(r'[a-z]{3,} (is|are|the|to|a|will|can|of|and)\b|\.$',m[2])): return m[1],m[2]
def entry(n):
    hit=[i for i,l in enumerate(conf) if (setter(l) or ('',))[0]==n]
    if not hit: return None
    live=[i for i in hit if not conf[i].startswith('#')]; i=(live or hit)[0]; j=i-1
    # settings that share one comment stand directly below each other
    while j>=0 and (setter(conf[j]) or (not conf[j].strip() and setter(conf[j-1]))): j-=1
    while j>=0 and not conf[j].strip(): j-=1
    k=j
    while k>=0 and conf[k].startswith('#') and not re.match(r'^#{4,}',conf[k]) and not (setter(conf[k]) and not conf[k-1].startswith('# ')) : k-=1
    while k+1<j and setter(conf[k+1]): k+=1
    paras=[' '.join(x for x in p.split()) for p in re.split(r'\n\s*\n','\n'.join(re.sub(r'^# ?(?:-{6,}$)?','',l) for l in conf[k+1:j+1]))]
    return dict(d=paras,l=i+1,v=(setter(conf[i])[1] if live else None),c=head(i))
# settings with a function of their own instead of a default value in config.c. The values stand in server.h, server.c and config.c
SPECIAL={'bind':'* -::*','save':'3600 1 300 100 60 10000','client-output-buffer-limit':'normal 0 0 0, replica 256mb 64mb 60, pubsub 32mb 8mb 60','notify-keyspace-events':'"" (empty)','latency-tracking-info-percentiles':'50 99 99.9','dir':'./'}
KEEP={'HIDDEN_CONFIG'}
out=[]
for m in re.finditer(r'(?m)^    create(\w+?)Config\((.*)$',src):
    a=args(re.sub(r'\)\s*,\s*(?:/\*.*)?$','',m[2])); typ=m[1]; n=a[0].strip('"'); fl=a[2]; l=src[:m.start()].count('\n')+1
    if KEEP&set(re.split(r'\s*\|\s*',fl)): continue
    if typ=='Bool': df={'1':'yes','0':'no'}.get(a[4])
    elif typ in('String','SDS'): df=None if a[5]=='NULL' else num(a[5]) or a[5]
    elif typ=='Enum':
        E=ENUM.get(a[3],{}); df=E.get(a[5]) or ('' if a[5]!='0' else next((x for v,x in E.items() if num(v)==0),None))
        if not df and a[5]!='0': print('enum?',n,a[5])
    elif typ=='Special': df=None
    else:
        v=num(a[6]); df=None if v is None else size(v) if 'MEMORY' in a[7] else str(v)
        if v is None: print('number?',n,a[6])
    if isinstance(df,str) and df in DEF: df=DEF[df]
    if isinstance(df,str) and df.startswith('"'): df=df.strip('"') or '"" (empty)'
    e=entry(n) or (a[1]!='NULL' and entry(a[1].strip('"'))) or None; d=None
    if e:
        d=''
        for p in e['d']:
            p=re.sub(r'\s+',' ',p).strip()
            if not p or len(d)+len(p)>700:
                if d or not p: 
                    if p: break
                    continue
                p=p[:690].rsplit('. ',1)[0]+'.' if '. ' in p[:690] else p[:690].rsplit(' ',1)[0]+' …'
            d=(d+' '+p).strip()
        if typ=='Special': df=SPECIAL.get(n,e['v'])
    out.append(dict(n=n,d=d,df=df,s='run' if 'MODIFIABLE' in fl.replace('IMMUTABLE','') else 'start',c=e['c'] if e else 'Not in redis.conf',f='redis.conf' if e else 'src/config.c',l=e['l'] if e else l,
        u=f'https://github.com/redis/redis/blob/{RD}/'+(f'redis.conf#L{e["l"]}' if e else f'src/config.c#L{l}')))
    if n=='save': out[-1]['d']+=' Redis will save the DB if the given number of seconds elapsed and it surpassed the given number of write operations against the DB.'
    if 'PROTECTED_CONFIG' in fl: out[-1]['s']='protected'
json.dump(out,open(HERE+'/settings.json','w'),ensure_ascii=False,indent=0)
print(len(out),'settings,',sum(1 for o in out if not o['d']),'without a description')
