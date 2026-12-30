#!/usr/bin/env python3
"""Check local assets, links, content freshness and publication media offline."""

from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from update import INDEX, ROOT, read, render, repository


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path.relative_to(ROOT)
        self.ids = set()
        self.links = []
        self.videos = set()
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                failures.append(f"{self.path}: duplicate id {attrs['id']}")
            self.ids.add(attrs["id"])
        for key in ("src", "href", "poster"):
            if attrs.get(key):
                self.links.append(attrs[key])
        if "srcset" in attrs:
            self.links.extend(src.strip().split()[0] for src in attrs["srcset"].split(","))
        if self.path == INDEX.relative_to(ROOT):
            if tag == "video":
                self.videos.add(attrs.get("src"))
                required = {"muted", "playsinline", "loop", "controls", "data-autoplay"}
                if (attrs.get("preload") != "none" or not attrs.get("poster")
                        or not required.issubset(attrs) or "autoplay" in attrs):
                    failures.append("Keep previews muted, inline, looping and started by the viewport observer")
            if tag == "img" and ("alt" not in attrs or attrs["src"].lower().endswith(".gif")):
                failures.append(f"Expected a still image with alt text: {attrs['src']}")

    def check(self):
        for link in self.links:
            url = urlsplit(urljoin("/" + self.path.as_posix(), link))
            if url.netloc or url.scheme:
                continue
            target = ROOT / url.path.lstrip("/")
            if target.is_dir():
                target /= "index.html"
            if not target.is_file() or (
                url.fragment and target in pages and url.fragment not in pages[target].ids
            ):
                failures.append(f"{self.path} -> {link}")


failures = []
try:
    html = INDEX.read_text(encoding="utf-8")
    if render(html) != html:
        failures.append("index.html is stale. Run python3 scripts/update.py")
    papers = read("publications")
    repos = {repository(url) for p in papers for url in p["links"].values()} - {None}
    if repos != set(read("stars")["repos"]):
        print("Star snapshot differs from the paper list. Refresh when online if desired.")
except (ValueError, KeyError, AttributeError, TypeError, OSError) as exc:
    raise SystemExit(f"Check content files: {exc}") from exc

pages = {p: Page(p) for p in [*ROOT.glob("*.html"), *(ROOT / "blog").rglob("*.html")]}
for page in pages.values():
    page.check()
for project in ("i3l", "chord", "dream2flow", "rovi", "bomp", "mirage", "stitch", "orbit", "fleetdagger"):
    video = f"/assets/thumbs/{project}.mp4"
    if video not in pages[INDEX].videos:
        failures.append(f"Missing inline video: {video}")
for path in ("CNAME", "robots.txt", "favicon.ico", "blog/post-template.html", "blog/giscus-loader.js",
             "blog/giscus-theme.css", "assets/Dharmarajan_Karthik_Resume.pdf", "assets/Dharmarajan_Karthik_CV.pdf"):
    if not (ROOT / path).is_file():
        failures.append(f"Missing {path}")
if failures:
    raise SystemExit("Offline checks failed:\n- " + "\n- ".join(failures))
print(f"Checked {len(pages)} pages, {len(papers)} papers, {len(pages[INDEX].videos)} inline videos "
      f"and {len(read('news'))} updates.")
