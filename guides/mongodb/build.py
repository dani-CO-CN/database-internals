"""Turns content/*.txt into topics.json and checks every quote against its source. Usage: build.py [-r topic ...] prints claims next to their quotes."""
import re,sys,json,glob,yaml,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from srclib import *
ORDER=['Start here','Architecture','Memory','Storage','File system','Indexes','Transactions and MVCC','Durability and recovery','Query processing','Replication','Sharding','Security']
errs=[];warn=[]
PAGE=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'pages.json')))
WEB={'linux/Documentation/':('Linux kernel docs','https://github.com/torvalds/linux/blob/v6.12/Documentation/'),
 'linux/':('Linux kernel source','https://github.com/torvalds/linux/blob/v6.12/'),
 'zfs/':('OpenZFS source','https://github.com/openzfs/zfs/blob/zfs-2.3.0/'),
 'btrfs-progs/Documentation/':('Btrfs docs','https://github.com/kdave/btrfs-progs/blob/v7.1/Documentation/'),
 'openzfs-docs/docs/':('OpenZFS docs','https://github.com/openzfs/openzfs-docs/blob/2ae3b49d123baeda5523bfc9cc395437eb9b83d2/docs/'),
 'man-pages/':('Linux manual pages','https://github.com/mkerrisk/man-pages/blob/man-pages-5.13/')}
PAPER={'park-atc17':('Papers and articles: iJournaling, USENIX ATC 2017','https://www.usenix.org/system/files/conference/atc17/atc17-park.pdf'),
 'rebello-atc20':('Papers and articles: Can Applications Recover from fsync Failures?, USENIX ATC 2020','https://www.usenix.org/system/files/atc20-rebello.pdf'),
 'matsunobu':('Papers and articles: Why buffered writes are sometimes stalled, Yoshinori Matsunobu, 2014','https://yoshinorimatsunobu.blogspot.com/2014/03/why-buffered-writes-are-sometimes.html'),
 'lwn-842385':('Papers and articles: Fast commits for ext4, LWN.net','https://lwn.net/Articles/842385/')}
def norm(s): return re.sub(r'\s+',' ',s).lower()
def find(src,anch):
    S=sents(src)
    for a in anch.split('||'):
        pin=re.match(r'L(\d+):',a); a=a[pin.end():] if pin else a
        n=norm(a)
        h=[(l,s) for l,s in S if n in norm(s) and (not pin or l==int(pin[1]))]
        if h: return min(h,key=lambda x:len(x[1]) if len(x[1])>30 else 999)
    # split fallback: join neighbours
    return None
def suggest(src,anch):
    w=set(re.findall(r'\w{3,}',anch.lower()))
    S=sorted(sents(src),key=lambda x:-len(w&set(re.findall(r'\w{3,}',x[1].lower())))/(1+len(x[1])/2000))
    return [s[:170] for l,s in S[:2]]
def link(src,l):
    p=path(src); k=src[0]
    if k=='m':
        rel=p[len(DOC):]; g=f'https://github.com/mongodb/docs/blob/{DC}/content/manual/manual/source/{rel}?plain=1#L{l}'
        pg=re.sub(r'\.txt$','',rel) if rel.endswith('.txt') else PAGE.get(re.sub(r'\.\w+$','',rel))
        if not pg: errs.append(f'no page for include {rel}');pg=''
        return ('MongoDB manual: '+pg, f'https://www.mongodb.com/docs/manual/{pg}/', g)
    if k=='x':
        for pre,(nm,g) in WEB.items():
            if src[2:].startswith(pre): return (nm+': '+src[2+len(pre):].replace('%20',' '), None, g+src[2+len(pre):].replace(' ','%20')+('?plain=1' if p.endswith('.rst') else '')+f'#L{l}')
        errs.append('no web root for '+src)
    if k=='p': return PAPER[src[2:]]+(None,)
    if k=='j': return ('MongoDB issue tracker: '+src[2:],'https://jira.mongodb.org/browse/'+src[2:],None)
    rel=p[len(S)+6:]
    g=f'https://github.com/mongodb/mongo/blob/r9.0.9/{rel}'+('?plain=1' if rel.endswith('.md') else '')+f'#L{l}'
    if k=='w':
        n=src[2:]; return ('WiredTiger docs: '+n, f'https://source.wiredtiger.com/develop/{n}.html', g)
    if rel.startswith('src/third_party/wiredtiger/'): return ('WiredTiger source: '+rel[27:],None,g)
    return ('Server source: '+rel.replace('src/mongo/',''),None,g)
CIT=re.compile(r'\s*\[\[(\w+)\|(.+?)\]\](?!\])')
def sentences(s):
    out=[]; k=0; keep=[]
    s=re.sub(r'((?:\s*\[\[.+?\]\](?!\]))+)','\x01',s)
    for part in re.split('(\x01)',s):
        if part=='\x01':
            if out: out[-1][1]=True
            continue
        for x in re.split(r'(?<=[.!?:])(?:\*\*)?\s+(?=[A-Z`*"({])|(?<=[.!?]\*\*)\s+',part):
            if x.strip(' .,*'): out.append([x.strip(),False])
    return [o for o in out if o[1] or not re.fullmatch(r'\*\*[^*]+(\*\*)?\.?',o[0])]
topics=[];ncl=0;ANCH={}
def parse(f):
    global ncl
    for blk in re.split(r'(?m)^(?=@ )',open(f).read()):
        if not blk.strip(): continue
        L=blk.split('\n'); tid,title,cat=[x.strip() for x in L[0][2:].split('|')]
        t=dict(id=tid,title=title,cat=cat,refs=[],rel=[],par=[]); src={};refix={}
        body='\n'.join(L[1:]); head,*secs=re.split(r'(?m)^# (plain|ops|dev|scene)$',body)
        def cites(s,ctx):
            ids=[]
            def r(m):
                a,an=m[1],m[2]
                if a not in src: errs.append(f'{tid}: alias {a} undeclared ({an[:40]})');return ''
                an2=an.replace('|','||').replace('¦','|')
                h=find(src[a],an2)
                if not h: errs.append(f'{tid}: quote not found in {src[a]}:  {an} \n      ? '+'\n      ? '.join(suggest(src[a],an)));return ''
                l,q=h; key=(src[a],l,q)
                if key not in refix:
                    n,u,g=link(src[a],l); refix[key]=len(t['refs'])+1
                    q2=q if len(q)<420 else None
                    if not q2:
                        i=norm(q).find(norm(next(x for x in an2.split('||') if norm(re.sub(r'^L\d+:','',x)) in norm(q)))); b=max(0,i-150); q2=('… ' if b else '')+q[b:i+260]+' …'
                    q2=re.sub(r'^(ref: \S+ )?content: \|\s*','',re.sub(r'<br ?/>',' ',q2.strip())); q2=re.sub(r'\barch-[a-z-]+ "([^"]+)"',r'\1',q2); q2=re.sub(r'\s+See$|^#+ ','',q2); q2=re.sub(r'\s+',' ',q2)
                    ANCH[(tid,refix[key])]=(src[a],an); t['refs'].append(dict(n=n,u=u,g=g,q=q2,l=l if g else None))
                return f'[^{refix[key]}]'
            # [[-]] marks an everyday comparison, an example set-up, simple arithmetic or a pointer: no claim, no source
            for x,ok in sentences(s):
                if not ok: errs.append(f'{tid}: UNCITED {ctx}: {x[:90]}')
            return CIT.sub(r,re.sub(r'\s*\[\[-\]\]','',s)).strip()
        for l in head.strip().split('\n'):
            k,_,v=l.partition(':'); v=v.strip()
            if k=='src': src=dict(x.split('=',1) for x in v.split())
        for l in head.strip().split('\n'):
            k,_,v=l.partition(':'); v=v.strip()
            if k=='sum': t['sum']=cites(v,'sum')
            elif k in('rel','par') and v: t[k]=[x.strip() for x in v.split(',') if x.strip()]
        for name,txt in zip(secs[::2],secs[1::2]):
            if name=='scene':
                try: sc=yaml.safe_load(txt)
                except Exception as e: errs.append(f'{tid}: YAML {e}');continue
                sc['rows']=[r.split() for r in sc['rows']]
                ids={x.split(':')[0] for r in sc['rows'] for x in r if x!='.'}
                for i in ids-set(sc['nodes']): errs.append(f'{tid}: node {i} undefined')
                for s in sc['steps']:
                    s['t']=cites(s['t'],'step'); s['on']=str(s.pop(True,s.pop('on',''))).split()
                    s['fl']=s.get('fl','').split(); s['show']=str(s.get('show','')).split()
                    for i in s['on']+s['show']+list(s.get('set',{}))+[y for x in s['fl'] for y in x.split('>')]:
                        if i not in ids: errs.append(f'{tid}: step ref {i}?')
                t['scene']=sc;continue
            out=[];code=None;lang=''
            for l in txt.strip('\n').split('\n'):
                if l.startswith('```'):
                    if code is None: code=[];lang=l[3:]
                    else: out.append(dict(c='\n'.join(code),g=lang));code=None
                elif code is not None: code.append(l)
                elif l.startswith('- '): out.append(dict(b=cites(l[2:],name)))
                elif l.strip(): out.append(dict(p=cites(l,name)))
            t[name]=out
        ncl+=len(t['refs']); topics.append(t)
if __name__=='__main__':
    for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)),'content/*.txt'))): parse(f)
    topics.sort(key=lambda t:ORDER.index(t['cat']))
    ids={t['id'] for t in topics}; P={p['n'] for p in json.load(open(HERE+'/params.json'))}
    for t in topics:
        for r in t['rel']:
            if r not in ids: errs.append(f"{t['id']}: rel {r}?")
        bad=[p for p in t['par'] if p.rstrip('?') not in P]
        if bad: warn.append(f"{t['id']}: params missing {bad}")
        t['par']=[p.rstrip('?') for p in t['par'] if p.rstrip('?') in P]
        for m in re.findall(r'(?<![`\w$(:])\{([a-z][a-z-]+)(?:\|[^}]*)?\}',json.dumps({k:t[k] for k in('sum','plain','ops','dev') if k in t})):
            if m not in ids: errs.append(f"{t['id']}: link {m}?")
    if '-r' in sys.argv:
        want=sys.argv[sys.argv.index('-r')+1:]
        for t in topics:
            if want and t['id'] not in want: continue
            print('###',t['id'])
            def walk(s):
                n=[int(x) for x in re.findall(r'\[\^(\d+)\]',s)]
                print('*',re.sub(r'\s*\[\^\d+\]','',s)[:330])
                for x in n: print('    =',t['refs'][x-1]['q'][:300])
            walk(t['sum'])
            for k in('plain','ops','dev'):
                for x in t[k]:
                    if 'c' not in x: walk(x.get('b') or x.get('p'))
            for s in t['scene']['steps']: walk(s['t'])
    else:
        print('\n'.join(errs)); print('\n'.join(warn)); print(len(topics),'topics',ncl,'refs',len(errs),'errors')
    json.dump(topics,open(HERE+'/topics.json','w'),ensure_ascii=False,indent=0)
    if errs: sys.exit(1)
