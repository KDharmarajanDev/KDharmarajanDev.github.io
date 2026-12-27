# Homepage performance audit

Measured locally on December 27, 2026 against `8ffc875`, the latest default-branch commit at the time.
The measurements apply to the optimized baseline layout. Other layouts may bring different images
near the viewport and therefore vary in initial bytes.

## Results

Median response body sizes over three cold visits in headless Chrome 159, in decimal MB.

| Visit | Original | Optimized | Reduction |
| --- | ---: | ---: | ---: |
| Desktop, first view | 12.096 MB | 0.207 MB | 98.3% |
| Mobile, first view | 6.902 MB | 0.144 MB | 97.9% |
| Desktop, scrolled to end | 54.052 MB | 0.771 MB | 98.6% |
| Mobile, scrolled to end | 48.858 MB | 0.771 MB | 98.4% |

The previous page was already static. Four autoplaying videos fetched data immediately,
including for projects far below the fold. Scrolling loaded five animated GIFs totaling
31.9 MB. The original 1.31 MB portrait was 1847 × 1880 pixels. JavaScript walked the DOM
to link authors, decorate resources and show star counts.

## Changes

- The portrait now uses responsive 360 px and 720 px WebP files. AVIF posters and WebP stills
  replace large images and GIFs on the page. The original media and PDF URLs remain intact.
- CHORD and Dream2Flow are inline MP4s with posters and `preload="none"`. They play on request.
  The other motion demos open via links. The numbers above exclude deliberate playback, PDF opens
  and other link visits. No video or GIF was requested on the optimized test scrolls.
- The static authoring helper writes ordinary links and cached star counts into the HTML. A native
  disclosure shows earlier news without JavaScript. One small deferred script handles the theme
  control and enhanced play buttons. A short inline check restores dark mode before first paint.
- The stylesheet no longer carries duplicate themes, large blur filters, long archive transitions
  or repeated icon masks. Giscus is requested only when a reader selects comments on a post.

## How to compare

Serve each commit at its own root on loopback, with correct media MIME types, byte-range support
and no compression. Disable caching. Use fresh browser contexts at 1440 × 900 (1×) and 390 × 844
(3× mobile emulation). Sum Chrome DevTools Protocol `Network.dataReceived.dataLength` per document,
excluding data URLs. Sample 2.5 seconds after the load event. Scroll in 600 px increments every
70 ms to the end and sample again after 1 second. These are local payload measurements. Video
buffering varies between runs. Actual network transfer and load times depend on hosting, compression,
connection, browser and device. Neither a production deployment nor a field speed test was performed.

The comparison checked all 15 publication entries, the bio, six dated updates, 141 distinct
external or PDF links, author order and superscripts against the original rendered page. Both
themes passed automated axe checks on the baseline homepage. The news archive worked with
JavaScript disabled. Browser layout checks covered 320–1720 px. The local checks do not establish
that external sites are up, and the Giscus network call was stubbed during testing.
