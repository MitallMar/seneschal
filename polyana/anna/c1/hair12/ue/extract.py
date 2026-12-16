exec(open('../12/scene.py',encoding='utf8').read())
assert Path(bpy.data.filepath)==wd/'base/Anna_F6_12D.blend'
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()=='f0e9bb41f2567f06b31f8af79046c00732f1c530ec58bef4d6598cac06696fae'
assert not (wd/'data.bin').exists()
s=sc
def get(ob):return read(ob)[0]
from pathlib import Path
C=Path('../../Anna_C1/cache')
pose=np.load(C/'pose.npz')
src=np.load(C/'f6/key.npz')
print('units',s.unit_settings.system,s.unit_settings.scale_length,s.frame_current)
print('f6',abs(V-src['F']).max(),np.array_equal(T,src['tri']))
assert abs(V-src['F']).max()<0.001 and np.array_equal(T,src['tri'])
def ue(x): return ((x-pose['t'])@pose['R']/pose['scale'])*[.1,-.1,.1]
names=['Chestnut','Pearl','Honey','Gold','Violet']
N=0
with open('data.bin','wb') as out:
 for k,name in enumerate(names):
  buf=[]
  for ob in hair:
   if next((v for v in names if ob.name.endswith(v)),names[0])!=name:continue
   x=ue(get(ob)*1000)
   r=np.empty(x.shape[:2],'f')
   ob.data.attributes['radius'].data.foreach_get('value',r.ravel())
   print(ob.name,len(x),ob.active_material.name,r.min(),r.max(),len(ob.modifiers))
   buf.append(np.dstack((x,r*200/pose['scale'])).astype('f'))
  d=np.concatenate(buf)
  print(name,len(d),d[:,:,:3].min((0,1)),d[:,:,:3].max((0,1)))
  np.array([len(d)],np.int32).tofile(out)
  d.tofile(out)
  assert len(d)==[72032,4094,600,3384,2900][k]
  N+=len(d)
assert N==83010
