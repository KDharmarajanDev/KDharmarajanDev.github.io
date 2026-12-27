# Bare-Bones Personal Website Migration Plan

## Status

Complete.

The personal website now lives at the repository root as a static HTML and CSS
site. The React/Create React App workspace has been removed, and the live
content is served directly from:

- [`index.html`](./index.html)
- [`styles.css`](./styles.css)
- [`assets/`](./assets)

## Result

- No runtime React, Redux, MUI, Emotion, Pixi, or CRA dependency remains in
  the site.
- Content is rendered with semantic HTML.
- CSS handles layout and themes. A small script saves the preferred theme.
- Resume, CV, profile image, and publication thumbnails are served as static
  files.

The [performance audit](AUDIT.md) covers subsequent media and authoring improvements.
