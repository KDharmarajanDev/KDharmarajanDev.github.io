// The page head restores dark mode before CSS is painted.
const root = document.documentElement;
const button = document.querySelector("[data-theme-toggle]");

function syncTheme() {
  const dark = root.dataset.theme === "dark";
  const label = dark ? "Switch to light mode" : "Switch to dark mode";
  button.title = label;
  button.setAttribute("aria-pressed", String(dark));
  button.setAttribute("aria-label", label);
  document.querySelector('meta[name="theme-color"]').content =
    getComputedStyle(document.body).backgroundColor;
}

if (button) {
  button.disabled = false;
  syncTheme();
  button.addEventListener("click", () => {
    const theme = root.dataset.theme === "dark" ? "light" : "dark";
    root.dataset.theme = theme;
    try {
      localStorage.setItem("site-theme", theme);
    } catch {
      // Private browsing can disable storage. Keep this tab usable.
    }
    syncTheme();
    window.dispatchEvent(new CustomEvent("site-theme-change", { detail: theme }));
  });
}

// All entries remain readable if scripting is unavailable.
const timeline = document.querySelector(".timeline-toggle");
if (timeline) {
  const panel = document.getElementById(timeline.getAttribute("aria-controls"));
  function expandNews(open) {
    timeline.setAttribute("aria-expanded", String(open));
    panel.setAttribute("aria-hidden", String(!open));
    panel.toggleAttribute("inert", !open);
    panel.classList.toggle("is-open", open);
  }

  // As the archive grows, allow the expanded panel to fit every entry.
  if ("ResizeObserver" in window) {
    new ResizeObserver(([entry]) => {
      panel.style.setProperty("--archive-height", Math.ceil(entry.contentRect.height) + "px");
    }).observe(panel.firstElementChild);
  }
  expandNews(false);
  timeline.disabled = false;
  timeline.addEventListener("click", () => expandNews(timeline.getAttribute("aria-expanded") !== "true"));
}

// Start silent previews only in view. Without JS the native controls remain.
const motion = matchMedia("(prefers-reduced-motion: reduce)");
for (const video of document.querySelectorAll("video[data-autoplay]")) {
  if (!("IntersectionObserver" in window)) break;
  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "play";
  const name = video.closest("article")?.querySelector("h3")?.textContent || video.getAttribute("aria-label");
  let visible = false;
  let enabled = !motion.matches;
  let userPaused = false;

  function label() {
    toggle.classList.toggle("playing", !video.paused);
    toggle.setAttribute("aria-label", (video.paused ? "Play " : "Pause ") + name);
  }

  function sync() {
    if (enabled && visible && !document.hidden) {
      video.play().catch(label); // Autoplay can be blocked. Leave the play button available.
    } else {
      video.pause();
    }
  }

  video.controls = false;
  video.muted = true;
  video.after(toggle);
  video.addEventListener("play", label);
  video.addEventListener("pause", label);
  label();
  toggle.addEventListener("click", () => {
    enabled = video.paused;
    userPaused = !enabled;
    if (enabled) visible = true; // A click can start even a partially visible clip.
    sync();
  });
  motion.addEventListener?.("change", () => {
    enabled = !motion.matches && !userPaused;
    sync();
  });
  document.addEventListener("visibilitychange", sync);
  // Avoid competing with the current demo for a sliver of the next one.
  const observer = new IntersectionObserver(entries => {
    const entry = entries[entries.length - 1];
    visible = entry.isIntersecting && (entry.intersectionRatio >= 1 / 3 || !video.paused);
    sync();
  }, { threshold: [0, 1 / 3] });
  observer.observe(video);
}
