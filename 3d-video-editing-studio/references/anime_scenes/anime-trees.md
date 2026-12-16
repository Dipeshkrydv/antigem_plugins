---
name: anime-trees
description: Paint anime-style trees, shrubs and windy meadow scenes in code (canvas, Remotion), with 15 species (oak, linden, poplar, spreading, birch, pine, fir, autumn, faded, gold, leaning, blue-green, red maple, two shrubs) and hierarchical wind (rigid trunk lean, pivoting leaf clusters, flutter, flipping leaves, gusts). Use whenever a shot needs trees, a forest edge, bushes, a meadow, or wind moving foliage, fences, poles or grass; when adding a new tree species; or when tuning tree colour, shape or wind motion.
---

# Anime trees

Code-only (house rule: no AI images or video, no downloaded textures). Every tree is grown by one engine from numbers,
so a new species costs one line. The study tree **tree_1** (`STUDY`) is the quality bar: every species has to hold up
next to it on the study sheet before it goes into a scene.

## Files (all in `src/anime/`)
| File | What it does |
|---|---|
| `tree/paintTree2.ts` | The engine. `buildTree(seed, species)` paints a flat tree; `buildTreePieces(seed, species)` paints the same tree as wind pieces. `Species` type, `STUDY`, colour ramps (`RAMPS`), bark palettes (`BARKS`). |
| `tree/species.ts` | `SPECIES` registry: one entry per species. |
| `tree/TreeSpecies.tsx` | Study sheet, 8 species per page. Comps `AnimeTreeSpecies-0`, `AnimeTreeSpecies-1`. |
| `forest/paintForest.ts` | The scene: sky, clouds, far groves (static), mid / near / hero tree layers and shrub hedges (animated), grass blades, wind field, light, grade. `MIX` = species weights. |
| `forest/meadowSet.ts` | Set dressing: hills, path, fence (rocking posts, swinging broken rail, rag), utility poles (rocking, galloping wires), tree and cloud shadows. |
| `forest/Forest.tsx` | Remotion component. Comps `AnimeForest-still`, `AnimeForest-move` (8 s), `AnimeForest-move12` (wind on 12 fps), `AnimeForestDeep-*`. |
| `hillside/wind.ts` | 1920 x 1080 wind: gust wave L->R (`gustTime = t - x/W * 0.8`), the 24 s arc, **species classes** (`WCLASS`, `WRESP`). |
| `hillside/trees.ts` | `plant(id, seed, x, base, scale, par, look)` and `drawTree`: **bending branches** and **leaf-cloth ripple**. Use this for new scenes. |
| `hillside/paintHillside.ts`, `Hillside.tsx` | Windy Hillside Overlook, all 15 species, 4 layers. Comps `Hillside-move` (24 s), `Hillside-still` (prop `at`). |

Related skills: **anime-grass**, **anime-bushes**, **anime-clouds**, **anime-poles**.

## How a tree is made (tree units: canvas 720 x 1280, trunk base at 337, 1066)
1. **Crown envelope** `envD`: a dome (`taper` narrows the top) or a `cone`, lobed outline (`rag`). Variant seeds (> 0)
   stretch the width and height a little and move the limbs, so `[species, seed]` gives many different trees.
2. **Skeleton**: the trunk up to `fork`, a leader plus up to 3 side limbs (`limbs`, `leader`), then space colonization
   fills the crown with kinked branches. Shrubs use `stems` from the ground instead of a trunk. Conifers use `tiers`:
   attraction points only in drooping, ragged bands, and each tier is lit on top and dark beneath.
3. **Leaves** hang on the thin twigs (needles if `needle`), each lit from its 3D place in the crown (sun upper left).
   Colour comes from a 9-stop ramp (`leaf`). `accent: [ramp, share]` paints soft patches in a second ramp (turning or
   flowering clumps), picked by smooth noise.
4. **Painter's order**: far leaves, dark body, branches and leaves sorted by depth, lit patches with mottling, sky
   specks punched out, low limbs in front, trunk blend, fore bunches.
5. **Bark** (`bark`): `grey` (the study tree's lavender-grey and navy), `brown`, `birch` (white with dark lenticels),
   `dark` (red-brown, for conifers). Trunks stretch to the species' height and girth (`tw`), and bend with `lean`/`curve`.

## The species (15)
| id | look | use it for |
|---|---|---|
| `oak` | the study tree: round dome, summer green | hero trees |
| `linden` | tall oval, fresh yellow-green, brown bark | near / mid |
| `poplar` | narrow column, dark green | breaking up a tree line vertically |
| `spread` | wide, low umbrella crown, thick trunk | open fields, a lone tree |
| `birch` | slender white trunk, small light leaves, a few yellow patches | near, in front of dark trees |
| `pine` | conifer, ragged drooping tiers of needles | silhouettes, mixed woods |
| `fir` | soft dark cone | mid layer, depth |
| `autumn` | orange-brown with olive patches | colour accents (sparingly) |
| `faded` | dusty brown-olive, thinner crown | the "brown faded" trees |
| `gold` | green with yellow flowering patches | warm accents |
| `lean` | curved, leaning trunk, crown pushed to one side | character, edges of frame |
| `teal` | dense blue-green round crown | cool accents, the far side |
| `rust` | small red-orange maple | single accent |
| `hero` | ancient tree: thick flared trunk (`girth`), wide crown set left of the trunk | the one big tree of a shot: brown bark, girth 2.7, crown low and wide; `hillside/hero.ts` adds surface roots |
| `shrub`, `shrubDry` | stems from the ground, low clump | hedges, bushes by paths and fences |

**Colour balance that works:** about 70% greens (oak, linden, poplar, spread, birch, pine, fir, teal, gold, lean), 20%
faded / dry, 10% autumn / rust. Too many autumn trees and the meadow reads as autumn. `tintFor` stops hue tints from
turning autumn trees green.

## Adding a species
- **Thick trunk = `girth`, not `tw`.** `tw` also thickens every branch, and leaves only grow on thin twigs, so a
  high `tw` gives a bare skeleton. `girth` widens only the trunk, flared into the roots.
1. Add one line to `SPECIES` in `tree/species.ts`. Start from the closest existing entry and change a few numbers.
   Keep the crown inside x 10..710 and above y 60 (`cy - ryT > 60`, `cx ± rx*1.05` inside the canvas).
2. A new colour: add a 9-stop ramp to `RAMPS` (dark navy/teal shadows to the lit leaf colour; keep the darks cool,
   that is what makes them anime). A new bark: add a `bark(...)` entry to `BARKS`.
3. Render the sheet (`AnimeTreeSpecies-0/1`, add a page if needed) and compare against `oak` (tree_1). Check: the
   silhouette is lacy (no blobs, no hard ellipse), limbs show through the lower crown, lit patches cluster on the sun
   side, the darks are cool, there are no floating leaves.
4. Add it to `MIX` in `paintForest.ts` with a weight (or plant it by name with `picks`).

## Wind (one field drives everything)
- `wind(x, t)`: calm 0.22 up to ~1.6 in a gust; gusts rise fast, fade slowly and travel left to right (`GUSTS`).
  `windSlow` is the same through a trunk's inertia; `windInt` carries flying leaves.
- **Trees, three tiers:** (1) trunk and limbs lean rigidly from the base (wood pieces, `drawBentPiece`); (2) each leaf
  cluster rotates about its branch joint with its own frequency and phase; (3) flutter on the rim plus single leaves
  flipping pale (colour `fc` per species). No rubber warping: clusters stay rigid.
- **Shrubs have no branches: never split them into pieces.** They are drawn whole and swayed like heavy cloth
  (`drawCloth`): thin strips shift downwind, more toward the top, with one slow wave running up the clump. Subtle:
  about 3.5% of the shrub's width at a gust peak.
- **Pace:** tree motion follows the grass's pace, never faster. Cluster sway 1.1-1.9 rad/s, flutter noise under
  ~4.5 rad/s, jitter ~2.5 rad/s, leaf flips 3-6 rad/s. Jittery, fast shaking reads as fake.
- **Gust lean:** trunks follow `windSlow` (lag 0.5, so the bend peaks with the grass) with `amp * 2.6`, top-weighted
  (`f^2`): the big front trees and the tops of conifers visibly bend at the gust peak.
- **Contact shadows** under every trunk and shrub (`contactShadow`). Tall conifers in the mid groves are scaled
  0.74 so they don't reach the clouds.
- **Fence**: loose posts rock, the broken rail swings from its nail (a pendulum pushed downwind), one rail rattles in
  strong gusts, a faded red rag on post 2 streams out in gusts and droops when calm.
- **Poles**: rock very slightly; each wire span is a cubic whose control points move on their own phases, so a wave
  runs along it; the spans toward the camera swing most.
- **Grass**: blades bend in the same field, parallax per screen row (`parY`).

### Wind v2 (hillside/trees.ts): species-aware, bending branches
- **Classes** (`WCLASS`): *whippy* poplar, birch, lean (bend high and wide, fast, amp 1.45); *heavy* oak, spread, rust,
  autumn, linden, gold (rigid low trunk `f^2.6`, slow rise, late recovery: lag 0.55 / 1.3 s); *conifer* pine, fir,
  teal, faded (only the upper third bends); *shrub* (cloth, never split).
- **Branches bend:** wood is drawn as a grid of cells (`rows x cols`, empty cells skipped), each moved by one smooth
  displacement field: trunk lean + side limbs that bob up and down and trail downwind, more toward their tips
  (`|r|^1.6`, r = distance from the trunk axis / crown radius). Leaf clusters hang on the same field at their pivot,
  so they stay attached to the moving limb.
- **Leaf cloth:** each cluster is drawn in thin strips: a slow wave runs through it (`sin(t * 2.3 - v * 0.06)`) and the
  end away from the pivot curls downwind in a gust. Small (about 1-2 px on a near tree): depth, not jelly.
- **Torn leaves** take the tree's own ramp colours
- **Hero class:** trunk 100% rigid (`amp 0`), crown clusters follow the *lagged* wind (`slow`): slow, heavy, late.
- **Thick trunks per tree:** `plant(..., detail, {girth: 1.9})` widens only the trunk, with a root flare (oak, spread,
  linden in a grove). Below ~1.5 it barely shows.
  Plant a tree that stands on the ground plane with `par = parY(base)`, or it slides over its ground when the camera trucks.
 (`leafColours(id)`), are released through the gust wave, ride
  `windInt`, flip and spin, with a short shutter streak.

## Light and finish (meadow)
- Mid trees: light wrap (sky colour into the edges, 0.6 px soften) so they sit in the same lens as the grass.
- Near and hero trees: crown cores pushed toward cool teal-indigo (`coreShade`), plus a thin golden-green rim on the
  sun-facing edge (`rimLight`: trees left of the sun lit on the right, trees right of it on the left). Keep the rim
  thin (1.6-2.4 px); wider reads as a beige halo.
- Sky: rich cerulean overhead to warm cyan at the horizon. Clouds: flat undersides, faint wisps (alpha <= 0.22).
- Post (`postPass`): bottom ~14% soft (depth of field), warm halation at 0.1 (stronger washes the picture out),
  sparse sun motes in the beams, 2-3% film grain shifted on 12s.
- Flying leaves near the lens get a short shutter streak (fading copies along their path).

## Render
```powershell
npx remotion still AnimeTreeSpecies-0 out/sheet0.png --log=error --timeout=400000
```
```powershell
npx remotion still AnimeForest-still out/meadow.png --log=error --timeout=600000
```
```powershell
npx remotion render AnimeForest-move out/meadow.mp4 --log=error --timeout=600000
```
A clip takes a few minutes: run it in the background. Look at the start, middle and end frames before showing it.

## Performance and memory
- Wood pieces are cropped to the tree's box; flat trees for the far layers are kept at half resolution and dropped
  after painting; full-resolution pieces are dropped after each layer. Keep a scene to roughly 20 distinct
  `[species, seed]` pairs per animated layer.
- Frames are pure functions of `(p, t)`: no `Math.random()`, seeded `rng` only.

## Lessons (learned the hard way)
- "Add some bend to the branches rather than keeping them stiff, and a little cloth movement in the leaves": done in
  wind v2 (grid-bent wood, strip-rippled clusters).
- "All the trees look the same": mix species, widths and colours; include a few brown faded trees; less green overall.
- Wind: leaves move a lot on a windy day, branches barely; it must look natural (rigid clusters, not a jelly wave).
- Smooth motion was preferred over the 12 fps anime stepping.
- Accent colours per twig system read as vertical streaks: use soft noise patches instead.
- A hedge of shrubs in the mid distance turns into a dark wall if the shrubs are too big: keep them at 0.3-0.7 scale.
- Fence or pole details in the very front get buried in the tall grass: put moving details (the rag) on a post that
  stands above the grass.
- Bushes split apart when built as wind pieces: shrubs move as one cloth-like mass.
- Halation above ~0.15 and a 5 px rim made the meadow milky and gave trees a beige halo.
- Tree shadows: merged, elongated dappled pools toward the lower right (away from an upper-left sun), all of a layer
  painted into one buffer and multiplied once, so overlaps merge instead of stacking darker.
- The crooked `lean` tree clashes in a grove of straight trunks: keep it for lone edge trees.
- A far treeline that is too large reads as a wall in the middle distance: back row flat at scale ~0.2, front row
  ~0.3, both hazed blue-green.
- The rope swing, its thin overhanging limb and the clump hanging under it were rejected (2026-12-07): the hero is a
  massive ancient broadleaf instead: brown bark, girth ~2.7, crown low and wide (cy ~560), trunk about a third of
  the height, surface roots low, thick and dark (thin pale roots catch the light wrap and read as planks).
- **Mid-deep layer** (between the hero knoll and the ridge): trees on their own ground row (`par = parY(base)`, base
  ~712-730, i.e. parallax ~0.3-0.35), scale 0.6-0.75 of the L2/L3 trees (perspective: about 0.45-0.55 absolute;
  0.6-0.75 absolute made a wall of trees), haze 0.18, 2-3 trees per cluster, shrubs tucked at the bases, shadow
  pools at 0.4. Keep the path corridor and the cloud tower clear.
- **Pan reveal:** a truck of `PAN` px moves a layer `PAN * par`. To fill the end frame, place trees at
  `x = screen_x_at_end + PAN * par`; a big L1 tree planted past the right edge (x ~1.33 W at par 1.2) slides in to
  frame the end shot.
