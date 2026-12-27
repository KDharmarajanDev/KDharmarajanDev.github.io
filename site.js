// The page head restores dark mode before CSS is painted.
const root = document.documentElement;
const button = document.querySelector("[data-theme-toggle]");

function syncTheme() {
  const dark = root.dataset.theme === "dark";
  const label = dark ? "Switch to light mode" : "Switch to dark mode";
  button.title = label;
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

// Keep the preview unobscured until play. Without JS the native controls remain.
for (const video of document.querySelectorAll(".publication-media video")) {
  const play = document.createElement("button");
  play.type = "button";
  play.className = "play";
  play.setAttribute("aria-label", "Play video for " + video.closest("article").querySelector("h3").textContent);
  play.addEventListener("click", () => {
    play.remove();
    video.controls = true;
    video.focus({ preventScroll: true });
    video.play().catch(() => { /* The native controls remain available for retry. */ });
  });
  video.controls = false;
  video.after(play);
}
