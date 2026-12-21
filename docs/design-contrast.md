# Design contrast check

Ratios use the WCAG 2.x relative-luminance formula. Text needs 4.5:1; parts of the interface (focus ring, bar edges) need 3:1.

| Pair | Foreground | Background | Ratio | Needed |
|---|---|---|---|---|
| Body text | `#14212B` | `#FFFFFF` | 16.4:1 | 4.5:1 |
| Body text on page | `#14212B` | `#EAF1F6` | 14.4:1 | 4.5:1 |
| Muted text | `#4A5C6A` | `#FFFFFF` | 6.9:1 | 4.5:1 |
| Muted text on page | `#4A5C6A` | `#EAF1F6` | 6.1:1 | 4.5:1 |
| Headings and links (ink) | `#0B3C5D` | `#FFFFFF` | 11.5:1 | 4.5:1 |
| Headings on page | `#0B3C5D` | `#EAF1F6` | 10.1:1 | 4.5:1 |
| Button / active nav / current band | `#FFFFFF` | `#0B3C5D` | 11.5:1 | 4.5:1 |
| Disclaimer text | `#14212B` | `#FFF1C9` | 14.6:1 | 4.5:1 |
| Error text | `#A4161A` | `#FFFFFF` | 7.8:1 | 4.5:1 |
| Focus ring vs card | `#0072B2` | `#FFFFFF` | 5.2:1 | 3:1 |
| Focus ring vs page | `#0072B2` | `#EAF1F6` | 4.5:1 | 3:1 |
| Evidence 'away' bar vs track | `#B36B00` | `#E3EBF1` | 3.5:1 | 3:1 |
| Bar outline vs track | `#7F95A6` | `#FFFFFF` | 3.1:1 | 3:1 |

Subtype colours (Okabe-Ito: Basal `#D55E00`, Her2 `#CC79A7`, LumA `#0072B2`, LumB `#56B4E9`, Normal `#009E73`) are never the only cue: every bar has a 1px outline, a label and a written value. Some of them (LumB) are below 3:1 against the bar track, which is why the value is always written out.
