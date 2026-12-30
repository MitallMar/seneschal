"""Make Solid preview open on the pigment map. Prove a reopened export still agrees."""
import sys,json,hashlib,struct
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from out import *
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def master(where,folder):
    out=where/folder
    out.mkdir(exist_ok=False)
    s=bpy.context.scene
    orig=Path(bpy.data.filepath)
    rig=bpy.data.objects['Spitter']
    low=rig['Lite']
    tree=bpy.data.objects['Body'].data.materials[0].node_tree
    tex=next(n for n in tree.nodes if n.type=='TEX_IMAGE' and n.image.name=='M6_Hide')
    for node in tree.nodes:node.select=False
    tex.select=True;tree.nodes.active=tex
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.light='STUDIO'
            sp.shading.color_type='TEXTURE'
            sp.shading.show_specular_highlight=False
            sp.shading.show_cavity=True
            sp.shading.cavity_type='WORLD'
            sp.shading.cavity_ridge_factor=.55
            sp.shading.cavity_valley_factor=1.3
    target=out/'Spitter.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Spitter']
    assert bpy.data.objects['Body'].data.materials[0].node_tree.nodes.active.image.name=='M6_Hide'
    if low:
        for obj in bpy.context.scene.objects:obj.select_set(obj.type=='MESH' and obj.data.shape_keys is None)
        bpy.context.view_layer.objects.active=bpy.data.objects['Body']
        bpy.ops.object.join()
    export(out,rig,True)
    result={'before':digest(orig),'after':digest(target),'reference_glb':digest(orig.with_suffix('.glb')),'exported_glb':digest(target.with_suffix('.glb'))}
    print('EXPORTED',result)
    (out/'source.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':master(Path(sys.argv[-2]),sys.argv[-1])
