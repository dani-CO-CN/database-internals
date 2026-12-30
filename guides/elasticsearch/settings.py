"""Collects the documented settings from the Elasticsearch reference into settings.json. It reads whole folders, so it needs a full clone of
elastic/elasticsearch and elastic/docs-content at the versions in srclib.py, in .sources/elasticsearch/es and .sources/elasticsearch/docs."""
import re,glob,json,os,sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from srclib import S,cl
R=S+'es/docs/reference/'
out={}
def title(raw):
    m=re.search(r'(?m)^# (.+?)(?:\s*\[[^\]]*\])?\s*$',raw); return cl(m[1],'e') if m else ''
NAME=re.compile(r'^\s*(?:\*\*)?((?:`[a-z][\w.*<>{}\[\]:-]*`(?:\s*(?:,|and|/)\s*)?)+)(?:\*\*)?(.*)$')
for f in sorted(glob.glob(R+'elasticsearch/configuration-reference/*.md')+glob.glob(R+'elasticsearch/index-settings/*.md')):
    raw=open(f).read(); L=raw.split('\n'); T=title(raw); i=0
    while i<len(L):
        L[i]=re.sub(r'^\s*\$\$\$[^$]+\$\$\$\s*','',L[i]); m=NAME.match(L[i]); j=i+1
        while j<len(L) and not L[j].strip() and j<i+2: j+=1
        dl=j<len(L) and re.match(r'^\s*:\s+',L[j]); bullet=False
        if m and dl:
            ind=len(L[j])-len(L[j].lstrip()); body=[re.sub(r'^\s*:\s+','',L[j])]; k=j+1
            while k<len(L):
                l=L[k]
                if l.strip() and (len(l)-len(l.lstrip()))<=ind and not re.match(r'\s*(\*|-|\||:::|\d\.)',l) : break
                if NAME.match(l) and k+1<len(L) and re.match(r'^\s*:\s+',L[k+1]): break
                if l.startswith('#'): break
                body.append(l);k+=1
            names=re.findall(r'`([^`]+)`',m[1]); tail=m[2]
            txt=' '.join(x.strip() for x in body if x.strip() and not x.strip().startswith((':::','```')))
            c=cl(txt,'e')
            sd=re.search(r'\b(Static|Dynamic)\b',tail+' '+c[:120]); kind=sd[1].lower() if sd else ('dynamic' if re.search(r'dynamically updat',raw) and 'index-settings' in f and re.search(r'dynamically updat[^\n]*\n+(?:.*\n){0,60}',raw) else '')
            df=re.search(r'(?:[Dd]efaults? (?:to|is|value is|value of)|[Tt]he default is|[Dd]efault:)\s+(?:the\s+)?(`[^`]+`|[\w%./:-]+(?:\s*(?:ms|s|m|KB|MB|GB|KiB|MiB|%))?)',txt)
            d=None
            if df:
                w=df[1]; b=w.strip('`').rstrip('.,;')
                # a bare word counts as a value only if it looks like one: "defaults to the address" is not a value
                if w.startswith('`') or re.search(r'\d',b) or b in('true','false','null','unlimited','unbounded','none') or re.match(r'[a-z_]+\.[a-z_.]+',b): d=b
            if d is None:
                q=re.search(r'`([^`]+)`\s*(?:-|:)?\s*\(\s*(?:the\s+)?default\s*\)',txt)
                if q: d=q[1]
            if c.endswith(':'):
                add=[];z=k
                while z<len(L) and len(add)<14:
                    l=L[z].strip()
                    if l.startswith('#') or l.startswith('$$$') or (NAME.match(L[z]) and '.' in L[z].split('`')[1]): break
                    if l and not l.startswith((':::','```','<')): add.append(re.sub(r'^:\s+','',l))
                    z+=1
                more=' '.join(add); c+=' '+cl(more,'e')
                if d is None:
                    q=re.search(r'`([^`]+)`\s+\(\s*(?:the\s+)?default\s*\)',more) or re.search(r'Defaults to `([^`]+)`',more)
                    if q: d=q[1]
            c=re.sub(r'^\(?\s*(Static|Dynamic)(?:,[^)]*)?\)?[\s,:]*','',c).strip()
            for n in names:
                if '.' not in n or n.endswith('.') or n.startswith('.') or re.search(r'\.(yml|md|json)$',n): continue
                if n not in out or len(c)>len(out[n]['d']): out[n]=dict(n=n,d=c[:700]+(' …' if len(c)>700 else ''),df=d,s=kind,c=T,f=os.path.relpath(f,S+'es/'),l=i+1)
        i+=1
EXTRA=[ # settings documented elsewhere: name, default, kind, category, file, text to find the line
('index.store.type','hybridfs','static','Store settings','docs:elasticsearch/index-settings/store','File system storage types'),
('node.store.allow_mmap','true','static','Store settings','docs:elasticsearch/index-settings/store','node.store.allow_mmap'),
('index.store.preload','[]','static','Store settings','docs:elasticsearch/index-settings/preloading-data-into-file-system-cache','index.store.preload'),
('index.store.fs.fs_lock','native','static','Store settings','java:server/src/main/java/org/elasticsearch/index/store/FsDirectoryFactory.java','"index.store.fs.fs_lock"'),
('bootstrap.memory_lock','false','static','Node settings','java:server/src/main/java/org/elasticsearch/bootstrap/BootstrapSettings.java','"bootstrap.memory_lock"'),
('node.processors','number of processors','static','Thread pool settings','docs:elasticsearch/configuration-reference/thread-pool-settings','The number of processors is automatically detected'),
('path.data','data','static','Node settings','docs:elasticsearch/configuration-reference/node-settings','path.data'),
('index.unassigned.node_left.delayed_timeout','1m','dynamic','Index-level shard allocation settings','dc:deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/delaying-allocation-when-node-leaves','delayed_timeout` dynamic setting'),
('xpack.searchable.snapshot.shared_cache.size','90%','static','Searchable snapshot settings','dc:deploy-manage/tools/snapshot-and-restore/searchable-snapshots','xpack.searchable.snapshot.shared_cache.size'),
('xpack.searchable.snapshot.shared_cache.size.max_headroom','100GB','static','Searchable snapshot settings','dc:deploy-manage/tools/snapshot-and-restore/searchable-snapshots','shared_cache.size.max_headroom'),
('monitor.fs.health.enabled','true','dynamic','Discovery and cluster formation settings','java:server/src/main/java/org/elasticsearch/monitor/fs/FsHealthService.java','"monitor.fs.health.enabled"'),
('monitor.fs.health.refresh_interval','120s','static','Discovery and cluster formation settings','java:server/src/main/java/org/elasticsearch/monitor/fs/FsHealthService.java','"monitor.fs.health.refresh_interval"'),
('index.mapping.exclude_source_vectors','true','','Mapping settings','docs:elasticsearch/mapping-reference/dense-vector','are **not stored in `_source`** on disk'),
('search.default_search_timeout','-1','dynamic','Search settings','dc:solutions/search/the-search-api','You can set a fallback cluster-wide default timeout'),
('cluster.routing.use_adaptive_replica_selection','true','dynamic','Search settings','docs:elasticsearch/rest-apis/search-shard-routing','Adaptive replica selection is design'),
('node.roles','all roles','static','Node settings','docs:elasticsearch/configuration-reference/node-settings','node.roles'),
]
import srclib
for n,df,k,c,f,t in EXTRA:
    kind,p=f.split(':'); fp={'docs':S+'es/docs/reference/'+p+'.md','java':S+'es/'+p,'dc':S+'docs/'+p+'.md'}[kind]
    L=open(fp).read().split('\n'); i=next(i for i,l in enumerate(L) if t in l)
    a={'docs':'e:'+p,'java':'j:'+p[:-5],'dc':'d:'+p}[kind]
    d='' if kind=='java' else ' '.join(x for l,x in srclib.sents(a) if i+1<=l<=i+4 and not x.startswith('$') and x.strip(': `')!=n)[:600]
    r=dict(n=n,d=d,df=df,s=k,c=c,f=('docs-content/' if kind=='dc' else '')+(p+'.md' if kind=='dc' else os.path.relpath(fp,S+'es/')),l=i+1)
    if n not in out or not out[n]['d']: out[n]=r
CODE={'index.max_refresh_listeners':('1000','server/src/main/java/org/elasticsearch/index/IndexSettings.java','"index.max_refresh_listeners",\n        1000,'),
'index.shard.check_on_startup':('false','server/src/main/java/org/elasticsearch/index/IndexSettings.java','"index.shard.check_on_startup", "false"'),
'cluster.max_shards_per_node':('1000','server/src/main/java/org/elasticsearch/indices/ShardLimitValidator.java','"cluster.max_shards_per_node",\n        1000,'),
'index.translog.durability':('request','server/src/main/java/org/elasticsearch/index/IndexSettings.java','"index.translog.durability",\n        Translog.Durability.REQUEST,')}
for n,(v,f,w) in CODE.items():
    assert w in open(S+'es/'+f).read(),n
    out[n]['df']=v
DOC={'index.codec':('LZ4 compression','index-settings/index-modules.md','The `default` value compresses stored data with LZ4 compression'),
'index.merge.scheduler.max_thread_count':('half the processors, at least 1','index-settings/merge.md','Defaults to half the number of processors')}
for n,(v,f,w) in DOC.items():
    assert w in open(R+'elasticsearch/'+f).read(),(n,w)
    out[n]['df']=v
out['transport.compress']['df']='indexing_data'
assert 'compression and decompression. This option is the default.' in re.sub(r'\s+',' ',open(R+'elasticsearch/configuration-reference/networking-settings.md').read())
out['path.data']['df']='$ES_HOME/data'
for x in out.values():
    x['d']=re.sub(r'\s*:?applies_to:.*?(?=[A-Z])|\$\$\$.*?\$\$\$',' ',x['d'])
    if x['d'].strip().endswith(':'):
        q=re.split(r'(?<=[.!?])\s+',x['d'].strip()); x['d']=' '.join(q[:-1]) if len(q)>1 else q[0][:-1]+'.'
o=sorted(out.values(),key=lambda x:(x['c'],x['n']))
json.dump(o,open(HERE+'/settings.json','w'),ensure_ascii=False,indent=0)
from collections import Counter
print(len(o),Counter(x['c'] for x in o).most_common(60)); print(sum(not x['s'] for x in o),'no kind',sum(x['df'] is None for x in o),'no default')
