assert state()[0] == 779
assert sorted(a.get_actor_label() for a in ds.get_actors_from_data_layer(dl)) == sorted(
    json.loads((work / "labels.json").read_text())
)
u.log("S59 unload originals")
result = ds.set_data_layer_is_loaded_in_editor(dl, False, True)
[result, state()]
