"""Breakfast Bowls, recorded R1 Pro poses from I3L episode 14.

Run with Blender in background mode, passing the prepared inputs after --.
Dimensions and prop poses are estimates in metres, in the fixed robot frame.
"""

from math import pi, cos, sin, atan2, sqrt
from pathlib import Path
from struct import iter_unpack
import sys

import bpy
from mathutils import Vector, Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lab
from lab import mat, piece, ring, mesh, pivot

FIRST, STOP = 1080, 1520
TOP = 0.848
PLATE = (0.563, -0.426)
LOAF_HEIGHT = 0.031


def ceramic(name, profile, finish, parent=None, n=24):
    # Revolve the underside, foot, outer wall, rolled lip and inner wall.
    obj = ring(name, profile, finish, parent, n)
    lab.weld(obj, 10000)
    return obj


def paint(obj, layer, colors):
    # Use the same linear colors in Cycles and in the packed web mesh.
    tint = obj.data.color_attributes.new(name=layer, type="BYTE_COLOR", domain="POINT")
    assert len(colors) == len(tint.data)
    for entry, color in zip(tint.data, colors):
        entry.color = (*color, 1)
    tree = obj.active_material.node_tree
    paint = tree.nodes.new("ShaderNodeVertexColor")
    paint.layer_name = tint.name
    paint.location = (-560, 320)
    tree.links.new(paint.outputs["Color"], tree.nodes["Principled BSDF"].inputs["Base Color"])


def grain(finish, scale, depth):
    # Sub-millimetre relief for the Cycles close-up. The web mesh keeps
    # just the baked variation in color and the modelled ridges.
    tree = finish.node_tree
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.location = (-840, -180)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 3
    bump = tree.nodes.new("ShaderNodeBump")
    bump.location = (-480, -180)
    bump.inputs["Distance"].default_value = depth
    tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], tree.nodes["Principled BSDF"].inputs["Normal"])


def kitchen():
    # The I3L wide shot shows a tall refrigerator, a dish rack, the
    # preparation surface and a single stainless basin in that order.
    porcelain = mat("MAT_Lacquer_Ivory", "EDECE9", rough=0.39)
    quartz = mat("MAT_Quartz", "F4F0E9", rough=0.31)
    grain(quartz, 130, 0.00014)
    gunmetal = mat("MAT_Metal_Graphite", "56585B", 0.75)
    satin = mat("MAT_Metal_Brushed", "BFC2C3", 0.79, 0.42)
    recess = mat("MAT_ToeKick", "676968", 0.1)
    tray = mat("MAT_Drainboard", "D7DBDA")
    blue = mat("MAT_Plastic_Cobalt", "397CCA")
    red = mat("MAT_Plastic_Poppy", "DF3528")
    green = mat("MAT_Plastic_Fern", "3FAA55")
    objects = []

    def box(name, m, p, d, bevel=0):
        o = piece(name, m, p, d, bevel)
        if bevel and bevel < 0.005:
            o.modifiers["Edge radius"].segments = 1
        objects.append(o)
        return o

    def rod(name, m, p, r, h, axis="z", n=16):
        o = piece(name, m, p, (r, h), axis=axis, n=n)
        lab.shade(o)
        objects.append(o)
        return o

    def pull(x, y, z, width, vertical=True):
        # Short standoffs inset slightly from the end of the bar.
        box("Pull", lab.steel, (x, y, z), (0.016, 0.016 if vertical else width,
                                           width if vertical else 0.016), 0.002)
        for side in [-1, 1]:
            end = side * (width * 0.5 - 0.018)
            box("StandOff", lab.steel, (x + 0.019, y if vertical else y + end,
                                        z + end if vertical else z), (0.038, 0.01, 0.01))

    # Fridge with split doors and dark reveals. Cabinet handles project toward -X.
    box("FridgeBody", satin, (0.66, 0.785, 0.927), (0.708, 0.66, 1.806), 0.013)
    box("FridgeToe", lab.ink, (0.663, 0.785, 0.032), (0.605, 0.565, 0.064))
    box("FridgeGasket", lab.ink, (0.298, 0.785, 0.966), (0.02, 0.644, 1.700))
    for z, height in [(0.365, 0.516), (1.229, 1.196)]:
        box("FridgeDoor", satin, (0.273, 0.785, z), (0.048, 0.657, height), 0.009)
        pull(0.214, 0.504, 0.82 if z > 1 else 0.442, 0.298)
    # Low cabinet and enclosed backsplash. The countertop is split around
    # the width of the basin, leaving an actual opening and inset rim.
    box("Base", recess, (0.707, -0.448, 0.047), (0.552, 1.744, 0.094))
    box("Cabinet", porcelain, (0.704, -0.448, 0.384), (0.593, 1.77, 0.59))
    box("DrawerCase", porcelain, (0.704, -0.109, 0.74), (0.593, 1.092, 0.122))
    box("SinkCase", porcelain, (0.704, -1.31, 0.74), (0.593, 0.046, 0.122))
    box("SinkBack", porcelain, (0.989, -0.968, 0.74), (0.022, 0.645, 0.122))
    for y in (0.428, -1.325):
        box("SideRail", porcelain, (0.704, y, 0.808), (0.593, 0.015, 0.015))
    box("Reveal", recess, (0.407, -0.448, 0.807), (0.005, 1.734, 0.015))
    box("Wall", porcelain, (1.005, -0.448, 1.263), (0.025, 1.77, 0.938))
    box("Backsplash", quartz, (0.978, -0.448, 0.91), (0.030, 1.77, 0.126), 0.002)
    # The head camera shows a low, glass-fronted appliance set back inside
    # a white cubby under the dish rack. Only its face is visible.
    box("ApplianceRecess", lab.black, (0.405, 0.213, 0.64), (0.006, 0.441, 0.345))
    for y in (0.001, 0.425):
        box("CavitySide", porcelain, (0.385, y, 0.64), (0.043, 0.016, 0.344))
    box("CavityShelf", quartz, (0.382, 0.213, 0.472), (0.049, 0.439, 0.014), 0.001)
    box("MicrowaveFrame", satin, (0.395, 0.213, 0.635), (0.023, 0.401, 0.271), 0.004)
    box("DoorSeal", lab.black, (0.383, 0.246, 0.635), (0.009, 0.327, 0.245), 0.003)
    glass = mat("MAT_Glass_Smoked", "393D44", 0.35, 0.19)
    box("SmokedWindow", glass, (0.377, 0.262, 0.636), (0.005, 0.256, 0.194), 0.004)
    box("Keypad", gunmetal, (0.382, 0.049, 0.635), (0.007, 0.055, 0.244), 0.002)
    box("Display", lab.black, (0.378, 0.049, 0.711), (0.003, 0.049, 0.034))
    for i in range(4):
        for j in (-1, 0, 1):
            box("Key", satin, (0.378, 0.049 + 0.014*j, 0.66 - i*0.022),
                (0.003, 0.009, 0.011))
    box("Release", lab.steel, (0.377, 0.049, 0.55), (0.006, 0.045, 0.024), 0.002)
    box("DoorPull", lab.ink, (0.356, 0.105, 0.635), (0.015, 0.015, 0.212), 0.003)
    for z in (0.535, 0.735):
        box("DoorSupport", lab.ink, (0.37, 0.105, z), (0.028, 0.015, 0.014))
    for y, z, h in [(0.213, 0.278, 0.372), (-0.23, 0.718, 0.191),
                    (-0.23, 0.493, 0.246), (-0.23, 0.228, 0.272)]:
        box("Drawer", porcelain, (0.391, y, z), (0.031, 0.437, h), 0.003)
        pull(0.34, y, z + 0.036, 0.213, False)
    for y, sign in [(-0.673, -1), (-1.116, 1)]:
        box("Cupboard", porcelain, (0.391, y, 0.454), (0.031, 0.437, 0.724), 0.003)
        pull(0.34, y + sign * 0.17, 0.63, 0.257)
    # Sink centered at x=.66 and y=-.966, 40 x 55 cm.
    for x, y, w, d in [
        (0.678, -0.1245, 0.644, 1.133), (0.678, -1.291, 0.644, 0.10),
        (0.408, -0.966, 0.104, 0.55), (0.93, -0.966, 0.14, 0.55),
    ]:
        box("Worktop", quartz, (x, y, TOP-0.017), (w, d, 0.034), 0.0015)
    # Rounded stamped sink, from the flat drain pan to the folded lip.
    verts, faces = [], [tuple(range(16))]
    for inset, height in [(0.044, 0.68), (0.027, 0.685), (0.02, 0.7),
                          (0.012, 0.837), (0.008, 0.846), (0.003, 0.851),
                          (-0.012, 0.851), (-0.013, TOP)]:
        for corner, (sx, sy) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
            for i in range(4):
                a = (corner + i / 3) * pi / 2
                verts.append((0.66 + sx * (0.17 - inset) + 0.03 * cos(a),
                              -0.966 + sy * (0.245 - inset) + 0.03 * sin(a), height))
                j = len(verts) - 1
                if j >= 16:
                    k = j + 1 if j % 16 < 15 else j - 15
                    faces.append((j - 16, j, k, k - 16))
    basin = mesh("Basin", verts, faces, satin)
    lab.weld(basin, 10000)
    objects.append(basin)
    rod("DrainTrim", lab.polished, (0.68, -0.966, 0.682), 0.048, 0.005, n=24)
    rod("Drain", lab.ink, (0.68, -0.966, 0.685), 0.035, 0.002, n=24)
    rod("Stopper", satin, (0.68, -0.966, 0.689), 0.024, 0.007)
    rod("TapCollar", lab.polished, (0.917, -0.966, 0.853), 0.035, 0.011)
    rod("Tap", lab.polished, (0.917, -0.966, 0.933), 0.024, 0.17)
    rod("Spout", lab.polished, (0.825, -0.966, 0.978), 0.016, 0.184, "x")
    rod("Aerator", lab.steel, (0.734, -0.966, 0.964), 0.017, 0.032)
    box("Lever", lab.steel, (0.876, -0.966, 1.02), (0.123, 0.022, 0.008), 0.003)
    # Leave the side facing the viewer open to expose the whole work area.
    box("Upper", porcelain, (0.847, -0.027, 1.605), (0.313, 0.92, 0.455), 0.004)
    for y, sign in [(-0.256, 1), (0.202, -1)]:
        box("UpperDoor", quartz, (0.681, y, 1.605), (0.024, 0.452, 0.454), 0.002)
        pull(0.634, y + sign * 0.18, 1.515, 0.208)
    # Breakfast Bowls wide view and head camera. The brushed paper-towel
    # housing has a notched lower lip, a side lock and a green compost decal.
    box("DispenserMount", lab.black, (0.97, -0.73, 1.431), (0.044, 0.293, 0.352), 0.013)
    box("DispenserLiner", lab.ink, (0.9, -0.73, 1.431), (0.136, 0.287, 0.349), 0.011)
    shell = box("DispenserCover", satin, (0.891, -0.73, 1.431), (0.143, 0.291, 0.339), 0.018)
    cutout = piece("Cutout", lab.ink, (0.823, -0.73, 1.257), (0.146, 0.194, 0.076))
    bpy.context.view_layer.objects.active = shell
    notch = shell.modifiers.new("Paper opening", "BOOLEAN")
    notch.operation = "DIFFERENCE"
    notch.object = cutout
    bpy.ops.object.modifier_move_up(modifier=notch.name)
    bpy.ops.object.modifier_apply(modifier=notch.name)
    bpy.data.objects.remove(cutout, do_unlink=True)
    shell.modifiers["Edge radius"].width = 0.009
    shell.modifiers["Edge radius"].segments = 3
    box("SideSeam", lab.black, (0.913, -0.876, 1.431), (0.006, 0.003, 0.34))
    box("LockPlate", lab.ink, (0.913, -0.879, 1.437), (0.034, 0.008, 0.167), 0.003)
    rod("DispenserLock", lab.polished, (0.913, -0.884, 1.437), 0.009, 0.006, "y", n=12)
    box("LockSlot", lab.black, (0.913, -0.888, 1.437), (0.002, 0.002, 0.011))
    box("PaperSlot", lab.black, (0.833, -0.73, 1.284), (0.035, 0.19, 0.02), 0.004)
    # Curl the sheet toward the viewer. Give the tear a slight serration.
    paper = []
    quads = []
    for row, (x, z) in enumerate([(0.827, 1.282), (0.826, 1.246), (0.82, 1.207), (0.81, 1.183)]):
        for i in range(13):
            paper.append((x + 0.002*sin(i*1.1), -0.817 + i*0.0145,
                          z + (i%2)*0.0025*(row == 3)))
            a = len(paper)-1
            if row and i:
                quads.append((a-14, a-13, a, a-1))
    sheet = mesh("PaperTowel", paper, quads, lab.white)
    for p in sheet.data.polygons:
        p.use_smooth = True
    sheet.modifiers.new("Ply", "SOLIDIFY").thickness = 0.00055
    objects.append(sheet)
    label = mat("MAT_Print_Compost", "168363", rough=0.57)
    box("Placard", label, (0.8187, -0.73, 1.454), (0.002, 0.112, 0.159))
    box("PlacardPanel", lab.white, (0.8174, -0.73, 1.451), (0.001, 0.108, 0.098))
    box("Bin", label, (0.8165, -0.73, 1.447), (0.001, 0.041, 0.043))
    box("BinLid", label, (0.8165, -0.73, 1.474), (0.001, 0.054, 0.006))
    box("BinHandle", label, (0.8165, -0.73, 1.48), (0.001, 0.017, 0.005))
    for side in (-1, 1):
        box("Leaf", lab.white, (0.8158, -0.73+side*0.006, 1.448),
            (0.001, 0.006, 0.017)).rotation_euler.x = -side*0.68
    box("SoapMount", lab.ink, (0.978, -1.197, 1.328), (0.038, 0.132, 0.27), 0.009)
    box("Soap", gunmetal, (0.925, -1.197, 1.325), (0.088, 0.107, 0.228), 0.028)
    box("Level", lab.ink, (0.881, -1.197, 1.336), (0.004, 0.019, 0.09), 0.002)
    rod("Valve", lab.ink, (0.921, -1.197, 1.2), 0.022, 0.036)
    box("Switch", quartz, (0.986, -0.295, 1.121), (0.015, 0.074, 0.117), 0.003)
    box("Plug", lab.ink, (0.958, -0.295, 1.1), (0.045, 0.024, 0.028), 0.003)
    cord = [Vector((x,y,z)) for x,y,z in [
        (0.939,-0.295,1.1), (0.925,-0.295,1.086), (0.921,-0.295,1.06),
        (0.921,-0.298,0.924), (0.925,-0.288,0.878), (0.934,-0.25,0.856),
        (0.942,-0.2,0.852), (0.944,0.45,0.852)]]
    objects.append(lab.tube("Cord", cord, 0.004, lab.ink, 6))
    bottle = ceramic("Detergent", [(0,0), (0.033,0), (0.039,0.005), (0.041,0.027),
                                   (0.037,0.084), (0.036,0.090), (0.031,0.097),
                                   (0.030,0.119), (0.027,0.128), (0.013,0.14),
                                   (0.013,0.148), (0,0.148)], green, n=20)
    bottle.location = (0.905, -0.62, TOP)
    objects.append(bottle)
    band = ceramic("BottleLabel", [(0.0415,0.027), (0.0414,0.03), (0.038,0.081),
                                    (0.0375,0.084)], blue, n=20)
    band.location = bottle.location
    objects.append(band)
    rod("Collar", lab.white, (0.905, -0.62, 0.996), 0.017, 0.017)
    rod("Pump", satin, (0.905, -0.62, 1.013), 0.007, 0.017)
    rod("PumpHead", lab.white, (0.905, -0.62, 1.026), 0.014, 0.016)
    box("Nozzle", lab.white, (0.88, -0.62, 1.029), (0.059, 0.014, 0.009), 0.002)
    box("SpoutTip", lab.white, (0.851, -0.62, 1.024), (0.009, 0.014, 0.015), 0.002)
    box("Sponge", mat("MAT_Foam_Aqua", "269AA3", rough=0.82),
        (0.928, -1.19, 0.866), (0.071, 0.105, 0.036), 0.011)
    # Wire dish rack, cup and brightly coloured lids from the wrist camera.
    box("RackBottom", tray, (0.708, 0.188, 0.8575), (0.446, 0.441, 0.019), 0.004)
    for i in range(-9, 10):
        box("DrainRib", porcelain, (0.708, 0.188 + i*0.022, 0.869), (0.422, 0.006, 0.004))
    for side in (-1, 1):
        y = 0.188 + side * 0.219
        x = 0.708 + side * 0.221
        box("TrayRim", tray, (x, 0.188, 0.875), (0.006, 0.444, 0.018), 0.002)
        box("TrayRim", tray, (0.708, y, 0.875), (0.437, 0.006, 0.018), 0.002)
        rod("LowerRail", lab.white, (0.708, y, 0.901), 0.0025, 0.448, "x", 6)
        rod("LowerRail", lab.white, (x, 0.188, 0.901), 0.0025, 0.44, "y", 6)
        rod("RackRim", lab.white, (0.708, y, 0.957), 0.004, 0.448, "x", 6)
        rod("RackRim", lab.white, (x, 0.188, 0.957), 0.004, 0.44, "y", 6)
        for i in range(-3, 4):
            rod("Wire", lab.white, (0.708 + i * 0.073, y, 0.914), 0.0025, 0.086, n=6)
        # The corner uprights are shared. Avoid coincident faces there.
        for i in range(-2, 3):
            rod("Wire", lab.white, (x, 0.188 + i * 0.073, 0.914), 0.0025, 0.086, n=6)
    lid = box("Lid", red, (0.87, 0.266, 0.948), (0.014, 0.204, 0.155), 0.006)
    lid.rotation_euler.y = 0.26
    inset = box("LidInset", mat("MAT_Lid", "F54D3F"), (0.862, 0.266, 0.95),
                (0.008, 0.18, 0.13), 0.003)
    inset.rotation_euler.y = 0.26
    box("FoodContainer", quartz, (0.571, 0.068, 0.887), (0.125, 0.129, 0.032), 0.01)
    box("Lid", green, (0.571, 0.068, 0.908), (0.133, 0.136, 0.016), 0.007)
    box("LidPanel", mat("MAT_Lid_Sage", "62BD78"), (0.571, 0.068, 0.917),
        (0.114, 0.117, 0.004), 0.002)
    for side in (-1, 1):
        box("Latch", porcelain, (0.571, 0.068 + 0.068*side, 0.902), (0.059, 0.006, 0.021), 0.002)
    for m, x, y, r in [(blue, 0.69, 0.248, 0.075), (red, 0.55, 0.21, 0.039)]:
        rod("FoodContainer", quartz, (x,y,0.892), r*0.95, 0.042, n=20)
        rod("Lid", m, (x,y,0.915), r, 0.009, n=20)
        rod("Ridge", m, (x,y,0.92), r*0.83, 0.004, n=20)
    cup = ceramic("Cup", [(0,0), (0.031,0), (0.041,0.089), (0.037,0.089),
                          (0.028,0.006), (0,0.006)], lab.white, n=16)
    cup.location = (0.796, 0.089, 0.871)
    objects.append(cup)
    dish = ceramic("Plate", [(0,0.002), (0.068,0.002), (0.07,0), (0.074,0),
                             (0.077,0.002), (0.097,0.004), (0.112,0.01), (0.129,0.015),
                             (0.132,0.0175), (0.131,0.020), (0.128,0.021), (0.123,0.020),
                             (0.120,0.019), (0.112,0.016), (0.1,0.01), (0.09,0.0067),
                             (0.078,0.006), (0,0.006)], mat("MAT_Dish", "FFFDF8", rough=0.2), n=44)
    dish.data.materials.append(mat("MAT_DishBand", "9EBBB6", rough=0.22))
    for face in dish.data.polygons:
        if 0.019 < face.center.z < 0.020 and face.normal.z > 0:
            face.material_index = 1
    dish.location = (*PLATE, TOP)
    objects.append(dish)
    bun = ceramic("Bun", [(0,0), (0.026,0), (0.034,0.007), (0.035,0.013),
                          (0.036,0.018), (0.035,0.024), (0.032,0.032), (0.026,0.039),
                          (0.017,0.044), (0.009,0.046), (0,0.047)],
                  mat("MAT_Bun", "C16B29", rough=0.51), n=28)
    bun.data.materials.append(mat("MAT_BunHeel", "F6C785", rough=0.65))
    bun.data.materials.append(mat("MAT_BunSide", "E3984B", rough=0.62))
    for material in bun.data.materials:
        grain(material, 42, 0.00065)
    for v in bun.data.vertices:
        x, y, z = v.co
        v.co.z *= 1 + 0.021*sin(175*x + 12*z)*cos(112*y)
        v.co.x *= 1.04 + 0.033*cos(137*y + 60*z)
    for face in bun.data.polygons:
        face.material_index = 1 if face.center.z < 0.014 else 2 if face.center.z < 0.03 else 0
    bun.location = (0.611, -0.472, TOP + 0.006)
    objects.append(bun)
    for i in range(15):
        angle, r = i * 2.4 + 0.2*sin(i), 0.004 + 0.0012 * i
        x, y = r*cos(angle), r*sin(angle)
        hit, pos, normal, _ = bun.ray_cast(Vector((x, y, 0.06)), Vector((0, 0, -1)))
        if hit:
            seed = rod("Sesame", lab.cream, bun.location + pos, 0.0012, 0.00125, n=6)
            seed.scale = (1.65, 0.72, 1)
            seed.rotation_euler = (normal.to_track_quat("Z", "Y") @ Quaternion((0,0,1), i*1.9)).to_euler()
    # Keep each appliance and prop editable until the web export.
    furnishings = bpy.data.collections.new("COL_Kitchen")
    lab.geo.children.link(furnishings)
    for obj in objects:
        furnishings.objects.link(obj)
        lab.geo.objects.unlink(obj)


def batch_kitchen():
    # Keep the differing metallic responses of appliances, pulls and tap.
    objects = list(bpy.data.collections["COL_Kitchen"].objects)
    for finish in (bpy.data.materials["MAT_Metal_Brushed"], lab.steel, lab.polished):
        group = [o for o in objects if o.active_material == finish]
        objects = [o for o in objects if o.active_material != finish]
        lab.merge(finish.name, group)
    lab.merge("Kitchen", objects)


def bread(name, count=9, n=22, parent=None):
    # The cuts on top open onto pale dough. Keep the underside continuous
    # and nearly flat where it rests against the plate.
    sections = [(0, 0.26, 0.6)]
    for i in range(count):
        for offset, size, toast in [(0.13, 0.94, 0.2), (0.36, 1, 0.72),
                                    (0.60, 1, 1), (0.85, 0.92, 0.61), (1, 0.80, 0)]:
            sections.append(((i + offset) / count, size, toast))
    sections[-1] = (1, 0.26, 0.6)
    verts, faces, colors = [], [], []
    for j, (u, radius, roast) in enumerate(sections):
        taper = min(1.0, 0.53 + 5.1 * min(u, 1-u))
        for k in range(n):
            phase = k * 2 * pi / n
            h, w = sin(phase), cos(phase)
            cut = min(1, max(0, 0.58 + h))
            fleck = sin(55*u + 7*phase) * cos(63*u - 11*phase)
            r = (0.961 + (radius - 0.961) * cut) * taper
            r *= 1 + 0.035*sin(3*phase + 12*u) + 0.019*cos(5*phase - 24*u) + 0.011*fleck
            if j in (0, len(sections)-1):
                r = 0.15
            verts.append(((u - 0.5) * 0.17 + 0.0045*w*r + 0.0016*sin(phase + 17*u)*r,
                          r*w*0.028 + 0.024*(u - 0.5)**2,
                          max(-1, r*h * (1 if h > 0 else 1.21)) * LOAF_HEIGHT))
            toast = roast*(0.62 + 0.46*cut) + 0.1*fleck + 0.065*cos(phase*3 + 17*u)
            toast = min(1, max(0, toast))
            colors.append((0.98 - 0.60*toast**1.6, 0.65 - 0.56*toast, 0.27*(1-toast)**2 + 0.012))
            if j:
                a, c = (j-1)*n + k, (j-1)*n + (k+1) % n
                faces.append((a, c, c+n, a+n))
    for row in (0, len(sections)-1):
        seq = tuple(range(row*n, row*n+n))
        faces.append(seq if row else seq[::-1])
    crust = mat("MAT_Bread", "FFFFFF", rough=0.63)
    obj = mesh(name, verts, faces, crust, parent)
    paint(obj, "Crust", colors)
    grain(crust, 62, 0.0011)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def serving_bowl(parent):
    # Height and radius are measured from the foot. Darker glaze pools
    # under the lip and in the bottom of the bowl. The lip thins to ivory.
    foot = (0.36, 0.52, 0.43)
    base = (0.09, 0.31, 0.24)
    body = (0.23, 0.59, 0.47)
    lip = (0.78, 0.88, 0.74)
    inside = (0.40, 0.72, 0.60)
    profile = [
        (0, 0.004, foot), (0.041, 0.004, foot), (0.043, 0, foot), (0.049, 0, foot),
        (0.051, 0.006, base), (0.064, 0.011, base), (0.077, 0.019, body),
        (0.088, 0.031, body), (0.096, 0.049, body), (0.101, 0.071, body),
        (0.102, 0.08, body), (0.102, 0.082, base), (0.102, 0.084, base),
        (0.102, 0.085, body), (0.1024, 0.087, body), (0.101, 0.089, lip),
        (0.098, 0.0895, lip), (0.096, 0.088, inside), (0.095, 0.085, inside),
        (0.092, 0.060, inside), (0.086, 0.043, inside), (0.077, 0.03, inside),
        (0.062, 0.018, body), (0.049, 0.012, body), (0.034, 0.011, body), (0, 0.011, body)
    ]
    sides = 48
    glaze = mat("MAT_Glaze_Celadon", "FFFFFF", rough=0.205)
    bowl = ring("Celadon", [(r,z) for r,z,_ in profile], glaze, parent, sides)
    colors = []
    for r,z,rgb in profile:
        for i in range(sides):
            depth = 1 + 0.038*sin(8.2*i + 142*z)*cos(i*0.7 - 71*r)
            colors.append(tuple(c*depth for c in rgb))
    paint(bowl, "Glaze", colors)
    lab.weld(bowl, 10000)


def animate(track):
    bowl = pivot("Bowl")
    loaf = pivot("Bread")
    loaf.rotation_mode = "QUATERNION"
    serving_bowl(bowl)
    roll = bread("HoneyRoll", parent=loaf)
    # Follow the recorded near-closed fingers, modelling local compression
    # at the middle of the roll. Its two ends remain round during the lift.
    roll.shape_key_add(name="Basis")
    squeeze = roll.shape_key_add(name="Pinch")
    for vertex in squeeze.data:
        vertex.co.y *= 0.24 + 0.76 * min(1, abs(vertex.co.x) / 0.039) ** 2
    for frame, row in enumerate(track, 1):
        half_gap = row[19] / 5000
        squeeze.value = min(1, max(0, (0.027 - half_gap) / 0.0228))
        squeeze.keyframe_insert("value", frame=frame)

    grasp, release = 1339, 1472
    lab.s.frame_set(grasp - FIRST + 1)
    left = bpy.data.objects["left_eef_link"]
    right = bpy.data.objects["right_eef_link"]
    # Right end-effector +Z points down the fingers. The pinch is about
    # 28 mm deeper than the nominal link frame when reaching the plate.
    def pinch():
        return right.matrix_world @ Vector((0, 0, 0.028))

    pickup = pinch()
    pickup.z = TOP + 0.006 + LOAF_HEIGHT
    r = right.matrix_world.to_quaternion()
    direction = r @ Vector((-1, 0, 0))
    rest = Quaternion((0, 0, 1), atan2(direction.y, direction.x))
    delta = r.inverted() @ rest
    for tick in range(FIRST, STOP):
        frame = tick - FIRST + 1
        lab.s.frame_set(frame)
        # Clamp the rim in the left fingers. The gripper is already closed
        # in the first frame. Keep the open bowl level in the operator's hand.
        rim = left.matrix_world @ Vector((0, 0, 0.008))
        radius = left.matrix_world.to_quaternion() @ Vector((0, -1, 0))
        radius.z = 0
        bowl.location = rim + radius.normalized() * 0.098 - Vector((0,0,0.082))
        if tick <= grasp:
            loaf.location, loaf.rotation_quaternion = pickup, rest
        elif tick <= release:
            loaf.location = pinch()
            loaf.location.z = max(pickup.z, loaf.location.z)
            loaf.rotation_quaternion = right.matrix_world.to_quaternion() @ delta
            if tick == release:
                start = loaf.location.copy()
                orientation = loaf.rotation_quaternion.copy()
                height = start.z - bowl.location.z - 0.064
                duration = sqrt(2 * height / 9.81)
        else:
            u = min(1.0, (tick - release) / (30 * duration))
            center = bowl.location + Vector((0,0,0.064))
            loaf.location = start.lerp(center, u)
            loaf.location.z = start.z * (1-u*u) + center.z * u*u
            loaf.rotation_quaternion = orientation.slerp(rest, u)
        bowl.keyframe_insert("location", frame=frame)
        loaf.keyframe_insert("location", frame=frame)
        loaf.keyframe_insert("rotation_quaternion", frame=frame)


def build():
    raw = (lab.base / "bread.joints.bin").read_bytes()
    track = list(iter_unpack("<20h", raw))[FIRST:STOP]
    assert len(track) == STOP - FIRST
    lab.replay_r1(track, "Breakfast")
    kitchen()
    animate(track)
    lab.finish("interactive-learning", (-2.17, -4.36, 3.54), (0.49, -0.12, 0.94), 3.24)


if __name__ == "__main__":
    build()
