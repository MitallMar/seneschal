guard(Path("C:/Polyana/00/03_Codex/Anna_C1/UE59_FigureW/AnnaC1.uproject"),w/"Copy/AnnaC1.uproject","5.9","/Game/Wardrobe",["/Game/Wardrobe/M_Sleeves"])
mask=u.load_asset("/Game/Wardrobe/M_Sleeves")
lib=u.MaterialEditingLibrary
for usage in ("SKELETAL_MESH","MORPH_TARGETS"):
    lib.set_material_usage(mask,getattr(u.MaterialUsage,"MATUSAGE_"+usage))
lib.recompile_material(mask)
print("MASK OK",mask,mask.get_editor_property("used_with_morph_targets"))
