import * as THREE from "three";

/**
 * Deterministic normalized [0..1] animation scrubber for a glTF AnimationClip.
 *
 * Unlike default Three.js LoopRepeat (which wraps time === duration back to 0)
 * or naive LoopOnce playback (which stalls after clampWhenFinished), this
 * scrubber sets action.time directly and calls mixer.update(0), guaranteeing:
 *   1. Exact final pose at u === 1.0 (evaluates clip.duration, never wraps).
 *   2. Exact forward and reverse seeking across arbitrary jumps in [0, 1].
 */
export function createAnimationScrubber(root, animations, preferredClipName = "task_rollout") {
  const clips = Array.isArray(animations) ? animations : [];
  const clip =
    THREE.AnimationClip.findByName(clips, preferredClipName) ||
    clips[0] ||
    null;

  if (!clip) {
    return {
      hasAnimation: false,
      clipName: null,
      duration: 0,
      currentNormalized: 0,
      seekNormalized() {},
      dispose() {},
    };
  }

  const mixer = new THREE.AnimationMixer(root);
  const action = mixer.clipAction(clip);

  action.setLoop(THREE.LoopOnce, 1);
  action.clampWhenFinished = true;
  action.enabled = true;
  action.setEffectiveWeight(1);
  action.setEffectiveTimeScale(1);
  action.play();

  // Configure non-wrapping boundary conditions once without advancing past t = 0.
  mixer.update(0);
  action.paused = true;

  const duration = Number.isFinite(clip.duration) && clip.duration > 0 ? clip.duration : 0;
  let currentNormalized = -1;

  function seekNormalized(u) {
    const safeU = Number.isFinite(u) ? Math.max(0, Math.min(1, u)) : 0;
    if (safeU === currentNormalized) {
      return;
    }
    currentNormalized = safeU;

    const targetTime = safeU * duration;
    action.enabled = true;
    action.paused = true;
    action.time = targetTime;
    mixer.update(0);
    root.updateMatrixWorld(true);
  }

  seekNormalized(0);

  return {
    hasAnimation: true,
    clipName: clip.name,
    duration,
    get currentNormalized() {
      return currentNormalized;
    },
    seekNormalized,
    dispose() {
      mixer.stopAllAction();
      mixer.uncacheClip(clip);
      mixer.uncacheRoot(root);
    },
  };
}
