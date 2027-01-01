import { MathUtils, Vector3 } from "three";
import { describeMethod } from "./method.js?v=17";

const blue = "var(--tour-primary)", teal = "var(--tour-secondary)";
const v = (x, y, z) => new Vector3(x, y, z);

// These illustrative training cameras stay fixed as the visitor orbits.
function viewpoint(eye, aim, name, label) {
  const axis = aim.clone().sub(eye).normalize();
  const right = axis.clone().cross(v(0, 1, 0)).normalize();
  const up = right.clone().cross(axis);
  const center = eye.clone().lerp(aim, 0.18 / eye.distanceTo(aim));
  const plane = [[-1, 1], [1, 1], [1, -1], [-1, -1]].map(([x, y]) =>
    center.clone().addScaledVector(right, 0.104 * x).addScaledVector(up, 0.065 * y));
  return {eye, plane, name, label,
    yaw: Math.atan2(-axis.x, -axis.z), elevation: Math.asin(-axis.y)};
}
const sourceView = viewpoint(v(-0.84, 0.445, 0.58), v(-0.48, 0.08, 0.165), "SM_panda_Drawer", "Source");
// From the visitor's side, frame the space between the UR5 and its drawer.
// Raise the eye just enough to keep the marker above the elbow in projection.
export const targetView = viewpoint(v(0.78, 1.18, 0.89), v(0.435, 0.245, 0.035), "SM_ur5_Drawer", "Target");
const views = [sourceView, targetView];

export function createAnnotations(svg, camera) {
  // A small pool of crisp, screen-space marks anchored to world positions.
  // The projection is recomputed only when Three renders a new pose.
  const paths = [], labels = [];
  let width, height, used;
  function project(object, p) {
    p.applyMatrix4(object.matrixWorld).project(camera);
    return [(1 + p.x) * width / 2, (1 - p.y) * height / 2];
  }
  function path(d, stroke, weight, dashed = false, fill = "none", strokeAlpha = 1, fillAlpha = 1) {
    let mark = paths[used++];
    if (!mark) {
      mark = document.createElementNS("http://www.w3.org/2000/svg", "path");
      svg.append(mark);
      paths.push(mark);
    }
    mark.setAttribute("d", d);
    mark.setAttribute("stroke", stroke);
    mark.setAttribute("stroke-width", weight);
    mark.setAttribute("stroke-dasharray", dashed ? "4 5" : "none");
    mark.setAttribute("fill", fill);
    mark.setAttribute("stroke-opacity", strokeAlpha);
    mark.setAttribute("fill-opacity", fillAlpha);
  }
  function line(points, color, dashed = false) {
    const d = "M" + points.join("L");
    path(d, "var(--tour-halo)", 3.9, dashed);
    path(d, color, 1.9, dashed);
  }
  function dot([x, y], color, r = 3.9) {
    path(`M${x - r} ${y}a${r} ${r} 0 1 0 ${2*r} 0a${r} ${r} 0 1 0 ${-2*r} 0`, "var(--tour-halo)", 1.5, false, color);
  }
  function flow(root, close) {
    // These are illustrative correspondences on the reconstructed panel,
    // using the drawer's two end poses, not output from a trained model.
    const front = root.getObjectByName("Drawer");
    const marks = close > 0.5 ? [-0.06, 0.044, 0.13] : [-0.15, 0, 0.15];
    const normal = v(1, 0, 0).transformDirection(root.matrixWorld);
    if (normal.dot(camera.position.clone().sub(front.getWorldPosition(v()))) < 0) return;
    const y = close > 0.5 ? 0.784 : 0.761;
    for (const z of marks) {
      const a = project(root, v(-0.044, y, z));
      const b = project(root, v(0.131, y, z));
      const p = project(front, v(-0.159, y, z));
      const dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy);
      if (len > 10) {
        line([a, b], blue);
        const x = 5 * dx / len, y = 5 * dy / len;
        line([[b[0]-x+y*.7, b[1]-y-x*.7], b, [b[0]-x-y*.7, b[1]-y+x*.7]], blue);
      }
      dot(p, blue, width < 550 ? 2.6 : 3.3);
    }
  }
  function transfer({root}, mode, close) {
    views.forEach(({eye, plane, name, label}, i) => {
      const color = i ? teal : blue;
      const active = i === Number(mode === "target");
      const handle = root.getObjectByName(name);
      if (close > 0.5) return;
      if (active && handle) dot(project(handle, v()), color, width < 550 ? 3 : 4.5);
      const origin = project(root, eye.clone());
      // In portrait, shorten the guide above the elbow along the same rays.
      const length = i ? MathUtils.clamp(camera.aspect / 1.5, 0.7, 1) : 1;
      const corners = plane.map(p => project(root, eye.clone().lerp(p, length)));
      const rays = corners.map(p => "M" + origin + "L" + p).join("");
      path(rays, color, active ? 1.35 : 1, false, "none", active ? .67 : .28);
      path("M" + corners.join("L") + "Z", color, active ? 1.6 : 1, false,
        color, active ? .88 : .47, active ? .12 : .035);
      dot(origin, active ? color : "#8291a3", active ? 4 : 3);
      if (!labels[i]) {
        const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
        text.textContent = label;
        text.setAttribute("text-anchor", "middle");
        svg.append(text);
        labels.push(text);
      }
      const text = labels[i];
      const beside = origin[1] < 24;
      text.setAttribute("x", MathUtils.clamp(origin[0] + (beside ? 35 : 0), 26, width - 26));
      text.setAttribute("y", origin[1] + (beside ? 4 : -11));
      text.setAttribute("class", active ? mode : "");
    });
  }
  function takeover({root}, mode, close) {
    // The GLB folds the fixed tool link into the wrist. Use its URDF
    // offset and the same 28 mm fingertip extension as the prop animation.
    const wrist = root.getObjectByName("right_gripper_link");
    const [x, y] = project(wrist, v(0, -0.088, 0));
    const radius = (close ? 35 : 22) * Math.min(1, width / 660);
    const color = mode === "human" ? teal : blue;
    for (let k = 0; k < 4; k++) {
      const arc = Array.from({length: 10}, (_, j) => {
        const angle = k * Math.PI / 2 + 0.24 + j * 0.12;
        return [x + Math.cos(angle) * radius, y + Math.sin(angle) * radius];
      });
      line(arc, color);
    }
  }
  return (item, time, close) => {
    width = svg.clientWidth;
    height = svg.clientHeight;
    used = 0;
    const mode = describeMethod(item.cluster, time)?.mode;
    // Leave the bread unobstructed once the corrected grasp is secure.
    const {demo} = item.cluster;
    svg.style.opacity = item.cluster.id === "interactive-learning"
      ? String(1 - MathUtils.smoothstep(demo.startFrame + time * (demo.frames - 1), demo.takeover[1], demo.graspFrame))
      : "";
    switch (item.cluster.id) {
      case "open-world": flow(item.root, close); break;
      case "cross-embodiment": transfer(item, mode, close); break;
      case "interactive-learning": takeover(item, mode, close); break;
    }
    while (paths.length > used) paths.pop().remove();
    if (item.cluster.id !== "cross-embodiment" || close > 0.5) {
      while (labels.length) labels.pop().remove();
    }
  };
}
