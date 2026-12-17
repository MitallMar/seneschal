writable([mask_path, mat_path])
assert "-BogMaskTrial" in u.SystemLibrary.get_command_line()
tex, mat = exact(mask_path), exact(mat_path)
node = tint()
assert tex.blueprint_get_size_x() == 1024
assert params(lake(w)) == json.loads((work / "lake.json").read_text())["current"]
u.SystemLibrary.execute_console_command(w, "BogMask.Stage")
