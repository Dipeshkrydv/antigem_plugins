---
name: anime-poles
description: Draw utility poles with galloping wires, and an old wooden fence with rocking posts, a swinging broken rail and a rag streaming in the wind, in code (canvas, Remotion), anime style. Use whenever a shot has telephone or power poles, overhead wires, a fence, posts, or small man-made details that should react to wind in a countryside scene.
---

# Poles, wires and fences

Code-only. Small man-made lines in a landscape give it scale and a lived-in feel; moving with the wind they also show
how strong the wind is. All of it lives in `src/anime/forest/meadowSet.ts` (1280 x 720 meadow), driven by the same
wind field as the trees and grass (pass `(x) => wind(x, t)`).

## Utility poles (`drawPoles(g, p, t, w)`)
- A row of 7 poles receding from the near left toward the middle distance: height, width and parallax all shrink with
  depth (`d = j / (N - 1)`), so they read as a perspective line.
- Each pole: dark grey wood, a lit strip on the sun side, a cross-arm with three pale insulators.
- **Wind:** poles rock very slightly (`0.006 * (G - 0.22)` rad plus a slow wobble). Tall wood flexes a little, it
  never sways like a tree.
- **Wires gallop:** each span between two poles is a cubic curve; its two control points sag and slide on their own
  phases, so a slow wave runs along the wire. The spans that run out of frame toward the camera are the longest and
  loosest and swing the most.
- Wire pace ~1.1-1.5 rad/s: same calm pace as the grass.

## Fence (`drawFence(g, p, ya, yb, t, w)`)
- Posts recede along the path (`POSTS` spaced by 0.8 ratios); drawn far to near in the slice of the ground between
  `ya` and `yb`, so the fence interleaves correctly with grass bands.
- Two rails per span; one span is broken, one rail hangs from a single nail.
- **Wind:** loose posts rock a little; the hanging rail is a **pendulum** pushed downwind by the gusts; one loose rail
  rattles only in strong gusts (`G > 0.5`); a faded red **rag** knotted round post 2 streams straight out in a gust and
  droops when the air is calm, with a travelling ripple along it.
- Weathered grey wood: lit side toward the sun, dark side away, a dark top cap, a split line on wide posts.

## Lessons
- A moving detail on a post buried in the tall grass is invisible: tie the rag on a post that stands above it, make
  it long enough (half the post height) to read.
- Keep pole lines away from tree crowns; wires crossing leaves turn into noise.
- For a 1920 x 1080 scene, scale the coordinates by 1.5 (the hillside does not use poles yet).
