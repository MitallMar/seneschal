"""Sculta to editable Blender collections, packed maps and GLB, preserving world triangles."""

import json
import struct
import time
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from itertools import permutations
from math import radians, sqrt

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree

from . import horn, texture


@dataclass(frozen=True)
class Finish:
    materials: tuple
    paint: Callable
    large: int = 1024
    small: int = 512
    stamp: str | None = None
    role: Callable = lambda name, kind: kind


def profile(family, source):
    if family == "kit":
        from .swatches import SWATCHES, paint

        return Finish(tuple(SWATCHES), paint)
    if family in ("E31", "E05"):
        return Finish(
            ("Steel", "Edge", "Iron", "Bronze", "Wood", "Hide", "Wrap", "Inlay"),
            texture.metal,
            stamp="Iron_stamp" if family == "E05" else "Iron_table",
        )
    if family not in ("pilot01", "fit02", "auto"):
        raise ValueError(family)
    with np.load(source, allow_pickle=False) as data:
        pixels = dict(data)
    kinds = ("Horn0", "Horn1", "Horn2", "Bronze", "Iron", "Hide", "Wrap", "Edge")
    if family == "pilot01":
        return Finish(kinds, partial(horn.pilot, horn=pixels))
    return Finish(
        kinds + ("Thread",), partial(horn.fitted, horn=pixels), large=2048, role=horn.chart_role
    )


PLANES = ((1, 2), (0, 2), (0, 1))
GEOM = ("POSITION", "NORMAL", "TEXCOORD_0", "TANGENT")


def read_glb(path):
    raw = path.read_bytes()
    sig, ver, length, size, kind = struct.unpack_from("<4sIII4s", raw)
    assert sig == b"glTF" and ver == 2 and length == len(raw) and kind == b"JSON", path
    hdr = json.loads(raw[20 : 20 + size])
    n, token = struct.unpack_from("<I4s", raw, 20 + size)
    assert token == b"BIN\0" and not any("uri" in a for a in hdr["buffers"])
    assert len(raw) == 28 + size + n
    return hdr, raw[28 + size :]


def view(header, data, index):
    info = header["bufferViews"][index]
    offset = info.get("byteOffset", 0)
    return data[offset : offset + info["byteLength"]]


def world_triangles(path):
    """Direct GLB reader, independent of Blender import. Coordinates in Y-up."""
    header, data = read_glb(path)

    def array(i):
        a = header["accessors"][i]
        v = header["bufferViews"][a["bufferView"]]
        dtype = {5121: "<u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        n = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        stride = v.get("byteStride", np.dtype(dtype).itemsize * n)
        p = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.ndarray(
            (a["count"], n),
            dtype=dtype,
            buffer=data,
            offset=p,
            strides=(stride, np.dtype(dtype).itemsize),
        )

    result = []

    def walk(k, parent):
        node = header["nodes"][k]
        if "matrix" in node:
            local = np.array(node["matrix"], float).reshape(4, 4).T
        else:
            x, y, z, w = node.get("rotation", (0, 0, 0, 1))
            local = np.array(
                Matrix.LocRotScale(
                    Vector(node.get("translation", (0, 0, 0))),
                    Quaternion((w, x, y, z)),
                    Vector(node.get("scale", (1, 1, 1))),
                ),
                float,
            )
        m = parent @ local
        if "mesh" in node:
            for primitive in header["meshes"][node["mesh"]]["primitives"]:
                assert primitive.get("mode", 4) == 4
                p = array(primitive["attributes"]["POSITION"])
                ix = array(primitive["indices"]).reshape(-1, 3)
                coords = p @ m[:3, :3].T + m[:3, 3]
                result.append(coords[ix])
        for child in node.get("children", []):
            walk(child, m)

    for k in header["scenes"][header.get("scene", 0)]["nodes"]:
        walk(k, np.eye(4))
    return np.concatenate(result)


def check_world(raw, path):
    """Bijective triangle correspondence, including all three world corners.

    Using vertices alone would conflate the coincident seams of separate parts.
    """
    done = world_triangles(path)
    assert len(raw) == len(done), (path, "triangle count")
    tree = KDTree(len(raw))
    for i, point in enumerate(raw.mean(axis=1)):
        tree.insert(point, i)
    tree.balance()
    orders = np.array(list(permutations((0, 1, 2))))
    centers = done.mean(axis=1)
    ids = [tree.find(point)[1] for point in centers]
    take = raw[ids]
    deviation = np.linalg.norm(done[:, None, :, :] - take[:, orders, :], axis=3)
    errors = deviation.max(axis=2).min(axis=1)
    tol = 1.0e-6
    if len(set(ids)) != len(ids) or errors.max() >= tol:
        # A symmetric arrangement can give multiple triangles one centre.
        used = set()
        for i, p in enumerate(centers):
            options = []
            for _, j, _ in tree.find_range(p, tol):
                if j not in used:
                    d = (
                        np.linalg.norm(done[i][None, :, :] - raw[j][orders], axis=2)
                        .max(axis=1)
                        .min()
                    )
                    if d < tol:
                        options.append((d, j))
            if not options:
                raise ValueError(f"{path.name}: unmatched triangle {i} at {p}")
            errors[i], j = min(options)
            used.add(j)
        assert len(used) == len(done)
    error = errors.max()
    assert error < tol, (path, "geometry changed", error)
    print("WORLD", path.name, "triangles", len(raw), "max delta um", round(error * 1.0e6, 5))


def check_pair(path, nfaces, size, maps):
    header, data = read_glb(path)
    assert len(header["meshes"]) == len(header["materials"]) == len(header["nodes"]) == 1
    assert len(header["meshes"][0]["primitives"]) == 1 and len(header["images"]) == 3
    prim = header["meshes"][0]["primitives"][0]
    assert set(GEOM) <= set(prim["attributes"])
    assert header["accessors"][prim["indices"]]["count"] == nfaces * 3
    layout = sha256()
    for attr in [prim["indices"]] + [prim["attributes"][k] for k in GEOM]:
        a = header["accessors"][attr]
        block = view(header, data, a["bufferView"])
        if a["componentType"] == 5126:
            assert np.isfinite(np.frombuffer(block, dtype="<f4")).all()
        layout.update(block)
    for im in header["images"]:
        b = view(header, data, im["bufferView"])
        assert b[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack_from(">2I", b, 16) == (size, size)
        assert b in maps, "texture re-encoded or wrong packed texture"
    return layout.hexdigest()


def read_parts(path, group, lod, style):
    h, _ = read_glb(path)
    extras = h["asset"].get("extras", {})
    assert extras.get("sculta_unit", "m") == "m" and extras.get("sculta_yup", True)
    names = {n["name"] for n in h["nodes"] if "mesh" in n}
    if not names or any(k.split("_")[0] not in style.materials for k in names):
        raise ValueError(f"Unrecognised Sculta material prefixes: {sorted(names)}")
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=False, import_shading="FLAT")
    out = sorted(
        (o for o in bpy.context.selected_objects if o.type == "MESH"), key=lambda o: o.name
    )
    assert {o.name for o in out} == names, (names, [o.name for o in out])
    for ob in out:
        kind = ob.name.split("_")[0]
        ob.name = ob.name + lod + ".base"
        # Sculta instances details such as the two matching ferrules and the
        # four chisel marks. Never bake one node's placement into its siblings.
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        mesh = ob.data
        mesh.transform(ob.matrix_world)
        ob.parent = None
        ob.matrix_world = Matrix.Identity(4)
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        group.objects.link(ob)
        mesh.materials.clear()
        if mesh.has_custom_normals:
            with bpy.context.temp_override(object=ob, active_object=ob):
                bpy.ops.mesh.customdata_custom_splitnormals_clear()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        nt = len(bm.faces)
        if any(not e.is_manifold for e in bm.edges):
            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.00000012)
        assert nt == len(bm.faces), ob.name + " face loss in weld"
        bad = sum(not e.is_manifold for e in bm.edges)
        if bad:
            raise ValueError(f"{ob.name}: {bad} non-manifold edges after 0.12 micron weld")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        for face in mesh.polygons:
            face.use_smooth = True
        angle = 34 if kind in ("Steel", "Edge", "Inlay") else 49
        mesh.set_sharp_from_angle(angle=radians(angle))
        mesh.uv_layers.new(name="Surface")
    bpy.context.view_layer.update()
    return out


class Chart:
    def __init__(self, tri, plane, kind, edges, uv, loops, name):
        self.tri = tri
        self.plane = plane
        self.kind = kind
        self.edge = edges
        self.uv = uv
        self.loops = loops
        self.name = name
        self.st = tri[:, :, list(PLANES[plane])]
        bottom = self.st.min(axis=(0, 1))
        self.st = self.st - bottom
        self.span = np.maximum(self.st.max(axis=(0, 1)), 0.00001)
        self.area = np.prod(self.span)


def sections(ob, turns, style):
    """Split connected faces by their most stable projection. Keep raw positions."""
    geo = ob.data
    kind = style.materials.index(ob.name.split("_")[0])
    verts = np.array([v.co[:] for v in geo.vertices], np.float64)
    faces = np.array([p.vertices[:] for p in geo.polygons], int)
    assert faces.shape[1] == 3
    loops = np.array([p.loop_indices[:] for p in geo.polygons], int)
    tri = verts[faces]
    normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    assert np.all(np.linalg.norm(normals, axis=1) > 1.0e-14), ob.name + " invalid triangle"
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    proj = np.argmax(abs(normals), axis=1)
    sector = proj * 2 + (normals[np.arange(len(proj)), proj] > 0)
    if kind == 6:
        # Keep each turn of a helical seam in its own chart on axial faces.
        axial = proj == 2
        sector[axial] += 6 * np.floor(
            (tri[axial, :, 2].mean(axis=1) + 0.063) * turns / 0.126
        ).astype(int)
    by_edge = {}
    for i, face in enumerate(faces):
        for j in range(3):
            a, c = face[(j + 1) % 3], face[(j + 2) % 3]
            by_edge.setdefault((min(a, c), max(a, c)), []).append((i, j))
    edge = np.zeros((len(faces), 3), np.float32)
    adj = [[] for _ in faces]
    for link in by_edge.values():
        (i, j), (k, corner) = link
        d = np.clip(float(normals[i] @ normals[k]), -1.0, 1.0)
        if sector[i] == sector[k]:
            adj[i].append(k)
            adj[k].append(i)
        if d < 0.94:
            convex = (tri[i, j] - tri[k, corner]) @ normals[k] < 0
            strength = min(1.0, (1.0 - d) * 2.25)
            edge[i, j] = edge[k, corner] = strength if convex else -0.74 * strength
    unseen = set(range(len(faces)))
    while unseen:
        start = min(unseen)
        unseen.remove(start)
        patch = [start]
        for i in patch:
            for n in adj[i]:
                if n in unseen:
                    unseen.remove(n)
                    patch.append(n)
        yield Chart(
            tri[patch],
            proj[start],
            kind,
            edge[patch],
            geo.uv_layers.active.data,
            loops[patch],
            ob.name,
        )


def pack(charts, size):
    """Deterministic shelf pack. Tiny metal fittings retain their own swatches."""
    padding = 4 if size >= 1024 else 3
    smallest = 5 if size >= 1024 else 3

    def layout(scale):
        rects = []
        for c in charts:
            dims = np.maximum(np.ceil(c.span * scale).astype(int), smallest)
            c.rotate = dims[1] > dims[0]
            if c.rotate:
                dims = dims[::-1]
            c.dims = dims
            rects.append((c, dims[0] + 2 * padding, dims[1] + 2 * padding))
        shelves = []
        h = 0
        for c, w, t in sorted(rects, key=lambda r: (-r[2], -r[1])):
            if w > size:
                return False
            for row in shelves:
                if row[1] + w <= size:
                    break
            else:
                row = [h, 0]
                shelves.append(row)
                h += t
                if h > size:
                    return False
            c.offset = np.array((row[1] + padding, row[0] + padding))
            row[1] += w
        return True

    lower = 0.0
    upper = size / sqrt(sum(c.area for c in charts)) * 1.12
    for _ in range(10):
        mid = (upper + lower) * 0.5
        if layout(mid):
            lower = mid
        else:
            upper = mid
    if not layout(lower) or lower == 0:
        raise ValueError(f"UV capacity exceeded: {len(charts)} charts for {size}")
    return lower, padding


def donor_shapes(parts, stamp):
    """Keep only face decorations explicitly meant to transfer to the lower tier."""
    decals = []
    for obj in parts:
        key = obj.name.split(".")[0]
        if key.startswith("Edge_mark"):
            target, metal = stamp, 1
        elif key.startswith("Bronze_ridge"):
            target, metal = "Steel_arch", 3
        elif key.startswith("Bronze_crest"):
            target, metal = "Iron_crest", 3
        else:
            continue
        verts = 1000 * np.array([v.co[:] for v in obj.data.vertices], np.float32)
        faces = np.array([p.vertices[:] for p in obj.data.polygons])
        decals.append((target, metal, verts[:, 1].mean(), verts[faces][:, :, [0, 2]], key))
    return decals


def project(field, part_name, decals, mm):
    """4 subsamples within the receiving chart. No global, unbounded projection."""
    for target, metal, y, tri, key in decals:
        if not part_name.startswith(target):
            continue
        mask = (field[:, :, 4] == 1) & (abs(field[:, :, 1] - y) < 4.0)
        if not mask.any():
            continue
        args = field[mask]
        step = 0.235 * mm
        u = args[:, 0:1] + np.float32([[-step, step, -step, step]])
        v = args[:, 2:3] + np.float32([[-step, -step, step, step]])
        hit = np.zeros_like(u, dtype=bool)
        for a, b, c in tri:
            p, q = b - a, c - a
            det = p[0] * q[1] - p[1] * q[0]
            if abs(det) < 0.00001:
                continue
            s = ((u - a[0]) * q[1] - (v - a[1]) * q[0]) / det
            t = ((v - a[1]) * p[0] - (u - a[0]) * p[1]) / det
            hit |= (s >= 0) & (t >= 0) & (s + t <= 1.0)
        coverage = hit.mean(axis=1)
        if coverage.max() > 0.25:
            field[:, :, 7][mask] = np.maximum(field[:, :, 7][mask], coverage)
            field[:, :, 8][mask] = metal


def raster(parts, size, turns, decals, style):
    charts = [c for ob in parts for c in sections(ob, turns, style)]
    for c in charts:
        c.kind = style.role(c.name, c.kind)
    density, pad = pack(charts, size)
    # Pixel attributes are item-space millimetres, material, projection and edge mask.
    attrs = np.zeros((size, size, 9), dtype=np.float32)
    attrs[:, :, 3] = -1
    for c in charts:
        local = c.st / c.span
        if c.rotate:
            local = local[:, :, ::-1]
        pixels = local * c.dims + c.offset
        for li, uv in zip(c.loops.flat, (pixels / size).reshape(-1, 2)):
            c.uv[int(li)].uv = tuple(uv)
        weight = np.full((c.dims[1] + 2 * pad, c.dims[0] + 2 * pad), -1.0e9, np.float32)
        ox, oy = c.offset - pad
        region = attrs[oy : oy + weight.shape[0], ox : ox + weight.shape[1]]
        points = pixels - np.array((ox, oy))
        for fi, pp in enumerate(points):
            x0, y0 = np.maximum(np.floor(pp.min(axis=0)).astype(int) - pad, 0)
            x1, y1 = np.minimum(np.ceil(pp.max(axis=0)).astype(int) + pad, c.dims + 2 * pad)
            ii = np.s_[y0:y1, x0:x1]
            x = np.arange(x0, x1, dtype=np.float32)[None, :] + 0.5
            y = np.arange(y0, y1, dtype=np.float32)[:, None] + 0.5
            a, b, d = pp
            ab, ad = b - a, d - a
            det = ab[0] * ad[1] - ad[0] * ab[1]
            s = ((x - a[0]) * ad[1] - (y - a[1]) * ad[0]) / det
            t = ((y - a[1]) * ab[0] - (x - a[0]) * ab[1]) / det
            bary = np.stack((1.0 - s - t, s, t), axis=2).astype(np.float32)
            lengths = np.linalg.norm(pp[[1, 2, 0]] - pp[[2, 0, 1]], axis=1)
            dist = bary * (abs(det) / lengths)
            strength = dist.min(axis=2)
            inside = strength > weight[ii]
            if not np.any(inside):
                continue
            weight[ii][inside] = strength[inside]
            out = region[ii]
            pos = np.maximum(bary[inside], 0.0)
            pos /= pos.sum(axis=1, keepdims=True)
            out[inside, :3] = pos @ (1000 * c.tri[fi])
            out[inside, 3] = c.kind
            out[inside, 4] = c.plane
            wear = np.clip(1.0 - dist[inside] / max(1.35, density * 0.0028), 0.0, 1.0) * c.edge[fi]
            out[inside, 5] = wear.max(axis=1) + wear.min(axis=1)
            normal = np.cross(c.tri[fi, 1] - c.tri[fi, 0], c.tri[fi, 2] - c.tri[fi, 0])
            out[inside, 6] = min(1.0, (1.0 - abs(normal[c.plane]) / np.linalg.norm(normal)) * 4.3)
        if decals and c.plane == 1:
            project(region, c.name, decals, 1000 / density)
    print(
        f"UV {size}: {len(charts)} patches, {density:.0f} px/m, {round((attrs[:, :, 3] >= 0).mean() * 100)}% padded"
    )
    return attrs


def material(label, maps):
    m = bpy.data.materials.new(label)
    links, nodes = m.node_tree.links, m.node_tree.nodes
    bs = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bs.location = (50, 340)
    m.use_backface_culling = True
    pngs = []
    for i, channel in enumerate(("Albedo", "RM", "Normal")):
        a = np.ascontiguousarray(maps[i], np.float32)
        name = label + "_" + channel + ".png"
        im = bpy.data.images.new(name, width=a.shape[1], height=a.shape[0], alpha=False)
        im.colorspace_settings.name = "sRGB" if i == 0 else "Non-Color"
        im.pixels.foreach_set(a.ravel())
        im.update()
        im.filepath_raw = "//maps/" + name
        im.pack()
        pngs.append(bytes(im.packed_file.data))
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = im
        tex.location = (-640, 560 - i * 334)
        if i == 0:
            links.new(tex.outputs["Color"], bs.inputs["Base Color"])
        elif i == 1:
            s = nodes.new("ShaderNodeSeparateColor")
            s.location = (-290, 210)
            links.new(tex.outputs["Color"], s.inputs[0])
            links.new(s.outputs[1], bs.inputs["Roughness"])
            links.new(s.outputs[2], bs.inputs["Metallic"])
        else:
            n = nodes.new("ShaderNodeNormalMap")
            n.location = (-265, -124)
            links.new(tex.outputs["Color"], n.inputs["Color"])
            links.new(n.outputs["Normal"], bs.inputs["Normal"])
    return m, pngs


def group_named(label):
    coll = bpy.data.collections.new(label)
    bpy.context.scene.collection.children.link(coll)
    return coll


def joined(parts, name):
    bpy.ops.object.select_all(action="DESELECT")
    copies = []
    for src in parts:
        obj = src.copy()
        obj.data = src.data.copy()
        bpy.context.scene.collection.objects.link(obj)
        obj.select_set(True)
        copies.append(obj)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    x = copies[0]
    x.name = name
    x.data.name = name
    assert len(x.data.materials) == 1
    return x


def make_pair(recipe, src, out, low, decals, style):
    lod = "_lod" if low else ""
    size = style.small if low else style.large
    slug = recipe.get("slug", "kit")
    main = group_named("steel" + lod)
    alternate = group_named("special" + lod)
    parts = read_parts(src / ("raw" + lod + ".glb"), main, lod, style)
    original = world_triangles(src / ("raw" + lod + ".glb"))
    field = raster(parts, size, recipe.get("turns", 7), decals, style)
    maps = style.paint(field, recipe, low)
    paints = [
        material(slug + "_" + name + lod, texture)
        for name, texture in zip(("steel", "special"), maps)
    ]
    nfaces = sum(len(o.data.polygons) for o in parts)
    for o in parts:
        o.data.materials.append(paints[0][0])
        o.data.name = o.name
        dup = o.copy()
        dup.name = o.name.removesuffix("base") + "special"
        alternate.objects.link(dup)
        dup.material_slots[0].link = "OBJECT"
        dup.material_slots[0].material = paints[1][0]
    ref = None
    obj = joined(parts, slug + lod)
    for finish, (mat, images) in zip(("steel", "special"), paints):
        path = out / (finish + lod + ".glb")
        obj.data.materials[0] = mat
        bpy.ops.export_scene.gltf(
            filepath=str(path),
            export_format="GLB",
            use_selection=True,
            export_image_format="AUTO",
            export_animations=False,
            export_texcoords=True,
            export_normals=True,
            export_tangents=True,
            export_materials="EXPORT",
            export_apply=True,
            export_yup=True,
        )
        layout = check_pair(path, nfaces, size, images)
        check_world(original, path)
        if ref is not None:
            assert ref == layout, "finish changed mesh"
        ref = layout
        print(
            "PACKED",
            path.name,
            nfaces,
            "triangles",
            path.stat().st_size,
            "bytes",
            layout[:14],
            flush=True,
        )
    bpy.data.objects.remove(obj, do_unlink=True)
    alternate.hide_render = True
    alternate.hide_viewport = True
    if low:
        main.hide_render = True
        main.hide_viewport = True
    return donor_shapes(parts, style.stamp) if not low and style.stamp else []


def finish(src, out, style):
    t = time.perf_counter()
    recipe = json.loads((src / "recipe.json").read_text(encoding="utf-8-sig"))

    assert src.resolve() != out.resolve()
    out.mkdir(exist_ok=False, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    s.unit_settings.scale_length = 1
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.render.threads_mode = "FIXED"
    s.render.threads = 2
    decals = make_pair(recipe, src, out, False, [], style)
    make_pair(recipe, src, out, True, decals, style)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = None
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.type = "SOLID"
                space.shading.color_type = "TEXTURE"
                space.shading.show_cavity = True
                space.region_3d.view_distance = 0.90
                space.region_3d.view_location = (0, 0, 0.2)
                space.region_3d.view_rotation = Vector((0.29, 1.0, -0.1)).to_track_quat("-Z", "Y")
                space.region_3d.view_perspective = "ORTHO"
    assert sum(1 for i in bpy.data.images if i.packed_file) == 12
    bpy.ops.wm.save_as_mainfile(
        filepath=str(out / "edit.blend"), compress=True, relative_remap=False
    )
    print(
        "EQUIPMENT_FINISH",
        recipe.get("slug", "kit"),
        "OK",
        round(time.perf_counter() - t, 3),
        "seconds",
        flush=True,
    )
