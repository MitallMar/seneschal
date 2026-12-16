task = u.AssetExportTask()
task.object = face.get_skinned_asset()
task.filename = str(w / "Traits.fbx")
task.automated = True
task.prompt = False
task.options = u.FbxExportOption()
task.options.set_editor_property("level_of_detail", False)
task.options.set_editor_property("export_morph_targets", True)
print(u.Exporter.run_asset_export_task(task))
for n in ["WalkStable", "MF_Unarmed_Walk_Fwd", "MM_Idle"]:
    a = u.load_asset("/Game/BenchAnna/" + n)
    print(n, a.get_editor_property("skeleton"), a.get_play_length())
