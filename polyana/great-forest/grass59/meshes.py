known = {"/Game/" + k for k in json.loads((work / "packages.json").read_text())}
reg = u.AssetRegistryHelpers.get_asset_registry()
opts = u.AssetRegistryDependencyOptions(
    include_soft_package_references=True, include_hard_package_references=True
)
assert all(u.load_asset(x) for x in known)
assert (
    not {
        str(x)
        for k in known
        for x in reg.get_dependencies(k, opts)
        if str(x).startswith("/Game/")
    }
    - known
)
sources = sorted(k for k in known if "/StaticMeshes/" in k)
assert len(sources) == 5
sm = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)


def target(src, mode):
    return "/Game/Lab/" + mode + "/" + src.split("/")[-1] if mode != "Base" else src


def convert(mode):
    paths = [target(k, mode) for k in sources]
    check("/Game/Lab/" + mode, paths)
    for k, path in zip(sources, paths):
        m = u.load_asset(k)
        assert (
            m.get_path_name().split(".")[0] == k
            and m.get_num_lods() == 4
            and not m.get_num_nanite_vertices()
        )
        assert not lib.does_asset_exist(path)
        obj = lib.duplicate_asset(k, path)
        assert obj.get_path_name().split(".")[0] == path
        settings = sm.get_nanite_settings(obj)
        settings.set_editor_property("enabled", True)
        settings.set_editor_property(
            "shape_preservation",
            getattr(
                u.NaniteShapePreservation, "PRESERVE_AREA" if mode == "Area" else "NONE"
            ),
        )
        sm.set_nanite_settings(obj, settings, True)
        assert lib.save_loaded_asset(obj, False)


def audit(mode):
    out = []
    for src in sources:
        name = target(src, mode)
        m = u.load_asset(name)
        assert m.get_path_name().split(".")[0] == name
        out.append(
            [
                m.get_name(),
                m.get_num_nanite_vertices(),
                str(
                    sm.get_nanite_settings(m).get_editor_property("shape_preservation")
                ),
            ]
        )
    return out
