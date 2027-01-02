"""Source access for the file systems atlas. An alias is kind:path.
k = Linux kernel docs (Documentation, without .rst)   c = Linux kernel code   n = Linux man pages, n:fsync.2
e = e2fsprogs, the tools of ext4, manual pages and code, e:misc/mke2fs.8 or e:e2fsck/pass1.c     x = xfsprogs, the tools of XFS, manual pages and code, x:man8/mkfs.xfs.8 or x:mkfs/xfs_mkfs.c
d = XFS Algorithms & Data Structures, the description of the format of XFS on disk, d:btrees
b = Btrfs docs (Documentation in btrfs-progs, without .rst)"""
import html,os,re,sys
HERE=os.path.dirname(os.path.abspath(__file__))
S=os.path.join(HERE,'..','..','.sources','file-systems','')
KV='v7.0';MAN='ae6b221882ce71ba82fcdbe02419a225111502f0';E2='v1.47.4';XP='v7.0.1';XD='7d07fb949b0f3aa05fdaa289fba53e70931e974a';BT='4be1f7d9ca3323984f7e0749bfffe8e83c953e99'
RAW='https://raw.githubusercontent.com/'
# the two XFS repositories live on git.kernel.org. GitHub holds a mirror with the same commits
XPR='kernelorg-mirror/fs_xfs_xfsprogs-dev';XDR='kernelorg-mirror/fs_xfs_xfs-documentation'
# folder in .sources/file-systems -> where its files come from
BASE={'linux/':RAW+f'torvalds/linux/{KV}/','man/':RAW+f'mkerrisk/man-pages/{MAN}/','e2fsprogs/':RAW+f'tytso/e2fsprogs/{E2}/',
 'xfsprogs/':RAW+f'{XPR}/{XP}/','xfsdoc/':RAW+f'{XDR}/{XD}/','btrfs/':RAW+f'kdave/btrfs-progs/{BT}/'}
def candidates(a):
    k,p=a.split(':',1)
    return {'k':[S+f'linux/Documentation/{p}.rst'],'c':[S+'linux/'+p],'n':[S+f'man/man{p[-1]}/{p}'],'e':[S+'e2fsprogs/'+p+x for x in('.in','')],
       'x':[S+'xfsprogs/man/'+p+x for x in('','.in')] if manual(a) else [S+'xfsprogs/'+p],'d':[S+f'xfsdoc/design/XFS_Filesystem_Structure/{p}.asciidoc'],'b':[S+f'btrfs/Documentation/{p}.rst']}[k]
def path(a):
    for f in candidates(a):
        if os.path.isfile(f): return f
    raise FileNotFoundError(a)
def cl(t,k):
    """a passage without its formatting marks"""
    if k in 'kb':
        t=re.sub(r':[\w-]+(?::[\w-]+)?:`~?([^`<]*?)\s*(?:<[^`]*>)?`',r'\1',t); t=re.sub(r'`([^`<]*?)\s*<[^`]*>`__?',r'\1',t)
        t=t.replace('``','').replace('**','').replace('`',''); t=re.sub(r'(?<!\w)\*(\S[^*]*?\S|\S)\*(?!\w)',r'\1',t); t=re.sub(r'(?<=\w)\[[\w#-]+\]_','',t)
    elif k in 'nex':
        t=t.replace('\\-','-').replace('\\(aq',"'").replace('\\&','').replace('\\(em','-').replace('\\(bu','').replace('\\(lq','"').replace('\\(rq','"').replace('\\ ',' ').replace('\\e','\\'); t=re.sub(r'\\f(?:[BIRP1-4]|\(CW|\[\w*\])|\\s[+-]?\d|\\/|\\\|','',t)
    elif k=='d':
        t=re.sub(r'<<[^,>]*,\s*([^>]*)>>',r'\1',t); t=re.sub(r'(?:xref|link|https?)\S*?\[([^\]]+)\]',r'\1',t); t=re.sub(r'<<([^>]*)>>',r'\1',t)
        t=t.replace('``','"').replace("''",'"'); t=re.sub(r'(?<![\w+])\+(\S[^+]*?\S|\S)\+(?![\w+])',r'\1',t); t=re.sub(r'(?<![\w*])\*(\S[^*]*?\S|\S)\*(?![\w*])',r'\1',t)
        t=re.sub(r"(?<![\w'])'(\S[^']*?\S|\S)'(?![\w'])",r'\1',t); t=re.sub(r'(?<![\w_])_(\S[^_]*?\S)_(?!\w)',r'\1',t); t=re.sub(r'\^([^^\s]+)\^',r'^\1',t); t=html.unescape(t)
    return re.sub(r'\s+',' ',t).replace('\\_','_').strip()
def manual(a):
    """is this a manual page? e: and x: also have code, and e: has mke2fs.conf"""
    return a[0] not in 'ex' or bool(re.search(r'\.\d$',a))
_c={}
def sents(a):
    """list of (line, sentence)"""
    if a in _c: return _c[a]
    f=path(a);k=a[0];L=open(f,encoding='utf-8',errors='replace').read().split('\n')
    _c[a]=code(L) if k=='c' or not manual(a) else man(L,k) if k in 'nex' else adoc(L) if k=='d' else rst(L,k)
    return _c[a]
def code(L):
    """every line as it is, and in addition the sentences of the comments"""
    out=[(i+1,re.sub(r'\s+',' ',l).strip()) for i,l in enumerate(L) if l.strip()]
    i=0;C=r'\s*(//|\*|/\*)'
    while i<len(L):
        if re.match(C,L[i]):
            j=i;buf=[]
            while j<len(L) and re.match(C,L[j]):
                s=re.sub(r'^\s*(///?|/\*+|\*+/|\*/?)\s?','',L[j]); s=re.sub(r'\*/\s*$','',s); rule=re.match(r'\s*[-=*]{4,}\s*$',s)
                if buf and (not s.strip() or rule or re.match(r'\s*([-*]|\d+[.)]|\(\d+\)) ',s)): out+=_split(buf,j-len(buf),'c');buf=[]
                if s.strip() and not rule: buf.append(re.sub(r'^\s*[-*] ','',s))
                j+=1
                if re.search(r'\*/\s*$',L[j-1]): break
            if buf: out+=_split(buf,j-len(buf),'c')
            i=j
        else: i+=1
    # comments at the end of a line of code, which can go on in the next lines
    i=0
    while i<len(L):
        m=re.match(r'^(\s*[^\s/*].*?)/\*+\s?(.*)$',L[i])
        if m:
            buf=[m[2]];j=i
            while '*/' not in L[j] and j+1<len(L) and j-i<12: j+=1;buf.append(re.sub(r'^\s*\*(?!/)\s?','',L[j]))
            if j>i: out+=_split([re.sub(r'\*/.*$','',b) for b in buf],i,'c')
            i=j+1
        else: i+=1
    return out
def man(L,k):
    out=[];blk=[];st=0
    for i,l in enumerate(L+['.']):
        m=re.match(r'\.\s*(B|I|BR|IR|RB|RI|BI|IB|SM)\s+(.*)',l)
        if m: l=(' ' if len(m[1])==1 or m[1]=='SM' else '').join(x or y for x,y in re.findall(r'"([^"]*)"|(\S+)',m[2]))
        elif l.startswith(('.','\\"',"'")) or not l.strip():
            if blk: out+=_split(blk,st,k)
            blk=[]
            # the head of a list entry can stand on the line of the macro
            h=re.match(r'\.(?:IP|SS|SH)\s+"?([^"]{4,}?)"?(?:\s+\d+)?$',l)
            if h: out.append((i+1,cl(h[1],k)))
            continue
        if not blk: st=i
        blk.append(l)
    return out
def adoc(L):
    out=[];blk=[];st=0;fence=None
    def flush():
        nonlocal blk
        if blk: out.extend(_split(blk,st,'d'))
        blk=[]
    for i,l in enumerate(L+['']):
        s=l.strip()
        if fence:
            if s==fence: fence=None
            elif s: out.append((i+1,re.sub(r'\s+',' ',s)))
            continue
        if re.match(r'(-{4,}|\.{4,})$',s) and not blk: fence=s;continue
        if not s or s=='+' or s.startswith('//') or re.match(r'(\[.*\]|\|?={3,}|-{2,}|\*{4,}|\.[A-Z].*|(include|image)::.*)$',s): flush();continue
        h=re.match(r'={1,6} (.+)',s);q=re.match(r'(.+?)::+$',s)
        if h or q: flush();out.append((i+1,cl((h or q)[1],'d')));continue
        if s.startswith('|'):
            flush();c=[x.strip() for x in re.split(r'\s*(?<!\\)\|\s*',s.strip('|')) if x.strip()]
            for x in c:
                if len(x)>3: out+=_split([x],i,'d')
            if len(c)>1: out.append((i+1,cl(' / '.join(c),'d')))
            continue
        if re.match(r'([-*.]+|\d+[.)])\s+\S',s): flush()
        if not blk: st=i
        blk.append(re.sub(r'^([-*.]+|\d+[.)])\s+','',s))
    return out
def rst(L,k):
    out=[];blk=[];st=0
    for i,l in enumerate(L+['']):
        s=l.strip()
        br=not s or re.match(r'(\.\. |={3,}[\s=]*$|-{3,}$|~{3,}$|\^{3,}$|\*{3,}$|"{3,}$|[-+|=\s]{6,}$)',s); tb=re.match(r'\|\s.*\|$',s); it=re.match(r'((\* )?[-*+]|#\.|\d+[.)]|:)\s+',s)
        # a line that is indented further than the one before starts a new block, such as the text below a term
        ind=blk and len(l)-len(l.lstrip())!=pre and not it
        if br or it or tb or ind:
            if blk: out+=_split(blk,st,k)
            blk=[]
            if br: continue
            if tb:
                c=[x.strip() for x in s.strip('|').split('|')]
                for x in c:
                    if len(x)>3: out+=_split([x],i,k)
                out.append((i+1,cl(' / '.join(c),k)));continue
        if not blk: st=i
        t=re.sub(r'^((\* )?[-*+]|#\.|\d+[.)]|:)\s+','',s); blk.append(t); pre=len(l)-len(l.lstrip())+(len(s)-len(t) if it else 0)
    return out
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
    # srclib.py [-gREGEX] [-L10-50] [-cMAX] [-k] alias...   prints the sentences as build.py sees them. -k shows the lines of code too, not only the comments
    import signal; signal.signal(signal.SIGPIPE,signal.SIG_DFL)
    lo=0;hi=10**9;rx=None;cap=420;every=False
    for a in sys.argv[1:]:
        if a.startswith('-L'): lo,hi=map(int,a[2:].split('-'));continue
        if a=='-k': every=True;continue
        if a.startswith('-c'): cap=int(a[2:]);continue
        if a.startswith('-g'): rx=a[2:] or None;continue
        print('##',a)
        try: SS=sents(a)
        except (FileNotFoundError,KeyError): print('  MISSING');continue
        if (a[0]=='c' or not manual(a)) and not every:
            raw=open(path(a),errors='replace').read().split('\n'); SS=[(l,s) for l,s in SS if re.sub(r'\s+',' ',raw[l-1]).strip()!=s]
        seen=set()
        for l,s in SS:
            if lo<=l<=hi and (not rx or re.search(rx,s,re.I)) and len(s)>(8 if every else 24) and s not in seen: print(f'{l} {s[:cap]}');seen.add(s)
