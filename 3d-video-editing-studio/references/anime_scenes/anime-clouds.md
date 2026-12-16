---
name: anime-clouds
description: Paint anime-style cumulus clouds, skies and cloud shadows in code (canvas, Remotion) - painterly puffs with a warm sun side and cool lavender shade, flat undersides, wisps, haze for far clouds, plus the sky gradient, sun glow and soft cloud shadows sweeping over the land. Use whenever a shot shows sky, clouds, a sunny day, a passing cloud shadow, or when clouds look like cotton balls or blobs.
---

# Anime clouds and sky

Code-only. Every cloud is built from numbers, painted once, then drifted downwind each frame.

## Files
| File | What it does |
|---|---|
| `src/anime/hillside/clouds.ts` | `cumulus(g, cx, base, size, haze, seed, tall, sun)`, `cloudDeck(w, h, list, sun, seed)`, `cloudShadowTex(seed)`. |
| `src/anime/hillside/paintHillside.ts` | `skyCanvas()` (gradient, sun glow, disc), the cloud list, the cloud-shadow pass in `compositeHill`. |
| `src/anime/forest/paintForest.ts` | Older 1280 x 720 version (`sky`, `cumulus`, `clouds`). |

## A cumulus, step by step
1. **Puffs:** ~22 low puffs along a flat base, ~13 bigger ones above, a few tall ones for towering clouds, then ~70
   small bumps round the upper outline (the cauliflower edge). Keep the puffs overlapping (`u` within +-0.6): puffs
   far out read as separate balls.
2. **One silhouette**, the underside cut flat.
3. **One volume gradient** across the whole mass toward the sun: warm cream `#fff6e2` > white > cool lavender
   `#adb4d2`.
4. **Lobes:** a soft cool shadow under each big dome (alpha ~0.18; stronger makes the domes look like stacked balls)
   and a soft warm rim on its sun side. No outlines.
5. A flat, cool **base**, brush-dab texture (warm in light, cool in shade), thin **wisps** trailing off the base
   (alpha <= 0.22), feathered bottom edge.
6. **Far clouds:** small, wide (`tall < 0.9`), hazed toward the sky colour (0.4), sitting low near the horizon.

## Sky
- Rich cerulean overhead (`#1b5fbe`) to warm cyan, then pale green-cream at the horizon.
- Sun: three screen-blended glows plus a cream disc. Keep clouds off the sun disc.

## Motion
- Clouds drift downwind ~9 px/s plus a little parallax (0.05). Slow; they are far away.
- **Cloud shadow:** a feathered diagonal band, see Lessons.

## Lessons
- **Towering horizon cumulus** (preferred to many small clouds): one tower (size ~2.4, tall 1.35) rising from
  behind the ridge, with two lower shoulders; base hidden by the hills. Warm gradient on the tops, feathery streaks
  combed off them, edges softened with one `destination-in` of a ~2 px-per-size blurred copy (more turns it into a
  fuzzy ball). Put it behind the open centre of the frame.
- **Cloud shadow as a band:** a long feathered diagonal band (three overlapping lobes, cool blue) gliding L->R in
  ~4.5 s; multiplied on the meadow below the horizon and on each tree layer's own pixels above it, never the sky.
  A whole-frame darkening reads as a brightness dip.
- Small isolated clouds read as floating blobs or stickers.
- Too-strong lobe shadows and puffs that stick out made "bear-ear" and ball-shaped clouds; overlap the puffs, keep
  lobe shadow ~0.18.
- Halation above ~0.15 and a big sun glow wash the whole picture out (milky); keep the glow radius modest.
- A tall tree or pine touching a cloud's base looks wrong: keep clouds high or the far trees small.
