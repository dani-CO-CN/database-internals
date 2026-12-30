"""Source access for the Elasticsearch and Lucene atlas. An alias is kind:path.
e = Elasticsearch reference docs (elasticsearch repo, docs/reference)   d = Elastic docs (docs-content repo)
g = internal guides (elasticsearch repo, docs/internal)                 j = Elasticsearch code   l = Lucene code and Javadoc
k = Linux kernel docs   n = Linux man pages   z = OpenZFS docs   b = Btrfs docs   o = OpenZFS code and man pages   c = Linux kernel code   t = e2fsprogs man pages"""
import re,os,sys
HERE=os.path.dirname(os.path.abspath(__file__))
S=os.path.join(HERE,'..','..','.sources','elasticsearch','')
ES='v9.6.0';LU='releases/lucene/10.5.2'
DC='148ffde5afad38c3adbce56935a094bf06e71fe2'
KV='v7.0';E2='v1.47.4';MAN='ae6b221882ce71ba82fcdbe02419a225111502f0';ZF='2ae3b49d123baeda5523bfc9cc395437eb9b83d2';ZV='zfs-2.4.5';BT='4be1f7d9ca3323984f7e0749bfffe8e83c953e99'
RAW='https://raw.githubusercontent.com/'
# folder in .sources/elasticsearch -> where its files come from
BASE={'es/':RAW+f'elastic/elasticsearch/{ES}/','docs/':RAW+f'elastic/docs-content/{DC}/','lucene/':RAW+f'apache/lucene/{LU}/','linux/':RAW+f'torvalds/linux/{KV}/','man/':RAW+f'mkerrisk/man-pages/{MAN}/',
 'zfsdocs/':RAW+f'openzfs/openzfs-docs/{ZF}/','btrfs/':RAW+f'kdave/btrfs-progs/{BT}/','zfs/':RAW+f'openzfs/zfs/{ZV}/','e2fsprogs/':RAW+f'tytso/e2fsprogs/{E2}/'}
JP=['server/src/main/java/org/elasticsearch/','']
LP=['lucene/core/src/java/org/apache/lucene/','lucene/','']
def candidates(a):
    k,p=a.split(':',1)
    return {'e':[S+'es/docs/reference/'+p+'.md',S+'es/docs/reference/'+p+'/index.md',S+'es/docs/'+p+'.md'],'d':[S+'docs/'+p+'.md',S+'docs/'+p+'/index.md'],
       'g':[S+'es/docs/internal/'+p+'.md'],'j':[S+'es/'+b+p+x for b in JP for x in('.java','')],'l':[S+'lucene/'+b+p+x for b in LP for x in('.java','')],
       'k':[S+'linux/Documentation/'+p+'.rst',S+'linux/Documentation/'+p],'n':[S+'man/man'+p.split('.')[-1][0]+'/'+p],'z':[S+'zfsdocs/docs/'+p+'.rst'],'b':[S+'btrfs/Documentation/'+p+'.rst'],'o':[S+'zfs/'+p],'c':[S+'linux/'+p],'t':[S+'e2fsprogs/'+p]}[k]
def path(a):
    for f in candidates(a):
        if os.path.isfile(f): return f
    raise FileNotFoundError(a)
SUB={'es':'Elasticsearch','stack':'Elastic Stack','ilm':'ILM','ilm-init':'ILM','ilm-cap':'Index lifecycle management','kib':'Kibana','ls':'Logstash','ess':'Elastic Cloud Hosted','ech':'Elastic Cloud Hosted','ece':'Elastic Cloud Enterprise','eck':'Elastic Cloud on Kubernetes','slm-init':'SLM','slm':'snapshot lifecycle management','slm-cap':'Snapshot lifecycle management','ccr':'cross-cluster replication','ccr-cap':'Cross-cluster replication','ccr-init':'CCR','ccs':'cross-cluster search','ccs-cap':'Cross-cluster search','ccs-init':'CCS','esql':'ES|QL','ml':'machine learning','ml-cap':'Machine learning','security-features':'security features','data-source':'data view','search-snap':'searchable snapshot','search-snaps':'searchable snapshots','search-snaps-cap':'Searchable snapshots','search-snap-cap':'Searchable snapshot','dlm-init':'DSL','agent':'Elastic Agent','beats':'Beats','fleet':'Fleet','serverless-full':'Elastic Cloud Serverless','serverless-short':'Serverless','es-serverless':'Elasticsearch Serverless','ecloud':'Elastic Cloud','es-repo':'https://github.com/elastic/elasticsearch/','apm-agent':'APM agent','transform-cap':'Transform','transforms-cap':'Transforms','ctransform':'transform','ctransforms':'transforms','transform':'transform','watcher':'Watcher','bbq':'BBQ'}
def cl(t,k):
    if k in 'edg':
        t=re.sub(r'\{\{([\w-]+)\}\}',lambda m:SUB.get(m[1],m[1]),t)
        t=re.sub(r'\{applies_to\}`[^`]*`|\{[a-z_-]+\}`([^`]*)`',lambda m:m[1] or '',t)
        t=re.sub(r'!\[[^\]]*\]\([^)]*\)','',t); t=re.sub(r'\[((?:[^\[\]]|\[[^\]]*\])*)\]\([^)]*\)',r'\1',t); t=re.sub(r'\[([^\]]*)\]\[[^\]]*\]',r'\1',t)
        t=re.sub(r'\s\[[\w-]+\]\s*$','',t)
        if k=='g': t=re.sub(r'\[([^\[\]]+)\](?:\[\])?',r'\1',t)
        t=t.replace('**','').replace('`',''); t=re.sub(r'(?<![\w*])_([^_\s][^_]*)_(?!\w)',r'\1',t); t=re.sub(r'(?<![\w*])\*(\S[^*]*\S)\*(?![\w*])',r'\1',t)
        t=re.sub(r'</?(?:br|b|i|p|code|em|strong|sup|sub|a|span)\b[^>]*>',' ',t)
    elif k in 'jl':
        t=re.sub(r'\{@(?:link|linkplain|code|literal|value)\s+([^}]*)\}',lambda m:(lambda q:q[-1] if len(q)>1 and re.match(r'[\w.#]+(\([^)]*\))?$',q[0]) and m[0][2:6]=='link' else ' '.join(q))(m[1].strip().split(None,1)),t)
        t=re.sub(r'<a\s[^>]*>|</?(?:p|b|i|a|ul|ol|li|br|code|em|tt|strong|pre|h\d|table|tr|td|th|div|dl|dt|dd|sup|sub|blockquote|caption|tbody|span)\b[^>]*>',' ',t)
        t=t.replace('&lt;','<').replace('&gt;','>').replace('&amp;','&').replace('&nbsp;',' ').replace('&mdash;','-').replace('`','').replace('#','' if re.search(r'(^|\s)#\w',t) else '#')
    elif k in 'kzb':
        t=re.sub(r':[\w-]+(?::[\w-]+)?:`~?([^`<]*?)\s*(?:<[^`]*>)?`',r'\1',t); t=re.sub(r'`([^`<]*?)\s*<[^`]*>`__?',r'\1',t); t=t.replace('``','').replace('**','').replace('`',''); t=re.sub(r'(?<!\w)\*(\S[^*]*\S)\*(?!\w)',r'\1',t)
    elif k in 'nt':
        t=t.replace('\\-','-').replace('\\(aq',"'").replace('\\&','').replace('\\(em','-').replace('\\ ',' '); t=re.sub(r'\\f[BIRP]','',t)
    return re.sub(r'\s+',' ',t).replace('\\_','_').strip()
_c={}
def sents(a):
    if a in _c: return _c[a]
    f=path(a);k=a[0];L=open(f,errors='replace').read().split('\n');out=[]
    if f.endswith(('.java','.cpp','.c','.json','.yml','.g4','.options','.service','.conf','.txt')) and k in 'jloc':
        out=[(i+1,re.sub(r'\s+',' ',l).strip()) for i,l in enumerate(L) if l.strip()]
        # a setting's name and its default value stand on two lines: keep them together
        out=[(n,t+' '+L[n].strip()) if re.match(r'"[\w.]+",$',t) and n<len(L) and len(L[n].strip())<60 else (n,t) for n,t in out]
        i=0
        while i<len(L):
            if re.match(r'\s*(//|\*|/\*)',L[i]):
                j=i;buf=[]
                while j<len(L) and re.match(r'\s*(//|\*|/\*)',L[j]):
                    s=re.sub(r'^\s*(///?|/\*+|\*+/|\*/?)\s?','',L[j]); s=re.sub(r'\*/\s*$','',s)
                    if (re.match(r'\s*(<p>|<li>|<h\d|@param|@return|@see|$)',s) or re.match(r'\s*[-*] ',s)) and buf: out+=_split(buf,j-len(buf),k);buf=[]
                    buf.append(re.sub(r'^\s*[-*] ','',s));j+=1
                if buf: out+=_split(buf,j-len(buf),k)
                i=j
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
        blk=[];st=0;fence=False;fm=(L[0].strip()=='---')
        for i,l in enumerate(L+['']):
            s=l.strip()
            if fm:
                if i and s=='---': fm=False
                elif s.startswith('description:'): out.append((i+1,s[12:].strip()))
                continue
            if s.startswith('```'):
                if blk: out+=_split(blk,st,k);blk=[]
                fence=not fence; continue
            if fence:
                if s: out.append((i+1,s))
                continue
            br=not s or re.match(r'(:::|\.\. |={3,}$|-{3,}$|~{3,}$|\^{3,}$|\|[-\s|:]+\|$)',s); it=re.match(r'([-*+]|#\.|\d+[.)]|:)\s+',s); hd=re.match(r'#+ ',s); tb=s.startswith('|')
            if br or it or hd or tb:
                if blk: out+=_split(blk,st,k)
                blk=[]
                if br: continue
                if hd: out.append((i+1,cl(re.sub(r'^#+ ','',s),k)));continue
                if tb:
                    for c in s.strip('|').split(' | '): 
                        if len(c.strip())>3: out+=_split([c],i,k)
                    out.append((i+1,cl(re.sub(r'\s*\|\s*',' / ',s.strip('| ')),k)));continue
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
    for p in re.split(r'(?<=[.!?:])\s+(?=[A-Z"(\d\[])',c):
        if m and (re.search(r'\b(e\.g|i\.e|etc|vs|Fig|ie|eg)\.$',m[-1]) or len(p)<12 or (len(p)<25 and p.startswith('Defaults to '))): m[-1]+=' '+p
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
    lo=0;hi=10**9;rx=None;cap=380;T=False
    for a in sys.argv[1:]:
        if a.startswith('-L'): lo,hi=map(int,a[2:].split('-'));continue
        if a=='-t': T=True;continue
        if a.startswith('-c'): cap=int(a[2:]);continue
        if a.startswith('-g'): rx=a[2:] or None;continue
        print('##',a)
        try: SS=sents(a)
        except (FileNotFoundError,KeyError): print('  MISSING');continue
        seen=set()
        if T and a[0] in 'jl':
            raw=open(path(a),errors='replace').read().split('\n'); SS=[(l,s) for l,s in SS if re.match(r'\s*(//|\*|/\*)',raw[l-1])]
        for l,s in SS:
            if lo<=l<=hi and not (a[0] in 'jl' and l<15) and (not rx or re.search(rx,s,re.I)) and len(s)>24 and s not in seen and not s.startswith(('import ','* ','/*','//')): print(f'{l} {s[:cap]}');seen.add(s)
        lo,hi=0,10**9
