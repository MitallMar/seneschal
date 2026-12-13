"""Временная точка подключения пяти резервных моделей. Только чтение."""

mount = "/GrassCheck1312/"
physical = (work / "control5").as_posix() + "/"


def attach():
    guard()
    manifest = json.loads((work / "original.json").read_text())
    for k in models:
        p = work / "control5" / (k.split("/")[-1] + ".uasset")
        assert hashlib.sha256(p.read_bytes()).hexdigest() == manifest[k[6:] + ".uasset"]
    u.SystemLibrary.execute_console_command(
        editor(), "PackageName.RegisterMountPoint " + mount + " " + physical
    )


def reference():
    result = {}
    for k in models:
        base = get(mount + k.split("/")[-1])
        area = get(k)
        assert (
            base.get_num_nanite_vertices() == 0 and area.get_num_nanite_vertices() > 0
        )
        assert base.get_num_lods() == area.get_num_lods() == 4
        assert all(base.get_material(i) == area.get_material(i) for i in [0, 1])
        result[area] = base
    return result


def detach():
    u.SystemLibrary.execute_console_command(
        editor(), "PackageName.UnregisterMountPoint " + mount + " " + physical
    )
