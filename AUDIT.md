# Original styling and optimized media

The site at `8ffc875` already served static HTML. Its main cost was media. Four MP4s
could download before they were visible, five animated GIFs added 31.9 MB on scroll, and
the 1847 × 1880 portrait weighed 1.31 MB. Five homepage scripts handled appearance, author
links, GitHub star counts and news.

## Cold visits with autoplay

Median uncompressed response bodies over three local visits in Chrome 159. The comparisons
use decimal MB. The original was measured on December 27 and this branch on December 29, 2026.

| Visit | Original | This branch | Fewer bytes |
| --- | ---: | ---: | ---: |
| Desktop, first view | 12.096 MB | 0.208 MB | 98.3% |
| Mobile, first view | 6.902 MB | 0.160 MB | 97.7% |
| Desktop, scrolled to end | 54.052 MB | 6.680 MB | 87.6% |
| Mobile, scrolled to end | 48.858 MB | 6.715 MB | 86.3% |

The restored layout keeps the original biography, timeline and publication rows. The first
video was below the fold at both test sizes. The full scroll includes all four full-length silent previews, which
together use 5.88 MB.

## What changed

- Responsive 360 px and 720 px WebP portraits replace the large JPEG on the homepage.
  AVIF posters and WebP stills replace large images and animated GIFs. Original media,
  résumé and CV files keep their existing addresses.
- The four MP4 previews keep the original frame rates. They have no audio track and use
  640 px wide H.264 video with the MP4 index at the start. Playback begins when a third of
  a clip is visible and pauses offscreen or in a hidden tab. A manual pause persists across
  scrolling. Reduced motion and browser autoplay restrictions allow manual playback.
- Author links and star counts are in the initial HTML. One deferred script handles the
  interactive controls. A small inline check restores the saved theme before first paint.
  News, citations and resource links work without JavaScript. Blog comments load on request.

The previews preserve each clip’s full running time. Hover, pause or focus a video to reveal
the **Video** link to its full-size source. The five still demo thumbnails open the original GIFs.
As a compression check, the four previews averaged 96.7–97.6 VMAF per clip at 320 px wide
against matching, resized source frames. This comparison covers only frames in each preview.
It does not measure the reading experience or account for different displays.

## Measurement and verification

Serve each revision separately on loopback with byte ranges and no compression. Use an empty
cache, a fresh context and normal motion settings. Desktop was 1440 × 900 at 1× and mobile
was 390 × 844 at 3×. Sum Chrome DevTools Protocol `Network.dataReceived.dataLength`, excluding
data URLs. Sample 2.5 seconds after load. Scroll 600 px every 70 ms to the end and sample
again after one second. No destination links were opened during measurement. Real transfer
sizes and timing depend on caching, compression, buffering, connection and device.

The local comparison matched 15 papers, six updates, both biography paragraphs, author
order and superscripts, and 141 distinct external or PDF links against the earlier site.
Responsive checks covered widths from 320 to 1720 px. Tests also exercised playback,
reduced motion, the news archive without JavaScript and the blog. External destinations
were not audited and Giscus was stubbed.

## Visual comparison

The previous live site (`c9334d3`) and the later source (`8ffc875`) used the same stylesheet.
The comparison used the later source so both pages included the I3L award and SRRA link.
At 390, 820 and 1440 px in light and dark mode, all 213 measured elements matched in
geometry, type and color. With the portrait and publication media masked, the full-page
screenshots differed by at most two pixels per image, each by at most 2 of 255 per channel.

The original and restored pages produced the same automated accessibility warnings.
Some inline links rely on color, and the light theme’s “Earlier updates” label has low
contrast on desktop. The original styling is preserved in both cases.
