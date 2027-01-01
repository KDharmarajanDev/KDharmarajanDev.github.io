"""Shared defaults for inspecting and rendering the editable scenes in Blender."""

import json

import bpy
import bmesh


# Four 9 mm mounting bores in the 7.5 mm base flange, in panda_link0.
PANDA_BOLTS = [(-0.011, 0.080), (-0.011, -0.080), (-0.138, 0.040), (-0.138, -0.040)]


def import_panda_mesh(directory, name, finishes):
    """Build one visual link from the transformed Franka COLLADA groups."""
    vertices, faces, colors = [], [], []
    for points, triangles, slot in json.loads((directory / f"panda_{name}.json").read_text()).values():
        start = len(vertices)
        vertices.extend(points)
        faces.extend(tuple(start + i for i in face) for face in triangles)
        colors.extend([slot] * len(triangles))
    mesh = bpy.data.meshes.new("SM_" + name)
    mesh.from_pydata(vertices, [], faces)
    for mat in finishes:
        mesh.materials.append(mat)
    for face, slot in zip(mesh.polygons, colors):
        face.material_index = slot

    # The DAE normals describe individual triangles. Share the CAD surface
    # across tessellation seams, keeping the joint rims and panel edges sharp.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.000003)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1.e-13], context="FACES")
    bm.to_mesh(mesh)
    bm.free()
    mesh.validate()
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=0.52)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def optimize_panda_mesh(obj, dual=False):
    """Simplify only the web copy, after the editable scene is preserved."""
    part = obj.name.removeprefix("SM_").removeprefix("panda_")
    # Allocate more samples to the sculpted base, forearm and wrist controls.
    limits = dict(link0=3350, link1=2210, link2=2210, link3=2450, link4=2450,
                  link5=3000, link6=3700, link7=2100, hand=2460)
    limit = round(limits[part] * (0.525 if dual else 1)) if part in limits else 410
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new("Web mesh", "DECIMATE")
    mod.ratio = min(1, limit / len(obj.data.polygons))
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.shade_smooth()
    # Keep the round trim continuous on the elbow, but retain the crisp
    # steps around the sockets, hand and wrist controls.
    obj.data.set_sharp_from_angle(angle=0.68 if part in {"link3", "link4", "link5"} else 0.52)


def save_scene(file, preview):
    scene = bpy.context.scene
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_perspective = "CAMERA"
            view.region_3d.view_camera_zoom = 6
            view.clip_start = 0.001
            view.overlay.show_overlays = False
            view.shading.type = "SOLID"
            view.shading.color_type = "MATERIAL"
            view.shading.show_cavity = True
            view.shading.show_shadows = True
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    scene.render.filepath = "//renders/" + file.stem + "-"
    bpy.ops.wm.save_as_mainfile(filepath=str(file), compress=True, relative_remap=False)
    scene.render.filepath = str(preview)
    bpy.ops.render.render(write_still=True)
