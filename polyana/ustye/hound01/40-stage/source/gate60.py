"""Run Workshop 01 at 60 Hz. No changes to the common tool or to the GLB."""
from pathlib import Path
import sys
if __name__=="__main__":
    workshop=Path(sys.argv.pop(1)).resolve()
    sys.path.insert(0,str(workshop))
    import engine,run
    original=engine.engine
    def before_preserve(exe,out,tag,args,marker=None):
        if tag=="preserve":
            file=out/"stage"/"HOUND_M.glb.import"
            old=file.read_text(encoding="utf-8")
            if "animation/fps=30\n" not in old or '"optimizer/enabled": false' not in old:
                raise ValueError("Check the Workshop 01 import scheme")
            file.write_text(old.replace("animation/fps=30\n","animation/fps=60\n"),encoding="utf-8")
        return original(exe,out,tag,args,marker)
    engine.engine=before_preserve
    sys.exit(run.main())
