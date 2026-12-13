"""Только чтение в уже идущем Play Великого Леса. Существующую выгрузку не заменяет."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "unreal-scripts"))
import forest59_mcp as forest

if __name__ == "__main__":
    instance, call = forest.connect()
    assert int(instance["processId"]) == int(sys.argv[1])
    script = """import unreal as ue
ed=ue.get_editor_subsystem(ue.UnrealEditorSubsystem)
w=ed.get_game_world()
assert w.get_path_name()=='/Game/Polyana/Maps/UEDPIE_0_L_TerrainTest.L_TerrainTest'
cs=[c for a in ue.GameplayStatics.get_all_actors_of_class(w,ue.Actor) for c in a.get_components_by_class(ue.InstancedStaticMeshComponent) if c.static_mesh and c.static_mesh.get_name().startswith('SM_tefocd1r_Var') and c.cast_shadow]
c=cs[0]
import json
def vec(v):return [v.x,v.y,v.z]
def row(t):return vec(t.translation)+vec(t.rotation)+[t.rotation.w]+vec(t.scale3d)
def light(a):
 l=a.light_component
 return [a.get_actor_label(),vec(a.get_actor_location()),str(a.get_actor_rotation()),l.intensity,str(l.light_color),l.cast_shadows,str(getattr(l,'attenuation_radius',None)),str(getattr(l,'source_angle',None))]
lights=[light(a) for a in ue.GameplayStatics.get_all_actors_of_class(w,ue.Light)]
data=dict(lights=lights,groups=[dict(mesh=o.static_mesh.get_path_name(),seed=o.instancing_random_seed,cull=[o.instance_start_cull_distance,o.instance_end_cull_distance],wpo=o.get_editor_property('world_position_offset_disable_distance'),loc=vec(o.get_world_location()),materials=[mat.get_name() for mat in o.get_materials()],rows=[row(o.get_instance_transform(j,world_space=True)) for j in range(o.get_instance_count())]) for o in cs])
with open('C:/Polyana/_work/Grass59_1312/forest.json','x') as out:json.dump(data,out)
dict(lights=lights,n=len(cs))"""
    print(
        call(
            "call_tool",
            toolset_name=forest.TOOLS,
            tool_name="execute_python",
            arguments=dict(script=dict(content=script, language="Python")),
        )
    )
