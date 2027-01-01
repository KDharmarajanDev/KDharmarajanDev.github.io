#!/usr/bin/env python3
"""Run lightweight offline checks for the static site."""

from html.parser import HTMLParser
import json
from math import isclose
from pathlib import Path
import re
import struct
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
HTML_FILES = (
    list(ROOT.glob("*.html"))
    + list((ROOT / "blog").rglob("*.html"))
    + (list((ROOT / "research-3d").rglob("*.html")) if (ROOT / "research-3d").exists() else [])
)
GITHUB_REPO_RE = re.compile(r"https://github\.com/([^/\"?#]+/[^/\"?#]+)")
STAR_SNAPSHOT_RE = re.compile(r'"([^"]+/[^"]+)":\s*(\d+),')
CDN_RE = re.compile(r"https?://(?:unpkg\.com|cdn\.jsdelivr\.net|esm\.sh|cdnjs\.cloudflare\.com)/", re.I)

# Authors listed here may intentionally appear without a profile link.
AUTHORS_WITHOUT_LINKS_ALLOWED = {
    "Hugo Zhan",
}


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.tags = []

    def handle_starttag(self, tag, attrs):
        if tag not in {"a", "img", "link", "script", "source", "video"}:
            return
        values = dict(attrs)
        target = values.get("href") or values.get("src")
        if target:
            self.tags.append((tag, target, values))
            if target.startswith("/"):
                self.links.append((tag, target))
            elif not re.match(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|#|//)", target):
                self.links.append((tag, target))


class HomeParser(LinkParser):
    """Track the inline viewer separately from the regular publication list."""

    def __init__(self):
        super().__init__()
        self.regions = []
        self.buttons = []
        self.viewers = []
        self.inline_scripts = []
        self.script_type = None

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
        for key in ("poster", "srcset", "imagesrcset"):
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


class PublicationParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.authors = set()
        self.publications = {}
        self.venues = {}
        self._in_venue = False
        self._in_pub = False
        self._in_title = False
        self._title_parts = []
        self._current_title = None
        self._current_links = set()
        self._in_author_list = False
        self._author_text = []
        self._ignored_tag_depth = 0

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        classes = values.get("class", "").split()
        if tag == "article" and "publication" in classes:
            self._in_pub = True
            self._current_title = None
            self._current_links = set()
        elif self._in_pub and tag == "h3":
            self._in_title = True
            self._title_parts = []
        elif self._in_pub and tag == "a" and values.get("href"):
            self._current_links.add(values["href"])
        elif self._in_pub and tag == "p" and "publication-venue" in classes:
            self._in_venue = True
            self._venue = []
        elif tag == "p" and "publication-authors" in classes:
            self._in_author_list = True
            self._author_text = []
        elif self._in_author_list and tag == "sup":
            self._ignored_tag_depth += 1

    def handle_endtag(self, tag):
        if self._in_venue and tag == "p":
            self.venues[self._current_title] = " ".join("".join(self._venue).split())
            self._in_venue = False
        if self._in_author_list and tag == "sup":
            self._ignored_tag_depth -= 1
        elif self._in_author_list and tag == "p":
            self.authors.update(
                name.strip() for name in "".join(self._author_text).split(",") if name.strip()
            )
            self._in_author_list = False
        elif self._in_title and tag == "h3":
            self._current_title = " ".join("".join(self._title_parts).split())
            self._in_title = False
        elif self._in_pub and tag == "article":
            if self._current_title:
                self.publications[self._current_title] = set(self._current_links)
            self._in_pub = False

    def handle_data(self, data):
        if self._in_venue:
            self._venue.append(data)
        if self._in_author_list and not self._ignored_tag_depth:
            self._author_text.append(data)
        if self._in_title:
            self._title_parts.append(data)


def author_links():
    source = (ROOT / "author-links.js").read_text()
    mapping = re.search(r"const authorLinks = \{(.*?)\n\}", source, re.DOTALL)
    if not mapping:
        raise SystemExit("Offline checks failed:\n- could not read authorLinks from author-links.js")
    return set(re.findall(r'^\s*"([^"]+)":\s*"[^"]+",?\s*$', mapping.group(1), re.MULTILINE))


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
page_parsers = {}

for page in HTML_FILES:
    parser = HomeParser() if page == ROOT / "index.html" else LinkParser()
    parser.feed(page.read_text())
    page_parsers[page] = parser
    for tag, link in parser.links:
        path = urlsplit(link).path
        if not path:
            continue
        if path.startswith("/"):
            if page == ROOT / "index.html" and tag != "a":
                failures.append(f"index.html: use a relative asset path for file previews ({link})")
            target = ROOT / path.lstrip("/")
        else:
            target = (page.parent / path).resolve()
        if path.endswith("/"):
            target /= "index.html"
        if not target.exists():
            failures.append(f"{page.relative_to(ROOT)} -> {link}")

index_html = (ROOT / "index.html").read_text()
publication_parser = PublicationParser()
publication_parser.feed(index_html)
missing_author_links = sorted(
    publication_parser.authors - author_links() - AUTHORS_WITHOUT_LINKS_ALLOWED
)
failures.extend(
    f'publication author "{author}" is missing from author-links.js' for author in missing_author_links
)

publication_repos = set(GITHUB_REPO_RE.findall(index_html))
snapshot_repos = {
    repo for repo, _count in STAR_SNAPSHOT_RE.findall((ROOT / "github-stars-data.js").read_text())
}
failures.extend(
    f'GitHub repository "{repo}" is missing from github-stars-data.js'
    for repo in sorted(publication_repos - snapshot_repos)
)
failures.extend(
    f'github-stars-data.js contains unused repository "{repo}"'
    for repo in sorted(snapshot_repos - publication_repos)
)

failures.extend(f"index.html: {issue}" for issue in page_parsers[ROOT / "index.html"].check_tour())

required = [
    ROOT / "blog" / "post-template.html",
    ROOT / "blog" / "giscus-loader.js",
    ROOT / "blog" / "giscus-theme.css",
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

# Validate curated 4-cluster / 9-paper subset against index.html and check for external CDNs.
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
                if title in titles or publication_parser.venues.get(title) != paper["venue"]:
                    failures.append(f'duplicate or mismatched publication venue for "{title}"')
                titles.add(title)
                if title not in publication_parser.publications:
                    failures.append(f'featured paper "{title}" not found in index.html')
                else:
                    index_links = publication_parser.publications[title]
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
    raise SystemExit("Offline checks failed:\n" + "\n".join(f"- {failure}" for failure in failures))
print(
    f"Checked {len(HTML_FILES)} HTML files, {len(publication_parser.authors)} publication authors, "
    "and 4-cluster / 9-paper 3D tour data; site checks passed."
)
