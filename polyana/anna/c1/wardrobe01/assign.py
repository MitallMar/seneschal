prefix = "/Game/Wardrobe/"
load = u.EditorAssetLibrary.load_asset
mat = load(prefix + "M_Travel")
for name in ["Belt", "Outfit"]:
    guard(
        w.parent / "UE59_Chin01B/AnnaC1.uproject",
        w.parent / "UE59_Wardrobe01/AnnaC1.uproject",
        "5.9",
        prefix[:-1],
        [prefix + name],
    )
    item = load(prefix + name)
    slots = item.materials
    s = slots[0]
    s.material_interface = mat
    slots[0] = s
    item.materials = slots
    assert u.EditorAssetLibrary.save_loaded_asset(item, False)
    print(item.materials[0].material_interface)
