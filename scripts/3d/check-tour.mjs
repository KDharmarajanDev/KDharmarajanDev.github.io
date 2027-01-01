// Run with node scripts/3d/check-tour.mjs. No renderer or web server needed.
import assert from "node:assert/strict";
import { playbackFrom, sample, stop } from "../../research-3d/camera-rig.js";
import { RESEARCH_TOUR_DATA } from "../../research-3d/clusters-data.js";
import { describeMethod } from "../../research-3d/method.js";

const count = RESEARCH_TOUR_DATA.clusters.length;
assert.deepEqual(RESEARCH_TOUR_DATA.clusters.map(c => c.id),
  ["interactive-learning", "open-world", "cross-embodiment", "surgical"]);
for (const [index, cluster] of RESEARCH_TOUR_DATA.clusters.entries()) {
  assert.equal(cluster.index, index + 1);
  assert.doesNotMatch(cluster.summary, /\b(I|my|mine|me|we|our|us)\b/i, cluster.id + " info card");
}
const epsilon = 1e-6;
function close(actual, expected, label) {
  assert.ok(Math.abs(actual - expected) <= epsilon, `${label} expected ${expected}, got ${actual}`);
}

function read(position) {
  assert.ok(position >= 0 && position <= 1, `Invalid position ${position}`);
  const pose = sample(position, count);
  const { index, time, orbit, overview, travel } = pose;
  assert.ok(Number.isInteger(index) && index >= 0 && index < count, `Invalid station at ${position}`);
  assert.ok(orbit >= 0 && orbit <= count - 1, `Invalid orbit at ${position}`);
  for (const [name, value] of Object.entries({ time, overview, travel })) {
    assert.ok(Number.isFinite(value) && value >= 0 && value <= 1, `Invalid ${name} at ${position}`);
  }
  return { index, time, orbit, overview, travel };
}

const start = read(0);
const end = read(1);
close(start.overview, 1, "Opening overview");
close(end.overview, 0, "Final overview");
close(start.orbit, 0, "First station");
close(end.orbit, count - 1, "Last station");

// Playback and experiment buttons must land on the same frame as scrolling.
let previous = -1;
for (let index = 0; index < count; index++) {
  for (let frame = 0; frame <= 100; frame++) {
    const time = frame / 100;
    const position = stop(index, time, count);
    assert.ok(position > previous, `Out-of-order stop at station ${index}, time ${time}`);
    previous = position;
    const pose = read(position);
    assert.equal(pose.index, index);
    close(pose.time, time, `Station ${index} timeline`);
    close(pose.travel, 0, `Station ${index} at rest`);
  }
  if (index + 1 === count) continue;
  const from = stop(index, 1, count);
  const to = stop(index + 1, 0, count);
  close(read((from + to) / 2).travel, 1, `Pullback leaving station ${index}`);
}

// Resuming anywhere, even on a camera move, must follow the same path and
// timing as uninterrupted playback. Check a reverse seek as well as pauses.
const durations = RESEARCH_TOUR_DATA.clusters.map(({id, demo}) =>
  (demo.frames - 1) / demo.fps * (id === "surgical" ? 1850 : 1000));
const tour = playbackFrom(0, durations);
let elapsed = 1250;
close(tour.at(elapsed), stop(0, 0, count), "Overview approach");
for (const [i, ms] of durations.entries()) {
  elapsed += ms;
  close(tour.at(elapsed), stop(i, 1, count), "End of demonstration " + i);
  if (i + 1 < count) {
    elapsed += 1850;
    close(tour.at(elapsed), stop(i + 1, 0, count), "Arrival at station " + (i + 1));
  }
}
for (let t = elapsed - 1; t > 0; t -= 37) {
  const position = tour.at(t);
  const resumed = playbackFrom(position, durations);
  for (const delta of [0, 16, 500, 2400, elapsed]) {
    close(resumed.at(delta), tour.at(t + delta), "Resume at " + t + " ms after " + delta + " ms");
  }
}
close(playbackFrom(1, durations).at(0), stop(count - 1, 0, count), "Replay completed final demo");
const manual = playbackFrom(stop(1, 0.4, count), durations, {single: true, camera: false});
close(manual.at(0), stop(1, 0.4, count), "Reduced motion resume");
close(manual.at(elapsed), stop(1, 1, count), "Reduced motion stops at current demo");
const video = playbackFrom(stop(1, 1, count), durations, {camera: false});
close(video.at(0), stop(2, 0, count), "Skip camera travel in video fallback");

// Sweep the full path, including the instants where the active category changes.
const steps = 16384;
const forward = [start];
for (let i = 1; i <= steps; i++) {
  const prev = forward[i - 1];
  const pose = read(i / steps);
  assert.ok(pose.index >= prev.index && pose.index <= prev.index + 1);
  if (pose.index === prev.index) assert.ok(pose.time >= prev.time - epsilon);
  assert.ok(pose.orbit >= prev.orbit - epsilon);
  assert.ok(pose.overview <= prev.overview + epsilon);
  for (const key of ["orbit", "travel", "overview"]) {
    assert.ok(Math.abs(pose[key] - prev[key]) < 0.01, `${key} jumps near ${i / steps}`);
  }
  forward.push(pose);
}

// Reversing or interrupting a transition must never carry over the last pose.
for (let i = steps; i >= 0; i--) {
  if (i % 37 === 0) read(1 - i / steps);
  assert.deepEqual(read(i / steps), forward[i]);
}
// Replay the half-open takeover interval in episode 14 in both directions.
const methodAt = (id, frame) => {
  const cluster = RESEARCH_TOUR_DATA.clusters.find(c => c.id === id);
  const time = (frame - (cluster.demo.startFrame || 0)) / (cluster.demo.frames - 1);
  return describeMethod(cluster, time);
};
for (const frame of [1305, 1304, 1187, 1186, 1187, 1305]) {
  const method = methodAt("interactive-learning", frame);
  assert.equal(method.mode === "human", frame >= 1187 && frame < 1305);
  if (method.mode === "human") assert.match(method.explanation, /off target/);
}
for (let f = 0; f < 60; f++) {
  assert.equal(methodAt("surgical", f), null, "Keep the surgical scene unobstructed");
}
assert.deepEqual([0, 119, 120, 240, 120, 119].map(f => methodAt("cross-embodiment", f).mode),
  ["source", "source", "target", "target", "target", "source"]);
console.log(`Camera, timeline and annotation checks passed for ${count} stations.`);
