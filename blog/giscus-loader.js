(() => {
  const container = document.querySelector("[data-giscus-container]");
  if (!container) return;

  const config = {
    repo: "KDharmarajanDev/KDharmarajanDev.github.io",
    repoId: "MDEwOlJlcG9zaXRvcnkyOTUyMzgzMjc=",
    category: "Announcements",
    categoryId: "DIC_kwDOEZj6t84C-zaU",
  };
  const activeTheme = () => document.documentElement.dataset.theme === "dark" ? "dark" : "light";

  const showMessage = (html) => {
    container.innerHTML = `<p class="comments-placeholder">${html}</p>`;
  };

  if (window.location.protocol === "file:") {
    showMessage("Comments load when this page is served over HTTP. Run <code>python3 -m http.server</code> to preview the site.");
    return;
  }

  if (config.repoId.startsWith("REPLACE_") || config.categoryId.startsWith("REPLACE_")) {
    showMessage('Giscus is ready to connect. Follow <a href="/blog/README.md">the one-time setup instructions</a> to enable comments.');
    return;
  }

  const script = document.createElement("script");
  Object.entries({
    src: "https://giscus.app/client.js",
    "data-repo": config.repo,
    "data-repo-id": config.repoId,
    "data-category": config.category,
    "data-category-id": config.categoryId,
    "data-mapping": "pathname",
    "data-strict": "1",
    "data-reactions-enabled": "1",
    "data-emit-metadata": "0",
    "data-input-position": "top",
    "data-theme": activeTheme(),
    "data-lang": "en",
    crossorigin: "anonymous",
    async: "",
  }).forEach(([key, value]) => script.setAttribute(key, value));
  const load = document.createElement("button");
  load.className = "button-link";
  load.textContent = "Load comments from GitHub";
  load.addEventListener("click", () => {
    script.dataset.theme = activeTheme();
    load.replaceWith(script);
  });
  script.addEventListener("error", () => {
    showMessage("Could not load comments. Check your connection and reload to try again.");
  });
  container.appendChild(load);

  window.addEventListener("site-theme-change", (event) => {
    const iframe = document.querySelector("iframe.giscus-frame");
    iframe?.contentWindow.postMessage(
      {
        giscus: {
          setConfig: {
            theme: event.detail,
          },
        },
      },
      "https://giscus.app",
    );
  });
})();
