// Node 24. No WebGL or npm install needed. Resolve the same copy as the import map.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";

const root = new URL("../../research-3d/", import.meta.url);
registerHooks({
  resolve(specifier, context, next) {
    if (specifier === "three") specifier = new URL("vendor/three/three.module.min.js", root).href;
    return next(specifier, context);
  },
});
const { GLTFLoader } = await import(new URL("vendor/three/addons/loaders/GLTFLoader.js", root));
const { createAnimationScrubber } = await import(new URL("animation-scrubber.js", root));
const { RESEARCH_TOUR_DATA } = await import(new URL("clusters-data.js", root));
const { Box3, Raycaster, Vector3 } = await import("three");
const { MeshoptDecoder } = await import(new URL("vendor/three/addons/libs/meshopt_decoder.module.js", root));

// Check the exact web exports, without asking Node to create browser images.
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
  .register(() => ({ name: "geometryOnly", loadTexture: async () => null }));
function model(id) {
  const bytes = readFileSync(new URL(`assets/clusters/${id}/scene.glb`, root));
  return loader.parseAsync(new Uint8Array(bytes).buffer, "");
}

function checkPanda(scene, prefix) {
  // The low-resolution collision wrist lacks the side switches and trim.
  // gltfpack may batch the stationary foot with the bench, so test moving links.
  const link = i => scene.getObjectByName(prefix + "panda_link" + i).geometry;
  const wrist = link(7);
  assert.ok(wrist.index.count / 3 > 1000, "Missing Panda wrist visual");
  const colors = wrist.attributes.color;
  assert.ok(Array.from({length: colors.count}, (_, i) => colors.getX(i)).some(r => r < .1),
    "Missing graphite wrist controls");

  // Check the packed normals at every corner. A normal pulled across a
  // sharp joint rim creates a dark streak on the otherwise rounded shell.
  for (let i = 1; i <= 6; i++) {
    const {attributes: {position, normal}, index} = link(i);
    const a = new Vector3(), b = new Vector3(), c = new Vector3(), n = new Vector3();
    let skewed = 0;
    for (let j = 0; j < index.count; j += 3) {
      a.fromBufferAttribute(position, index.getX(j));
      b.fromBufferAttribute(position, index.getX(j + 1)).sub(a);
      c.fromBufferAttribute(position, index.getX(j + 2)).sub(a);
      const face = b.cross(c).normalize();
      for (let k = j; k < j + 3; k++) {
        n.fromBufferAttribute(normal, index.getX(k)).normalize();
        if (face.dot(n) < .85) skewed++;
      }
    }
    assert.ok(skewed / index.count < .02, "Distorted Panda normals on link " + i);
  }
}

const { scene, animations } = await model("open-world");
checkPanda(scene, "");
const scrubber = createAnimationScrubber(scene, animations);
assert.equal(scrubber.clipName, "task_rollout");
assert.equal(scrubber.duration, 4);
const hand = scene.getObjectByName("panda_hand_tcp");
const drawer = scene.getObjectByName("Drawer");
const cart = new Box3().setFromObject(scene.getObjectByName("Wheeled_platform"), true);
assert.ok(cart.max.y < .78, "Cart extends above the Franka mounting collar");
const positions = [];
let maxError = 0;
for (const direction of [1, -1]) {
  for (let i = 0; i <= 96; i++) {
    const frame = direction === 1 ? i : 96 - i;
    scrubber.seekNormalized(frame / 96);
    const x = drawer.position.x;
    if (direction === 1) positions.push(x);
    else assert.ok(Math.abs(positions[frame] - x) < 1e-6);
    // Cabinet coordinates in glTF, Y up. Test model consistency, not physical accuracy.
    const target = new Vector3(x - 0.17, 0.845, 0.143);
    maxError = Math.max(maxError, hand.getWorldPosition(new Vector3()).distanceTo(target));
  }
}
scrubber.dispose();
console.log("Peak fitted contact error (m)", maxError);
assert.ok(maxError < 0.0005);
assert.ok(positions[96] - positions[0] > 0.17);
for (let i = 1; i <= 96; i++) {
  const step = positions[i] - positions[i - 1];
  assert.ok(step >= -1e-6 && step < 0.0035, `Unexpected drawer motion at frame ${i}`);
}
assert.ok(positions[1] - positions[0] < 0.00001 && positions[96] - positions[95] < 0.00001);

// In RoVi-Aug the drawer pivots are at the handles. Use the URDF offsets
// to check that the actual grippers follow the pull and the idle arm waits.
const transfer = await model("cross-embodiment");
checkPanda(transfer.scene, "SM_");
const {targetView} = await import(new URL("annotations.js", root));
const {camera} = RESEARCH_TOUR_DATA.clusters.find(c => c.id === "cross-embodiment").demo;
assert.ok(Math.abs(targetView.yaw - camera.yaw) < Math.PI / 12, "UR5 camera should face the bench from the viewer's side");
assert.ok(targetView.elevation > 0 && targetView.elevation < Math.PI / 3, "Expected a front view of the UR5 drawer");
const pair = createAnimationScrubber(transfer.scene, transfer.animations);
assert.equal(pair.duration, 8);
const object = name => transfer.scene.getObjectByName(name);
// The optimizer batches the fixed base casting with the bench. Check the
// bottom 20 mm above the worktop, below the rotating shoulder.
const base = object("SM_base_link_inertia").getWorldPosition(new Vector3());
let radius = 0;
transfer.scene.traverse(part => {
  if (!part.isMesh) return;
  const vertices = part.geometry.attributes.position;
  const p = new Vector3();
  for (let i = 0; i < vertices.count; i++) {
    part.localToWorld(p.fromBufferAttribute(vertices, i)).sub(base);
    if (p.y < .001 || p.y > .021) continue;
    const r = Math.hypot(p.x, p.z);
    if (r < .125) radius = Math.max(radius, r);
  }
});
assert.ok(radius > .073 && radius < .074, "Expected a flush 73.5 mm UR5 base without the cable");
const pad = (side, x) => object("SM_2F85_robotiq_85_" + side + "_finger_tip_link")
  .localToWorld(new Vector3(x, 0.032015, 0));
const arms = [
  {handle: object("SM_panda_Drawer"), start: 57, end: 90, travel: 0.126,
   grip: () => object("SM_panda_hand").localToWorld(new Vector3(0, 0.105, 0))},
  {handle: object("SM_ur5_Drawer"), start: 159, end: 183, travel: 0.135,
   grip: () => pad("left", -0.0252586).lerp(pad("right", 0.0252586), 0.5)},
];
for (const [i, {handle, start, end, travel, grip}] of arms.entries()) {
  pair.seekNormalized(0.5);
  const waiting = grip();
  const samples = [];
  let error = 0;
  for (let f = 0; f <= 240; f++) {
    pair.seekNormalized(f / 240);
    const p = handle.getWorldPosition(new Vector3());
    const tip = grip();
    if (i ? f <= 120 : f >= 120) assert.ok(tip.distanceTo(waiting) < 1e-5, handle.name + " idle drift");
    if (f >= start && f <= end) error = Math.max(error, tip.distanceTo(p));
    if (f) {
      const step = p.clone().sub(samples[f - 1]);
      assert.ok(Math.hypot(step.y, step.z) < 1e-5 && step.x >= -1e-6 && step.x < 0.01);
      if (f <= start || f > end) assert.ok(Math.abs(step.x) < 1e-5);
    }
    samples.push(p);
  }
  console.log(handle.name + " peak contact error (m)", error);
  assert.ok(error < 0.0005);
  assert.ok(Math.abs(samples.at(-1).x - samples[0].x - travel) < 1e-5);
  for (let f = 240; f >= 0; f--) {
    pair.seekNormalized(f / 240);
    assert.ok(handle.getWorldPosition(new Vector3()).distanceTo(samples[f]) < 1e-6);
  }
}
pair.dispose();

// The Suture shape keys must still meet the rotating needle after export.
// Compare the center of the strand's last ring to the eye in all 60 poses.
const surgery = await model("surgical");
const pass = createAnimationScrubber(surgery.scene, surgery.animations);
const needle = surgery.scene.getObjectByName("SM_Needle");
const cord = surgery.scene.getObjectByName("SM_Suture");
const eye = () => needle.localToWorld(new Vector3(0.012 * Math.sin(1.51), -0.012 * Math.cos(1.51), 0));
const vertex = i => cord.localToWorld(cord.getVertexPosition(i, new Vector3()));
const ring = Array.from({length: cord.geometry.attributes.position.count}, (_, i) => i)
  .filter(i => vertex(i).distanceTo(eye()) < 0.00027);
assert.equal(ring.length, 8);
// Check both jaws on each driver throughout its grip intervals in lab.py,
// including the frames when both instruments hold the needle.
const drivers = ["L", "R"].map((side, i) => {
  const arm = surgery.scene.getObjectByName("SM_" + side + "_pitch_parallel_end_link");
  const jaws = [1, 2].map(j => surgery.scene.getObjectByName("SM_" + side + "_tool_gripper" + j + "_link"));
  assert.ok(arm && jaws.every(j => j.isMesh), "Missing dVRK mechanism on " + side);
  // Inspect the exported vertex colors, since the GLB batches finishes per link.
  const colors = arm.geometry.attributes.color;
  let marked = false;
  for (let j = 0; j < colors.count && !marked; j++) {
    const r = colors.getX(j), g = colors.getY(j);
    marked = i ? g > .5 && r < .1 : r > .7 && g < .1;
  }
  assert.ok(marked, "Missing dVRK identification strip on " + side);
  const angle = i ? 1.23 : -1.23;
  const holds = i ? f => (f >= 12 && f <= 37) || f >= 55 : f => f <= 15 || f >= 34;
  return {side: i ? "right" : "left", arm, start: arm.getWorldPosition(new Vector3()), jaws, angle, holds};
});
let gap = 0, gripError = 0;
for (let f = 0; f < 60; f++) {
  pass.seekNormalized(f / 59);
  const tip = ring.reduce((p, i) => p.add(vertex(i)), new Vector3()).divideScalar(ring.length);
  gap = Math.max(gap, tip.distanceTo(eye()));
  for (const {side, jaws, angle, holds} of drivers) {
    if (!holds(f)) continue;
    const contact = needle.localToWorld(new Vector3(.012 * Math.sin(angle), -.012 * Math.cos(angle), 0));
    for (const jaw of jaws) {
      const goal = jaw.worldToLocal(contact.clone());
      const points = jaw.geometry.attributes.position;
      const p = new Vector3();
      let nearest = Infinity;
      for (let i = 0; i < points.count; i++) {
        nearest = Math.min(nearest, p.fromBufferAttribute(points, i).distanceTo(goal));
      }
      assert.ok(nearest < .0006, side + " jaw misses needle at frame " + f);
      gripError = Math.max(gripError, nearest);
    }
  }
}
for (const {arm, start} of drivers) {
  assert.ok(arm.getWorldPosition(new Vector3()).distanceTo(start) > .005, "Fixed dVRK arm");
}
console.log("Peak distance from needle contact to nearest jaw vertex (m)", gripError);
console.log("Suture to needle peak separation (m)", gap);
assert.ok(gap < 0.00022, "Thread disconnected from the needle");

// Trace the point and eye independently. Both must cross the same two
// punctures. After the pass the strand must remain in this channel, even
// between baked frames when the loop is being pulled tight.
const trainer = surgery.scene.getObjectByName("SM_SutureTrainer");
const holes = [1, -1].map(side => new Vector3(side * .012 * Math.sin(.51), .01106, 0));
const channel = new Vector3(0, .01106 + .012 * (Math.cos(.51) - 1), 0);
// Probe only the pad so the needle can't hide a premature hole. Check
// the top faces and the inside of the slit, including a backward scrub.
const wall = .00121;
const wallHeight = channel.y + .012 - Math.sqrt(.012 ** 2 - wall ** 2);
for (const [frame, point, direction] of [
  [26, holes[0], new Vector3(0, -1, 0)],
  [28, new Vector3(wall, wallHeight, 0), new Vector3(1, 0, 0)],
  [29, new Vector3(-wall, wallHeight, 0), new Vector3(-1, 0, 0)],
  [30, holes[1], new Vector3(0, -1, 0)],
]) {
  const probe = new Raycaster(new Vector3(), direction, .000995, .001005);
  for (const f of [25, frame, frame + 1, frame - .5]) {
    pass.seekNormalized(f / 59);
    trainer.updateWorldMatrix(true, false);
    for (const dz of [-.0002, 0, .0002]) {
      probe.ray.origin.copy(point).addScaledVector(direction, -.001);
      probe.ray.origin.z += dz;
      const sealed = probe.intersectObject(trainer, false).length > 0;
      assert.equal(sealed, f <= frame, "Unexpected puncture state at frame " + f);
    }
  }
}
for (const [i, hole] of holes.entries()) {
  pass.seekNormalized((26 + i * 4) / 59);
  const point = needle.localToWorld(new Vector3(-.012 * Math.sin(1.51), -.012 * Math.cos(1.51), 0));
  assert.ok(point.distanceTo(hole) < .00005, "Needle missed puncture " + i);
  pass.seekNormalized((41 + i * 4) / 59);
  assert.ok(eye().distanceTo(hole) < .00005, "Needle eye missed puncture " + i);
}
function slitWidth() {
  let half = Infinity;
  const p = new Vector3();
  for (let i = 0; i < trainer.geometry.attributes.position.count; i++) {
    trainer.localToWorld(trainer.getVertexPosition(i, p));
    if (Math.abs(p.z) < .0015 && p.y > .010) half = Math.min(half, Math.abs(p.x));
  }
  return 2 * half;
}
let slit = slitWidth();
assert.ok(slit > .002, "Trainer already closed before pulling");
for (let f = 45; f <= 59; f += .5) {
  pass.seekNormalized(f / 59);
  const distances = [...holes, channel].map(anchor => {
    let nearest = Infinity;
    for (let i = 0; i < cord.geometry.attributes.position.count; i++) {
      nearest = Math.min(nearest, vertex(i).distanceTo(anchor));
    }
    return nearest;
  });
  assert.ok(Math.max(...distances) < .00035, "Suture leaves needle channel at frame " + f);
  const width = slitWidth();
  assert.ok(width <= slit + .00001, "Seam reopened at frame " + f);
  slit = width;
}
assert.ok(slit > 0 && slit < .0005, "Stitch failed to bring the two edges together");
console.log("Stitched seam width (m)", slit);
pass.dispose();

// Flat-shaded CAD has one identical normal at all three corners of each
// triangle. The arm shells need smooth normals even across texture seams.
const result = await model("interactive-learning");
for (const anchor of ["Bread", "Bowl", "right_gripper_link"]) {
  assert.ok(result.scene.getObjectByName(anchor), "Missing annotation anchor " + anchor);
}
for (const side of ["left", "right"]) {
  const {index, attributes: {normal}} = result.scene.getObjectByName("SM_" + side + "_arm_link3").geometry;
  const a = new Vector3(), b = new Vector3(), c = new Vector3();
  let curved = 0;
  for (let i = 0; i < index.count; i += 3) {
    a.fromBufferAttribute(normal, index.getX(i));
    b.fromBufferAttribute(normal, index.getX(i + 1));
    c.fromBufferAttribute(normal, index.getX(i + 2));
    if (a.distanceTo(b) + a.distanceTo(c) > 0.01) curved++;
  }
  assert.ok(curved > index.count / 12, "Missing smooth normals on " + side + " arm");
}

// Check the plate-to-bowl transfer in both directions on the web mesh.
const breakfast = RESEARCH_TOUR_DATA.clusters.find(c => c.id === "interactive-learning").demo;
const breakfastPlayer = createAnimationScrubber(result.scene, result.animations);
const bread = result.scene.getObjectByName("Bread");
const bowl = result.scene.getObjectByName("Bowl");
function breadInBowlFrame(frame) {
  breakfastPlayer.seekNormalized((frame - breakfast.startFrame) / (breakfast.frames - 1));
  return bowl.worldToLocal(bread.getWorldPosition(new Vector3()));
}
const {graspFrame, releaseFrame} = breakfast;
for (const frame of [graspFrame, releaseFrame, releaseFrame + 6, breakfast.startFrame + breakfast.frames - 1,
                     releaseFrame + 6, releaseFrame, graspFrame]) {
  const {x, y, z} = breadInBowlFrame(frame);
  if (frame === graspFrame) {
    assert.ok(Math.hypot(x, z) > 0.3 && y < 0, "Bread should start on the plate");
  } else if (frame === releaseFrame) {
    assert.ok(Math.hypot(x, z) < 0.03 && y > 0.12, "Release must clear the bowl rim");
  } else {
    assert.ok(Math.hypot(x, z) < 0.01 && y > 0.04 && y < 0.089, "Bread must settle inside the bowl");
  }
}
breakfastPlayer.dispose();

// Pass the prepared source directory to also verify the recorded joint track.
if (process.argv[2]) {
  const source = process.argv[2];
  const { Quaternion, Object3D } = await import("three");
  const recording = readFileSync(source + "/bread.joints.bin");
  const { nodes } = JSON.parse(readFileSync(source + "/r1.gltf"));
  const replay = createAnimationScrubber(result.scene, result.animations);
  assert.ok(Math.abs(replay.duration - 439 / 30) < 1e-5);
  // Evaluate the source in native glTF coordinates independently of the URDF conversion.
  const objects = nodes.map(node => {
    const obj = new Object3D();
    if (node.rotation) obj.quaternion.fromArray(node.rotation);
    if (node.translation) obj.position.fromArray(node.translation);
    return obj;
  });
  nodes.forEach((node, i) => node.children?.forEach(child => objects[i].add(objects[child])));
  const links = nodes.flatMap((node, i) => {
    if (!node.extras?.joint) return [];
    const { name, extras: { joint } } = node;
    const obj = objects[i];
    const exported = result.scene.getObjectByName(name);
    assert.ok(exported, name);
    let column = Number(name.at(-1)) - 1;
    if (name.includes("arm")) column += name.startsWith("left") ? 4 : 11;
    if (name.includes("finger")) column = name.startsWith("left") ? 18 : 19;
    return [{ obj, exported, column, joint, axis: new Vector3(...joint.axis).normalize(),
      rotation: obj.quaternion.clone(), position: obj.position.clone() }];
  });
  assert.equal(links.length, 22);
  let peak = 0, angular = 0;
  for (let frame = 0; frame < 440; frame++) {
    replay.seekNormalized(frame / 439);
    for (const link of links) {
      const value = recording.readInt16LE(2 * ((1080 + frame) * 20 + link.column)) / 5000;
      if (link.joint.type === "prismatic") {
        link.obj.position.copy(link.position).addScaledVector(link.axis, value);
      } else {
        link.obj.quaternion.copy(link.rotation).multiply(new Quaternion().setFromAxisAngle(link.axis, value));
      }
    }
    for (const { obj, exported } of links) {
      peak = Math.max(peak, obj.getWorldPosition(new Vector3()).distanceTo(exported.getWorldPosition(new Vector3())));
      const q = obj.getWorldQuaternion(new Quaternion()).normalize();
      angular = Math.max(angular, q.angleTo(exported.getWorldQuaternion(new Quaternion()).normalize()));
    }
  }
  console.log("I3L max export deviation for 440 Breakfast Bowls frames (m, rad)", peak, angular);
  assert.ok(peak < 0.001 && angular < 0.002);
  replay.dispose();
}
