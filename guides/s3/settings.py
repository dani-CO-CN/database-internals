"""Collects the settings of S3 into settings.json: the fields of every bucket configuration, and the headers and query parameters of the requests.
Everything comes from the API model in .sources/s3/botocore after tools/fetch_sources.py. The model knows no default values."""
import re,json,os,sys
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from srclib import S,BC,MODEL,DOCS,model,modeldoc
M=model();OPS=M['d']['operations'];SH=M['d']['shapes']
def line(shape,member=None):
    """the line of the model where a shape or one of its members begins"""
    L=M['l'][shape]
    if member:
        for i,l in L:
            if l.startswith(f'"{member}":{{'): return i
    return L[0][0]
def text(doc):
    """the first paragraphs of a description, up to 600 characters"""
    d=''
    for p in modeldoc(doc or ''):
        p=re.sub(r'\s+([.,;)])',r'\1',p)
        if re.match(r'(This functionality is not supported|This parameter applies to general|For more information|Type: |Default: None)',p): continue
        if d and len(d)+len(p)>600: break
        if len(p)>690: p=p[:690].rsplit('. ',1)[0]+'.' if '. ' in p[:690] else p[:690].rsplit(' ',1)[0]+' …'
        d=(d+' '+p).strip()
    return d
def values(shape):
    """which values are possible"""
    s=SH[shape];t=s['type']
    if t=='list':
        m=s['member']['shape']; return 'list' if SH[m]['type'] in('structure','list','map') else 'list of: '+values(m)
    if t=='map': return 'names and values'
    if t=='structure': return 'group of fields' if s['members'] else 'switched on by being there'
    if 'enum' in s: return ', '.join(s['enum'][:12])+(' and more' if len(s['enum'])>12 else '')
    return {'boolean':'true or false','timestamp':'date and time','integer':'whole number','long':'whole number','string':'text','blob':'bytes'}.get(t,t)
AREA=[('Lifecycle','Lifecycle'),('Replication','Replication'),('Notification','Events'),('Encryption','Encryption'),('PublicAccessBlock','Access'),('Policy','Access'),('Ownership','Access'),('Acl','Access'),('Abac','Access'),('ObjectLock','Object Lock'),
 ('Retention','Object Lock'),('LegalHold','Object Lock'),('Versioning','Versioning'),('Logging','Logs'),('Inventory','Inventory and metadata'),('Metadata','Inventory and metadata'),('Analytics','Inventory and metadata'),('Metrics','Inventory and metadata'),
 ('Tiering','Storage classes'),('StorageClass','Storage classes'),('Restore','Storage classes'),('Website','Website'),('Cors','Website'),('Accelerate','Transfer'),('CreateBucket','Create a bucket'),('Tagging','Tags'),('RequestPayment','Billing')]
def area(op): return next(a for k,a in AREA if k in op)
out={}
def add(n,doc,shape,op,c,ln,where):
    if n in out:
        if where=='request' and op not in out[n]['w']: out[n]['w'].append(op)
        return
    out[n]=dict(n=n,d=text(doc),df=values(shape),s=where,w=[op],c=c,f='the API model',l=ln,u=f'https://github.com/boto/botocore/blob/{BC}/{MODEL[9:]}#L{ln}',a=f'{DOCS}AmazonS3/latest/API/API_{op}.html')
def walk(pre,shape,op,c,seen):
    s=SH[shape]
    if s['type']=='list': return walk(pre,s['member']['shape'],op,c,seen)
    if s['type']!='structure' or shape in seen: return
    for m,d in s['members'].items():
        if d.get('deprecated'): continue
        n=pre+'.'+m; add(n,d.get('documentation') or SH[d['shape']].get('documentation'),d['shape'],op,c,line(shape,m),'config'); walk(n,d['shape'],op,c,seen|{shape})
# ---------- what is stored with a bucket or an object ----------
CONF=[o for o in OPS if re.match(r'(PutBucket|PutPublicAccess|PutObjectLock|PutObjectRetention|PutObjectLegalHold|CreateBucket|RestoreObject)',o) and not OPS[o].get('deprecated') and o!='CreateBucketMetadataTableConfiguration']
for o in sorted(CONF):
    i=SH[OPS[o]['input']['shape']];p=i.get('payload')
    if p: walk(p,i['members'][p]['shape'],o,area(o),frozenset())
# ---------- headers and query parameters. The description comes from the first request in this order ----------
FIRST=['PutObject','GetObject','ListObjectsV2','CopyObject','CreateBucket']
rank=lambda o:(FIRST.index(o) if o in FIRST else 9,o)
GROUP=[(r'^x-amz-(copy|metadata-directive|tagging-directive|rename|annotation-directive)|^x-amz-(source|destination)','Request: copy and rename'),(r'checksum|content-md5|sha256|trailer','Request: checksums'),(r'encryption','Request: encryption'),
 (r'object-lock|governance|mfa','Request: Object Lock'),(r'^x-amz-(acl|grant|object-ownership|expected|request-payer|create-session)','Request: access'),(r'^(x-amz-)?if-','Request: conditions'),(r'^(prefix|delimiter|max-|continuation|start-after|.*marker|encoding|fetch-owner|list-type)','Request: listing'),
 (r'^(partnumber|uploadid|range|versionid|x-amz-mp|x-amz-write-offset)','Request: parts and versions'),(r'^(cache|content|expires|response)','Request: HTTP headers')]
for o in sorted(OPS,key=rank):
    if OPS[o].get('deprecated') or o=='WriteGetObjectResponse' or 'input' not in OPS[o]: continue
    sh=OPS[o]['input']['shape']
    for m,d in SH[sh]['members'].items():
        if d.get('location') not in('header','headers','querystring') or d.get('deprecated'): continue
        n=d['locationName']; add(n,d.get('documentation') or SH[d['shape']].get('documentation'),d['shape'],o,next((g for r,g in GROUP if re.search(r,n.lower())),'Request: other'),line(sh,m),'request')
res=list(out.values())
json.dump(res,open(HERE+'/settings.json','w'),ensure_ascii=False,indent=0)
print(len(res),'settings,',sum(1 for o in res if not o['d']),'without a description')
