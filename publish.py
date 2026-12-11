#!/usr/bin/env python3
"""NewLuxo Tizen 5.5 signed release feed. Only published matching packages enter the preview channel."""
import argparse, base64, datetime as dt, hashlib, json, os, pathlib, re, subprocess, tempfile, urllib.request, zipfile, xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parent
REPO='zardan77-sketch/NewLuxo-downloads'
WEB='https://github.com/'+REPO
API='https://api.github.com/repos/'+REPO+'/releases?per_page=100'
ID='org.networkai.autonomous'
RID='io.github.zardan77.newluxo'
FILE='NewLuxo-tizen55.tpk'
PAT=re.compile(r'^NewLuxo-(\d+\.\d+\.\d+)(?:-[a-zA-Z0-9.-]+)?-tizen55\.tpk$')
LIMIT=64*1024*1024
def openssl(*args,data=None):
    return subprocess.run(['openssl',*map(str,args)],input=data,stdout=subprocess.PIPE,check=True).stdout
def ver(v):
    assert re.fullmatch(r'\d+\.\d+\.\d+',v)
    return tuple(map(int,v.split('.')))
def old_manifest(pub):
    file=ROOT/'repository.json.signed'
    if not file.exists():return None
    sig,body=file.read_bytes().split(b'\n',1)
    with tempfile.TemporaryDirectory() as d:
        s=pathlib.Path(d)/'sig';s.write_bytes(base64.b64decode(sig,validate=True))
        k=pathlib.Path(d)/'pub';k.write_bytes(pub)
        openssl('dgst','-sha256','-verify',k,'-signature',s,data=body)
    old=json.loads(body)
    assert old['repository']['id']==RID
    return old
def read_releases():
    req=urllib.request.Request(API,headers={'Accept':'application/vnd.github+json','User-Agent':'NewLuxo-publisher'})
    if os.environ.get('GH_TOKEN'):req.add_header('Authorization','Bearer '+os.environ['GH_TOKEN'])
    with urllib.request.urlopen(req,timeout=30) as r: return json.load(r)
def inspect(path):
    assert path.stat().st_size<=LIMIT
    with zipfile.ZipFile(path) as z:
        assert sum(i.file_size for i in z.infolist())<=256*1024*1024
        assert z.testzip() is None
        m=ET.fromstring(z.read('tizen-manifest.xml'))
        assert m.attrib['package']==ID and m.attrib['api-version']=='5.5'
        assert m.find('{*}ui-application').attrib['appid']==ID
        v=m.attrib['version'];ver(v)
        assert PAT.fullmatch(path.name).group(1)==v
        return v
def download(url,p,size,digest):
    assert url.startswith(WEB+'/releases/download/') and 0<size<=LIMIT
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'NewLuxo-publisher'}),timeout=90) as r, p.open('wb') as f:
        n=0
        while True:
            b=r.read(65536)
            if not b:break
            n+=len(b);assert n<=size
            f.write(b)
    assert n==size
    if digest: assert digest=='sha256:'+hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    a=argparse.ArgumentParser()
    a.add_argument('--key',required=True,type=pathlib.Path)
    a.add_argument('--local-package',type=pathlib.Path)
    a.add_argument('--tag')
    x=a.parse_args()
    assert ROOT not in x.key.resolve().parents
    public=openssl('pkey','-in',x.key,'-pubout')
    if (ROOT/'repository.pem').exists():assert (ROOT/'repository.pem').read_bytes()==public,'Signing key changed'
    old=old_manifest(public)
    prior=old['providers'][0]['releases'][0]['assets'][0] if old else None
    with tempfile.TemporaryDirectory() as tmp:
        if x.local_package:
            assert x.tag and re.fullmatch(r'v[0-9a-zA-Z.-]+-tizen55',x.tag)
            p=x.local_package;tag=x.tag
            url=WEB+'/releases/download/'+tag+'/'+p.name
        else:
            candidates=[]
            for rel in read_releases():
                if rel.get('draft'):continue
                for asset in rel.get('assets',[]):
                    m=PAT.fullmatch(asset['name'])
                    if m and asset.get('state')=='uploaded':
                        candidates.append((ver(m.group(1)),rel,asset))
            assert candidates,'No compatible published TPK'
            _,rel,asset=max(candidates,key=lambda x:(x[0],x[1]['published_at']))
            tag=rel['tag_name'];url=asset['browser_download_url']
            assert url==WEB+'/releases/download/'+tag+'/'+asset['name']
            p=pathlib.Path(tmp)/asset['name']
            download(url,p,asset['size'],asset.get('digest'))
        v=inspect(p)
        digest='sha256:'+hashlib.sha256(p.read_bytes()).hexdigest()
        if prior:
            assert ver(v)>=ver(prior['package_version']),'Refusing downgrade'
            if v==prior['package_version']:assert digest==prior['digest'],'Refusing changed bytes under same version'
        now=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
        if old:assert now>=old['generatedAt']
        asset={'name':FILE,'browser_download_url':url,'size':p.stat().st_size,'digest':digest,'package_version':v,'app_id':ID,'package_id':ID,'required_version':'5.5'}
        manifest={'schemaVersion':1,'repository':{'id':RID,'name':'NewLuxo Preview','maintainer':'NewLuxo','homepage':WEB,'description':'Opt-in Tizen 5.5 preview releases'},'generatedAt':now,'providers':[{'id':'newluxo-tizen55','category':'media','url':WEB,'displayName':'NewLuxo','take':1,'ok':True,'latestTag':tag,'releases':[{'tag_name':tag,'name':'NewLuxo '+v,'published_at':now,'assets':[asset]}]}]}
        data=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
        sig=openssl('dgst','-sha256','-sign',x.key,data=data)
        for name,value in [('repository.pem',public),('repository.json',data),('repository.json.signed',base64.b64encode(sig)+b'\n'+data)]:
            q=ROOT/name;temp=q.with_suffix(q.suffix+'.tmp');temp.write_bytes(value);os.replace(temp,q)
        print('Published catalog candidate',v,digest)
if __name__=='__main__':main()
