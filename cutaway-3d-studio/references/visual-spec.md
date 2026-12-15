---
name: 3d-if-you
description: 3D If You style — the look of vertical "If you..." build-up shorts. One unbroken camera take through a single cut-open 3D set (a cross-section of ground, house, cave or ship), where a crude thing fails and is fixed again and again while parts build themselves on the narrator's words, until a pull-back reveals the finished famous thing. Covers format, the section set, camera, build animation, characters, acting, light, colour, surfaces, effects, in-world teaching graphics and captions, with measured values. Use when the user asks for the 3D If You / "if you" style, a cross-section build short, a "you have built..." video, or a cut-away one-take build animation, in any tool or engine. Includes the workflow: take the script (plus optional voiceover and references), show a clip-by-clip plan in chat, get it approved, build the film, collect fixes, and render only when asked.
---

# 3D If You style: the look

**In one sentence:** one unbroken vertical camera take of about 56-73 s through a single cut-open 3D set. Something crude
fails and is fixed 6-7 times (one cycle about every 7.4 s), each fix building itself on the narrator's words, until a
pull-back on "Congratulations" shows the whole finished thing, and the camera glides back to the opening framing so the
film loops.

This skill holds the **workflow** (section 0) and the **look**: picture, camera, motion, characters, light, colour,
surfaces, effects, graphics, captions. The story and narration come from the user's script; the picture follows its
beats (section 4).

**Units.** Frame counts (`f`) are at **30 fps** (double them at 60 fps). Pixel sizes are for a **1080 x 1920** frame.
"Frame height" = the full 1920 px. Colours are display (sRGB) hex. "Smoothstep" = the curve `t*t*(3-2t)` (the same
shape as default ease-in-out keys); "smootherstep" is its slightly softer cousin. Use whatever tool or engine you have;
the rules are the same.

Make original films with it: never copy another channel's characters, shots, props or scripts.

---

## 0. Workflow (follow in this order, never skip a step or build ahead of an approval)

### Step 1: Collect the inputs
- **Script (required).** The narration, one sentence per line. If the user gives no script, ask for it before anything
  else. Don't write the film without one unless the user explicitly asks you to write it.
- **Voiceover (optional).** An audio file of the narration.
  - If given: time everything to it. Get the start time of every word, using a transcription or alignment tool if one
    is available. Ask before installing anything.
  - If not given: estimate the timing at about 4 words per second, with no pauses longer than 0.5 s. Say in the plan
    that the timing is estimated.
- **References (optional).** Pictures, videos or links for the subject, the place, the famous finished thing, props or
  characters. use the characters and animations if provided 
  - Use them for what things are and how they are built.
  - Keep the look of this skill, and never copy another creator's characters, shots or props.
- **Ask once, in one message, only for what is missing.** The script if absent; whether a voiceover or references
  exist; and the variant (A build hero / B person hero) if the script does not make it obvious. Recommend a variant and
  say why.

### Step 2: Show the plan in the chat, clip by clip
Post the full plan as a message in the chat (not only in a file). First a short header:
- **Film:** title, variant (A / B), length in seconds, 1080 x 1920.
- **Set:** the section (what is cut open), what is above and below ground, the opening framing (which is also the
  closing framing).
- **Hero and cast:** the hero's outfit and ID item, enemies, the gag animal.
- **Look:** section-face material, sun side, shadow edge (hard or soft), the time of the day, caption style.
- **Timing source:** the voiceover's word times, or "estimated".

Then one row per clip. A clip is one beat of the script: opening, each problem, each fix, each naming, the late reveal,
the add-list, the payoff, and the loop back. The film stays one unbroken take; clips are planning units, not cuts.

| # | Time (s) | Narration (the script line) | Camera (from → to, move length) | Build / action (what appears, fails or is fixed, on which word) | People and objects (who, where, why there, object in hand) | Light / effects | Caption |
|---|---|---|---|---|---|---|---|

- **Under the table, list:** the light or weather changes, every effect and the sentence it belongs to, every naming
  outline or arrow, and the three add-list props.
- **Check the plan before posting it:**
  - every clip passes the muted test (section 14);
  - every action names its object;
  - nobody stands on air;
  - the last clip returns to the frame-0 camera.

### Step 3: Ask for edits
- End the plan message by asking the user for any changes: clip numbers plus what to change, or "approved".
- Apply every change, post the updated clip rows (or the full plan if much changed), and ask again.
- **Repeat until the user clearly approves.** Build nothing before that.

### Step 4: Make the film
- Build it in whatever tool or engine the project uses, following the approved plan and every rule in sections 1-15.
- Lay the voiceover under the picture if there is one. Add captions on the word times.
- Keep the plan and the film in step. If something must change while building, tell the user which clip changed and why.
- **Check your own work on a few stills** of the hardest moments: the first frame, a failure, a fix, a naming, the
  payoff, the last frame. Compare them with the checklist (section 16). A still is not a render.

### Step 5: Show it and ask for fixes (do not render)
- When the film is finished, **do not render it.** Show it in the fastest way the tool allows (a live or real-time
  preview, a viewport playback, or a few stills) and tell the user how to watch it.
- Ask the user for fixes: a time or clip number, plus what is wrong.
- Fix each note by changing the film, say in one sentence what changed, and ask again.
- **Never render just to check a fix.** Repeat until the user is happy.

### Step 6: Render only when asked
- **Render only when the user asks for a render.** Being happy with the preview is not a request to render.
- Before rendering, confirm the settings in one short question if they are not already decided:
  - resolution 1080 x 1920;
  - frame rate 30 fps (or 60);
  - motion blur on or off (it is slower).
- Run **one render at a time**, never several in parallel.
- When it is done, give the user the file path, the length and the settings used.
- After more fixes, render again only when asked. Re-render only the changed part if the tool supports it.

---

## 1. Choose the variant first (one per film, never mix)

| | **A: the BUILD is the hero** | **B: the PERSON is the hero** |
|---|---|---|
| Use for | engineering, "how it really works", calm | hiding, chases, war, body gags |
| Length | about 70-73 s | about 56-68 s |
| Person on screen | about 27 % of frames, 0.15 of frame height | about 95 % of frames, 0.30 of frame height |
| Camera | 21 moves/min, 54 f each, slow orbit between moves | 30 moves/min, 40 f each, follows the person |
| Naming a part | cream outline drawn round it | the person holds a pose, camera pushes in |
| Captions | white, one word (or a low 3-4 word phrase) | two words in caps, last one in a neon colour |
| Surfaces | scan-like relief, photo-textured people | smooth toy relief, toy-like people |
| Impacts | no dust, no shake | dust ring + short camera shake, 0-4 per film |
| Separation | pale build on a saturated ground | person darker than the set |

Every spec below gives one value, or **A / B** where the variants differ.

---

## 2. Format and the one take

- **Vertical 1080 x 1920, 30 or 60 fps, about 69 s** (A 70-73 s, B 56-68 s).
- **Frame 0 is already the film.** No intro, title, logo, watermark, fade-in, end card or call to action.
- **One take.** Never cut, never dissolve, never flash to hide a join. The camera travels through one continuous world.
- **To leave a closed place, fly straight through the wall, slab or soil:** 1-4 f of blank near-plane for a wall, about
  15-25 f of dark for thick soil. Never a fade, x-ray or wipe. Use 0-5 such passes per film; most films need none,
  because front walls don't exist (section 3).
- **Set pieces may pop in 1-2 f in plain view** (ground, a new set). Otherwise stage the next set piece or enemy
  off-frame beforehand, or swap it during a fast camera move.
- **Animate on ones.** Every frame is unique; never hold drawings.
- **Flashes are only light inside the set** (fire, lightning, a blast), never an edit.

---

## 3. The set: a cut-open section

- **Show the world as a cross-section facing the camera:** sky and trees on top, the interior (tunnels, rooms, the build)
  across the middle, solid ground below.
- **The ground line sits at about y = 0.62 of the frame**, so about 38 % of the frame is below ground. Digging films put
  more below (50-60 %), house and cave films less (about 25 %).
- **The horizon, when seen, sits at about y = 0.30** (0.25-0.38).
- **Front walls do not exist.** Rooms are open boxes, about as deep as they are wide, open toward the camera.
- **The camera looks nearly square onto the section plane, slightly above it:** turned 0-8° from square in about half
  the framings, 8-20° in a third, at most 45°. Looking down 5-10°.
- **Keep the centre of interest in the middle of the frame:** x 0.50, y 0.50 (almost always inside x 0.4-0.6,
  y 0.40-0.65).
- **The far background is empty:** flat ground or sea to a clean horizon, with 0-3 silhouettes (an islet, a ship, a
  castle, a pale hill band `#bac0c1`, a city of boxes). Near the set: 5-20 small plants or props per frame, and 1-8
  hero objects.

---

## 4. The picture follows the narration's beats

The narration repeats a pattern: a **problem** ("But ..."), a **fix** ("So you ..."), and sometimes **naming** the new
part ("This is a ..."). The picture does this at each beat:

| Beat | Picture |
|---|---|
| Opening (0-3.6 s) | A: the intact place in a wide view, drifting while the first crude thing builds itself by 2-3 s. B: the hero already moving, camera already flying. First caption on at frame 0 |
| Problem | The camera is at its fastest on the problem word. The object breaks, leaks or is found, in **one physical move of about 24 f** |
| Fix | The camera flies to the place of the fix. The part starts building on the fix verb and is done just after its noun |
| Naming | The camera slows (not stopped) and leans in. A: cream outline drawn round the part. B: hero holds a pose |
| Middle cycles | Same three moves every ~7.4 s. **What is built stays.** The failure is undone by the fix. Light or weather may change once |
| Late reveal (~79 %) | The camera goes back to a detail the viewer already saw |
| Add-list (~89 %) | Three props pop in, each on its noun; the third is a joke, usually an animal |
| Payoff (~94.5 %) | Pull-back starts on "Congratulations" and shows the whole build. A: a small host may dance beside it. B: hero throws arms up or stands proud |
| End | Hold the wide about 0.5 s, then one camera move back to the exact frame-0 framing, arriving on the last frame (section 5) |

**Word-to-picture timing** (relative to when the word starts):

| Event | Starts | Done |
|---|---|---|
| Camera move | peak speed on the problem / fix word; starts ~20 f before | back to normal speed ~20 f after |
| Fix part | on the fix verb = about 14-16 f before its noun | about +2 f after the noun (big piles +6 to +30 f) |
| Failure | about 7 f before its verb | full effect about +8 f after |
| Add-list prop | 1 f before its noun | settled at +8 f |
| Naming outline | 2 f before "This" | drawn by +16 f |
| Caption | 1 f before its word | stays until the next caption |
| Sound effect | 0 f, on the picture contact | - |

**Something is built, broken or reset all the time:** at least 12-13 events per minute, a new one starting about every
2.6 s. Time share across the film: failure ~28 %, fix ~38 %, naming ~6 %, the rest opening, reveal, add-list, ending.

---

## 5. Camera

**It never rests.** It is always moving, either in a move or in a slow idle drift between moves. Holds are under 0.1 %
of frames.

### Moves
- **A move re-frames on the beat word** (section 4). A new framing ("station") every 1.9 s on average (A 2.7 s, B 1.7 s).
  About 30 stations per film (A 25, B 34).
- **Count:** A 14-28 moves/min (typical 21), B 25-36 (typical 30).
- **Length:** A 54 f, B 40 f, eased as smootherstep (or A 44 f / B 34 f as smoothstep).
- **Ease:** symmetric ease-in-out, **no overshoot**.
- **Peak speed:** A ~37 px/f, B ~46 px/f; fly-throughs 130-190 px/f.
- **One move does several things at once:** truck + orbit + dolly together, never a lone pan. Typical: frame travels
  500-600 px, size changes x0.75-x1.3, turns 17° (A) / 9° (B), pitch changes 4-5°.
- **Size direction by beat (A):** problem = pull back (~x0.78), fix = push in (~x1.18), naming = push in (~x1.20), last
  line = pull back.
- **Naming beat:** the camera stays calm and leans in, then leaves about 20 f later. The beat lasts about 1.2 s.

### Between moves
- **A:** slow orbit around the subject at about 2°/s plus a slow push of ~2-3 %/s. Flip the orbit direction at most
  stations.
- **B:** follow the person.

### Lens and stability
- **Fixed field of view per film:** A 70° vertical (or 50°), using dolly moves, never zoom. B 44-73°.
- **Roll is always 0°.** No handheld noise, ever.
- **Impact shake (B only, 0-4 per film)**, on a blast, knock, landing or break-in: first swing 6-15 px, period 3 f
  (~10 Hz), gone in 6-14 f, roll at most 0.3°.
- **Depth of field off:** everything from the section face to the trees is sharp.
- **Motion blur:** either a 180° shutter or none, one choice per film.
- **Lens effects:** none on lamps (a flat white disc). Glow only on fire, blasts, neon and beams. No vignette.
- **Haze:** mild and far only; the sky gets lighter toward the horizon.

### Shot sizes and people size
- **Shot sizes:** whole set 3 %, wide 22 %, full 49 %, medium 19 %, close 7 %.
- **Person height:** A ~0.15 of frame height, B ~0.30. By shot: wide 0.13, full 0.26, medium 0.50.

### Start and end
- **First 3 s.** A: open on the finished wide framing, only drifting 1-2 px/f while the first thing builds; first move
  starts at ~2 s and peaks at ~2.8 s. B: open already flying, arrive on the person by 1.7-3 s.
- **Ending.** On "Congratulations" a pull-back of 2.5-4.8 s shows the whole build (subject shrinks to about x0.40).
  Hold about 0.5 s. Then **one smooth move (smootherstep, 45-55 f) back to the exact camera of frame 0** (position,
  look point, lens), arriving on the very last frame, so the film loops. Take that target from the frame-0 camera
  itself; never retype the values.
- **Choose the opening framing for the ending too.** At the end it shows the same place, now changed by everything
  that was built. Whatever stands there must make sense in that view.

---

## 6. Build animation

### Parts appearing
- **One ease for everything that is built: smoothstep.** No elastic, no bounce.
- **A part dropping on:** seen travel A ~12 f, B ~8 f (5-6 f inside showers of many parts).
  - A shows the part above its seat, in view, 0.2-0.35 frame heights up.
  - B brings it in from outside the frame.
- **A part that starts in view first pops on:** it grows from 0 to full in 2 f, hangs 0-2 f, then drops. Heavy or
  ceremonial items in B hang 6 f, then drop in 8 f.
- **Landing:** it sinks past its seat once by at most ~1 % of the travel, then settles back in 4-5 f. Zero bounces.
- **Small parts and props scale on in place, with one overshoot:**
  - A: 0 → 1.2 in 7 f, back to 1.0 in 4 f.
  - B: 0 → 1.12 in 4 f, back in 3-4 f.

### Many parts and long shapes
- **Repeated parts land in order, staggered:** 3-5 parts 5 f apart, 6-12 parts 2.5 f apart, 13+ parts 1.4 f apart.
- **Order:**
  - bottom to top for walls and stacks;
  - left to right for rows;
  - supports, then rails, then filling for frames;
  - both sides at once for a raft or a fire ring;
  - round the clock for rings.
- **Walls, pipes, masts, shafts and tunnels extrude along their own axis** from the end already built, about 22 f
  (A 24, B 16). Take bends one leg at a time, 6-9 f per leg. Never fade them in.
- **Digging:** the floor or end wall moves in steps with the digger, one notch per swing (a notch every 6-11 f, each
  notch 4-6 f; about 39 f for a whole dig). With no digger (A): one slow continuous move, about 10 f per room.

### Breaking and fixing
- **What is built stays.** Nothing ever fades out. Parts leave only by a visible reset or burst (0-1 burst per film).
- **A failure is one physical move, shown once:** about 24 f.
  - collapse 24 f (A 32 / B 18);
  - flood 30 f;
  - gas or smoke front 34 f;
  - blast 12-19 f plus smoke;
  - tip or sink 27 f.
- **The fix itself undoes the failure:** about 18 f, starting about 12 f after the failure ends. Rubble shrinks, parts
  slide back together, a block lifts out of the way, the new build bursts the old one, or a new object swaps in under
  a shrinking pile.
- **Flood:** a flat-topped translucent block whose top rises with smoothstep: pits 22-26 f, ground water about 45 f.
- **Blast.**
  - A: light rises in 5 f, orange ball holds to about f 9-12, shrinks in 5 f.
  - B: 1 f cream flash, orange ball grows 6 f, shrinks 6 f, gone at f 12.
- **Gas or smoke runs as a front along the tunnel path** (about 34 f), never a simple fade-on. In A, arrows lead it.

---

## 7. Characters

### Body
- **Realistic proportions, about 7 heads tall.**
  - shoulders 0.27 of height; waist 0.19; hips 0.20; crotch at 0.43;
  - upper arm 0.085, forearm 0.055, thigh 0.09, calf 0.073, neck 0.075;
  - hand 0.10 long with five separate fingers; shoe 0.14-0.15 (block boot 0.18).
- **Head and features are real-sized:** eyes at 52 % of head height from the top; head about 1.4 times as tall as wide.
- **Faces are hardly readable at working size:** the head is ~53 px (A) / ~95 px (B) tall. **Never put a story fact in
  a face;** the body carries it (section 8).

### Realism and materials
- **Two realism variants with the same proportions** (never mixed in one film):
  - A: photo-textured avatar (skin, beard and shirt folds in the texture);
  - B: smooth "toy" avatar (sculpted hair cap, plain clothes), or a semi-real game avatar.
  Match the set's texture level.
- **Faces are modelled or texture-mapped:** one neutral face. Semi-real faces may add one wide-open shout.
- **Clothing is nearly flat colour:** 2-3 garment colours per person, few modelled folds, no pattern (unless it is a
  story prop).
- **Matte materials:** no subsurface, no rim light. Satin highlight only on boots and helmets; real metal reflection
  only on armour or bars.
- **Skin (lit, light complexion):** about L\* 69, C\* 22, hue 51°. Darker complexion lit about `#8c5640`.
- **No outlines on characters or world.** No drawn lines, no post-process lines.

### The hero, roles and crowds
- **The hero ("you") wears one constant outfit from first to last frame:** modern and plain, plus one ID item (an
  oversized hat, a headband, a belt).
  - A: near-white or beige (`#cccac6`, `#bcb6aa`, trousers `#aaa49a`), for saturated or mid-tone sets.
  - B: dark and cool (`#213c6a`, `#2e2f3b`, `#3c4551`, `#375474`; or brown `#5a4037`), for bright sets.
- **Separation is colour, not line:** the torso differs from the background touching it by about ΔE 39 (at least 20).
  When clothes merge with the set, bare skin (face, hands, forearms, calves) carries the figure.
- **Roles are colour-coded by one garment colour.**
  - Enemies: one muted field tone (L\* 55-64, low chroma) or one loud red (`#b52e01`, `#fd361f`).
  - Friends: a third colour.
- **Headgear is a plain primitive and the main role ID at small size:** cap 1.2x head width, helmet 1.4x, brimmed
  helmet 2.0-2.1x.
- **Enemies and crowds are copies in different walk phases:**
  - soldiers: one model x 2-4;
  - near crowd: 6-16 people;
  - far crowd: 25-45 low-detail two-colour dolls.
- **Gag animal (late, in the add-list):** simple primitives in 2-3 flat colours, 0.8-3 hero heads big. Textured only
  when it must threaten or is ridden.
- **Characters never get the cream selection outline.** It goes round parts and rooms only.
- **Feet cast the same sun shadow as everything else,** plus a darker soft contact. No ring, no blob unless the shadow
  cannot resolve.
- **No rig defects:** toes through shoes, trouser legs floating above shoes, gaps under a jacket.

---

## 8. Acting

- **3D motion clips on ones, mocap-like body.** Blend state changes (stand → sit, run → crawl) in 1-6 f.
- **Walk:** A natural mocap speed, 14-17 f per step. B doubled, about 6 f per step.
- **Run (B):** 6-9 f per step, long airborne stride, arms pumping, leaning 10-15°.
- **Work loop:** raise, strike, recoil, about 10 f per cycle (shovel ~16 f, big hammer ~19 f). Down stroke 2-4 f, up
  stroke 5-8 f. **One result per strike** (a notch, a chip burst, a puff).
- **Crawl:** prone or on hands and knees, legs trailing.
- **Idle is alive but small:** breathing sway under 1 % of body height over 27-43 f, plus a head turn. A pose change
  every 1.5-2.5 s. Never frozen.
- **No lip sync. Nobody speaks; the narrator does.** Mouths stay shut. The only mouth shape is a wide-open shout on a
  hit: opens in 1-2 f, holds 10-17 f, closes in 2-3 f.
- **Blinks are rare,** 3-4 f. Toy and small faces never blink.
- **Emotion lives in the body, not the face:** hands over face, both arms up, head in hands, a shiver, shielding the
  eyes, pointing. One clear pose per failure, reached in 6-9 f, held 15-30 f.
- **Reaction lag:** the body reacts 1-2 f after a hit; the recoil is over in 8-10 f.
- **Payoff pose:** B hero throws both arms up (8-10 f) and holds, or stands proud, on "Congratulations".
- **Animals move like people:** one walk clip, nose down, no acting except the gag (snatch, startle, grab, eat, land),
  entering within 10 f of its word.

### Every action has its object
- **The object is in the hand and built like the real thing:**
  - digging: a shovel;
  - rubbing: the bar of soap;
  - climbing: a ladder or footholds;
  - cooking: a pot on the fire;
  - searching in the dark: a lamp.
- **The hand closes around it** (handle through the palm, fingers curled), and it moves with the hand, never on its
  own path.
- **When the action ends, the object is put somewhere it can stay** (leaned, set down, carried); it never vanishes.
  A result the object leaves (foam, a dug notch) appears where the object passed.
- **Nobody stands or hangs in the air.** Feet are on a floor, a rung or a foothold.
- **Check:** write one line per action, "<action>: <object>". An action without an object must be empty-handed (walk,
  idle, point, crouch).

---

## 9. Light

### Sun and shadows
- **One sun, fixed in the world, from screen-left and from the camera side of the cut.** The section face and the
  fronts of characters are lit: 10-45° left of square to the face, 30-35° high.
- **The cut face is sunlit like any wall,** never flat or self-lit. Things in front of it cast shadows on it.
  - It is evenly lit from top to bottom (bottom/top 0.94-0.98).
  - The top surface of the ground is 1.4-1.66x brighter than the face.
- **Sun shadow on one material:** shadow/lit about 0.36 (0.30-0.40 typical).
- **Shadow tint:** cast shadows are cooler because the sky fills them (blue/red of shadow vs lit: soil 1.1-1.5, grey
  concrete 1.6, grass 1.6-2.0). The grade adds no split tone.
- **Shadow edge: hard or soft, one choice per film.** Hard 1.2-2.5 px, the same near and far; soft 4-14 px.
- **One sun only.** Never a second shadow-casting fill sun (double shadows).

### Rooms and lamps
- **A cut room is lit by sun and sky through its open front;** a lamp is only an accent. Order of brightness: face >
  sun patch on floor (0.47-0.78 of the face) > back wall in shade (0.10-0.29) > ceiling (0.14-0.34). People in rooms
  keep a lit front.
- **Ambient occlusion in corners and under things:** soft and small, 10-30 % darker at the corner, back to full over
  60-110 px. Never a dark outline.
- **Lamps** (bulb, oil lamp, lantern, torch): a white-hot source, a warm pool and real distance falloff, dropping to
  half in 110-215 px.
  - Peak vs far on the same wall: day room 1.5-2.4x; underground, closed or night 4-9x.
  - A lantern alone in the dark: over 100x.
- **Lamps do not flicker.** Only open fire does, a little (1-2 % rms, 5-7 % peak to peak, period 4-6 f).
- **Beams** are pale cones: torch about `#cbc9c9` with a soft 18 px edge, searchlight `#e8e4e0`.

### Fire and night
- **Firelit cave:** the fire is the key. Light on neutral stone is about `#ffd3a6`.
  - Flame core `#fff4e2`, halo `#ffecd4`.
  - Wall near the fire `#d79b6f`, far wall `#7c3e0d`.
  - Rock outside the light about 0.05 of the lit floor.
- **Night and storm keep the same key in the same place, turned down with everything else** (the rooms go down too).
  The sky darkens, there is no new moon direction, and local lamps take over.
  - Multipliers on the same surface: night 0.16-0.24, storm 0.22-0.39, rain 0.5, a "days pass" blink 0.05-0.12.
  - Night keeps the hue family and drops colour; storm is neutral.

### Light changes
- **A story light change ramps in shot while the camera moves,** on the word that names it or a little before. It goes
  10-90 % in 8-20 f (typical: a smoothstep of about 16 f).
- **A "time passes" blink is faster:** 5 f in, 14-15 f dark, 5 f out.
- **Lightning:** a whole-scene pulse, one per rain beat. 1 f rise, peak on frame 2 at 1.5-1.7x brightness, back by
  frame 6-10.
- **Golden or dusk light is kept for the last 10-17 % of the film,** if used.

### Brightness, sky and reflections
- **Lit surfaces stay below white;** only real emitters (bulbs, flames, sun, glints) reach pure white. Bloom is almost
  absent.
- **Sky:**
  - A: a real cloud photo sky (top `#3f5b8a`-`#5a85be`, horizon `#90a6c2`).
  - B: a plain gradient with streak clouds (top `#0b63b3`-`#5174a9`, horizon `#9196a9`).
  - The top is 2-4x deeper than the horizon. The sky is also the reflection source.
- **Reflections carry story materials only:** polished metal mirrors blue sky above and green ground below; water shows
  sun glints and the hull shadow.

---

## 10. Colour

### Exposure, tone and contrast
- **Mid exposure:** frame mean brightness about 0.39 by day (0.35-0.53), 0.38 interior, 0.15 at night.
- **Soft whites:** a lit white surface sits at 0.72-0.85, never clipped. Clipped pixels are about 0 %.
- **Tone map with a filmic shoulder** (ACES Filmic is the closest simple match). Bright warm light goes cream, never
  yellow.
- **Blacks are dark, not lifted and not graded.**
- **Contrast** (5th-95th percentile spread): about 0.46 by day (A 0.35 / B 0.51), 0.58 interior.
- **No vignette. No split-tone in the grade.** Zone tints come only from the materials in frame.

### Saturation and hue families
- **Saturation is chosen per set, in three steps:**
  - quiet (grey interior, concrete, prison): mean saturation 0.16-0.26;
  - normal (most films): 0.36-0.53;
  - loud (rare): about 0.69.
  - Texture-led sets (A) sit a bit lower than toy sets (B).
- **Two hue families per film.** The two strongest 40° hue windows hold about 94 % of the colour.
  - Usual pairs: warm earth / wood / sand (hue 10-50°) against sky / water blue (190-240°); or warm against green
    (90-160°); or warm alone.
  - Violet and magenta (260-340°) almost never appear (≤ 2 %).
- **One material fills the frame:** the three largest palette colours cover 53-69 % of the picture; the largest alone
  18-44 % (often the clay or soil face).

### Material colours (HSV hue°, saturation, brightness)
- **Earth:** 17-29°, S 0.60-0.79, value 0.24-0.40.
- **Sky:** 212-220°, value 0.46-0.66, S 0.12-0.42.
- **Water:** 201-212°, S 0.40-0.91.
- **Concrete:** neutral grey, never blue or tan.
- **White:** slightly warm.
- **Sand:** 34-37°, S 0.21-0.43.
- **Wood:** 29-33°, S 0.30-0.61.

### Greens and darker areas
- **Two greens, about 30 L\* apart.**
  - Ground grass is light (L\* 50-54, yellowish, e.g. `#6f802c`).
  - Trees are dark (L\* 18-28, bluish-green, e.g. `#0c361f`-`#1c4a2c`).
  - Foliage is the dark frame, grass the light field.
- **Same material, only darker:** clay lit `#b75528` is `#541801` deep in a cavity (about 0.15 of the lit brightness).
  Never swap to another texture to make a hole dark.

### Hero, accents and changes
- **The hero object differs from its set by at least ΔE00 20 and is the greyer one.**
  - A: the build is pale wood, grey or white on a saturated ground, or separated by hue against blue.
  - B: the person is darker than the set (navy `#20345a`, slate `#3f4853`, charcoal `#373638` clothes on warm or green
    sets).
- **Accents are teaching graphics only, always pale and warm or white,** at most ~5 % of the frame, one device at a time:
  - arrow white 0.82-0.89 (never pure white);
  - label yellow `#fed233`;
  - outline A cream-peach `#fed0a5` / B yellow `#f9d05a`;
  - cold air / water arrow `#d2e4f4`.
- **Nothing else competes:** almost no strongly saturated pixels outside the frame's main hue (B captions excepted).
- **Colour changes by light, never by regrade.** Night, storm and dawn come from the light (section 9).

---

## 11. Surfaces and textures

### The section face
- **One material on a flat plane facing the camera.** One hue, no drawn outline, no light pattern; small, even
  variation.
- **Section colours:**
  - red clay A `#83442b` / B `#b75729`;
  - ochre soil A `#774416` / B `#a67546`;
  - sand `#9f8256` (darkening downward only through light falloff, never painted into the colour);
  - rock `#31231b`, grey rock layer `#5f5f5f`;
  - cast concrete `#989893`.
  - The face is the most saturated big area in frame.
- **Fine detail on the face:**
  - A: a scan-like relief, fine grain about 2 px, with bigger forms such as vertical erosion grooves every 90-125 px.
  - B: smooth, with faint long cracks and drips.
  - Use B's smoothness when characters act in front of it.
- **A thin dark topsoil strip sits between the ground surface and the face:** 2-20 L\* darker, with its own fibre
  texture in B.
- **Layer borders:** natural borders are soft (30-50 px), water and man-made borders are knife sharp (4-6 px). Borders
  are level.
  - Layers are the same relief with a different tint by depth (soil → ground water → rock).
- **Marks are few:** B half-buried pebbles (about 0.02 of frame height, roughly one per square metre) with their own
  shadow; sand strata lines.
- **Edge between top surface and face:** none drawn; they just meet. Exception: a sea section has a white water line
  (`#e1e1e1`, 8-28 px).
- **The inside of a hole is the same material, only dark:** a shaded back wall is 0.10-0.29 of the lit face. Never a
  different texture.

### Materials and finish
- **Highlights:** none on earth, wood, stone, plaster, cloth or skin. Highlights only on water, the sun path, steel, wet
  channels and glass.
- **Edges:** walls, slabs and section edges razor sharp. B toy blocks get a small rounding (about 4-6 % of block width).
- **No dirt, wear or damage** unless the story needs it.
- **One texture scale for all distances.** Visible tiling is tolerated.
- **Build materials:**
  - brick `#d65027` / `#ea723f` / `#b55637` / `#652d25`, two-tone bricks 4 : 1 with mortar `#b3aea0` (joint 0.27 of
    brick height);
  - plank floor `#d69e62` with dark gaps;
  - toy log `#765a43` with end rings `#d8bb99`;
  - cast concrete `#989893` (shade `#46515a`) with form-tie dots;
  - stone block `#887b6f`-`#a89a89`;
  - plaster `#958f8a`-`#b7b6a9`.

### Ground, trees and water
- **Ground cover.**
  - A: scanned leaf litter, sand, gravel.
  - B: flat lawn `#72832f`, painted green blotches on dirt with soft edges, fur-like hedges `#07590a`.
- **Trees.**
  - A: scanned alpha-card trees or plain ball trees (`#688344`).
  - B: smooth low-poly solids (stacked cones, faceted balls), plain brown trunks, 1-3 models repeated.
  - Leaf colour lit / shade: spruce `#407045` / `#032d14`, jungle `#2a4f32` / `#011000`.
- **Water from above.**
  - A photoreal: `#1875a5` with glints near.
  - A stylised: `#3f92c6` with pale sky patches `#a2b4c6`.
  - B: near-flat `#708c9e` with a few white foam strokes.
  - Night water: `#0c0e20`-`#01254e`.
  - Big smooth swells, no small chop.
- **Water in section:** a see-through box (about 0.67 opacity) with a lighter flat top. No caustics, no absorption
  gradient.
  - Sea `#5e88ad` over a bed `#7f98b1`; pit teal `#5c726e`-`#6f9ea9`; river green `#395438`; muddy pool `#706d49`.
- **Snow and steel.**
  - Snow: `#dee2e8`, smooth rounded lumps and caps; appears at one state change.
  - Steel: a full mirror of sky (blue top) and grass (green bottom).

---

## 12. Effects

**Every effect belongs to one sentence.** It starts near its word and is removed when the fix is named. Run 1-2 effects
at once, never more than 3.

- **Rain:** straight white streaks in front of the whole picture, also over the underground part.
  - About 150-400 visible, 85-110 px long, 3-3.5 px wide, alpha 0.17-0.36.
  - Vertical or leaning up to 7°, falling 60-125 px/f.
- **Smoke and dust.**
  - Story smoke (A): a grey volume `#9a9b9b` with soft noise blobs, very slow (rises 1-2 px/f), first wisp to full
    column in 18 f. It fills tunnels as a soft front over 24-30 f.
  - Impact, dig and blast smoke (B): opaque lit spheres or soft round puffs. Each grows 2-3x in 4-10 f, holds, then
    shrinks or fades in 8-12 f.
  - Digging: 10-25 crumbs plus 3-5 tan puffs while the tool moves.
- **Landing dust (B only):** a ring of 8-12 balls, rising 6-10 f, gone by 20-25 f.
- **Gas.** B: yellow-green puffs `#afaa57` whose front travels along the tunnel (2 bends in 24 f), removed in 3 f by
  shrinking.
- **Explosion:** ignites in 1 frame. An unlit lumpy orange ball (`#fd9b5c` with a cream heart `#fde0b0`, or a smooth
  `#f5965d`), alive 6-18 f. Its light decays over about 14 f.
- **Fire.**
  - Campfire: one smooth cone, near-white core `#fff4e2` to halo `#ffecd4`, about twice as tall as wide; orange only in
    the embers and the rock it lights; outline changes every 2 f.
  - Hearth: a ragged flame (`#fbcb8b` core, `#f5b26f` body), a new shape every frame.
  - Lamps and candles: a glowing ball, no flicker.
- **Sparks:** small glowing capsules (`#fff0d0`) on ballistic paths with gravity, 5-9 per hammer hit, living ~14 f.
- **Splash:** white ellipsoid drops thrown up (~26 f). Bubbles are small white dots. A ceiling drip is a grey ellipsoid.
- **Snowfall:** about 10 big and 15 small white flakes per frame, also in front of the section.

---

## 13. Teaching graphics and captions

### Teaching graphics live in the 3D world
They are hidden by geometry, shaded, cast shadows and can be dipped in smoke. Never use a flat screen overlay; only
number labels and captions are screen text. About 7 graphic events per film in A, 0-1 in B.

- **Naming outline:** a closed tube line lying on the part being named.
  - Drawn on along its path in 12-26 f (typical ~20), held, then wiped off along the path in 6-9 f, or left behind
    off-frame.
  - Cream `#fcc99c` (A) / gold `#f8d257` (B); 12-20 px thick near the camera (A), 18-30 px (B).
  - Starts within ±5 f of "This".
- **Alternative naming:** the whole part heats to orange (`#c86f2c`-`#e18327`), up in 6-8 f, held, down in 6-8 f, with
  warm light spilling on the set.
- **Arrows:** chunky 3D block arrows, matte, lit and shadowed.
  - Body white `#cfcfcf`-`#e9e9e9`. Hero arrows 155-350 px long, head about half as wide as the arrow is long, shaft
    28-50 px. Small air streams 80-90 px.
  - Meaning colours: yellow `#ecd4a4` lift, peach `#f9d2ab` sun or heat, pale blue `#cde1f2` air or water, blue
    `#77abd2` water going down.
- **Arrow motion.**
  - Pressure arrows grow 0 → full in 8-9 f (small overshoot), rows 3 f apart, then push back and forth. The swing is
    about 0.45 of the arrow length, period 20 f, rows out of phase.
  - Flow arrows spawn small, slide along the path, shrink at the end, spaced 15-20 f.
- **Number labels (A):** screen text, yellow `#ffd031` with a 6 px black edge, cap height 55-75 px, centred, high in
  frame (y 0.17-0.27), up to 4 words.
  - Drops in on the number word with a 7 f back-out (0.75 → 1.10 → 1.00).
  - Holds 35-70 f, then fades out linearly in 6 f.
- **Dimension bars (B):** a bar with two arrowheads and end ticks (gold `#f6d256` or off-white `#dbdad1`, shaft
  32-46 px). The ticks slide apart to the measured ends in 8-12 f; the bar can rotate 90° in 12 f to compare two
  lengths.

### Captions
- **Always on, synced to the words, one line, centred horizontally.** A caption switches on 1 f before its first word
  and stays until the next caption: no exit animation, no gap.

| Style | Font (closest free) | Case, words | Cap height | Stroke | Colour | Edge | Centre y | Use when |
|---|---|---|---|---|---|---|---|---|
| A bold word | Fredoka Bold | Title case, 1 word | 52 px | 11 px | `#fafafc` | 6 px dark `#141414` ring + soft dark shadow | 0.525 | quiet film, textured or dark set |
| A thin word | Fredoka Light | Title case, 1 word | 56 px | 3-4 px | `#ffffff` | solid black 7 px ring, no shadow | 0.470 | light, stylised set |
| A phrase | Verdana Bold | Sentence case, 1-4 words, no punctuation | 51 px | 11-12 px | `#fcfbfb` | 1-2 px dark edge + 3 px soft shadow | 0.783 | centre of frame is busy |
| B two words | heavy rounded caps (Lilita One, or Fredoka Bold in caps) | CAPS, 2 words, max 13 letters, no punctuation | 45 px | 9-11 px | last word neon, first white | no ring; soft black shadow low-right | 0.500 | busy, loud film |

- **Timing:**
  - one-word captions change 3.5-4.2 times a second (each held about 6-7 f);
  - phrases hold about 21 f;
  - B two-word cards hold about 13 f.
- **Pop:** none, except the thin one-word style (scale 0.93 → 1.09 → 1.03 → 1.00 over 3 f).
- **B colour rule:** the last word of a card is coloured, the word before it white; a one-word card is fully coloured.
  - Five neons used equally: red `#fc3b3e`, green `#38f94e`, pink `#fc6bb8`, yellow `#f2fc35`, cyan `#38f8ec`.
  - The same colour comes back only after 3-5 cards.
- **B letters sit on a slow fixed wave** (each letter's top a few px up or down along the word), the same shape every
  time a word appears, never moving over time.
- **A caption never covers the person or object the beat is about.**

---

## 14. Scenes that make sense without words

- **Everyone has a reason to be where they are.**
  - Someone hiding is out of sight of whoever looks for them; a hunter stands where the trail leads.
  - The section cut lets the viewer see both, so the two never need to stand together.
  - For every person and animal, finish "they are here because ...".
- **Cause before effect, one step at a time:** problem → action → result, each with its own moment on screen.
  - The fix happens while the danger is away.
  - The danger comes back to show that the fix works.
  - Show the danger leaving, too.
- **Show the invisible.** Smell, gas, heat, sound or air gets a visible trail with a clear start and end. When the story
  changes it, its colour or path changes, and the new look matches its cause.
- **One story object, one set object.** If the narration says one hole, the set has one hole. The caption names what is
  on screen.
- **Muted test:** with no sound and no captions, a viewer can say who wants what, what goes wrong and what fixed it. If
  a beat needs its caption, restage it.

---

## 15. Never

- Cut, dissolve, or flash to hide a join.
- Stop the camera; roll it; add handheld noise; overshoot a camera move.
- Bounce or elastic on built parts (a small pop may overshoot once to 1.1-1.2).
- Fade a part in or out.
- A title card, logo, greeting or end card.
- Lip sync or talking faces.
- Outlines on characters or props as a drawn style.
- Teaching graphics as flat screen overlays (number labels and captions excepted).
- A story fact carried by a face.
- More than two effects at once (three at the very most).
- A second sun, lamp flicker, vignette, a split-tone grade, depth-of-field blur.
- An action without its object in the hand; a person standing on air.

## 16. Checklist (look at stills before calling it done)

**Workflow**
- [ ] Clip-by-clip plan shown in chat and approved before building.
- [ ] Film shown for fixes without rendering; rendered only when asked, one render at a time.

**Format and camera**
- [ ] Variant chosen (A build hero / B person hero) and kept everywhere.
- [ ] Vertical 1080 x 1920, one take, no cut, film starts on frame 0.
- [ ] Section set facing the camera: ground line near 0.62, no front walls, centre of interest in the middle.
- [ ] Camera always moving; moves peak on problem and fix words with a symmetric ease and no overshoot; A orbits
      slowly between moves.
- [ ] Last frame's camera equals frame 0's camera; the closing view makes sense.

**Building and acting**
- [ ] Parts build with smoothstep on the fix verb, done just after the noun; repeated parts staggered, bottom to top.
- [ ] Nothing fades; failures are one physical move; the fix undoes the failure.
- [ ] People about 7 heads tall, flat-colour clothes, one constant hero outfit, no outlines, emotion in the body.
- [ ] Every action has its object in the hand; feet on something.

**Light, colour and surfaces**
- [ ] One sun from screen-left on the cut face; shadows about 0.36 and cooler; rooms lit through the open front.
- [ ] Soft whites, dark blacks, filmic shoulder, no vignette, no split tone.
- [ ] Two hue families; the hero greyer than its set; accents pale and small.
- [ ] Section face is one material; holes are the same material, only darker; no highlights on matte stuff.

**Effects, graphics and captions**
- [ ] Effects tied to their sentence, 1-2 at a time.
- [ ] Teaching graphics are 3D objects.
- [ ] Captions in the chosen style, on 1 f early, never covering the subject.
- [ ] Muted test passes.
