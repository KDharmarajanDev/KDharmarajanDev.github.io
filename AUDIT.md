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
| Desktop, first view | 12.096 MB | 0.209 MB | 98.3% |
| Mobile, first view | 6.902 MB | 0.160 MB | 97.7% |
| Desktop, scrolled to end | 54.052 MB | 8.402 MB | 84.5% |
| Mobile, scrolled to end | 48.858 MB | 8.438 MB | 82.7% |

The restored layout keeps the original biography, timeline and publication rows. The first
video was below the fold at both test sizes. The initial view fetched no video data.
After scrolling, the nine full-length, silent MP4s accounted for 7.60 MB.

## What changed

- Responsive 360 px and 720 px WebP portraits replace the large JPEG on the homepage.
  Small AVIF and WebP images provide posters and still figures. Original media, résumé
  and CV files keep their existing addresses.
- Four previews use 640 px wide H.264 video at the original frame rates. The five GIFs
  play as 600 px wide H.264 loops at their original resolutions and frame timings.
  All nine have the MP4 index at the start for fast playback.
- Playback begins when a third of a clip is visible and pauses offscreen or in a hidden
  tab. A manual pause persists across scrolling. Reduced motion and browser autoplay
  restrictions allow manual playback.
- Author links and star counts are in the initial HTML. One deferred script handles the
  interactive controls. A small inline check restores the saved theme before first paint.
  News, citations and resource links work without JavaScript. Blog comments load on request.

The previews preserve each clip’s full running time. The original files remain at their
existing URLs. Browsers without video support display a fallback link in the video’s place.

## Animated demos

The five converted GIFs total 1.72 MB, a 94.6% reduction from 31.87 MB. Frame-by-frame
inspection with ffprobe found identical timestamps across all 543 frames. Both desktop
and mobile playback tests sampled the decoded images to verify motion, checked that
the clips looped, and confirmed that no original GIF was fetched during playback.

| Demo | Frames | Seconds | Original GIF, KB | MP4, KB |
| --- | ---: | ---: | ---: | ---: |
| BOMP | 198 | 6.00 | 12,930 | 453 |
| Mirage | 195 | 16.25 | 6,394 | 835 |
| STITCH | 60 | 5.00 | 5,430 | 194 |
| ORBIT-Surgical | 40 | 4.00 | 872 | 38 |
| Fleet-DAgger | 50 | 5.08 | 6,244 | 203 |

At 320 px wide, the four original video previews averaged 96.7–97.6 VMAF per clip and
the five GIF conversions averaged 97.4–97.9 against time-aligned, resized source frames.
At the full 600 px width, the GIF conversions scored 96.2–96.9. These measurements
compare decoded frames and cannot account for every display or viewing condition.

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
screenshots differed by at most four pixels per image, each by at most 6 of 255 per channel.

The original and restored pages produced the same automated accessibility warnings.
Some inline links rely on color, and the light theme’s “Earlier updates” label has low
contrast on desktop. The original styling is preserved in both cases.
