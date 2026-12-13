"""Выполняется внутри редактора через control.py, без сохранения уровня."""

import hashlib

root = "/Game/Fab/Megascans/Plants/Swamp_Grass_tefocd1r/High/tefocd1r_tier_1"
models = [root + "/StaticMeshes/SM_tefocd1r_Var" + v for v in "ACDEH"]
materials = [root + "/Materials/MI_tefocd1r" + tail for tail in ("", "_Billboard")]
allowed = models + materials
expected = [16081, 9094, 3893, 5055, 1202]
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)


def guard():
    editor()
    return runpy.run_path(
        "C:/Users/Admin/.codex/skills/unreal-editor-automation/scripts/guard.py"
    )["require_copy"](
        "C:/Polyana/Unreal/Polyana/Polyana.uproject", str(project), "5.9", root, allowed
    )


def get(k):
    obj = u.load_asset(k)
    assert obj and obj.get_path_name() == k + "." + k.split("/")[-1]
    return obj


def inspect_models(area):
    guard()
    out = []
    for i, k in enumerate(models):
        m = get(k)
        opt = sm.get_nanite_settings(m)
        assert bool(opt.get_editor_property("enabled")) == area
        assert m.get_num_nanite_vertices() == (expected[i] if area else 0)
        if area:
            assert (
                opt.get_editor_property("shape_preservation")
                == u.NaniteShapePreservation.PRESERVE_AREA
            )
        assert m.get_num_lods() == 4
        assert [m.get_material(j) for j in (0, 1)] == [get(n) for n in materials]
        out.append(
            [
                m.get_name(),
                m.get_num_nanite_vertices(),
                m.get_num_lods(),
                str(opt.get_editor_property("shape_preservation")),
            ]
        )
    return out


def apply_area():
    inspect_models(False)
    old = json.loads((work / "original.json").read_text())
    for k in allowed:
        rel = k[6:] + ".uasset"
        for f in (work / "backup" / rel, project.parent / "Content" / rel):
            assert hashlib.sha256(f.read_bytes()).hexdigest() == old[rel]
    before = set(dirty())
    assert not before, before
    for k in models:
        obj = get(k)
        settings = sm.get_nanite_settings(obj)
        settings.set_editor_property("enabled", True)
        settings.set_editor_property(
            "shape_preservation", u.NaniteShapePreservation.PRESERVE_AREA
        )
        sm.set_nanite_settings(obj, settings, True)
    return save_area()


def partitions():
    reg = u.AssetRegistryHelpers.get_asset_registry()
    cells = set(dirty()) - set(allowed)
    assert len(cells) == 100
    result = {}
    for k in cells:
        assert k.startswith("/Game/__ExternalActors__/Polyana/Maps/L_TerrainTest/")
        assets = reg.get_assets_by_package_name(k)
        assert (
            len(assets) == 1
            and str(assets[0].asset_class_path.asset_name) == "PCGPartitionActor"
        )
        assert str(assets[0].asset_name).startswith("PCGPartitionGridActor_800_")
        rel = k[6:] + ".uasset"
        result[rel] = hashlib.sha256(
            (project.parent / "Content" / rel).read_bytes()
        ).hexdigest()
    return result


def save_area():
    result = inspect_models(True)
    cells = partitions()
    assert set(dirty()) & set(allowed) == set(allowed)
    old = json.loads((work / "original.json").read_text())
    for k in allowed:
        rel = k[6:] + ".uasset"
        for f in (work / "backup" / rel, project.parent / "Content" / rel):
            assert hashlib.sha256(f.read_bytes()).hexdigest() == old[rel]
    with (work / "cells.json").open("x") as out:
        json.dump(cells, out, indent=2)
    for k in allowed:
        assert u.EditorAssetLibrary.save_loaded_asset(get(k), False)
    assert not set(dirty()) & set(allowed) and partitions() == cells
    return dict(models=result, saved=len(allowed), unsaved=len(cells))


def unload_generated():
    inspect_models(True)
    assert not set(dirty()) & set(allowed)
    assert partitions() == json.loads((work / "cells.json").read_text())
    assert lev.load_level("/Engine/Maps/Entry")
    return dict(world=ed.get_editor_world().get_path_name(), remaining=len(dirty()))
