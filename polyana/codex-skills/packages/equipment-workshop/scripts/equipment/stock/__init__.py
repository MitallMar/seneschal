"""Common equipment stock. No modification of a donor, DI or the user's scenes."""
from pathlib import Path
import os,json,sys,hashlib,subprocess,re,shutil,base64,zlib,struct
from ..common import read,save,require,fresh,sha,numeric,keys,SCULTA,BLENDER
from ..catalog import project
from ..glb import Glb,YUP
from ..rig import parts as raw_parts
import numpy as np
HOME=Path(__file__).resolve().parent
REPO=project()
USTYE=REPO/'polyana/ustye'
ART=Path('C:/Polyana/Dolya/art')
SITE=ART.parent/'Library'/'gear'
WORK=Path(os.environ.get('EQUIPMENT_STOCK_WORK','C:/Polyana/_work/Ustye/CommonGear'))
HIDDEN=getattr(subprocess,'CREATE_NO_WINDOW',0)
LEVELS=('detail','lod')
AXES='mm · X right, -Y front, Z up / GLB m, +Y up, +Z front'
def compact(obj):
    return json.dumps(obj,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':'))
def digest(obj):
    return hashlib.sha256(compact(obj).encode('utf8')).hexdigest()
def js(dest,var,data):
    with dest.open('x',encoding='utf8',newline='\n') as f:f.write('window.'+var+'='+compact(data)+';\n')
def payload(path,var):
    s=path.read_text('utf8')
    prefix='window.'+var+'='
    require(s.startswith(prefix) and s.endswith(';\n'),'wrong payload')
    return json.loads(s[len(prefix):-2])

def pack(v,f):
    """Geometry shares an origin at its bounding-box centre. Translation belongs to the instance."""
    v=np.asarray(v,float); f=np.asarray(f,dtype=int).reshape(-1,3)
    require(v.ndim==2 and v.shape[1]==3 and len(f) and np.isfinite(v).all() and f.min()>=0 and f.max()<len(v),'unusable mesh')
    used,idx=np.unique(f,return_inverse=True)
    v=v[used]
    lo,hi=v.min(0),v.max(0)
    center=(lo+hi)*.5
    # Loss bounded to a micron per axis. Vertex order, topology and handedness are kept.
    rel=np.rint((v-center)*1000)
    require(abs(rel).max()<2**31,'mesh out of range')
    data=struct.pack('<II',len(v),len(f))+rel.astype('<i4').tobytes()+idx.astype('<u4').tobytes()
    return data,center.round(6).tolist(),(hi-lo).round(4).tolist()

def unpack(binary):
    nv,nf=struct.unpack_from('<II',binary)
    require(len(binary)==8+12*(nv+nf) and nv>0 and nf>0,'geometry length')
    v=np.frombuffer(binary,dtype='<i4',offset=8,count=nv*3).reshape(-1,3)/1000.
    f=np.frombuffer(binary,dtype='<u4',offset=8+nv*12,count=nf*3).reshape(-1,3)
    require(f.max()<nv,'index out of range')
    return v,f
def enc(data):
    return base64.b64encode(zlib.compress(data,6)).decode('ascii')
def dec(text):
    return zlib.decompress(base64.b64decode(text,validate=True))
def parse_piece(data,row,local=False):
    v,f=unpack(dec(data[row['geo']]))
    if 'basis' in row:v=v@np.array(row['basis']).T
    return (v if local else v+np.array(row['at'])),f
def blender(script,args,log):
    with log.open('xb') as f:
        p=subprocess.run([BLENDER,'-b','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','1',
                         '--python',HOME/script,'--',*args],stdout=f,stderr=subprocess.STDOUT,
                         timeout=520,creationflags=HIDDEN)
    s=log.read_text('utf8',errors='replace')
    require(p.returncode==0 and 'GEAR_OK' in s and 'Traceback' not in s,s[-680:])
