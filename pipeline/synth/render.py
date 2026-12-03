import blenderproc as bproc  # must be line 1 under `blenderproc run`
# Render one scene spec with BlenderProc: physics-drop the food, then RGB, z-depth and instance ids.
#
#     blenderproc run [--custom-blender-path ~/blender/blender-4.2.1-linux-x64] \
#         synth/render.py SCENE_DIR/spec.json RAW_OUT_DIR [--spp 64]
#
# Runs inside Blender's Python (numpy, bpy, blenderproc only). One scene per process,
# because BlenderProc output passes can't be re-registered and Blender leaks memory
# over long runs. Writes RAW_OUT_DIR/frame_NNNNNN.npz (rgb uint8, depth float32 z-depth
# in metres, seg uint8: 0 table/background, 1..K items, 254 container) and
# render_meta.json (final item poses and the volume of each mesh as placed in the
# scene, a check on the spec's ground truth). synth/finalize.py does the rest.


import argparse
import json
import zlib
import os
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

CONTAINER_ID = 254
DISTRACTOR_ID = 253


def shade_smooth_by_angle(me, angle_deg: float = 35.0) -> None:
    """Smooth shading with split normals across edges sharper than `angle_deg` (the container's lip and foot);
    plain use_smooth interpolated normals over flat rim quads and made plates look puffy."""
    for poly in me.polygons:
        poly.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(me)
    lim = np.deg2rad(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > lim:
            e.smooth = False
    bm.to_mesh(me)
    bm.free()
    me.update()


def mesh_from_npz(path: Path, name: str):
    z = np.load(path)
    obj = bproc.object.create_with_empty_mesh(name)
    me = obj.get_mesh()
    me.from_pydata(z["V"].astype(float).tolist(), [], z["F"].tolist())
    me.validate()
    me.update()
    return obj


def load_gltf(p: Path):
    """Poly Haven glTF -> one mesh object in Blender's Z-up frame with its node transforms
    baked in (the importer converts Y up; empties / parents are dropped)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(p))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    for o in meshes:
        M = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = M
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    objs = [bproc.types.MeshObject(o) for o in meshes]
    obj = objs[0]
    if len(objs) > 1:
        obj.join_with_other_objects(objs[1:])
    obj.persist_transformation_into_mesh()
    return obj


def drop_stray_leaves(obj, per_leaf: int, keep_r: float) -> int:
    """Delete leaves (consecutive blocks of per_leaf vertices) that slid off the dish: centre
    beyond keep_r of the dish axis or resting on the table. A real served salad stays on the
    plate; strays were the most common QC failure. Keeps at least the most central leaf."""
    me = obj.blender_obj.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    M = np.array(obj.blender_obj.matrix_world)
    V = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    n = len(V) // per_leaf
    ctr = V[: n * per_leaf].reshape(n, per_leaf, 3)
    r = np.hypot(ctr[:, :, 0].mean(1), ctr[:, :, 1].mean(1))
    zmin = ctr[:, :, 2].min(1)
    bad = (r > keep_r) | (zmin < 0.002)
    if bad.all():
        bad[np.argmin(r)] = False
    if not bad.any():
        return 0
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    gone = [bm.verts[i] for k in np.flatnonzero(bad) for i in range(k * per_leaf, (k + 1) * per_leaf)]
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    return int(bad.sum())


def simulate_cloth(cloth: list, obstacles: list, keep_r: float, frames: int = 150) -> None:
    """Drop thin sheets (leaves) as cloth onto the settled scene, freeze the last frame and give
    them thickness: they drape over food and the dish and pile on each other (self collision).
    Leaves that slid off the dish (beyond keep_r of its axis) are removed."""
    scene = bpy.context.scene
    for o in obstacles:
        m = o.blender_obj.modifiers.new("synth_collision", "COLLISION")
        o.blender_obj.collision.thickness_outer = 0.001
        o.blender_obj.collision.cloth_friction = 20.0   # damp leaves grip food; at 8 they slid off domes
    for it, o in cloth:
        m = o.blender_obj.modifiers.new("synth_cloth", "CLOTH")
        s = m.settings
        # settings from a stability sweep (cm-scale cloth): lighter vertices barely fall against
        # air drag, larger contact distances / pointed leaf tips made self-collision explode
        s.quality = 15
        s.mass = 0.003                                  # kg per vertex
        s.tension_stiffness = s.compression_stiffness = s.shear_stiffness = 15.0
        s.bending_stiffness = it["cloth"]["bending"]   # crisp lettuce vs limp spinach
        s.air_damping = 0.5                             # 2.0 left leaves hanging mid-air after 120 frames
        cs = m.collision_settings
        cs.use_self_collision = True
        cs.distance_min = 0.0006
        cs.self_distance_min = 0.0006
        cs.collision_quality = 4
        cs.friction = 20.0
        m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    scene.frame_start, scene.frame_end = 1, frames
    for f in range(1, frames + 1):
        scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    for it, o in cloth:
        me = bpy.data.meshes.new_from_object(o.blender_obj.evaluated_get(dg))
        o.blender_obj.modifiers.clear()
        o.blender_obj.data = me
        grid = it["cloth"].get("grid", (12, 5))
        n_gone = drop_stray_leaves(o, grid[0] * grid[1], keep_r)
        if n_gone:
            print(f"[render] {it['name']}: removed {n_gone} leaves that slid off the dish", flush=True)
        # the 12 x 5 cloth grid is coarse: subdivide so leaves curve instead of showing facets
        # and sawtooth margins, then shade smooth
        sub = o.blender_obj.modifiers.new("synth_subsurf", "SUBSURF")
        sub.levels = sub.render_levels = 2
        for poly in o.blender_obj.data.polygons:
            poly.use_smooth = True
        sol = o.blender_obj.modifiers.new("synth_solid", "SOLIDIFY")
        sol.thickness, sol.offset, sol.use_rim = it["cloth"]["thickness_m"], 0.0, True
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.blender_obj.evaluated_get(dg))
        o.blender_obj.modifiers.clear()
        o.blender_obj.data = me
    for o in obstacles:
        mod = o.blender_obj.modifiers.get("synth_collision")
        if mod:
            o.blender_obj.modifiers.remove(mod)
    scene.frame_set(0)
    scene.frame_start, scene.frame_end = 0, 0        # BlenderProc appends camera poses from frame_end


BULLET_BUDGET_S = 240.0     # wall-clock cap on the Bullet drop (fallback physics)


def collision_parts(p: str) -> list:
    """synth.collision cache: V (all part vertices), n (vertices per part)."""
    z = np.load(p)
    return np.split(z["V"].astype(float), np.cumsum(z["n"])[:-1])


def compound_collider(obj, parts: list, c_local: np.ndarray, mass: float | None, damping: float = 0.0) -> list:
    """Compound rigid body: hidden convex-hull children (one per CoACD part, in the object's
    mesh-local frame shifted by its origin move c_local); the visible mesh itself is not
    simulated, so its resolution doesn't matter. mass None: the children only (cloth obstacles)."""
    kids = []
    for k, P in enumerate(parts):
        bm = bmesh.new()
        for p in np.asarray(P, float) - c_local:
            bm.verts.new(p)
        bmesh.ops.convex_hull(bm, input=bm.verts)
        kid = bproc.object.create_with_empty_mesh(f"{obj.get_name()}_part{k}")
        bm.to_mesh(kid.get_mesh())
        bm.free()
        kid.blender_obj.parent = obj.blender_obj
        kid.blender_obj.matrix_parent_inverse.identity()
        if mass is not None:
            kid.enable_rigidbody(True, collision_shape="CONVEX_HULL", collision_margin=0.0005)
        kid.hide()
        kids.append(kid)
    if mass is not None:
        obj.enable_rigidbody(True, collision_shape="COMPOUND", mass=mass, friction=0.8, linear_damping=damping,
                         angular_damping=damping, collision_margin=0.0005)
    return kids


def place_on_table(obj, location, euler) -> None:
    """Static prop: pose it, then lift it so its lowest point touches the table (z = 0)."""
    obj.set_location(location)
    obj.set_rotation_euler(euler)
    bpy.context.view_layer.update()
    zmin = float(np.array(obj.get_bound_box())[:, 2].min())
    loc = np.array(obj.get_location())
    obj.set_location([loc[0], loc[1], loc[2] - zmin + 0.0003])


def load_mesh(item: dict, scene_dir: Path):
    p = Path(item["mesh"])
    if not p.is_absolute():
        p = scene_dir / p
    if item["fmt"] == "npz":
        return mesh_from_npz(p, item["name"])
    if item["fmt"] in ("gltf", "glb"):
        return load_gltf(p)
    up = item.get("up_axis", "Y")      # OBJ convention is Y up; MetaFood3D scans are Z up
    fwd = "Y" if up == "Z" else "NEGATIVE_Z"
    objs = bproc.loader.load_obj(str(p), forward_axis=fwd, up_axis=up)
    obj = objs[0]
    if len(objs) > 1:
        obj.join_with_other_objects(objs[1:])
    return obj


def flat_material(obj, name: str, color, roughness: float):
    mat = bproc.material.create(name)
    mat.set_principled_shader_value("Base Color", [*color, 1.0])
    mat.set_principled_shader_value("Roughness", float(roughness))
    obj.replace_materials(mat)


def textured_material(obj, name: str, color, roughness: float, scale: float, metallic: float = 0.0):
    """Principled BSDF whose colour and bump follow 3D noise in object space (metres),
    so procedural food isn't a flat colour: scale ~300 gives mm-sized grain, ~60 a sauce."""
    mat = bproc.material.create(name)
    bsdf = mat.get_the_one_node_with_type("BsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    coord = mat.nodes.new("ShaderNodeTexCoord")
    noise = mat.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = float(scale)
    noise.inputs["Detail"].default_value = 8.0
    ramp = mat.nodes.new("ShaderNodeValToRGB")
    c = np.asarray(color, float)
    ramp.color_ramp.elements[0].color = [*np.clip(c * 0.7, 0, 1), 1.0]
    ramp.color_ramp.elements[1].color = [*np.clip(c * 1.2, 0, 1), 1.0]
    bump = mat.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.002
    mat.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    mat.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    mat.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    mat.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    mat.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    obj.replace_materials(mat)


def photo_texture(nt, links, coord, tex: dict, colour):
    """Real food photo texture (synth.food_textures bank) in object space (metres).

    The tile is an albedo ratio (mean 1 after x2) and a height map from a top-down render of a
    textured MetaFood3D scan; `tile_m` is its real width. Box-projected (works on mounds and
    sides), looked up twice at different rotation / scale / offset and mixed by a sharp noise
    mask so the tiling never shows. Returns (colour * ratio, height ~0, luminance 0..1)."""
    rng = np.random.default_rng(int(tex.get("seed", 0)))
    sc = float(tex.get("scale", 1.0)) / float(tex["tile_m"])
    imgs = {}
    for key, cs in (("albedo", "Non-Color"), ("height", "Non-Color")):
        im = bpy.data.images.load(tex[key], check_existing=True)
        im.colorspace_settings.name = cs
        imgs[key] = im

    def lookup(key, rot, scale, loc):
        mp = nt.new("ShaderNodeMapping")
        mp.vector_type = "POINT"
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        mp.inputs["Rotation"].default_value = rot
        mp.inputs["Location"].default_value = loc
        links.new(coord, mp.inputs["Vector"])
        t = nt.new("ShaderNodeTexImage")
        t.image = imgs[key]
        t.projection = "BOX"
        t.projection_blend = 0.25
        t.interpolation = "Cubic"
        links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t.outputs["Color"]

    def rnd_rot():
        # about Z only: a tilted rotation before the box projection stretched the tile into long streaks
        # ("brush strokes") on every top-facing surface
        return (0.0, 0.0, float(rng.uniform(0, 6.28)))

    mask_n = nt.new("ShaderNodeTexNoise")
    mask_n.inputs["Scale"].default_value = float(rng.uniform(14, 26))
    mask_n.inputs["Detail"].default_value = 2.0
    links.new(coord, mask_n.inputs["Vector"])
    m = nt.new("ShaderNodeMapRange")
    m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = 0.46, 0.54
    links.new(mask_n.outputs["Fac"], m.inputs["Value"])
    fac = m.outputs["Result"]
    outs = []
    for key in ("albedo", "height"):
        la = lookup(key, rnd_rot(), sc, tuple(float(x) for x in rng.uniform(0, 1, 3)))
        lb = lookup(key, rnd_rot(), sc * 0.77, tuple(float(x) for x in rng.uniform(0, 1, 3)))
        mx = nt.new("ShaderNodeMixRGB")
        links.new(fac, mx.inputs["Fac"])
        links.new(la, mx.inputs["Color1"])
        links.new(lb, mx.inputs["Color2"])
        outs.append(mx.outputs["Color"])
    alb, hgt = outs
    gain = nt.new("ShaderNodeVectorMath")      # stored ratio / 2 -> ratio
    gain.operation = "SCALE"
    links.new(alb, gain.inputs[0])
    gain.inputs["Scale"].default_value = 2.0 * float(tex.get("contrast", 1.0))
    soft = nt.new("ShaderNodeMixRGB")          # strength < 1 pulls the ratio towards 1 (less contrast)
    soft.inputs["Fac"].default_value = float(tex.get("strength", 1.0))
    soft.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    links.new(gain.outputs["Vector"], soft.inputs["Color2"])
    ratio = soft.outputs["Color"]
    chroma = float(tex.get("chroma", 1.0))
    if chroma < 1.0:                           # scan colour casts (blue / green speckle): keep mostly the luminance texture
        gl = nt.new("ShaderNodeRGBToBW")
        links.new(ratio, gl.inputs["Color"])
        cm = nt.new("ShaderNodeMixRGB")
        cm.inputs["Fac"].default_value = chroma
        links.new(gl.outputs["Val"], cm.inputs["Color1"])
        links.new(ratio, cm.inputs["Color2"])
        ratio = cm.outputs["Color"]
    mul = nt.new("ShaderNodeMixRGB")
    mul.blend_type, mul.inputs["Fac"].default_value = "MULTIPLY", 1.0
    links.new(colour, mul.inputs["Color1"])
    links.new(ratio, mul.inputs["Color2"])
    lum = nt.new("ShaderNodeRGBToBW")
    links.new(alb, lum.inputs["Color"])
    h = nt.new("ShaderNodeRGBToBW")
    links.new(hgt, h.inputs["Color"])
    hm = nt.new("ShaderNodeMath")
    hm.operation = "SUBTRACT"
    links.new(h.outputs["Val"], hm.inputs[0])
    hm.inputs[1].default_value = 0.5
    return mul.outputs["Color"], hm.outputs[0], lum.outputs["Val"]


def food_material(obj, name: str, color, roughness: float, L: dict) -> None:
    """Procedural food by consistency (synth.looks). Voronoi cells in object space (metres) are
    grains (rounded, dark crevices), oat flakes (pale plateaus in paste) or chunks in a liquid;
    low-frequency noise and distorted bands are lumps and spoon swirls. Wet foods get a clear
    coat and subsurface scattering, so oatmeal and stews read as glossy paste, not sand."""
    mat = bproc.material.create(name)
    nt, links = mat.nodes, mat.links
    bsdf = mat.get_the_one_node_with_type("BsdfPrincipled")
    c = np.asarray(color, float)

    def node(kind, **inp):
        n = nt.new(kind)
        for k, v in inp.items():
            n.inputs[k].default_value = v
        return n

    def ramp(src, a, b, lo=0.0, hi=1.0):
        """smoothstep from (a -> lo) to (b -> hi), a < b"""
        n = node("ShaderNodeMapRange", **{"From Min": a, "From Max": b, "To Min": lo, "To Max": hi})
        n.interpolation_type = "SMOOTHSTEP"
        links.new(src, n.inputs["Value"])
        return n.outputs["Result"]

    def math(op, a, b):
        n = nt.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                links.new(v, n.inputs[i])
        return n.outputs[0]

    def mix(fac, a, b):
        n = nt.new("ShaderNodeMixRGB")
        for sock, v in ((n.inputs["Fac"], fac), (n.inputs["Color1"], a), (n.inputs["Color2"], b)):
            if isinstance(v, (int, float)):
                sock.default_value = float(v)
            elif isinstance(v, (list, tuple, np.ndarray)):
                sock.default_value = [*np.clip(v, 0, 1), 1.0]
            else:
                links.new(v, sock)
        return n.outputs["Color"]

    def vec(op, a, b):
        n = nt.new("ShaderNodeVectorMath")
        n.operation = op
        links.new(a, n.inputs[0])
        if isinstance(b, (int, float)):
            n.inputs["Scale"].default_value = float(b)
        elif isinstance(b, tuple):
            n.inputs[1].default_value = b
        else:
            links.new(b, n.inputs[1])
        return n.outputs["Vector"]

    def mix_mul(a, rgb):
        n = nt.new("ShaderNodeMixRGB")
        n.blend_type, n.inputs["Fac"].default_value = "MULTIPLY", 1.0
        links.new(a, n.inputs["Color1"])
        n.inputs["Color2"].default_value = [*np.clip(rgb, 0, 4), 1.0]
        return n.outputs["Color"]

    coord = nt.new("ShaderNodeTexCoord").outputs["Object"]
    opt = L.get("optics")                # synth.looks.OPTICS class: SSS, roughness range, coat
    zv = np.empty(len(obj.get_mesh().vertices) * 3, np.float32)
    obj.get_mesh().vertices.foreach_get("co", zv)
    z_lo, z_h = float(zv[2::3].min()), max(float(np.ptp(zv[2::3])), 2e-3)      # local height range (object space, m)
    tv = L.get("tint_var", 0.06)
    patch = node("ShaderNodeTexNoise", Scale=float(L.get("patch_scale", 25.0)), Detail=3.0)      # darker / lighter patches
    links.new(coord, patch.inputs["Vector"])
    colour = mix(ramp(patch.outputs["Fac"], 0.3, 0.7), (c * (1 - tv)).tolist(), (c * (1 + tv)).tolist())
    height = None

    tex = L.get("tex")
    cells = L.get("cells") if not tex or L.get("speckles") else None   # (photo texture replaces painted grains)
    if cells:
        # domain warp so cells aren't regular polygons
        warp = node("ShaderNodeTexNoise", Scale=float(cells["scale"]) / 3, Detail=2.0)
        links.new(coord, warp.inputs["Vector"])
        off = vec("SCALE", vec("SUBTRACT", warp.outputs["Color"], (0.5, 0.5, 0.5)), cells["distort"] / cells["scale"])
        p = vec("ADD", coord, off)
        vor = nt.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = float(cells["scale"])
        links.new(p, vor.inputs["Vector"])
        vid = nt.new("ShaderNodeTexVoronoi")                 # same cells: their random colour
        vid.inputs["Scale"].default_value = float(cells["scale"])
        links.new(p, vid.inputs["Vector"])
        rnd = nt.new("ShaderNodeSeparateColor")
        links.new(vid.outputs["Color"], rnd.inputs["Color"])
        d = vor.outputs["Distance"]
        if cells["mode"] == "dome":                          # rounded grain / curd, crevice at the edge
            height = ramp(d, 0.05, 0.55, 1.0, 0.0)
        elif cells["mode"] == "flake":                       # some cells are flakes, raised soft plateaus in paste
            is_flake = math("LESS_THAN", rnd.outputs["Blue"], cells.get("cover", 0.55))
            height = math("MULTIPLY", ramp(d, 0.3, 0.5, 1.0, 0.0), is_flake)
        else:                                                # chunks where F1 is small, liquid between
            r = 0.2 + 0.35 * cells.get("cover", 0.4)
            height = ramp(d, r - 0.12, r, 1.0, 0.0)
        j = cells["jitter"]
        colour = mix(0.5, colour, mix(rnd.outputs["Red"], (c * (1 - j)).tolist(), (c * (1 + j)).tolist()))
        if cells["mode"] == "chunk" and L.get("chunk_color") is not None:
            cc = np.asarray(L["chunk_color"])
            colour = mix(height, colour, mix(rnd.outputs["Red"], (cc * 0.8).tolist(), (cc * 1.2).tolist()))
        if cells["mode"] == "flake":                         # oat flakes paler and drier than the paste
            colour = mix(height, colour, mix(rnd.outputs["Red"], (c * 1.05).tolist(), (c * 1.3).tolist()))
        lo = 0.0
        for sc, frac in L.get("speckles", []):               # peas / carrot / egg in fried rice, red quinoa
            m = math("MULTIPLY", math("GREATER_THAN", rnd.outputs["Green"], lo),
                     math("LESS_THAN", rnd.outputs["Green"], lo + frac))
            colour = mix(m, colour, list(sc))
            lo += frac
        if tex:                                              # only the speckles survive; the photo is the grain
            height = None
        elif cells.get("crevice"):
            colour = mix(math("MULTIPLY", math("SUBTRACT", 1.0, height), cells["crevice"]), colour,
                         (c * 0.45).tolist())

    tex_h = None
    if tex:
        colour, tex_h, tex_lum = photo_texture(nt, links, coord, tex, colour)
    # solids in a wet food (beans, oat flakes) are matte; only the liquid between them shines
    solid = height if cells and cells["mode"] in ("chunk", "flake") else None
    lump_scale, lump_w = L.get("lumps", (50.0, 0.15))
    lump = node("ShaderNodeTexNoise", Scale=float(lump_scale), Detail=4.0)
    links.new(coord, lump.inputs["Vector"])
    h = math("MULTIPLY", lump.outputs["Fac"], lump_w)
    height = h if height is None else math("ADD", height, h)
    if L.get("swirl"):                                       # spoon swirls / ripples
        sw_scale, sw_w = L["swirl"]
        wave = node("ShaderNodeTexWave", Scale=float(sw_scale), Distortion=8.0, Detail=2.0)
        wave.wave_profile = "SIN"
        links.new(coord, wave.inputs["Vector"])
        height = math("ADD", height, math("MULTIPLY", wave.outputs["Fac"], sw_w))

    bump = node("ShaderNodeBump", Strength=float(L.get("bump", 0.4)), Distance=0.0015)
    if tex_h is not None:           # relief of the real scan on top of the lumps / swirls
        height = math("ADD", math("MULTIPLY", height, 0.5), math("MULTIPLY", tex_h, float(tex.get("relief", 1.6))))
        bump.inputs["Distance"].default_value = 0.0025
    links.new(height, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    wet = L.get("wet")
    W = None                            # wetness 0 (dry peak) .. 1 (glossy sauce): crevices, puddles, oil, sauce film
    cav = peak = None
    if L.get("ao") or wet:             # paste between scattered grains sits in their shadow
        ao = nt.new("ShaderNodeAmbientOcclusion")
        ao.inputs["Distance"].default_value = 0.004 if not wet else 0.007
        ao.samples = 8 if not wet else 4
        ao.only_local = True            # shadow of the food's own relief only: the neighbour / dish rim made a black seam
        shade = nt.new("ShaderNodeMapRange")
        shade.inputs["To Min"].default_value = 0.6 if L.get("kind") == "liquid" else 0.4
        links.new(ao.outputs["AO"], shade.inputs["Value"])
        dark = nt.new("ShaderNodeMixRGB")
        dark.blend_type, dark.inputs["Fac"].default_value = "MULTIPLY", 1.0
        links.new(colour, dark.inputs["Color1"])
        links.new(shade.outputs["Result"], dark.inputs["Color2"])
        colour = dark.outputs["Color"]
        cav = math("SUBTRACT", 1.0, ao.outputs["AO"])               # 0 flat / exposed .. 1 deep crevice
        peak = ramp(ao.outputs["AO"], 0.7, 0.97)                     # exposed to the sky
    if wet:
        def noise(scale, detail=4.0, off=0.0):
            n = node("ShaderNodeTexNoise", Scale=float(scale), Detail=float(detail))
            if off:
                links.new(vec("ADD", coord, (off, off * 0.7, off * 1.3)), n.inputs["Vector"])
            else:
                links.new(coord, n.inputs["Vector"])
            return n.outputs["Fac"]

        def cover(fac, cov):          # mask covering about `cov` of the surface, soft edge
            t = 0.62 - 0.24 * float(cov)
            return ramp(fac, t - 0.04, t + 0.04)

        # wetness mask (optics class): noise puddles x Voronoi cells (wet cells next to dry ones), pooled in
        # the low, flat parts of the pile and in cavities; the drier upper surface keeps a matte skin
        ocov = float(opt["cover"]) if opt else 1.0
        zs = nt.new("ShaderNodeSeparateXYZ")
        links.new(coord, zs.inputs[0])
        lowness = ramp(zs.outputs["Z"], z_lo + 0.1 * z_h, z_lo + 0.85 * z_h, 1.0, 0.0)      # 1 at the dish, 0 at the top
        geo = nt.new("ShaderNodeNewGeometry")
        gz = nt.new("ShaderNodeSeparateXYZ")
        links.new(geo.outputs["Normal"], gz.inputs[0])
        flat = ramp(gz.outputs["Z"], 0.45, 0.95)                                             # 1 on level surface
        vcell = nt.new("ShaderNodeTexVoronoi")
        vcell.inputs["Scale"].default_value = 1.0 / float(opt["cell"] if opt else 0.005)
        links.new(vec("ADD", coord, (0.0231, 0.0173, 0.0097)), vcell.inputs["Vector"])
        vrnd = nt.new("ShaderNodeSeparateColor")
        links.new(vcell.outputs["Color"], vrnd.inputs["Color"])
        cellwet = math("ADD", 0.55, math("MULTIPLY", vrnd.outputs["Red"], 0.45))              # per-cell wetness 0.55..1
        cov_n = nt.new("ShaderNodeMapRange")                  # coverage raised in the low parts: threshold lowered
        cov_n.inputs["From Min"].default_value = 0.0
        cov_n.inputs["From Max"].default_value = 1.0
        cov_n.inputs["To Min"].default_value = min(0.95, wet["patch"] * ocov)
        cov_n.inputs["To Max"].default_value = min(1.0, wet["patch"] * ocov + 0.15)
        links.new(lowness, cov_n.inputs["Value"])
        t_lo = math("SUBTRACT", 0.58, math("MULTIPLY", cov_n.outputs["Result"], 0.24))
        t_hi = math("SUBTRACT", 0.66, math("MULTIPLY", cov_n.outputs["Result"], 0.24))
        pm = nt.new("ShaderNodeMapRange")
        pm.interpolation_type = "SMOOTHSTEP"
        links.new(noise(wet.get("patch_scale", 45.0), 5.0, 3.1), pm.inputs["Value"])
        links.new(t_lo, pm.inputs["From Min"])
        links.new(t_hi, pm.inputs["From Max"])
        puddle = math("MULTIPLY", pm.outputs["Result"], math("MULTIPLY", cellwet, math("ADD", 0.55, math("MULTIPLY", flat, 0.45))))
        W = math("MINIMUM", 1.0, math("ADD", math("MULTIPLY", cav, 1.8 * wet["cavity"]), math("MULTIPLY", puddle, 0.9)))
        if L.get("brown"):            # uneven cooking: brown on the exposed peaks, in blotches
            bm, bcov = L["brown"]
            bm = tuple(1.0 + 0.5 * (x - 1.0) for x in bm)        # uneven cooking is a tone shift, not an orange blotch
            top_grad = ramp(zs.outputs["Z"], z_lo + 0.45 * z_h, z_lo + 1.0 * z_h)               # browning gradient: exposed top
            m = math("MULTIPLY", math("MINIMUM", 1.0, math("ADD", cover(noise(16.0, 4.0, 5.3), bcov),
                                                            math("MULTIPLY", top_grad, 0.3))), peak)
            colour = mix(math("MULTIPLY", m, 0.85), colour, mix_mul(colour, bm))
        if L.get("oil"):              # separated oil: stained, saturated, very glossy patches
            om, ocov = L["oil"]
            om = tuple(1.0 + 0.4 * (x - 1.0) for x in om)
            om_mask = cover(noise(26.0, 3.0, 7.7), 0.45 * ocov)      # a few fat spots, not a film over the whole dish
            colour = mix(math("MULTIPLY", om_mask, 0.5), colour, mix_mul(colour, om))
            W = math("MAXIMUM", W, om_mask)
        for k, (fc, frac, size) in enumerate(L.get("flecks", [])):   # herbs / spice / pepper bits
            vf = nt.new("ShaderNodeTexVoronoi")
            vf.inputs["Scale"].default_value = 1.0 / float(size)
            links.new(vec("ADD", coord, (0.0113 * (k + 1), 0.0071 * (k + 2), 0.0047 * (k + 3))), vf.inputs["Vector"])
            rf = nt.new("ShaderNodeSeparateColor")
            links.new(vf.outputs["Color"], rf.inputs["Color"])
            sel = math("MULTIPLY", math("LESS_THAN", rf.outputs["Green"], float(frac)),
                       ramp(vf.outputs["Distance"], 0.5, 0.22, 0.0, 1.0))         # soft-edged bit
            strength = math("MULTIPLY", sel, math("ADD", 0.45, math("MULTIPLY", rf.outputs["Blue"], 0.4)))
            colour = mix(strength, colour, list(np.clip(fc, 0, 1)))
        # sauce pools in crevices: darker and more saturated (colour squared), and wet
        sq = nt.new("ShaderNodeMixRGB")
        sq.blend_type = "MULTIPLY"
        links.new(math("MULTIPLY", math("MULTIPLY", W, float(wet["dark"])), math("SUBTRACT", 1.0, math("MULTIPLY", lowness, 0.7))),
                  sq.inputs["Fac"])
        links.new(colour, sq.inputs["Color1"])
        links.new(colour, sq.inputs["Color2"])
        colour = sq.outputs["Color"]
        if solid is not None:         # beans / flakes stay matte
            W = math("MULTIPLY", W, math("SUBTRACT", 1.0, solid))
        # thin sauce film at the food / plate boundary (render.contact_film writes vertex attribute "film")
        att = nt.new("ShaderNodeAttribute")
        att.attribute_type, att.attribute_name = "GEOMETRY", "film"
        isf = math("GREATER_THAN", att.outputs["Fac"], 0.001)
        plate = nt.new("ShaderNodeRGB")
        plate.name = "film_plate"
        plate.outputs[0].default_value = (0.6, 0.58, 0.52, 1.0)
        colour = mix(math("MULTIPLY", isf, math("MULTIPLY", math("SUBTRACT", 1.0, att.outputs["Fac"]), 0.85)),
                     colour, plate.outputs[0])
        W = math("MAXIMUM", W, isf)
    if L.get("warm"):               # cooked white starch: the paste between grains is warm and shaded, not a blown-out white base
        colour = mix_mul(colour, L["warm"])
    links.new(colour, bsdf.inputs["Base Color"])
    dry_add = wet["dry"] if wet else 0.0
    base_dry, wet_r = float(roughness) + dry_add, 0.07
    if opt:                         # per-class roughness range (+ small per-item jitter): dry skin .. wet film
        jr = float(np.random.uniform(-0.04, 0.04))
        base_dry = float(np.clip(opt["rough"][0] + (float(roughness) - 0.5) * 0.3 + 0.5 * dry_add + jr, 0.2, 0.9))
        wet_r = float(np.clip(opt["rough"][1] * np.random.uniform(0.85, 1.2), 0.04, 0.5))
    rough = base_dry
    if tex:                         # bright specks in the photo are wet / glossy, dark crevices rough
        rough = math("SUBTRACT", base_dry + 0.08, math("MULTIPLY", tex_lum, 0.16))
    if W is not None:               # wet: smooth and clear-coated; dry peaks: rougher, little coat
        rough = math("ADD", rough, math("MULTIPLY", W, wet_r - base_dry))
    if isinstance(rough, float):
        bsdf.inputs["Roughness"].default_value = rough
    else:
        links.new(rough, bsdf.inputs["Roughness"])
    coat0 = float(L.get("coat", 0.0))
    if opt:                         # SSS by class: Voronoi cells modulate the scatter distance, shadowed (cavity) parts glow more
        bsdf.inputs["Subsurface Weight"].default_value = float(opt["sss"])
        bsdf.inputs["Subsurface Radius"].default_value = tuple(float(x) for x in opt["radius"])
        sc_n = float(opt["scale"]) * float(np.random.uniform(0.85, 1.2))
        bsdf.inputs["Subsurface Scale"].default_value = sc_n
        if W is not None:
            vs = nt.new("ShaderNodeTexVoronoi")
            vs.inputs["Scale"].default_value = 1.0 / (1.7 * float(opt["cell"]))
            links.new(vec("ADD", coord, (0.0411, 0.0313, 0.0197)), vs.inputs["Vector"])
            vsr = nt.new("ShaderNodeSeparateColor")
            links.new(vs.outputs["Color"], vsr.inputs["Color"])
            links.new(math("MULTIPLY", math("ADD", 0.6, math("MULTIPLY", vsr.outputs["Green"], 0.8)), sc_n),
                      bsdf.inputs["Subsurface Scale"])
            if cav is not None:
                links.new(math("MULTIPLY", math("ADD", 0.78, math("MULTIPLY", cav, 0.4)), float(opt["sss"])),
                          bsdf.inputs["Subsurface Weight"])
    else:
        bsdf.inputs["Subsurface Weight"].default_value = float(L.get("sss", 0.2))
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.6, 0.35)
        bsdf.inputs["Subsurface Scale"].default_value = 0.002          # metres: food scatters over ~mm
    bsdf.inputs["Coat Weight"].default_value = coat0
    bsdf.inputs["Coat Roughness"].default_value = 0.08
    if W is not None:
        if opt:                     # wetness is reflection (a sharp, low-energy coat), not a boosted specular lobe
            c_wet = min(0.85, float(opt["coat"]) * (0.7 + 0.8 * coat0))
            c_dry = 0.12 * c_wet
            cr_w = float(opt["coat_rough"])
            cr_d = cr_w + 0.14
        else:
            c_dry = 0.2 * coat0
            c_wet = min(1.0, 0.35 + 1.5 * coat0) if L.get("kind") != "grain" else 0.3
            cr_w, cr_d = 0.05, 0.22
        links.new(math("ADD", c_dry, math("MULTIPLY", W, c_wet - c_dry)), bsdf.inputs["Coat Weight"])
        links.new(math("SUBTRACT", cr_d, math("MULTIPLY", W, cr_d - cr_w)), bsdf.inputs["Coat Roughness"])
    elif solid is not None and not tex:
        links.new(math("ADD", float(roughness), math("MULTIPLY", solid, 0.35)), bsdf.inputs["Roughness"])
        links.new(math("MULTIPLY", coat0, math("SUBTRACT", 1.0, solid)), bsdf.inputs["Coat Weight"])
    obj.replace_materials(mat)


class _Nodes:
    """Tiny helpers over a material's node tree (scalars / colours / sockets all accepted)."""

    def __init__(self, mat):
        self.nt, self.links = mat.nodes, mat.links

    def node(self, kind, **inp):
        n = self.nt.new(kind)
        for k, v in inp.items():
            n.inputs[k].default_value = v
        return n

    def ramp(self, src, a, b, lo=0.0, hi=1.0):
        """smoothstep from (a -> lo) to (b -> hi); a > b is fine (the ramp then falls)."""
        n = self.node("ShaderNodeMapRange", **{"From Min": a, "From Max": b, "To Min": lo, "To Max": hi})
        n.interpolation_type = "SMOOTHSTEP"
        self.links.new(src, n.inputs["Value"])
        return n.outputs["Result"]

    def math(self, op, a, b=None, clamp=False):
        n = self.nt.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                self.links.new(v, n.inputs[i])
        return n.outputs[0]

    def mix(self, fac, a, b, blend="MIX"):
        n = self.nt.new("ShaderNodeMixRGB")
        n.blend_type = blend
        for sock, v in ((n.inputs["Fac"], fac), (n.inputs["Color1"], a), (n.inputs["Color2"], b)):
            if isinstance(v, (int, float)):
                sock.default_value = float(v) if sock.name == "Fac" else [float(v)] * 3 + [1.0]
            elif isinstance(v, (list, tuple, np.ndarray)):
                sock.default_value = [*np.clip(v, 0, 1), 1.0]
            else:
                self.links.new(v, sock)
        return n.outputs["Color"]


def pbr_table(obj, tab: dict) -> None:
    """Photographed surface (Poly Haven colour / roughness / OpenGL normal maps) in object space (the
    object's mesh must be in metres: persist its scale first) at its real-world tile size, rotated,
    offset, tinted, partly desaturated. Small tiles (< 1 m) are looked up twice (second lookup offset
    and slightly rescaled, rotated for non-wood) and blended by low-frequency noise, so the repetition
    does not show; large-scale brightness variation and grunge (darker, rougher patches) are added."""
    P = tab["pbr"]
    mat = bproc.material.create("table")
    N = _Nodes(mat)
    nt, links = N.nt, N.links
    bsdf = mat.get_the_one_node_with_type("BsdfPrincipled")
    coord = nt.new("ShaderNodeTexCoord").outputs["Object"]
    s = 1.0 / P["tile_m"]

    def lookup(rot: float, scale: float, off) -> dict:
        mp = nt.new("ShaderNodeMapping")
        mp.inputs["Location"].default_value = (off[0], off[1], 0.0)
        mp.inputs["Rotation"].default_value = (0.0, 0.0, rot)
        mp.inputs["Scale"].default_value = (s * scale, s * scale, s * scale)
        links.new(coord, mp.inputs["Vector"])
        out = {}
        for key, name, colour in (("col", "diffuse.jpg", True), ("rough", "rough.jpg", False), ("nor", "normal_gl.jpg", False)):
            t = nt.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(str(Path(P["dir"]) / name), check_existing=True)
            t.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
            t.interpolation = "Cubic"
            links.new(mp.outputs["Vector"], t.inputs["Vector"])
            out[key] = t.outputs["Color"]
        return out

    A = lookup(P["rotation"], 1.0, P["offset"])
    col, rough, nor = A["col"], A["rough"], A["nor"]
    if P["tile_m"] < 1.0:
        wood = P["kind"] == "wood"
        B = lookup(P["rotation"] + (0.0 if wood else 1.9), 0.87, [P["offset"][0] + 0.37, P["offset"][1] + 0.61])
        sel = N.node("ShaderNodeTexNoise", Scale=1.6, Detail=2.0)
        links.new(coord, sel.inputs["Vector"])
        f = N.ramp(sel.outputs["Fac"], 0.44, 0.56)
        col, rough, nor = N.mix(f, col, B["col"]), N.mix(f, rough, B["rough"]), N.mix(f, nor, B["nor"])

    # large-scale brightness drift and grunge
    drift = N.node("ShaderNodeTexNoise", Scale=2.2, Detail=3.0)
    links.new(coord, drift.inputs["Vector"])
    col = N.mix(1.0, col, N.mix(drift.outputs["Fac"], [0.82] * 3, [1.12] * 3), "MULTIPLY")
    gr = N.node("ShaderNodeTexNoise", Scale=9.0, Detail=5.0)
    links.new(coord, gr.inputs["Vector"])
    dirt = N.math("MULTIPLY", N.ramp(gr.outputs["Fac"], 0.5, 0.75), float(P.get("grunge", 0.0)))
    col = N.mix(N.math("MULTIPLY", dirt, 0.5), col, [0.35, 0.3, 0.25])
    rough = N.mix(dirt, rough, 0.85)

    hs = N.node("ShaderNodeHueSaturation", Saturation=float(P.get("sat", 1.0)))
    tint = N.mix(1.0, col, [*(np.asarray(P["tint"]) * P["brightness"]).clip(0, 2)][:3], "MULTIPLY")
    tint = N.mix(float(P.get("flat", 0.0)), tint, [float(v) for v in np.asarray(P.get("mean", [0.5] * 3)) * np.asarray(P["tint"]) * P["brightness"]])
    tint, rough = table_wear(N, coord, tint, rough, tab.get("wear"))
    links.new(tint, hs.inputs["Color"])
    links.new(hs.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(rough, bsdf.inputs["Roughness"])
    set_gloss(bsdf, tab.get("wear"))
    nmap = nt.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = float(P.get("nstr", 0.8))
    links.new(nor, nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if P["kind"] == "cloth":
        bsdf.inputs["Sheen Weight"].default_value = 0.5
    obj.replace_materials(mat)


def set_gloss(bsdf, W: dict | None) -> None:
    """Lacquered / glass-topped table: a clear coat that mirrors the room."""
    g = (W or {}).get("gloss")
    if g:
        bsdf.inputs["Coat Weight"].default_value = float(g["coat"])
        bsdf.inputs["Coat Roughness"].default_value = float(g["rough"])


def laminate_material(obj, color, roughness: float, W: dict | None = None, crumple: dict | None = None) -> None:
    """Plain laminate / counter: colour and roughness drift gently over large scales, faint fine
    grain, a few darker worn patches (never a perfectly flat colour)."""
    mat = bproc.material.create("laminate")
    N = _Nodes(mat)
    bsdf = mat.get_the_one_node_with_type("BsdfPrincipled")
    coord = N.nt.new("ShaderNodeTexCoord").outputs["Object"]
    c = np.asarray(color, float)

    def noise(scale, detail):
        n = N.node("ShaderNodeTexNoise", Scale=scale, Detail=detail)
        N.links.new(coord, n.inputs["Vector"])
        return n.outputs["Fac"]

    col = N.mix(N.ramp(noise(2.5, 3.0), 0.3, 0.7), (c * 0.93).tolist(), (c * 1.05).tolist())
    col = N.mix(N.ramp(noise(7.0, 5.0), 0.55, 0.8), col, (c * 0.78).tolist())
    col = N.mix(0.35, col, N.mix(N.ramp(noise(700.0, 2.0), 0.3, 0.7), [0.94] * 3, [1.03] * 3), "MULTIPLY")
    rough = N.math("ADD", float(roughness), N.math("MULTIPLY", noise(5.0, 3.0), 0.12), clamp=True)
    col, rough = table_wear(N, coord, col, rough, W)
    if crumple:                                         # creases and folds: ridged noise as shading, normal and roughness
        cn = N.node("ShaderNodeTexNoise", Scale=float(crumple["scale"]), Detail=6.0, Roughness=0.62)
        cv = N.node("ShaderNodeMapping")
        cv.inputs["Location"].default_value = (crumple["seed"], crumple["seed"] * 0.5, 0.0)
        N.links.new(coord, cv.inputs["Vector"])
        N.links.new(cv.outputs["Vector"], cn.inputs["Vector"])
        ridge = N.math("SUBTRACT", 1.0, N.math("ABSOLUTE", N.math("SUBTRACT", N.math("MULTIPLY", cn.outputs["Fac"], 2.0), 1.0)))
        col = N.mix(1.0, col, N.mix(N.ramp(cn.outputs["Fac"], 0.3, 0.7), [0.7] * 3, [1.2] * 3), "MULTIPLY")
        bump = N.node("ShaderNodeBump", Strength=float(crumple["strength"]), Distance=0.01)
        N.links.new(ridge, bump.inputs["Height"])
        N.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        rough = N.math("ADD", rough, N.math("MULTIPLY", ridge, 0.15), clamp=True)
    N.links.new(col, bsdf.inputs["Base Color"])
    N.links.new(rough, bsdf.inputs["Roughness"])
    set_gloss(bsdf, W)
    obj.replace_materials(mat)


def table_wear(N, coord, col, rough, W: dict | None):
    """Surface history on a tabletop (object space, metres): coffee rings and spills, crumb clusters, fine
    scratches in worn patches, greasy finger smudges in the roughness. W comes from synth.spec_hard.table_look."""
    if not W:
        return col, rough
    nt, links = N.nt, N.links
    sep = nt.new("ShaderNodeSeparateXYZ")
    links.new(coord, sep.inputs["Vector"])

    def noise(scale, detail=3.0, seed=0.0, streak=0.0):
        n = N.node("ShaderNodeTexNoise", Scale=float(scale), Detail=float(detail))
        v = N.node("ShaderNodeMapping")
        v.inputs["Location"].default_value = (seed, seed * 0.7, seed * 0.3)
        links.new(coord, v.inputs["Vector"])
        src = v
        if streak:
            v.inputs["Rotation"].default_value = (0.0, 0.0, seed)
            v2 = N.node("ShaderNodeMapping")
            v2.inputs["Scale"].default_value = (1.0, float(streak), 1.0)
            links.new(v.outputs["Vector"], v2.inputs["Vector"])
            src = v2
        links.new(src.outputs["Vector"], n.inputs["Vector"])
        return n.outputs["Fac"]

    for st in W.get("stains", []):
        dx = N.math("SUBTRACT", sep.outputs["X"], float(st["c"][0]))
        dy = N.math("SUBTRACT", sep.outputs["Y"], float(st["c"][1]))
        comb = nt.new("ShaderNodeCombineXYZ")
        links.new(dx, comb.inputs["X"])
        links.new(dy, comb.inputs["Y"])
        ln = nt.new("ShaderNodeVectorMath")
        ln.operation = "LENGTH"
        links.new(comb.outputs["Vector"], ln.inputs[0])
        r = float(st["r"])
        dist = N.math("ADD", ln.outputs["Value"], N.math("MULTIPLY", noise(25.0, 3.0, st["seed"]), 0.3 * r))
        if st["kind"] == "ring":                       # dried coffee / glass ring: dark thin edge, faint fill
            edge = N.ramp(N.math("ABSOLUTE", N.math("SUBTRACT", dist, r)), 0.003, 0.0006, 0.0, 1.0)
            m = N.math("ADD", N.math("MULTIPLY", edge, 0.8), N.math("MULTIPLY", N.ramp(dist, r, 0.85 * r, 0.0, 1.0), 0.25))
        else:                                          # spill / splash
            m = N.ramp(dist, r, 0.55 * r, 0.0, 1.0)
        m = N.math("MULTIPLY", m, float(st["dark"]))
        col = N.mix(m, col, N.mix(0.5, col, list(st["col"])))
        rough = N.mix(N.math("MULTIPLY", m, 0.5), rough, 0.3)
    cr = W.get("crumbs")
    if cr:
        vo = N.node("ShaderNodeTexVoronoi", Scale=float(cr["scale"]), Randomness=1.0)
        vo.feature = "F1"
        vm = N.node("ShaderNodeMapping")
        vm.inputs["Location"].default_value = (cr["seed"], cr["seed"] * 0.4, 0.0)
        links.new(coord, vm.inputs["Vector"])
        links.new(vm.outputs["Vector"], vo.inputs["Vector"])
        dots = N.ramp(vo.outputs["Distance"], 0.2, 0.3, 1.0, 0.0)
        cluster = N.ramp(noise(3.0, 2.0, cr["seed"]), 0.62 - 0.12 * cr["density"], 0.72)
        m = N.math("MULTIPLY", dots, cluster)
        col = N.mix(N.math("MULTIPLY", m, 0.9), col, list(cr["color"]))
        rough = N.mix(N.math("MULTIPLY", m, 0.7), rough, 0.9)
    if W.get("scratch", 0.0) > 0:
        sm_ = N.node("ShaderNodeMapping")
        sm_.inputs["Rotation"].default_value = (0.0, 0.0, float(W["scratch_rot"]))
        sm_.inputs["Scale"].default_value = (330.0, 18.0, 330.0)
        links.new(coord, sm_.inputs["Vector"])
        vo = N.node("ShaderNodeTexVoronoi", Scale=1.0)
        vo.feature = "DISTANCE_TO_EDGE"
        links.new(sm_.outputs["Vector"], vo.inputs["Vector"])
        lines = N.ramp(vo.outputs["Distance"], 0.0, 0.03, 1.0, 0.0)
        patch = N.ramp(noise(5.0, 2.0, 7.0), 0.45, 0.62)
        sc = N.math("MULTIPLY", N.math("MULTIPLY", lines, patch), float(W["scratch"]))
        col = N.mix(N.math("MULTIPLY", sc, 0.45), col, N.mix(0.5, col, [0.85, 0.82, 0.78]))
        rough = N.math("ADD", rough, N.math("MULTIPLY", sc, 0.3), clamp=True)
    if W.get("smudge", 0.0) > 0:                       # finger / cloth smears: broad streaky roughness changes
        sm = N.math("MULTIPLY", N.ramp(noise(14.0, 4.0, W["seed"], streak=5.0), 0.4, 0.65), float(W["smudge"]))
        rough = N.math("ADD", rough, N.math("MULTIPLY", sm, 0.12), clamp=True)
    return col, rough


def slab_material(obj, m: dict) -> None:
    if m.get("pbr"):
        pbr_table(obj, {"pbr": m["pbr"]})
    else:
        laminate_material(obj, m["color"], m["roughness"], m.get("wear"))


def steel_material(obj, name: str, color, roughness: float) -> None:
    """Brushed stainless: anisotropic metal along the length, fine brushing in the roughness, bevelled edges."""
    mat = bproc.material.create(name)
    b = mat.get_the_one_node_with_type("BsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = float(roughness)
    b.inputs["Anisotropic"].default_value = 0.6
    N = _Nodes(mat)
    coord = N.nt.new("ShaderNodeTexCoord").outputs["Object"]
    mp = N.node("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.0, 900.0, 4.0)       # brushing: noise stretched along x
    N.links.new(coord, mp.inputs["Vector"])
    nz = N.node("ShaderNodeTexNoise", Scale=1.0, Detail=2.0)
    N.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    N.links.new(N.math("ADD", float(roughness) - 0.06, N.math("MULTIPLY", nz.outputs["Fac"], 0.14)), b.inputs["Roughness"])
    obj.replace_materials(mat)
    bv = obj.blender_obj.modifiers.new("bevel", "BEVEL")
    bv.width, bv.segments = 0.0006, 2
    bv.limit_method = "ANGLE"


def glass_material(obj, name: str = "glass", tint=None) -> None:
    mat = bproc.material.create(name)
    b = mat.get_the_one_node_with_type("BsdfPrincipled")
    b.inputs["Base Color"].default_value = (*tint, 1.0) if tint is not None else (0.95, 0.98, 0.97, 1.0)
    b.inputs["Roughness"].default_value = 0.02
    b.inputs["IOR"].default_value = 1.45
    b.inputs["Transmission Weight"].default_value = 1.0
    obj.replace_materials(mat)


def desaturate_materials(obj, sat: float) -> None:
    """Pull a scanned prop's texture colours toward grey (YCB's red-handled cutlery repeats across scenes)."""
    for m in obj.blender_obj.data.materials:
        if m is None or not m.use_nodes:
            continue
        nt = m.node_tree
        for b in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            sock = b.inputs["Base Color"]
            if sock.is_linked:
                src = sock.links[0].from_socket
                hs = nt.nodes.new("ShaderNodeHueSaturation")
                hs.inputs["Saturation"].default_value = float(sat)
                nt.links.new(src, hs.inputs["Color"])
                nt.links.new(hs.outputs["Color"], sock)


SCAN_JUICY = ("strawberr", "tomato", "grape", "kiwi", "melon", "apple", "orange", "pear", "peach", "plum", "mango", "lemon",
              "lime", "pepper", "cucumber", "zucchini", "squash", "broccoli", "cauliflower", "asparagus", "bean", "pea",
              "carrot", "cabbage", "avocado", "papaya", "pineapple", "onion", "mushroom", "berr", "olive", "fig", "banana",
              "cherry", "potato", "edamame", "corn", "radish", "beet", "eggplant", "celery", "garlic", "lettuce", "spinach")
SCAN_GREEN = ("broccoli", "cucumber", "zucchini", "asparagus", "bean", "pea", "cabbage", "edamame", "celery", "lime", "kale")
SCAN_RED = ("strawberr", "tomato", "cherry", "raspberr", "watermelon", "radish", "beet")
SCAN_BAKED = ("bread", "toast", "bun", "roll", "waffle", "pancake", "cake", "muffin", "cookie", "biscuit", "pastry", "pizza",
              "tortilla", "bagel", "croissant", "cracker", "cupcake", "brownie", "donut", "doughnut", "pie", "sandwich", "burger")


# Faithful-albedo mode (mesh-only scenes, or spec["faithful_albedo"]): a scanned mesh keeps its (already colour-
# calibrated) texture: no hue / saturation jitter, no warm-bake tint, no tex_grade colour grade (the atlas is still
# repaired), at most a 3 % value jitter, a milder grain, subsurface capped.  Off for every other scene: the
# presets and the v5-v8 recipes render exactly as before.
FAITHFUL_ALBEDO = False
V2_COLOUR_TEX = False          # recipe v2 flag "colour_tex" (spec["recipe"]): conservative per-texture chroma / hue correction (synth.simv2.correct_texture_lab)


def faithful_from_spec(spec: dict) -> bool:
    """spec["faithful_albedo"] if set, else True for mesh-only scenes (meal source "mesh_only")."""
    if spec.get("faithful_albedo") is not None:
        return bool(spec["faithful_albedo"])
    return (spec.get("meal") or {}).get("source") == "mesh_only"


_GRADED: set = set()
_GRADE_DIR = None
_GRADE_CACHE: dict = {}


def grade_scan_textures(obj, name: str) -> None:
    """Repair + colour-grade the atlas of a scanned food in memory (synth.tex_grade): unused-area fill, grey hole-fill
    islands, over-bright / neon colour.  SCAN_GRADE=0 disables (A/B)."""
    if os.environ.get("SCAN_GRADE", "1") == "0":
        return
    root = str(Path(globals().get("__file__", "synth/render.py")).resolve().parent.parent)
    if root not in sys.path:
        sys.path.insert(0, root)
    from synth import tex_grade
    for m in obj.blender_obj.data.materials:
        if m is None or not m.use_nodes:
            continue
        for n in m.node_tree.nodes:
            im = getattr(n, "image", None) if n.type == "TEX_IMAGE" else None
            if im is None or im.colorspace_settings.name != "sRGB" or (im.name, name) in _GRADED:
                continue
            _GRADED.add((im.name, name))
            key = (os.path.realpath(bpy.path.abspath(im.filepath)), name)
            if key in _GRADE_CACHE:                     # same atlas on another item of the scene
                im.filepath = _GRADE_CACHE[key]
                im.reload()
                continue
            try:
                w, h = im.size
                px = np.empty(w * h * 4, np.float32)
                im.pixels.foreach_get(px)
                px = px.reshape(h, w, 4)
                rgb = np.clip(px[..., :3] * 255 + 0.5, 0, 255).astype(np.uint8)
                out, info = tex_grade.prepare(rgb, name, grade=not FAITHFUL_ALBEDO, conservative=V2_COLOUR_TEX)
                px[..., :3] = out.astype(np.float32) / 255.0
                im.pixels.foreach_set(px.reshape(-1))
                # persist: Cycles may re-read a FILE image from disk, so point it at the graded copy
                global _GRADE_DIR
                if _GRADE_DIR is None:
                    import tempfile
                    _GRADE_DIR = tempfile.mkdtemp(prefix="scan_grade_")
                    import atexit, shutil
                    atexit.register(shutil.rmtree, _GRADE_DIR, True)
                tp = os.path.join(_GRADE_DIR, f"{len(_GRADED)}.png")
                im.filepath_raw = tp
                im.file_format = "PNG"
                im.save()
                im.reload()
                _GRADE_CACHE[key] = tp
                print(f"[render] grade {name}: {info}", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"[render] grade {name} failed: {e}", flush=True)


def scan_material(obj, it: dict) -> None:
    """Make a scanned food (MetaFood3D / Objaverse) read as food rather than as a plastic model:
      * Sketchfab 'unlit' glTF materials (Emission seen by camera rays, Transparent for every other ray) cast no shadow and
        glow; they become a Principled BSDF on the same texture (this was the 'hot glowing' red / green piece);
      * metallic 0, a real dielectric specular (MetaFood3D's MTL imports as Specular 1.0 / Roughness 1.0);
      * roughness from the texture luminance + noise patches (skin vs cut surface vs wet spots) instead of one constant;
      * fine albedo grain and a micro-bump from the texture, per-item hue / saturation / value jitter, the saturation
        pulled down to a photographed food's (the textures are calibrated, light + sat bleed still over-saturates);
      * a little subsurface scattering on fruit / vegetables (translucent edges) .
    Per-item randomness comes from numpy's global state (seeded per scene), so renders are reproducible."""
    name = str(it.get("name", "")).lower()
    grade_scan_textures(obj, name)
    s_obj = float(it["to_m"]) * float(it["scale"])
    has = lambda words: any(w in name for w in words)
    juicy, green, red, baked = has(SCAN_JUICY), has(SCAN_GREEN), has(SCAN_RED), has(SCAN_BAKED)
    rnd = np.random.uniform
    sat = float(np.clip(np.random.normal(0.92 if (red or green) else 0.95, 0.03), 0.8, 1.0))   # linear-space saturation: 0.8 already reads pastel
    val = float(rnd(0.9, 1.0)) * (0.92 if red else 1.0) * (0.8 if green else 1.0)
    hue = 0.5 + float(np.random.normal(0.0, 0.008)) + (0.02 if green else 0.0)      # +: yellow-green -> green
    if FAITHFUL_ALBEDO:                                 # keep the calibrated texture: identity hue / saturation
        sat, hue, val = 1.0, 0.5, float(rnd(0.97, 1.0))
    r0 = float(rnd(0.5, 0.6) if (red or has(("grape", "apple", "tomato", "pepper", "cherry", "olive"))) else
               rnd(0.72, 0.86) if baked else rnd(0.6, 0.74))
    sss_w = float(rnd(0.12, 0.3)) if juicy else (0.05 if not baked else 0.0)
    if FAITHFUL_ALBEDO:                                 # SSS blurs / washes the texture: keep it a hint
        sss_w = min(sss_w, 0.08)
        r0 = max(0.4, r0 - 0.12)                        # a little glossier: items read as food next to a glazed dish
    sss_w *= float(os.environ.get("SCAN_SSS", "1"))        # debug knob
    done = set()
    for m in obj.blender_obj.data.materials:
        if m is None or not m.use_nodes or m.name in done:
            continue
        done.add(m.name)
        nt, ln = m.node_tree.nodes, m.node_tree.links
        out = next((n for n in nt if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or \
            next((n for n in nt if n.type == "OUTPUT_MATERIAL"), None)
        if out is None:
            continue
        bsdf = next((n for n in nt if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:                                  # Sketchfab unlit: Emission / Transparent / Light Path
            tex = next((n for n in nt if n.type == "TEX_IMAGE"), None)
            if tex is None:
                continue
            alpha = tex.outputs["Alpha"].is_linked and not any(
                l.to_node.type == "MIX_SHADER" and l.to_socket.name == "Fac" for l in tex.outputs["Alpha"].links)
            for n in list(nt):
                if n.type in ("EMISSION", "BSDF_TRANSPARENT", "LIGHT_PATH", "MIX_SHADER"):
                    nt.remove(n)
            bsdf = nt.new("ShaderNodeBsdfPrincipled")
            ln.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            if alpha:
                ln.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            ln.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        def nd(kind, **inp):
            n = nt.new(kind)
            for k, v in inp.items():
                n.inputs[k].default_value = v
            return n

        def link(src, dst):
            ln.new(src, dst)

        if not bsdf.inputs["Metallic"].is_linked:
            bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.5 if not juicy else float(rnd(0.5, 0.65))
        bsdf.inputs["Specular Tint"].default_value = (1.0, 1.0, 1.0, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.0
        bc = bsdf.inputs["Base Color"]
        coord = nd("ShaderNodeTexCoord")
        mp = nd("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (s_obj, s_obj, s_obj)          # object space -> metres
        link(coord.outputs["Object"], mp.inputs["Vector"])

        def noise(scale, detail):
            n = nd("ShaderNodeTexNoise", Scale=float(scale), Detail=float(detail))
            link(mp.outputs["Vector"], n.inputs["Vector"])
            return n.outputs["Fac"]

        def remap(sock, lo, hi, a=0.0, b=1.0):
            n = nd("ShaderNodeMapRange", **{"From Min": a, "From Max": b, "To Min": lo, "To Max": hi})
            link(sock, n.inputs["Value"])
            return n.outputs["Result"]

        # --- albedo: saturation / value / hue, warm bake for bread, fine + patchy variation
        base_src = bc.links[0].from_socket if bc.is_linked else None
        if base_src is None:
            rgb = nd("ShaderNodeRGB")
            rgb.outputs[0].default_value = bc.default_value
            base_src = rgb.outputs[0]
        hs = nd("ShaderNodeHueSaturation", Hue=hue, Saturation=sat, Value=val)
        link(base_src, hs.inputs["Color"])
        col = hs.outputs["Color"]
        if baked and not FAITHFUL_ALBEDO:                   # pale bake -> golden-brown crust
            mw = nd("ShaderNodeMixRGB", Fac=1.0)
            mw.blend_type = "MULTIPLY"
            mw.inputs["Color2"].default_value = (1.0, float(rnd(0.86, 0.93)), float(rnd(0.68, 0.8)), 1.0)
            link(col, mw.inputs["Color1"])
            col = mw.outputs["Color"]
        var = nd("ShaderNodeMath")
        var.operation = "ADD"
        amp = 0.4 if FAITHFUL_ALBEDO else 1.0
        link(remap(noise(450.0, 6.0), -0.07 * amp, 0.07 * amp), var.inputs[0])             # fine grain, ~2 mm
        link(remap(noise(38.0, 3.0), -0.08 * amp, 0.08 * amp), var.inputs[1])              # blotches, ~3 cm
        one = nd("ShaderNodeMath")
        one.operation = "ADD"
        link(var.outputs[0], one.inputs[0])
        one.inputs[1].default_value = 1.0
        mx = nd("ShaderNodeMixRGB", Fac=1.0)
        mx.blend_type = "MULTIPLY"
        link(col, mx.inputs["Color1"])
        link(one.outputs[0], mx.inputs["Color2"])
        link(mx.outputs["Color"], bc)
        lum = nd("ShaderNodeRGBToBW")
        link(col, lum.inputs["Color"])

        # --- roughness: texture luminance (bright specks smoother, dark crevices rougher) + noise patches
        rs = bsdf.inputs["Roughness"]
        if rs.is_linked:                                    # glTF roughness map: keep its structure, compress the range
            r_in = rs.links[0].from_socket
            r_base = remap(r_in, max(0.3, r0 - 0.2), min(0.9, r0 + 0.25))
        else:
            r_base = remap(lum.outputs["Val"], min(0.95, r0 + 0.1), max(0.35, r0 - 0.1), 0.05, 0.75)
        rj = nd("ShaderNodeMath")
        rj.operation = "ADD"
        link(r_base, rj.inputs[0])
        link(remap(noise(95.0, 4.0), -0.12, 0.12), rj.inputs[1])
        rc = nd("ShaderNodeMath")
        rc.operation = "MAXIMUM"
        link(rj.outputs[0], rc.inputs[0])
        rc.inputs[1].default_value = 0.2
        link(rc.outputs[0], rs)

        # --- micro-bump from the texture luminance and a fine noise (on top of any normal map)
        h = nd("ShaderNodeMath")
        h.operation = "ADD"
        link(lum.outputs["Val"], h.inputs[0])
        link(remap(noise(700.0, 5.0), 0.0, 0.5), h.inputs[1])
        bump = nd("ShaderNodeBump", Strength=float(rnd(0.25, 0.5)) * (0.6 if FAITHFUL_ALBEDO else 1.0), Distance=0.0006)
        link(h.outputs[0], bump.inputs["Height"])
        nrm = bsdf.inputs["Normal"]
        if nrm.is_linked:
            link(nrm.links[0].from_socket, bump.inputs["Normal"])
        link(bump.outputs["Normal"], nrm)

        # --- translucency of fruit / vegetables
        if sss_w > 0:
            bsdf.inputs["Subsurface Weight"].default_value = sss_w
            bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.25) if not green else (0.6, 1.0, 0.3)
            bsdf.inputs["Subsurface Scale"].default_value = float(rnd(0.0025, 0.004)) / max(s_obj, 1e-6) * SCAN_SSS_SCALE_MODE


SCAN_SSS_SCALE_MODE = 1.0      # SSS radius is in object-space units: divide by the object scale to get millimetres


def pane_material(obj, tint, refl: float = 0.03) -> None:
    """A thin sheet of glass seen from above: transparent (slightly green-tinted) with a Fresnel mirror of the room.
    No refraction, and shadow rays pass (the floor below stays lit)."""
    mat = bproc.material.create("pane")
    nt, links = mat.nodes, mat.links
    for n in list(nt):
        if n.type != "OUTPUT_MATERIAL":
            nt.remove(n)
    out = next(n for n in nt if n.type == "OUTPUT_MATERIAL")
    tr = nt.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (*tint, 1.0)
    gl = nt.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.04
    fr = nt.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.5
    f = nt.new("ShaderNodeMath")
    f.operation = "ADD"
    links.new(fr.outputs["Fac"], f.inputs[0])
    f.inputs[1].default_value = float(refl)
    mx = nt.new("ShaderNodeMixShader")
    links.new(f.outputs[0], mx.inputs["Fac"])
    links.new(tr.outputs["BSDF"], mx.inputs[1])
    links.new(gl.outputs["BSDF"], mx.inputs[2])
    links.new(mx.outputs["Shader"], out.inputs["Surface"])
    obj.replace_materials(mat)


def build_rig(rig: dict) -> object:
    """The Nutrition5k capture rig seen from above: a glass pane in a thin black metal frame, a plywood strip with
    screws under the glass, a dark cross brace and a pale floor further down, and a white table all round (spec_hard.rig_look).
    Everything is positioned in the pane's frame (centre, yaw). Returns the pane (the surface the dish stands on)."""
    W, H = rig["pane"]
    fw = float(rig["frame_w"])
    cx, cy = rig["centre"]
    yaw = float(rig["yaw"])
    ca, sa = np.cos(yaw), np.sin(yaw)

    def box(sx, sy, z0, z1, x=0.0, y=0.0, rot=0.0):
        o = bproc.object.create_primitive("CUBE", scale=[sx / 2, sy / 2, (z1 - z0) / 2])
        o.persist_transformation_into_mesh()
        o.set_location([cx + ca * x - sa * y, cy + sa * x + ca * y, (z0 + z1) / 2])
        o.set_rotation_euler([0.0, 0.0, yaw + rot])
        return o

    fl = bproc.object.create_primitive("PLANE", scale=[4.0, 4.0, 1.0])
    fl.persist_transformation_into_mesh()
    fl.set_location([0.0, 0.0, -float(rig["floor_depth"])])
    laminate_material(fl, rig["floor"], 0.35)
    for ang, off, w_ in rig["braces"]:                       # the table's cross braces, dark, under the glass
        b = box(0.7, w_, -float(rig["floor_depth"]) * 0.5 - 0.01, -float(rig["floor_depth"]) * 0.5, x=off * W, y=0.0, rot=ang)
        flat_material(b, "brace", (0.07, 0.07, 0.075), 0.5)
    st = box(rig["strip_w"], H + 2 * fw, -0.022, -0.010, x=rig["strip_x"])
    slab_material(st, rig["strip"])
    for sgn_x in (-1, 1):
        for sgn_y in (-1, 1):
            sc = bproc.object.create_primitive("CYLINDER", scale=[0.0045, 0.0045, 0.0015])
            sc.persist_transformation_into_mesh()
            x_, y_ = rig["strip_x"] + sgn_x * rig["strip_w"] * 0.22, sgn_y * (H / 2 - 0.022)
            sc.set_location([cx + ca * x_ - sa * y_, cy + sa * x_ + ca * y_, -0.0105])
            sc.set_rotation_euler([0.0, 0.0, yaw])
            steel_material(sc, "screw", (0.32, 0.31, 0.3), 0.4)
    pane = box(W, H, -0.006, 0.0)
    pane_material(pane, rig["glass_tint"], rig["refl"])
    pane.blender_obj.visible_shadow = False
    for x_, y_, sx, sy in ((-(W + fw) / 2, 0, fw, H + 2 * fw), ((W + fw) / 2, 0, fw, H + 2 * fw),
                           (0, -(H + fw) / 2, W, fw), (0, (H + fw) / 2, W, fw)):
        bar = box(sx, sy, -0.03, float(rig["frame_h"]), x=x_, y=y_)
        flat_material(bar, "frame", rig["frame_color"], 0.45)
    ext = 3.0
    Wo, Ho = W + 2 * fw, H + 2 * fw
    for x_, y_, sx, sy in ((-(Wo / 2 + ext / 2), 0, ext, Ho + 2 * ext), ((Wo / 2 + ext / 2), 0, ext, Ho + 2 * ext),
                           (0, -(Ho / 2 + ext / 2), Wo, ext), (0, (Ho / 2 + ext / 2), Wo, ext)):
        sl = box(sx, sy, -0.03, 0.0, x=x_, y=y_)
        laminate_material(sl, rig["surround"], rig["surround_rough"], rig.get("wear"))
        sl.enable_rigidbody(False, collision_shape="BOX", collision_margin=0.0005)
        sl.blender_obj.visible_shadow = False         # light reaches the floor below the glass as it does in the room (the pane's aperture is small)
    return pane


def _scratch_col(col, k: float, add: float) -> list:
    """Colour of a scratch / metal mark on the glaze: grey-lightened body colour.  The +add is the same for every body
    colour, so on a dark plate it is a bright grey line (the s900010 'horizontal streaks'); in faithful mode the offset
    is proportional to the body luminance."""
    col = np.asarray(col, float)
    if FAITHFUL_ALBEDO:
        add = add * float(np.clip(col.mean() * 3.0, 0.15, 1.0))
    return (col * k + add).tolist()


def ceramic_material(obj, c: dict) -> None:
    """Glazed dish (all procedural, object space in metres): body colour with low-frequency glaze
    unevenness and optional stoneware speckle; outline-following rim patterns (thin lines, band, dashes);
    sauce smears and crumbs; micro-scratch wear (grey marks, rougher glaze); clear coat, a touch of
    translucency for porcelain. Square plates use the superellipse p-norm as their radius."""
    g = c.get("glaze") or {}
    mat = bproc.material.create("dish")
    N = _Nodes(mat)
    nt, links = N.nt, N.links
    bsdf = mat.get_the_one_node_with_type("BsdfPrincipled")
    col = np.asarray(c["color"], float)
    coord = nt.new("ShaderNodeTexCoord").outputs["Object"]
    sep = nt.new("ShaderNodeSeparateXYZ")
    links.new(coord, sep.inputs["Vector"])
    nrm = float(c.get("square") or 0.0) or 2.0
    if nrm == 2.0:
        comb = nt.new("ShaderNodeCombineXYZ")
        links.new(sep.outputs["X"], comb.inputs["X"])
        links.new(sep.outputs["Y"], comb.inputs["Y"])
        ln = nt.new("ShaderNodeVectorMath")
        ln.operation = "LENGTH"
        links.new(comb.outputs["Vector"], ln.inputs[0])
        rn = ln.outputs["Value"]
    else:
        ax = N.math("POWER", N.math("ABSOLUTE", sep.outputs["X"]), nrm)
        ay = N.math("POWER", N.math("ABSOLUTE", sep.outputs["Y"]), nrm)
        rn = N.math("POWER", N.math("ADD", ax, ay), 1.0 / nrm)
    Ro = float(c["R"] + c.get("rim_w", 0.0))
    d_edge = N.math("SUBTRACT", Ro, rn)                      # distance in from the outer rim edge (outline p-norm)
    theta = N.math("ARCTAN2", sep.outputs["Y"], sep.outputs["X"])

    def noise(scale, detail=3.0, seed=0.0, streak=0.0):
        n = N.node("ShaderNodeTexNoise", Scale=float(scale), Detail=float(detail))
        v = N.node("ShaderNodeMapping")
        v.inputs["Location"].default_value = (seed, seed * 0.7, seed * 0.3)
        if streak:                                           # wiped streaks: stretched along a random direction
            v.inputs["Rotation"].default_value = (0.0, 0.0, seed)
            v2 = N.node("ShaderNodeMapping")
            v2.inputs["Scale"].default_value = (1.0, float(streak), 1.0)
            links.new(coord, v.inputs["Vector"])
            links.new(v.outputs["Vector"], v2.inputs["Vector"])
            links.new(v2.outputs["Vector"], n.inputs["Vector"])
            return n.outputs["Fac"]
        links.new(coord, v.inputs["Vector"])
        links.new(v.outputs["Vector"], n.inputs["Vector"])
        return n.outputs["Fac"]

    unev = float(g.get("uneven", 0.0))
    colour = [*col, 1.0]
    out = N.mix(N.ramp(noise(35.0, 4.0), 0.3, 0.7), (col * (1 - unev)).tolist(), (col * (1 + unev)).tolist()) if unev else None
    if g.get("speckle"):
        sp = N.node("ShaderNodeTexNoise", Scale=900.0, Detail=2.0)
        links.new(coord, sp.inputs["Vector"])
        ramp = nt.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.62, 0.68
        ramp.color_ramp.elements[0].color = [1, 1, 1, 1]
        ramp.color_ramp.elements[1].color = [*(1 - g["speckle"] * np.array([0.7, 0.72, 0.75])), 1.0]
        links.new(sp.outputs["Fac"], ramp.inputs["Fac"])
        out = N.mix(1.0, out if out is not None else colour, ramp.outputs["Color"], "MULTIPLY")
    if out is None:
        out = colour
    rough = float(c["roughness"])

    # glaze thickens and yellows towards the rolled edge, slightly greyer where it is worn thin
    edge = N.ramp(d_edge, 0.0045, 0.0, 0.0, 1.0)
    out = N.mix(N.math("MULTIPLY", edge, float(np.random.uniform(0.1, 0.28))), out, (col * np.array([0.9, 0.88, 0.8])).tolist())
    # rim patterns
    pat = g.get("pattern") or ({"type": "band", "color": g["rim_color"], "w": max(Ro * (1 - g.get("rim_frac", 0.9)), 0.004), "soft": 0.001}
                               if g.get("rim_color") is not None else None)
    if pat and pat["type"] == "dots" and np.random.random() < 0.7:     # a ring of dots / dashes read as stylised: mostly plain
        pat = None
    if pat:
        w, soft = float(pat["w"]), float(pat.get("soft", 0.001))
        if pat["type"] == "band":
            m = N.ramp(d_edge, w, w + soft, 1.0, 0.0)
        elif pat["type"] == "lines":
            m = None
            for off in pat["off"]:
                li = N.ramp(N.math("ABSOLUTE", N.math("SUBTRACT", d_edge, float(off))), w / 2, w / 2 + soft, 1.0, 0.0)
                m = li if m is None else N.math("MAXIMUM", m, li)
        else:                                                # dashes: radial ticks around a ring
            ring = N.ramp(N.math("ABSOLUTE", N.math("SUBTRACT", d_edge, float(pat["off"]))), w, w + 0.0006, 1.0, 0.0)
            tick = N.ramp(N.math("SINE", N.math("MULTIPLY", theta, float(pat["k"]))), 0.25, 0.4)
            m = N.math("MULTIPLY", ring, tick)
        out = N.mix(m, out, [float(v) for v in pat["color"]])

    # sauce smears, wet and glossy
    for sm in g.get("smears", []):
        blob = N.ramp(noise(sm["scale"] * 0.5, 4.0, sm["seed"], streak=4.0), sm["thr"], sm["thr"] + 0.16)
        gate = N.ramp(rn, sm["gate"] * c["R"], sm["gate"] * c["R"] + 0.03)
        m = N.math("MULTIPLY", N.math("MULTIPLY", blob, gate), float(sm["alpha"]))
        out = N.mix(m, out, sm["color"])
        rough = N.mix(m, rough, 0.12)

    # a used plate: sauce wiped / smeared on the flat rim and edge (finger swipes along the rim), cutlery scuffs in the well
    rim_on = N.ramp(rn, c["R"] * 0.96, c["R"] * 1.01)
    if np.random.random() < 0.5:
        for _ in range(int(np.random.randint(1, 3))):
            sd = float(np.random.uniform(0, 100))
            blob = N.ramp(noise(float(np.random.uniform(45, 110)), 4.0, sd, streak=float(np.random.uniform(3, 7))),
                          float(np.random.uniform(0.52, 0.6)), float(np.random.uniform(0.66, 0.74)))
            m = N.math("MULTIPLY", N.math("MULTIPLY", blob, rim_on), float(np.random.uniform(0.25, 0.6)))
            out = N.mix(m, out, [float(v) for v in [(0.30, 0.13, 0.05), (0.45, 0.27, 0.09), (0.5, 0.42, 0.22), (0.36, 0.3, 0.22)][np.random.randint(4)]])
            rough = N.mix(m, rough, 0.1)
    if np.random.random() < 0.8:                          # grey metal marks: long arcs of fine lines, mostly in the well
        for sc_ in (np.random.uniform(70, 130), np.random.uniform(180, 260)):
            sm2 = N.node("ShaderNodeMapping")
            sm2.inputs["Rotation"].default_value = (0.0, 0.0, float(np.random.uniform(0, np.pi)))
            sm2.inputs["Scale"].default_value = (float(sc_), float(sc_ / np.random.uniform(8, 20)), float(sc_))
            links.new(coord, sm2.inputs["Vector"])
            vo2 = N.node("ShaderNodeTexVoronoi", Scale=1.0)
            vo2.feature = "DISTANCE_TO_EDGE"
            links.new(sm2.outputs["Vector"], vo2.inputs["Vector"])
            lines2 = N.ramp(vo2.outputs["Distance"], 0.0, 0.025, 1.0, 0.0)
            patch2 = N.ramp(noise(float(np.random.uniform(9, 20)), 2.0, float(np.random.uniform(0, 50))), 0.5, 0.7)
            sc2 = N.math("MULTIPLY", N.math("MULTIPLY", lines2, patch2), float(np.random.uniform(0.3, 0.8)))
            out = N.mix(N.math("MULTIPLY", sc2, 0.22 * (0.4 if FAITHFUL_ALBEDO else 1.0)), out, _scratch_col(col, 0.6, 0.12))
            rough = N.math("ADD", rough, N.math("MULTIPLY", sc2, 0.3), clamp=True)

    # greasy smudges and thumb prints: the clear coat gets rough where fingers have been
    coat_rough = float(g.get("coat_rough", 0.05))
    if g.get("smudge"):
        sm = N.math("MULTIPLY", N.ramp(noise(90.0, 4.0, 11.0, streak=3.0), 0.45, 0.7), float(g["smudge"]))
        coat_rough = N.math("ADD", coat_rough, N.math("MULTIPLY", sm, 0.18), clamp=True)
        out = N.mix(N.math("MULTIPLY", sm, 0.12), out, [0.7, 0.68, 0.6])
    for pr in g.get("prints", []):
        dx = N.math("SUBTRACT", sep.outputs["X"], pr["c"][0] * Ro * 0.92)
        dy = N.math("SUBTRACT", sep.outputs["Y"], pr["c"][1] * Ro * 0.92)
        cm = nt.new("ShaderNodeCombineXYZ")
        links.new(dx, cm.inputs["X"])
        links.new(dy, cm.inputs["Y"])
        ln2 = nt.new("ShaderNodeVectorMath")
        ln2.operation = "LENGTH"
        links.new(cm.outputs["Vector"], ln2.inputs[0])
        dd = N.math("ADD", ln2.outputs["Value"], N.math("MULTIPLY", noise(300.0, 2.0, pr["seed"]), 0.0012))
        ridges = N.ramp(N.math("SINE", N.math("MULTIPLY", dd, 2 * np.pi / 0.00075)), -0.2, 0.5)
        gate = N.ramp(dd, pr["r"], pr["r"] * 0.45)
        pm = N.math("MULTIPLY", ridges, gate)
        coat_rough = N.math("ADD", coat_rough, N.math("MULTIPLY", pm, 0.4), clamp=True)
        rough = N.math("ADD", rough, N.math("MULTIPLY", pm, 0.15), clamp=True)

    # a few crumbs
    cr = g.get("crumbs")
    if cr:
        vo = N.node("ShaderNodeTexVoronoi", Scale=55.0, Randomness=1.0)
        vo.feature = "F1"
        vm = N.node("ShaderNodeMapping")
        vm.inputs["Location"].default_value = (cr["seed"], cr["seed"] * 0.4, 0.0)
        links.new(coord, vm.inputs["Vector"])
        links.new(vm.outputs["Vector"], vo.inputs["Vector"])
        dots = N.ramp(vo.outputs["Distance"], 0.1, 0.17, 1.0, 0.0)
        cluster = N.ramp(noise(7.0, 2.0, cr["seed"]), 0.66 - 0.06 * cr["density"], 0.72)
        inside = N.ramp(rn, c["R"] * 1.02, c["R"] * 0.98, 0.0, 1.0)
        if cr.get("rim"):                                    # crumbs that rolled out to the flat rim
            inside = N.ramp(rn, c["R"] * 0.7, c["R"] * 0.85, 0.0, 1.0)
        m = N.math("MULTIPLY", N.math("MULTIPLY", dots, cluster), inside)
        out = N.mix(m, out, cr["color"])
        rough = N.mix(m, rough, 0.7)

    # micro-scratches (grey, rougher): thin Voronoi cell edges, stretched and rotated, in patches
    wear = float(g.get("wear", 0.0))
    if wear > 0:
        sm_ = N.node("ShaderNodeMapping")
        rot = np.random.uniform(0, np.pi)
        sm_.inputs["Rotation"].default_value = (0.0, 0.0, rot)
        sm_.inputs["Scale"].default_value = (260.0, 14.0, 260.0)
        links.new(coord, sm_.inputs["Vector"])
        vo = N.node("ShaderNodeTexVoronoi", Scale=1.0)
        vo.feature = "DISTANCE_TO_EDGE"
        links.new(sm_.outputs["Vector"], vo.inputs["Vector"])
        lines = N.ramp(vo.outputs["Distance"], 0.0, 0.03, 1.0, 0.0)
        patch = N.ramp(noise(14.0, 2.0, 3.0), 0.45, 0.65)
        sc = N.math("MULTIPLY", N.math("MULTIPLY", lines, patch), wear)
        out = N.mix(N.math("MULTIPLY", sc, 0.3 * (0.4 if FAITHFUL_ALBEDO else 1.0)), out, _scratch_col(col, 0.8, 0.12))
        rough = N.math("ADD", rough, N.math("MULTIPLY", sc, 0.4), clamp=True)
        hz = N.math("MULTIPLY", noise(260.0, 2.0), 0.18 * wear)            # fine haze in the glaze
        rough = N.math("ADD", rough, hz, clamp=True)

    links.new(out, bsdf.inputs["Base Color"])
    bump = N.node("ShaderNodeBump", Strength=0.08, Distance=0.0004)      # glaze orange-peel: reflections are not perfect mirrors
    links.new(noise(350.0, 3.0, 5.0), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if isinstance(rough, float):
        bsdf.inputs["Roughness"].default_value = rough
    else:
        links.new(rough, bsdf.inputs["Roughness"])
    bsdf.inputs["Coat Weight"].default_value = float(g.get("coat", 0.8))
    if isinstance(coat_rough, float):
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    else:
        links.new(coat_rough, bsdf.inputs["Coat Roughness"])
    bsdf.inputs["Subsurface Weight"].default_value = float(g.get("sss", 0.0))
    bsdf.inputs["Subsurface Scale"].default_value = 0.002
    obj.replace_materials(mat)


def hidden_occluder(obj) -> None:
    """Casts shadows but is invisible to the camera, reflections and bounce light (hand, window frame)."""
    b = obj.blender_obj
    b.visible_camera = b.visible_glossy = b.visible_diffuse = b.visible_transmission = b.visible_volume_scatter = False
    b.visible_shadow = True


def add_hard_light(L: dict, poses=None) -> None:
    """The hard key of synth.spec_hard.lighting: a sun lamp (window / ceiling spot), optionally broken by a window
    frame or blinds (hidden occluders between it and the table), and a hand / phone shadow over part of the table."""
    sun = L.get("sun")
    d = np.asarray(sun["dir"] if sun else [0.0, 0.0, 1.0], float)
    if sun:
        lt = bproc.types.Light()
        lt.set_type("SUN")
        lt.set_rotation_mat(bproc.camera.rotation_from_forward_vec(-d))
        lt.set_energy(sun["strength"])
        lt.blender_obj.data.angle = float(np.deg2rad(sun["angle_deg"]))
        lt.set_color(sun["color"])
        g = sun.get("gobo")
        if g:
            rot = bproc.camera.rotation_from_forward_vec(-d)           # columns: right, up, towards the light
            right, up = rot[:, 0], rot[:, 1]
            centre = d * g["dist"] + right * g["off"][0] + up * g["off"][1]
            span, bar = 1.6, 0.025
            parts = []
            if g["kind"] == "mullion":                                 # frame: a few bars each way
                for k in range(g["bars"][0]):
                    u = (k + 1) / (g["bars"][0] + 1) - 0.5
                    parts.append((centre + right * u * span * 0.9, (bar, span, bar)))
                for k in range(g["bars"][1]):
                    u = (k + 1) / (g["bars"][1] + 1) - 0.5
                    parts.append((centre + up * u * span * 0.9, (span, bar, bar)))
                parts.append((centre + right * span * 0.5, (0.07, span, bar)))
                parts.append((centre - up * span * 0.5, (span, 0.07, bar)))
            else:                                                      # blinds: parallel slats
                for k in range(-int(span / g["pitch"] / 2), int(span / g["pitch"] / 2) + 1):
                    parts.append((centre + up * k * g["pitch"], (span, g["pitch"] * 0.45, 0.004)))
            R3 = np.eye(4)
            R3[:3, :3] = rot
            ang = g["rot"]
            for pos, (sx, sy, sz) in parts:
                o = bproc.object.create_primitive("CUBE", scale=[sx / 2, sy / 2, sz / 2])
                o.persist_transformation_into_mesh()
                M = np.eye(4)
                M[:3, :3] = rot @ np.array([[np.cos(ang), -np.sin(ang), 0], [np.sin(ang), np.cos(ang), 0], [0, 0, 1]])
                M[:3, 3] = pos
                o.set_local2world_mat(M)
                hidden_occluder(o)
    h = L.get("hand")
    if h:
        sx, sy, sz = h["size"]
        o = bproc.object.create_primitive("SPHERE", scale=[sx, sy, sz])
        o.persist_transformation_into_mesh()
        hidden_occluder(o)
        ph = None
        if h.get("phone"):
            ph = bproc.object.create_primitive("CUBE", scale=[0.036, 0.075, 0.004])
            ph.persist_transformation_into_mesh()
            hidden_occluder(ph)
        hd = np.asarray(h["dir"], float)
        for i, T in enumerate(poses or [np.eye(4)]):         # keyframed: the hand follows the camera round the dish
            az = np.arctan2(T[1, 3], T[0, 3]) + h["dth"]
            pos = np.array([h["r"] * np.cos(az), h["r"] * np.sin(az), 0.0]) + h["t"] * hd
            o.set_location(pos, frame=i)
            o.set_rotation_euler([0.0, 0.0, h["yaw"] + 0.3 * np.sin(1.3 * i)], frame=i)
            if ph is not None:
                ph.set_location(pos + [0.05 * np.cos(h["yaw"] + 1.2), 0.05 * np.sin(h["yaw"] + 1.2), 0.03], frame=i)
                ph.set_rotation_euler([0.1, 0.0, h["yaw"] + 0.6], frame=i)


def leaf_uvs(obj, grid: tuple[int, int]) -> None:
    """UVs for the salad sheets (synth.geometry.salad_sheets: per leaf an n_u x n_v vertex grid,
    in order), u along the midrib, v across; cloth and solidify keep them."""
    me = obj.get_mesh()
    n_u, n_v = grid
    per = n_u * n_v
    uv = me.uv_layers.new(name="leaf")
    loops_v = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", loops_v)
    k = loops_v % per
    co = np.stack([(k // n_v) / (n_u - 1), (k % n_v) / (n_v - 1)], 1).astype(np.float32)
    uv.data.foreach_set("uv", co.ravel())


def leaf_material(obj, name: str, color, roughness: float) -> None:
    """A leaf: pale midrib and lateral veins from the UVs, darker / yellowed margin, mottling,
    waxy sheen, and light through the leaf (translucency)."""
    mat = bproc.material.create(name)
    nt, links = mat.nodes, mat.links
    bsdf = mat.get_the_one_node_with_type("BsdfPrincipled")
    out = mat.get_the_one_node_with_type("OutputMaterial")
    c = np.asarray(color, float)
    uv = nt.new("ShaderNodeUVMap")
    uv.uv_map = "leaf"
    sep = nt.new("ShaderNodeSeparateXYZ")
    links.new(uv.outputs["UV"], sep.inputs["Vector"])

    def math(op, a, b=None):
        n = nt.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                links.new(v, n.inputs[i])
        return n.outputs[0]

    across = math("ABSOLUTE", math("SUBTRACT", sep.outputs["Y"], 0.5))            # 0 at midrib, 0.5 at edge
    mottle = nt.new("ShaderNodeTexNoise")
    mottle.inputs["Scale"].default_value = 6.0
    links.new(uv.outputs["UV"], mottle.inputs["Vector"])
    wob = nt.new("ShaderNodeTexNoise")                                               # irregular veins
    wob.inputs["Scale"].default_value = 3.0
    links.new(uv.outputs["UV"], wob.inputs["Vector"])
    # soft midrib, fading towards the tip
    midrib = math("MULTIPLY", math("SUBTRACT", 1.0, math("MINIMUM", math("MULTIPLY", across, 22.0), 1.0)),
                  math("SUBTRACT", 1.0, math("MULTIPLY", sep.outputs["X"], 0.6)))
    # lateral veins from the midrib towards the margin: lines of u - 0.6 * across = const, wobbly,
    # faint, gone before the edge
    phase = math("ADD", math("SUBTRACT", sep.outputs["X"], math("MULTIPLY", across, 0.6)),
                 math("MULTIPLY", wob.outputs["Fac"], 0.15))
    d = math("ABSOLUTE", math("SUBTRACT", math("FRACT", math("MULTIPLY", phase, 6.0)), 0.5))
    veins = math("MULTIPLY", math("SUBTRACT", 1.0, math("MINIMUM", math("MULTIPLY", d, 14.0), 1.0)),
                 math("SUBTRACT", 1.0, math("MINIMUM", math("MULTIPLY", across, 2.4), 1.0)))
    vein = math("MAXIMUM", math("MULTIPLY", midrib, 0.7), math("MULTIPLY", veins, 0.3))
    edge = math("MULTIPLY", math("MINIMUM", math("MAXIMUM", math("MULTIPLY", math("SUBTRACT", across, 0.38), 6.0), 0.0), 1.0),
                mottle.outputs["Fac"])

    base = nt.new("ShaderNodeMixRGB")
    links.new(mottle.outputs["Fac"], base.inputs["Fac"])
    base.inputs["Color1"].default_value = [*(c * 0.75).clip(0, 1), 1]
    base.inputs["Color2"].default_value = [*(c * 1.15).clip(0, 1), 1]
    edged = nt.new("ShaderNodeMixRGB")
    links.new(edge, edged.inputs["Fac"])
    links.new(base.outputs["Color"], edged.inputs["Color1"])
    edged.inputs["Color2"].default_value = [*(c * np.array([1.1, 1.05, 0.7]) + [0.03, 0.03, 0]).clip(0, 1), 1]
    veined = nt.new("ShaderNodeMixRGB")
    links.new(vein, veined.inputs["Fac"])
    links.new(edged.outputs["Color"], veined.inputs["Color1"])
    veined.inputs["Color2"].default_value = [*(c * 0.7 + 0.22).clip(0, 1), 1]
    links.new(veined.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Coat Weight"].default_value = 0.15                                   # waxy cuticle
    bump = nt.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    links.new(vein, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    trans = nt.new("ShaderNodeBsdfTranslucent")
    links.new(veined.outputs["Color"], trans.inputs["Color"])
    mix = nt.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.3
    links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    links.new(trans.outputs["BSDF"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])
    obj.replace_materials(mat)


def _ellipsoid(n_u: int = 10, n_v: int = 6):
    th, ph = np.linspace(0, 2 * np.pi, n_u, endpoint=False), np.linspace(0, np.pi, n_v + 1)[1:-1]
    V = [[0, 0, 1]] + [[np.sin(p) * np.cos(t), np.sin(p) * np.sin(t), np.cos(p)] for p in ph for t in th] + [[0, 0, -1]]
    F = [[0, 1 + j, 1 + (j + 1) % n_u] for j in range(n_u)]
    for i in range(len(ph) - 1):
        a, b = 1 + i * n_u, 1 + (i + 1) * n_u
        F += [[a + j, b + j, b + (j + 1) % n_u, a + (j + 1) % n_u] for j in range(n_u)]
    last = len(V) - 1
    a = 1 + (len(ph) - 1) * n_u
    F += [[a + j, last, a + (j + 1) % n_u] for j in range(n_u)]
    return np.asarray(V, float), F


def piece_mesh(shape: str, size_mm, rng: np.random.Generator):
    """One small food piece (unit-free, scaled to size_mm L x W x H), lying in its local XY plane."""
    L, W, H = np.asarray(size_mm, float) / 2000.0          # half extents in metres
    if shape == "cube":
        V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
        V += rng.normal(0, 0.12, V.shape)                    # hand-diced
        F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        return V * [L, W, H], F
    if shape in ("noodle", "penne"):                          # a tube along a wavy (noodle) or straight path
        n_a, n_r = (28, 6) if shape == "noodle" else (6, 10)
        x = np.linspace(-L, L, n_a)
        if shape == "noodle":
            y = 0.25 * L * np.sin(rng.uniform(1.5, 3.5) * np.pi * x / L + rng.uniform(0, 6))
            z = 0.06 * L * np.sin(rng.uniform(1, 2) * np.pi * x / L + rng.uniform(0, 6))
        else:
            y, z = np.zeros(n_a), np.zeros(n_a)
        path = np.stack([x, y, z], 1)
        tang = np.gradient(path, axis=0)
        tang /= np.linalg.norm(tang, axis=1, keepdims=True)
        nrm = np.cross(tang, [0.0, 0.0, 1.0])
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        bin_ = np.cross(tang, nrm)
        r = H
        V = [path[i] + r * (np.cos(b) * nrm[i] + np.sin(b) * bin_[i])
             for i in range(n_a) for b in 2 * np.pi * np.arange(n_r) / n_r]
        if shape == "penne":                                  # angled cut ends
            V = np.asarray(V)
            V[:, 0] += np.where(np.abs(V[:, 0]) > 0.9 * L, 0.6 * r * np.sign(V[:, 0]) * V[:, 2] / r, 0.0)
        F = [[i * n_r + j, (i + 1) * n_r + j, (i + 1) * n_r + (j + 1) % n_r, i * n_r + (j + 1) % n_r]
             for i in range(n_a - 1) for j in range(n_r)]
        return np.asarray(V, float), F
    if shape == "cluster":                                    # granola: a lumpy clump
        V, F = _ellipsoid(12, 8)
        V = V * (1 + rng.normal(0, 0.22, (len(V), 1))) * [L, W, H]
        return V, F
    if shape == "chunk":                                      # a rounded piece of meat / vegetable
        V, F = _ellipsoid(12, 8)
        V = V * (1 + rng.normal(0, 0.08, (len(V), 1))) * [L, W, H]
        return V, F
    if shape == "macaroni":                                   # a curved tube (elbow), open ends
        n_a, n_r = 10, 8
        R, r = L * 0.9, H
        V, F = [], []
        for i in range(n_a):
            a = -1.0 + 2.0 * i / (n_a - 1)                    # arc angle, radians
            ctr = np.array([R * np.sin(a), R * (1 - np.cos(a)) - 0.4 * R, 0.0])
            nrm = np.array([-np.sin(a), np.cos(a), 0.0])
            for j in range(n_r):
                b = 2 * np.pi * j / n_r
                V.append(ctr + r * (np.cos(b) * nrm + np.sin(b) * np.array([0.0, 0.0, 1.0])))
        for i in range(n_a - 1):
            for j in range(n_r):
                F.append([i * n_r + j, (i + 1) * n_r + j, (i + 1) * n_r + (j + 1) % n_r, i * n_r + (j + 1) % n_r])
        return np.asarray(V, float), F
    V, F = _ellipsoid()
    V = V * [L, W, H]
    if shape == "rice":                                       # taper the ends
        V[:, 1:] *= np.sqrt(np.clip(1 - (V[:, :1] / L) ** 2, 0.15, 1)) ** 0.3
    elif shape == "bean":                                     # kidney: bend
        V[:, 1] += 0.35 * W * (V[:, 0] / L) ** 2
    elif shape in ("flake", "lentil", "quinoa"):              # irregular outline
        V[:, :2] *= 1 + rng.normal(0, 0.08, (len(V), 1))
    return V, F


def scatter_pieces(obj, it: dict, seed: int) -> int:
    """Real grains / flakes / beans (synth.looks.PIECES) scattered over the upward-facing surface
    of a settled food with geometry nodes and realised into its mesh, so they carry the item's
    label in every pass. Pieces are sunk part-way into the surface and randomly turned.
    Returns the number of piece kinds added."""
    specs = it.get("pieces") or []
    if not specs:
        return 0
    rng = np.random.default_rng(seed)
    tree = bpy.data.node_groups.new(f"pieces_{it['id']}", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nt, links = tree.nodes, tree.links
    gin, gout = nt.new("NodeGroupInput"), nt.new("NodeGroupOutput")
    join = nt.new("GeometryNodeJoinGeometry")
    links.new(gin.outputs[0], join.inputs[0])
    normal = nt.new("GeometryNodeInputNormal")
    nz = nt.new("ShaderNodeSeparateXYZ")
    links.new(normal.outputs[0], nz.inputs[0])
    up = nt.new("FunctionNodeCompare")
    up.data_type, up.operation = "FLOAT", "GREATER_THAN"
    links.new(nz.outputs["Z"], up.inputs[0])
    up.inputs[1].default_value = 0.3
    for k, (shape, density, size, colour, sink) in enumerate(specs):
        V, F = piece_mesh(shape, size, rng)
        me = bpy.data.meshes.new(f"piece_{it['id']}_{k}")
        me.from_pydata(V.tolist(), [], F)
        me.validate()
        for p in me.polygons:
            p.use_smooth = True
        src = bpy.data.objects.new(f"piece_{it['id']}_{k}", me)
        bpy.context.scene.collection.objects.link(src)
        src.hide_render = True
        src.hide_viewport = True
        # pieces of the food itself (rice grains, flakes, macaroni) are a little paler, glossier and
        # more translucent than the paste between them, so each grain reads against its neighbours
        own = colour is None
        grainy = shape in ("rice", "quinoa") and own
        # cooked rice is warm off-white (never blue-white): the cool room light plus a 1.12 gain read as sprinkles
        warm = np.array([1.14, 1.07, 0.9]) if grainy else np.array([1.12, 1.12, 1.12])
        rgb = np.clip(np.asarray(it.get("color") or [0.7, 0.6, 0.4]) * warm, 0, 1) if own else np.asarray(colour)
        m = bpy.data.materials.new(f"piece_{it['id']}_{k}")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = [*rgb, 1.0]
        b.inputs["Roughness"].default_value = (0.5 if grainy else 0.35) if own else 0.45
        b.inputs["Subsurface Weight"].default_value = (0.3 if grainy else 0.5) if own else 0.2
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.85, 0.65) if grainy else (1.0, 0.8, 0.6)
        b.inputs["Subsurface Scale"].default_value = 0.0015 if grainy else 0.0015      # light travels between grains: soft, translucent
        b.inputs["Coat Weight"].default_value = (0.05 if grainy else 0.15) if own else 0.0
        me.materials.append(m)
        dist = nt.new("GeometryNodeDistributePointsOnFaces")
        dist.distribute_method = "RANDOM"
        links.new(gin.outputs[0], dist.inputs["Mesh"])
        links.new(up.outputs[0], dist.inputs["Selection"])
        dist.inputs["Density"].default_value = float(density) * (1.5 if grainy else 1.0)
        if grainy:                         # grains stick in clumps: density follows a low-frequency field, gaps between
            pos = nt.new("GeometryNodeInputPosition")
            cn = nt.new("ShaderNodeTexNoise")
            cn.inputs["Scale"].default_value = float(rng.uniform(55, 85))
            cn.inputs["Detail"].default_value = 2.0
            links.new(pos.outputs[0], cn.inputs["Vector"])
            cm = nt.new("ShaderNodeMapRange")
            cm.interpolation_type = "SMOOTHSTEP"
            cm.inputs["From Min"].default_value, cm.inputs["From Max"].default_value = 0.38, 0.58
            cm.inputs["To Min"].default_value, cm.inputs["To Max"].default_value = 0.5, 1.0
            links.new(cn.outputs["Fac"], cm.inputs["Value"])
            dm = nt.new("ShaderNodeMath")
            dm.operation = "MULTIPLY"
            links.new(cm.outputs["Result"], dm.inputs[0])
            dm.inputs[1].default_value = float(density) * 1.5
            links.new(dm.outputs[0], dist.inputs["Density"])
        dist.inputs["Seed"].default_value = int(rng.integers(1 << 20))
        info = nt.new("GeometryNodeObjectInfo")
        info.inputs["Object"].default_value = src
        info.inputs["As Instance"].default_value = True
        inst = nt.new("GeometryNodeInstanceOnPoints")
        links.new(dist.outputs["Points"], inst.inputs["Points"])
        links.new(info.outputs["Geometry"], inst.inputs["Instance"])
        links.new(dist.outputs["Rotation"], inst.inputs["Rotation"])           # local Z = surface normal
        sc = nt.new("FunctionNodeRandomValue")
        sc.data_type = "FLOAT"
        sc.inputs[2].default_value, sc.inputs[3].default_value = (1.1, 1.45) if grainy else (0.8, 1.2)   # Min, Max (float)
        sc.inputs["Seed"].default_value = int(rng.integers(1 << 20))
        links.new(sc.outputs[1], inst.inputs["Scale"])
        rot = nt.new("GeometryNodeRotateInstances")
        rv = nt.new("FunctionNodeRandomValue")
        rv.data_type = "FLOAT_VECTOR"
        rv.inputs[0].default_value = (-0.35, -0.35, 0.0)
        rv.inputs[1].default_value = (0.35, 0.35, 2 * np.pi)
        rv.inputs["Seed"].default_value = int(rng.integers(1 << 20))
        links.new(inst.outputs["Instances"], rot.inputs["Instances"])
        if grainy:                         # neighbours share an orientation (field-coherent yaw), a little jitter
            rv.inputs[0].default_value = (-0.3, -0.3, -0.5)
            rv.inputs[1].default_value = (0.3, 0.3, 0.5)
            yn = nt.new("ShaderNodeTexNoise")
            yn.inputs["Scale"].default_value = float(rng.uniform(40, 60))
            yn.inputs["Detail"].default_value = 1.0
            links.new(pos.outputs[0], yn.inputs["Vector"])
            yaw = nt.new("ShaderNodeMath")
            yaw.operation = "MULTIPLY"
            links.new(yn.outputs["Fac"], yaw.inputs[0])
            yaw.inputs[1].default_value = 14.0
            cx = nt.new("ShaderNodeCombineXYZ")
            links.new(yaw.outputs[0], cx.inputs["Z"])
            va = nt.new("ShaderNodeVectorMath")
            va.operation = "ADD"
            links.new(rv.outputs[0], va.inputs[0])
            links.new(cx.outputs[0], va.inputs[1])
            links.new(va.outputs[0], rot.inputs["Rotation"])
        else:
            links.new(rv.outputs[0], rot.inputs["Rotation"])
        rot.inputs["Local Space"].default_value = True
        tr = nt.new("GeometryNodeTranslateInstances")
        links.new(rot.outputs["Instances"], tr.inputs["Instances"])
        tr.inputs["Translation"].default_value = (0.0, 0.0, -float(sink) * size[2] / 1000.0)
        tr.inputs["Local Space"].default_value = True
        links.new(tr.outputs["Instances"], join.inputs[0])
    real = nt.new("GeometryNodeRealizeInstances")
    links.new(join.outputs[0], real.inputs[0])
    links.new(real.outputs[0], gout.inputs[0])
    mod = obj.blender_obj.modifiers.new("pieces", "NODES")
    mod.node_group = tree
    return len(specs)


def _blur(a: np.ndarray, sigma_px: float) -> np.ndarray:
    """Gaussian blur by FFT (no scipy under Blender's python)."""
    fy = np.fft.fftfreq(a.shape[0])[:, None]
    fx = np.fft.rfftfreq(a.shape[1])[None, :]
    k = np.exp(-2 * (np.pi * sigma_px) ** 2 * (fx ** 2 + fy ** 2))
    return np.fft.irfft2(np.fft.rfft2(a) * k, s=a.shape)


def contact_film(o, it: dict, bvh, plate_rgb, seed: int, cell: float = 0.0015) -> int:
    """Thin glossy sauce film / smear / drips where a soft food meets the plate, so the edge is not a
    clean cut: a height-field skin (< 1 mm) spreading beyond the food's footprint, irregular
    (noise + a few drips), merged into the food's own mesh (labels stay correct). The vertex
    attribute "film" (0 body, else opacity 0.02..1) drives food_material: the thin rim tints
    towards the plate colour and is glossy. Returns the number of film vertices."""
    spec = (it.get("look") or {}).get("film")
    if not spec or bvh is None:
        return 0
    reach, n_drips = spec
    rng = np.random.default_rng(seed)
    me = o.blender_obj.data
    mw = np.array(o.blender_obj.matrix_world, float)
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    P = co.reshape(n, 3).astype(float) @ mw[:3, :3].T + mw[:3, 3]
    sub = P[:: max(1, n // 6000)]
    pz = np.full(len(sub), np.nan)
    for i, p in enumerate(sub):                     # plate height under each vertex
        hit = bvh.ray_cast((p[0], p[1], p[2] + 0.05), (0.0, 0.0, -1.0), 0.2)
        if hit[0] is not None:
            pz[i] = hit[0][2]
    low = np.isfinite(pz) & (sub[:, 2] - pz < 0.006)
    if low.sum() < 30:
        return 0
    foot = sub[low]
    z0 = float(np.nanmedian(pz[low]))
    lo, hi = P[:, :2].min(0) - 0.045, P[:, :2].max(0) + 0.045
    nx, ny = (np.ceil((hi - lo) / cell)).astype(int)
    if nx * ny > 400 * 400:
        return 0
    occ = np.zeros((ny, nx))
    ij = np.floor((P[P[:, 2] < z0 + 0.006][:, :2] - lo) / cell).astype(int)
    occ[ij[:, 1], ij[:, 0]] = 1.0
    occ = (_blur(occ, 1.5) > 0.04).astype(float)     # close the vertex gaps -> footprint
    sig = max(1.5, reach / cell * rng.uniform(0.7, 1.3))
    B = _blur(occ, sig)
    yy, xx = np.mgrid[0:ny, 0:nx]
    for _ in range(int(n_drips)):                    # drips / runs: elongated blobs reaching out of the edge
        ang = rng.uniform(0, 2 * np.pi)
        edge = np.argwhere(occ > 0.5)
        c = edge[rng.integers(len(edge))].astype(float)
        c += np.array([np.sin(ang), np.cos(ang)]) * rng.uniform(1.5, 3.5) * sig
        L, Wd = rng.uniform(1.2, 2.4) * sig, rng.uniform(0.5, 0.9) * sig
        dy, dx = yy - c[0], xx - c[1]
        u, v = dx * np.cos(ang) + dy * np.sin(ang), -dx * np.sin(ang) + dy * np.cos(ang)
        B = np.maximum(B, 0.55 * np.exp(-(u / L) ** 2 - (v / Wd) ** 2))
    noise = _blur(rng.standard_normal((ny, nx)), sig)
    noise /= max(noise.std(), 1e-9)
    thr = np.clip(0.2 + 0.07 * noise, 0.08, 0.4)
    a = np.clip((B - thr) / (0.5 - thr), 0.0, 1.0)  # 0 outside .. 1 at / inside the food edge
    keep = (B > thr) & (B < 0.985)
    cells_ = keep[:-1, :-1] | keep[1:, :-1] | keep[:-1, 1:] | keep[1:, 1:]
    if cells_.sum() < 20:
        return 0
    need = np.zeros((ny, nx), bool)                  # plate height at the grid points, by ray casting
    need[:-1, :-1] |= cells_
    need[1:, :-1] |= cells_
    need[:-1, 1:] |= cells_
    need[1:, 1:] |= cells_
    vz = np.full((ny, nx), np.nan)
    for j, i in np.argwhere(need):
        x, y = lo[0] + (i + 0.5) * cell, lo[1] + (j + 0.5) * cell
        hit = bvh.ray_cast((x, y, z0 + 0.03), (0.0, 0.0, -1.0), 0.08)
        if hit[0] is not None and abs(hit[0][2] - z0) < 0.006 and hit[1][2] > 0.9:
            vz[j, i] = hit[0][2]
    ok = np.isfinite(vz)
    cells_ &= ok[:-1, :-1] & ok[1:, :-1] & ok[:-1, 1:] & ok[1:, 1:]
    if cells_.sum() < 20:
        return 0
    hmax = rng.uniform(0.0004, 0.0009)
    h = hmax * np.sqrt(a)
    used = np.zeros((ny, nx), bool)
    used[:-1, :-1] |= cells_
    used[1:, :-1] |= cells_
    used[:-1, 1:] |= cells_
    used[1:, 1:] |= cells_
    used &= ok
    idx = -np.ones((ny, nx), int)
    vid = np.argwhere(used)
    idx[used] = np.arange(len(vid))
    wx = lo[0] + (vid[:, 1] + 0.5) * cell
    wy = lo[1] + (vid[:, 0] + 0.5) * cell
    wz = vz[used] + 0.0002 + h[used]
    Wv = np.stack([wx, wy, wz], 1)
    inv = np.linalg.inv(mw)
    Lv = Wv @ inv[:3, :3].T + inv[:3, 3]
    film = np.clip(0.02 + 0.98 * a[used], 0.02, 1.0)
    bm = bmesh.new()
    bm.from_mesh(me)
    layer = bm.verts.layers.float.get("film") or bm.verts.layers.float.new("film")
    bvs = []
    for p, f in zip(Lv, film):
        v = bm.verts.new(p.tolist())
        v[layer] = float(f)
        bvs.append(v)
    for j, i in np.argwhere(cells_):
        q = [idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]]
        if min(q) < 0:
            continue
        try:
            bm.faces.new([bvs[k] for k in q]).smooth = True
        except ValueError:
            pass
    bm.to_mesh(me)
    bm.free()
    me.update()
    mat = o.blender_obj.active_material
    for node in (mat.node_tree.nodes if mat else []):
        if node.name == "film_plate":
            node.outputs[0].default_value = (*np.clip(plate_rgb, 0.05, 1.0), 1.0)
    return len(Lv)


def add_relief(o, it: dict, seed: int) -> bool:
    """Geometric breakup of the settled soft surface (silhouette, self-shadowing): subdivide, then push
    upward-facing vertices along their normal by lumps / the photo height map (synth.looks relief_mm)."""
    L = it.get("look") or {}
    amp = float(L.get("relief_mm", 0.0)) / 1000.0
    n_smooth = int(L.get("smooth_iter", 0))
    if it.get("geom_baked"):          # synth.mpm baked the meso geometry (and the relaxation) into the mesh: sub-mm detail only
        n_smooth, amp = 0, 0.45 * amp
    if amp <= 0 and n_smooth <= 0:
        return False
    rng = np.random.default_rng(seed)
    nface = len(o.blender_obj.data.polygons)
    level = 1 if nface < 150000 else 0
    tree = bpy.data.node_groups.new(f"relief_{it['id']}", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nt, links = tree.nodes, tree.links
    gin, gout = nt.new("NodeGroupInput"), nt.new("NodeGroupOutput")
    src = gin.outputs[0]
    if n_smooth:         # marching-cubes terraces read as brush strokes under a glossy coat: relax the top surface
        pos0, nrm0 = nt.new("GeometryNodeInputPosition"), nt.new("GeometryNodeInputNormal")
        nz0 = nt.new("ShaderNodeSeparateXYZ")
        links.new(nrm0.outputs[0], nz0.inputs[0])
        topsel = nt.new("FunctionNodeCompare")
        topsel.data_type, topsel.operation = "FLOAT", "GREATER_THAN"
        links.new(nz0.outputs["Z"], topsel.inputs[0])
        topsel.inputs[1].default_value = 0.35
        blur = nt.new("GeometryNodeBlurAttribute")
        blur.data_type = "FLOAT_VECTOR"
        links.new(pos0.outputs[0], blur.inputs["Value"])
        blur.inputs["Iterations"].default_value = n_smooth
        blur.inputs["Weight"].default_value = 1.0
        sp0 = nt.new("GeometryNodeSetPosition")
        links.new(src, sp0.inputs["Geometry"])
        links.new(topsel.outputs[0], sp0.inputs["Selection"])
        links.new(blur.outputs["Value"], sp0.inputs["Position"])
        src = sp0.outputs[0]
    if amp <= 0:
        links.new(src, gout.inputs[0])
        mod = o.blender_obj.modifiers.new("relief", "NODES")
        mod.node_group = tree
        return True
    if level:
        sd = nt.new("GeometryNodeSubdivideMesh")
        sd.inputs["Level"].default_value = level
        links.new(src, sd.inputs["Mesh"])
        src = sd.outputs["Mesh"]

    def math(op, a, b=None):
        n = nt.new("ShaderNodeMath")
        n.operation = op
        for k, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = float(v)
            else:
                links.new(v, n.inputs[k])
        return n.outputs[0]

    pos = nt.new("GeometryNodeInputPosition")
    normal = nt.new("GeometryNodeInputNormal")
    nz = nt.new("ShaderNodeSeparateXYZ")
    links.new(normal.outputs[0], nz.inputs[0])
    nse = nt.new("ShaderNodeTexNoise")
    nse.inputs["Scale"].default_value = float(rng.uniform(120, 220))
    nse.inputs["Detail"].default_value = 3.0
    links.new(pos.outputs[0], nse.inputs["Vector"])
    hgt = nse.outputs["Fac"]
    tex = L.get("tex")
    if tex:                                          # real scan relief (planar, top-down)
        sc = nt.new("ShaderNodeVectorMath")
        sc.operation = "SCALE"
        links.new(pos.outputs[0], sc.inputs[0])
        sc.inputs["Scale"].default_value = float(tex.get("scale", 1.0)) / float(tex["tile_m"])
        img = nt.new("GeometryNodeImageTexture")
        img.inputs["Image"].default_value = bpy.data.images.load(tex["height"], check_existing=True)
        img.interpolation, img.extension = "Cubic", "REPEAT"
        links.new(sc.outputs[0], img.inputs["Vector"])
        r = nt.new("FunctionNodeSeparateColor")
        links.new(img.outputs["Color"], r.inputs["Color"])
        hgt = math("MULTIPLY", math("ADD", hgt, r.outputs["Red"]), 0.5)
    up = nt.new("ShaderNodeMapRange")
    up.interpolation_type = "SMOOTHSTEP"
    up.inputs["From Min"].default_value, up.inputs["From Max"].default_value = 0.05, 0.6
    links.new(nz.outputs["Z"], up.inputs["Value"])
    mask = up.outputs["Result"]
    fa = nt.new("GeometryNodeInputNamedAttribute")   # keep the sauce film flat
    fa.data_type = "FLOAT"
    fa.inputs["Name"].default_value = "film"
    notfilm = math("LESS_THAN", fa.outputs["Attribute"], 0.001)
    disp = math("MULTIPLY", math("MULTIPLY", math("SUBTRACT", hgt, 0.5), 2.0 * amp), math("MULTIPLY", mask, notfilm))
    off = nt.new("ShaderNodeVectorMath")
    off.operation = "SCALE"
    links.new(normal.outputs[0], off.inputs[0])
    links.new(disp, off.inputs["Scale"])
    sp = nt.new("GeometryNodeSetPosition")
    links.new(src, sp.inputs["Geometry"])
    links.new(off.outputs[0], sp.inputs["Offset"])
    links.new(sp.outputs[0], gout.inputs[0])
    mod = o.blender_obj.modifiers.new("relief", "NODES")
    mod.node_group = tree
    return True


def collider_proxy(obj, name: str, max_faces: int = 20000):
    """A decimated copy of a big static scan (scanned dish) for Bullet's mesh collider: a
    full-resolution GSO dish stalled the rigid-body drop for ~15 min. Returns None if small."""
    n = len(obj.get_mesh().polygons)
    if n <= max_faces:
        return None
    proxy = bproc.object.create_with_empty_mesh(name)
    proxy.blender_obj.data = obj.blender_obj.data.copy()
    proxy.blender_obj.matrix_world = obj.blender_obj.matrix_world.copy()
    dec = proxy.blender_obj.modifiers.new("decimate", "DECIMATE")
    dec.ratio = max_faces / n
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(proxy.blender_obj.evaluated_get(dg))
    proxy.blender_obj.modifiers.clear()
    proxy.blender_obj.data = me
    proxy.hide()
    return proxy


def surface_samples(obj, rng: np.random.Generator, per_m2: float = 1e6, lo: int = 500,
                    hi: int = 60000) -> np.ndarray:
    """Area-uniform points on the object's surface in world coordinates (~1 per mm^2)."""
    me = obj.blender_obj.data
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get("vertices", tri)
    co = np.empty(len(me.vertices) * 3, np.float64)
    me.vertices.foreach_get("co", co)
    M = np.array(obj.blender_obj.matrix_world)
    V = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    T = V[tri.reshape(-1, 3)]
    area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    n = int(np.clip(area.sum() * per_m2, lo, hi))
    k = rng.choice(len(T), n, p=area / area.sum())
    u, v = rng.random(n), rng.random(n)
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    t = T[k]
    return (t[:, 0] + u[:, None] * (t[:, 1] - t[:, 0]) + v[:, None] * (t[:, 2] - t[:, 0])).astype(np.float32)


def hull_proxy(obj, name: str, max_pts: int = 20000, min_verts: int = 5000):
    """Convex hull of (a random subset of) obj's vertices as a separate object with the same
    transform, or None when obj is already small enough to simulate directly."""
    me = obj.get_mesh()
    if len(me.vertices) <= min_verts:
        return None
    co = np.empty(len(me.vertices) * 3, np.float64)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    if len(co) > max_pts:
        co = co[np.random.default_rng(0).choice(len(co), max_pts, replace=False)]
    bm = bmesh.new()
    for p in co:
        bm.verts.new(p)
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    loose = {g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)}
    bmesh.ops.delete(bm, geom=list(loose), context="VERTS")
    proxy = bproc.object.create_with_empty_mesh(name)
    bm.to_mesh(proxy.get_mesh())
    bm.free()
    copy_pose(obj, proxy)
    return proxy


def copy_pose(src, dst) -> None:
    """Location / rotation / scale (matrix_world can be stale until the depsgraph updates)."""
    d, s = dst.blender_obj, src.blender_obj
    d.rotation_mode = s.rotation_mode
    d.location, d.rotation_euler, d.scale = s.location.copy(), s.rotation_euler.copy(), s.scale.copy()


def world_volume_ml(obj) -> float:
    bm = bmesh.new()
    bm.from_mesh(obj.get_mesh())
    bm.transform(obj.blender_obj.matrix_world)
    v = bm.calc_volume(signed=False)
    bm.free()
    return float(v * 1e6)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("out")
    ap.add_argument("--spp", type=int, default=64)
    ap.add_argument("--no-physics", action="store_true")
    ap.add_argument("--no-film", action="store_true", help="skip contact film + surface relief (round-1 look)")
    ap.add_argument("--cpu", action="store_true", help="render on CPU (when the GPU is full)")
    ap.add_argument("--amodal", action="store_true", help="extra 1-spp pass per item with all else hidden: gt/amodal masks")
    ap.add_argument("--amodal-every", type=int, default=3, help="amodal masks for every Nth view only (frame i -> amodal_i.npz); the amodal pass is ~half the scene cost")
    args = ap.parse_args(argv)

    t0 = time.time()
    spec_path = Path(args.spec)
    scene_dir = spec_path.parent
    spec = json.loads(spec_path.read_text())
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "render_meta.json").unlink(missing_ok=True)     # never leave a stale completion marker

    bproc.init()
    global FAITHFUL_ALBEDO
    FAITHFUL_ALBEDO = faithful_from_spec(spec)
    global V2_COLOUR_TEX
    V2_COLOUR_TEX = "colour_tex" in (((spec.get("recipe") or {}).get("flags")) or [])
    np.random.seed(zlib.crc32(scene_dir.name.encode()))       # per-item colour / roughness jitter: reproducible renders
    # BlenderProc defaults to 0 glossy / transmission bounces: no reflections of the room or of
    # neighbouring food in glossy sauces and glazes, and no light through leaves
    bproc.renderer.set_light_bounces(diffuse_bounces=4, glossy_bounces=4, transmission_bounces=4,
                                     max_bounces=8, transparent_max_bounces=8)

    # table
    tab = spec["table"]
    if spec.get("rig"):                       # Nutrition5k-style glass pane / frame / plywood strip rig
        table = build_rig(spec["rig"])
        table.enable_rigidbody(False, collision_shape="BOX", collision_margin=0.0005)
    elif tab.get("floor"):                      # a finite tabletop (an edge and the room's floor past it) seen in low frames
        sx, sy = tab["size_m"], tab.get("size_y_m", tab["size_m"])
        table = bproc.object.create_primitive("CUBE", scale=[sx / 2, sy / 2, 0.016])
        table.persist_transformation_into_mesh()
        table.set_location([tab.get("centre", [0.0, 0.0])[0], tab.get("centre", [0.0, 0.0])[1], -0.016])
        fl = bproc.object.create_primitive("PLANE", scale=[6.0, 6.0, 1.0])
        fl.persist_transformation_into_mesh()
        fl.set_location([0.0, 0.0, -0.74])
        flat_material(fl, "floor", tab["floor"], 0.6)
    else:
        table = bproc.object.create_primitive("PLANE", scale=[tab["size_m"] / 2] * 3)
    if not spec.get("rig"):
        table.persist_transformation_into_mesh()  # object-space texture coordinates are then metres (tile sizes are real)
        if tab.get("pbr"):                        # photographed wood / stone / laminate / cloth
            pbr_table(table, tab)
        elif tab.get("texture_scale"):            # mottled wood / laminate / cloth instead of flat colour
            textured_material(table, "table", tab["color"], tab["roughness"], tab["texture_scale"])
        else:
            laminate_material(table, tab["color"], tab["roughness"], tab.get("wear"), tab.get("crumple"))
        table.enable_rigidbody(False, collision_shape="BOX", collision_margin=0.0005)
    mt = spec.get("mat")                      # board / tray / placemat / liner under the dish: a thin slab, label 0
    if mt:
        slab = bproc.object.create_primitive("CUBE", scale=[mt["size"][0] / 2, mt["size"][1] / 2, mt["thickness"] / 2])
        slab.persist_transformation_into_mesh()
        slab.set_location([0.0, 0.0, mt["thickness"] / 2])
        slab.set_rotation_euler([0.0, 0.0, mt["yaw"]])
        slab_material(slab, mt)
        if mt.get("rim"):                     # tray lip: four bars on the slab's edge, darker
            rm = mt["rim"]
            for sx_, sy_, px, py in ((mt["size"][0], rm["w"], 0, 1), (mt["size"][0], rm["w"], 0, -1),
                                     (rm["w"], mt["size"][1], 1, 0), (rm["w"], mt["size"][1], -1, 0)):
                bar = bproc.object.create_primitive("CUBE", scale=[sx_ / 2, sy_ / 2, rm["h"] / 2])
                bar.persist_transformation_into_mesh()
                c_, s_ = np.cos(mt["yaw"]), np.sin(mt["yaw"])
                lx, ly = px * (mt["size"][0] - rm["w"]) / 2, py * (mt["size"][1] - rm["w"]) / 2
                bar.set_location([c_ * lx - s_ * ly, s_ * lx + c_ * ly, mt["thickness"] + rm["h"] / 2])
                bar.set_rotation_euler([0.0, 0.0, mt["yaw"]])
                laminate_material(bar, rm["color"], 0.45)

    # container (static)
    c = spec["container"]
    if c.get("asset"):                    # a real scanned plate / bowl (GSO / YCB), centred on the axis
        cont = load_mesh(c["asset"], scene_dir)
        cont.persist_transformation_into_mesh()
        place_on_table(cont, [0, 0, 0], [0, 0, c["asset"].get("yaw", 0.0)])
        bb = np.array(cont.get_bound_box())
        loc = np.array(cont.get_location())
        cont.set_location([loc[0] - bb[:, 0].mean(), loc[1] - bb[:, 1].mean(), loc[2]])
    else:
        cont = mesh_from_npz(scene_dir / c["mesh"], "container")
        shade_smooth_by_angle(cont.get_mesh())
        ceramic_material(cont, c)
    cont.set_cp("category_id", CONTAINER_ID)
    cont_collider = collider_proxy(cont, "container_collider") if c.get("asset") else None
    (cont_collider or cont).enable_rigidbody(False, collision_shape="MESH", collision_margin=0.0005)

    # food
    objs, proxies, part_objs = [], [], {}
    # Bullet cost grows with bodies x convex parts (a mango + nine blueberries stalled for 10-25 min):
    # past a budget, single convex hulls (and fewer substeps) instead of CoACD compound colliders
    dyn = [it for it in spec["items"] if it["dynamic"] and it.get("matrix_world") is None]
    n_parts = sum(int(len(np.load(it["collision"])["n"])) if it.get("collision") else 1 for it in dyn)
    cheap_bullet = len(dyn) > 4 or n_parts > 30
    if dyn and cheap_bullet:
        print(f"[render] bullet budget: {len(dyn)} bodies / {n_parts} parts -> convex hulls", flush=True)
    for it in spec["items"]:
        o = load_mesh(it, scene_dir)
        o.persist_transformation_into_mesh()       # importer axis conversion -> mesh (cached parts' frame)
        s = it["to_m"] * it["scale"]
        o.set_scale([s, s, s])
        if it.get("color") is not None or it["fmt"] == "npz":
            col = it.get("color") or [0.6, 0.45, 0.3]
            # brightness varies batch to batch; hue only a little (per-channel +-15 % turned mash green)
            jitter = np.clip(np.asarray(col) * np.random.uniform(0.88, 1.12) * np.random.normal(1, 0.03, 3), 0, 1)
            opt = (it.get("look") or {}).get("optics")
            if opt:                       # per-item hue / saturation / value jitter (cooked a bit more or less, another batch)
                import colorsys
                hj, sj, vj = opt["jit"]
                h_, s_, v_ = colorsys.rgb_to_hsv(*[float(x) for x in jitter])
                jitter = np.clip(colorsys.hsv_to_rgb((h_ + np.random.normal(0, hj)) % 1.0,
                                                     float(np.clip(s_ * (1 + np.random.normal(0, sj)), 0, 1)),
                                                     float(np.clip(v_ * (1 + np.random.normal(0, vj)), 0, 1))), 0, 1)
            print(f"[render] item {it['id']} {it.get('name')} colour {np.round(col, 3).tolist()} -> {np.round(jitter, 3).tolist()}", flush=True)
            if it.get("cloth"):
                leaf_uvs(o, tuple(it["cloth"].get("grid", (12, 5))))
                leaf_material(o, f"food_{it['id']}", jitter.tolist(), it.get("roughness", 0.5))
            elif it.get("look"):
                food_material(o, f"food_{it['id']}", jitter.tolist(), it.get("roughness", 0.5), it["look"])
            elif it.get("texture"):
                scale = 80 if it["source"] == "procedural_topping" else np.random.uniform(150, 400)
                textured_material(o, f"food_{it['id']}", jitter.tolist(), it.get("roughness", 0.5), scale)
            else:
                flat_material(o, f"food_{it['id']}", jitter.tolist(), it.get("roughness", 0.5))
        elif it["fmt"] in ("obj", "gltf", "glb") and not it.get("procedural"):
            scan_material(o, it)                  # scanned food: photographed look instead of the importer's plastic
        o.set_cp("category_id", it["id"])
        proxy = None
        if it.get("matrix_world") is not None:     # settled by synth.mpm with the soft food
            o.blender_obj.matrix_world = Matrix(it["matrix_world"])
            if it.get("collision"):
                part_objs[it["id"]] = compound_collider(o, collision_parts(it["collision"]), np.zeros(3), None)
        elif it["dynamic"]:
            # init_location is the centre, not the base; mesh coords move by -c_local
            org = np.array(o.set_origin(mode="CENTER_OF_VOLUME"))
            c_local = org / s
            o.set_location(it["init_location"])
            o.set_rotation_euler(it["init_euler"])
            mass = (it["mass_g"] or it["volume_ml"]) / 1000.0      # kg; ~1 g/mL when unknown
            damping = it.get("damping", 0.3)
            if it.get("collision") and not cheap_bullet:   # CoACD parts (synth.collision): true-shape contacts
                part_objs[it["id"]] = compound_collider(o, collision_parts(it["collision"]), c_local, mass, damping)
            else:
                # scans have up to ~1 M vertices and Bullet's hull shape walks all of them per
                # contact query, so simulate a small hull of the same shape and copy its pose back
                proxy = hull_proxy(o, f"proxy_{it['id']}")
                (proxy or o).enable_rigidbody(True, collision_shape="CONVEX_HULL", mass=mass, friction=0.8,
                                              linear_damping=damping, angular_damping=damping,
                                              collision_margin=0.0005)
        elif not it.get("cloth") and not it.get("mpm"):   # cloth (leaves): simulated after the rigid bodies
            o.enable_rigidbody(False, collision_shape="MESH", collision_margin=0.0005)
        objs.append((it, o))
        if proxy:
            proxies.append((o, proxy))
    print(f"[render] scene loaded in {time.time() - t0:.0f}s ({len(proxies)} physics proxies)", flush=True)

    # non-food clutter on the table (hard preset): static, its own label
    clutter = []
    for i, d in enumerate(spec.get("distractors", [])):
        if d.get("fmt"):                  # a real scanned prop (YCB / GSO): its own textures
            o = load_mesh(d, scene_dir)
            o.persist_transformation_into_mesh()
            place_on_table(o, d["location"], d["euler"])
            if d.get("sat", 1.0) < 1.0:
                desaturate_materials(o, d["sat"])
        else:
            o = mesh_from_npz(scene_dir / d["mesh"], f"distractor_{i}")
            o.set_location(d["location"])
            o.set_rotation_euler(d["euler"])
            if d.get("ceramic"):              # another dish on the table
                for poly in o.get_mesh().polygons:
                    poly.use_smooth = True
                ceramic_material(o, d["ceramic"])
            elif d.get("glass"):
                glass_material(o, f"distractor_{i}", d.get("glass_tint"))
            elif d["metallic"] > 0:
                steel_material(o, f"distractor_{i}", d["color"], d["roughness"])
            else:
                flat_material(o, f"distractor_{i}", d["color"], d["roughness"])
        o.set_cp("category_id", DISTRACTOR_ID)
        o.enable_rigidbody(False, collision_shape="MESH", collision_margin=0.0005)
        clutter.append(o)

    if not args.no_physics and any(it["dynamic"] for it, _ in objs):
        # wall-clock budget: past it the next stop check says "everything has stopped" and the sim ends
        deadline = time.time() + BULLET_BUDGET_S
        from blenderproc.python.object.PhysicsSimulation import _PhysicsSimulation as _PS
        orig_stopped = _PS.have_objects_stopped_moving

        def stopped_or_late(*a, **k):
            if time.time() > deadline:
                print("[render] bullet time budget reached, stopping the drop", flush=True)
                return True
            return orig_stopped(*a, **k)
        _PS.have_objects_stopped_moving = staticmethod(stopped_or_late)
        bproc.object.simulate_physics_and_fix_final_poses(
            min_simulation_time=1.5, max_simulation_time=6, check_object_interval=0.5,
            substeps_per_frame=15 if cheap_bullet else 40, solver_iters=15 if cheap_bullet else 30)
        _PS.have_objects_stopped_moving = staticmethod(orig_stopped)
        print(f"[render] physics done at {time.time() - t0:.0f}s", flush=True)
    for o, proxy in proxies:
        copy_pose(proxy, o)
        proxy.delete()
    bpy.context.view_layer.update()

    cloth = [(it, o) for it, o in objs if it.get("cloth")]
    if cloth:
        # obstacles: table, dish, static food, and for dropped scans their convex parts (the
        # full-resolution scan would make the cloth collision BVH huge)
        obstacles = [table, cont] + [o for it, o in objs if not it.get("cloth") and it["id"] not in part_objs]
        obstacles += [k for kids in part_objs.values() for k in kids]
        simulate_cloth(cloth, obstacles, keep_r=0.95 * (c["R"] + c.get("rim_w", 0.0)))
        print(f"[render] cloth done at {time.time() - t0:.0f}s", flush=True)

    # thin sauce film at the plate contact, then surface relief (silhouette breakup) of the soft foods
    # volume of the closed food meshes, before the film's open skin is merged in (it inflated calc_volume 2x on thin foods)
    vol_closed = {it["id"]: world_volume_ml(o) for it, o in objs if it.get("look") and not args.no_film}
    film_bvh = None
    if any((it.get("look") or {}).get("film") for it, _ in objs) and c.get("kind") != "bowl" and not args.no_film:
        from mathutils.bvhtree import BVHTree
        film_bvh = BVHTree.FromObject(cont_collider.blender_obj if cont_collider else cont.blender_obj,
                                      bpy.context.evaluated_depsgraph_get())
    for it, o in objs:
        if not it.get("look") or args.no_film:
            continue
        nv = contact_film(o, it, film_bvh, c.get("color") or [0.8, 0.8, 0.78], seed=2000 + it["id"])
        rl = add_relief(o, it, seed=3000 + it["id"])
        if nv or rl:
            print(f"[render] item {it['id']} {it.get('name')}: film verts {nv}, relief {rl}", flush=True)

    # real grains / flakes / beans on the settled soft food (after cloth: not leaf obstacles)
    n_kinds = sum(scatter_pieces(o, it, seed=1000 + it["id"]) for it, o in objs if it.get("pieces"))
    if n_kinds:
        print(f"[render] scattered {n_kinds} piece kinds", flush=True)

    # lighting
    L = spec["lighting"]
    if L.get("hdri"):                       # a real room: window light, bounce, reflections
        bproc.world.set_world_background_hdr_img(L["hdri"], strength=L["hdri_strength"],
                                                 rotation_euler=[0.0, 0.0, L.get("hdri_rotation", 0.0)])
        wb = L.get("hdri_wb")                # white-balance a strongly tinted room towards neutral
        if wb:
            wt = bpy.context.scene.world.node_tree
            for lk in list(wt.links):
                if lk.from_node.type == "TEX_ENVIRONMENT":
                    mx = wt.nodes.new("ShaderNodeMixRGB")
                    mx.blend_type, mx.inputs["Fac"].default_value = "MULTIPLY", 1.0
                    mx.inputs["Color2"].default_value = [*wb, 1.0]
                    wt.links.new(lk.from_socket, mx.inputs["Color1"])
                    wt.links.new(mx.outputs["Color"], lk.to_socket)
    else:
        tint = np.asarray(L.get("ambient_tint", [1.0, 1.0, 1.0]))     # warm / cool room light
        bproc.renderer.set_world_background((L["ambient"] * tint).tolist(), strength=1.0)
    for ld in L.get("lights", []):          # ceiling panels / window / lamp (synth.spec_hard.lighting)
        lt = bproc.types.Light()
        lt.set_type(ld["type"])
        lt.set_location(ld["location"])
        if ld["type"] == "AREA":
            lt.set_rotation_mat(bproc.camera.rotation_from_forward_vec(-np.asarray(ld["location"])))
            lt.blender_obj.data.size = ld["size_m"]
        else:
            lt.blender_obj.data.shadow_soft_size = ld["size_m"]
        lt.set_energy(ld["energy_w"])
        lt.set_color(ld.get("color", [1.0, 1.0, 1.0]))
    if L.get("key"):                        # with an HDRI: an optional soft window / lamp on top
        key = bproc.types.Light()
        key.set_type("AREA")
        key.set_location(L["key"]["location"])
        key.set_rotation_mat(bproc.camera.rotation_from_forward_vec(-np.asarray(L["key"]["location"])))
        key.set_energy(L["key"]["energy_w"])
        key.set_color(L["key"].get("color", [1.0, 1.0, 1.0]))
        key.blender_obj.data.size = L["key"]["size_m"]
    add_hard_light(L, [np.array(T) for T in spec["camera"]["c2w"]])   # hard key (sun lamp), window frame / blinds, hand shadow

    # colour management: Blender's default AgX desaturates bright colours (chili rendered pink);
    # a phone pipeline is closer to a plain sRGB curve, with auto-exposure that varies per scene
    look = spec.get("look", {})
    vs = bpy.context.scene.view_settings
    vs.view_transform = look.get("view_transform", vs.view_transform)
    vs.look = look.get("look", "None")
    vs.exposure = float(look.get("exposure", 0.0))
    if look.get("hdr"):           # scene-linear EXR; synth.camera.develop does exposure + tone curve
        bproc.renderer.set_output_format(file_format="OPEN_EXR", color_depth=16)

    # camera: ARKit K has pixel centres at +0.5, BlenderProc at integers
    cam = spec["camera"]
    K = np.array(cam["K"])
    K[0, 2] -= 0.5
    K[1, 2] -= 0.5
    bproc.camera.set_intrinsics_from_K_matrix(K, cam["width"], cam["height"], clip_start=0.01, clip_end=20.0)
    for T in cam["c2w"]:
        bproc.camera.add_camera_pose(np.array(T))
    if cam.get("dof"):                      # focus on the dish; a phone's deep but finite depth of field
        focus = bproc.object.create_empty("focus")
        focus.set_location(cam["dof"]["focus"])
        bproc.camera.add_depth_of_field(focus, cam["dof"]["fstop"])

    bproc.renderer.enable_depth_output(activate_antialiasing=False)
    bproc.renderer.enable_segmentation_output(map_by=["category_id"], default_values={"category_id": 0})
    bproc.renderer.set_max_amount_of_samples(args.spp)
    if args.cpu:
        bproc.renderer.set_render_devices(use_only_cpu=True)
    t_setup = time.time()
    data = bproc.renderer.render()
    t_render = time.time()

    for i, (rgb, depth, seg) in enumerate(zip(data["colors"], data["depth"], data["category_id_segmaps"])):
        depth = np.asarray(depth, np.float32)
        depth[~np.isfinite(depth) | (depth > 1e4)] = 0.0
        rgb = np.asarray(rgb)[..., :3]
        col = {"rgb_linear": rgb.astype(np.float16)} if look.get("hdr") else {"rgb": rgb.astype(np.uint8)}
        np.savez_compressed(out / f"frame_{i:06d}.npz", **col, depth=depth, seg=np.asarray(seg).astype(np.uint8))

    if args.amodal:     # full silhouette of each item, everything else hidden; ids only so 1 spp is enough
        meshes = bproc.object.get_all_mesh_objects()
        was = [m.blender_obj.hide_render for m in meshes]
        bproc.renderer.set_max_amount_of_samples(1)
        step = max(1, args.amodal_every)
        bproc.utility.reset_keyframes()     # re-register only every step-th pose so render() skips the other views
        for T in cam["c2w"][::step]:
            bproc.camera.add_camera_pose(np.array(T))
        am = [[] for _ in cam["c2w"][::step]]
        for it, o in objs:
            for m in meshes:
                m.blender_obj.hide_render = m.blender_obj.name != o.blender_obj.name
            for i, seg in enumerate(bproc.renderer.render()["category_id_segmaps"]):
                am[i].append(np.packbits(np.asarray(seg) == it["id"], axis=-1))
        for m, h in zip(meshes, was):
            m.blender_obj.hide_render = h
        for j, a in enumerate(am):      # (K, H, ceil(W/8)) bit-packed along x, full RGB resolution; finalize copies to gt/amodal
            np.savez_compressed(out / f"amodal_{j * step:06d}.npz", ids=np.array([it["id"] for it, _ in objs], np.uint8),
                                masks=np.stack(a), width=np.asarray(seg).shape[1])
    t_amodal = time.time()

    R = cont.blender_obj.matrix_world
    items = []
    for it, o in objs:
        M = np.array(o.get_local2world_mat())
        bb = np.array(o.get_bound_box())
        ctr = bb.mean(0)
        items.append({"id": it["id"], "name": it["name"], "local2world": M.tolist(),
                      "bbox_world": [bb.min(0).tolist(), bb.max(0).tolist()],
                      "scene_volume_ml": vol_closed.get(it["id"], world_volume_ml(o)), "spec_volume_ml": it["volume_ml"],
                      "radius_from_axis_m": float(np.hypot(ctr[0], ctr[1])),
                      "min_z_m": float(bb[:, 2].min())})
    # surface samples of every labelled object in its final pose: per-point 3D ground truth
    # for the fused cloud (finalize moves them to the ARKit frame)
    srng = np.random.default_rng(0)
    pts, lab = [], []
    for lid, o in [(it["id"], o) for it, o in objs] + [(CONTAINER_ID, cont)] + [(DISTRACTOR_ID, o) for o in clutter]:
        p = surface_samples(o, srng)
        pts.append(p)
        lab.append(np.full(len(p), lid, np.uint8))
    np.savez_compressed(out / "gt_points.npz", xyz=np.concatenate(pts), label=np.concatenate(lab))

    meta = {"scene_id": spec["scene_id"], "spp": args.spp, "n_frames": len(data["colors"]),
            "container_local2world": [list(r) for r in R], "items": items,
            "timing_s": {"setup": t_setup - t0, "render": t_render - t_setup, "amodal": t_amodal - t_render,
                         "total": time.time() - t0}}
    # LAST, atomically: its presence (with n_frames) tells batch/finalize the frame dump is complete
    assert len(list(out.glob("frame_*.npz"))) == meta["n_frames"], "frame dump incomplete"
    (out / "render_meta.json.tmp").write_text(json.dumps(meta, indent=1))
    os.replace(out / "render_meta.json.tmp", out / "render_meta.json")
    print(f"[render] {spec['scene_id']}: {meta['n_frames']} frames, {meta['timing_s']['render']:.1f}s render")


main()
