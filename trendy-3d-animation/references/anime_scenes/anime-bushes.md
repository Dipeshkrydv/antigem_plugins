---
name: anime-bushes
description: Paint anime-style bushes, shrubs and hedges in code and sway them in the wind like heavy cloth (never split into pieces). Use whenever a shot has bushes, shrubs, a hedge row, scrub along a path or fence, or when a bush looks like it is breaking apart in the wind.
---

# Anime bushes

Bushes are grown by the same engine as the trees (see the **anime-trees** skill): species `shrub` (round, green, olive
patches) and `shrubDry` (smaller, olive, faded patches), with stems from the ground instead of a trunk.

## Files
| File | What it does |
|---|---|
| `src/anime/tree/species.ts` | `shrub`, `shrubDry` entries (`stems`, low `cy`, small `ryT`/`ryB`, `bunches: 0`). |
| `src/anime/hillside/trees.ts` | `plant('shrub', seed, x, base, scale, par, look)` makes a flat shrub; `drawCloth` sways it. |
| `src/anime/forest/paintForest.ts` | Older 1280 x 720 version (`drawCloth`, hedge layers `midB`, `nearB`). |

## The one rule
**Bushes have no branches: never split them into wind pieces.** Built from pieces, they tear apart at every gust
(user-visible bug). A shrub is painted whole once (`buildTree`) and drawn every frame as **heavy cloth**:
- thin horizontal strips (3 px) shift downwind, more toward the top (`f^1.4`), the base stays planted;
- one slow wave runs up through the clump (`sin(t * 1.9 - f * 2.6)`), plus a smaller second one;
- the top lifts a touch as the wave passes;
- subtle: about 3.5% of the shrub's width at a gust peak. Same pace as the grass, never faster.

## Placing them
- A contact shadow under every shrub (`contactShadow`, radius ~0.95 of the crown).
- Hedges in the middle distance: scale 0.3-0.7 and leave gaps. Bigger, and the row turns into a dark wall.
- Scrub along a path (`shrubDry`) breaks the path's edge and leads the eye.
- Foreground shrubs at the feet of the big trees anchor them and hide the trunk base.

## Lessons
- The early versions split apart at 4.5-5.5 s and 7.5 s in a gust: fixed by drawing whole with cloth sway.
- Stems can show through a thin lower crown: raise `ryB` or move the leaf cut-off down.
