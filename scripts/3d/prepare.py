"""Expand the source descriptions and fit demonstration poses in metric URDF coordinates."""

import json, os
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import brentq, least_squares
from scipy.interpolate import PchipInterpolator
import xacro, xacro.substitution_args
import collada

base = Path(os.environ["SCENE_SOURCES"])
dirs = {
    "franka_description": next(base.glob("franka_ros-*/franka_description")),
    "ur_description": base / "universal_robot-noetic-devel/ur_description",
    "robotiq_description": base / "ros2_robotiq_gripper-main/robotiq_description",
    "dvrk_description": base / "dvrk_description-main",
}
xacro.substitution_args._eval_find = lambda pkg: str(dirs[pkg])
for path, name in [
    (dirs["franka_description"] / "robots/panda/panda.urdf.xacro", "panda"),
    (dirs["ur_description"] / "urdf/ur5.xacro", "ur5"),
    (dirs["dvrk_description"] / "urdf/examples/12_psm_classic_lnd.urdf.xacro", "psm"),
]:
    args = {"hand": "true"} if name == "panda" else {}
    (base / (name + ".urdf")).write_text(xacro.process_file(str(path), mappings=args).toprettyxml())

# Bind both vendor macros to the UR5 tool frame. The adapter accounts for
# the distance between the robot's flange and the 2F-85 mounting face.
gripper = xacro.parse("""<robot xmlns:xacro="http://wiki.ros.org/xacro" name="2F-85">
    <xacro:include filename="$(find robotiq_description)/urdf/ur_to_robotiq_adapter.urdf.xacro"/>
    <xacro:include filename="$(find robotiq_description)/urdf/robotiq_2f_85_macro.urdf.xacro"/>
    <link name="tool0"/>
    <xacro:ur_to_robotiq prefix="" parent="tool0" child="adapter"/>
    <xacro:robotiq_gripper name="2F-85" prefix="" parent="adapter" include_ros2_control="false">
        <origin xyz="0 0 0" rpy="0 0 0"/>
    </xacro:robotiq_gripper>
</robot>""")
xacro.process_doc(gripper)
(base / "robotiq.urdf").write_text(gripper.toprettyxml())

files = {
    "ur5": base / "ur5.urdf",
    "robotiq": base / "robotiq.urdf",
    "psm": base / "psm.urdf",
    "panda": base / "panda.urdf",
}


def vector(node, attr):
    return np.fromstring(node.get(attr, "0 0 0"), sep=" ")


def load(name):
    tree = ET.parse(files[name])
    # Extract the original COLLADA scene transforms and material groups outside Blender.
    for link in tree.findall("link"):
        src = link.find("visual/geometry/mesh")
        if src is None:
            continue
        file = src.get("filename")
        if not file.endswith(".dae"):
            continue
        package, path = file.split("package://")[1].split("/", 1)
        model = collada.Collada(str(dirs[package] / path))
        meshes = {}
        for obj in model.scene.objects("geometry"):
            for part in obj.primitives():
                material = part.material.id if part.material else ""
                shade = 0
                if name == "panda":
                    # Keep the manufacturer's separate enamel, graphite and
                    # aluminium panels, and the indicator on the wrist.
                    rgb = part.material.effect.diffuse if part.material else (1, 1, 1)
                    if material.startswith("Face374_"):
                        shade = 3
                    elif rgb[0] < 0.55:
                        shade = 1
                    elif rgb[0] < 0.95:
                        shade = 2
                elif name == "psm":
                    shade = material.removeprefix("DVRK_").removesuffix("-material")
                elif name == "robotiq":
                    shade = int(part.material.effect.diffuse[0] < 0.1)
                elif name == "ur5":
                    if material.startswith("Scheibe"):
                        shade = 1
                    elif material.startswith("blau"):
                        shade = 2
                    elif material.startswith("verbindung"):
                        shade = 3
                if np.ndim(getattr(part, "vertex_index", None)) != 2:
                    part = part.triangleset()
                meshes[str(len(meshes))] = [
                    part.vertex.tolist(),
                    part.vertex_index.tolist(),
                    shade,
                ]
        (base / (name + "_" + link.get("name") + ".json")).write_text(
            json.dumps(meshes)
        )
    return {j.find("child").get("link"): j for j in tree.findall("joint")}


class Chain:
    def __init__(self, robot, root, tip, offset, q):
        self.q = np.array(q, dtype=float)
        self.offset = np.array(offset)
        self.links = []
        self.bounds = []
        self.names = []
        while tip != root:
            j = robot[tip]
            v = j.find("origin")
            axis = None
            if j.get("type") == "revolute":
                axis = vector(j.find("axis"), "xyz")
                lim = j.find("limit")
                self.bounds.insert(
                    0, [float(lim.get("lower")), float(lim.get("upper"))]
                )
                self.names.insert(0, j.get("name"))
            self.links.insert(
                0,
                (
                    vector(v, "xyz"),
                    Rotation.from_euler("xyz", vector(v, "rpy")).as_matrix(),
                    axis,
                ),
            )
            tip = j.find("parent").get("link")
        assert len(self.names) == len(self.q)
        self.bounds = np.array(self.bounds).T
        self.axes = np.array([a for x, r, a in self.links if a is not None])

    def fk(self, q):
        p = np.zeros(3)
        R = np.eye(3)
        rotations = iter(Rotation.from_rotvec(self.axes * q[:, None]).as_matrix())
        for x, r, a in self.links:
            p += R @ x
            R = R @ r
            if a is not None:
                R = R @ next(rotations)
        return p + R @ self.offset, R

    def fit(self, goal, rot):
        def loss(q):
            p, R = self.fk(q)
            return np.r_[p - goal, 0.08 * (R - rot).ravel(), 0.004 * (q - self.q)]

        self.q = least_squares(
            loss, self.q, bounds=self.bounds, gtol=1e-8, max_nfev=90
        ).x
        error = np.linalg.norm(self.fk(self.q)[0] - goal)
        if error > 0.002:
            raise ValueError((self.names, goal, error, self.q))
        return dict(zip(self.names, self.q))


def keyframes(seconds, controls):
    data = np.array(controls)
    return PchipInterpolator(data[:, 0], data[:, 1:], axis=0)(seconds)


def robotiq_grasp():
    joints = load("robotiq")
    # Centre of the contact face in the 2F-85 left fingertip's visual mesh.
    fingers = Chain(
        joints, "tool0", "robotiq_85_left_finger_tip_link",
        [-0.0252586, 0, 0.032015], [0, 0],
    )
    multipliers = {}
    for joint in joints.values():
        if joint.get("type") == "revolute":
            mimic = joint.find("mimic")
            multipliers[joint.get("name")] = (
                float(mimic.get("multiplier", 1)) if mimic is not None else 1
            )

    def fit(aperture):
        # The centre of the pad moves axially as the four-bar linkage closes.
        # Solve both the grip width and the wrist offset at each aperture.
        def pad(angle):
            return fingers.fk(np.array([angle, -angle]))[0]

        angle = brentq(lambda q: pad(q)[0] - aperture, 0, 0.8)
        return {key: angle * scale for key, scale in multipliers.items()}, pad(angle)[2]

    return fit


def drawers():
    panda = Chain(
        load("panda"),
        "panda_link0",
        "panda_hand",
        [0, 0, 0.105],
        [-0.75, -0.3, 0, -2, 0, 1.8, 0.03],
    )
    ur = Chain(
        load("ur5"),
        "base_link",
        "tool0",
        [0, 0, 0.15],
        [-0.95, -1.2, 1.7, -2.0, -1.57, -0.95],
    )
    pads = robotiq_grasp()
    # Estimates from drawer_franka_0 (0.20–4.20 s) and the first trial in
    # drawer_ur5_success (0–3.72 s). Each row is time in seconds, XYZ offset
    # from the moving handle, jaw half-width and drawer travel in metres.
    def fit_trial(arm, start, controls):
        orientation = np.diag([1.0, -1.0, -1.0])
        if arm is ur:
            orientation = Rotation.from_euler("z", -np.pi / 2).as_matrix() @ orientation
        poses = []
        for dx, dy, dz, aperture, travel in keyframes(np.arange(121) / 30, controls):
            if arm is ur:
                grip, arm.offset[2] = pads(aperture)
            else:
                grip = {"panda_finger_joint1": aperture, "panda_finger_joint2": aperture}
            # Both sets of fingers straddle a 12 mm diameter pull. During
            # contact only the rail coordinate changes, including on reverse.
            handle = np.array([start[0], start[1] + travel, 0.078])
            angles = arm.fit(handle + [dx, dy, dz], orientation)
            poses.append(dict(q=angles, grip=grip, drawer=handle.tolist()))
        return poses

    left = fit_trial(panda, (0.356, -0.300), [
        [0.0, -0.081, 0.064, 0.248, 0.040, 0],
        [0.2, -0.081, 0.064, 0.248, 0.040, 0],
        [0.8, -0.025, 0.018, 0.117, 0.036, 0],
        [1.3, -0.002, 0.002, 0.021, 0.030, 0],
        [1.5, 0, 0, 0, 0.029, 0],
        [1.9, 0, 0, 0, 0.006, 0],
        [2.2, 0, 0, 0, 0.006, 0.022],
        [2.7, 0, 0, 0, 0.006, 0.108],
        [3.0, 0, 0, 0, 0.006, 0.126],
        [3.4, 0, 0, 0, 0.028, 0.126],
        [3.7, -0.004, 0.002, 0.060, 0.038, 0.126],
        [4.0, -0.034, 0.004, 0.156, 0.040, 0.126],
        [4.1, -0.034, 0.004, 0.156, 0.040, 0.126],
    ])
    right = fit_trial(ur, (0.320, -0.318), [
        [0.0, -0.046, 0.039, 0.187, 0.026, 0],
        [0.1, -0.046, 0.039, 0.187, 0.026, 0],
        [0.6, -0.011, 0.016, 0.104, 0.025, 0],
        [0.9, -0.002, 0.003, 0.031, 0.023, 0],
        [1.1, 0, 0, 0, 0.022, 0],
        [1.3, 0, 0, 0, 0.006, 0],
        [1.5, 0, 0, 0, 0.006, 0.033],
        [1.9, 0, 0, 0, 0.006, 0.121],
        [2.1, 0, 0, 0, 0.006, 0.135],
        [2.4, 0, 0, 0, 0.022, 0.135],
        [2.8, 0.002, 0.006, 0.111, 0.023, 0.135],
        [3.3, -0.016, 0.008, 0.177, 0.026, 0.135],
        [3.7, -0.020, 0.009, 0.181, 0.026, 0.135],
        [4.0, -0.020, 0.009, 0.181, 0.026, 0.135],
    ])
    # Reuse the exact endpoint solutions so the resting arm never drifts.
    return [dict(panda=left[min(i, 120)], ur5=right[max(i - 120, 0)]) for i in range(241)]


def maple():
    """Generate a repeatable edge-glued maple worktop for the two trials."""
    import cv2

    rng = np.random.default_rng(85)
    h, w = 80, 960
    y = np.arange(h)[:, None]

    def noise(rows, cols):
        return cv2.resize(rng.normal(size=(rows, cols)), (w, h), interpolation=cv2.INTER_CUBIC)

    # A separate grain pattern for each board, with slower growth rings
    # layered over streaks and small pores running along the grain.
    boards = []
    for _ in range(8):
        phase = y + noise(2, 5) * 2.6 + noise(3, 14) * 0.4
        rings = np.sin(phase * 0.6 + noise(4, 5))
        fibres = 4 * noise(48, 11) + 2 * noise(24, 90) + 4 * noise(6, 6)
        grain = fibres - 9 * rings ** 6 + rng.normal(0, 4, (h, w)) + rng.normal(0, 6)
        grain[0] -= 16
        boards.append(grain)
    color = np.clip([90, 163, 221] + np.vstack(boards)[:, :, None], 0, 255)
    if not cv2.imwrite(str(base / "maple.jpg"), color.astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90]):
        raise OSError("Could not write maple worktop texture")


if __name__ == "__main__":
    load("psm")
    maple()
    (base / "models.json").write_text(
        json.dumps({key: str(val) for key, val in files.items()})
    )
    data = drawers()
    (base / "transfer.json").write_text(json.dumps(data))
    print("Drawer transfer samples", len(data))
