"""Shared defaults for inspecting and rendering the editable scenes in Blender."""

from pathlib import Path
from tempfile import TemporaryDirectory

import bpy


def import_panda_mesh(path):
    # PyBullet's URDF assigns white to links 0 and 7. Their OBJ files refer to
    # nonexistent default material libraries. Keep the geometry untouched.
    options = dict(forward_axis="Y", up_axis="Z", use_split_objects=False)
    if path.parent.name == "collision" and path.stem in {"link0", "link7"}:
        with TemporaryDirectory() as folder:
            mesh = Path(folder) / path.name
            mesh.write_text(
                "".join(
                    line
                    for line in path.read_text().splitlines(keepends=True)
                    if not line.startswith(("mtllib ", "usemtl "))
                )
            )
            bpy.ops.wm.obj_import(filepath=str(mesh), **options)
    else:
        bpy.ops.wm.obj_import(filepath=str(path), **options)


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
