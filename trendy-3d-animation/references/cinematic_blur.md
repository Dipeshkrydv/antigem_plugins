---
name: cinematic-look
description: Cinematic look — how to give any video, animation, 3D render or motion-graphics piece the professional film-camera blur that makes it read as "cinema": real motion blur (as a film shutter makes it) and lens depth of field (focus, soft backgrounds, bokeh). Works in any tool or engine (code-made films, Blender, Unreal, Unity, After Effects, Nuke, DaVinci Resolve, three.js, web canvas, game cinematics). Use when the user asks for a cinematic, filmic or premium look, motion blur, depth of field, focus or rack focus, bokeh, "make it look like a real camera / a movie", or says the picture looks too sharp, too "CG", stuttery, choppy or flat.
---

# Cinematic look: professional camera blur

A real film camera never makes a perfectly sharp picture. Two kinds of blur make footage feel like cinema:

1. **Motion blur.** Things that move during the time the shutter is open leave a soft streak.
2. **Depth of field.** The lens is focused at one distance, and things nearer or farther go soft.

Computer images have neither unless you add them, which is why CG often looks "too clean", jittery or cheap. These
instructions say how to add both so they look like a real camera, not like a filter. Use whatever the current tool or
engine offers to do each step. The rules are the same everywhere.

---

## Part 1: Motion blur

### 1. Choose the frame rate and shutter
- **24 frames per second** is the cinema standard. Use it for a film look unless the project needs another rate.
- **180° shutter** is the default. Each frame is exposed for **half** of its duration (1/48 s at 24 fps). This is the
  amount of blur audiences know from movies.
- Change the shutter only on purpose:
  - **90° or 45°**: crisp, staccato, nervous motion (battle, chaos, impact). Use it in short bursts.
  - **270°–360°**: dreamy, smeared, drunk or slow-motion feel.
  - Keep one shutter per scene unless the change is a deliberate story beat.

### 2. Make the blur the way a camera does
- **Build each frame from many moments inside the open shutter, then average them.** Draw (or render) the scene at
  several evenly spaced instants within that frame's exposure time and combine them into one picture.
- **Use 8 moments per frame** as the standard. Raise it (16, 32) for very fast motion: spinning wheels, whip pans,
  sparks. If you can see separate copies instead of a smooth streak, add moments.
- **Never fake it by mixing finished neighbouring frames.** That gives double images ("ghosting") and blurs time when
  the shutter would have been closed.
- **Average in linear light, not in the display's colour values.** That way bright things (lights, sparks, sun glints)
  leave bright streaks, as on real film. Averaging display values makes highlights dull and grey.
- A built-in "vector" or post-process motion blur is a **fallback** only, for previews or when time is short. It breaks
  at object edges, overlaps and transparency. Prefer real multi-moment blur for the final picture.

### 3. Rules the scene must follow for the blur to work
- **The animation must play at any exact moment, not only on whole frames.** If motion jumps from frame to frame, all
  the moments inside one frame look the same and you get no blur.
- **Things that should change once per frame stay fixed across that frame's moments.** Film grain, noise, flicker and
  random sparkle keep one value per output frame. Otherwise they average away into mush.
- **Never blur across a cut.** The moments of a frame must stay inside its own shot. A hard cut sits exactly on a frame
  boundary.
- **Still things stay perfectly sharp.** Only motion blurs. If a static background goes soft, something is wrong.
- **Transparent edges keep their colour.** A partly covered edge gets partial transparency, never a dark fringe.

### 4. Camera movement and judder
- At 24 fps, fast pans on detailed backgrounds **judder** (strobe). Slow the pan, use a longer and smoother move, or
  follow a subject so the eye has something steady to hold.
- Rough guide: a slow pan should take at least **about 7 seconds** for an object to cross the full frame. Faster
  moves should be fast on purpose (a whip pan), where heavy blur is welcome.
- Ease camera moves in and out. Sudden starts and stops look like a computer, not a camera operator.

---

## Part 2: Depth of field

### 1. Decide what is in focus: the story decides
- Focus on **what the viewer must look at**. For a character, that is the **eyes**, or the eye nearest the camera.
- One subject in focus per shot. Two only when both matter equally, and then they sit at about the same distance.
- **Rack focus** (moving focus from one subject to another) is a storytelling cut inside the shot. Motivate it (a look,
  a sound, a reveal), ease it in and out, and let it take about half a second to a second and a half.
- Focus never drifts by accident, and never "breathes" or flickers from frame to frame.

### 2. Choose how much blur, by shot size
- **Wide and establishing shots**: little or no blur. Most of the frame stays readable. Too much blur on a wide view
  makes the world look like a **miniature toy model**; avoid it unless that is the goal.
- **Medium shots**: soft background, subject clearly separated.
- **Close-ups and inserts**: shallow focus, background melted into soft shapes.
- Think of it as a lens: longer lenses and closer subjects mean shallower focus. Keep the amount consistent between
  shots of the same scene, so cutting back and forth doesn't "pump".

### 3. Make the blur look like a real lens
- **Blur grows with distance from the focus plane.** It is zero at focus, grows smoothly behind, and grows *faster*
  in front of the focus plane. Foreground blur is stronger than background blur at the same distance.
- **Round, soft discs (bokeh).** Small bright lights out of focus become clear round discs. Blur in linear light so
  highlights bloom into discs instead of grey smudges.
- **No halos.** A blurry background must never smear over the edge of a sharp subject. The subject's outline stays
  clean.
- **Blurry foreground spills over.** Something out of focus close to the camera (a leaf, a shoulder, a glass) spreads
  softly over the sharper things behind it, as through a real lens.
- **Clean and steady.** No grain-like noise in the blur and no shimmer between frames. The same scene at the same
  moment must give the same picture every time.

---

## Part 3: Putting it together

### Order of the finishing chain
1. Render the picture (lighting, shading, shadows).
2. Apply **depth of field** to that picture.
3. Apply **bloom/glow** on the bright parts.
4. Apply the **colour grade**, then vignette, then **film grain** last.
5. **Motion blur wraps all of it.** Each moment inside the shutter is a complete, focused, graded picture, and the
   moments are averaged into the final frame. Grain stays the same in all moments of one frame.

### Workflow: blur is expensive, so check before the final render
- Work and review **without** motion blur (it costs several times the render time). Use quick sharp previews for
  timing and acting.
- Check the blur on **single stills** of the hardest moments: the fastest move, a whip pan, a rack focus, a cut.
- Turn on full motion blur for the **final render** only. Never mix blurred and sharp pieces in one finished video.

### Quality checklist (look at stills before calling it done)
- [ ] 24 fps, 180° shutter (or a deliberate, motivated change).
- [ ] Fast moves show smooth streaks, not separate copies (if you see copies, add moments).
- [ ] Bright lights streak brightly; highlights are not grey.
- [ ] Still areas are pixel-sharp; only motion is blurred.
- [ ] No blur leaks across a cut; no ghosting from neighbouring frames.
- [ ] Grain and noise look like grain, not mush.
- [ ] Focus sits on the subject's eyes (or the story subject) and never flickers.
- [ ] Blur amount fits the shot size; wide shots do not look like miniatures.
- [ ] Clean subject edges: no halo where background meets a sharp subject.
- [ ] Out-of-focus foreground spills softly over what is behind it.
- [ ] Rack focus is motivated and eased.
- [ ] Pans do not judder; camera moves ease in and out.

### Common mistakes
- Blur applied as a flat filter over the whole frame: it looks like a smeared video, not a lens.
- Motion blur made by blending finished frames: double images.
- Animation that jumps frame to frame: motion blur turns on but nothing blurs.
- Grain or noise changing within a frame: grey, muddy texture.
- Heavy depth of field everywhere: toy-model look, viewer loses the space.
- Focus or blur amount changing between cuts of the same scene: the picture "pumps".
- Over-blurring to hide poor animation: blur supports motion, it does not replace good motion.
