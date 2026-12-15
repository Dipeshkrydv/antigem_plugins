---
name: anime-grass
description: Paint and animate anime-style meadow grass in code (canvas, Remotion) - thousands of individual blades, wide leaves, seed stalks and small flowers, bent by a shared wind field with gust sheen and per-row parallax, plus the ground plane and a worn path. Use whenever a shot has a meadow, a lawn, a field, grass in the foreground, or wind moving grass; or when tuning grass density, colour, pace or parallax.
---

# Anime grass

Code-only (house rule: no AI images, no downloaded textures). Grass is drawn fresh every frame as vector blades, so it
bends with the wind and stays sharp at any resolution.

## Files
| File | What it does |
|---|---|
| `src/anime/hillside/grass.ts` | `makeBlades(opts)` builds a band of blades once; `drawBlades(g, blades, t, p, pan)` draws them each frame. 1920 x 1080. |
| `src/anime/hillside/wind.ts` | The wind field every blade reads (`wind(x, t)`). |
| `src/anime/hillside/paintHillside.ts` | `groundCanvas()` (slope, light swells, sun pool, the path), `parY`, `pathX`, `pathHW`, `onPath`. Shows the band layout. |
| `src/anime/forest/paintForest.ts` | The older 1280 x 720 version (`makeBlades`, `drawBlades`, `ground`), same idea. |

## How it works
- **A blade** = quadratic curve from its root, a gradient from a dark base to a lit tip. Kinds: 0 thin blade (74%),
  1 wide filled leaf (16%), 2 seed stalk with a pale head (6.5%), 3 flower, five petals and an orange eye (3.5%).
- **Bands by depth**: split the ground into bands (back, mid, front, out-of-focus foreground) with size growing toward
  the camera. Hillside: back 5-14 px, mid 14-30, front 30-74, foreground 120-230 (blurred 4 px, `plain` colours).
- **Parallax per row**: each blade gets `par = parY(y)`, so the ground moves like a plane when the camera trucks.
  Draw the ground canvas the same way: in 12 px rows, each shifted by its own `parY`.
- **Haze**: far bands mix their colours toward the sky colour (`hz` 0.2 at the back, 0 in front).
- **Path**: `skip(x, y, r)` leaves blades off the path, with a ragged edge (`0.78 + 0.42 * r` of the half-width).

## Wind and pace
- Bend angle = rest lean + `wind * 0.8` + a whip `sin(t * 5.6 + phase + x * 0.03)`, scaled by each blade's `flex`.
- A gust flattens the blades and lifts a **warm pale sheen** on the tips (`[246,234,172]`, up to 50%).
- The grass sets the pace of the whole scene: trees and shrubs move at its speed or slower, never faster.

## Draw order (so trunks sit IN the grass)
Back grass, then the trees standing in that band, then the next band in front of their bases. Split a band at the
foreground trees' base line (`frontA` before them, `frontB` after) so blades cover the trunk feet.

## Tufts and ripples
- **Tufts** (`clumps: n`): blades gathered round n seeded centres. Use 2-3 bands of tufts climbing a slope, smaller
  toward the crest, so a far hillside is never a flat green gradient.
- **Gust ripple bands** (`ripple(x, y, t, HOR)` in `wind.ts`): bright bands of blades bent flat with a darker trough
  behind, slanted with the slope, wider toward the camera, sweeping L->R during the gust wave. They bend the blades
  (added to the wind) and are painted as soft-light streaks per ground row.
- Tiny far blades (< 9 px) skip the gradient and use one flat colour: same look, much cheaper.

## Cost
About 16,000 blades a frame on the hillside; most far ones are flat-colour. Gradient blades: about 9,000 blades a frame at 1920 x 1080 (each one makes a gradient). More than ~12,000 slows renders noticeably.

## Lessons
- Moving details low in the frame (a rag, a flower) get buried in tall foreground grass: keep them above it.
- A bit of straw colour in the tips (late summer) keeps a big meadow from reading as flat lime green.
