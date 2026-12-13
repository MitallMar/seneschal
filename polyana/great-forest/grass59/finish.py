"""Сохраняем только автоматически добавленную поддержку Nanite в двух копиях материалов."""

materials = sorted(x for x in known if "/Materials/MI_tefocd1r" in x)
assert len(materials) == 2
check(materials[0].rsplit("/", 1)[0], materials)
assert not lev.is_in_play_in_editor()
for k in materials:
    obj = u.load_asset(k)
    assert obj.get_path_name().split(".")[0] == k
    assert lib.save_loaded_asset(obj, False)
assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
assert not u.EditorLoadingAndSavingUtils.get_dirty_content_packages()
