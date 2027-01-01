"""Reconstruct a visual URDF from the I3L soft-gripper model decoded by decode-r1.mjs."""

import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from scipy.spatial.transform import Rotation

base = Path(sys.argv[1])
doc = json.loads((base / "r1.gltf").read_text())
binary = (base / "r1.bin").read_bytes()
out = base / "r1pro"
meshes = out / "meshes"
meshes.mkdir(parents=True, exist_ok=True)
nodes = doc["nodes"]
z_up = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
robot = ET.Element("robot", name="i3l_r1pro_soft_gripper")
robot.append(
    ET.Comment(
        " Reconstructed visual kinematics. Effort and velocity are unknown, set to zero. "
        "Base and wheels are stationary. For visualization only. "
    )
)


def vec(values):
    return " ".join(f"{v:.10g}" for v in values)


def transform(node):
    m = np.eye(4)
    m[:3, 3] = node.get("translation", [0, 0, 0])
    m[:3, :3] = Rotation.from_quat(node.get("rotation", [0, 0, 0, 1])).as_matrix()
    m[:3, :3] *= node.get("scale", [1, 1, 1])
    return m


def array(index):
    # These quantized I3L buffers use interleaved unsigned shorts.
    a = doc["accessors"][index]
    assert a["componentType"] == 5123 and "sparse" not in a
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
    v = doc["bufferViews"][a["bufferView"]]
    values = np.ndarray(
        (a["count"], width),
        "<u2",
        binary,
        offset=v.get("byteOffset", 0) + a.get("byteOffset", 0),
        strides=(v.get("byteStride", width * 2), 2),
    )
    return values / 65535 if a.get("normalized") else values


def visual(link, node, local):
    # Bake quantization scale and the visual offset into link-local OBJ vertices.
    local = local @ transform(node)
    for i in node.get("children", []):
        visual(link, nodes[i], local)
    if "mesh" not in node:
        return
    for i, primitive in enumerate(doc["meshes"][node["mesh"]]["primitives"]):
        part(link, primitive, local, link.get("name") + (f"_{i}" if i else ""))


def part(link, primitive, local, name):
    attrs = primitive["attributes"]
    assert primitive.get("mode", 4) == 4
    vertices = (
        np.einsum("ij,kj->ki", local[:3, :3], array(attrs["POSITION"])) + local[:3, 3]
    )
    assert np.isfinite(vertices).all() and np.abs(vertices).max() < 1
    faces = array(primitive["indices"]).reshape(-1, 3).astype(int) + 1
    assert faces.max() <= len(vertices)
    material = doc["materials"][primitive["material"]]
    pbr = material["pbrMetallicRoughness"]
    texture = pbr.get("baseColorTexture")
    color = pbr.get("baseColorFactor", [1, 1, 1, 1])
    mtl = f"newmtl {name}\nKd {vec(color[:3])}\n"
    obj = [f"mtllib {name}.mtl", f"o {name}"]
    obj.extend("v " + vec(v) for v in np.einsum("ij,kj->ki", z_up, vertices))
    if texture:
        uv = array(attrs["TEXCOORD_0"])
        t = texture["extensions"]["KHR_texture_transform"]
        assert not t.get("rotation")
        uv = uv * t["scale"] + t["offset"]
        uv[:, 1] = 1 - uv[:, 1]
        obj.extend("vt " + vec(v) for v in uv)
        source = doc["textures"][texture["index"]]["source"]
        mtl += f"map_Kd atlas{source}.jpg\n"
    obj.append(f"usemtl {name}")
    for face in faces:
        obj.append("f " + " ".join(f"{i}/{i}" if texture else str(i) for i in face))
    (meshes / f"{name}.obj").write_text("\n".join(obj) + "\n")
    (meshes / f"{name}.mtl").write_text(mtl)
    geometry = ET.SubElement(ET.SubElement(link, "visual"), "geometry")
    ET.SubElement(geometry, "mesh", filename=f"meshes/{name}.obj")


def visit(node, parent=None):
    name = node["name"]
    link = ET.SubElement(robot, "link", name=name)
    if parent:
        spec = node.get("extras", {}).get("joint", {})
        joint = ET.SubElement(
            robot,
            "joint",
            name=spec.get("name", name + "_fixed"),
            type=spec.get("type", "fixed"),
        )
        ET.SubElement(joint, "parent", link=parent)
        ET.SubElement(joint, "child", link=name)
        pose = transform(node)
        r = Rotation.from_matrix(z_up @ pose[:3, :3] @ z_up.T)
        ET.SubElement(
            joint, "origin", xyz=vec(z_up @ pose[:3, 3]), rpy=vec(r.as_euler("xyz"))
        )
        if spec:
            ET.SubElement(joint, "axis", xyz=vec(z_up @ spec["axis"]))
            ET.SubElement(
                joint,
                "limit",
                lower=str(spec["lower"]),
                upper=str(spec["upper"]),
                effort="0",
                velocity="0",
            )
            if spec["type"] == "prismatic" and name.endswith("2"):
                ET.SubElement(joint, "mimic", joint=spec["name"][:-1] + "1")
    for i in node.get("children", []):
        child = nodes[i]
        if child["name"].startswith("visuals"):
            visual(link, child, np.eye(4))
        else:
            visit(child, name)


for i, image in enumerate(doc["images"]):
    assert image["mimeType"] == "image/jpeg"
    view = doc["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    (meshes / f"atlas{i}.jpg").write_bytes(binary[start : start + view["byteLength"]])
visit(next(n for n in nodes if n.get("name") == "base_link"))
assert len(robot.findall("joint/axis")) == 22
assert len(robot.findall("link/visual")) == 40
ET.indent(robot)
ET.ElementTree(robot).write(out / "r1pro.urdf", encoding="utf-8", xml_declaration=True)
(out / "README.txt").write_text(
    "Visual reconstruction of the I3L R1 Pro soft-gripper asset and joint metadata.\n"
    "Keep meshes beside r1pro.urdf. Metres, radians, Z up. Two fingers mimic their partners.\n"
    "Only the torso, arms and fingers articulate. No base motion, collisions, dynamics or\n"
    "hardware limits for effort and speed were supplied. Use for visualization only.\n"
)
with zipfile.ZipFile(base / "r1pro.zip", "w", zipfile.ZIP_DEFLATED) as package:
    files = [
        out / "r1pro.urdf",
        out / "README.txt",
        meshes / "atlas0.jpg",
        meshes / "atlas1.jpg",
    ]
    for mesh in robot.findall("link/visual/geometry/mesh"):
        file = out / mesh.get("filename")
        files.extend([file, file.with_suffix(".mtl")])
    for file in files:
        package.write(file, file.relative_to(base))
