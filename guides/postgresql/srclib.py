"""Source access for the PostgreSQL atlas. An alias is kind:path.
d = PostgreSQL documentation (doc/src/sgml)   s = PostgreSQL code (src/backend, src/include, src)   r = README files of the PostgreSQL developers
k = Linux kernel docs   n = Linux man pages   z = OpenZFS docs   b = Btrfs docs   o = OpenZFS code and man pages   c = Linux kernel code   t = e2fsprogs man pages"""
import re,os,sys,json,html,bisect
HERE=os.path.dirname(os.path.abspath(__file__))
S=os.path.join(HERE,'..','..','.sources','postgresql','')
PG='REL_19_0'
KV='v7.0';E2='v1.47.4';MAN='ae6b221882ce71ba82fcdbe02419a225111502f0';ZF='2ae3b49d123baeda5523bfc9cc395437eb9b83d2';ZV='zfs-2.4.5';BT='4be1f7d9ca3323984f7e0749bfffe8e83c953e99'
RAW='https://raw.githubusercontent.com/'
# folder in .sources/postgresql -> where its files come from
BASE={'pg/':RAW+f'postgres/postgres/{PG}/','linux/':RAW+f'torvalds/linux/{KV}/','man/':RAW+f'mkerrisk/man-pages/{MAN}/',
 'zfsdocs/':RAW+f'openzfs/openzfs-docs/{ZF}/','btrfs/':RAW+f'kdave/btrfs-progs/{BT}/','zfs/':RAW+f'openzfs/zfs/{ZV}/','e2fsprogs/':RAW+f'tytso/e2fsprogs/{E2}/'}
SP=['src/backend/','src/include/','src/','']
def candidates(a):
    k,p=a.split(':',1)
    return {'d':[S+'pg/doc/src/sgml/'+p+'.sgml'],'s':[S+'pg/'+b+p for b in SP],'r':[S+'pg/src/backend/'+p+'/README',S+'pg/src/backend/'+p,S+'pg/src/'+p],
       'k':[S+'linux/Documentation/'+p+'.rst',S+'linux/Documentation/'+p],'n':[S+'man/man'+p.split('.')[-1][0]+'/'+p],'z':[S+'zfsdocs/docs/'+p+'.rst'],'b':[S+'btrfs/Documentation/'+p+'.rst'],'o':[S+'zfs/'+p],'c':[S+'linux/'+p],'t':[S+'e2fsprogs/'+p]}[k]
def path(a):
    for f in candidates(a):
        if os.path.isfile(f): return f
    raise FileNotFoundError(a)
def cl(t,k):
    if k in 'kzb':
        t=re.sub(r':[\w-]+(?::[\w-]+)?:`~?([^`<]*?)\s*(?:<[^`]*>)?`',r'\1',t); t=re.sub(r'`([^`<]*?)\s*<[^`]*>`__?',r'\1',t); t=t.replace('``','').replace('**','').replace('`',''); t=re.sub(r'(?<!\w)\*(\S[^*]*\S)\*(?!\w)',r'\1',t)
    elif k in 'nt':
        t=t.replace('\\-','-').replace('\\(aq',"'").replace('\\&','').replace('\\(em','-').replace('\\ ',' '); t=re.sub(r'\\f[BIRP]','',t)
    return re.sub(r'\s+',' ',t).replace('\\_','_').strip()
# ---------- PostgreSQL documentation (DocBook) ----------
# what a cross-reference prints in the finished manual: titles of other sections, written by settings.py
XR=json.load(open(HERE+'/xrefs.json')) if os.path.exists(HERE+'/xrefs.json') else {}
def xref(i):
    if i in XR: return XR[i]
    return i[4:].replace('-','_') if i.startswith('guc-') else '[…]'
BLOCK='para|simpara|title|term|entry|row|thead|tbody|tgroup|table|informaltable|colspec|programlisting|screen|synopsis|listitem|varlistentry|variablelist|itemizedlist|orderedlist|simplelist|member|procedure|step|substeps|note|tip|warning|caution|important|sidebar|footnote|figure|example|informalexample|sect[1-5]|chapter|appendix|part|partintro|preface|refentry|refsect[1-3]|refsynopsisdiv|refnamediv|refmeta|refentrytitle|refname|refpurpose|cmdsynopsis|glossentry|glossterm|glossdef|bridgehead|blockquote|formalpara|abstract|qandaset|qandaentry|question|answer|mediaobject|imageobject|caption|segmentedlist|segtitle|seglistitem|seg|glosslist|glossary|biblioentry'
def keep(m): return '\n'*m[0].count('\n')
def untag(t):
    t=re.sub(r'(?s)<!--.*?-->|<indexterm\b[^>]*/>|<indexterm\b.*?</indexterm>|<\?.*?\?>|<!\[%[^\[]*\[|\]\]>',keep,t)
    t=re.sub(r'(?s)(<(programlisting|screen|synopsis)\b[^>]*>)(.*?)(</\2>)',lambda m:m[1]+m[3].replace('\n','\x00\n')+m[4],t)
    t=re.sub(r'(?s)<xref\s[^>]*?linkend="([^"]+)"[^>]*?/>',lambda m:xref(m[1])+keep(m),t)
    t=re.sub(r'(?s)</?(?:%s)\b[^>]*>'%BLOCK,lambda m:'\x00'+keep(m),t)
    t=re.sub(r'</?quote>','"',t)
    t=re.sub(r'(?s)<(optional)>(.*?)</\1>',r'[\2]',t)
    t=re.sub(r'(?s)</?[a-zA-Z][^>]*>',keep,t)
    t=t.replace('&version;','19.0').replace('&majorversion;','19').replace('&zwsp;','').replace('&mdash;',' - ').replace('&nbsp;',' ')
    return html.unescape(t)
def docsents(f):
    out=[];blk=[];st=0
    for i,l in enumerate(untag(open(f).read()).split('\n')):
        parts=l.split('\x00')
        for j,p in enumerate(parts):
            if j:
                if blk: out+=_split(blk,st,'d')
                blk=[]
            if p.strip():
                if not blk: st=i
                blk.append(p.strip())
    if blk: out+=_split(blk,st,'d')
    return out
_m={}
def place(f,line):
    """The page of the manual that shows this line: (id of the page, its title, nearest anchor)."""
    if f not in _m:
        t=re.sub(r'(?s)<!--.*?-->',keep,open(f).read()); st=[];ev=[];nl=[m.start() for m in re.finditer('\n',t)]; ti={}
        for m in re.finditer(r'(?s)<(/?)(chapter|appendix|preface|part|sect[1-5]|refentry|refsect[1-3]|varlistentry|table|figure|glossentry)\b([^>]*)>',t):
            l=bisect.bisect_left(nl,m.start())+1
            if m[1]:
                while st:
                    if st.pop()[0]==m[2]: break
            else:
                q=re.search(r'\bid="([^"]+)"',m[3]); st.append((m[2],q[1] if q else None))
                if q:
                    h=re.compile(r'(?s)<(?:refentrytitle|title|glossterm|term)>(.*?)</(?:refentrytitle|title|glossterm|term)>').search(t,m.end())
                    if h: ti[q[1]]=re.sub(r'\s+',' ',html.unescape(re.sub(r'(?s)<[^>]+>','',h[1]))).strip()
            ev.append((l,list(st)))
        _m[f]=(ev,ti)
    ev,ti=_m[f]; st=[]
    for l,s in ev:
        if l>line: break
        st=s
    pg=None;an=None
    for k,i in st:
        if k in('chapter','appendix','preface','part','sect1','refentry') and i: pg=i;an=None
        elif i: an=i
    if pg is None: pg=os.path.basename(f)[:-5]
    return pg,ti.get(pg,pg),an
_c={}
def sents(a):
    if a in _c: return _c[a]
    f=path(a);k=a[0]
    if k=='d': _c[a]=docsents(f);return _c[a]
    L=open(f,errors='replace').read().split('\n');out=[]
    if k in 'soc' and f.endswith(('.c','.h','.cpp','.dat','.txt','.y','.l','.sample','.pl','.build')):
        out=[(i+1,re.sub(r'\s+',' ',l).strip()) for i,l in enumerate(L) if l.strip()]
        i=0
        while i<len(L):
            if re.match(r'\s*(//|\*|/\*)',L[i]):
                j=i;buf=[]
                while j<len(L) and re.match(r'\s*(//|\*|/\*)',L[j]):
                    s=re.sub(r'^\s*(///?|/\*+|\*+/|\*/?)\s?','',L[j]); s=re.sub(r'\*/\s*$','',s)
                    if (not s.strip() or re.match(r'\s*([-*]|\d+[.)]|\(\d+\)) ',s) or re.match(r'\s*[-=]{4,}',s)) and buf: out+=_split(buf,j-len(buf),k);buf=[]
                    if s.strip() and not re.match(r'\s*[-=]{4,}\s*$',s): buf.append(re.sub(r'^\s*[-*] ','',s))
                    elif buf: buf.append('')
                    j+=1
                    if re.search(r'\*/\s*$',L[j-1]): break
                if buf: out+=_split(buf,j-len(buf),k)
                i=j
            else: i+=1
        # comments at the end of a line of code, which can go on in the next lines
        i=0
        while i<len(L):
            m=re.match(r'^(\s*[^\s/*].*?)/\*+\s?(.*)$',L[i])
            if m:
                buf=[m[2]];j=i
                while '*/' not in L[j] and j+1<len(L) and j-i<12: j+=1;buf.append(re.sub(r'^\s*\*(?!/)\s?','',L[j]))
                if j>i: out+=_split([re.sub(r'\*/.*$','',b) for b in buf],i,k)
                i=j+1
            else: i+=1
    elif k=='o':
        # man pages in mdoc: a line that starts with a dot is a macro, and its words belong to the sentence
        blk=[];st=0
        for i,l in enumerate(L+['.Pp']):
            m=re.match(r'\.(Sy|Ar|Nm|Pa|Em|Li|Fl|Xr|Qq|Dq|Pq|No|Sq|Va|Cm|Op|Ns|Ic)\b\s*(.*)',l)
            if m:
                w=_un(m[2])
                w=re.sub(r'\s+([.,;:)])(?=\s|$)',r'\1',w)
                if not blk: st=i
                blk.append(w)
            elif l.startswith('.') or not l.strip():
                if blk: out+=_split(blk,st,k)
                blk=[]
                # the head of a list entry names the setting and its default
                if l.startswith('.It '): out.append((i+1,_un(l[4:])))
            else:
                if not blk: st=i
                blk.append(_un(l))
    elif k in 'nt':
        blk=[];st=0
        for i,l in enumerate(L+['.']):
            m=re.match(r'\.(B|I|BR|IR|RB|RI|BI|IB)\s+(.*)',l)
            if m:
                w=m[2]; q=re.findall(r'"([^"]*)"|(\S+)',w); w=(' ' if len(m[1])==1 else '').join(x or y for x,y in q)
                if not blk: st=i
                blk.append(w)
            elif l.startswith(('.','\\"',"'")) or not l.strip():
                if blk: out+=_split(blk,st,k)
                blk=[]
            else:
                if not blk: st=i
                blk.append(l)
    else:
        blk=[];st=0;fence=False
        for i,l in enumerate(L+['']):
            s=l.strip()
            if s.startswith('```'):
                if blk: out+=_split(blk,st,k);blk=[]
                fence=not fence; continue
            if fence:
                if s: out.append((i+1,s))
                continue
            br=not s or re.match(r'(:::|\.\. |={3,}$|-{3,}$|~{3,}$|\^{3,}$|\|[-\s|:]+\|$)',s); it=re.match(r'([-*+]|#\.|\d+[.)]|:)\s+',s); hd=re.match(r'#+ ',s)
            if br or it or hd:
                if blk: out+=_split(blk,st,k)
                blk=[]
                if br: continue
                if hd: out.append((i+1,cl(re.sub(r'^#+ ','',s),k)));continue
            if not blk: st=i
            blk.append(re.sub(r'^([-*+]|#\.|\d+[.)]|:)\s+','',s))
    _c[a]=out;return out
def _un(w):
    w=re.sub(r'\s?\bNs\s','',w); w=re.sub(r'\b(Sy|Ar|Nm|Pa|Em|Li|Fl|Xr|Qq|Dq|Pq|No|Sq|Va|Cm|Ic)\s','',w)
    for a,b in(('\\-','-'),('\\&',''),('\\(mu','×')): w=w.replace(a,b)
    return w.strip()
def _split(buf,st,k):
    txt='';marks=[]
    for n,b in enumerate(buf): marks.append((len(txt),st+n+1)); txt+=b+' '
    c=cl(txt,k)
    if not c: return []
    m=[]
    for p in re.split(r'(?:(?<=[.!?:])|(?<=[.!?][)"]))\s+(?=[A-Z"(\d\[])',c):
        if m and (re.search(r'\b(e\.g|i\.e|etc|vs|Fig|ie|eg|viz)\.$',m[-1]) or len(p)<12): m[-1]+=' '+p
        else: m.append(p)
    out=[];cur=0
    for p in m:
        ln=None;w=re.findall(r'\w+',p)[:3]
        if w:
            q=re.search(r'[\W_]+'.join(map(re.escape,w)),txt[cur:])
            if q: o=cur+q.start();cur=o+1;ln=[x for y,x in marks if y<=o][-1]
        out.append((ln or st+1,p))
    return out
if __name__=="__main__":
    import signal; signal.signal(signal.SIGPIPE,signal.SIG_DFL)
    lo=0;hi=10**9;rx=None;cap=380;T=True
    for a in sys.argv[1:]:
        if a.startswith('-L'): lo,hi=map(int,a[2:].split('-'));continue
        if a=='-k': T=False;continue
        if a.startswith('-c'): cap=int(a[2:]);continue
        if a.startswith('-g'): rx=a[2:] or None;continue
        print('##',a)
        try: SS=sents(a)
        except (FileNotFoundError,KeyError): print('  MISSING');continue
        seen=set()
        if T and a[0] in 'soc':
            # comments only, unless -k asks for the code lines too
            raw=open(path(a),errors='replace').read().split('\n'); SS=[(l,s) for l,s in SS if re.sub(r'\s+',' ',raw[l-1]).strip()!=s]
        for l,s in SS:
            if lo<=l<=hi and (not rx or re.search(rx,s,re.I)) and len(s)>24 and s not in seen and not s.startswith(('#include','* ','/*','//')): print(f'{l} {s[:cap]}');seen.add(s)
