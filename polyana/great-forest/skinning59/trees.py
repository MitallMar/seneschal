w = validate()


def census(w):
    rows = []
    for a in g.get_all_actors_of_class(w, u.Actor):
        for c in a.get_components_by_class(u.SkeletalMeshComponent):
            m = c.get_editor_property("skeletal_mesh_asset")
            if m:
                t = c.get_world_transform()
                rows.append(
                    [
                        a.get_actor_label(),
                        m.get_name(),
                        a.get_editor_property("hidden"),
                        a.is_hidden_ed(),
                        a.is_temporarily_hidden_in_editor(),
                        a.get_editor_property("is_editor_only_actor"),
                        c.get_num_bones(),
                        c.get_editor_property("hidden_in_game"),
                        t.export_text(),
                        a.get_class().get_name(),
                        a.get_folder_path().__str__(),
                        c.get_editor_property("cast_hidden_shadow"),
                    ]
                )
    return rows


rows = census(w)
(work / "trees.json").write_text(json.dumps(rows))
[rows[:1], dirty()]
