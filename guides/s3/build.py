"""Turns content/*.txt into topics.json and checks every quote against its source. Usage: build.py [-r topic...] or build.py --read
A quote is [[alias|exact words]]. --read stores the fingerprints of the live pages in pages.json. Use it only after you have read the changed
pages and compared the topics that quote them."""
import re,sys,json,glob,yaml,os,hashlib
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from srclib import *
from urllib.parse import quote as uq
ORDER=['Start here','How it is built','Names and objects','Index and consistency','Storage nodes','Durability and integrity','Requests and speed','File system','Storage classes','Data services','Security']
errs=[];warn=[]
def norm(s): return re.sub(r'\s+',' ',s).lower().replace('’',"'").replace('“','"').replace('”','"')
_n={}
def find(src,anch):
    if src not in _n: _n[src]=[(l,s,norm(s)) for l,s in sents(src)]
    for a in anch.split('||'):
        if not a.strip(): errs.append(f'EMPTY alternative in a quote of {src}: {anch}');continue
        n=norm(a); h=[(l,s) for l,s,m in _n[src] if n in m]
        if len(n)<26 and len({x for _,x in h})>=4: errs.append(f'AMBIGUOUS {src} "{a}" matches {len(h)}'); 
        if h: return min(h,key=lambda x:len(x[1]) if len(x[1])>30 else 999)
def suggest(src,anch):
    w=set(re.findall(r'\w{3,}',anch.lower()))
    return [s[:200] for l,s in sorted(sents(src),key=lambda x:-len(w&set(re.findall(r'\w{3,}',x[1].lower())))/(1+len(x[1])/2000))[:2]]
_t={}
def title(p):
    """the title in the first heading of a documentation page"""
    if p not in _t:
        m=re.search(r'(?m)^# *(.+)$',open(p,encoding='utf-8').read()); _t[p]=cl(m[1],'u') if m else os.path.basename(p)[:-3]
    return _t[p]
def frag(q):
    """makes the browser jump to the quoted sentence and mark it. Long quotes are named by their first and last words"""
    w=q.split(); e=lambda x:uq(' '.join(x),safe='').replace('-','%2D')
    return '#:~:text='+(e(w) if len(w)<9 else e(w[:5])+','+e(w[-4:]))
def link(src,l,q):
    """name of the source, place in it, address of the page, address of the line in the pinned file"""
    p=path(src);k=src[0];n=f'line {l}'
    if k=='u':
        r=src[2:]; return ('S3 User Guide: '+title(p),'',f'{DOCS}AmazonS3/latest/userguide/{r}.html'+frag(q),None)
    if k=='w': return ('AWS documentation: '+title(p),'',f'{DOCS}{src[2:]}.html'+frag(q),None)
    if k=='h':
        f,t,*u=WEB[src[2:]]; b=f.split('/')[0]+'/'; return ('Posts and reports by AWS: '+t,'',(u[0] if u else BASE[b]+f[len(b):])+frag(q),None)
    if k=='p':
        t,u=PAPERS[src[2:]]; return ('Papers: '+t,f'page {l}',f'{u}#page={l}',None)
    if k=='a':
        r=src[2:]; return ('S3 API: '+r,f'line {l} of the model',f'{DOCS}AmazonS3/latest/API/API_{r}.html',f'https://github.com/boto/botocore/blob/{BC}/{MODEL[9:]}#L{l}')
    if k=='r': return (f'Internet standards: RFC {src[5:]}',n,f'https://www.rfc-editor.org/rfc/{src[2:]}.html'+frag(q),None)
    if k in 'mc':
        r=src[2:];w,o,v=('Mountpoint for Amazon S3','mountpoint-s3',MP) if k=='m' else ('S3 client of the AWS Common Runtime','aws-c-s3',CRT)
        return (w+': '+r,n,None,f'https://github.com/awslabs/{o}/blob/{v}/{r}'+('?plain=1' if r.endswith('.md') else '')+f'#L{l}')
    if k=='k': return ('Linux kernel docs: '+src[2:],n,'https://docs.kernel.org/'+src[2:]+'.html',f'https://github.com/torvalds/linux/blob/{KV}/Documentation/{src[2:]}.rst?plain=1#L{l}')
    if k=='n':
        b,x=src[2:].rsplit('.',1); return (f'Linux man pages: {b}({x})',n,f'https://man7.org/linux/man-pages/man{x}/{b}.{x}.html',f'https://github.com/mkerrisk/man-pages/blob/{MAN}/man{x}/{b}.{x}#L{l}')
    if k=='z': return ('OpenZFS docs: '+os.path.basename(src[2:]),n,'https://openzfs.github.io/openzfs-docs/'+uq(src[2:])+'.html',f'https://github.com/openzfs/openzfs-docs/blob/{ZF}/docs/{uq(src[2:])}.rst?plain=1#L{l}')
    if k=='b': return ('Btrfs docs: '+src[2:],n,f'https://btrfs.readthedocs.io/en/latest/{src[2:]}.html',f'https://github.com/kdave/btrfs-progs/blob/{BT}/Documentation/{src[2:]}.rst?plain=1#L{l}')
CIT=re.compile(r'\s*\[\[(\w)\|(.+?)\]\](?!\])')
topics=[];ncl=0;used={}
def parse(f):
    global ncl
    for blk in re.split(r'(?m)^(?=@ )',open(f).read()):
        if not blk.strip(): continue
        L=blk.split('\n'); tid,ttl,cat=[x.strip() for x in L[0][2:].split(' | ')]
        t=dict(id=tid,title=ttl,cat=cat,refs=[],rel=[],par=[]); src={};refix={}
        head,*secs=re.split(r'(?m)^# (plain|ops|dev|scene)$','\n'.join(L[1:]))
        def cites(s,ctx):
            def r(m):
                a,an=m[1],m[2].replace('|','||')
                if a not in src: errs.append(f'{tid}: alias {a} undeclared ({an[:40]})');return ''
                try: h=find(src[a],an)
                except FileNotFoundError: errs.append(f'{tid}: no file {src[a]}');return ''
                if not h: errs.append(f'{tid}: quote not found in {src[a]}:  {an}\n      ? '+'\n      ? '.join(suggest(src[a],an)));return ''
                l,q=h; key=(src[a],l,q)
                if key not in refix:
                    n,w,u,g=link(src[a],l,q); refix[key]=len(t['refs'])+1; q2=q
                    if len(q)>=440:
                        i=norm(q).find(norm(next(x for x in an.split('||') if norm(x) in norm(q)))); b=max(0,i-150)
                        if b: b=q.find(' ',b)+1
                        e=i+280; e=len(q) if e>=len(q) else q.rfind(' ',0,e)
                        q2=('… ' if b else '')+q[b:e]+(' …' if e<len(q) else '')
                    t['refs'].append(dict(n=n,w=w,u=u,g=g,q=re.sub(r'\s+',' ',q2).strip())); used.setdefault(src[a],set()).add(tid)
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
    # live pages: has one changed since somebody read it for this guide?
    pf=HERE+'/pages.json'; seen=json.load(open(pf)) if os.path.exists(pf) else {}
    now={a:hashlib.sha256('\n'.join(s for _,s in sents(a)).encode()).hexdigest()[:16] for a in sorted(used) if a[0] in LIVE and '/copied/' not in path(a)}
    if '--read' in sys.argv: json.dump(now,open(pf,'w'),indent=0); seen=now
    for a,h in now.items():
        if seen.get(a)!=h: warn.append(f"page changed since {READ}: {a}, quoted in {', '.join(sorted(used[a]))}" if a in seen else f'page not in pages.json yet: {a}')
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
    json.dump(topics,open(HERE+'/topics.json','w'),ensure_ascii=False,indent=0)
    if errs: sys.exit(1)
