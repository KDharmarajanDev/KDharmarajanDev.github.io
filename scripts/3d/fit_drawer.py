"""Fit a smooth drawer pull between the two observed poses of the lock."""

import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[2]
robot = ET.parse(Path(sys.argv[1]) / "panda.urdf")
# The official description interleaves self-collision frames with the arm.
joints = [robot.find(f"joint[@name='panda_joint{i}']") for i in range(1, 9)]
joints.append(robot.find("joint[@name='panda_hand_joint']"))


def track():
    # Track the lock on the drawer face. The camera stays fixed throughout this shot.
    capture = cv2.VideoCapture(str(ROOT / "assets/dream2flow.mp4"))
    capture.set(cv2.CAP_PROP_POS_FRAMES, 269)
    path = []
    point = np.array([[393, 210]], dtype=np.float32)
    prev = None
    for _ in range(97):
        ok, image = capture.read()
        assert ok
        gray = cv2.cvtColor(cv2.resize(image, (640, 360)), cv2.COLOR_BGR2GRAY)
        if prev is not None:
            point, valid, _ = cv2.calcOpticalFlowPyrLK(
                prev, gray, point, None, winSize=(21, 21)
            )
            assert valid.all()
        path.append(point[0].copy())
        prev = gray
    capture.release()
    path = np.array(path)
    print("lock (pixels)", path[::12], file=sys.stderr)
    assert np.linalg.norm(path[-1] - [507, 301]) < 12
    # Project onto the travel axis. Physical scale and base registration are estimated.
    axis = path[-1] - path[0]
    return (path - path[0]) @ axis / (axis @ axis)


def origin(node):
    xyz = np.fromstring(node.get("xyz"), sep=" ")
    rpy = np.fromstring(node.get("rpy"), sep=" ")
    return xyz, Rotation.from_euler("xyz", rpy).as_matrix()


offsets = [origin(j.find("origin")) for j in joints]
limits = np.array(
    [[float(j.find("limit").get(k)) for k in ("lower", "upper")] for j in joints[:7]]
).T
base = np.array([0.55, -0.143, 0.63])
# The longer green pads on this platform move the pinch point beyond the
# standard Panda fingertips. Lengths and mounting heights are estimates.
pinch = 0.1434
orientation = np.diag([-1.0, -1.0, 1.0])
target_rot = Rotation.from_euler("xyz", [np.pi, 0, np.pi / 2]).as_matrix()


def forward(q):
    p, r = base, orientation
    turns = Rotation.from_euler("z", q).as_matrix()
    for i, (xyz, rot) in enumerate(offsets):
        p = p + r @ xyz
        r = r @ rot
        if i < 7:
            r = r @ turns[i]
    return p + r[:, 2] * pinch, r


q = np.array([0, 0.16, 0, -1.97, 0, 2.13, 2.35])
frames = []
observed = track()
# Keep the clip duration and endpoints. A minimum-jerk pull replaces the
# reversal in the recording and comes to rest with zero end acceleration.
for t in np.linspace(0, 1, len(observed)):
    progress = t**3 * (10 - 15 * t + 6 * t**2)
    travel = 0.115 + 0.175 * (observed[0] + progress * (observed[-1] - observed[0]))
    target = np.array([-0.17 + travel, -0.143, 0.845])

    def residual(angles):
        pos, rot = forward(angles)
        return np.r_[
            pos - target, 0.12 * (rot - target_rot).ravel(), 0.002 * (angles - q)
        ]

    q = least_squares(residual, q, bounds=limits, gtol=1e-10).x
    assert np.linalg.norm(forward(q)[0] - target) < 0.0005
    frames.append([travel, *q.tolist()])
print(
    "peak joint speeds",
    np.abs(np.diff(frames, axis=0)).max(axis=0) * 24,
    file=sys.stderr,
)
print(json.dumps(dict(base=base.tolist(), pinch=pinch, frames=frames)))
