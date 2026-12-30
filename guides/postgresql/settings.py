"""Collects the server variables from the PostgreSQL manual and source code into settings.json, and the titles behind the manual's
cross-references into xrefs.json. It reads whole folders, so it needs a full clone of postgres/postgres at the version in srclib.py, in
.sources/postgresql/pg."""
import re,glob,json,os,sys,html
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
import srclib
from srclib import S
R=S+'pg/';D=R+'doc/src/sgml/'
strip=lambda s:re.sub(r'\s+',' ',html.unescape(re.sub(r'(?s)<[^>]+>','',s))).strip()
# ---------- titles of the sections that the manual refers to ----------
lab={};want=set()
used=set()
for f in glob.glob(HERE+'/content/*.txt'):
    for l in re.findall(r'(?m)^src:(.*)$',open(f).read()): used|={x.split('=',1)[1][2:] for x in l.split() if x.split('=',1)[1].startswith('d:')}
for f in glob.glob(D+'**/*.sgml',recursive=True):
    t=re.sub(r'(?s)<!--.*?-->|<indexterm\b.*?</indexterm>','',open(f).read())
    if os.path.relpath(f,D)[:-5] in used or not used or f.endswith('config.sgml'): want|=set(re.findall(r'<xref\s[^>]*?linkend="([^"]+)"',t))
    for m in re.finditer(r'<(\w+)\b([^>]*?)\bid="([^"]+)"([^>]*)>',t):
        x=re.search(r'xreflabel="([^"]+)"',m[0])
        if x: lab[m[3]]=x[1];continue
        if m[1]=='refentry': q=re.compile(r'(?s)<refentrytitle>(.*?)</refentrytitle>').search(t,m.end())
        else: q=re.compile(r'(?s)<(?:title|glossterm|term|refname)>(.*?)</(?:title|glossterm|term|refname)>').search(t,m.end())
        if q: lab[m[3]]=strip(q[1])
json.dump({k:lab[k] for k in sorted(want) if k in lab},open(HERE+'/xrefs.json','w'),ensure_ascii=False,indent=0)
srclib.XR.update({k:lab[k] for k in want if k in lab})
# ---------- values that the code gives as names ----------
DEF={};ENUM={}
for f in glob.glob(R+'src/include/**/*.h',recursive=True)+glob.glob(R+'src/backend/**/*.c',recursive=True):
    for m in re.finditer(r'(?m)^#define\s+(\w+)\s+(.+?)\s*(?:/\*.*)?$',open(f,errors='replace').read()): DEF.setdefault(m[1],m[2])
for f in [R+'src/backend/utils/misc/guc_tables.c']+[x for x in glob.glob(R+'src/backend/**/*.c',recursive=True) if 'config_enum_entry' in open(x,errors='replace').read()]:
    t=open(f,errors='replace').read()
    for m in re.finditer(r'(?s)config_enum_entry\s+(\w+)\[\]\s*=\s*\{(.*?)\n\};',t):
        for n,v in re.findall(r'\{\s*"([^"]+)",\s*([\w ()]+?),\s*(?:true|false)\s*\}',m[2]): ENUM.setdefault(m[1],{}).setdefault(v,n)
UNIT={'GUC_UNIT_KB':('kB',1024),'GUC_UNIT_BLOCKS':('kB',8192),'GUC_UNIT_XBLOCKS':('kB',8192),'GUC_UNIT_MB':('MB',1024**2),'GUC_UNIT_BYTE':('B',1),'GUC_UNIT_MS':('ms',1),'GUC_UNIT_S':('s',1000),'GUC_UNIT_MIN':('min',60000)}
def num(v):
    for _ in range(6):
        n=re.sub(r'\b[A-Za-z_]\w*\b',lambda m:'('+DEF[m[0]]+')' if m[0] in DEF else m[0],v)
        if n==v: break
        v=n
    v=re.sub(r'\(\s*(?:int|double|Size|uint32)\s*\)','',v); v=re.sub(r'(?<=\d)[LU]+\b','',v)
    if re.fullmatch(r'[\d.eE+\-*/ ()]+',v):
        try: return eval(v.replace('/','//') if '.' not in v else v,{})
        except Exception: pass
def show(p):
    v=p.get('boot_val')
    if v is None: return None
    v=v.strip()
    if p['type']=='bool': return {'true':'on','false':'off'}.get(v,DEF.get(v) and {'true':'on','false':'off','1':'on','0':'off'}.get(DEF[v]))
    if p['type']=='enum':
        E=ENUM.get(p.get('options',''),{}); x=v
        for _ in range(4):
            if x in E: return E[x]
            x=DEF.get(x,x)
        return None
    if p['type']=='string':
        if v=='NULL': return None
        m=re.fullmatch(r'"(.*)"',v)
        if m: return m[1] if m[1] else "'' (empty)"
        q=DEF.get(v); m=re.fullmatch(r'"(.*)"',q or ''); return m[1] if m else None
    n=num(v)
    if n is None: return None
    u=next((x for x in UNIT if x in re.split(r'\s*\|\s*',p.get('flags',''))),None)
    if u is None or n in(0,-1): return ('%g'%n if isinstance(n,float) else str(n))
    b=n*UNIT[u][1]
    if u in('GUC_UNIT_MS','GUC_UNIT_S','GUC_UNIT_MIN'):
        for s,f in(('d',86400000),('h',3600000),('min',60000),('s',1000)):
            if b>=f and b%f==0: return f'{int(b//f)}{s}'
        return ('%g'%b)+'ms'
    for s,f in(('TB',1024**4),('GB',1024**3),('MB',1024**2),('kB',1024)):
        if b>=f and b%f==0: return f'{b//f}{s}'
    return f'{b}B'
dat=open(R+'src/backend/utils/misc/guc_parameters.dat').read(); G={}
for m in re.finditer(r"(?s)\{ name => '(\w+)',(.*?)\n\},",dat):
    q={'name':m[1],'l':dat[:m.start()].count('\n')+1}
    for a,b in re.findall(r"(\w+) => '((?:[^'\\]|\\.)*)'",m[2]): q[a]=b.replace("\\'","'")
    G[m[1]]=q
# ---------- the manual ----------
cfg=open(D+'config.sgml').read(); secs=[(m.start(),m[1],strip(re.compile(r'(?s)<title>(.*?)</title>').search(cfg,m.end())[1])) for m in re.finditer(r'<sect([12]) id="[^"]+">',cfg)]
CTX={'PGC_POSTMASTER':'restart','PGC_SIGHUP':'reload','PGC_BACKEND':'connection','PGC_SU_BACKEND':'connection','PGC_SUSET':'superuser','PGC_USERSET':'session','PGC_INTERNAL':'fixed'}
out=[]
STAT={}
seen=set()
sent={}
for l,s in srclib.sents('d:config'): sent.setdefault(l,[]).append(s)
# the text of each entry: its first paragraphs, as the manual prints them
for m in re.finditer(r'(?s)<varlistentry id="guc-[^"]+"[^>]*>(.*?)</varlistentry>\s*(?=<varlistentry|</variablelist)',cfg):
    names=re.findall(r'<term>\s*<varname>(\w+)</varname>',m[1])
    a=cfg[:m.start()].count('\n')+1
    body=re.search(r'(?s)<listitem>(.*)',m[1])
    paras=[re.sub(r'\s+',' ',srclib.untag(p).replace('\x00',' ')).strip() for p in re.findall(r'(?s)<para>(.*?)(?=</para>|<programlisting|<itemizedlist|<variablelist)',body[1] if body else '')]
    d=''
    for p in paras:
        if d and len(d)+len(p)>620: break
        d+=(' ' if d else '')+p
        if len(d)>620: break
    if len(d)>700: d=d[:d.rfind(' ',0,700)]+' …'
    s2=[x for x in secs if x[0]<m.start()]; c1=[x for x in s2 if x[1]=='1'][-1]; c2=[x for x in s2 if x[1]=='2' and x[0]>c1[0]]
    cat=c1[2]+(': '+c2[-1][2] if c2 else '')
    for n in names:
        g=G.get(n)
        if n in seen: continue
        seen.add(n)
        out.append(dict(n=n,d=d,df=show(g) if g else None,s=CTX.get(g['context']) if g else None,c=cat,f='doc/src/sgml/config.sgml',l=a,h=m[0][m[0].index('id="')+4:].split('"')[0]))
miss=[n for n in G if n not in seen]
for n in miss:
    g=G[n]
    if 'GUC_NO_SHOW_ALL' in g.get('flags',''): continue
    out.append(dict(n=n,d=(g.get('short_desc','')+' '+g.get('long_desc','')).strip(),df=show(g),s=CTX[g['context']],c='Only in the source code',f='src/backend/utils/misc/guc_parameters.dat',l=g['l'],h=None))
# ---------- storage parameters of tables and indexes ----------
for fn,cat in(('ref/create_table','Storage parameters of a table'),('ref/create_index','Storage parameters of an index')):
    t=open(D+fn+'.sgml').read()
    for m in re.finditer(r'(?s)<varlistentry id="((?:reloption|index-reloption)-[^"]+)"[^>]*>(.*?)</varlistentry>',t):
        for n in re.findall(r'<term>\s*<(?:literal|varname)>(\w+)</(?:literal|varname)>',m[2])[:1]:
            p=[re.sub(r'\s+',' ',srclib.untag(x).replace('\x00',' ')).strip() for x in re.findall(r'(?s)<para>(.*?)</para>',m[2])]; d=p[0] if p else ''
            out.append(dict(n=n+(' (index)' if 'index' in fn else ' (table)'),d=d[:700]+(' …' if len(d)>700 else ''),df=None,s='table' if 'table' in fn else 'index',c=cat,f='doc/src/sgml/'+fn+'.sgml',l=t[:m.start()].count('\n')+1,h=m[1]))
# defaults that initdb or the server works out, with the words of the manual that say so
FIX={'shared_buffers':('128MB','The default is typically 128 megabytes'),'max_connections':('100','The default is typically 100 connections'),'wal_buffers':('1/32 of shared_buffers, at most 16MB','selects a size equal to 1/32nd (about 3%) of shared_buffers, but not less than 64kB nor more than the size of one WAL segment'),
 'port':('5432','5432 by default'),'unix_socket_permissions':('0777','The default permissions are 0777'),'log_file_mode':('0600','The default permissions are 0600'),'file_extend_method':('posix_fallocate, or write_zeros','This is the default on systems that have the function'),'min_parallel_table_scan_size':('8MB','The default is 8 megabytes (8MB)'),'min_parallel_index_scan_size':('512kB','The default is 512 kilobytes (512kB)'),
 'wal_sync_method':('fdatasync on Linux','except that fdatasync is the default on Linux and FreeBSD'),'max_stack_depth':('2MB','The default setting is two megabytes (2MB)')}
txt=re.sub(r'\s+',' ',srclib.untag(cfg).replace('\x00',' '))
for x in out:
    if x['n'] in FIX and x['c'][:7]!='Storage':
        v,w=FIX[x['n']]; assert w in txt,(x['n'],w); x['df']=v
    if x['df'] is None and x['n'] in G and x['s']!='fixed':
        i=cfg.find('<varlistentry id="'+(x['h'] or '-')+'"'); b=re.sub(r'\s+',' ',srclib.untag(cfg[i:cfg.find('</varlistentry>',i)]).replace('\x00',' ')) if i>=0 else ''
        q=re.search(r'\b(?:[Tt]he default|which defaults to|Default)(?: value| mode)?(?: is|:)?(?: now)?(?: normally| typically)? (\(?-?[\w.]+(?: ?(?:kB|MB|days|megabytes?))?)',b)
        if q and re.search(r'\d',q[1]): x['df']=q[1].rstrip('.')
for x in out:
    h=x.pop('h')
    x['u']='https://www.postgresql.org/docs/19/'+srclib.place(srclib.S+'pg/'+x['f'],x['l'])[0].lower()+'.html#'+h.upper() if h and x['f'].endswith('.sgml') else None
json.dump(sorted(out,key=lambda x:(x['c'],x['n'])),open(HERE+'/settings.json','w'),ensure_ascii=False,indent=0)
from collections import Counter
print(len(out),Counter(x['c'] for x in out)); print('no default',[x['n'] for x in out if x['df'] is None and not x['c'].startswith('Storage')]); print('no change info',[x['n'] for x in out if not x['s']]); print(len(miss),'only in code',miss)
