
import unreal, os, json, time
EAL = unreal.EditorAssetLibrary
ROM = '/Game/Polyana/Flora/Romashka/Materials/'
GRS = '/Game/Polyana/Flora/Grass/Materials/'
LIB = '/Game/Polyana/Flora/Library/Materials/'
MAT_MAP = {
 'Rom_Receptacle': ROM+'MI_Romashka_Receptacle', 'Rom_Bract': ROM+'MI_Romashka_Bract',
 'Rom_Floret_Open': ROM+'MI_Romashka_Floret_Open', 'Rom_Floret_Bud': ROM+'MI_Romashka_Floret_Bud',
 'Rom_Petal': ROM+'MI_Romashka_Petal', 'Rom_Stem': ROM+'MI_Romashka_Stem', 'Rom_Leaf': ROM+'MI_Romashka_Leaf',
 'Rom_Floret_Young': ROM+'MI_Romashka_Floret_Young', 'Rom_Floret_Spent': ROM+'MI_Romashka_Floret_Spent',
 'Rom_Petal_Old': ROM+'MI_Romashka_Petal_Old', 'Rom_Petal_Dry': ROM+'MI_Romashka_Petal_Dry',
 'Rom_Leaf_Yellow': ROM+'MI_Romashka_Leaf_Yellow', 'Rom_Leaf_Dry': ROM+'MI_Romashka_Leaf_Dry',
 'Grass_Blade': GRS+'MI_Grass_Blade', 'Grass_Blade_Yellow': GRS+'MI_Grass_Blade_Yellow', 'Grass_Blade_Dry': GRS+'MI_Grass_Blade_Dry',
 'Grass_Stem': GRS+'MI_Grass_Stem', 'Grass_Spikelet': GRS+'MI_Grass_Spikelet', 'Grass_Panicle_Branch': GRS+'MI_Grass_Panicle_Branch',
 # library plants (Poly Haven via Seneshal flora library), 07.12.2026
 'dandelion_01': LIB+'MI_Dandelion', 'shrub_03': LIB+'MI_Shrub03',
 # flag with the user's mark (07.12.2026)
 'Flag_Cloth': '/Game/Polyana/Materials/M_Cloth_Flag', 'Flag_Pole': '/Game/Polyana/Materials/M_Prop_Tex',
 # standard (07.12.2026)
 'Std_Cloth': '/Game/Polyana/Props/Standard/Materials/MI_Cloth_Standard',
 'Std_Wood': '/Game/Polyana/Props/Standard/Materials/MI_Std_Wood',
 'Std_DarkWood': '/Game/Polyana/Props/Standard/Materials/MI_Std_DarkWood',
 'Std_Rope': '/Game/Polyana/Props/Standard/Materials/MI_Std_Rope',
 'Std_Brass': '/Game/Polyana/Props/Standard/Materials/MI_Std_Brass',
}

def import_objs(items, nanite=True):
    """items: [(file, dest_folder, dest_name)] -> list of (asset path, info). Materials by slot name, Nanite, save."""
    tasks = []
    for f, folder, name in items:
        t = unreal.AssetImportTask()
        t.filename = f; t.destination_path = folder; t.destination_name = name
        t.automated = True; t.replace_existing = True; t.save = False
        tasks.append(t)
    before = {}
    for folder in {i[1] for i in items}:
        before[folder] = set(EAL.list_assets(folder, recursive=False)) if EAL.does_directory_exist(folder) else set()
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    out = []
    for (f, folder, name), t in zip(items, tasks):
        path = folder + '/' + name
        sm = unreal.load_asset(path)
        if not isinstance(sm, unreal.StaticMesh):
            cands = [p for p in t.get_editor_property('imported_object_paths')]
            out.append((path, dict(error='not imported', got=cands))); continue
        mats = sm.get_editor_property('static_materials')
        miss = []
        for i, m in enumerate(mats):
            slot = str(m.material_slot_name)
            mi = MAT_MAP.get(slot)
            if mi: sm.set_material(i, unreal.load_asset(mi))
            else: miss.append(slot)
        if nanite:
            ns = sm.get_editor_property('nanite_settings'); ns.enabled = True
            sm.set_editor_property('nanite_settings', ns)
        bb = sm.get_bounding_box()
        out.append((path, dict(slots=[str(m.material_slot_name) for m in mats], miss=miss,
                               size=[round(bb.max.x-bb.min.x,2), round(bb.max.y-bb.min.y,2), round(bb.max.z-bb.min.z,2)],
                               zmin=round(bb.min.z,2))))
    # delete auto-created materials / textures in the destination folders
    for folder in {i[1] for i in items}:
        for a in EAL.list_assets(folder, recursive=False):
            if a in before[folder]: continue
            ad = EAL.find_asset_data(a)
            if str(ad.asset_class_path.asset_name) in ('Material', 'MaterialInstanceConstant', 'Texture2D'):
                EAL.delete_asset(a)
    for path, info in out:
        if 'error' not in info: EAL.save_asset(path, only_if_is_dirty=False)
    return out

MAT_MAP['Std_Tab'] = '/Game/Polyana/Props/Standard/Materials/MI_Std_TabCloth'

# 08.12: текстура художника
MAT_MAP['Std_Cloth'] = '/Game/Polyana/Props/Standard/Materials/MI_Std_Banner'
MAT_MAP['Std_Tab'] = '/Game/Polyana/Props/Standard/Materials/MI_Std_Banner'
MAT_MAP['Std_Back'] = '/Game/Polyana/Props/Standard/Materials/MI_Std_BannerBack'
MAT_MAP['Std_Tassel'] = '/Game/Polyana/Props/Standard/Materials/MI_Std_Banner'
MAT_MAP['Std_Tab'] = '/Game/Polyana/Props/Standard/Materials/MI_Std_BannerTab'
