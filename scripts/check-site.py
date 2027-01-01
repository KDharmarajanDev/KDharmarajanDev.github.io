#!/usr/bin/env python3
"""Check local assets, links, content freshness and publication media offline."""

from html.parser import HTMLParser
import json
from math import isclose
from pathlib import Path
import re
import struct
from urllib.parse import urljoin, urlsplit

from update import INDEX, ROOT, read, render, repository


CDN_RE = re.compile(r"https?://(?:unpkg\.com|cdn\.jsdelivr\.net|esm\.sh|cdnjs\.cloudflare\.com)/", re.I)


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


class HomePage(Page):
    """Track the inline viewer separately from the regular publication list."""

    def __init__(self, path):
        self.tags = []
        self.regions = []
        self.buttons = []
        self.viewers = []
        self.inline_scripts = []
        self.script_type = None
        super().__init__(path)

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        values = dict(attrs)
        if tag in {"nav", "section"}:
            self.regions.append("nav" if tag == "nav" else values.get("id"))
        region = self.regions[-1] if self.regions else None
        if "data-tour-open" in values:
            self.buttons.append((tag, region, values))
        if values.get("id") == "research-tour":
            self.viewers.append((tag, region, "hidden" in values))
        if tag == "script" and "src" not in values:
            self.script_type = values.get("type", "text/javascript")
        for key in ("src", "href", "poster", "srcset", "imagesrcset"):
            if values.get(key):
                self.tags.append((tag, values[key], values))

    def handle_endtag(self, tag):
        if tag in {"nav", "section"} and self.regions:
            self.regions.pop()
        if tag == "script":
            self.script_type = None

    def handle_data(self, data):
        if self.script_type is not None:
            self.inline_scripts.append((self.script_type, data))

    def check_tour(self):
        regions = sorted(region or "" for _, region, _ in self.buttons)
        if regions != ["publications"]:
            yield "expected a single 3D Tour button inside #publications"
        for tag, region, attrs in self.buttons:
            if (
                tag != "button" or attrs.get("type") != "button"
                or attrs.get("aria-controls") != "research-tour"
                or attrs.get("aria-expanded") != "false"
            ):
                yield f"invalid collapsed #research-tour button in {region}"
        if self.viewers != [("div", "publications", True)]:
            yield "expected one hidden div#research-tour inside #publications"

        # An import map only names modules. Actual script tags, media and
        # preload links would fetch assets before the viewer is opened.
        for tag, target, _ in self.tags:
            if tag != "a" and any(
                token in target.lower()
                for token in ("three", "research-3d", ".glb", ".gltf", "meshopt", "draco")
            ):
                yield f"must not preload 3D assets or scripts ({tag} -> {target})"
        imports = {}
        for kind, data in self.inline_scripts:
            if kind == "importmap":
                try:
                    imports.update(json.loads(data)["imports"])
                except (KeyError, TypeError, ValueError):
                    yield "invalid inline import map"
        for name, path in {"three": "three.module.min.js", "three/addons/": "addons/"}.items():
            target = imports.get(name)
            if not isinstance(target, str) or target.split("?")[0] not in {
                f"{prefix}/research-3d/vendor/three/{path}" for prefix in ("", ".")
            }:
                yield f"import map must resolve {name} to the local Three.js runtime"
        scripts = "\n".join(data for kind, data in self.inline_scripts if kind != "importmap")
        if not re.search(r"""\bimport\s*\(\s*['"]\.?/research-3d/main\.js(?:\?[^'"]*)?['"]""", scripts):
            yield "expected a dynamic import of research-3d/main.js"
        if re.search(r"""\bimport\s*(?:[^;'"()]*\bfrom\s*)?['"](?:three|\.?/research-3d/)""", scripts):
            yield "3D modules must load dynamically on demand"


def load_clusters_data(path: Path):
    source = path.read_text()
    match = re.search(r"export const RESEARCH_TOUR_DATA = (\{.*\});\s*$", source, re.DOTALL)
    if not match:
        raise ValueError("could not parse RESEARCH_TOUR_DATA JSON object from research-3d/clusters-data.js")
    return json.loads(match.group(1))


def check_scene(path: Path, demo):
    blob = path.read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", blob)
    if (magic, version, size, kind) != (b"glTF", 2, len(blob), b"JSON") or length > size - 20:
        raise ValueError("invalid GLB header")
    if size > 1_500_000:
        raise ValueError(f"{size} bytes exceeds the 1.5 MB scene budget")
    model = json.loads(blob[20:20 + length])
    accessors = model["accessors"]

    # A shared mesh is drawn once per node that references it.
    triangles = draws = 0
    for node in model["nodes"]:
        if "mesh" not in node:
            continue
        for primitive in model["meshes"][node["mesh"]]["primitives"]:
            if primitive.get("mode", 4) != 4:
                raise ValueError("expected triangle-list geometry")
            index = primitive["indices"] if "indices" in primitive else primitive["attributes"]["POSITION"]
            count = accessors[index]["count"]
            if count % 3:
                raise ValueError("incomplete triangle in mesh")
            triangles += count // 3
            draws += 1
    # Budgets include the kitchen and both complete dVRK manipulators.
    limit = {"interactive-learning": 110_000, "surgical": 70_000}.get(path.parent.name, 35_000)
    if not 0 < triangles <= limit or not 0 < draws <= 30:
        raise ValueError(f"scene geometry outside budget (triangles {triangles}/{limit}, draws {draws}/30)")

    clips = model.get("animations", [])
    if len(clips) != 1 or clips[0].get("name") != "task_rollout" or not clips[0]["channels"]:
        raise ValueError("expected one nonempty task_rollout animation")
    clip = clips[0]
    times = [accessors[clip["samplers"][c["sampler"]]["input"]] for c in clip["channels"]]
    start = min(t["min"][0] for t in times)
    end = max(t["max"][0] for t in times)
    # Match the viewer's last frame timestamp, allowing glTF float rounding.
    expected = (demo["frames"] - 1) / demo["fps"]
    if start != 0 or not isclose(end, expected, abs_tol=0.001):
        raise ValueError(f"task_rollout spans {start:g}–{end:g} s, expected 0–{expected:g} s")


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

pages = {p: HomePage(p) if p == INDEX else Page(p)
         for p in [*ROOT.glob("*.html"), *(ROOT / "blog").rglob("*.html"),
                   *(ROOT / "research-3d").rglob("*.html")]}
failures.extend(f"index.html: {issue}" for issue in pages[INDEX].check_tour())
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

required = [
    ROOT / "research-3d" / "index.html",
    ROOT / "research-3d" / "interactive.css",
    ROOT / "research-3d" / "clusters-data.js",
    ROOT / "research-3d" / "main.js",
    ROOT / "research-3d" / "method.js",
    ROOT / "research-3d" / "annotations.js",
    ROOT / "research-3d" / "stage.js",
    ROOT / "research-3d" / "lighting.js",
    ROOT / "research-3d" / "animation-scrubber.js",
    ROOT / "research-3d" / "camera-rig.js",
    ROOT / "research-3d" / "vendor" / "three" / "LICENSE",
    ROOT / "research-3d" / "vendor" / "three" / "three.module.min.js",
    ROOT / "research-3d" / "vendor" / "three" / "three.core.min.js",
    ROOT / "research-3d" / "vendor" / "three" / "addons" / "loaders" / "GLTFLoader.js",
    ROOT / "research-3d" / "vendor" / "three" / "addons" / "libs" / "meshopt_decoder.module.js",
    ROOT / "research-3d" / "vendor" / "three" / "addons" / "environments" / "RoomEnvironment.js",
    ROOT / "research-3d" / "vendor" / "three" / "addons" / "utils" / "BufferGeometryUtils.js",
    ROOT / "research-3d" / "assets" / "clusters" / "open-world" / "PANDA-LICENSE.txt",
    ROOT / "research-3d" / "assets" / "clusters" / "cross-embodiment" / "UR5-LICENSE.txt",
    ROOT / "research-3d" / "assets" / "clusters" / "cross-embodiment" / "ROBOTIQ-LICENSE.txt",
    ROOT / "research-3d" / "assets" / "clusters" / "surgical" / "DVRK-LICENSE.txt",
    ROOT / "research-3d" / "assets" / "clusters" / "surgical" / "THIRD_PARTY_NOTICES.md",
]
failures.extend(f"missing {path.relative_to(ROOT)}" for path in required if not path.is_file())

# The publication list is generated from these same records and checked above.
by_title = {paper["title"]: paper for paper in papers}
clusters_file = ROOT / "research-3d" / "clusters-data.js"
if clusters_file.exists():
    try:
        tour_data = load_clusters_data(clusters_file)
        clusters = tour_data.get("clusters", [])
        expected_ids = {"open-world", "cross-embodiment", "interactive-learning", "surgical"}
        if len(clusters) != 4 or {cluster["id"] for cluster in clusters} != expected_ids:
            failures.append("research-3d/clusters-data.js must list each of the four chapters once")
        featured_count = 0
        titles = set()
        for cluster in clusters:
            folder = clusters_file.parent / "assets" / "clusters" / cluster["id"]
            for filename in ("poster.webp", "rollout.mp4"):
                if not (folder / filename).is_file():
                    failures.append(f"missing {cluster['id']}/{filename}")
            try:
                demo = cluster["demo"]
                check_scene(folder / demo["model"], demo)
            except (OSError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError, struct.error) as exc:
                failures.append(f"{cluster['id']} scene: {exc}")
            for paper in cluster.get("papers", []):
                featured_count += 1
                title = paper.get("title", "")
                if title in titles or by_title.get(title, {}).get("venue") != paper["venue"]:
                    failures.append(f'duplicate or mismatched publication venue for "{title}"')
                titles.add(title)
                if title not in by_title:
                    failures.append(f'featured paper "{title}" not found in index.html')
                else:
                    index_links = by_title[title]["links"].values()
                    for link in paper.get("links", []):
                        href = link.get("href", "")
                        if href not in index_links:
                            failures.append(
                                f'featured paper "{title}" link "{href}" does not match index.html'
                            )
        if featured_count != 9:
            failures.append(
                f"research-3d/clusters-data.js expected 9 featured papers, found {featured_count}"
            )
    except Exception as exc:
        failures.append(str(exc))

tour_dir = ROOT / "research-3d"
if tour_dir.exists():
    for asset_file in tour_dir.rglob("*"):
        if asset_file.is_file() and asset_file.suffix in {".html", ".js", ".css"}:
            if "vendor" in asset_file.parts:
                continue
            if CDN_RE.search(asset_file.read_text()):
                failures.append(f"{asset_file.relative_to(ROOT)} references an external CDN")

if failures:
    raise SystemExit("Offline checks failed:\n- " + "\n- ".join(failures))
print(f"Checked {len(pages)} pages, {len(papers)} papers, {len(pages[INDEX].videos)} inline videos, "
      f"{len(read('news'))} updates and the four-scene 3D tour.")
