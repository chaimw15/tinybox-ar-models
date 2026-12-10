"""AR export for a TinyBox model built by build_model.py.

Usage: python3 ar_export.py <model.blend> <out.glb> [--preview out.png]

- Removes lights. Build the model with --foundation none: footings are below grade on real builds.
- Removes the shell face hidden under the vinyl floor (coplanar faces flicker in AR).
- Replaces procedural (node-linked) base colours with flat colours, because glTF can't carry Blender noise textures.
- Glass becomes a tinted, alpha-blended pane (works in model-viewer, Android Scene Viewer and iOS Quick Look),
  not KHR transmission (Quick Look ignores it).
- Centres the building on x/y so the tap point in AR is the middle of the footprint; grade stays at z = 0.
- Exports a GLB in metres (+Y up). The front (main door) faces the viewer.
"""
import sys, os
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
src, out = args[0], args[1]
preview = args[args.index("--preview") + 1] if "--preview" in args else None
usdz = args[args.index("--usdz") + 1] if "--usdz" in args else None
ql_gap = float(args[args.index("--ql-gap") + 1]) if "--ql-gap" in args else -1.0
bpy.ops.wm.open_mainfile(filepath=src)

# 1. lights out
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"):
        bpy.data.objects.remove(o, do_unlink=True)

# 2. flat colours for procedural materials (sRGB-ish targets converted to linear)
FLAT = {
    "Engineered wood": ((0.27, 0.13, 0.055), 0.6),
    "Driftwood composite": ((0.36, 0.33, 0.30), 0.65),
    "Birch ply": ((0.66, 0.52, 0.35), 0.5),
    "Oak": ((0.48, 0.32, 0.19), 0.5),
}


def principled(m):
    if not m.node_tree:
        return None
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    return None


for m in bpy.data.materials:
    p = principled(m)
    if not p:
        continue
    bc = p.inputs["Base Color"]
    if bc.is_linked:
        for l in list(bc.links):
            m.node_tree.links.remove(l)
        col, rough = FLAT.get(m.name, ((0.3, 0.3, 0.3), 0.6))
        bc.default_value = (*col, 1)
        p.inputs["Roughness"].default_value = rough
    if m.name == "Glass":
        p.inputs["Transmission Weight"].default_value = 0.0
        bc.default_value = (0.08, 0.10, 0.11, 1)
        p.inputs["Alpha"].default_value = 0.32
        p.inputs["Roughness"].default_value = 0.05
        p.inputs["Metallic"].default_value = 0.0
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            m.blend_method = "BLEND"
    # black steel reads as a hole in AR at very low albedo; lift it a touch
    if m.name in ("Black steel siding", "Black trim", "Black door frame", "Sconce", "Joint shadow"):
        c = bc.default_value
        bc.default_value = (max(c[0], 0.03), max(c[1], 0.03), max(c[2], 0.034), 1)

# roof membrane: matte black EPDM (shares the shiny trim material in the build, which reads white from above)
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith("RoofMembrane"):
        rm = bpy.data.materials.new("Roof membrane"); rm.use_nodes = True
        rp = principled(rm); rp.inputs["Base Color"].default_value = (0.035, 0.035, 0.038, 1)
        rp.inputs["Roughness"].default_value = 0.95; rp.inputs["Metallic"].default_value = 0.0
        o.data.materials.clear(); o.data.materials.append(rm)

# z-fighting: the shell's inner floor face sits exactly at the vinyl floor's top face (finished floor). Delete
# every upward-facing shell face at that height that lies under the floor, so only the vinyl floor draws.
import bmesh
fl = bpy.data.objects.get("Floor")
sh = bpy.data.objects.get("Shell")
if fl and sh:
    ftop = max((fl.matrix_world @ v.co).z for v in fl.data.vertices)
    xs = [(fl.matrix_world @ v.co).x for v in fl.data.vertices]; ys = [(fl.matrix_world @ v.co).y for v in fl.data.vertices]
    bm = bmesh.new(); bm.from_mesh(sh.data)
    mw = sh.matrix_world; n3 = mw.to_3x3()
    kill = []
    for f in bm.faces:
        n = n3 @ f.normal
        c = mw @ f.calc_center_median()
        if n.z > 0.99 and abs(c.z - ftop) < 0.004 and min(xs) - 0.01 <= c.x <= max(xs) + 0.01 and min(ys) - 0.01 <= c.y <= max(ys) + 0.01:
            kill.append(f)
    print("ZFIGHT_FACES_REMOVED", len(kill))
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(sh.data); bm.free()

# z-fighting 2: trim faces that lie in the same plane as a shell face (door/window reveals) are nudged 1.5 mm
# along their normal so they always draw in front.
def _faces(ob):
    mw = ob.matrix_world; n3 = mw.to_3x3()
    out = []
    for p in ob.data.polygons:
        n = (n3 @ p.normal).normalized(); vs = [mw @ ob.data.vertices[i].co for i in p.vertices]
        out.append((n, n.dot(vs[0]), [min(v[k] for v in vs) for k in range(3)], [max(v[k] for v in vs) for k in range(3)], p.index))
    return out
def _overlap(a, b, e=0.002):
    return sum(min(a[3][k], b[3][k]) - max(a[2][k], b[2][k]) > e for k in range(3)) >= 2 and all(min(a[3][k], b[3][k]) - max(a[2][k], b[2][k]) > -e for k in range(3))
if sh:
    shf = _faces(sh)
    nudged = 0
    for ob in bpy.data.objects:
        if ob.type != "MESH" or ob is sh or not any(ob.name.startswith(k) for k in ("DoorTrim", "CornerTrim", "DoorFrames", "WindowTrim", "RoofTrim")):
            continue
        move = {}
        for f in _faces(ob):
            for g in shf:
                if f[0].dot(g[0]) > 0.999 and abs(f[1] - g[1]) < 0.0015 and _overlap(f, g):
                    for vi in ob.data.polygons[f[4]].vertices:
                        move[vi] = f[0]
                    nudged += 1
                    break
        inv = ob.matrix_world.to_3x3().inverted()
        for vi, n in move.items():
            ob.data.vertices[vi].co += inv @ (n * 0.0015)
    print("ZFIGHT_TRIM_NUDGED", nudged)

# 3. centre on x/y
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
        hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
shift = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, 0))
for o in bpy.data.objects:
    if o.parent is None:
        o.location += shift
size = hi - lo
print("SIZE_M", round(size.x, 3), round(size.y, 3), round(size.z, 3), "zmin", round(lo.z, 3))

# 4. export
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True, export_apply=True,
                          export_lights=False, export_cameras=False,
                          export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
                          export_draco_position_quantization=14, export_draco_normal_quantization=10)
print("GLB", out, os.path.getsize(out))

# 4b. iPhone (AR Quick Look) USDZ. Quick Look anchors a model by its origin at the spot the person aims at, so
# a centred building lands on top of them. Here the origin sits ql_gap metres in front of the front wall: the
# building appears beyond the aimed spot, doors facing the person.
if usdz:
    front = lo.y + shift.y  # front wall (y min) after centring
    # ql_gap < 0: keep the origin at the centre of the footprint, so two-finger twists turn it on the spot
    dy = 0.0 if ql_gap < 0 else -front + ql_gap
    for o in bpy.data.objects:
        if o.parent is None:
            o.location.y += dy
    bpy.ops.wm.usd_export(filepath=usdz, export_materials=True, generate_preview_surface=True,
                          generate_materialx_network=False, convert_orientation=True,
                          export_global_forward_selection="NEGATIVE_Z", export_global_up_selection="Y",
                          export_animation=False, export_uvmaps=True, export_normals=True,
                          triangulate_meshes=True, convert_scene_units="METERS")
    for o in bpy.data.objects:
        if o.parent is None:
            o.location.y -= dy
    print("USDZ", usdz, os.path.getsize(usdz), "origin centred" if ql_gap < 0 else "front wall %.2f m beyond origin" % ql_gap)

# 5. optional quick preview (workbench, front-left three-quarter)
if preview:
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"
    sc.render.resolution_x, sc.render.resolution_y = 900, 640
    sc.render.film_transparent = False
    cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co)
    cam.lens = 35
    d = max(size.x, size.y) * 1.9
    co.location = Vector((-d * 0.8, -d * 1.1, size.z * 0.85))
    tgt = Vector((0, 0, size.z * 0.45))
    co.rotation_euler = (tgt - co.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    sc.render.filepath = preview
    bpy.ops.render.render(write_still=True)
