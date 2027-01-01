// All distances in the scroll path are expressed in units of one demonstration.
const approach = 0.63;
const transfer = 0.71;
const clamp = x => Math.max(0, Math.min(1, x));
const ease = x => x * x * (3 - 2 * x);
const length = count => approach + count + (count - 1) * transfer;

export function stop(index, time, count) {
  return clamp((approach + index * (1 + transfer) + clamp(time)) / length(count));
}

// A robot holds its first or last pose while the camera travels. Only the
// scroll position distinguishes those frames from the middle of a camera move.
export function playbackFrom(position, durations, {camera = true, single = false} = {}) {
  const count = durations.length;
  const last = single ? sample(position, count).index : count - 1;
  const end = single ? stop(last, 1, count) : 1;
  // Replay the final demonstration only after reaching the actual endpoint.
  if (position >= end) position = stop(last, 0, count);

  const segments = [];
  let start = 0;
  function add(to, ms) {
    if (to > position && ms > 0) {
      const from = Math.max(position, start);
      segments.push({from, to, duration: ms * (to - from) / (to - start)});
    }
    start = to;
  }
  for (let i = 0; i <= last; i++) {
    add(stop(i, 0, count), camera ? (i === 0 ? 1250 : 1850) : 0);
    add(stop(i, 1, count), durations[i]);
  }

  function at(elapsed) {
    for (const {from, to, duration} of segments) {
      if (elapsed < duration) return from + (to - from) * clamp(elapsed / duration);
      elapsed -= duration;
    }
    return end;
  }
  return {at, end};
}

export function sample(position, count) {
  const p = clamp(position) * length(count) - approach;
  const from = Math.max(0, Math.min(count - 1, Math.floor(p / (1 + transfer))));
  const local = p - from * (1 + transfer);
  const turn = from === count - 1 ? 0 : clamp((local - 1) / transfer);
  const index = from + Number(turn >= 0.5);
  return {
    index,
    time: clamp(p - index * (1 + transfer)),
    orbit: from + ease(turn),
    overview: ease(clamp(-p / approach)),
    travel: Math.sin(Math.PI * turn) ** 2,
  };
}
