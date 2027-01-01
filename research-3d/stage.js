import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { createAnimationScrubber } from "./animation-scrubber.js";
import { createLightingPass } from "./lighting.js?v=9";
import { createAnnotations, targetView } from "./annotations.js?v=17";

// The close camera follows the manipulation, including on backwards seeks.
// The support shadows are [x, y, z, radiusX, radiusZ, opacity] in glTF metres.
const setups = {
  "open-world": {
    scale: 0.94, lift: 0,
    target: "panda_hand_tcp", offset: [0, 0.04, -0.01], width: 0.19, height: 0.18,
    closeElevation: 0.34, closeYaw: -0.39,
    action: {center: [-0.045, 0.695, 0.14], width: 1.03, height: 0.78, until: 0.9},
    shadows: [[-0.48, -0.002, 0, 0.55, 1.78, 0.78], [0.62, -0.002, 0.143, 0.45, 0.52, 0.42],
      [-0.54, 0.9185, 0.898, 0.32, 0.4, 0.76], [-0.565, 0.9185, 0.29, 0.22, 0.26, 0.72],
      ...[0.433, 0.845].flatMap(x => [-0.129, 0.415].map(z => [x, 0, z, 0.078, 0.062, 0.73]))],
  },
  "cross-embodiment": {
    scale: 1.1, lift: 0.084,
    target: "SM_panda_Drawer", secondTarget: "SM_ur5_Drawer",
    offset: [-0.05, 0.065, 0], width: 0.31, height: 0.245,
    closeElevation: 0.38, closeYaw: 0.04,
    shadows: [-0.43, 0.43].flatMap(x => [[x, -0.085, -0.04, 0.67, 0.59, 0.84],
      [x < 0 ? -0.680 : 0.162, 0.0004, x < 0 ? 0.165 : 0.129, 0.17, 0.15, 0.68],
      [x + 0.215, 0.0004, -0.191, 0.28, 0.3, 0.33]]),
  },
  "interactive-learning": {
    scale: 0.92, lift: 0,
    // Hold the plate and the bowl in frame together, even as the bread moves.
    offset: [0.54, 1.046, 0.21], width: 0.455, height: 0.409, closeElevation: 0.80,
    action: {center: [0.483, 1.06, 0.209], width: 0.59, height: 0.49, elevation: 0.765},
    shadows: [[-0.05, 0.0004, 0, 0.54, 0.51, 0.86], [0.704, 0.0004, 0.389, 0.57, 1.18, 0.77],
      [0.64, 0.0004, -0.74, 0.52, 0.56, 0.74], [0.563, 0.8485, 0.426, 0.175, 0.175, 0.72],
      [0.708, 0.8485, -0.188, 0.34, 0.337, 0.5], [0.611, 0.8543, 0.472, 0.05, 0.05, 0.64],
      [0.905, 0.8485, 0.62, 0.071, 0.07, 0.65]],
  },
  surgical: {
    scale: 1.4, lift: 0.11,
    target: "SM_Needle", offset: [0, -0.008, 0], width: 0.043, height: 0.036,
    action: {center: [0, 0.028, 0], width: 0.079, height: 0.059, until: 21 / 59, elevation: 0.7},
    closeElevation: 0.77, closeYaw: -0.57,
    shadows: [[0, -0.11, -0.35, 0.63, 0.86, 0.76], [0, 0.00165, 0, 0.06, 0.06, 0.66],
      ...[-0.368, 0.368].flatMap(x => [-0.866, 0.158].map(z => [x, -0.11, z, 0.09, 0.08, 0.78]))],
  },
};

// All contact patches share a draw. They stay on the bench as the camera turns.
function contacts(patches) {
  const vertices = [], colors = [], indices = [];
  for (const [x, y, z, w, d, opacity] of patches) {
    const start = vertices.length / 3;
    for (let j = 0; j <= 5; j++) {
      const r = j / 5;
      for (let k = 0; k < 24; k++) {
        const a = Math.PI * k / 12;
        vertices.push(x + w * r * Math.cos(a), y, z + d * r * Math.sin(a));
        colors.push(0.003, 0.006, 0.01, opacity * (1 - r * r) ** 2);
        if (!j) continue;
        const u = start + j * 24 + k, v = start + j * 24 + (k + 1) % 24;
        indices.push(u, u - 24, v, v, u - 24, v - 24);
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setIndex(indices);
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
  geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 4));
  return new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({
    vertexColors: true, transparent: true, depthWrite: false, toneMapped: false,
  }));
}

const radius = 2.25;
const tau = 2 * Math.PI;
const mix = THREE.MathUtils.lerp;
const radial = (angle, r, y = 0) => new THREE.Vector3(Math.sin(angle) * r, y, Math.cos(angle) * r);

// Vary the spacing of the benches for wide and portrait windows. The
// geometry and motion of each robot stay in their original proportions.
const overviewYaw = 0.17;
const up = new THREE.Vector3(0, 1, 0);
function positionOnPath(angle, stretch, depth) {
  const point = radial(angle - overviewYaw, radius);
  point.x *= stretch;
  point.z *= depth;
  return point.applyAxisAngle(up, overviewYaw);
}

export function createStage(canvas, clusters, onLost, onPick, marks) {
  const context = canvas.getContext("webgl2", {antialias: true, alpha: true});
  if (!context) throw new Error("WebGL unavailable");
  const renderer = new THREE.WebGLRenderer({canvas, context, alpha: true});
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.93;
  renderer.shadowMap.enabled = true;
  const softShadows = renderer.extensions.has("EXT_color_buffer_float");
  renderer.shadowMap.type = softShadows ? THREE.VSMShadowMap : THREE.PCFShadowMap;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(22, 1, 0.08, 64);
  const lighting = createLightingPass(renderer, camera);
  const annotate = createAnnotations(marks, camera);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const studio = new RoomEnvironment();
  // Dark walls and broad reflectors leave bright streaks on curved metal
  // while keeping the unlit side of each link distinct.
  studio.traverse(o => {
    if (o.material?.isMeshStandardMaterial) o.material.color.setHex(0x9eafc3);
  });
  scene.fog = new THREE.Fog(0xffffff, 12, 20);
  // Same three directions as the Blender studio, expressed in glTF coordinates.
  const key = new THREE.DirectionalLight(0xfff4ea, 3.2);
  const fill = new THREE.DirectionalLight(0xc4dfff, 1.18);
  const rim = new THREE.DirectionalLight(0xaedfff, 2.4);
  const lights = [
    [key, new THREE.Vector3(1.4, 3.25, 2)],
    [fill, new THREE.Vector3(-2, 2, 1)],
    [rim, new THREE.Vector3(0, 2.5, -2)],
  ];
  const panel = new THREE.PlaneGeometry();
  for (const [light, offset] of lights) {
    const color = light.color.clone().multiplyScalar(light.intensity * 5);
    const reflector = new THREE.Mesh(panel, new THREE.MeshBasicMaterial({color}));
    reflector.scale.set(2.2, 1.35, 1);
    reflector.position.copy(offset);
    reflector.lookAt(0, 0, 0);
    studio.add(reflector);
  }
  const environment = pmrem.fromScene(studio, 0.03);
  studio.dispose();
  pmrem.dispose();
  scene.environment = environment.texture;
  scene.environmentIntensity = 0.33;
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.radius = softShadows ? 9 : 3;
  key.shadow.blurSamples = 9;
  Object.assign(key.shadow.camera, {left: -1.8, right: 1.8, top: 1.8, bottom: -1.8, near: 1, far: 10});
  key.shadow.camera.updateProjectionMatrix();
  fill.target = rim.target = key.target;
  scene.add(key, key.target, fill, rim, new THREE.HemisphereLight(0xe4f2ff, 0x576179, 0.24));
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(8, 8),
    new THREE.ShadowMaterial({color: 0x081427, opacity: .24, depthWrite: false, fog: false}));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  // A single thin orbit and soft contact shadows keep the floor unobtrusive.
  const path = new THREE.Mesh(
    new THREE.RingGeometry(radius - 0.006, radius + 0.006, 256),
    new THREE.MeshBasicMaterial({color: 0x7e96ad, transparent: true, opacity: 0.32, depthWrite: false}),
  );
  path.rotation.order = "YXZ";
  path.rotation.x = -Math.PI / 2;
  path.rotation.y = overviewYaw;
  path.position.y = -0.004;
  scene.add(path);
  const step = tau / clusters.length;
  const stations = clusters.map((cluster, index) => {
    const angle = index * step;
    const station = new THREE.Group();
    station.userData.number = index;
    scene.add(station);
    const setup = setups[cluster.id];
    return {station, angle, cluster, setup, scale: setup.scale};
  });
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  // null follows the directed camera. Explicit close and full views stay put.
  let pose, closed = false, yaw = 0, pitch = 0, zoom = null;
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const revision = {"interactive-learning": 16, "open-world": 23, "cross-embodiment": 23, surgical: 22};
  const ready = Promise.all(stations.map(async item => {
    const {cluster, setup, station, scale} = item;
    const url = new URL("./assets/clusters/" + cluster.id + "/" + cluster.demo.model, import.meta.url);
    url.search = "?v=" + (revision[cluster.id] ?? 9);
    const {scene: root, animations} = await loader.loadAsync(url.href);
    if (closed) return;
    item.scrubber = createAnimationScrubber(root, animations);
    if (!item.scrubber.hasAnimation) throw new Error("Missing demonstration");
    item.focus = setup.target && root.getObjectByName(setup.target);
    if (setup.secondTarget) item.secondFocus = root.getObjectByName(setup.secondTarget);
    // The sources use metres, including the millimetre-scale surgical robot.
    // Mount them at exhibit scale without changing the source animation data.
    root.add(contacts(setup.shadows));
    // Fade other stations as one solid object apiece. Opaque parts keep
    // their depth writes so the internal surfaces never show through.
    item.finishes = new Map();
    root.traverse(part => {
      if (!part.isMesh) return;
      part.castShadow = part.receiveShadow = !part.material.transparent;
      for (const mat of [part.material].flat()) {
        if (!mat.transparent) {
          mat.blending = THREE.NoBlending;
          mat.premultipliedAlpha = true;
        }
        item.finishes.set(mat, mat.opacity);
      }
    });
    root.scale.setScalar(scale);
    const [x, , z] = cluster.demo.camera.center;
    root.position.set(-x, setup.lift, -z).multiplyScalar(scale);
    station.add(root);
    item.root = root;
  }));

  function draw(frame = pose) {
    if (closed || !frame || canvas.hidden || !canvas.clientHeight) return;
    if (pose && pose.index !== frame.index) {
      yaw = pitch = 0;
      zoom = null;
    }
    pose = frame;
    const {orbit, index, time, travel, overview} = frame;
    const aspect = canvas.clientWidth / canvas.clientHeight;
    const dark = document.documentElement.dataset.theme === "dark";
    // Keep the front cabinet clear of the surgical tray at intermediate
    // widths. Taller viewports can spread the benches along the depth axis.
    const minStretch = mix(0.86, 1.08, THREE.MathUtils.smoothstep(aspect, 0.6, 1.26));
    const stretch = THREE.MathUtils.clamp((aspect * 2.66 - 1.65) / radius, minStretch, 3.5);
    const depth = THREE.MathUtils.clamp(1.24 / aspect, 1, 1.55);
    const overviewHalf = Math.max(2.66, (radius * stretch + 1.46) / aspect);
    const overviewElevation = mix(0.78, 0.51, THREE.MathUtils.smoothstep(aspect, 0.8, 1.5));
    const tangent = Math.tan(camera.fov * Math.PI / 360);
    const eye = radial(overviewYaw, overviewHalf * Math.cos(overviewElevation) / tangent);
    path.scale.set(stretch, depth, 1);
    const contextOpacity = THREE.MathUtils.smoothstep(Math.max(overview, travel), 0.05, 0.75);
    path.material.opacity = 0.3 * overview;
    scene.fog.color.setHex(dark ? 0x10151c : 0xf7f8fa);
    for (const [i, item] of stations.entries()) {
      item.station.position.copy(positionOnPath(item.angle, stretch, depth));
      // Keep the stations almost parallel. A small toe-in lets the outer
      // benches face the overview without a long pan between neighbours.
      const {x, z} = item.station.position;
      item.bearing = mix(overviewYaw, Math.atan2(eye.x - x, eye.z - z), 0.32);
      item.station.rotation.y = item.bearing - item.cluster.demo.camera.yaw;
      const adjacent = i === Math.floor(orbit) || i === Math.ceil(orbit);
      const opacity = i === index ? 1 : (overview || adjacent ? contextOpacity : 0);
      item.station.visible = opacity > 0;
      if (item.finishes && opacity !== item.opacity) {
        for (const [material, original] of item.finishes) material.opacity = original * opacity;
        item.opacity = opacity;
      }
      item.scrubber?.seekNormalized(i < index ? 1 : i > index ? 0 : time);
    }
    // Interpolate the framing of both neighbours, even when their native
    // physical sizes differ. The rig never swaps out the underlying world.
    const left = stations[Math.floor(orbit)], right = stations[Math.ceil(orbit)];
    const blend = f => mix(f(left), f(right), orbit % 1);
    // Follow the chord between two stations. Reserve the wide overhead
    // view for the overview itself so each move stays near working height.
    const close = zoom ? (1 - Math.max(overview, travel)) ** 2 : 0;
    const height = blend(s => s.scale * (s.cluster.demo.camera.center[1] + s.setup.lift));
    const target = left.station.position.clone().lerp(right.station.position, orbit % 1).multiplyScalar(1 - overview);
    target.y = mix(height, 0.42, overview);
    const item = stations[index];
    let baseElevation = blend(s => s.cluster.demo.camera.elevation);
    const closeYaw = item.setup.closeYaw || 0;
    let viewTurn = close * closeYaw;
    let closeElevation = item.setup.closeElevation ?? item.cluster.demo.camera.elevation;
    let half = blend(s => s.scale * Math.max(s.cluster.demo.camera.halfHeight, s.cluster.demo.camera.halfWidth / aspect)) * 1.15;
    const action = item.setup.action;
    if (action && zoom === null && !reduced.matches && item.root) {
      // Frame the full rig first, then move toward the work surface. Change
      // magnification geometrically so the final few centimetres stay smooth.
      const {takeover, startFrame, frames} = item.cluster.demo;
      const until = takeover ? (takeover[0] - startFrame) / (frames - 1) : action.until;
      const progress = THREE.MathUtils.smoothstep(time, 0, until) * (1 - contextOpacity);
      const end = Math.max(action.height, action.width / aspect) * item.scale;
      target.lerp(item.root.localToWorld(new THREE.Vector3(...action.center)), progress);
      half *= (end / half) ** progress;
      baseElevation = mix(baseElevation, action.elevation ?? baseElevation, progress);
      // Look down the workbench first, then bring the needle broadside.
      if (item.cluster.id === "surgical") viewTurn = closeYaw * progress;
    }
    if (close && item.root) {
      const point = item.root.localToWorld(new THREE.Vector3(...item.setup.offset));
      if (item.focus) {
        const focus = item.focus.getWorldPosition(new THREE.Vector3());
        // Pan across the benches as the first arm withdraws, finishing
        // before the second one grasps its handle. Scrubbing reverses the pan.
        if (item.secondFocus) {
          const {frames, targetStart, fps} = item.cluster.demo;
          const seconds = (time * (frames - 1) - targetStart) / fps;
          const handover = THREE.MathUtils.smoothstep(seconds, -0.65, 0.68);
          focus.lerp(item.secondFocus.getWorldPosition(new THREE.Vector3()), handover);
          // Match the target frustum as the pan settles on the UR5.
          const targetYaw = targetView.yaw - item.cluster.demo.camera.yaw;
          viewTurn = close * mix(closeYaw, targetYaw, handover);
          closeElevation = mix(closeElevation, targetView.elevation, handover);
        }
        point.add(focus).sub(item.root.getWorldPosition(new THREE.Vector3()));
      }
      target.lerp(point, close);
      half = mix(half, Math.max(item.setup.height, item.setup.width / aspect) * item.scale, close);
    }
    half = mix(half * (1 + 0.22 * travel), overviewHalf, overview);
    const distance = half / tangent;
    const swivel = (1 - Math.max(overview, travel)) ** 2;
    const azimuth = mix(blend(s => s.bearing), overviewYaw, overview) + viewTurn + swivel * yaw;
    const localElevation = mix(baseElevation, closeElevation, close);
    const elevation = THREE.MathUtils.clamp(mix(localElevation, overviewElevation, overview) + pitch * swivel, 0.12, 1.24);
    // Keep a single shadow map centered on the active station and fade
    // it out before pulling back to the orbit's baked contact patches.
    key.target.position.copy(target);
    // Tighten the shadow camera for small hardware, particularly the needle.
    const focusScale = THREE.MathUtils.clamp(half * 1.7, 0.075, 1);
    key.shadow.camera.zoom = 1 / focusScale;
    key.shadow.camera.updateProjectionMatrix();
    key.shadow.normalBias = 0.003 * focusScale;
    key.shadow.bias = -0.00012 * focusScale;
    const lightYaw = blend(s => s.station.rotation.y) * (1 - overview);
    scene.environmentRotation.y = lightYaw;
    for (const [light, offset] of lights) {
      light.position.copy(offset).applyAxisAngle(up, lightYaw).add(key.target.position);
    }
    floor.visible = contextOpacity < 1;
    floor.position.copy(item.station.position);
    floor.position.y = -0.003;
    key.shadow.intensity = 0.94 * (1 - contextOpacity);
    key.shadow.autoUpdate = contextOpacity < 1;
    camera.aspect = aspect;
    camera.near = distance * .035;
    camera.far = distance + 14;
    camera.position.copy(target).add(radial(azimuth, distance * Math.cos(elevation), distance * Math.sin(elevation)));
    camera.lookAt(target);
    camera.updateProjectionMatrix();
    scene.fog.near = distance + mix(0.82, 4, overview);
    scene.fog.far = distance + mix(4.6, 9, overview);
    lighting.render(scene, focusScale);
    if (item.root && marks.style.display !== "none") annotate(item, time, close);
  }

  function resize() {
    if (!canvas.clientWidth || !canvas.clientHeight) return;
    // Bound the multisampled buffers on very large and high-DPI screens.
    const ratio = Math.min(devicePixelRatio, 1.5, Math.sqrt(2e6 / (canvas.clientWidth * canvas.clientHeight)));
    if (canvas.width !== Math.floor(canvas.clientWidth * ratio) || canvas.height !== Math.floor(canvas.clientHeight * ratio)) {
      renderer.setPixelRatio(ratio);
      renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
      draw();
    }
  }
  const observer = new ResizeObserver(resize);
  observer.observe(canvas);
  const events = new AbortController();
  const options = {signal: events.signal};
  canvas.addEventListener("webglcontextlost", onLost, options);
  window.addEventListener("site-theme-change", () => draw(), options);
  let drag;
  canvas.addEventListener("pointerdown", e => {
    if (!pose || e.button !== 0) return;
    canvas.setPointerCapture(e.pointerId);
    drag = {x: e.clientX, y: e.clientY, yaw, pitch};
  }, options);
  canvas.addEventListener("pointermove", e => {
    if (!drag || !canvas.hasPointerCapture(e.pointerId) || pose.overview > 0.1) return;
    yaw = drag.yaw - (e.clientX - drag.x) * 4 / canvas.clientWidth;
    pitch = drag.pitch + (e.clientY - drag.y) / canvas.clientHeight;
    draw();
  }, options);
  canvas.addEventListener("pointerup", e => {
    if (!drag) return;
    const click = Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6;
    drag = null;
    if (!click) return;
    const box = canvas.getBoundingClientRect();
    const ray = new THREE.Raycaster();
    ray.setFromCamera({x: (e.clientX - box.left) * 2 / box.width - 1, y: 1 - (e.clientY - box.top) * 2 / box.height}, camera);
    const hit = ray.intersectObjects(stations.map(s => s.station).filter(s => s.visible), true)[0];
    let obj = hit?.object;
    while (obj && obj.userData.number === undefined) obj = obj.parent;
    if (obj && (pose.overview || obj.userData.number !== pose.index)) onPick(obj.userData.number);
  }, options);
  canvas.addEventListener("keydown", e => {
    if (e.key === "a" || e.key === "d") yaw += e.key === "a" ? -0.15 : 0.15;
    else if (e.key === "Home") yaw = pitch = 0;
    else return;
    e.preventDefault();
    draw();
  }, options);
  return {
    ready, draw, resize,
    setDetail(value) { zoom = value; draw(); },
    reset() { yaw = pitch = 0; zoom = null; },
    dispose() {
      closed = true;
      events.abort();
      observer.disconnect();
      for (const item of stations) item.scrubber?.dispose();
      scene.traverse(object => {
        if (!object.isMesh) return;
        object.geometry.dispose();
        for (const material of [object.material].flat()) {
          for (const value of Object.values(material)) if (value?.isTexture) value.dispose();
          material.dispose();
        }
      });
      environment.dispose();
      lighting.dispose();
      key.shadow.dispose();
      renderer.dispose();
    },
  };
}
