for c in [body, face]:
    mesh = c.get_skinned_asset()
    print(
        mesh.get_path_name(),
        mesh.skeleton.get_path_name(),
        c.get_world_transform(),
        [str(m.material_slot_name) for m in mesh.materials],
    )
    task = u.AssetExportTask()
    task.object = mesh
    task.filename = str(w / (c.get_name() + ".fbx"))
    task.automated = True
    task.prompt = False
    task.options = u.FbxExportOption()
    task.options.set_editor_property("level_of_detail", False)
    task.options.set_editor_property("export_morph_targets", False)
    print(u.Exporter.run_asset_export_task(task))
print([(k, p.is_visible()) for k, p in parts.items()])
