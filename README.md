# Karthik Dharmarajan’s research site

The root is ready to serve as static files. No package installation or server-side rendering is needed.
Use Python 3.9+ for the optional editing commands. The homepage is readable with JavaScript disabled.

## Add an update

```sh
python3 scripts/update.py --news "Our [paper](https://example.org/paper) was accepted."
python3 scripts/check-site.py
```

The date defaults to this month. Append `--month 2026-11` to override it. To revise an item,
edit [news.json](content/news.json) and run `python3 scripts/update.py`. The first three entries
by date stay visible. Older items go into the expandable archive. Entries in the same month keep file order.

## Add a paper

Insert one object at the top of [publications.json](content/publications.json), followed by a comma
before the next item. Then run `python3 scripts/update.py` and `python3 scripts/check-site.py`.

```json
{
  "id": "short-name",
  "title": "Paper title",
  "authors": "Karthik Dharmarajan*, Another Author*",
  "venue": "Venue 2027",
  "links": {
    "Paper": "https://example.org/paper",
    "Website": "https://example.org/"
  }
}
```

- Keep the lowercase `id` stable so links like `/#dream2flow` keep working. Order papers as they should appear.
- The author list uses commas. Append `*` or `†` to a name for a superscript. Add profile URLs once in
  [authors.json](content/authors.json). Use `null` for someone without a profile. Missing names render as text.
- Add an optional `note` for an award, using the same `[label](URL)` syntax as news. Use a `coverage` object
  like `links` for press. Link labels and order are yours to choose.
- For an image, save a small still under `assets/thumbs/` and add both `"image": "thumbs/short-name.webp"`
  and `"alt": "What the figure shows"`. A 750–960 px wide image usually suffices. Keep the original demo
  accessible with a `Demo` link such as `/assets/short-name.mp4`. Only CHORD and Dream2Flow use inline video.
- GitHub links work immediately. To refresh the optional [star snapshot](content/stars.json) and homepage
  together, run `python3 scripts/update-github-stars.py`. It uses the public GitHub API, optionally with
  `GITHUB_TOKEN` or `GH_TOKEN`, and preserves existing counts if any request fails.

## Other changes

| Change | Where |
| --- | --- |
| Bio, profile links, page structure | [index.html](index.html) outside the two marked generated blocks |
| Portrait | Replace both sizes of `karthik` in [assets/thumbs/](assets/thumbs/) and update dimensions if necessary |
| CV and résumé | Replace the corresponding PDFs under [assets/](assets/) at their existing URLs |
| Appearance | [styles.css](styles.css) and [blog/blog.css](blog/blog.css) |
| Theme and inline video controls | [site.js](site.js) |
| Blog | [Blog guide](blog/README.md) and `python3 scripts/new-post.py "Post title"` |

## Preview and save

```sh
python3 scripts/check-site.py
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [the homepage](http://127.0.0.1:8000/) or [the blog](http://127.0.0.1:8000/blog/).
Use a server for the root-relative asset links. Commit changed data files **and** the updated
`index.html` together. There is no deployment build. The checker catches stale HTML, broken
local references, missing assets and video regressions. External destinations are not contacted.

See the [performance audit](AUDIT.md) for measurements and the [migration note](STATIC_SITE_MIGRATION_PLAN.md)
for the history of the static site.
