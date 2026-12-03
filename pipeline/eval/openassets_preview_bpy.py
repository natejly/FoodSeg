"""Blender helper for eval.openassets_preview: one low-sample CPU Cycles preview per asset.

    blender -b --python openassets_preview_bpy.py -- INDEX.jsonl OUT_DIR HDRI.hdr [SPP] [kinds]

kinds: comma list of asset | dish | hdri | table (default all). Writes OUT_DIR/<kind>/<id>.png (beauty, 384x288) and, for
foods, OUT_DIR/mask/<id>.png (RGBA, transparent background, same light, for the colour check). Skips existing files.
Not importable outside Blender. Only the mesh importers of Blender read the downloaded files; nothing is executed.
"""
import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
index = [json.loads(l) for l in open(argv[0]) if l.strip()]
OUT, HDRI = argv[1], argv[2]
SPP = int(argv[3]) if len(argv) > 3 else 24
KINDS = (argv[4] if len(argv) > 4 else "asset,dish,hdri,table").split(",")
W, H = 384, 288


def reset(hdri, strength=1.0, background=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = SPP
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    sc.world = w
    nt = w.node_tree
    nt.nodes.clear()
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdri)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return sc


def plane(size, mat=None):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    p = bpy.context.object
    if mat is None:
        mat = bpy.data.materials.new("table")
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.15, 0.14, 1)
        mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6
    p.data.materials.append(mat)
    return p


def pbr_material(d, tile_m, size):
    mat = bpy.data.materials.new("pbr")
    mat.use_nodes = True
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    uv = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (size / tile_m, size / tile_m, 1)
    nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])

    def tex(name, cs):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(d, name))
        t.image.colorspace_settings.name = cs
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    nt.links.new(tex("diffuse.jpg", "sRGB").outputs["Color"], b.inputs["Base Color"])
    nt.links.new(tex("rough.jpg", "Non-Color").outputs["Color"], b.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex("normal_gl.jpg", "Non-Color").outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return mat


def import_mesh(path, fmt):
    before = set(bpy.data.objects)
    if fmt in ("gltf", "glb"):
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        bpy.ops.wm.obj_import(filepath=path, forward_axis="Y", up_axis="Z")
    obs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def bbox(o):
    P = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P)))
    hi = Vector((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))
    return lo, hi


def camera(sc, target, dist, elev_deg=38.0, az_deg=35.0, lens=50.0):
    cd = bpy.data.cameras.new("c")
    cd.lens = lens
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    e, a = math.radians(elev_deg), math.radians(az_deg)
    cam.location = target + Vector((dist * math.cos(e) * math.sin(a), -dist * math.cos(e) * math.cos(a), dist * math.sin(e)))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    return cam


def render(sc, fn, transparent=False):
    sc.render.film_transparent = transparent
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    sc.render.filepath = fn
    bpy.ops.render.render(write_still=True)


def preview_object(r, kind):
    path = r["path"]
    for transparent in (False, True) if kind == "asset" else (False,):
        sc = reset(HDRI, 0.4)
        tb = plane(3.0)
        o = import_mesh(path, r["fmt"])
        lo, hi = bbox(o)
        o.location = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
        bpy.context.view_layer.update()
        lo, hi = bbox(o)
        diag = (hi - lo).length
        camera(sc, (lo + hi) / 2, diag * 2.1)
        if transparent:
            tb.hide_render = True
            fn = os.path.join(OUT, "mask", r["id"] + ".png")
        else:
            fn = os.path.join(OUT, kind, r["id"] + ".png")
        os.makedirs(os.path.dirname(fn), exist_ok=True)
        if not os.path.exists(fn):
            render(sc, fn, transparent)


def preview_hdri(r):
    fn = os.path.join(OUT, "hdri", r["id"] + ".png")
    if os.path.exists(fn):
        return
    sc = reset(r["path"])
    plane(3.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, location=(-0.06, 0, 0.04))
    m1 = bpy.data.materials.new("d")
    m1.use_nodes = True
    m1.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1)
    bpy.context.object.data.materials.append(m1)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, location=(0.06, 0, 0.04))
    m2 = bpy.data.materials.new("c")
    m2.use_nodes = True
    m2.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    m2.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.05
    bpy.context.object.data.materials.append(m2)
    camera(sc, Vector((0, 0, 0.04)), 0.45, elev_deg=22.0, az_deg=0.0, lens=28.0)
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    render(sc, fn)


def preview_table(r):
    fn = os.path.join(OUT, "table", r["id"] + ".png")
    if os.path.exists(fn):
        return
    sc = reset(HDRI, 0.25)
    size = 0.6
    plane(size, pbr_material(r["path"], float(r["tile_m"]), size))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, location=(0, 0, 0.04))
    camera(sc, Vector((0, 0, 0.0)), 0.55, elev_deg=50.0, az_deg=0.0, lens=40.0)
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    render(sc, fn)


for r in index:
    k = r.get("pool_kind")
    kind = {"asset": "asset", "dish": "dish", "hdri": "hdri", "table": "table"}.get(k)
    if kind not in KINDS or not r.get("path") or r.get("role") == "error":
        continue
    if kind in ("asset", "dish") and (r.get("open_reason") or "").startswith(("packaged", "a board", "goblets", "cooking pan", "pot",
                                                                           "vase", "65 cm", "jug", "enamel", "tea set", "wine", "cutlery", "bunch")):
        continue
    t0 = time.time()
    try:
        if kind in ("asset", "dish"):
            preview_object(r, kind)
        elif kind == "hdri":
            preview_hdri(r)
        else:
            preview_table(r)
    except Exception as e:  # noqa: BLE001
        print("FAIL", r["id"], repr(e))
        os.makedirs(OUT, exist_ok=True)
        open(os.path.join(OUT, r["id"] + ".fail"), "w").write(repr(e))
    print("done", r["id"], round(time.time() - t0, 1), flush=True)
