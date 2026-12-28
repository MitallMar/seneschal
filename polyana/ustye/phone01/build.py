from pathlib import Path
import json,struct,hashlib
root=Path('C:/Polyana/Dolya')
def sources():
 for i in [1,3,2,4,5,6,7,8,12,14,17,20,21,22,28,24]:
  c=json.loads(Path(f'../library/catalog/DI-{i:04}.json').read_text('utf8'))
  f=next(f for v in c['versions'] if v['rev']==c['current'] for f in v['files'] if f['slot']=='glb')
  p=root/'art'/f['path']
  assert hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
  if i<=3:p=next((root/'research/Roll01'/['','Spring','Matron','Flanker'][i]).glob('*.glb'))
  b=p.read_bytes()
  size=struct.unpack_from('<I',b,12)[0]
  j=json.loads(b[20:20+size])
  yield i,c,j,b[28+size:]

import subprocess,gzip,base64,os
out=root/'art/Phone01'
out.mkdir(exist_ok=True)
cache=Path('../../../outputs/phone28')
def u(n):return struct.pack('<I',n)
def pad(b,ch=b'\0'):return b+ch*(-len(b)%4)
def pack(j,b):
 data=bytearray()
 images={a['bufferView']:a for a in j.get('images',[])}
 for k,v in enumerate(j['bufferViews']):
  offset=v.get('byteOffset',0)
  buf=b[offset:offset+v['byteLength']]
  if k in images:
   a=images[k]
   buf=subprocess.run(['node','-e',"""require('sharp')(require('fs').readFileSync(0)).resize({width:768,withoutEnlargement:true}).jpeg({quality:87,chromaSubsampling:'4:4:4'}).toBuffer().then(b=>process.stdout.write(b))"""],input=buf,stdout=subprocess.PIPE,check=True).stdout
   a['mimeType']='image/jpeg'
  v.update(byteOffset=len(data),byteLength=len(buf))
  data.extend(pad(buf))
 j['buffers']=[dict(byteLength=len(data))]
 meta=pad(json.dumps(j,separators=(',',':')).encode(),b' ')
 glb=b'glTF'+u(2)+u(28+len(meta)+len(data))+u(len(meta))+b'JSON'+meta+u(len(data))+b'BIN\0'+data
 return base64.b64encode(gzip.compress(glb,compresslevel=5,mtime=0)).decode()
cards=[]
for i,c,j,b in sources():
 key=hashlib.sha256(b+json.dumps(j).encode()).hexdigest()
 tmp=cache/(key+'.b64')
 if not tmp.exists():tmp.write_text(pack(j,b),'ascii')
 cards.append([i,c['title'],c['family'],tmp.read_text('ascii')])
 print(i,len(cards[-1][-1]),flush=True)
js=subprocess.check_output(['node','-e',"""process.stdout.write(require('esbuild').buildSync({entryPoints:['app.js'],nodePaths:[process.env.NODE_PATH],bundle:true,minify:true,write:false,target:'es2020'}).outputFiles[0].contents)"""]).decode()
licenses='\n'.join((Path(os.environ['NODE_PATH'])/m/'LICENSE').read_text('utf8') for m in ['three','fflate'])
html=Path('index.html').read_text('utf8').replace('/*bundle*/',js.replace('</script','<\\/script')).replace('/*assets*/',json.dumps(cards,ensure_ascii=False)).replace('LICENSES',licenses)
(out/'Ustye.html').write_text(html,'utf8')
