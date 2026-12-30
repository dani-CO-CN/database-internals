"""Turns content/*.txt into topics.json and checks every quote against its source. Usage: build.py [-r topic...]
A quote is [[alias|exact words]]. If the same words stand in several places of the manual, [[alias@setting|exact words]] names the entry that is meant."""
import re,sys,json,glob,yaml,os
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from srclib import *
from urllib.parse import quote as uq
ORDER=['Start here','Architecture','Memory','Storage','File system','Transactions and MVCC','Vacuum','Durability and recovery','Query processing','Indexes','Replication','Security']
errs=[];warn=[]
def norm(s): return re.sub(r'\s+',' ',s).lower().replace('’',"'").replace('“','"').replace('”','"')
_n={}
_e={}
def entry(src,name):
    """first and last line of the entry with this id in the manual. A setting can be given by its name"""
    if src not in _e:
        t=open(path(src),encoding='utf-8').read();_e[src]=[(m[1],t[:m.start()].count('\n')+1) for m in re.finditer(r'<(?:varlistentry|sect\d|refsect\d)\s[^>]*?id="([^"]+)"',t)]+[('',10**9)]
    for (i,l),(_,l2) in zip(_e[src],_e[src][1:]):
        if i in(name,'guc-'+name.replace('_','-').lower()): return l,l2
    errs.append(f'no entry {name} in {src}');return 0,10**9
def find(src,anch,at=None):
    if src not in _n: _n[src]=[(l,s,norm(s)) for l,s in sents(src)]
    if at:
        a,b=entry(src,at)
        for l,s,m in _n[src]:
            if a<=l<b and any(norm(x) in m for x in anch.split('||')): return l,s
        return None
    for a in anch.split('||'):
        if not a.strip(): errs.append(f'EMPTY alternative in a quote of {src}: {anch}');continue
        n=norm(a); h=[(l,s) for l,s,m in _n[src] if n in m]
        if len(n)<26 and len({x for _,x in h})>=4: errs.append(f'AMBIGUOUS {src} "{a}" matches {len(h)}'); 
        if h: return min(h,key=lambda x:len(x[1]) if len(x[1])>30 else 999)
def suggest(src,anch):
    w=set(re.findall(r'\w{3,}',anch.lower()))
    return [s[:200] for l,s in sorted(sents(src),key=lambda x:-len(w&set(re.findall(r'\w{3,}',x[1].lower())))/(1+len(x[1])/2000))[:2]]
BT={'ch-scrub-intro':'Scrub','ch-mount-options':'Administration','ch-checksumming':'Checksumming','ch-subvolume-intro':'Subvolumes','ch-swapfile':'Swapfile','ch-file-attributes':'btrfs-man5'}
def link(src,l):
    p=path(src);k=src[0]
    if k=='d':
        pg,ti,an=place(p,l); r=p[len(S)+3:]
        return ('PostgreSQL docs: '+ti,'https://www.postgresql.org/docs/19/'+pg.lower()+'.html'+('#'+an.upper() if an else ''),f'https://github.com/postgres/postgres/blob/{PG}/{r}#L{l}')
    if k=='r':
        r=p[len(S)+3:]; return ('PostgreSQL developer notes: '+r.replace('src/backend/','').replace('src/',''),None,f'https://github.com/postgres/postgres/blob/{PG}/{r}'+('?plain=1' if r.endswith('.md') else '')+f'#L{l}')
    if k=='s':
        r=p[len(S)+3:]; return ('PostgreSQL source: '+re.sub(r'^src/(backend/|include/)?','',r),None,f'https://github.com/postgres/postgres/blob/{PG}/{r}#L{l}')
    if k=='k':
        r=p[len(S)+6:]; return ('Linux kernel docs: '+r[14:-4],'https://docs.kernel.org/'+r[14:-4]+'.html',f'https://github.com/torvalds/linux/blob/{KV}/{r}?plain=1#L{l}')
    if k=='n':
        b=os.path.basename(p);n,s=b.rsplit('.',1); return (f'Linux man pages: {n}({s})',f'https://man7.org/linux/man-pages/man{s[0]}/{b}.html',f'https://github.com/mkerrisk/man-pages/blob/{MAN}/man{s[0]}/{b}#L{l}')
    if k=='z':
        r=p[len(S)+13:]; return ('OpenZFS docs: '+os.path.basename(r)[:-4],'https://openzfs.github.io/openzfs-docs/'+uq(r[:-4])+'.html',f'https://github.com/openzfs/openzfs-docs/blob/{ZF}/docs/{uq(r)}?plain=1#L{l}')
    if k=='c':
        r=p[len(S)+6:]; return ('Linux kernel source: '+r,None,f'https://github.com/torvalds/linux/blob/{KV}/{r}#L{l}')
    if k=='t':
        r=p[len(S)+10:]; b=os.path.basename(r).replace('.in','');n,x=b.rsplit('.',1); return (f'e2fsprogs man pages: {n}({x})',f'https://man7.org/linux/man-pages/man{x}/{b}.html',f'https://github.com/tytso/e2fsprogs/blob/{E2}/{r}#L{l}')
    if k=='o':
        r=p[len(S)+4:]
        if r.startswith('man/'): n,x=os.path.basename(r).rsplit('.',1); return (f'OpenZFS man pages: {n}({x})',None,f'https://github.com/openzfs/zfs/blob/{ZV}/{r}#L{l}')
        return ('OpenZFS source: '+os.path.basename(r),None,f'https://github.com/openzfs/zfs/blob/{ZV}/{r}#L{l}')
    if k=='b':
        r=os.path.basename(p)[:-4]; w=BT.get(r,r); return ('Btrfs docs: '+w,f'https://btrfs.readthedocs.io/en/latest/{w}.html',f'https://github.com/kdave/btrfs-progs/blob/{BT_}/Documentation/{r}.rst?plain=1#L{l}')
from srclib import BT as BT_
CIT=re.compile(r'\s*\[\[(\w)(?:@([\w-]+))?\|(.+?)\]\](?!\])')
topics=[];ncl=0
def parse(f):
    global ncl
    for blk in re.split(r'(?m)^(?=@ )',open(f).read()):
        if not blk.strip(): continue
        L=blk.split('\n'); tid,ttl,cat=[x.strip() for x in L[0][2:].split(' | ')]
        t=dict(id=tid,title=ttl,cat=cat,refs=[],rel=[],par=[]); src={};refix={}
        head,*secs=re.split(r'(?m)^# (plain|ops|dev|scene)$','\n'.join(L[1:]))
        def cites(s,ctx):
            def r(m):
                a,at,an=m[1],m[2],m[3].replace('|','||')
                if a not in src: errs.append(f'{tid}: alias {a} undeclared ({an[:40]})');return ''
                try: h=find(src[a],an,at)
                except FileNotFoundError: errs.append(f'{tid}: no file {src[a]}');return ''
                if not h: errs.append(f'{tid}: quote not found in {src[a]}:  {an}\n      ? '+'\n      ? '.join(suggest(src[a],an)));return ''
                l,q=h; key=(src[a],l,q)
                if key not in refix:
                    n,u,g=link(src[a],l); refix[key]=len(t['refs'])+1; q2=q
                    if len(q)>=440:
                        i=norm(q).find(norm(next(x for x in an.split('||') if norm(x) in norm(q)))); b=max(0,i-150)
                        if b: b=q.find(' ',b)+1
                        e=i+280; e=len(q) if e>=len(q) else q.rfind(' ',0,e)
                        q2=('… ' if b else '')+q[b:e]+(' …' if e<len(q) else '')
                    t['refs'].append(dict(n=n,u=u,g=g,q=re.sub(r'\s+',' ',q2).strip(),l=l))
                return f'[^{refix[key]}]'
            o=CIT.sub(r,s)
            if '[^' not in o and '[[' not in s: errs.append(f'{tid}: UNCITED {ctx}: {s[:80]}')
            if '[[' in o: errs.append(f'{tid}: a quote that cannot be read: {o[o.find("[["):][:80]}')
            return o.strip()
        for l in head.strip().split('\n'):
            k,_,v=l.partition(':')
            if k=='src': src=dict(x.replace('~',' ').split('=',1) for x in v.split())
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
                elif l.strip(): out.append(dict(p=cites(l,name)))
            t[name]=out
        for k in('sum','plain','ops','dev','scene'):
            if k not in t: errs.append(f'{tid}: missing {k}')
        ncl+=len(t['refs']); topics.append(t)
def walk(t):
    yield t['sum']
    for k in('plain','ops','dev'):
        for x in t[k]:
            if 'c' not in x: yield x.get('b') or x.get('p')
    for s in t['scene']['steps']: yield s['t']
if __name__=='__main__':
    for f in sorted(glob.glob(HERE+'/content/*.txt')): parse(f)
    topics.sort(key=lambda t:ORDER.index(t['cat']))
    ids={t['id'] for t in topics}; pf=HERE+'/settings.json'; P={p['n'] for p in json.load(open(pf))} if os.path.exists(pf) else set()
    for t in topics:
        for r in t['rel']:
            if r not in ids: errs.append(f"{t['id']}: rel {r}?")
        bad=[p for p in t['par'] if P and p not in P]
        if bad: warn.append(f"{t['id']}: settings missing {bad}")
        t['par']=[p for p in t['par'] if p in P]
        for m in re.findall(r'(?<![`\w$(:/])\{([a-z][a-z0-9-]+)(?:\|[^}]*)?\}',re.sub(r'`[^`]*`','','\n'.join(walk(t))) if 'scene' in t and 'dev' in t else ''):
            if m not in ids: errs.append(f"{t['id']}: link {m}?")
    if '-r' in sys.argv:
        want=sys.argv[sys.argv.index('-r')+1:]
        for t in topics:
            if want and t['id'] not in want: continue
            print('###',t['id'],'|',t['title'])
            for s in walk(t):
                print('*',re.sub(r'\s*\[\^\d+\]','',s))
                for x in re.findall(r'\[\^(\d+)\]',s): r=t['refs'][int(x)-1];print('    =',f"[{r['n']} L{r['l']}]",r['q'])
    else:
        print('\n'.join(errs)); print('\n'.join(warn)); print(len(topics),'topics',ncl,'refs',len(errs),'errors')
    json.dump(topics,open(HERE+'/topics.json','w'),ensure_ascii=False,indent=0)
    if errs: sys.exit(1)
