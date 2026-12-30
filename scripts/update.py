#!/usr/bin/env python3
"""Refresh the two data-driven sections of index.html. No packages or network needed."""

import argparse
import json
import re
import sys
from datetime import date
from html import escape
from pathlib import Path
from textwrap import indent

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
CONTENT = ROOT / "content"
RECENT = 3
OWNER = "Karthik Dharmarajan"


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def read(name):
    path = CONTENT / f"{name}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    except ValueError as exc:
        raise ValueError(f"{path.name}: {exc}") from exc


def anchor(url, text, css=""):
    if not re.fullmatch(r"(?:https?://[^/]|/(?!/))\S*", url):
        raise ValueError(f"expected a full URL or site path, got {url!r}")
    attrs = f' class="{css}"' if css else ""
    return f'<a{attrs} href="{escape(url)}" target="_blank" rel="noreferrer">{text}</a>'


def prose(text):
    """The only markup allowed in news and notes is [label](URL)."""
    parts = []
    offset = 0
    for match in re.finditer(r"\[([^]]+)\]\((\S+?)\)", text):
        parts.append(escape(text[offset:match.start()]))
        parts.append(anchor(match[2], escape(match[1])))
        offset = match.end()
    parts.append(escape(text[offset:]))
    return "".join(parts)


def news_list(items, archive=False):
    classes = "news-list news-timeline" + (" news-timeline--archive" if archive else "")
    lines = [f'<ol class="{classes}">']
    for item in items:
        month = date.fromisoformat(item["date"] + "-01")
        label = month.strftime("%b %Y")
        lines.append(f'  <li><time class="news-date" datetime="{item["date"]}">{label}</time>'
                     f'<span class="news-text">{prose(item["text"])}</span></li>')
    return "\n".join(lines + ["</ol>"])


def news(items):
    items = sorted(items, key=lambda item: item["date"], reverse=True)
    result = news_list(items[:RECENT])
    if len(items) > RECENT:
        archive = news_list(items[RECENT:], archive=True)
        result += f"""
<div class="news-archive-panel" id="earlier-updates">
  <div class="news-archive-inner">
{indent(archive, "    ")}
  </div>
</div>
<div class="timeline-reveal">
  <button class="timeline-toggle" type="button" aria-expanded="false" aria-controls="earlier-updates" disabled>
    <span>Earlier updates</span>
    <span class="timeline-toggle-icon" aria-hidden="true"></span>
  </button>
</div>"""
    return result


def author(text, profiles):
    text = text.strip()
    name = text.rstrip("*†").rstrip()
    if not name:
        raise ValueError("empty author name")
    mark = text[len(name):].strip()
    label = escape(name)
    if name not in profiles:
        print(f"Unlinked author: {name}. Add a URL or null to authors.json.", file=sys.stderr)
    if profiles.get(name):
        label = anchor(profiles[name], label, "author-link")
    if name == OWNER:
        label = f"<strong>{label}</strong>"
    return label + (f"<sup>{mark}</sup>" if mark else "")


def repository(url):
    match = re.fullmatch(r"https://github\.com/([^/?#]+/[^/?#]+)/?", url)
    return match[1] if match else None


def resource(label, url, stars):
    text = escape(label)
    kind = label.lower()
    css = "text-link"
    if kind in {"paper", "arxiv", "website", "code", "summary", "video"}:
        css += " resource-link--" + kind
    if kind == "summary":
        text = ('<svg class="resource-icon" viewBox="0 0 24 24" aria-hidden="true">'
                '<path d="M18.9 2h3.7l-8.1 9.2L24 22h-7.4l-5.8-7.6L4.2 22H.5l8.6-9.8L0 2h7.6l5.2 6.9zm-1.3 18.1h2L6.5 3.8H4.4z"/></svg>' + text)
    repo = repository(url)
    if repo:
        css += " code-link"
    count = stars["repos"].get(repo)
    if count is not None:
        if type(count) is not int or count < 0:
            raise ValueError(f"invalid star count for {url}")
        updated = date.fromisoformat(stars["updatedAt"][:10])
        text += (f' <span class="github-stars" title="Updated {updated}" role="img" '
                 f'aria-label="{count:,} GitHub stars, updated {updated}">{count:,}</span>')
    return anchor(url, text, css)


def media(paper, original):
    if "image" not in paper:
        if "video" in paper:
            raise ValueError("video requires a poster image")
        return ""
    src = "/assets/" + escape(paper["image"])
    alt = escape(paper["alt"])
    if "video" in paper:
        video = "/assets/" + escape(paper["video"])
        # Browsers that support video show only the preview and its playback control.
        fallback = anchor(original, "Open original demo") if original else ""
        tag = (f'<video class="publication-video" src="{video}" poster="{src}" aria-label="{alt}" '
               'preload="none" loading="lazy" controls muted playsinline loop data-autoplay>'
               f'{fallback}</video>')
    else:
        tag = f'<img src="{src}" alt="{alt}" loading="lazy" decoding="async" />'
        if original:
            tag = anchor(original, tag, "original-demo")
    return f'<div class="publication-media">{tag}</div>'


def publication(paper, profiles, stars):
    title = escape(paper["title"])
    authors = ", ".join(author(name, profiles) for name in paper["authors"].split(","))
    links = paper["links"].copy()
    # Reserve the original local file for fallback. Keep external videos in the resource row.
    original = None
    if "image" in paper:
        for key in ("Demo", "Video"):
            if links.get(key, "").startswith("/assets/"):
                original = links.pop(key)
                break
    primary = links.get("Paper") or links.get("Website")
    heading = anchor(primary, title) if primary else title
    copy = [
        f'<h3>{heading}</h3>',
        f'<p class="publication-authors">{authors}</p>',
        f'<p class="publication-venue">{escape(paper["venue"])}</p>',
    ]
    if paper.get("note"):
        copy.append(f'<p class="publication-note">{prose(paper["note"])}</p>')
    if paper.get("coverage"):
        press = ", ".join(anchor(url, escape(name)) for name, url in paper["coverage"].items())
        copy.append(f'<p class="publication-coverage">Coverage: {press}</p>')
    if links:
        copy.append(f'<div class="link-row link-row--compact" role="group" aria-label="{title} links">')
        copy.extend("  " + resource(label, url, stars) for label, url in links.items())
        copy.append("</div>")
    return "\n".join([
        f'<article class="publication" id="{paper["id"]}">',
        indent(media(paper, original), "  "),
        '  <div class="publication-copy">',
        indent("\n".join(copy), "    "),
        "  </div>",
        "</article>",
    ])


def publications(papers, profiles, stars):
    articles = []
    seen = set()
    for paper in papers:
        slug = paper["id"]
        if not re.fullmatch("[a-z0-9-]+", slug) or slug in seen:
            raise ValueError(f"expected a unique lowercase ID, got {slug!r}")
        seen.add(slug)
        try:
            unknown = paper.keys() - {"id", "title", "authors", "venue", "image", "alt",
                                      "video", "note", "coverage", "links"}
            if unknown:
                raise ValueError(f"unknown fields: {', '.join(sorted(unknown))}")
            articles.append(publication(paper, profiles, stars))
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError(f"check publications.json entry {slug!r}: {exc}") from exc
    return "\n\n".join(articles)


def render(page):
    sections = {
        "news": news(read("news")),
        "publications": publications(read("publications"), read("authors"), read("stars")),
    }
    for name, body in sections.items():
        start = f"<!-- BEGIN {name} -->"
        end = f"<!-- END {name} -->"
        if page.count(start) != 1 or page.count(end) != 1 or page.index(start) > page.index(end):
            raise ValueError(f"check the {name} markers in index.html")
        before, rest = page.split(start)
        after = rest.split(end)[1]
        spaces = before.split("\n")[-1]
        if spaces.strip():
            raise ValueError(f"put {start} on its own line")
        page = before + start + "\n" + indent(body, spaces) + "\n" + spaces + end + after
    return page


def update():
    current = INDEX.read_text(encoding="utf-8")
    result = render(current)
    if current != result:
        INDEX.write_text(result, encoding="utf-8")
        print("Updated index.html")
    else:
        print("index.html is current")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--news", help="Add an update. Use [label](URL) for links.")
    parser.add_argument("--month", help="YYYY-MM, defaults to the current month")
    args = parser.parse_args()
    if args.month and not args.news:
        parser.error("--month requires --news")
    if args.news is not None:
        entry = {"date": args.month or date.today().strftime("%Y-%m"), "text": args.news.strip()}
        items = read("news")
        if not entry["text"] or entry in items:
            parser.error("the update is empty or already exists")
        news_list([entry])  # Validate before changing files.
        items.insert(0, entry)
        (CONTENT / "news.json").write_text(
            json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    update()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
        raise SystemExit(f"Could not update index.html. Check content files: {exc}") from exc
