"""Turns content/*.txt into topics.json and checks every quote against its source. Usage: build.py [-r topic...] or build.py -f FILE...
A quote is [[alias|exact words]]. -r prints topics with their quotes. -f checks only these files of content/ and writes nothing."""
import re,sys,json,glob,yaml,os
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from srclib import *
ORDER=['Start here','Names and places','Writing and surviving','ext4','XFS','Btrfs','Side by side']
# these sections must say what is different in the other file systems
SPECIAL=('ext4','XFS','Btrfs')
TIERS=('plain','versus','ops','dev')
errs=[];warn=[]
def norm(s): return re.sub(r'\s+',' ',s).lower().replace('’',"'").replace('“','"').replace('”','"')
_n={}
def find(src,anch):
    if src not in _n: _n[src]=[(l,s,norm(s)) for l,s in sents(src)]
    if not anch.strip(): errs.append(f'EMPTY quote of {src}');return
    n=norm(anch); h=[(l,s) for l,s,m in _n[src] if n in m]
    if len(n)<26 and len({x for _,x in h})>=4: errs.append(f'AMBIGUOUS {src} "{anch}" matches {len(h)}')
    if h: return min(h,key=lambda x:len(x[1]) if len(x[1])>30 else 999)
def suggest(src,anch):
    w=set(re.findall(r'\w{3,}',anch.lower()))
    return [s[:200] for l,s in sorted(sents(src),key=lambda x:-len(w&set(re.findall(r'\w{3,}',x[1].lower())))/(1+len(x[1])/2000))[:2]]
# the chapters of the Btrfs docs that are shown as a part of other pages
BP={'ch-mount-options':'Administration','ch-fs-limits':'Administration','ch-flexibility':'Administration','ch-sysfs':'Administration','ch-bootloaders':'Administration','ch-balance-intro':'Balance','ch-balance-filters':'Balance',
 'ch-balance-examples':'Balance','ch-swapfile':'Swapfile','ch-checksumming':'Checksumming','ch-compression':'Compression','ch-file-attributes':'Common-features','ch-zoned-intro':'Zoned-mode','ch-seeding-device':'Seeding-device',
 'ch-glossary':'Glossary','ch-hardware-considerations':'Hardware','ch-quota-intro':'Qgroups','ch-scrub-intro':'Scrub','ch-subvolume-intro':'Subvolumes','ch-convert-intro':'Convert','ch-volume-management-intro':'Volume-management'}
def link(src,l):
    """name of the source, place in it, address of the page, address of the line in the pinned file"""
    k,r=src.split(':',1);f=os.path.normpath(path(src));n=f'line {l}';hub='https://github.com/'
    rel=lambda d:os.path.relpath(f,os.path.normpath(S+d))
    if k=='k': return ('Linux kernel docs: '+r,n,f'https://docs.kernel.org/{r}.html',hub+f'torvalds/linux/blob/{KV}/Documentation/{r}.rst?plain=1#L{l}')
    if k=='c': return ('Linux kernel source: '+r,n,None,hub+f'torvalds/linux/blob/{KV}/{r}#L{l}')
    if k=='d': return ('XFS Algorithms & Data Structures: '+r,n,None,hub+f'{XDR}/blob/{XD}/{rel("xfsdoc")}?plain=1#L{l}')
    if k=='b': return ('Btrfs docs: '+BP.get(r,r),n if r not in BP else f'line {l} of {r}',f'https://btrfs.readthedocs.io/en/latest/{BP.get(r,r)}.html',hub+f'kdave/btrfs-progs/blob/{BT}/Documentation/{r}.rst?plain=1#L{l}')
    if k=='x' and not manual(src): return ('xfsprogs source: '+r,n,None,hub+f'{XPR}/blob/{XP}/{rel("xfsprogs")}#L{l}')
    if not manual(src): return ('e2fsprogs source: '+r,n,None,hub+f'tytso/e2fsprogs/blob/{E2}/{rel("e2fsprogs")}#L{l}')
    b,x=os.path.basename(r).rsplit('.',1);u=f'https://man7.org/linux/man-pages/man{x}/{b}.{x}.html'
    if k=='n': return (f'Linux man pages: {b}({x})',n,u,hub+f'mkerrisk/man-pages/blob/{MAN}/man{x}/{b}.{x}#L{l}')
    if k=='e': return (f'e2fsprogs man pages: {b}({x})',n,u,hub+f'tytso/e2fsprogs/blob/{E2}/{rel("e2fsprogs")}#L{l}')
    if k=='x': return (f'xfsprogs man pages: {b}({x})',n,u,hub+f'{XPR}/blob/{XP}/{rel("xfsprogs")}#L{l}')
CIT=re.compile(r'\s*\[\[(\w)\|(.+?)\]\](?!\])')
topics=[];ncl=0
def parse(f):
    global ncl
    for blk in re.split(r'(?m)^(?=@ )',open(f,encoding='utf-8').read()):
        if not blk.strip(): continue
        L=blk.split('\n'); tid,ttl,cat=[x.strip() for x in L[0][2:].split(' | ')]
        t=dict(id=tid,title=ttl,cat=cat,refs=[],rel=[],par=[],see=[]); src={};refix={}
        head,*secs=re.split(r'(?m)^# (plain|versus|ops|dev|scene)$','\n'.join(L[1:]))
        def cites(s,ctx):
            def r(m):
                a,an=m[1],m[2]
                if a not in src: errs.append(f'{tid}: alias {a} undeclared ({an[:40]})');return ''
                try: h=find(src[a],an)
                except FileNotFoundError: errs.append(f'{tid}: no file {src[a]}');return ''
                if not h: errs.append(f'{tid}: quote not found in {src[a]}:  {an}\n      ? '+'\n      ? '.join(suggest(src[a],an)));return ''
                l,q=h; key=(src[a],l,q)
                if key not in refix:
                    n,w,u,g=link(src[a],l); refix[key]=len(t['refs'])+1; q2=q
                    if len(q)>=440:
                        i=norm(q).find(norm(an)); b=max(0,i-150)
                        if b: b=q.find(' ',b)+1
                        e=i+max(280,len(an)+20); e=len(q) if e>=len(q) else q.rfind(' ',0,e)
                        q2=('… ' if b else '')+q[b:e]+(' …' if e<len(q) else '')
                    t['refs'].append(dict(n=n,w=w,u=u,g=g,q=re.sub(r'\s+',' ',q2).strip()))
                return f'[^{refix[key]}]'
            o=CIT.sub(r,s)
            if '[^' not in o and '[[' not in s: errs.append(f'{tid}: UNCITED {ctx}: {s[:80]}')
            if '[[' in o: errs.append(f'{tid}: a quote that cannot be read: {o[o.find("[["):][:80]}')
            return o.strip()
        for l in head.strip().split('\n'):
            k,_,v=l.partition(':')
            if k=='src': src=dict(x.split('=',1) for x in v.split())
        for l in head.strip().split('\n'):
            k,_,v=l.partition(':'); v=v.strip()
            if k=='sum': t['sum']=cites(v,'sum')
            elif k in('rel','par','see') and v: t[k]=[x.strip() for x in v.split(',') if x.strip()]
        for name,txt in zip(secs[::2],secs[1::2]):
            if name=='scene':
                try: sc=yaml.safe_load(txt)
                except Exception as e: errs.append(f'{tid}: YAML {e}');continue
                sc['rows']=[r.split() for r in sc['rows']]
                ids={x.split(':')[0] for r in sc['rows'] for x in r if x!='.'}
                for i in ids^set(sc['nodes']): errs.append(f'{tid}: node {i} mismatch')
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
                elif l.startswith('  - '): out.append(dict(b=cites(l[4:],name),n=1))
                # a table. Its first line holds the headings and needs no quote
                elif l.startswith('| '):
                    hd=not out or 'r' not in out[-1]; r=(l if hd else cites(l,name)).strip().strip('|').strip(); out.append(dict(r=r,h=1) if hd else dict(r=r))
                    w=next(x for x in reversed(out) if x.get('h'))['r'].count(' | ')
                    if r.count(' | ')!=w: errs.append(f'{tid}: a table row with {r.count(" | ")+1} cells instead of {w+1}: {r[:60]}')
                elif l.strip(): out.append(dict(p=cites(l,name)))
            t[name]=out
        for k in('sum','plain','ops','dev','scene')+(('versus',) if cat in SPECIAL else ()):
            if k not in t: errs.append(f'{tid}: missing {k}')
        if cat not in ORDER: errs.append(f'{tid}: no such section: {cat}')
        ncl+=len(t['refs']); topics.append(t)
def walk(t):
    yield t.get('sum','')
    for k in TIERS:
        for x in t.get(k,[]):
            if 'c' not in x and not x.get('h'): yield x.get('b') or x.get('p') or x['r']
    for s in t.get('scene',{}).get('steps',[]): yield s['t']
def heads(d):
    """id -> title of all topics in a folder with content"""
    return dict(re.findall(r'(?m)^@ (\S+) \| (.+?) \| ',''.join(open(f,encoding='utf-8').read() for f in glob.glob(d+'/content/*.txt'))))
if __name__=='__main__':
    only=sys.argv[sys.argv.index('-f')+1:] if '-f' in sys.argv else []
    for f in [HERE+'/content/'+os.path.basename(x) for x in only] or sorted(glob.glob(HERE+'/content/*.txt')): parse(f)
    topics.sort(key=lambda t:ORDER.index(t['cat']) if t['cat'] in ORDER else 99)
    ids=heads(HERE); G={g['id']:g['name'] for g in json.load(open(HERE+'/../../guides.json',encoding='utf-8'))['guides']}; O={}
    pf=HERE+'/settings.json'; P={p['n'] for p in json.load(open(pf,encoding='utf-8'))} if os.path.exists(pf) else set()
    for t in topics:
        for r in t['rel']:
            if r not in ids or r==t['id']: errs.append(f"{t['id']}: rel {r}?")
        bad=[p for p in t['par'] if P and p not in P]
        if bad: errs.append(f"{t['id']}: settings missing {bad}")
        # links to the other guides: see: postgresql/fs-ext4
        for i,x in enumerate(t['see']):
            g,_,o=x.partition('/')
            if g not in O: O[g]=heads(HERE+'/../'+g)
            if g in G and o in O[g]: t['see'][i]=dict(u=f'../{g}/#{o}',t=f'{G[g]}: {O[g][o]}')
            else: errs.append(f"{t['id']}: see {x}?")
        for m in re.findall(r'(?<![`\w$(:/])\{([a-z][a-z0-9-]+)(?:\|[^}]*)?\}',re.sub(r'`[^`]*`','','\n'.join(walk(t)))):
            if m not in ids: errs.append(f"{t['id']}: link {m}?")
    if len({t['id'] for t in topics})<len(topics): errs.append('two topics share an id')
    if '-r' in sys.argv:
        want=sys.argv[sys.argv.index('-r')+1:]
        for t in topics:
            if want and t['id'] not in want: continue
            print('###',t['id'],'|',t['title'])
            for s in walk(t):
                print('*',re.sub(r'\s*\[\^\d+\]','',s))
                for x in re.findall(r'\[\^(\d+)\]',s): r=t['refs'][int(x)-1];print('    =',f"[{r['n']} {r['w']}]",r['q'])
    else:
        print('\n'.join(errs)); print('\n'.join(warn)); print(len(topics),'topics',ncl,'refs',len(errs),'errors')
    if not only and '-r' not in sys.argv: json.dump(topics,open(HERE+'/topics.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
    if errs: sys.exit(1)
