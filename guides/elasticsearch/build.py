"""Turns content/*.txt into out/topics.json and checks every quote against its source. Usage: build.py [-r topic...]"""
import re,sys,json,glob,yaml,os
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from srclib import *
from urllib.parse import quote as uq
ORDER=['Start here','Cluster architecture','Memory','Inside a Lucene index','Lucene and the file system','Writing and durability','Search','Replication and recovery','Cluster coordination','Data lifecycle','Security']
errs=[];warn=[]
def norm(s): return re.sub(r'\s+',' ',s).lower().replace('’',"'").replace('“','"').replace('”','"')
_n={}
def find(src,anch):
    if src not in _n: _n[src]=[(l,s,norm(s)) for l,s in sents(src)]
    for a in anch.split('||'):
        n=norm(a); h=[(l,s) for l,s,m in _n[src] if n in m]
        if len(n)<26 and len({x for _,x in h})>=4: errs.append(f'AMBIGUOUS {src} "{a}" matches {len(h)}'); 
        if h: return min(h,key=lambda x:len(x[1]) if len(x[1])>30 else 999)
def suggest(src,anch):
    w=set(re.findall(r'\w{3,}',anch.lower()))
    return [s[:200] for l,s in sorted(sents(src),key=lambda x:-len(w&set(re.findall(r'\w{3,}',x[1].lower())))/(1+len(x[1])/2000))[:2]]
_h={}
def title(p):
    if p not in _h:
        m=re.search(r'(?m)^# (.+?)(?:\s*\[[^\]]*\])?\s*$',re.sub(r'(?s)```.*?```','',open(p).read())); _h[p]=cl(m[1],'e') if m else os.path.basename(p)
    return _h[p]
BT={'ch-scrub-intro':'Scrub','ch-mount-options':'Administration','ch-checksumming':'Checksumming','ch-subvolume-intro':'Subvolumes','ch-swapfile':'Swapfile','ch-file-attributes':'btrfs-man5'}
# text that the documentation includes in several pages: file -> page that shows it, title
SNIP={'deploy-manage/_snippets/field-doc-sec-limitations.md':('deploy-manage/security/limitations','Security limitations')}
def link(src,l):
    p=path(src);k=src[0]
    if k=='e':
        r=p[len(S)+8:]; w=re.sub(r'(/index)?\.md$','',r); w=w.replace('reference/elasticsearch-plugins','reference/elasticsearch/plugins')
        return ('Elasticsearch docs: '+title(p),'https://www.elastic.co/docs/'+w,f'https://github.com/elastic/elasticsearch/blob/{ES}/docs/{r}?plain=1#L{l}')
    if k=='d':
        r=p[len(S)+5:]
        if r in SNIP: return ('Elasticsearch docs: '+SNIP[r][1],'https://www.elastic.co/docs/'+SNIP[r][0],f'https://github.com/elastic/docs-content/blob/{DC}/{r}?plain=1#L{l}')
        return ('Elasticsearch docs: '+title(p),'https://www.elastic.co/docs/'+re.sub(r'(/index)?\.md$','',r),f'https://github.com/elastic/docs-content/blob/{DC}/{r}?plain=1#L{l}')
    if k=='g':
        r=p[len(S)+3:]; return ('Elasticsearch internals guide: '+re.sub(r'(?<=[a-z])(?=[A-Z])',' ',os.path.basename(p)[:-3]).replace('s3-object-store-requirements','S3 object store requirements'),None,f'https://github.com/elastic/elasticsearch/blob/{ES}/{r}?plain=1#L{l}')
    if k=='j':
        r=p[len(S)+3:]; return ('Elasticsearch source: '+r.replace('server/src/main/java/org/elasticsearch/','').replace('src/main/java/org/elasticsearch/',''),None,f'https://github.com/elastic/elasticsearch/blob/{ES}/{r}#L{l}')
    if k=='l':
        r=p[len(S)+7:]; u=None; m=re.match(r'lucene/([\w/-]+?)/src/java/(org/apache/lucene/.*)\.java$',r)
        if m:
            c=m[2].split('/')[-1]
            if c=='package-info': u=m[2].replace('package-info','package-summary')
            elif re.search(r'(?m)^public (?:abstract |final |sealed |non-sealed )*(?:class|interface|enum|record|@interface) '+c+r'\b',open(p).read()): u=m[2]
            if u: u=f'https://lucene.apache.org/core/10_5_2/{m[1]}/{u}.html'
        return ('Lucene: '+re.sub(r'lucene/[\w/-]+?/src/java/org/apache/lucene/','',r),u,f'https://github.com/apache/lucene/blob/{LU}/{r}#L{l}')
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
BT={'ch-scrub-intro':'Scrub','ch-mount-options':'Administration','ch-checksumming':'Checksumming','ch-subvolume-intro':'Subvolumes','ch-swapfile':'Swapfile','ch-file-attributes':'btrfs-man5'}
CIT=re.compile(r'\s*\[\[(\w)\|(.+?)\]\](?!\])')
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
                a,an=m[1],m[2].replace('|','||')
                if a not in src: errs.append(f'{tid}: alias {a} undeclared ({an[:40]})');return ''
                try: h=find(src[a],an)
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
