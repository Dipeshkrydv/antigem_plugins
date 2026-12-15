---
name: anime-scenes
description: Turn one sentence into an anime-style landscape scene drawn entirely in code (Remotion, canvas) - painterly trees from 15 species, thousands of grass blades, cloth-like bushes, cumulus clouds, poles and fences, all moving in one layered wind. Use when someone asks for an anime scene, a windy hillside, a meadow, a forest edge, trees or grass in the wind, a sky with clouds, or wants to change the look of such a scene (season, time of day, wind strength).
---

# Anime scenes (Code Frames)

Everything here is drawn by code: no AI images or video, no stock footage, no downloaded textures. One engine grows
every tree from numbers, paints it once, then moves it every frame with a wind that works in layers. Read this file
first, then the sub-skill for whatever the scene has:

| Sub-skill | Read it when the scene has |
|---|---|
| `anime-trees/SKILL.md` | trees, a forest edge, a new species, the wind on foliage (the core: read it for every scene) |
| `anime-grass/SKILL.md` | a meadow, a lawn, grass in the foreground, a path |
| `anime-bushes/SKILL.md` | bushes, shrubs, a hedge, scrub along a fence |
| `anime-clouds/SKILL.md` | sky, clouds, the sun, cloud shadows on the land |
| `anime-poles/SKILL.md` | utility poles and wires, a wooden fence |

## Defaults
Use these unless the person's sentence says otherwise. The person can change them (or ask Claude to): every scene
after that follows the new defaults.

- time of day: afternoon (warm sun from the upper left, long soft light)
- season: summer (leaf species: oak, linden, poplar, birch, spread, gold, teal, pine, fir; bushes: shrub)
- wind: a steady breeze with one strong gust about 7 s in
- size: 1920 x 1080, 30 fps

For **autumn**, plant the species `autumn`, `rust` and `faded` (with `shrubDry` for bushes) and pass `warm: 1` to a
`WindClip`; for **winter-bare** or **spring blossom** there is no species yet: add one (see `anime-trees`, "Adding a
species"), check it on a species sheet, then use it.

## Setup (once per project)
1. **A Remotion project.** If the folder has no `remotion` in `package.json`, ask before creating one:
   `npx create-video@latest --blank` (needs Node 18+). Tested with Remotion 4.0 and React 19.
2. **Copy the engine.** Copy this skill's `engine/anime/` folder to the project's `src/anime/`.
3. **Register the compositions.** Merge `engine/Root.example.tsx` into `src/Root.tsx` (in a blank project it can
   replace it; fix the import paths from `./anime/...` if Root lives elsewhere).
4. **Check it.** `npx remotion still Hillside-still out/hillside.png` must give a sunny hillside with trees,
   grass, clouds and a dirt path. If it fails, fix that before building anything new.

The engine needs only `react` and `remotion`. Nothing is downloaded at render time.

## One sentence -> one scene
1. **Read the sentence for the parts:** where (hillside, meadow, forest edge), what stands in it (one old oak, a row
   of poplars, a fence), the weather (breeze, storm), anything special (a path, poles, a pond). Fill the rest from
   the Defaults.
2. **Pick the species mix.** A believable tree line is about 70% one main species, 20% a second, 10% accents
   (a faded or gold tree, a leaning one). Never a row of identical trees: vary seed, scale and spacing.
3. **Build it in layers, far to near:** sky and clouds, far hills (hazy, bluer, smaller), the tree line, the middle
   ground, the hero tree or the subject, bushes, then the near grass on top. Each layer moves less the farther it is
   (parallax) and gets more haze.
4. **Plant, don't place.** Trees go in with `plant(id, seed, x, base, scale, par, look)` (see `anime-trees`), which
   grows and paints the tree once. Bushes are planted the same way and drawn as one piece of cloth (`anime-bushes`),
   never split. Grass never covers a bush: cut the front grass at the bush's base.
5. **Wind in layers, not one warp.** Trunks lean stiffly, branches pivot, leaf clusters ripple, a few leaves flip,
   grass waves follow the same wind field, clouds drift downwind. A single "jelly" warp of the whole picture is the
   tell of fake wind; the `WindScene-jelly` composition shows the difference.
6. **Still first, then video.** Render one frame (`npx remotion still <id> out/scene.png`), look at it, fix colour,
   spacing and framing, and only then render the moving version (`npx remotion render <id> out/scene.mp4`).
   Look at stills from the start, middle and end of the move before calling it done.

## Ready-made scenes (in `Root.example.tsx`)
- `Hillside-move` / `Hillside-still`: the full windy hillside overlook (1920 x 1080, 24 s, slow camera glide; the
  still takes `at` in seconds). Its parts live in `anime/hillside/` and are the best example to copy from.
- `AnimeForest-still` / `AnimeForest-move`: a smaller meadow with a fence and poles (1280 x 720).
- `AnimeTreeSpecies-0` / `-1`: sheets of every species side by side, for checking a new one.
- `WindScene-<key>`: single trees and small scenes in the wind: `oak`, `poplar`, `pine`, `trio`, `branch`, `jelly`
  (fake vs real wind), `layers` (the wind layers switched on one by one), `cloth` (a bush), `leafcloth`, `grass`,
  `autumn`. New small scenes are new entries in `WIND_CLIPS` in `anime/WindScene.tsx`.

## Rules
- Frames are pure functions of the frame number: no `Math.random()`, no clock. Use the seeds.
- Rendering is heavy (thousands of blades per frame): use `--concurrency=4` or lower on small machines, and
  `--scale=0.5` for quick drafts.
- No outlines on bushes or trees, no neon colours, no lens flares: soft painted light only.
- When the person changes the look ("make it autumn", "stronger wind"), change the scene; when they say "always" or
  "from now on", change the **Defaults** above so every later scene follows.
