import { RESEARCH_TOUR_DATA } from "./clusters-data.js?v=21";
import { playbackFrom, sample, stop } from "./camera-rig.js?v=20";
import { describeMethod } from "./method.js?v=17";

const { clusters } = RESEARCH_TOUR_DATA;
const count = clusters.length;
const clamp = n => Math.max(0, Math.min(n, 1));
const asset = (cluster, filename) => new URL("./assets/clusters/" + cluster.id + "/" + filename, import.meta.url).href;
const duration = ({demo}) => (demo.frames - 1) / demo.fps;
const reduced = matchMedia("(prefers-reduced-motion: reduce)");

export function createTour(host, track, showList) {
  host.innerHTML = `
    <div class="tour-media">
      <canvas tabindex="0" aria-label="Robot demonstrations. Select a station or drag to rotate."></canvas>
      <svg class="tour-marks" aria-hidden="true"></svg>
      <video muted playsinline preload="none" hidden></video>
      <p class="tour-loading" role="status">Loading the robots…</p>
    </div>
    <div class="tour-introduction">
      <span class="tour-hint"></span>
      <button class="tour-start" type="button">
        <svg viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M4 2.5 13 8l-9 5.5Z"/></svg>
        <span>Play tour</span>
      </button>
    </div>
    <div class="tour-tools" hidden>
      <div class="tour-select">
        <button type="button" data-prev aria-label="Previous experiment">
          <svg viewBox="0 0 20 20" aria-hidden="true"><path d="m12.5 4-6 6 6 6"/></svg>
        </button>
        <button type="button" data-next aria-label="Next experiment">
          <svg viewBox="0 0 20 20" aria-hidden="true"><path d="m7.5 4 6 6-6 6"/></svg>
        </button>
        <button type="button" data-info aria-expanded="false" aria-controls="tour-details">
          <span id="tour-title" aria-live="polite"></span>
          <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="8"/><path d="M10 9v5m0-9v1"/></svg>
        </button>
      </div>
      <div class="tour-options">
        <button type="button" data-play>Play</button>
        <button type="button" data-detail>Close-up</button>
        <button type="button" data-overview>Overview</button>
      </div>
      <div id="tour-details" hidden>
        <p class="tour-summary"></p>
        <h3>Papers</h3>
        <ul class="tour-papers"></ul>
      </div>
    </div>
    <button type="button" class="tour-insight" aria-pressed="true" title="Hide method annotations" hidden>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12q10-15 20 0-10 15-20 0Z"/><circle cx="12" cy="12" r="3"/></svg>
      <span><strong></strong> <span></span></span>
    </button>`;
  const $ = selector => host.querySelector(selector);
  const canvas = $("canvas"), video = $("video"), play = $("[data-play]");
  const startTour = $(".tour-start");
  const detail = $("[data-detail]");
  const loading = $(".tour-loading"), nav = document.querySelector(".section-nav");
  let stage, initializing, visible = false, failed = false, zoom = false;
  let position = 0, pose, lastKey, serial = 0, playing = false, animation, target = 0;
  let startY = 0, span = 0, expectedY, lastTick, following = false;
  const recordings = new Map();
  const info = $("[data-info]"), details = $("#tour-details");
  const insight = $(".tour-insight"), marks = $(".tour-marks");
  let annotations = true;
  insight.onclick = () => {
    annotations = !annotations;
    insight.setAttribute("aria-pressed", String(annotations));
    insight.title = annotations ? "Hide method annotations" : "Show method annotations";
    render(position);
  };
  function expand(value) {
    details.hidden = !value;
    info.setAttribute("aria-expanded", String(value));
  }
  info.onclick = () => expand(details.hidden);
  $("[data-prev]").onclick = () => go((pose.index + count - 1) % count);
  $("[data-next]").onclick = () => go((pose.index + 1) % count);
  const media = $(".tour-media");
  media.addEventListener("pointerdown", () => expand(false));

  function paperRow(paper) {
    const row = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = paper.shortTitle;
    title.title = paper.title;
    row.append(title);
    for (const link of paper.links) {
      if (!["Paper", "Website", "Code"].includes(link.label)) continue;
      const a = document.createElement("a");
      a.href = link.href;
      a.target = "_blank";
      a.rel = "noreferrer";
      a.textContent = link.label;
      a.setAttribute("aria-label", paper.shortTitle + " " + link.label);
      row.append(a);
    }
    return row;
  }

  function describe(index, intro) {
    const cluster = clusters[index];
    $(".tour-introduction").hidden = !intro || !stage;
    $(".tour-tools").hidden = intro || (!stage && !failed);
    $(".tour-hint").textContent = span ? "Scroll or select a robot" : "Select a robot";
    updatePlayButtons();
    host.classList.toggle("tour-intro", intro);
    canvas.setAttribute("aria-label", intro ? "Select a robot or press 1 through 4 to choose a demonstration."
      : cluster.demo.robot + ". Drag or press A and D to rotate. Home resets the camera.");
    if (intro) return;
    $("#tour-title").textContent = cluster.shortLabel;
    info.setAttribute("aria-label", cluster.shortLabel + " overview and papers");
    $(".tour-summary").textContent = cluster.summary;
    $(".tour-papers").replaceChildren(...cluster.papers.map(paperRow));
  }

  // A blob keeps reverse seeks local even on preview servers without Range support.
  async function recording(cluster) {
    const id = ++serial;
    loading.hidden = true;
    const url = asset(cluster, "rollout.mp4?v=6");
    video.removeAttribute("src");
    video.poster = asset(cluster, "poster.webp?v=6");
    video.setAttribute("aria-label", cluster.demo.title);
    video.load();
    if (!recordings.has(url)) {
      recordings.set(url, fetch(url).then(response => {
        if (!response.ok) throw new Error("Missing footage");
        return response.blob();
      }).then(blob => URL.createObjectURL(blob)));
    }
    try {
      const src = await recordings.get(url);
      if (serial === id) video.src = src;
    } catch {
      recordings.delete(url);
      if (serial === id) video.src = url;
    }
  }
  function seek() {
    if (video.hidden || !video.paused || !video.readyState || video.seeking || video.error || !pose) return;
    const {frames, fps} = clusters[pose.index].demo;
    const frame = Math.round(pose.time * (frames - 1));
    if (Math.floor(video.currentTime * fps) !== frame) video.currentTime = (frame + 0.25) / fps;
  }
  function syncRecording() {
    if (video.hidden || !playing || !video.readyState || video.error) return seek();
    video.currentTime = pose.time * duration(clusters[pose.index]);
    // If native playback is unavailable, the same clock still drives paused seeks.
    video.play().catch(seek);
  }
  video.addEventListener("loadedmetadata", syncRecording);
  video.addEventListener("seeked", seek);
  video.addEventListener("error", () => {
    if (!video.hidden) {
      loading.textContent = "Video unavailable. See the project links.";
      loading.hidden = false;
      expand(true);
    }
  });

  function render(p) {
    position = clamp(p);
    const next = sample(position, count);
    const intro = next.overview > 0.58 && !failed;
    const cluster = clusters[next.index];
    if (pose && pose.index !== next.index) {
      zoom = false;
      expand(false);
    }
    pose = next;
    const method = describeMethod(cluster, pose.time);
    insight.hidden = !method || intro || (!stage && !failed) || Math.max(pose.travel, pose.overview) > 0.08;
    if (method && insight.dataset.phase !== method.label) {
      insight.dataset.phase = method.label;
      insight.dataset.mode = method.mode || "";
      insight.querySelector("strong").textContent = method.label;
      insight.querySelector("span span").textContent = method.explanation;
      insight.setAttribute("aria-label", "Method annotations. " + method.label + ". " + method.explanation);
    }
    // Keep the paired videos as the automatic fallback on devices without WebGL.
    marks.style.display = failed || !annotations || insight.hidden ? "none" : "";
    const key = [pose.index, intro, failed, zoom, reduced.matches].join("/");
    if (key !== lastKey) {
      lastKey = key;
      host.classList.toggle("tour-unannotated", !method);
      describe(pose.index, intro);
      canvas.hidden = !stage;
      video.hidden = !failed;
      if (!failed) video.pause();
      else if (video.dataset.chapter !== cluster.id) {
        video.dataset.chapter = cluster.id;
        recording(cluster);
      } else syncRecording();
      if (!canvas.hidden) stage.resize();
      $("[data-overview]").hidden = failed;
      detail.hidden = failed;
      detail.textContent = zoom ? "Full view" : "Close-up";
    }
    if (failed) seek();
    else stage?.draw(pose);
  }

  const section = track.parentElement;
  function measure() {
    if (!visible) return;
    const top = Math.ceil(nav.getBoundingClientRect().height);
    track.style.setProperty("--nav-height", top + "px");
    track.style.setProperty("--tour-width", document.documentElement.clientWidth + "px");
    track.classList.toggle("tour-manual", reduced.matches || innerHeight - top < 375);
    const sticky = track.firstElementChild;
    startY = track.getBoundingClientRect().top + scrollY - top;
    span = Math.max(0, track.offsetHeight - sticky.offsetHeight);
    // Align the native #publications link with the full-height viewer.
    const inset = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
    const sectionY = section.getBoundingClientRect().top + scrollY;
    section.style.scrollMarginTop = (sectionY - startY - inset) + "px";
  }
  function move(p) {
    render(p);
    if (span) {
      window.scrollTo({top: startY + span * position, behavior: "instant"});
      expectedY = window.scrollY;
    }
  }
  function pause() {
    cancelAnimationFrame(animation);
    media.style.opacity = "";
    following = false;
    if (!playing) return;
    playing = false;
    video.pause();
    updatePlayButtons();
  }
  function updatePlayButtons() {
    play.textContent = playing ? "Pause" : "Play";
    play.setAttribute("aria-pressed", String(playing));
    startTour.querySelector("span").textContent = reduced.matches ? "First experiment" : playing ? "Pause" : "Play tour";
    startTour.querySelector("svg").toggleAttribute("hidden", playing);
  }
  // Explicit jumps skip every intervening rollout. Only scrolling and
  // continuous playback travel through the world between stations.
  function jump(destination) {
    pause();
    expand(false);
    measure();
    const start = performance.now();
    let switched = false;
    function tick(now) {
      const t = reduced.matches ? 1 : clamp((now - start) / 380);
      if (!switched && t >= 0.5) {
        switched = true;
        zoom = false;
        stage?.reset();
        move(destination);
      }
      media.style.opacity = t === 1 ? "" : String(Math.cos(Math.PI * t) ** 2);
      if (t < 1) animation = requestAnimationFrame(tick);
    }
    tick(start);
  }
  function go(i) {
    jump(stop(i, 0, count));
  }
  function scrollPosition() {
    // Keep subpixel progress on pause/resume. For a manual scroll use the
    // latest offset, even if the easing loop hasn't caught up to it yet.
    if (!span || window.scrollY === expectedY) return position;
    return clamp((window.scrollY - startY) / span);
  }
  function readScroll() {
    if (!visible || !span || window.scrollY === expectedY) return;
    expectedY = undefined;
    target = scrollPosition();
    if (following || target === position) return;
    pause();
    following = true;
    lastTick = performance.now() - 10;
    function follow(now) {
      const factor = 1 - Math.exp(-Math.max(now - lastTick, 1) / 115);
      lastTick = now;
      const rest = Math.abs(target - position) < 0.00008;
      render(rest ? target : position + (target - position) * factor);
      if (!rest) animation = requestAnimationFrame(follow);
      else following = false;
    }
    animation = requestAnimationFrame(follow);
  }

  function resume() {
    pause();
    measure();
    // Allow time to see the entry and exit in the sped-up STITCH sequence.
    const durations = clusters.map(c => duration(c) * (stage && c.id === "surgical" ? 1850 : 1000));
    const playback = playbackFrom(scrollPosition(), durations, {
      camera: Boolean(stage) && !reduced.matches,
      single: reduced.matches,
    });
    move(playback.at(0));
    playing = true;
    updatePlayButtons();
    syncRecording();
    const start = performance.now();
    function tick(now) {
      move(playback.at(now - start));
      if (position >= playback.end) return pause();
      animation = requestAnimationFrame(tick);
    }
    animation = requestAnimationFrame(tick);
  }
  play.onclick = () => playing ? pause() : resume();
  startTour.onclick = () => reduced.matches ? go(0) : play.click();
  $("[data-overview]").onclick = () => jump(0);
  // While the camera is between experiments, act on the category shown in
  // the heading immediately, even if scrolling stopped mid-transition.
  function focusDemo() {
    expand(false);
    if (pose.travel > 0.001 || pose.overview > 0.001) {
      pause();
      move(stop(pose.index, pose.time, count));
    }
  }
  detail.onclick = () => {
    focusDemo();
    zoom = !zoom;
    stage.setDetail(zoom);
    render(position);
  };
  host.addEventListener("keydown", event => {
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (event.key === "Escape" && !details.hidden) {
      expand(false);
      info.focus({preventScroll: true});
    } else if (event.key === "Escape") showList();
    else if (/^[1-4]$/.test(event.key)) go(Number(event.key) - 1);
    else if (event.key === " " && !event.target.closest("button,a")) {
      if (host.classList.contains("tour-intro")) startTour.click();
      else play.click();
    }
    else return;
    event.preventDefault();
  });

  function fallback() {
    failed = true;
    loading.hidden = true;
    stage?.dispose();
    stage = null;
    lastKey = null;
    if (visible) render(position);
  }
  async function prepare() {
    let world;
    try {
      const {createStage} = await import("./stage.js?v=23");
      world = createStage(canvas, clusters, fallback, go, marks);
      await world.ready;
      if (failed) return world.dispose();
      stage = world;
      loading.hidden = true;
      lastKey = null;
      if (visible) render(position);
    } catch {
      if (!stage) world?.dispose();
      fallback();
    }
  }
  let approach;
  function loadWorld() {
    approach?.disconnect();
    if (visible) initializing ||= prepare();
  }
  function open({id, restore = false} = {}) {
    pause();
    visible = true;
    expand(false);
    track.classList.add("tour-open");
    measure();
    zoom = false;
    stage?.reset();
    lastKey = null;
    if (restore) {
      // Keep the browser's scroll position and keyboard focus on a return visit.
      render(scrollPosition());
      if ("IntersectionObserver" in window) {
        approach = new IntersectionObserver(entries => {
          if (entries.some(entry => entry.isIntersecting)) loadWorld();
        }, {rootMargin: "400px 0px"});
        approach.observe(track);
        return;
      }
    } else {
      const index = clusters.findIndex(c => c.id === id);
      if (!span) window.scrollTo({top: startY, behavior: "instant"});
      move(index >= 0 ? stop(index, 0, count) : 0);
      host.focus({preventScroll: true});
    }
    loadWorld();
  }
  function close() {
    if (!visible) return;
    approach?.disconnect();
    pause();
    visible = false;
    track.classList.remove("tour-open", "tour-manual");
    section.style.removeProperty("scroll-margin-top");
  }
  window.addEventListener("scroll", readScroll, {passive: true});
  // Let normal navigation and direct scrolling interrupt autoplay immediately.
  const interrupt = () => { if (visible && !following) pause(); };
  window.addEventListener("wheel", interrupt, {passive: true});
  window.addEventListener("touchmove", interrupt, {passive: true});
  nav.addEventListener("click", event => { if (event.target.closest("a")) interrupt(); });
  function layout() {
    if (!visible) return;
    const pinned = window.scrollY >= startY - 1 && window.scrollY <= startY + span + 1;
    measure();
    lastKey = null;
    if (pinned) move(position);
    else render(position);
  }
  window.addEventListener("resize", layout);
  reduced.addEventListener("change", layout);
  document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
  window.addEventListener("pagehide", e => {
    pause();
    if (!e.persisted) {
      stage?.dispose();
      for (const request of recordings.values()) request.then(url => URL.revokeObjectURL(url), () => {});
    }
  });
  return {open, close};
}
