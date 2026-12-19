"""Material read-back, single-variable renders and round trip of a new probe project."""
from pathlib import Path
import argparse
import hashlib
import shutil
import subprocess
from probe import PROJECT, free_ports


def run(opt):
    work = opt.out.resolve()
    game = work/"game"
    base = opt.repo/"dolya-3d"
    gate = game/"gate.glb"
    sidecar = game/"gate.glb.import"
    if (game/"project.godot").read_text(encoding="utf-8") != PROJECT or not (work/"observed.json").is_file():
        raise ValueError("Expected the disconnected copy created by probe.py")
    if gate.read_bytes() != (base/"gate.glb").read_bytes() or game.is_symlink() or gate.is_symlink():
        raise ValueError("Unexpected GLB")
    evidence = work/"evidence"
    evidence.mkdir()
    shutil.copyfile(Path(__file__).with_name("material.gd"), game/"material.gd")
    original_sidecar = sidecar.read_bytes()
    options = original_sidecar.decode("utf-8")
    if options.count("res://slate.tres") < 1:
        raise ValueError("Expected Slate in the original import settings")
    actual_import = options.replace("res://slate.tres","res://calibrated.tres")
    spec = {p:p.read_bytes() for p in game.glob("*.jpg.import")}
    if len(spec)!=4:
        raise ValueError("Expected four imported textures")

    def gd(label,*args,contains=None):
        with (work/(label+".log")).open("wb") as stream:
            subprocess.run([str(opt.godot),"--audio-driver","Dummy","--path",str(game),*args],
                           stdout=stream,stderr=subprocess.STDOUT,check=True,timeout=60)
        log = (work/(label+".log")).read_text(encoding="utf-8",errors="replace")
        if "ERROR:" in log or (contains and contains not in log):
            raise RuntimeError(label+": "+log[-1300:])
        print(label, "ok", flush=True)

    def reimport(label):
        _,debug,dap,lsp=free_ports()
        gd(label,"--headless","--debug-server",f"tcp://127.0.0.1:{debug}","--dap-port",str(dap),
           "--lsp-port",str(lsp),"--import")

    def check(mode,mesh):
        gd("check-"+mode,"--headless","--quit-after","12","--script","res://material.gd","--",str(evidence),mode,
           contains="CHECK_OK "+mode)
        log=(work/("check-"+mode+".log")).read_text(encoding="utf-8")
        if f'"name":"{mesh}"' not in log:
            raise RuntimeError(log)

    def render(mode):
        gd("render-"+mode,"--windowed","--resolution","800x600","--max-fps","45","--quit-after","240",
           "--script","res://material.gd","--",str(evidence),mode,contains="PROBE_OK")

    check("initial","Gate")
    render("initial")
    calibrated=game/"calibrated.tres"
    digest=lambda: hashlib.sha256(calibrated.read_bytes()).hexdigest()
    wanted=digest()
    try:
        sidecar.write_text(actual_import,encoding="utf-8")
        reimport("bind")
        check("raw","Gate")
        render("raw")
        for file in spec:
            flags=file.read_text(encoding="utf-8")
            if "mipmaps/generate=false" not in flags:
                raise RuntimeError(f"Different starting state: {file.name}")
            file.write_text(flags.replace("mipmaps/generate=false","mipmaps/generate=true"),encoding="utf-8")
        reimport("mipmaps")
        check("mips","Gate")
        render("mips")
        for source,label,mesh in [("terraces","swap","Terraces"),("gate","back","Gate")]:
            shutil.copyfile(base/(source+".glb"),gate)
            reimport("import-"+label)
            check(label,mesh)
            if digest()!=wanted:
                raise RuntimeError("External material changed")
    finally:
        if gate.read_bytes()!=(base/"gate.glb").read_bytes():
            shutil.copyfile(base/"gate.glb",gate)
        sidecar.write_bytes(original_sidecar)
        for file,data in spec.items():
            file.write_bytes(data)
        reimport("restore")
        check("original","Gate")
    print("Round trip OK. External material unchanged. Original slot restored.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for arg in ("repo","out","godot"):
        parser.add_argument("--"+arg,required=True,type=lambda s:Path(s).resolve())
    run(parser.parse_args())
