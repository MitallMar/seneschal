"""Copy only the required Hound01 inputs to an isolated work directory."""
import sys,hashlib,shutil,json
from pathlib import Path
src,art,work=(Path(x).resolve() for x in sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
dest=work/'motion'
dest.mkdir(exist_ok=True,parents=True)
donor=work/'donor'
donor.mkdir(exist_ok=True,parents=True)
index={}
for file in ['30-surface/v05/M.blend','20-motion/donor/samples.json','20-motion/v08/M/motion.json','30-surface/v05/Hound-M-2k-v08.glb',
             *['30-surface/v05/maps/2k/'+k+'.png' for k in ('albedo','normal','orm')]]:
 origin=art/file
 out=donor/(Path(file).name if not file.endswith('.png') else '2k/'+Path(file).name)
 out.parent.mkdir(exist_ok=True)
 if not out.exists():shutil.copyfile(origin,out)
 assert sha(out)==sha(origin)
 index[file]=sha(out)
assert index['30-surface/v05/M.blend']=='2c891d9c0b410e6eaa2a789a2089600058f5c16e9aea3b376ad99dbb8d359782'
assert index['30-surface/v05/Hound-M-2k-v08.glb']=='54a6cc12bf6229f5aa028766a46c6e588b9cf2f27d60e74ebe4736f6615fc9c2'
for name in ['anatomy.py','clips.py','transitions.py','gaits.py','export.py','rest.json']:
 p=src/'20-motion/source'/name
 data=p.read_text(encoding="utf-8-sig")
 index[name]=hashlib.sha256(data.encode('utf-8')).hexdigest()
 if name=='export.py':
  # Make the original functions importable without touching the common version.
  assert data.rstrip().endswith('\nmake()')
  data=data.rstrip()[:-6]
  name='donor_export.py'
 if name=='anatomy.py':
  # Bend the torso around the inside shoulder on the two new clips.
  assert data.count("        span('Pelvis',hip,mid,")==1
  data=data.replace("        span('Pelvis',hip,mid,","        mid.x+=getattr(self,'arc',0)*.087\n        ribs.x+=getattr(self,'arc',0)*.064\n        span('Pelvis',hip,mid,")
  # Compute the current leg vector before either branch uses it.
  data=data.replace('            if f:\n                # The last third','            line=toe-u\n            if f:\n                # The last third')
 (dest/name).write_text(data,encoding='utf-8')
(work/'inputs.json').write_text(json.dumps(index,indent=2),encoding='utf-8')
print('Source cage, 2K atlas, donor tracks and rig functions verified.')
