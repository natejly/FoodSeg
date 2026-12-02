"""Blender (bpy) thumbnails of every MF3D asset in an index, resting in capture pose (Z up).

    blender -b --python mf3dplate_assets_render.py -- INDEX.jsonl OUT_DIR [res]
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
index, out = Path(argv[0]), Path(argv[1])
res = int(argv[2]) if len(argv) > 2 else 384
out.mkdir(parents=True, exist_ok=True)
assets = [json.loads(l) for l in index.read_text().splitlines() if l.strip()]

sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for dev_type in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = dev_type
        prefs.get_devices()
        if any(d.type == dev_type for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == dev_type
            sc.cycles.device = "GPU"
            break
    except Exception:
        pass
sc.cycles.samples = 24
sc.cycles.use_denoising = False
sc.render.resolution_x = sc.render.resolution_y = res
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.92, 0.92, 0.92, 1)
bg.inputs[1].default_value = 1.0


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


for a in assets:
    clear()
    bpy.ops.wm.obj_import(filepath=a["path"])
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    corners = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(c[i] for c in corners) for i in range(3)])
    hi = Vector([max(c[i] for c in corners) for i in range(3)])
    ctr = (lo + hi) / 2
    size = hi - lo
    rad = max(size.length / 2, 1e-3)
    bpy.ops.mesh.primitive_plane_add(size=rad * 12, location=(ctr.x, ctr.y, lo.z))
    gm = bpy.data.materials.new("g")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.75, 0.75, 0.78, 1)
    bpy.context.active_object.data.materials.append(gm)
    sun = bpy.data.lights.new("s", "SUN")
    sun.energy = 3.0
    so = bpy.data.objects.new("s", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(40), 0, math.radians(30))
    cam = bpy.data.cameras.new("c")
    cam.angle = math.radians(35)
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    dist = rad / math.sin(cam.angle / 2) * 1.15
    az, el = math.radians(35), math.radians(35)
    co.location = ctr + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
    co.rotation_euler = (ctr - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = str(out / f"{a['id']}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", a["id"], flush=True)
