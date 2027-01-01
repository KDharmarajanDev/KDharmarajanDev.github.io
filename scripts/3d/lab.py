"""Build editable Blender scenes and web exports from prepared robot descriptions."""

import bpy as b
from mathutils import Vector, Matrix, Euler, Quaternion
from math import pi, cos, sin, atan2
from pathlib import Path
import bmesh, json, sys, subprocess, shutil
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import PANDA_BOLTS, import_panda_mesh, optimize_panda_mesh, save_scene

root = Path(__file__).resolve().parents[2]
base = Path(sys.argv[sys.argv.index("--") + 1])


def read(name):
    return json.loads((base / (name + ".json")).read_text())


files = read("models")
out = root / "research-3d/assets/clusters"


def mat(name, rgb, metal=0, rough=0.35):
    m = b.data.materials.new(name)
    m.use_nodes = True
    c = tuple((int(rgb[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1.0,)
    m.diffuse_color = c
    shader = m.node_tree.nodes.get("Principled BSDF").inputs
    shader["Base Color"].default_value = c
    shader["Metallic"].default_value = metal
    shader["Roughness"].default_value = rough
    return m


def begin(name, count, rate):
    global \
        s, \
        white, \
        ink, \
        steel, \
        dark, \
        cap, \
        teal, \
        oak, \
        cream, \
        black, \
        orange, \
        gold, \
        purple, \
        polished, \
        cloth, \
        skin, \
        geo
    b.ops.wm.read_factory_settings(use_empty=True)
    s = b.context.scene
    s.name = "task_rollout"
    s.unit_settings.system = "METRIC"
    s.frame_start = 1
    s.frame_end = count
    s.render.fps = rate
    s.render.fps_base = 1
    geo = b.data.collections.new("COL_Geo_" + name)
    s.collection.children.link(geo)
    white = mat("Ceramic white", "F2F5F6", 0.14, 0.23)
    ink = mat("Carbon black", "232933", 0.28, 0.31)
    steel = mat("Satin aluminium", "B3BCC7", 0.69, 0.31)
    polished = mat("Polished steel", "D3DCE3", 0.87, 0.19)
    dark = mat("Machined graphite", "434856", 0.65, 0.27)
    cap = mat("UR joint caps", "69ADCF", 0.22, 0.3)
    teal = mat("Work mat", "32C5A6", 0.01, 0.54)
    oak = mat("Oak", "AC7B55", 0.0, 0.53)
    cream = mat("Canvas", "E6CCA4", 0, 0.6)
    black = mat("Rubber", "131923", 0.08, 0.5)
    orange = mat("Vermilion", "FF5931", 0.05, 0.21)
    gold = mat("Sunflower", "FFCA26", 0.03, 0.21)
    purple = mat("Handle", "7F48AC", 0.03, 0.52)
    cloth = mat("Drape", "D14259", 0, 0.66)
    skin = mat("Suture trainer", "F4E8DE", 0, 0.44)


def organize(o, name, parent=None):
    o.name = "SM_" + name
    if o.type == "MESH":
        o.data.name = o.name
    if geo not in o.users_collection:
        for col in list(o.users_collection):
            col.objects.unlink(o)
        geo.objects.link(o)
    o.parent = parent
    return o


def pivot(name, parent=None, pos=(0, 0, 0)):
    o = b.data.objects.new(name, None)
    geo.objects.link(o)
    o.empty_display_size = 0.012
    o.parent = parent
    o.location = pos
    return o


def shade(o):
    b.context.view_layer.objects.active = o
    b.ops.object.shade_smooth_by_angle(angle=0.69)
    return o


def piece(name, m, p, d, r=0, parent=None, axis=None, n=24):
    if axis:
        b.ops.mesh.primitive_cylinder_add(vertices=n, radius=d[0], depth=d[1])
    else:
        b.ops.mesh.primitive_cube_add(size=1)
    o = organize(b.context.object, name, parent)
    o.location = p
    if axis:
        o.rotation_euler = {"x": (0, pi / 2, 0), "y": (pi / 2, 0, 0), "z": (0, 0, 0)}[
            axis
        ]
    else:
        o.data.transform(Matrix.Diagonal((*d, 1)))
    o.data.materials.append(m)
    if r:
        mod = o.modifiers.new("Edge radius", "BEVEL")
        mod.width = r
        mod.segments = 2
        mod.harden_normals = True
    return o


def mesh(name, vertices, faces, mat, parent=None):
    data = b.data.meshes.new("SM_" + name)
    data.from_pydata(vertices, [], faces)
    data.update()
    o = b.data.objects.new("SM_" + name, data)
    geo.objects.link(o)
    o.parent = parent
    data.materials.append(mat)
    return o


def merge(name, objects):
    # Static assemblies share a draw per finish. Keep the moving parts separate.
    b.context.view_layer.update()
    b.ops.object.select_all(action="DESELECT")
    for part in objects:
        part.select_set(True)
    b.context.view_layer.objects.active = objects[0]
    b.ops.object.convert(target="MESH")
    b.ops.object.join()
    o = b.context.object
    o.name = "SM_" + name
    o.data.transform(o.matrix_basis)
    o.matrix_basis = Matrix.Identity(4)
    return o


def ring(name, profile, m, parent=None, n=36):
    verts = [
        (r * cos(i * 2 * pi / n), r * sin(i * 2 * pi / n), z)
        for r, z in profile
        for i in range(n)
    ]
    faces = []
    for j in range(len(profile) - 1):
        for i in range(n):
            a = j * n + i
            v = j * n + (i + 1) % n
            faces.append((a, v, v + n, a + n))
    return shade(mesh(name, verts, faces, m, parent))


def numbers(node, key):
    return tuple(map(float, node.get(key, "0 0 0").split()))


def origin(node):
    if node is None:
        return Matrix.Identity(4)
    return (
        Matrix.Translation(numbers(node, "xyz"))
        @ Euler(numbers(node, "rpy")).to_matrix().to_4x4()
    )


def weld(o, limit, epsilon=0.00002):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=epsilon)
    bmesh.ops.delete(
        bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"
    )
    bm.to_mesh(o.data)
    bm.free()
    b.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    b.context.view_layer.objects.active = o
    if len(o.data.polygons) > limit:
        mod = o.modifiers.new("Browser triangle target", "DECIMATE")
        mod.ratio = limit / len(o.data.polygons)
        b.ops.object.modifier_apply(modifier=mod.name)
    shade(o)


def mark_instrument(link, name, prefix, finishes):
    # Keep the tape and clips in the local URDF link so each follows its
    # corresponding slide without an extra animation track or draw call.
    pieces = [link]
    if name == "pitch_parallel_end_link":
        for side in (-1, 1):
            # The end-cap label is split at the small round centre button.
            pieces.append(piece("End tape", finishes["StripYellow"],
                                (-.004, -.39127, side * .0178),
                                (.020, .00042, .021), .0002, link.parent))
            for y in (-.362, -.295, -.228, -.161, -.094):
                pieces.append(piece("Rail screw", steel, (-.0105, y, side * .03565),
                                    (.0022, .0009), parent=link.parent, axis="z", n=10))
    elif name == "tool_base_link":
        for side in (-1, 1):
            pieces.append(piece("Release clip", steel, (side * .032, 0, -.01),
                                (.006, .017, .014), .001, link.parent))
        if prefix == "L_":
            pieces.append(piece("Caution label", gold, (0, -.01586, -.009),
                                (.029, .0004, .010), .00015, link.parent))
    if len(pieces) > 1:
        merge(prefix + name, pieces)


def robot(kind, parent, poses, prefix=""):
    path = Path(files[kind])
    doc = ET.parse(path)
    links = {}
    if kind == "panda":
        finishes = [mat("Panda enamel", "EBEDEC", 0.04, 0.33),
                    mat("Panda graphite", "252B32", 0.02, 0.41),
                    steel, mat("Wrist indicator", "29B8FF", 0, 0.23)]
    if kind == "ur5":
        casting = mat("Cast aluminium", "86919B", 0.56, 0.32)
    if kind == "psm":
        finishes = {
            "ClassicGray": mat("PSM shell", "CCCECF", 0.14, 0.33),
            "ToolGray": mat("PSM tool housing", "E5E9E5", 0.12, 0.32),
            "Black": ink, "SteelDark": dark, "Charcoal": black, "SiWhite": white,
            "Silver": polished,
            "Ultem": mat("Amber instrument adapter", "EBA533", 0.08, 0.28),
            # The CAD calls both strips yellow. Match the rig's actual tape.
            "StripYellow": mat("Left red ID", "FF2812") if prefix == "L_"
                else mat("Right green ID", "00DC85"),
        }
    for node in doc.findall("link"):
        name = node.get("name")
        if kind == "panda" and name.endswith("_sc"):
            continue
        vis = node.find("visual")
        src = vis.find("geometry/mesh") if vis is not None else None
        if src is None:
            o = pivot(prefix + name, parent)
        else:
            b.ops.object.select_all(action="DESELECT")
            if kind == "panda":
                o = organize(import_panda_mesh(base, name, finishes), prefix + name, parent)
            else:
                verts, faces, colors = [], [], []
                for v, f, idx in read(kind + "_" + name).values():
                    if kind == "ur5" and name == "base_link_inertia" and idx == 1:
                        # The dark submesh is a short length of power cable.
                        # Close the socket flush with the casting instead.
                        rim = len(verts)
                        for j in range(16):
                            angle = 2 * pi * j / 16
                            verts.append((0.0054 * cos(angle), -0.07315,
                                          0.0085 + 0.0054 * sin(angle)))
                        faces.append(tuple(range(rim, rim + 16)))
                        colors.append(3)
                        continue
                    start = len(verts)
                    verts.extend(v)
                    faces.extend([tuple(i + start for i in face) for face in f])
                    colors.extend([idx] * len(f))
                o = mesh(
                    prefix + name,
                    verts,
                    faces,
                    steel if kind in ("ur5", "robotiq") else polished,
                    parent,
                )
                if kind in ("ur5", "robotiq"):
                    o.data.materials.append(ink)
                    if kind == "ur5":
                        o.data.materials.append(cap)
                        o.data.materials.append(casting)
                    for poly, idx in zip(o.data.polygons, colors):
                        poly.material_index = idx
                elif kind == "psm":
                    slots = list(dict.fromkeys(colors))
                    o.data.materials.clear()
                    for key in slots:
                        o.data.materials.append(finishes[key])
                    for poly, key in zip(o.data.polygons, colors):
                        poly.material_index = slots.index(key)
                limit = 1640 if kind == "ur5" else 1150
                if kind == "psm" and not name.startswith("tool_"):
                    limit = 4200
                if kind == "robotiq":
                    limit = 1900 if name.endswith("base_link") else 600
            o.data.transform(origin(vis.find("origin")))
            if kind != "panda":
                weld(o, limit, 0.000002 if kind == "psm" else 0.00004)
            if kind == "psm":
                mark_instrument(o, name, prefix, finishes)
        links[name] = o
    for j in doc.findall("joint"):
        child = links.get(j.find("child").get("link"))
        prev = links.get(j.find("parent").get("link"))
        if not child or not prev:
            continue
        child.parent = prev
        child.rotation_mode = "QUATERNION"
        rest = origin(j.find("origin"))
        child.matrix_basis = rest
        mimic = j.find("mimic") if kind == "psm" else None
        driver = mimic.get("joint") if mimic is not None else j.get("name")
        if driver not in poses[0]:
            continue
        axis = Vector(numbers(j.find("axis"), "xyz"))
        for frame, q in enumerate(poses, 1):
            value = q[driver]
            if mimic is not None:
                value *= float(mimic.get("multiplier", 1))
            if kind == "psm":
                limits = j.find("limit")
                assert float(limits.get("lower")) <= value <= float(limits.get("upper")), (driver, value)
            if j.get("type") == "prismatic":
                child.location = (rest @ Matrix.Translation(axis * value)).translation
                child.keyframe_insert("location", frame=frame)
            else:
                quat = (rest @ Matrix.Rotation(value, 4, axis)).to_quaternion()
                # Pick the nearer quaternion sign without reprojecting a
                # repeated pose. Tiny roundoff here can turn into jitter
                # when the packer encodes a 90-degree joint rotation.
                if frame > 1 and quat.dot(child.rotation_quaternion) < 0:
                    quat.negate()
                child.rotation_quaternion = quat
                child.keyframe_insert("rotation_quaternion", frame=frame)
    return links


def move(obj, positions):
    for frame, pos in enumerate(positions, 1):
        obj.location = pos
        obj.keyframe_insert("location", frame=frame)


def drawers():
    data = read("transfer")
    begin("Transfer", len(data), 30)
    drape = mat("MAT_Fabric_Graphite", "23272B", rough=0.90)
    maple = mat("MAT_Wood_Maple", "DDA35A", rough=0.52)
    finish = maple.node_tree
    grain = finish.nodes.new("ShaderNodeTexImage")
    grain.image = b.data.images.load(str(base / "maple.jpg"))
    grain.location = (-440, 200)
    finish.links.new(grain.outputs["Color"], finish.nodes["Principled BSDF"].inputs["Base Color"])
    ivory = mat("MAT_Paint_Ivory", "FFF6DC", rough=0.42)
    red = mat("MAT_Paint_Poppy", "E53E25", rough=0.35)
    birch = mat("MAT_Wood_Birch", "E6BC88", rough=0.50)
    pull = mat("MAT_Metal_Oxide", "302921", 0.62, 0.34)

    def panel(name, parent, paint, xyz, dims, bevel=0.001):
        o = piece(name, paint, xyz, dims, bevel, parent)
        o.modifiers["Edge radius"].segments = 1
        return o

    def cabinet(case):
        # Pale case with an actual slot through the lid. The interior
        # and the moving back wall remain visible as the tray slides out.
        panel("Base", case, ivory, (0, 0, 0.006), (0.180, 0.202, 0.012))
        panel("Back", case, birch, (0, -0.096, 0.056), (0.154, 0.010, 0.088))
        for side in (-1, 1):
            panel("Side", case, ivory, (side * 0.083, -0.005, 0.056), (0.012, 0.192, 0.088))
        lid = panel("Lid", case, ivory, (0, 0, 0.105), (0.180, 0.202, 0.010))
        slot = piece("Slot", ink, (0, 0, 0.105), (0.068, 0.016, 0.025), parent=case)
        cut = lid.modifiers.new("Coin slot", "BOOLEAN")
        cut.object = slot
        cut.operation = "DIFFERENCE"
        b.context.view_layer.objects.active = lid
        b.ops.object.modifier_move_up(modifier=cut.name)
        b.ops.object.modifier_apply(modifier=cut.name)
        b.data.objects.remove(slot, do_unlink=True)
        # Exposed edges of the cut show the darker core under the paint.
        lid.data.materials.append(oak)
        for face in lid.data.polygons:
            if abs(face.normal.z) < 0.1 and face.center.length < 0.040:
                face.material_index = 1

    def tray(drawer):
        # Origin at the centre of the pull. The floor rests on the base
        # with 1 mm of clearance on each side of the birch runners.
        panel("Front", drawer, red, (0, -0.070, -0.022), (0.155, 0.012, 0.086), 0.002)
        panel("Floor", drawer, birch, (0, -0.164, -0.062), (0.152, 0.176, 0.008))
        panel("Rear", drawer, birch, (0, -0.248, -0.023), (0.136, 0.008, 0.070))
        for side in (-1, 1):
            panel("Runner", drawer, ivory, (side * 0.072, -0.164, -0.023), (0.008, 0.176, 0.070))
            piece("Escutcheon", pull, (side * 0.046, -0.062, 0), (0.010, 0.004),
                  parent=drawer, axis="y", n=12)
        # Bend a 12 mm steel rod in the XZ plane and lay it flat.
        half = [Vector((0.046, 0, 0.062))]
        for i in range(5):
            a = i * pi / 8
            half.append(Vector((0.034 + 0.012 * cos(a), 0, 0.012 * (1 - sin(a)))))
        rail = half + [Vector((-p.x, 0, p.z)) for p in reversed(half)]
        handle = tube("Pull", rail, 0.006, pull, 12)
        handle.rotation_euler.x = pi / 2
        handle.parent = drawer

    for i, name in enumerate(["panda", "ur5"]):
        frames = [row[name] for row in data]
        rig = pivot(name, None, ((i - 0.5) * 0.86 + 0.215, 0.191, 0))
        rig.rotation_euler.z = -pi / 2
        stand = pivot(name + "_Stand", rig)
        panel("Bench", stand, drape, (0.191, -0.215, -0.051), (0.834, 0.834, 0.066), 0.012)
        if name == "panda":
            panel("Mount", stand, steel, (-0.042, 0, -0.009), (0.250, 0.204, 0.018), 0.002)
            for x, y in PANDA_BOLTS:
                piece("Flange bolt", steel, (x, y, 0.0115), (0.0065, 0.008), parent=stand, axis="z", n=12)
                piece("Socket", ink, (x, y, 0.0156), (0.0033, 0.0004), parent=stand, axis="z", n=6)
            depth = 0.526
        else:
            piece("Mount", steel, (0, 0, -0.009), (0.084, 0.018), 0.001, stand, "z")
            depth = 0.544
        top = panel(name + "_Maple", rig, maple, (0.191, -0.630 + depth / 2, -0.009), (0.830, depth, 0.018), 0.003)
        for loop, uv in zip(top.data.loops, top.data.uv_layers.active.data):
            x, y, z = top.data.vertices[loop.vertex_index].co
            uv.uv = (0.5 + (x + z) / 0.854, 0.5 + (1 - 2 * i) * (y + z) / 0.568)
        if name == "panda":
            robot(name, rig, [row["q"] | row["grip"] for row in frames])
        else:
            links = robot(name, rig, [row["q"] for row in frames])
            robot("robotiq", links["tool0"], [row["grip"] for row in frames], "2F85_")
        x, y, _ = frames[0]["drawer"]
        case = pivot(name + "_Case", rig, (x, y - 0.165, 0))
        cabinet(case)
        drawer = pivot("SM_" + name + "_Drawer", rig)
        tray(drawer)
        move(drawer, [row["drawer"] for row in frames])


def replay_r1(track, name):
    # One observation per camera frame, in base coordinates.
    begin(name, len(track), 30)
    b.ops.import_scene.gltf(filepath=str(base / "r1.gltf"), import_shading="SMOOTH")
    columns = ["torso_link" + str(i + 1) for i in range(4)] + [
        side + "_arm_link" + str(i + 1) for side in ["left", "right"] for i in range(7)
    ]
    columns += [
        side + "_gripper_finger_link" + str(i + 1)
        for side in ["left", "right"]
        for i in range(2)
    ]
    # Apply the reconstructed URDF joints to the matching textured visual hierarchy.
    specs = {
        j.find("child").get("link"): j
        for j in ET.parse(base / "r1pro/r1pro.urdf").findall("joint")
    }
    for i, name in enumerate(columns):
        o = b.data.objects[name]
        spec = specs[name]
        axis = Vector(numbers(spec.find("axis"), "xyz")).normalized()
        rest = origin(spec.find("origin"))
        assert spec.find("parent").get("link") == o.parent.name
        assert (rest.translation - o.location).length < 1e-6
        o.rotation_mode = "QUATERNION"
        for f, row in enumerate(track, 1):
            angle = row[i if i < 18 else 18 + (i - 18) // 2] / 5000
            if i < 18:
                o.rotation_quaternion = rest.to_quaternion() @ Quaternion(axis, angle)
                o.keyframe_insert("rotation_quaternion", frame=f)
            else:
                o.location = (rest @ Matrix.Translation(axis * angle)).translation
                o.keyframe_insert("location", frame=f)
    # I3L supplies quantized positions with split UV vertices and no normals.
    # Work in metres: a micron-scale weld in raw integer coordinates falls
    # below float precision. The source vertex spacing is about 42 microns.
    cleaned = set()
    for o in list(s.objects):
        if o.type != "MESH":
            continue
        o.name = "SM_" + o.parent.parent.name
        if o.data not in cleaned:  # The four fingers share a mesh.
            cleaned.add(o.data)
            o.data.name = o.name
            o.data.transform(Matrix.Diagonal((*o.scale, 1)))
            # Keep per-corner UVs and split the normals at mechanical creases.
            weld(o, len(o.data.polygons), 0.000009)
        o.scale = (1, 1, 1)


def basket():
    import struct

    track = list(struct.iter_unpack("<20h", (base / "books.joints.bin").read_bytes()))[
        94:400
    ]
    replay_r1(track, "Basket")
    deck = [
        piece("Lab", ink, (0.07, 0, -0.033), (1.33, 1.05, 0.066), 0.032),
        piece("Support", dark, (0.375, 0, 0.064), (0.24, 0.48, 0.128), 0.01),
        piece("Lip", steel, (0.375, 0, 0.128), (0.248, 0.484, 0.006), 0.002),
        piece("Felt", ink, (0.375, 0, 0.135), (0.245, 0.481, 0.008), 0.002),
        piece("FloorTrim", steel, (0.07, 0, -0.043), (1.324, 1.044, 0.005), 0.002),
    ]
    merge("Floor", deck)
    tray = pivot("Basket")
    for frame in range(1, len(track) + 1):
        s.frame_set(max(157, frame))
        points = [
            b.data.objects[side + "_eef_link"].matrix_world.translation.copy()
            for side in ("left", "right")
        ]
        delta = points[0] - points[1]
        tray.rotation_euler.z = -atan2(delta.x, delta.y)
        # Let the basket rest flat on the support until both arms lift.
        midpoint = (points[0] + points[1]) * 0.5
        lift = max(0, min(1, (midpoint.z - 0.397) / 0.04))
        tray.rotation_euler.x = lift * atan2(delta.z, delta.xy.length)
        tray.location = midpoint - tray.rotation_euler.to_matrix() @ Vector(
            (0, 0, 0.256)
        )
        tray.location.z = max(0.139, tray.location.z)
        tray.keyframe_insert("location", frame=frame)
        tray.keyframe_insert("rotation_euler", frame=frame)
    s.frame_set(1)
    pieces = [piece("Base", cream, (0, 0, 0.008), (0.215, 0.405, 0.016), 0.006, tray)]
    for side in [-1, 1]:
        pieces.append(
            piece(
                "Panel",
                cream,
                (0.102 * side, 0, 0.111),
                (0.011, 0.404, 0.202),
                0.004,
                tray,
            )
        )
        pieces.append(
            piece(
                "Panel",
                cream,
                (0, side * 0.196, 0.111),
                (0.199, 0.014, 0.202),
                0.004,
                tray,
            )
        )
        pieces.append(
            piece(
                "Hem", oak, (0.102 * side, 0, 0.211), (0.012, 0.411, 0.007), 0.002, tray
            )
        )
        pieces.append(
            piece(
                "Hem", oak, (0, side * 0.196, 0.211), (0.2, 0.017, 0.007), 0.002, tray
            )
        )
        pieces.append(
            piece(
                "Clamp",
                steel,
                (0, side * 0.204, 0.179),
                (0.175, 0.007, 0.058),
                0.003,
                tray,
            )
        )
        for k in [-1, 1]:
            pieces.append(
                piece(
                    "Loop",
                    purple,
                    (k * 0.073, side * 0.204, 0.224),
                    (0.007, 0.057),
                    0.002,
                    tray,
                    "z",
                    12,
                )
            )
            for h in (0.164, 0.194):
                pieces.append(
                    piece(
                        "Bolt",
                        dark,
                        (k * 0.062, side * 0.208, h),
                        (0.005, 0.004),
                        0.001,
                        tray,
                        "y",
                        12,
                    )
                )
                pieces.append(
                    piece(
                        "Socket",
                        black,
                        (k * 0.062, side * 0.210, h),
                        (0.002, 0.001),
                        0,
                        tray,
                        "y",
                        6,
                    )
                )
        # Ribbed purple grips and metal backing plates visible in both wrist views.
        profile = [(0.001, -0.080)]
        for k in range(14):
            x = -0.080 + k * 0.16 / 14
            profile.extend([(0.008, x), (0.0105, x + 0.003), (0.0105, x + 0.008)])
        profile.extend([(0.008, 0.080), (0.001, 0.080)])
        handle = ring("Grip", profile, purple, tray, 12)
        handle.location = (0, 0.204 * side, 0.247)
        handle.rotation_euler.y = pi / 2
        pieces.append(handle)
    merge("BasketAssembly", pieces)


def tube(name, points, radius, finish, n=8):
    vertices = tube_vertices(points, radius, n)
    faces = []
    for k in range(len(points) - 1):
        for i in range(n):
            a = k * n + i
            h = k * n + (i + 1) % n
            faces.append((a, h, h + n, a + n))
    return shade(mesh(name, vertices, faces, finish))


def tube_vertices(points, radius, n):
    vs = []
    normal = Vector((0, 1, 0))
    for j, pos in enumerate(points):
        tangent = (
            points[min(j + 1, len(points) - 1)] - points[max(j - 1, 0)]
        ).normalized()
        normal = (normal - normal.dot(tangent) * tangent).normalized()
        up = tangent.cross(normal)
        r = radius[j] if isinstance(radius, list) else radius
        for i in range(n):
            phi = 2 * pi * i / n
            vs.append(pos + r * (cos(phi) * normal + sin(phi) * up))
    return vs


def psm_bench():
    """Shared extrusion rails behind the work surface. Top of pad tray at Z=0."""
    laminate = mat("Black phenolic top", "292A2D", 0.06, 0.59)
    parts = [
        piece("Top", laminate, (0, 0.073, -0.024), (0.88, 0.626, 0.036), 0.005),
        piece("Band", dark, (0, 0.073, -0.046), (0.874, 0.62, 0.008), 0.003),
        piece("Apron", black, (0, 0.352, -0.061), (0.848, 1.15, 0.022), 0.005),
        piece("Rear deck", ink, (0, 0.666, -0.041), (0.866, 0.55, 0.018), 0.003),
    ]
    for y in (0.428, 0.898):
        parts.append(piece("Transverse rail", steel, (0, y, -0.009), (0.88, 0.08, 0.08), 0.002))
        for delta in (-0.02, 0.02):
            parts.append(piece("T-slot", black, (0, y + delta, 0.031), (0.88, 0.007, 0.0008)))
            parts.append(piece("T-slot", black, (0, y - 0.04, delta - 0.009), (0.88, 0.0008, 0.007)))
        for x in (-0.44, 0.44):
            parts.append(piece("End cap", ink, (x, y, -0.009), (0.003, 0.078, 0.078), 0.001))
    for x in (-0.368, 0.368):
        for y in (-0.158, 0.866):
            parts.extend([
                piece("Adjuster", steel, (x, y, -0.082), (0.023, 0.020), 0.001, axis="z"),
                piece("Foot", black, (x, y, -0.10), (0.035, 0.020), 0.002, axis="z"),
            ])
    return parts


def psm_base(sign, bench, rcm):
    # Both bases sit on the same rear rails, turned slightly inward.
    heading = -pi/2 - sign * 0.13
    rotation = Matrix.Rotation(heading, 3, "Z")
    rcm_joint = ET.parse(files["psm"]).find("joint[@name='RCM_joint']")
    base_pos = rcm - rotation @ origin(rcm_joint.find("origin")).translation
    arm = pivot("LeftDriver" if sign < 0 else "RightDriver", pos=base_pos)
    arm.rotation_euler.z = heading

    def mount(name, finish, p, dims, bevel, axis=None):
        obj = piece(name, finish, base_pos + rotation @ Vector(p), dims, bevel, axis=axis, n=12)
        obj.rotation_euler.z = heading
        bench.append(obj)

    # Each plate spans both transverse rails.
    height = base_pos.z - 0.031
    mount("BasePlate", steel, (-0.076, 0, -height/2), (0.532, 0.192, height), 0.002)
    for x in (-0.304, -0.112, 0.164):
        for y in (-0.078, 0.078):
            mount("Bolt", ink, (x, y, 0.0022), (0.007, 0.0044), 0.0007, axis="z")
    return arm, rotation


def psm_pose(target, rcm, rotation, gap):
    # Analytic inverse of the Classic PSM parallelogram. In base coordinates
    # the shaft axis is Rx(-roll) Ry(pitch) [0, 0, -1]. Set the insertion
    # from the 431.8 mm mount-to-RCM length and 407.1 mm shaft plus LND.
    delta = rotation.transposed() @ (target - rcm)
    dx, dy, dz = delta
    roll = atan2(-dy, -dz)
    pitch = atan2(-dx, (dy*dy + dz*dz)**0.5)
    insertion = delta.length + 0.4318 - (0.4071 + 0.00882 + 0.0091 + 0.0078)
    # Match the original jaw plane, allowing shaft roll around the same axis.
    neutral = rotation @ Matrix.Rotation(-roll, 3, "X") @ Matrix.Rotation(pitch, 3, "Y")
    grip_x = (target - rcm).to_track_quat("Z", "Y") @ Vector((1, 0, 0))
    x, y, _ = neutral.transposed() @ grip_x
    return {
        "roll_joint": roll,
        "pitch_joint": pitch,
        "insertion_joint": insertion,
        "tool_roll_joint": atan2(-x, -y),
        "tool_jaw_joint": 0.29 * gap + 0.04,
    }


def surgical():
    begin("STITCH", 60, 12)
    # The demo uses a folded red sheet and an off-white slotted trainer.
    # Keep the working area flat, then lift the free edges around the pad.
    sheet = mat("MAT_Fabric_Scarlet", "D72937", rough=0.82)
    silicone = mat("MAT_Silicone_Ivory", "F5EDE8", rough=0.51)
    recess = mat("MAT_Silicone_Slit", "755D61", rough=0.76)
    screw = mat("MAT_Metal_Fastener", "35272C", 0.42, 0.26)
    from math import exp

    vertices, faces = [], []
    nx, ny = 52, 40
    for j in range(ny + 1):
        v = 2 * j / ny - 1
        for i in range(nx + 1):
            u = 2 * i / nx - 1
            # Long diagonal creases on the margins, with two loose corners.
            edge = u**6 + v**6
            curl = (0.001 + 0.005 * exp(-12 * (u - 0.68)**2)) * max(0, v)**6
            ripple = (0.00057 * sin(8*u + 3*v) + 0.00042 * cos(14*v - 5*u)) * edge
            fold = 0.0044 * exp(-115 * (v + 0.35*u - 0.9)**2) * u**2
            fold += 0.003 * exp(-180 * (0.65*v - 0.5*u - 0.85)**2) * v**2
            z = max(0.0002, 0.00155 + curl + ripple + fold)
            vertices.append((0.091*u + 0.0009*sin(v*4)*u**8,
                             0.066*v + 0.0008*sin(u*7)*v**6, z))
            if i and j:
                k = len(vertices) - 1
                faces.append((k-nx-2, k-nx-1, k, k-1))
    drape = shade(mesh("Drape", vertices, faces, sheet))
    hem = drape.modifiers.new("Thin folded edge", "SOLIDIFY")
    hem.thickness = 0.00032
    tray = [
        piece("Tray", ink, (0, 0, -0.003), (0.172, 0.127, 0.006), 0.002),
        drape,
    ]
    plate = piece("Patch", skin, (0, 0, 0.00355), (0.074, 0.072, 0.004), 0.0015)
    plate.rotation_euler.z = -0.56
    tray.append(plate)
    for sign in (-1, 1):
        for other in (-1, 1):
            x, y, _ = Matrix.Rotation(-0.56, 3, "Z") @ Vector((sign*0.031, other*0.030, 0))
            stud = ring("Fastener", [(0.004, 0.0054), (0.004, 0.0059),
                        (0.00355, 0.0065), (0.0026, 0.00695), (0.0012, 0.0071),
                        (0.0012, 0.0065)], screw, n=20)
            stud.location = (x, y, 0)
            tray.extend([stud, piece("Socket", black, (x, y, 0.0064),
                                    (0.00125, 0.00025), axis="z", n=6)])

    # The needle and thread share one circular channel. Its intersections
    # with the silicone surface are the entry and exit, in Blender metres.
    radius = 0.012
    surface = 0.01106
    bite = 0.51
    center = Vector((0, 0, surface + radius * cos(bite)))
    hole = radius * sin(bite)

    def arc(a):
        return Vector((radius * sin(a), 0, -radius * cos(a)))

    def blend(f, a, b):
        t = max(0, min(1, (f - a) / (b - a)))
        return t * t * (3 - 2 * t)

    # Cross section of a soft practice insert. Subdivide the straight sides
    # so the two lips can draw together progressively at the stitch.
    profile = [(8.3, 5.4), (8.3, 10), (8.12, 10.62), (7.68, 10.93),
               (7, 11.06), (4.35, 11.06), (1.9, 11.06), (1.42, 10.93),
               (1.21, 10.6), (1.21, 5.4)]
    rim = []
    for k in range(2):
        side = 1 - 2 * k
        rim.extend([((i / 16 + k) * pi, 23 * side) for i in range(17)])
        rim.extend([((k + 1) * pi, (23 - 2*i) * side) for i in range(1, 23)])
    verts = [(r*cos(a)/1000, (y + r*sin(a))/1000, h/1000)
             for r, h in profile for a, y in rim]
    n = len(rim)
    quads = []
    for layer in range(len(profile)):
        for i in range(n):
            a, c = layer*n + i, layer*n + (i+1) % n
            quads.append((a, c, (c+n) % len(verts), (a+n) % len(verts)))
    lips = mesh("SutureTrainer", verts, quads, silicone)

    # Cut the channels from the actual sweep of the curved needle. The
    # previous bite ends at the anchor of the new running stitch. Only
    # its left end uses the front row. Keep the new cut off the bevel.
    pitch = 0.010
    for j in range(3):
        centers = [center + arc(-0.92 + 1.84*i/48) - Vector((0, j*pitch, 0))
                   for i in range(25 if j == 2 else 49)]
        cutter = tube("Puncture", centers, 0.00055 if not j else 0.00046, recess, 12)
        bm = bmesh.new()
        bm.from_mesh(cutter.data)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(cutter.data)
        bm.free()
        b.context.view_layer.objects.active = lips
        mod = lips.modifiers.new("Needle channel", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cutter
        b.ops.object.modifier_apply(modifier=mod.name)
        b.data.objects.remove(cutter, do_unlink=True)

    for pt in lips.data.vertices:
        x, y, z = pt.co
        # The front of the slit already has a stitch in it.
        radial = Vector((x, min(0, y + 0.023), 0))
        inset = 0.00101 * (1 - blend(radial.length, 0.002, 0.0043)) * (1 - blend(y, -0.013, -0.003))
        pt.co -= radial.normalized() * inset
    shade(lips)
    lips.shape_key_add(name="Basis")
    # Close each mouth of the channel to a point on its own flat face.
    # The needle enters the right lip, crosses the slit and only then
    # breaks the top of the left lip. Start opening on the first sampled
    # frame at or past each surface so interpolation never leads the tip.
    # The eye follows 15 frames later.
    wall = 0.00121
    wall_z = center.z - (radius**2 - wall**2)**0.5
    for name, hit, x0, z0 in [
        ("Entry", 26, hole, surface),
        ("RightWall", 28, wall, wall_z),
        ("LeftWall", 29, -wall, wall_z),
        ("Exit", 30, -hole, surface),
    ]:
        seal = lips.shape_key_add(name=name, from_mix=False)
        for pt in seal.data:
            x, y, z = pt.co
            if abs(y) > 0.0006:
                continue
            if z0 == surface:
                on_rim = abs(z - z0) < 0.000002 and abs(x - x0) < 0.0014
            else:
                on_rim = abs(x - x0) < 0.000002 and abs(z - z0) < 0.0006
            if on_rim:
                pt.co = (x0, 0, z0)
        for f in range(60):
            seal.value = 1 - blend(f, hit, hit+1) + 0.5*blend(f, hit+15, hit+17)
            seal.keyframe_insert("value", frame=f+1)
    closure = lips.shape_key_add(name="Tension", from_mix=False)
    for pt in closure.data:
        x, y, z = pt.co
        weight = (1 - blend(abs(x), 0.002, 0.0043)) * blend(y, -0.013, -0.003) * (1 - blend(y, 0.002, 0.014))
        pt.co.x -= (1 if x > 0 else -1) * 0.00101 * weight
    for f in range(60):
        closure.value = blend(f, 45, 54)
        closure.keyframe_insert("value", frame=f+1)
    tray.append(piece("Seam", recess, (0, 0, 0.0056), (0.00255, 0.048, 0.00019)))
    filament = mat("Braided suture", "172E4B", rough=0.49)
    strand = 0.000255
    previous = [Vector((hole*(2*t-1), -pitch*(2-t), surface + 0.00035
                        + 0.00022*sin(pi*t) - 0.00068*(2*t-1)**16))
                for t in (i/32 for i in range(33))]
    tray.append(tube("PreviousStitch", previous, strand, filament))
    merge("TrainingPad", tray)

    needle = tube(
        "Needle",
        [arc(-1.51 + 3.02 * k / 48) for k in range(49)],
        [0.00051 * min(1, 0.12 + k / 6) for k in range(49)],
        polished,
        12,
    )
    for face in needle.data.polygons:
        face.use_smooth = True
    # Times in source GIF frames. Source camera positions are approximate in depth.
    marks = [
        (0, -0.005, 0.001, 0.021, 0.65),
        (4, -0.026, 0.001, 0.032, 0.38),
        (8, -0.037, 0.007, 0.056, 0.17),
        (12, 0.002, 0.006, 0.066, 0),
        (16, 0.003, 0.006, 0.065, 0),
        (20, 0.003, 0.004, 0.046, -0.60),
        (24, 0.001, 0.001, 0.029, -1.91),
        # Rotate around a stationary center until the eye clears the
        # far lip. Translation during this interval would tear the track.
        (26, *center, -1.51 - bite),
        (30, *center, -1.51 + bite),
        (34, *center, -0.09),
        (37, *center, 0.19),
        (41, *center, 1.51 - bite),
        (45, *center, 1.51 + bite),
        (47, *center, 2.27),
        (50, -0.018, 0, 0.044, 1.37),
        (53, -0.018, 0.002, 0.065, 0.48),
        (55, 0.002, 0.004, 0.067, 0),
        (59, 0.002, 0.004, 0.066, 0),
    ]

    def state(f):
        for a, c in zip(marks, marks[1:]):
            if a[0] <= f <= c[0]:
                t = (f - a[0]) / (c[0] - a[0])
                return Vector(a[1:4]).lerp(Vector(c[1:4]), t), a[4] * (1 - t) + c[4] * t

    def grip(f, sign):
        p, rot = state(f)
        return p + Matrix.Rotation(rot, 3, "Y") @ arc(1.23 * sign)

    for f in range(60):
        p, rot = state(f)
        needle.location = p
        needle.rotation_euler.y = rot
        needle.keyframe_insert("location", frame=f + 1)
        needle.keyframe_insert("rotation_euler", frame=f + 1)
    bench = psm_bench()
    for sign in [-1, 1]:
        rcm = Vector((sign * 0.072, 0.112, 0.198))
        arm, rotation = psm_base(sign, bench, rcm)
        poses = []
        for f in range(60):
            # Close the receiving driver before releasing the other one.
            # Both hold the needle at frames 12–15, 34–37 and 55–59.
            if sign < 0:
                free = blend(f, 15, 21) * (1 - blend(f, 28, 34))
                gap = blend(f, 15, 17) * (1 - blend(f, 32, 34))
            else:
                free = 1 - blend(f, 5, 10) + blend(f, 37, 43) * (1 - blend(f, 47, 53))
                gap = 1 - blend(f, 10, 12) + blend(f, 37, 39) * (1 - blend(f, 53, 55))
            target = grip(f, sign).lerp(Vector((sign * 0.048, 0.01, 0.065)), free)
            poses.append(psm_pose(target, rcm, rotation, gap))
        robot("psm", arm, poses, "L_" if sign < 0 else "R_")
    merge("PSMBench", bench)

    # Follow the eye down to the entry, around the buried channel and out
    # through the exit. Keep both punctures fixed when pulling up the slack.
    def thread(f):
        p, rot = state(f)
        end = p + Matrix.Rotation(rot, 3, "Y") @ arc(1.51)
        start = Vector((-hole, -pitch, surface))
        eye_angle = 1.51 - rot
        tension = blend(f, 45, 54)
        contact = f >= 41
        entry = center + arc(bite)
        line = [start]
        # A small turn at each end lets the thread lie on the silicone
        # instead of cutting across it as the free part of the loop shrinks.
        first = start + Vector((-0.00035, 0, 0.00048))
        tip = entry if contact else end
        loose = 1 - tension
        a = first + Vector((0.008 + 0.022*loose, 0.006 - 0.028*loose, 0.0002))
        b = tip + Vector((0.002 + 0.026*loose, -0.009*loose, 0.00065 + 0.007*loose))
        # While the needle is in the air, let the thread hang down from
        # the eye. Ease into the descending tangent before it enters.
        b.z -= max(0.0, end.z - surface) * (1 - blend(f, 35, 41)) * 0.89
        for i in range(73):
            t = i/72
            pt = first*(1-t)**3 + a*(3*t*(1-t)**2) + b*(3*t*t*(1-t)) + tip*t**3
            if 0 < i < 72:
                d = (pt.x**2 + max(0, abs(pt.y)-0.023)**2)**0.5
                floor = surface + strand - 0.00535 * blend(d, 0.0072, 0.016)
                pt.z = max(floor, pt.z - loose*0.010*sin(pi*t)**2)
            line.append(pt)

        if contact:
            stop = max(-bite, eye_angle) if f <= 45 else -bite
            for i in range(1, 33):
                line.append(center + arc(bite + (stop-bite)*i/32))
            if f > 45:
                if f <= 47:
                    line.extend(center + arc(-bite + (eye_angle + bite)*i/8) for i in range(1, 9))
                else:
                    exit_pt = center + arc(-bite)
                    bend = exit_pt + Vector((-0.004, 0, 0.0026))
                    for i in range(1, 33):
                        t = i/32
                        line.append(exit_pt*(1-t)**2 + bend*(2*t*(1-t)) + end*t*t)

        # Pin the same cross sections to the entry and exit on every pose.
        # Otherwise the GLB interpolates a moving vertex across solid silicone
        # between two correct keyframes as the length of the loop changes.
        lengths = [0.0]
        for a, b in zip(line, line[1:]):
            lengths.append(lengths[-1] + (b-a).length)
        total = lengths[-1]
        entry_dist = lengths[73]
        exit_dist = lengths[105] if contact else total
        entry_dist = min(entry_dist, total - 0.00065)
        exit_dist = min(exit_dist, total - 0.0004)
        # Ease the new sections into place while the eye is still above
        # the surface. Leave a little length even at the instant of entry.
        approach = blend(f, 35, 41)
        entry_dist += (total*48/112 - entry_dist) * (1-approach)
        exit_dist += (total*72/112 - exit_dist) * (1-approach)
        j = 1
        points = [start]
        for low, high, count in ((0, entry_dist, 48), (entry_dist, exit_dist, 24),
                                 (exit_dist, total, 40)):
            for i in range(1, count+1):
                distance = min(total, low + (high-low)*i/count)
                while lengths[j] < distance:
                    j += 1
                t = (distance - lengths[j-1]) / (lengths[j] - lengths[j-1])
                points.append(line[j-1].lerp(line[j], t))
        points[-1] = end
        return points

    # The fine strand is a continuous surface. Sharing normals around the
    # circumference also avoids carrying a vertex per face in every shape key.
    cord = tube("Suture", thread(0), strand, filament, 8)
    for face in cord.data.polygons:
        face.use_smooth = True
    cord.shape_key_add(name="Basis")
    # Keep the thread attached after packing. Fractional weights introduce
    # visible drift at the needle eye, so each source frame has its own key.
    for frame in range(1, s.frame_end):
        key = cord.shape_key_add(name="Pass_" + str(frame))
        for p, v in zip(key.data, tube_vertices(thread(frame), strand, 8)):
            p.co = v
        for j in range(frame - 1, min(s.frame_end, frame + 2)):
            key.value = float(j == frame)
            key.keyframe_insert("value", frame=j + 1)
    for curve in cord.data.shape_keys.animation_data.action.fcurves:
        for k in curve.keyframe_points:
            k.interpolation = "LINEAR"


def combine_rigid_parts():
    # Only the web copy needs batching. Never merge across a moving joint.
    groups = {}
    for obj in s.objects:
        if obj.type != "MESH" or not obj.parent:
            continue
        link = obj.parent
        while link.parent and not link.animation_data:
            link = link.parent
        if link.name == "Basket":
            continue
        groups.setdefault(link, []).append(obj)
    for link, objects in groups.items():
        if len(objects) == 1:
            continue
        for obj in objects:
            local = link.matrix_world.inverted() @ obj.matrix_world
            obj.data = obj.data.copy()
            obj.data.transform(local)
            obj.parent = link
            obj.matrix_basis = Matrix.Identity(4)
        merge(link.name + "_Visuals", objects)


def batch_psm():
    # In this demonstration the pitch and yaw wrists are locked straight.
    # Keep the complete URDF hierarchy in Blender, but only pay for a single
    # wrist draw in the web model. The moving jaws stay separate children.
    for side in ("L_", "R_"):
        roll, pitch, yaw = (s.objects[f"SM_{side}tool_wrist_{axis}_link"]
                            for axis in ("roll", "pitch", "yaw"))
        assert not pitch.animation_data and not yaw.animation_data
        mount = s.objects[side + "tool_gripper_mount_link"]
        transform = mount.matrix_world.copy()
        mount.parent = roll
        mount.matrix_world = transform
        b.ops.object.select_all(action="DESELECT")
        for obj in (roll, pitch, yaw):
            obj.select_set(True)
        b.context.view_layer.objects.active = roll
        b.ops.object.join()


def bake_finishes():
    # One primitive per rigid body for untextured, multi-finish parts.
    for o in s.objects:
        if o.type != "MESH" or len(o.data.materials) < 2:
            continue
        finishes = list(o.data.materials)
        if any(n.type == "TEX_IMAGE" for m in finishes for n in m.node_tree.nodes):
            continue
        colors = o.data.color_attributes.new(
            name="Finish", type="BYTE_COLOR", domain="CORNER"
        )
        for face in o.data.polygons:
            color = finishes[face.material_index].diffuse_color
            for i in face.loop_indices:
                colors.data[i].color = color
        o.data.materials.clear()
        o.data.materials.append(mat("Finish", "FFFFFF", 0.19, 0.38))


def optimize_r1_scene():
    # Trade detail on the stationary undercarriage for the objects in close-up.
    # Do this after saving the full-resolution Blender scene.
    if "COL_Kitchen" in b.data.collections:
        weld(s.objects["SM_base_link"], 9600, 0.000009)
    combine_rigid_parts()
    if "COL_Kitchen" in b.data.collections:
        from breakfast import batch_kitchen

        batch_kitchen()
    # The R1 shells are already simplified. Further edge collapses break the
    # seams between the white arm panels and the dark joints.
    for obj in list(s.objects):
        if obj.type == "MESH" and obj.parent and obj.parent.name == "Basket":
            weld(obj, int(len(obj.data.polygons) * 0.55), 0.000009)


def finish(folder, eye, aim, width):
    def look(o):
        o.rotation_euler = (
            (Vector(aim) - o.location).to_track_quat("-Z", "Y").to_euler()
        )

    s.frame_set(1)
    for o in list(s.objects):
        if o.animation_data and o.animation_data.action:
            o.animation_data.action.name = "AN_" + o.name
        if o.type == "MESH":
            assert len(o.data.polygons) > 0, o.name
            o.data.validate()
    s.world = b.data.worlds.new("Studio")
    s.world.color = (0.019, 0.029, 0.046)
    for p, power, c in [
        ((1, -2, 3), 145, (1, 0.94, 0.88)),
        ((-2, -1, 2), 115, (0.6, 0.8, 1)),
        ((0, 2, 2), 206, (0.5, 0.8, 1)),
    ]:
        b.ops.object.light_add(
            type="AREA", location=Vector(p) * width * 0.61 + Vector(aim)
        )
        l = b.context.object
        l.data.energy = power * (width * 0.61) ** 2
        l.data.color = c
        l.data.size = width
        look(l)
    b.ops.object.camera_add(location=eye)
    s.camera = b.context.object
    look(s.camera)
    s.camera.data.type = "ORTHO"
    s.camera.data.ortho_scale = width
    s.camera.data.clip_start = 0.001
    s.render.engine = "CYCLES"
    s.cycles.samples = 32
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = (
        960,
        650,
        100,
    )
    if folder == "interactive-learning":
        s.render.resolution_x, s.render.resolution_y = 1600, 1440
        if "Bowl" in s.objects:
            detail = s.camera.copy()
            detail.data = s.camera.data.copy()
            s.collection.objects.link(detail)
            detail.name = "CAM_Transfer"
            detail.data.type = "PERSP"
            detail.data.lens = 62
            target = Vector((0.54, -0.21, 1.046))
            detail.location = target + Vector((-0.779, -1.242, 1.509))
            detail.rotation_euler = (target - detail.location).to_track_quat("-Z", "Y").to_euler()
    if folder == "surgical":
        s.render.resolution_x, s.render.resolution_y = 1440, 1050
        detail = s.camera.copy()
        detail.data = s.camera.data.copy()
        s.collection.objects.link(detail)
        detail.name = "CAM_Handoff"
        detail.location = (0.047, -0.232, 0.148)
        detail.rotation_euler = (Vector((0, 0, 0.033)) - detail.location).to_track_quat("-Z", "Y").to_euler()
        detail.data.ortho_scale = 0.226
    s.render.image_settings.file_format = "PNG"
    s.frame_set(
        {"surgical": 15, "interactive-learning": 303 if "Bowl" in s.objects else 209}.get(
            folder, int(s.frame_end * 0.52)
        )
    )
    save_scene(base / (folder + ".blend"), base / (folder + ".png"))
    if folder == "interactive-learning" and "Bowl" in s.objects:
        s.camera = s.objects["CAM_Transfer"]
        s.render.resolution_x, s.render.resolution_y = 1440, 960
        s.render.filepath = str(base / "breakfast-transfer.png")
        b.ops.render.render(write_still=True)
    s.frame_set(1)
    r1 = folder == "interactive-learning"
    if r1:
        optimize_r1_scene()
    if folder == "surgical":
        batch_psm()
    if folder == "cross-embodiment":
        # Keep the panels editable in Blender. Batch only the rigid parts
        # of each assembly for the web, leaving the animated pivots intact.
        for part in [*(f"link{i}" for i in range(8)), "hand", "leftfinger", "rightfinger"]:
            optimize_panda_mesh(s.objects["SM_panda_" + part], dual=True)
        worktops = []
        for name in ("panda", "ur5"):
            for key in (name + "_Stand", name + "_Case", "SM_" + name + "_Drawer"):
                merge(key.removeprefix("SM_") + "_Assembly", list(s.objects[key].children))
            top = s.objects["SM_" + name + "_Maple"]
            transform = top.matrix_world.copy()
            top.parent = None
            top.matrix_world = transform
            worktops.append(top)
        merge("Maple", worktops)
    bake_finishes()
    target = out / folder / "scene.glb"
    raw = base / "r1-full.glb" if r1 else target
    if folder == "cross-embodiment":
        raw = base / "drawers-full.glb"
    if folder == "surgical":
        raw = base / "surgical-full.glb"
    b.ops.export_scene.gltf(
        filepath=str(raw),
        export_format="GLB",
        export_animation_mode="SCENE",
        export_anim_scene_split_object=False,
        export_anim_slide_to_zero=True,
        export_frame_range=True,
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_vertex_color="ACTIVE",
        export_normals=True,
        export_image_format="JPEG",
        export_jpeg_quality=88,
        export_force_sampling=True,
        export_optimize_animation_size=True,
    )
    if raw != target:
        pack = shutil.which("gltfpack") or str(base / "node_modules/.bin/gltfpack")
        subprocess.run(
            [
                pack,
                "-i",
                str(raw),
                "-o",
                str(target),
                "-cc",
                "-ce",
                "ext",
                "-vpf",
                "-vp",
                "16",
                "-vt",
                "16",
                "-ar",
                "16",
                *(["-vn", "12"] if folder == "cross-embodiment" else []),
                *(["-at", "24"] if folder == "surgical" else []),
                "-af",
                "0",
            ],
            check=True,
        )


if __name__ == "__main__":
    which = sys.argv[-1]
    if which in ["all", "drawers"]:
        drawers()
        finish("cross-embodiment", (1.13, -4, 2.43), (0, 0, 0.245), 2.18)
    if which in ["all", "breakfast"]:
        import breakfast
        breakfast.build()
    if which == "basket":
        basket()
        finish("interactive-learning", (2.65, -3.62, 2), (0.065, 0, 0.65), 2.29)

    if which in ["all", "surgical"]:
        surgical()
        finish("surgical", (2.55, -1.15, 1.46), (0, 0.345, 0.19), 1.67)
