assert state()[0] == 0
u.log("S59 restore originals")
result = ds.set_data_layer_is_loaded_in_editor(dl, True, True)
[result, state()]
