"""Finds and cleans the source files that the MongoDB guide quotes. An alias is kind:path.
m = MongoDB manual   w = WiredTiger docs   t = WiredTiger source   r = MongoDB server source   x = file systems (Linux, OpenZFS, Btrfs, man pages)
p = papers and articles, j = MongoDB tickets: short passages copied by hand into copied/, because those sites cannot be fetched by script."""
import re,os
HERE=os.path.dirname(os.path.abspath(__file__))
S=os.path.join(HERE,'..','..','.sources','mongodb','')
DC='eb6d234e8a0ecd395dfc092146db1e20f30d6724'
RAW='https://raw.githubusercontent.com/'
# folder in .sources/mongodb -> where its files come from. Change a version here and in WEB and link() in build.py.
BASE={'docs/':RAW+f'mongodb/docs/{DC}/','mongo/':RAW+'mongodb/mongo/r9.0.9/','web/linux/':RAW+'torvalds/linux/v6.12/','web/zfs/':RAW+'openzfs/zfs/zfs-2.3.0/',
 'web/btrfs-progs/':RAW+'kdave/btrfs-progs/v7.1/','web/openzfs-docs/':RAW+'openzfs/openzfs-docs/2ae3b49d123baeda5523bfc9cc395437eb9b83d2/','web/man-pages/':RAW+'mkerrisk/man-pages/man-pages-5.13/'}
DOC=S+'docs/content/manual/manual/source/'
def candidates(a):
    k,p=a.split(':',1)
    if k=='m': return [DOC+p+e for e in ('.txt','.rst','.yaml','')]
    if k=='w': return [S+'mongo/src/third_party/wiredtiger/src/docs/'+p+'.dox']
    if k=='t': return [S+'mongo/src/third_party/wiredtiger/'+p]
    if k=='x': return [S+'web/'+p]
    if k=='p': return [HERE+'/copied/papers/'+p+'.txt']
    if k=='j': return [HERE+'/copied/jira/'+p+'.txt']
    if k=='r': return [S+'mongo/'+b+p+e for b in ('','src/mongo/db/','src/mongo/') for e in ('','.md','/README.md')]
    raise KeyError(a)
def path(a):
    for f in candidates(a):
        if os.path.isfile(f): return f
    raise FileNotFoundError(a)
def cl(t,kind):
    if kind=='m':
        t=re.sub(r':[\w-]+(?::[\w-]+)?:`~?([^`<]*?)\s*<[^`]*>`',r'\1',t)
        t=re.sub(r':[\w-]+(?::[\w-]+)?:`~?(?:bin\.|[a-z]+\.(?=\w+\(\)))?([^`]*)`',r'\1',t)
        t=re.sub(r'`([^`<]*?)\s*<[^`]*>`__?',r'\1',t)
        t=t.replace('``','').replace('|service|','MongoDB').replace('{+service+}','MongoDB')
        t=re.sub(r'\[#[\w-]+\]_','',t); t=t.replace('**','').replace('\\ ','')
        t=re.sub(r'(?<!\w)\*(\S[^*]*\S)\*(?!\w)',r'\1',t)
    elif kind=='w' :
        t=re.sub(r'@(?:c|ref|a|b|em|p|subpage)\s+','',t); t=re.sub(r'</?(?:code|b|i|tt|em|strong)>','',t); t=t.replace('\\c ','').replace('\\ref ','').replace('`','')
    else:
        t=re.sub(r'\[([^\]]*)\]\([^)]*\)',r'\1',t); t=re.sub(r'\[([^\]]*)\]\[[^\]]*\]',r'\1',t)
        t=t.replace('**','').replace('`','')
        t=re.sub(r'(?<![\w*])_([^_]+)_(?!\w)',r'\1',t)
        t=re.sub(r'(?<!\w)\*(\S[^*]*\S)\*(?!\w)',r'\1',t)
    return t.replace('\\_','_')
_c={}
CODE=('.cpp','.h','.c','.idl','.py','.defs')
def sents(a):
    """list of (line, sentence)"""
    if a in _c: return _c[a]
    f=path(a); k=a.split(':')[0]; raw=open(f,errors='replace').read(); out=[]
    L=raw.split('\n')
    if re.search(r'\.\d$',f):
        L=['- '+l[4:].strip() if l.startswith('.It ') else l for l in L]
        L=[re.sub(r'(?<=\s)(Ns|Pq|Ar|Sy|Xr|Pa|Nm|Sx)\s','',re.sub(r'^(?:\.|(?<=- ))(Sy|Ar|Xr|Nm|Pa|Sx|Pq|Em|No) ','',l)) for l in L]
        L=['' if re.match(r'\.(Pp|Ss|Sh|Bl|El|Dl|PP|SH|TP|IP|nf|fi|\\")',l) else re.sub(r'^\.(BR|IR|RB|RI|B|I|SM) (.*)$',lambda m:m[2].replace(' ','',1) if len(m[1])>1 else m[2],l) for l in L]
    if f.endswith(CODE):
        out=[(i+1,re.sub(r'\s+',' ',l).strip()) for i,l in enumerate(L) if l.strip()]
        # comment blocks joined
        i=0
        while i<len(L):
            if re.match(r'\s*(//|\*|/\*)',L[i]):
                j=i;buf=[]
                while j<len(L) and re.match(r'\s*(//|\*|/\*)',L[j]): buf.append(re.sub(r'^\s*(///?|/\*+|\*/?)\s?','',L[j]));j+=1
                pos=i
                out+=_split(buf,i,'r');i=j
            elif re.match(r'\s*description:',L[i]):
                j=i+1; ind=len(L[i])-len(L[i].lstrip()); buf=[re.sub(r'^\s*description:\s*>?-?','',L[i])]
                while j<len(L) and L[j].strip() and len(L[j])-len(L[j].lstrip())>ind: buf.append(L[j].strip());j+=1
                out+=_split([b.strip('"\' ') for b in buf],i,'r');i=j
            else:i+=1
    else:
        blk=[];st=0
        def flush():
            if blk: out.extend(_split(blk,st,k))
        for i,l in enumerate(L):
            s=l.strip()
            br= not s or re.match(r'(\.\. |=+$|-+$|~+$|`{3}|#+ |@section|@subsection|@page|:\w+:(?!`))',s)
            it=re.match(r'([-*+]|#\.|\d+[.)]|\\li|- )\s+',s)
            if br or it:
                flush();blk=[];
                if br:
                    if re.match(r'#+ ',s): out.append((i+1,s))
                    continue
            if not blk: st=i
            blk.append(re.sub(r'^([-*+]|#\.|\d+[.)])\s+','',s))
        flush()
    _c[a]=out; return out
def _split(buf,st,k):
    # clean whole block, map sentence to line by first words
    txt=''; marks=[]
    for n,b in enumerate(buf): marks.append((len(txt),st+n+1)); txt+=b+' '
    raw=re.sub(r'\s+',' ',txt).strip()
    c=re.sub(r'\s+',' ',cl(raw,k)).strip()
    parts=re.split(r'(?<=[.!?:])(?<!_id:)\s+(?=[A-Z"(\d])',c)
    m=[]
    for p in parts:
        if m and (re.search(r'\b(e\.g|i\.e|etc|vs|Fig)\.$',m[-1]) or len(p)<12 ): m[-1]+=' '+p
        else: m.append(p)
    out=[];cur=0
    tot=max(1,len(c))
    for p in m:
        ln=None
        w=re.findall(r'\w+',p)[:3]
        if w:
            rx=r'\W+'.join(map(re.escape,w))
            q=re.search(rx,txt[cur:]) 
            if q:
                o=cur+q.start(); cur=o+1
                ln=[x for (y,x) in marks if y<=o][-1]
        out.append((ln or st+1,p))
    return out
if __name__=='__main__':
    import sys
    lo=0;hi=10**9;rx=None
    for a in sys.argv[1:]:
        if a.startswith('-L'): lo,hi=map(int,a[2:].split('-'));continue
        if a.startswith('-g'): rx=a[2:] or None;continue
        print('##',a)
        try: SS=sents(a)
        except FileNotFoundError: print('  MISSING');continue
        last=''
        for l,s in SS:
            if lo<=l<=hi and (not rx or re.search(rx,s,re.I)) and len(s)>24 and s!=last: print(f'{l} {s[:420]}');last=s
        lo,hi=0,10**9
