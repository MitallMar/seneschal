import re, math

assert (
    ed.get_game_world().get_path_name()
    == "/Game/Polyana/Maps/UEDPIE_0_L_TerrainTest.L_TerrainTest"
)
items = []
for act in u.GameplayStatics.get_all_actors_of_class(ed.get_game_world(), u.Actor):
    for c in act.get_components_by_class(u.InstancedSkinnedMeshComponent):
        if not c.get_instance_count() or not c.get_transform_provider():
            continue
        mesh = c.get_editor_property("skinned_asset")
        loc = c.get_world_transform()
        pts = []
        for row in c.get_editor_property("instance_data"):
            x, y, z = map(
                float,
                re.search(
                    r"Translation=\(X=(.*?),Y=(.*?),Z=(.*?)\)", row.export_text()
                ).groups(),
            )
            p = u.MathLibrary.transform_location(loc, u.Vector(x, y, z))
            pts.append(round(math.hypot(p.x, p.y) * 0.01, 2))
        items.append((act.get_actor_label(), mesh.get_name(), pts))
(work / "radii.json").write_text(json.dumps(items))
str(len(items))
