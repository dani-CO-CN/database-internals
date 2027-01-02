"""Collects the options of ext4, XFS and Btrfs into settings.json: mount options, options and features that are chosen when a file system is created,
and the sysctls of XFS. Names and descriptions come from the kernel docs, the manual pages and the Btrfs docs in .sources/file-systems after
tools/fetch_sources.py."""
import json,os,re,sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from srclib import path,cl
from build import link
SRC={'E':'k:admin-guide/ext4','X':'k:admin-guide/xfs','B':'b:ch-mount-options','F':'e:misc/ext4.5','O':'e:misc/mke2fs.8','M':'x:man8/mkfs.xfs.8','C':'b:mkfs.btrfs'}
L={k:open(path(a),encoding='utf-8').read().split('\n') for k,a in SRC.items()}
out={}
def short(paras,n=700):
    """the first paragraphs, up to n characters"""
    d=''
    for p in paras:
        if not p: continue
        if d and len(d)+len(p)>n: break
        if len(p)>n: p=p[:n].rsplit('. ',1)[0]+'.' if '. ' in p[:n] else p[:n].rsplit(' ',1)[0]+' …'
        d=(d+' '+p).strip()
    return d
def add(k,name,fs,kind,c,line,paras,df='',more=''):
    """k: the source. df: the default. more: other spellings"""
    d=short(paras)
    if name in out:
        # several values with an entry each, such as data=ordered and data=journal
        o=out[name]
        if not o['d'].startswith(o['v'].split(',')[0]+': '): o['d']=o['v']+': '+o['d']
        o['d']=short([o['d'],more+': '+d],1400); o['df']=o['df'] or df; o['v']+=', '+more
        return
    n,w,u,g=link(SRC[k],line)
    out[name]=dict(n=name,d=d,df=df,v=more,s=kind,fs=fs,c=c,f=n,u=g,p=u)
def blocks(lines,a,b,head,indent):
    """(line, head of the entry, its paragraphs) for lists of indented text. Notes and code inside an entry are left out"""
    i=a
    while i<b:
        m=head.match(lines[i].expandtabs(8))
        if not m: i+=1;continue
        st=i;term=m[1].strip();i+=1;ps=[[]];skip=None
        while i<b:
            l=lines[i].expandtabs(8);s=l.strip();w=len(l)-len(l.lstrip())
            if s and w<indent: break
            if skip is not None:
                if not s or w>skip: i+=1;continue
                skip=None
            if s.startswith('.. '): skip=w;ps.append([])
            elif not s: ps.append([])
            else:
                if re.match(r'[*-] ',s): ps.append([])
                ps[-1].append(s)
            i+=1
        yield st+1,term,[' '.join(p) for p in ps if p]
def find(k,rx,start=0): return next(i for i in range(start,len(L[k])) if re.match(rx,L[k][i]))
def key(t): return re.split(r'[=<\[\s(|,/]',t.strip())[0]
# ---------- mount options ----------
T=L['E'];a=find('E',r'Options$')
for l,t,ps in blocks(T,a,find('E',r'Data Mode$'),re.compile(r'  (\S.*)$'),8):
    v=re.sub(r'\s*\(\*\)','',t); n='ext4 '+key(t); df=''
    if '(*)' in t:
        # the star marks the default among several spellings, or the option itself
        p=[x.strip() for x in re.split(r',|\||\bor\b',t)]; df=re.sub(r'\s*\(\*\).*','',next((x for x in p if '(*)' in x),t)); df='' if '<' in df or '=' in df and 'data' not in df else df
    add('E',n,'ext4','mount','ext4 mount options',l,[cl(p,'k') for p in ps],df,v)
T=L['X'];a=find('X',r'Mount Options$')
for l,t,ps in blocks(T,a,find('X',r'Deprecation of V4'),re.compile(r'  (\S.*)$'),8):
    m=re.search(r'(\S+) \(default\)',t); v=t.replace(' (default)','')
    for x in (re.split(r' and ',t) if ' and ' in t else [t]): add('X','xfs '+key(x),'XFS','mount','XFS mount options',l,[cl(p,'k') for p in ps],m[1] if m else '',v)
a=find('X',r'sysctls$')
for l,t,ps in blocks(T,a,find('X',r'Deprecated Sysctls'),re.compile(r'  (fs\.\S.*)$'),8):
    r=re.search(r'\((.*Default.*)\)',t) or (ps and re.match(r'\((.*Default.*?)\)',ps[0]))
    if ps and ps[0].startswith('('): ps=[re.sub(r'^\(.*?\)\s*','',ps[0])]+ps[1:]
    q=re.search(r'Min:\s*(\d+)\s+Default:\s*(\d+)\s+Max:\s*(\d+)',r[1]) if r else None
    add('X',key(t),'XFS','sysctl','XFS sysctls',l,[cl(p,'k') for p in ps],q[2] if q else '',f'{q[1]} to {q[3]}' if q else '')
T=L['B'];a=find('B',r'acl, noacl')
e=next((i for i in range(a,len(T)) if re.match(r'DEPRECATED MOUNT|NOTES ON GENERIC',T[i])),len(T))
for l,t,ps in blocks(T,a,e,re.compile(r'([a-z]\S.*)$'),8):
    h=re.match(r'\((.*)\)\s*$',ps[0]) if ps else None
    if h: ps=ps[1:]
    d=re.search(r'default:\s*((?:[^,()]|\([^()]*\))+)',h[1]) if h else None
    add('B','btrfs '+key(t),'Btrfs','mount','Btrfs mount options',l,[cl(p,'b') for p in ps],cl(d[1],'b').strip('*') if d else '',cl(t,'b'))
# ---------- chosen when the file system is created ----------
def manlist(k,a,b,rx):
    """(line, match, paragraphs) for the entries of a manual page that begin with .TP"""
    T=L[k];i=a
    while i<b:
        m=re.match(rx,T[i]) if T[i-1].startswith('.TP') else None
        if not m: i+=1;continue
        st=i;i+=1;ps=[[]];pre=False
        while i<b and not re.match(r'\.(TP|RE|SH|PD|SS)\b',T[i]):
            l=T[i]
            if l.startswith('.nf'): pre=True
            elif l.startswith('.fi'): pre=False
            elif pre: pass
            elif re.match(r'\.(IP|PP|br|sp)\b',l) or not l.strip(): ps.append([])
            else:
                q=re.match(r'\.(B|I|BR|IR|RB|RI|BI|IB)\s+(.*)',l)
                ps[-1].append((' ' if len(q[1])==1 else '').join(x or y for x,y in re.findall(r'"([^"]*)"|(\S+)',q[2])) if q else '' if l.startswith('.') else l)
            i+=1
        yield st+1,m,[cl(' '.join(p),'n') for p in ps if p]
T=L['F'];a=find('F',r'\.SH FILE SYSTEM FEATURES')
for l,m,ps in manlist('F',a,find('F',r'\.SH MOUNT OPTIONS'),r'\.B (\S+)$'): add('F','mkfs.ext4 -O '+m[1],'ext4','format','ext4 features',l,ps)
T=L['O'];a=find('O',r'\.SH OPTIONS')
for l,m,ps in manlist('O',a,find('O',r'\.SH ENVIRONMENT'),r'\.BI? "?\\-([bCEgGiIJmNTt])\b'): add('O','mkfs.ext4 -'+m[1],'ext4','format','mkfs.ext4 options',l,ps)
T=L['M'];sec=None
heads=[(i,m[1]) for i,l in enumerate(T) for m in [re.match(r'\.BI \\-(\w) "',l)] if m]
for (i,o),(j,_) in zip(heads,heads[1:]+[(find('M',r'\.SH Configuration File Format|\.SH CONFIGURATION|\.SH SEE ALSO'),'')]):
    for l,m,ps in manlist('M',i+1,j,r'\.BI? "?([a-z]\w+)'):
        if m[1]!='Section': add('M',f'mkfs.xfs -{o} {m[1]}','XFS','format','mkfs.xfs options',l,ps)
T=L['C'];a=find('C',r'OPTIONS$')
for l,t,ps in blocks(T,a,find('C',r'DEPRECATED OPTIONS'),re.compile(r'(-[\w-]*\w.*)$'),8):
    if re.match(r'(-f|-q|-v|-V|--help|-U|--device-uuid|-L|-O|--reflink|--shrink|--compress|-u|-r|--inode)',t): continue
    add('C','mkfs.btrfs '+re.search(r'--[\w-]+',t)[0],'Btrfs','format','mkfs.btrfs options',l,[cl(p,'b') for p in ps],'',cl(t,'b'))
a=find('C',r'FILESYSTEM FEATURES$')
for l,t,ps in blocks(T,a,find('C',r'BLOCK GROUPS'),re.compile(r'([a-z][\w-]+)$'),8):
    h=re.match(r'\((.*?)\)\s*$',ps[0]) if ps else None
    if not h: continue
    m=re.search(r'default since ([^,]+)',h[1]); add('C','mkfs.btrfs -O '+t,'Btrfs','format','Btrfs features',l,[cl(p,'b') for p in ps[1:]],'on since '+m[1] if m else '',h[1])
# defaults where the code of the pinned version differs from its documentation: the line that proves it, and what to show
for n,a,q,t in [('ext4 dioread_lock','c:fs/ext4/super.c','set_opt(sb, DIOREAD_NOLOCK);','dioread_nolock in the code of v7.0. The docs say dioread_lock'),
    ('mkfs.xfs -n parent','x:mkfs/xfs_mkfs.c','.parent_pointers = true,','on in the code of 7.0.1. The manual page says off'),
    ('mkfs.xfs -i exchange','x:mkfs/xfs_mkfs.c','.exchrange = true,','on in the code of 7.0.1. The manual page says off')]:
    if q not in open(path(a),encoding='utf-8').read(): sys.exit(f'{n}: {a} no longer has the line {q}')
    out[n]['df']=t
P=sorted(out.values(),key=lambda p:(['ext4','XFS','Btrfs'].index(p['fs']),['mount','format','sysctl'].index(p['s']),p['n'].lower()))
json.dump(P,open(HERE+'/settings.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
if __name__=='__main__':
    print(len(P),'settings,',sum(not p['d'] for p in P),'without a description:',[p['n'] for p in P if not p['d']])
    if '-l' in sys.argv:
        for p in P: print(f"{p['n']:36} | {p['df']:14} | {p['v'][:40]:40} | {p['d'][:90]}")
