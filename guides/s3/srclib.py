"""Source access for the Amazon S3 atlas. An alias is kind:path.
u = S3 User Guide   w = other AWS documentation, the path after docs.aws.amazon.com/   h = posts and reports by AWS, short names in WEB. Those on aws.amazon.com
    are short passages copied by hand into copied/posts, because the terms of that site do not allow scripts to collect it
a = S3 API model (botocore), a:PutObject is an operation with its request and response, a:CopyPartResult a single data type
m = Mountpoint for Amazon S3   c = aws-c-s3, the S3 client of the AWS Common Runtime   p = papers, passages copied by hand into copied/papers
r = RFC   k = Linux kernel docs   n = Linux man pages   z = OpenZFS docs   b = Btrfs docs

S3 is a service without a version number, so u, w and h are read as they are today. READ is the day when they were read. pages.json keeps a
fingerprint of each page from that day, and build.py names the pages that have changed since."""
import html,json,os,re,sys
HERE=os.path.dirname(os.path.abspath(__file__))
S=os.path.join(HERE,'..','..','.sources','s3','')
READ='2027-01-01'
BC='1.45.11';MP='v1.26.0';CRT='v1.5.3'
KV='v7.0';MAN='ae6b221882ce71ba82fcdbe02419a225111502f0';ZF='2ae3b49d123baeda5523bfc9cc395437eb9b83d2';BT='4be1f7d9ca3323984f7e0749bfffe8e83c953e99'
RAW='https://raw.githubusercontent.com/';DOCS='https://docs.aws.amazon.com/'
# folder in .sources/s3 -> where its files come from. A new READ makes the fetch script download everything again.
BASE={'docs/':DOCS,'atd/':'https://www.allthingsdistributed.com/','rfc/':'https://www.rfc-editor.org/rfc/',
 'botocore/':RAW+f'boto/botocore/{BC}/','mountpoint/':RAW+f'awslabs/mountpoint-s3/{MP}/','crt/':RAW+f'awslabs/aws-c-s3/{CRT}/',
 'linux/':RAW+f'torvalds/linux/{KV}/','man/':RAW+f'mkerrisk/man-pages/{MAN}/','zfsdocs/':RAW+f'openzfs/openzfs-docs/{ZF}/','btrfs/':RAW+f'kdave/btrfs-progs/{BT}/',
 'read on ':READ}
# short name -> file, title, and the address if the file holds copied passages
WEB={'consistency':('atd/2021/04/s3-strong-consistency.html','Diving Deep on S3 Consistency, Werner Vogels, 2021'),
 'bigsystem':('atd/2023/07/building-and-operating-a-pretty-big-storage-system.html','Building and operating a pretty big storage system called S3, Andy Warfield, 2023'),
 'simplicity':('atd/2025/03/in-s3-simplicity-is-table-stakes.html','In S3 simplicity is table stakes, Andy Warfield, 2025'),
 'files':('atd/2026/04/s3-files-and-the-changing-face-of-s3.html','S3 Files and the changing face of S3, Andy Warfield, 2026'),
 'outage2017':('copied/posts/outage2017.txt','Summary of the Amazon S3 Service Disruption in the Northern Virginia (US-EAST-1) Region, 2017','https://aws.amazon.com/message/41926/'),
 'reasoning':('copied/posts/reasoning.txt','How automated reasoning helps us innovate at S3 scale, AWS Storage Blog, 2021','https://aws.amazon.com/blogs/storage/how-automated-reasoning-helps-us-innovate-at-s3-scale/')}
PAPERS={'shardstore':('Using Lightweight Formal Methods to Validate a Key-Value Storage Node in Amazon S3, SOSP 2021','https://www.cs.utexas.edu/~bornholt/papers/shardstore-sosp21.pdf')}
MODEL='botocore/botocore/data/s3/2006-03-01/service-2.json'
LIVE='uwh'
def candidates(a):
    k,p=a.split(':',1)
    if k=='p': return [f'{HERE}/copied/papers/{p}.txt']
    if k=='h' and len(WEB[p])==3: return [f'{HERE}/{WEB[p][0]}']
    return [S+{'u':f'docs/AmazonS3/latest/userguide/{p}.md','w':f'docs/{p}.md','h':WEB[p][0] if k=='h' else '','a':MODEL,'m':'mountpoint/'+p,'c':'crt/'+p,'r':f'rfc/{p}.txt',
       'k':f'linux/Documentation/{p}.rst','n':f'man/man{p[-1]}/{p}','z':f'zfsdocs/docs/{p}.rst','b':f'btrfs/Documentation/{p}.rst'}[k]]
def path(a):
    for f in candidates(a):
        if os.path.isfile(f): return f
    raise FileNotFoundError(a)
def cl(t,k):
    """a passage without its formatting marks"""
    if k in 'uwmc':
        t=re.sub(r'!\[[^\]]*\]\([^)]*\)','',t); t=re.sub(r'\[((?:[^\[\]]|\[[^\]]*\])*)\]\([^)]*\)',r'\1',t); t=re.sub(r'\[([^\]]+)\]\[[^\]]*\]',r'\1',t)
        t=t.replace('**','').replace('`',''); t=re.sub(r'(?<![\w*])_([^_\s][^_]*)_(?!\w)',r'\1',t); t=re.sub(r'(?<![\w*])\*(\S[^*]*\S)\*(?![\w*])',r'\1',t)
        t=re.sub(r'<(https?://[^>]+)>',r'\1',t); t=html.unescape(re.sub(r'</?(?:br|b|i|p|code|em|strong|sup|sub|a|span)\b[^>]*>',' ',t))
        t=re.sub(r'\\([\\`*_{}\[\]()#+.!|<>~-])',r'\1',t)
    elif k in 'kzb':
        t=re.sub(r':[\w-]+(?::[\w-]+)?:`~?([^`<]*?)\s*(?:<[^`]*>)?`',r'\1',t); t=re.sub(r'`([^`<]*?)\s*<[^`]*>`__?',r'\1',t); t=t.replace('``','').replace('**','').replace('`',''); t=re.sub(r'(?<!\w)\*(\S[^*]*\S)\*(?!\w)',r'\1',t)
    elif k=='n':
        t=t.replace('\\-','-').replace('\\(aq',"'").replace('\\&','').replace('\\(em','-').replace('\\ ',' '); t=re.sub(r'\\f[BIRP]','',t)
    return re.sub(r'\s+',' ',t).replace('\\_','_').strip()
def webtext(t):
    """the text of a web page, one list entry for each block"""
    t=re.sub(r'(?s)<!--.*?-->|<(script|style|nav|header|footer|svg|noscript|head)\b.*?</\1>',' ',t)
    t=re.sub(r'(?i)</?(p|div|li|h\d|tr|td|section|article|ul|ol|blockquote|figure|figcaption)\b[^>]*>','\0',t)
    t=html.unescape(re.sub(r'<[^>]+>','',re.sub(r'(?i)<br\b[^>]*>',' ',t)))
    return [x for x in (re.sub(r'\s+',' ',b).strip() for b in t.split('\0')) if x]
_m={}
def model():
    """The API model as data, and for each line with a description its line number, name of the shape and text."""
    if not _m:
        raw=open(S+MODEL,encoding='utf-8').read().split('\n'); _m['d']=json.loads('\n'.join(raw)); _m['l']={}; top=None
        for i,l in enumerate(raw):
            m=re.match(r'    "(\w+)":\{',l)
            if m: top=m[1]
            _m['l'].setdefault(top,[]).append((i+1,l.strip()))
    return _m
def modeldoc(t):
    t=re.sub(r'(?i)</?(p|li|ul|ol|dl|dt|dd|note|important|div|h\d|br|title|replaceable)\b[^>]*>',lambda m:'' if m[1]=='replaceable' else '\0',t)
    return [x for x in (re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',b))).strip() for b in t.split('\0')) if x]
_c={}
def sents(a):
    """list of (line, sentence). For a paper the number is the page, for a web page the number of the paragraph."""
    if a in _c: return _c[a]
    f=path(a);k=a[0];raw=open(f,encoding='utf-8',errors='replace').read();L=raw.split('\n');out=[]
    if k=='h':
        for i,b in enumerate([l for l in L if l.strip()] if f.endswith('.txt') else webtext(raw)): out+=[(i+1,s) for _,s in _split([b],0,k)]
    elif k=='p':
        pg=0
        for l in L:
            m=re.match(r'# page (\d+)',l)
            if m: pg=int(m[1])
            elif l.strip(): out+=[(pg,s) for _,s in _split([l],0,k)]
    elif k=='a':
        M=model();n=a[2:];names=[n];op=M['d']['operations'].get(n)
        if op: names+=[op[x]['shape'] for x in('input','output') if x in op]
        if n not in M['l']: raise KeyError(a)
        for x in names:
            for i,l in M['l'].get(x,[]):
                m=re.match(r'"documentation":(".*"),?$',l)
                if m: out+=[(i,s) for b in modeldoc(json.loads(m[1])) for _,s in _split([b],0,k)]
                elif len(l)>3: out.append((i,l))
    elif f.endswith(('.c','.h','.rs')):
        out=[(i+1,re.sub(r'\s+',' ',l).strip()) for i,l in enumerate(L) if l.strip()];i=0;C=r'\s*(//|\*|/\*)'
        while i<len(L):
            if re.match(C,L[i]):
                j=i;buf=[]
                while j<len(L) and re.match(C,L[j]):
                    s=re.sub(r'^\s*(//[/!]?|/\*+|\*+/|\*/?)\s?','',L[j]); s=re.sub(r'\*/\s*$','',s)
                    if (not s.strip() or re.match(r'\s*([-*]|\d+[.)]) ',s)) and buf: out+=_split(buf,j-len(buf),'m');buf=[]
                    if s.strip(): buf.append(re.sub(r'^\s*[-*] ','',s))
                    j+=1
                    if re.search(r'\*/\s*$',L[j-1]): break
                if buf: out+=_split(buf,j-len(buf),'m')
                i=j
            else: i+=1
    elif k=='n':
        blk=[];st=0
        for i,l in enumerate(L+['.']):
            m=re.match(r'\.(B|I|BR|IR|RB|RI|BI|IB)\s+(.*)',l)
            if m:
                w=m[2]; q=re.findall(r'"([^"]*)"|(\S+)',w); l=(' ' if len(m[1])==1 else '').join(x or y for x,y in q)
            elif l.startswith(('.','\\"',"'")) or not l.strip():
                if blk: out+=_split(blk,st,k)
                blk=[];continue
            if not blk: st=i
            blk.append(l)
    else:
        blk=[];st=0;fence=False
        for i,l in enumerate(L+['']):
            s=re.sub(r'^> ?','',l.strip())
            if s.startswith('```'):
                if blk: out+=_split(blk,st,k);blk=[]
                fence=not fence; continue
            if fence:
                if s: out.append((i+1,s))
                continue
            br=not s or re.match(r'(<a name=|:::|\.\. |={3,}$|-{3,}$|~{3,}$|\^{3,}$|\|[-\s|:]+\|?$)',s); it=re.match(r'([-*+]|#\.|\d+[.)]|:)\s+',s); hd=k!='r' and re.match(r'#+ ',s); tb=s.startswith('|')
            if br or it or hd or tb:
                if blk: out+=_split(blk,st,k)
                blk=[]
                if br: continue
                if hd: out.append((i+1,cl(re.sub(r'^#+ ','',s),k)));continue
                if tb:
                    for c in s.strip('| ').split(' | '):
                        if len(c.strip())>3: out+=_split([re.sub(r'<br ?/?>',' ',c)],i,k)
                    out.append((i+1,cl(re.sub(r'\s*\|\s*',' / ',s.strip('| ')),k)));continue
            if not blk: st=i
            blk.append(re.sub(r'^([-*+]|#\.|\d+[.)]|:)\s+','',s))
    _c[a]=out;return out
def _split(buf,st,k):
    """joins the lines of a paragraph, cuts it into sentences and finds the line on which each one starts"""
    txt='';marks=[]
    for n,b in enumerate(buf): marks.append((len(txt),st+n+1)); txt+=b+' '
    c=cl(txt,k)
    if not c: return []
    m=[]
    for p in re.split(r'(?:(?<=[.!?:])|(?<=[.!?][)"”]))\s+(?=[A-Z"“(\d\[])',c):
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
    # srclib.py [-gREGEX] [-L10-50] [-cMAX] alias...   prints the sentences as build.py sees them
    import signal; signal.signal(signal.SIGPIPE,signal.SIG_DFL)
    lo=0;hi=10**9;rx=None;cap=420
    for a in sys.argv[1:]:
        if a.startswith('-L'): lo,hi=map(int,a[2:].split('-'));continue
        if a.startswith('-c'): cap=int(a[2:]);continue
        if a.startswith('-g'): rx=a[2:] or None;continue
        print('##',a)
        try: SS=sents(a)
        except (FileNotFoundError,KeyError): print('  MISSING');continue
        seen=set()
        for l,s in SS:
            if lo<=l<=hi and (not rx or re.search(rx,s,re.I)) and len(s)>24 and s not in seen: print(f'{l} {s[:cap]}');seen.add(s)
