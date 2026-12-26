"""Apply settings on a disposable Godot 4.8 study after the first --import pass."""
from pathlib import Path
import sys, re, time

def change(folder):
    if not (folder / "project.godot").is_file() or "Сухая развилка" not in (folder / "project.godot").read_text(encoding="utf-8-sig"):
        raise ValueError("Wrong project")
    updates = []
    for path in folder.rglob("*.import"):
        if ".godot" in path.parts:
            continue
        src = path.read_text(encoding="utf-8-sig")
        dst = src
        if path.name.endswith((".png.import", ".jpg.import")):
            normal = "_nor_gl_" in path.name or path.name.endswith("normal.png.import")
            rgba = path.name.endswith("albedo.png.import")
            values = {"compress/mode":2, "compress/high_quality":"true" if rgba else "false",
                      "compress/normal_map":1 if normal else 2, "mipmaps/generate":"true",
                      "process/normal_map_invert_y":"false","detect_3d/compress_to":0}
        elif path.name.endswith(".glb.import") and path.parent.name == "Hound":
            values = {"nodes/use_name_suffixes":"false","nodes/use_node_type_suffixes":"false",
                      "meshes/generate_lods":"false","meshes/force_disable_compression":"true",
                      "animation/fps":60,"animation/remove_immutable_tracks":"false",
                      "animation/import_rest_as_RESET":"false"}
            if '"optimizer/enabled": false' not in dst:
                if "_subresources={}" not in dst: raise ValueError("Unexpected node options "+str(path))
                dst = dst.replace("_subresources={}",'''_subresources={
"nodes": {
"PATH:AnimationPlayer": {
"optimizer/enabled": false
}
}
}''')
        else:
            continue
        for key, value in values.items():
            dst, n = re.subn(r"^"+re.escape(key)+r"=.*$",key+"="+str(value),dst,flags=re.M)
            if n != 1: raise ValueError(str(path)+" missing "+key)
        if dst != src:
            updates.append((path, dst))
    if updates:
        # Wait across the filesystem's whole-second boundary before changing import files.
        time.sleep(1.05)
    for path, data in updates:
        path.write_text(data,encoding="utf-8",newline="\n")
    print("changed",len(updates))

if __name__=="__main__":
    change(Path(sys.argv[1]))
