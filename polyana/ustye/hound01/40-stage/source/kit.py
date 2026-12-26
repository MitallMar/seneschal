"""Make a local Godot 4.8 example from the tested import and the packed model."""
import hashlib,sys,zipfile
from pathlib import Path
src=Path(sys.argv[1])
output=Path(sys.argv[2])
files=["project.godot","lab.gd","lab.tscn","hound.gd","contact.gdshader","Hound/motion.json","Hound/M.glb","Hound/M.glb.import"]
for stem in ["albedo","normal","orm"]:
    for suffix in [".png",".png.import"]:files.append("Hound/M_Hound_"+stem+suffix)
assert hashlib.sha256((src/"Hound/M.glb").read_bytes()).hexdigest()=="54a6cc12bf6229f5aa028766a46c6e588b9cf2f27d60e74ebe4736f6615fc9c2"
with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for name in files:z.write(src/name,name)
    z.write(Path(__file__).with_name("KIT.md"),"README.md")
with zipfile.ZipFile(output) as z:
    assert z.testzip() is None
    assert len(z.infolist())==len(files)+1
    for name in files:assert z.read(name)==(src/name).read_bytes()
print(output.name,len(files)+1,"entries")
