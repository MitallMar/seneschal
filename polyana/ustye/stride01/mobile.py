"""One-file WebGL viewer. Recompress material swatches only. Keep complete motion buffers."""
from plans import *
import base64,gzip,os
from subprocess import check_output

def compact(file):
    g,b=decode(file)
    raw=bytearray()
    textures={d['bufferView']:d for d in g['images']}
    for j,d in enumerate(g['bufferViews']):
        k=d.get('byteOffset',0)
        q=b[k:k+d['byteLength']]
        if j in textures:
            code="""require('sharp')(require('fs').readFileSync(0)).resize({width:1024,withoutEnlargement:true})
.jpeg({quality:91,chromaSubsampling:'4:4:4'}).toBuffer().then(b=>process.stdout.write(b))"""
            q=check_output(['node','-e',code],input=q)
            textures[j]['mimeType']='image/jpeg'
        d.update(byteOffset=len(raw),byteLength=len(q))
        raw.extend(q)
        raw.extend(bytes(-len(raw)%4))
    g['buffers'][0]['byteLength']=len(raw)
    head=json.dumps(g,separators=(',',':'),ensure_ascii=False).encode()
    head+=b' '*(-len(head)%4)
    dst=struct.pack('<4sIII4s',b'glTF',2,28+len(head)+len(raw),len(head),b'JSON')+head+struct.pack('<I4s',len(raw),b'BIN\0')+raw
    return base64.b64encode(gzip.compress(dst,compresslevel=5,mtime=0)).decode()

def generate(work,release):
    items=[]
    for key in KEYS:
        r=Rig(work,key)
        root=release/key
        data=read(root/'program.json')
        data['feet']={k:x['local'] for k,x in r.feet.items()}
        data['focus']={}
        for side in 'LR':
            j=r.arms[side][2]
            v=np.vstack([r.verts[j],r.verts[j+1]])
            data['focus'][side]=transform(np.linalg.inv(r.bind[j]),.5*(v.min(0)+v.max(0))).tolist()
        data['bytes']=compact(root/(key+'.glb'))
        items.append(data)
    node=Path(os.environ['NODE_PATH'])
    script="""process.stdout.write(require('esbuild').buildSync({entryPoints:[process.argv[1]],nodePaths:[process.env.NODE_PATH],bundle:true,minify:true,write:false,target:'es2020'}).outputFiles[0].contents)"""
    bundle=check_output(['node','-e',script,str(ROOT/'mobile.js')]).decode()
    notices='\n'.join((node/name/'LICENSE').read_text(encoding='utf8') for name in ('three','fflate'))
    template=(ROOT/'mobile.html').read_text(encoding='utf-8-sig')
    body=template.replace('/*assets*/',json.dumps(items,ensure_ascii=False,separators=(',',':')))
    page=body.replace('/*bundle*/',bundle.replace('</script','<\\/script')).replace('LICENSES',notices)
    outfile=release/'Косоходы.html'
    outfile.write_text(page,encoding='utf8')
    print(outfile.stat().st_size,digest(outfile))

if __name__=='__main__':generate(*map(Path,sys.argv[1:3]))
