"""Bake the Panda URDF and fitted poses. See README.md for arguments."""

import json
import shutil
import subprocess
import sys
from xml.etree import ElementTree as ET
from mathutils import Matrix, Euler
from math import pi, sin, cos, sqrt
from mathutils.bvhtree import BVHTree
import bpy as b
import bmesh

from mathutils import Vector, noise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import import_panda_mesh, save_scene

out = Path(__file__).resolve().parents[2] / "research-3d/assets/clusters/open-world"
out.mkdir(parents=True, exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
s.name = "task_rollout"
s.frame_start = 1
s.unit_settings.system = "METRIC"


def material(name, color, metal=0, rough=0.32, glow=0):
    m = b.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*color, 1)
    a = m.node_tree.nodes["Principled BSDF"].inputs
    rgba = (*color, 1)
    a["Base Color"].default_value = rgba
    a["Metallic"].default_value = metal
    a["Roughness"].default_value = rough
    a["Emission Color"].default_value = rgba
    a["Emission Strength"].default_value = glow
    return m


white = material("MAT_Enamel_Panda", (0.83, 0.85, 0.84), rough=0.29)
ink = material("MAT_Plastic_Graphite", (0.018, 0.023, 0.029), rough=0.39)
steel = material("MAT_Metal_Nickel", (0.54, 0.53, 0.51), 1, 0.216)
satin = material("MAT_Metal_Wrist", (0.37, 0.38, 0.39), 1, 0.35)
led = material("MAT_LED_Status", (0.018, 0.49, 1.0), rough=0.2, glow=1.2)
oak = material("MAT_Wood_Maple", (0.78, 0.46, 0.166), rough=0.45)
stone = material("MAT_Stone_Granite", (0.052, 0.048, 0.051), rough=0.26)
paint = material("MAT_Laminate_Ivory", (0.79, 0.765, 0.73))
rail = material("MAT_Metal_Anodized", (0.021, 0.052, 0.073), 0.62, 0.36)
rubber = material("MAT_TPU_FinRay", (0.011, 0.248, 0.079), rough=0.58)
grip = material("MAT_Rubber_Contact", (0.006, 0.009, 0.008), rough=0.77)
parts = []


def piece(mat, p, d, r=0, axis=None, segments=1, sides=12):
    if axis:
        b.ops.mesh.primitive_cylinder_add(
            vertices=sides,
            radius=d[0],
            depth=d[1],
            location=p,
            rotation={"x": (0, pi / 2, 0), "y": (pi / 2, 0, 0), "z": (0, 0, 0)}[axis],
        )
    else:
        b.ops.mesh.primitive_cube_add(size=1, location=p)
    o = b.context.object
    o.name = "SM_" + mat.name
    if axis:
        for face in o.data.polygons:
            face.use_smooth = len(face.vertices) == 4
    else:
        o.dimensions = d
        b.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if r:
        mod = o.modifiers.new("Edge", "BEVEL")
        mod.width = r
        mod.segments = segments
        mod.harden_normals = True
        b.ops.object.modifier_apply(modifier=mod.name)
    parts.append(o)
    return o


def beam(mat, start, end, width, depth):
    a, c = Vector(start), Vector(end)
    obj = piece(mat, (a + c) / 2, (width, depth, (c - a).length), 0.001)
    obj.rotation_euler = (c - a).to_track_quat("Z", "X").to_euler()


def group(name):
    b.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    b.context.view_layer.objects.active = parts[-1]
    b.ops.object.join()
    b.ops.object.transform_apply(location=False, rotation=True, scale=False)
    o = b.context.object
    b.ops.object.origin_set(type="ORIGIN_CURSOR")
    o.name = name
    o.data.name = "SM_" + name
    parts.clear()
    return o


# The input RGB from Dream2Flow shows a bank of slab fronts with pairs of
# inward-facing door pulls. Blender +X is the direction of drawer travel.
def pull(y, z, vertical=False):
    # Sweep a continuous bent tube so the highlight wraps both corners.
    verts, faces = [], []
    sides = 8

    def ring(x, offset, a):
        for i in range(sides):
            angle = 2 * pi * i / sides
            d, h = 0.005 * cos(angle), 0.005 * sin(angle)
            u, v = x + cos(a) * d, offset + sin(a) * d
            verts.append((u, y - h, z + v) if vertical else (u, y + v, z + h))

    ring(-0.16, -0.066, -pi / 2)
    for side in (-1, 1):
        for i in range(4):
            a = (i - 3 if side < 0 else i) * pi / 6
            ring(-0.143 + 0.012 * cos(a), side * 0.054 + 0.012 * sin(a), a)
    ring(-0.16, 0.066, pi / 2)
    for start in range(0, len(verts) - sides, sides):
        for i in range(sides):
            u, v = start + i, start + (i + 1) % sides
            faces.append((u, u + sides, v + sides, v))
    faces.extend([range(sides), range(len(verts) - 1, len(verts) - sides - 1, -1)])
    mesh = b.data.meshes.new("SM_CabinetPull")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(steel)
    for face in mesh.polygons:
        face.use_smooth = len(face.vertices) == 4
    obj = b.data.objects.new(mesh.name, mesh)
    s.collection.objects.link(obj)
    parts.append(obj)


def face(y):
    piece(paint, (-0.17, y, 0.787), (0.022, 0.476, 0.166), 0.0016)
    piece(ink, (-0.1585, y + 0.151, 0.818), (0.015, 0.002), axis="x")
    piece(steel, (-0.155, y + 0.151, 0.818), (0.014, 0.009), axis="x")
    piece(ink, (-0.15, y + 0.151, 0.818), (0.002, 0.003, 0.012))
    pull(y, 0.775)


piece(ink, (-0.48, 0, 0.048), (0.514, 2.36, 0.096), 0.002)
piece(paint, (-0.479, 0, 0.392), (0.592, 2.4, 0.602), 0.002)
piece(ink, (-0.1825, 0, 0.395), (0.002, 2.39, 0.602))
piece(paint, (-0.761, 0, 0.785), (0.028, 2.4, 0.187))
piece(paint, (-0.471, 0, 0.697), (0.569, 2.4, 0.012))
for col in range(-2, 3):
    y = col * 0.48
    side = -1 if col % 2 == 0 else 1
    piece(paint, (-0.17, y, 0.397), (0.022, 0.476, 0.604), 0.0018)
    pull(y + side * 0.187, 0.604, True)
    if side < 0:
        piece(steel, (-0.155, y - 0.193, 0.49), (0.014, 0.009), axis="x")
    if col:
        face(y)
for i in range(6):
    y = (i - 2.5) * 0.477
    piece(paint, (-0.477, y, 0.786), (0.59, 0.015, 0.176))
for side in [-1, 1]:
    piece(steel, (-0.45, side * 0.227, 0.76), (0.515, 0.008, 0.044), 0.001)
group("Cabinetry")


def texture(mat, name, w, h, pixels):
    image = b.data.images.new(name, width=w, height=h, alpha=False)
    image.colorspace_settings.name = "sRGB"
    image.pixels.foreach_set(pixels)
    image.pack()
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    node.location = (-580, 240)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    mat.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])


def granite():
    # Bake one veined slab into the material for both Cycles and glTF. The
    # grain runs along the countertop and turns over the front edge.
    w, h = 1024, 320
    pixels = []
    for j in range(h):
        for i in range(w):
            p = Vector((i / 114, j / 49, 2.6))
            warp = noise.noise_vector(p) * 0.62 + noise.noise_vector(p * 2) * 0.21
            vein = noise.noise((p + warp) * 3)
            grit = noise.noise(p * 72)
            strata = sin(vein * 24 + 4 * noise.noise(p * 13))
            tone = 0.19 + 0.119 * vein + 0.147 * grit + 0.033 * strata
            tone += 0.134 * max(0, 1 - 12 * abs(vein + 0.2 * grit))
            pixels.extend((tone, tone * 0.988, tone * 1.019, 1))
    texture(stone, "Countertop", w, h, pixels)
    piece(stone, (-0.457, 0, 0.896), (0.652, 2.432, 0.044), 0.004, segments=2)
    piece(stone, (-0.771, 0, 0.969), (0.024, 2.432, 0.102), 0.002)
    slab = group("Granite")
    uv = slab.data.uv_layers.active
    for loop in slab.data.loops:
        x, y, z = slab.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (y / 2.432 + 0.5, (x + 0.784 + 0.918 - z) / 0.704)
    return slab


counter = granite()

# Place the microwave and the four-slot toaster against the back upstand.
piece(ink, (-0.54, -0.898, 1.069), (0.402, 0.528, 0.302), 0.01, segments=2)
piece(steel, (-0.331, -0.898, 1.07), (0.026, 0.526, 0.297), 0.008, segments=2)
piece(ink, (-0.316, -0.942, 1.07), (0.008, 0.405, 0.225), 0.003)
piece(ink, (-0.316, -0.684, 1.087), (0.008, 0.082, 0.20), 0.003)
for z in [1.045, 1.067, 1.089, 1.151]:
    piece(steel, (-0.311, -0.684, z), (0.002, 0.054, 0.008))
piece(steel, (-0.31, -0.683, 0.966), (0.015, 0.067, 0.024), 0.002)
piece(ink, (-0.565, -0.29, 0.926), (0.272, 0.337, 0.016), 0.006)
piece(paint, (-0.566, -0.29, 1.036), (0.288, 0.355, 0.207), 0.022, segments=3)
piece(steel, (-0.564, -0.29, 1.038), (0.294, 0.323, 0.208), 0.019, segments=3)
for delta in [-0.12, -0.055, 0.055, 0.12]:
    piece(ink, (-0.566, -0.29 + delta, 1.142), (0.19, 0.042, 0.002))
for side in [-1, 1]:
    y = -0.29 + 0.081 * side
    piece(ink, (-0.416, y, 1.057), (0.003, 0.006, 0.115))
    piece(steel, (-0.4, y, 1.08), (0.034, 0.035, 0.015), 0.002)
    piece(steel, (-0.41, -0.29 + 0.041 * side, 0.978), (0.022, 0.021), axis="x")
    piece(ink, (-0.399, -0.29 + 0.041 * side, 0.978), (0.001, 0.003, 0.014))
group("Countertop appliances")


def maple():
    # A subtle, closed grain along each board and across the back piece.
    w, h = 384, 512
    pixels = []
    for j in range(h):
        for i in range(w):
            p = Vector((i / 104, j / 97, 3.7))
            phase = j + 3.5 * noise.noise(p) + 0.85 * noise.noise(p * 3)
            streak = noise.noise((i / 60, phase / 7, 1.7))
            grit = noise.noise((i / 7, phase, 1.1))
            tone = 0.926 + 0.072 * streak + 0.056 * grit - 0.045 * sin(phase) ** 6
            pixels.extend((tone, tone * 0.779, tone * 0.52, 1))
    texture(oak, "Clear maple", w, h, pixels)


# The only moving cabinetry is the open maple drawer, including both inner
# rails. The Fin Ray fingers move with the hand.
maple()
piece(oak, (-0.431, 0, 0.722), (0.50, 0.438, 0.016), 0.002)
for side in [-1, 1]:
    piece(oak, (-0.431, side * 0.212, 0.783), (0.50, 0.014, 0.124), 0.002)
    piece(steel, (-0.429, side * 0.221, 0.76), (0.482, 0.005, 0.029), 0.001)
    piece(ink, (-0.429, side * 0.224, 0.762), (0.469, 0.002, 0.004))
    for z in (0.748, 0.772):
        piece(steel, (-0.429, side * 0.224, z), (0.48, 0.003, 0.003), 0.0006)
    for x in (-0.644, -0.478, -0.345, -0.211):
        piece(ink, (x, side * 0.224, 0.755), (0.003, 0.002), axis="y")
piece(oak, (-0.672, 0, 0.784), (0.018, 0.41, 0.123), 0.002)
face(0)
drawer = group("Drawer")
uv = drawer.data.uv_layers.active
for poly in drawer.data.polygons:
    if drawer.data.materials[poly.material_index] != oak:
        continue
    for i in poly.loop_indices:
        x, y, z = drawer.data.vertices[drawer.data.loops[i].vertex_index].co
        u = y + 0.216 if poly.center.x < -0.661 else x + 0.69
        v = y + 0.23 if poly.center.z < 0.731 else z - 0.68
        uv.data[i].uv = (u / 0.54, v / 0.46)


# ReKep, Fig. 6. Retain the casters, controller shelf and slotted frame
# up to the arm mounting plate. Omit the sensor rig from the illustration.
cy = -0.143
for x in (0.412, 0.824):
    for sign in (-1, 1):
        y = cy + sign * 0.272
        top = 0.616
        piece(rail, (x, y, (0.10 + top) / 2), (0.039, 0.039, top - 0.10), 0.002)
        piece(ink, (x, y + sign * 0.0196, (0.10 + top) / 2), (0.008, 0.001, top - 0.10))
        piece(steel, (x, y, 0.096), (0.05, 0.051, 0.009))
        piece(steel, (x, y, 0.082), (0.016, 0.02), axis="z")
        # Separate the fork plates, axle and tread so that the wheels read
        # as casters from either side of the cart.
        for dy in (-0.016, 0.016):
            beam(steel, (x, y + dy, 0.078), (x + 0.021, y + dy, 0.035), 0.022, 0.004)
        piece(ink, (x + 0.021, y, 0.035), (0.035, 0.027), axis="y")
        piece(steel, (x + 0.021, y, 0.035), (0.016, 0.039), axis="y")
    for z in (0.12, 0.595):
        piece(rail, (x, cy, z), (0.039, 0.508, 0.04), 0.0015)
        piece(ink, (x + (0.02 if x > 0.8 else -0.02), cy, z), (0.001, 0.509, 0.008))
for sign in (-1, 1):
    y = cy + sign * 0.272
    for z in (0.12, 0.595):
        piece(rail, (0.618, y, z), (0.375, 0.039, 0.04), 0.002)
        piece(ink, (0.618, y + sign * 0.0195, z), (0.376, 0.001, 0.008))
    for x in (0.412, 0.824):
        for z in (0.12, 0.595):
            piece(steel, (x, y + sign * 0.021, z), (0.04, 0.004, 0.041))
            piece(ink, (x, y + sign * 0.024, z), (0.005, 0.003), axis="y")
for x in (0.47, 0.55, 0.63, 0.71, 0.78):
    piece(rail, (x, cy, 0.596), (0.043, 0.51, 0.04), 0.0015)
    piece(ink, (x, cy, 0.6165), (0.009, 0.51, 0.001))
piece(ink, (0.61, cy, 0.15), (0.36, 0.511, 0.02), 0.004)
piece(ink, (0.657, cy, 0.211), (0.26, 0.423, 0.102), 0.006)
for y in (cy - 0.126, cy + 0.126):
    piece(rail, (0.525, y, 0.211), (0.04, 0.005), axis="x")
    piece(ink, (0.522, y, 0.211), (0.031, 0.004), axis="x")
piece(rail, (0.55, cy, 0.623), (0.193, 0.204, 0.014), 0.005)
piece(ink, (0.55, cy, 0.768), (0.062, 0.021), axis="z")
for x in (0.474, 0.626):
    for y in (cy - 0.079, cy + 0.079):
        piece(steel, (x, y, 0.631), (0.0055, 0.003), axis="z")
group("Wheeled platform")


# glTF joints inherit the URDF parent transform. Only joint angles and the
# drawer translation need animation tracks.
package, motion = map(Path, sys.argv[sys.argv.index("--") + 1 :])
path = json.loads(motion.read_text())
robot = ET.parse(package / "panda.urdf")
s.frame_end = len(path["frames"])
s.render.fps = 24


def numbers(node, key):
    return tuple(map(float, node.get(key, "0 0 0").split()))


def origin(node):
    if node is None:
        return Matrix.Identity(4)
    return (
        Matrix.Translation(numbers(node, "xyz"))
        @ Euler(numbers(node, "rpy")).to_matrix().to_4x4()
    )


def extrude_profile(mat, center, width, points, faces, bevel=0):
    """Extrude a finger profile (YZ coordinates in mm), retaining open cells."""
    bm = bmesh.new()
    vertices = [bm.verts.new((center - width / 2, y, z)) for y, z in points]
    for indices in faces:
        bm.faces.new([vertices[i] for i in indices])
    region = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    end = [v for v in region["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=end, vec=Vector((width, 0, 0)))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES")
    assert all(e.is_manifold for e in bm.edges)
    bm.transform(Matrix.Scale(0.001, 4))
    mesh = b.data.meshes.new("SM_" + mat.name)
    bm.to_mesh(mesh)
    bm.free()
    obj = b.data.objects.new(mesh.name, mesh)
    s.collection.objects.link(obj)
    mesh.materials.append(mat)
    parts.append(obj)
    return obj


def fin_ray(name):
    # The drawer clip shows the backs of the fingers. The chair and brush
    # clips show the white yokes, diagonal webs and rubber on the inside.
    # Work in one jaw's frame. Its straight inner face is exactly at y=0.
    points, faces = [], []

    def section(inside, outside, gap=False):
        # The flexible back arches from a broad shoulder to a tapered tip.
        back = 32 - 0.0027 * (outside - 13) ** 2
        i = len(points)
        points.extend([(0, inside), (1.55, inside), (back - 2, outside), (back, outside)])
        if i:
            for j in ([0, 2] if gap else [0, 1, 2]):
                k = i + j
                faces.append([k - 4, k - 3, k + 1, k])

    section(11, 11)
    for i in range(16):
        t = i / 15
        z = 20 + 87 * t * (0.65 + 0.35 * t)
        # Increase cell spacing and spread the webs through the curved back.
        dz = 4 * t + 58 * t * (1 - t) * (0.3 + 0.7 * t)
        section(z, z + dz, gap=i > 0)
        section(z + 1.35, z + dz + 1.35)
    section(115, 115)
    fin = extrude_profile(rubber, 0, 25, points, faces)
    fin.data.materials.append(grip)
    for poly in fin.data.polygons:
        if poly.normal.y < -0.999 and 0.024 < poly.center.z < 0.084:
            poly.material_index = 1
    # The thin cheeks of the yoke straddle the flexible root and stop
    # short of the lattice. Three socket heads are visible per side.
    cheek = [
        (0, 19), (0, 12), (6, 6), (24, 6), (33, 12), (33, 43),
        (31, 45), (27, 45), (25, 43), (24, 35), (22, 30), (19, 26),
        (15, 23), (10, 21), (2, 21),
    ]
    piece(white, (0, 0.016, 0.0065), (0.025, 0.024, 0.012), 0.001)
    for side in [-1, 1]:
        extrude_profile(white, 14.5 * side, 4, cheek, [range(len(cheek))], 0.45)
        for y, z in [(4, 16), (28, 16), (29, 41)]:
            p = (side * 0.0165, y / 1000, z / 1000)
            piece(steel, p, (0.00245, 0.0007), axis="x")
            piece(ink, p, (0.0011, 0.00085), axis="x", sides=6)
    jaw = group(name)
    if name == "panda_rightfinger":
        jaw.data.transform(Matrix.Rotation(pi, 4, "Z"))
    return jaw


links = {}
for link in robot.findall("link"):
    name = link.get("name")
    visual = link.find("visual")
    if visual is None:
        obj = b.data.objects.new(name, None)
        s.collection.objects.link(obj)
    elif name in ("panda_leftfinger", "panda_rightfinger"):
        obj = fin_ray(name)
    else:
        mesh = package / visual.find("geometry/mesh").get("filename").removeprefix(
            "package://"
        )
        import_panda_mesh(mesh)
        obj = b.context.object
        obj.data.transform(origin(visual.find("origin")))
        # Preserve the inset wrist trim and blue state light from the
        # execution frames. The corresponding CAD shells default to white.
        finishes = []
        trim = ("Part__Feature005_001_005_001", "Part__Feature002_005")
        for slot in obj.material_slots:
            src = slot.material
            if name == "panda_hand" and src.name.startswith(trim):
                finishes.append(satin)
            elif name == "panda_link6" and src.name.startswith("Face374_"):
                finishes.append(led)
            else:
                finishes.append(ink if src.diffuse_color[0] < 0.55 else white)
        colors = [white, ink, satin, led]
        indices = [
            colors.index(finishes[p.material_index]) if finishes else 0
            for p in obj.data.polygons
        ]
        obj.data.materials.clear()
        for mat in colors:
            obj.data.materials.append(mat)
        for poly, idx in zip(obj.data.polygons, indices):
            poly.material_index = idx
        b.ops.object.shade_smooth_by_angle(angle=0.65)
        if name == "panda_hand":
            parts.append(obj)
            for side in (-1, 1):
                for y in (-0.025, 0.025):
                    p = (side * 0.0178, y, 0.031)
                    piece(steel, p, (0.00265, 0.001), axis="x")
                    piece(ink, p, (0.0012, 0.0011), axis="x", sides=6)
            obj = group(name)
    obj.name = name
    links[name] = obj

links["panda_link0"].location = path["base"]
links["panda_link0"].rotation_euler.z = pi
for index, joint in enumerate(robot.findall("joint")):
    child = links[joint.find("child").get("link")]
    child.parent = links[joint.find("parent").get("link")]
    rest = origin(joint.find("origin"))
    child.rotation_mode = "QUATERNION"
    child.matrix_basis = rest
    if joint.get("type") == "prismatic":
        child.location += Vector(numbers(joint.find("axis"), "xyz")) * 0.011
    if child == links["panda_grasptarget"]:
        child.location.z = path["pinch"]
    if joint.get("type") == "revolute":
        axis = Vector(numbers(joint.find("axis"), "xyz"))
        for f, row in enumerate(path["frames"], 1):
            child.rotation_quaternion = (
                rest @ Matrix.Rotation(row[index + 1], 4, axis)
            ).to_quaternion()
            child.keyframe_insert("rotation_quaternion", frame=f)
for f, row in enumerate(path["frames"], 1):
    drawer.location.x = row[0]
    drawer.keyframe_insert("location", frame=f)


def shade_cavities(mesh):
    # Bake short-range occlusion in each rigid part's own frame. Shadows from
    # other moving parts would otherwise stick to the surface while scrubbing.
    tree = BVHTree.FromPolygons(
        [v.co for v in mesh.vertices], [p.vertices[:] for p in mesh.polygons]
    )
    colors = mesh.color_attributes.new(
        name="Occlusion", type="BYTE_COLOR", domain="POINT"
    )
    samples = []
    for i in range(32):
        r = sqrt((i + 0.5) / 32)
        a = i * 2.399963
        samples.append(Vector((r * cos(a), r * sin(a), sqrt(1 - r * r))))
    for v in mesh.vertices:
        start = v.co + v.normal * 0.00035
        rotate = Vector((0, 0, 1)).rotation_difference(v.normal)
        blocked = 0
        for ray in samples:
            distance = tree.ray_cast(start, rotate @ ray, 0.065)[3]
            if distance is not None:
                blocked += 1 - distance / 0.065
        value = 1 - 0.82 * blocked / len(samples)
        colors.data[v.index].color = (value, value, value, 1)
    return tree


def web_mesh(obj):
    mesh = obj.data.copy()
    if obj.name.startswith("panda_") and len(mesh.polygons) > 3100:
        # Keep the native CAD mesh in the .blend and simplify only the web copy.
        obj.data = mesh
        b.context.view_layer.objects.active = obj
        mod = obj.modifiers.new("Web mesh", "DECIMATE")
        mod.ratio = 3100 / len(mesh.polygons)
        b.ops.object.modifier_apply(modifier=mod.name)
        mesh = obj.data
    if obj not in (counter, drawer):
        for uv in list(mesh.uv_layers):
            mesh.uv_layers.remove(uv)
    tree = shade_cavities(mesh)
    if not obj.name.startswith("panda_"):
        return mesh
    # A single draw per moving link. Preserve the native finishes separately
    # in the editable .blend, and multiply them by occlusion on the web mesh.
    occlusion = mesh.color_attributes.active_color
    finish = mesh.color_attributes.new(name="Finish", type="BYTE_COLOR", domain="CORNER")
    for face in mesh.polygons:
        mat = mesh.materials[face.material_index]
        color = mat.diffuse_color
        # All vertices of a cell lie on its two open rims, so interpolating
        # their occlusion alone lights the entire cavity. Test its centre
        # against the opposite rib and attenuate only inward-facing walls.
        cavity = 1
        if mat == rubber and abs(face.normal.x) < 0.01:
            start = face.center + face.normal * 0.00005
            distance = tree.ray_cast(start, face.normal, 0.034)[3]
            if distance is not None:
                cavity = 0.085 + 0.22 * distance / 0.034
        for i in face.loop_indices:
            ao = cavity * occlusion.data[mesh.loops[i].vertex_index].color[0]
            finish.data[i].color = (color[0] * ao, color[1] * ao, color[2] * ao, 1)
    mesh.color_attributes.remove(occlusion)
    mesh.color_attributes.active_color = finish
    mesh.materials.clear()
    mesh.materials.append(soft if obj.name.endswith("finger") else shell)
    return mesh


s.frame_set(1)
shell = material("MAT_Panda_Vertex", (1, 1, 1), 0.065, 0.315)
soft = material("MAT_FinRay_Vertex", (1, 1, 1), rough=0.72)
originals = {obj: obj.data for obj in s.objects if obj.type == "MESH"}
for obj in originals:
    obj.data = web_mesh(obj)
raw = motion.parent / "drawer-full.glb"
b.ops.export_scene.gltf(
    filepath=str(raw),
    export_format="GLB",
    export_animation_mode="SCENE",
    export_anim_scene_split_object=False,
    export_anim_slide_to_zero=True,
    export_frame_range=True,
    export_yup=True,
    export_texcoords=True,
    export_image_format="JPEG",
    export_jpeg_quality=90,
    export_vertex_color="ACTIVE",
    export_force_sampling=True,
)
for obj, original in originals.items():
    web = obj.data
    obj.data = original
    b.data.meshes.remove(web)
pack = shutil.which("gltfpack") or str(motion.parent / "node_modules/.bin/gltfpack")
subprocess.run([
    pack, "-i", str(raw), "-o", str(out / "scene.glb"), "-kn", "-cc", "-ce", "ext",
    "-vpf", "-vp", "16", "-ar", "16", "-af", "0",
], check=True)


def aim(o, target=(-0.19, -0.055, 0.61)):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


# Round the printed edges and break up specular highlights on the native
# TPU material. Neither the tiny bevels nor the shader cost a web draw.
for name in ("panda_leftfinger", "panda_rightfinger"):
    jaw = links[name]
    verts = {
        i for face in jaw.data.polygons
        if jaw.data.materials[face.material_index] in (rubber, grip)
        for i in face.vertices
    }
    printed = jaw.vertex_groups.new(name="Fin Ray")
    printed.add(sorted(verts), 1, "REPLACE")
    mod = jaw.modifiers.new("Printed edge radii", "BEVEL")
    mod.limit_method = "VGROUP"
    mod.vertex_group = printed.name
    mod.width = 0.000135
    mod.segments = 2
    mod.harden_normals = True

nodes = rubber.node_tree.nodes
connect = rubber.node_tree.links.new
coords = nodes.new("ShaderNodeTexCoord")
coords.location = (-1020, 180)
grain = nodes.new("ShaderNodeTexNoise")
grain.location = (-750, 170)
grain.inputs["Scale"].default_value = 2800
grain.inputs["Detail"].default_value = 1
bump = nodes.new("ShaderNodeBump")
bump.location = (-450, 150)
bump.inputs["Strength"].default_value = 0.24
bump.inputs["Distance"].default_value = 0.000062
connect(coords.outputs["Object"], grain.inputs["Vector"])
connect(grain.outputs["Fac"], bump.inputs["Height"])
connect(bump.outputs["Normal"], nodes["Principled BSDF"].inputs["Normal"])


# The floor and cameras stay in the editable scene. The site supplies its
# own contact shadows and camera and uses the same orientation for detail.
s.world = b.data.worlds.new("Soft daylight")
s.world.color = (0.16, 0.18, 0.22)
b.ops.mesh.primitive_plane_add(size=24, location=(0, 0, -0.0005))
ground = b.context.object
ground.name = "SM_StudioFloor"
ground.data.materials.append(material("MAT_Studio_Slate", (0.086, 0.101, 0.135), rough=0.69))
for name, p, power, c, size in [
    ("Key", (1.15, -2, 3.25), 310, (1, 0.95, 0.88), 1.75),
    ("Fill", (-2, -1, 2), 125, (0.6, 0.8, 1), 2.1),
    ("Rim", (0.2, 2, 2.5), 214, (0.59, 0.78, 1), 1.4),
]:
    b.ops.object.light_add(type="AREA", location=p)
    l = b.context.object
    l.name = "LGT_" + name
    l.data.energy = power
    l.data.color = c
    l.data.size = size
    aim(l)

cameras = b.data.collections.new("COL_Cameras")
s.collection.children.link(cameras)


def camera(name, location, target, parent=None):
    obj = b.data.objects.new(name, b.data.cameras.new(name))
    cameras.objects.link(obj)
    obj.parent = parent
    obj.location = location
    obj.data.clip_start = 0.001
    aim(obj, target)
    return obj


detail = camera("CAM_FinRay", (-0.067, -0.626, 1.068), (-0.17, -0.143, 0.885), drawer)
detail.data.lens = 58
detail.data.dof.use_dof = True
detail.data.dof.focus_distance = 0.524
detail.data.dof.aperture_fstop = 22
s.camera = camera("CAM_Platform", (1.68, -5.2, 2.55), (-0.19, -0.055, 0.61))
s.camera.data.type = "ORTHO"
s.camera.data.ortho_scale = 2.95

for collection, members in [
    ("COL_Panda", links.values()),
    ("COL_Cart", [s.objects["Wheeled platform"]]),
    ("COL_Cabinetry", [s.objects["Cabinetry"], s.objects["Countertop appliances"], counter, drawer]),
]:
    col = b.data.collections.new(collection)
    s.collection.children.link(col)
    for obj in members:
        col.objects.link(obj)
        s.collection.objects.unlink(obj)

s.render.engine = "CYCLES"
s.cycles.samples = 32
s.cycles.use_denoising = True
s.view_settings.look = "AgX - Medium High Contrast"
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = (
    1200,
    810,
    100,
)
s.render.image_settings.file_format = "PNG"
s.render.image_settings.quality = 90
s.frame_set(57)
save_scene(motion.parent / "open-world.blend", motion.parent / "preview.png")
