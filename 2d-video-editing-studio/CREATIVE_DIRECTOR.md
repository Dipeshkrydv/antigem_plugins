# CREATIVE_DIRECTOR.md — Global Zero-Repetition Anti-Boring Law & Design Variety (V4.6 / v4.6.0)

> Read this before writing any `EDIT.json` or `SHOTS.json`. It turns repetitive, template-looking edits into
> fresh, non-boring cinema across **all 6 official trained styles** (`finance`, `vox`, `stickman`, `noir`, `doodle`, `arcade`).
> The engine enforces these laws automatically (`core/engine/variety.py`, `core/story_director.py`, `core/auto_edit.py`)
> and gates violations in `core/engine/render.py` (`ANTI-REPETITION VIOLATION` & `VOX QUALITY VIOLATION`).

---

## 1. The Problems V4.6 Fixes Permanently

| What viewers hated in cheap AI videos | Why it kills retention | V4.6 Hard Engine Fix |
|---|---|---|
| Same transition (`fade` or `whip_paper`) 4 times in a row — or A→B→A ping-pong | Brain predicts every cut and tunes out within 15 seconds | **Zero back-to-back transitions + zero A→B→A ping-pong** (`ANTI-REPETITION VIOLATION` gate) |
| Same camera move (`push_in` zoom-pumping or identical 3D dolly) on every scene | Feels robotic, seasick, and repetitive | **Zero back-to-back camera moves + 6 rotating 3D diorama camera paths** |
| Same layout, hero side (`x: +0.24`), or entrance (`pop`) repeated back-to-back | Looks like an auto-generated PowerPoint template | **Alternating hero sides + zero back-to-back layouts or item entrances** |
| Lone floating cutouts in empty white/black voids or boxy `rembg`/Apple Vision chopped portraits | Screams cheap amateur collage instead of broadcast documentary | **Vox V4.6/V5.1 Full-World 3D Diorama Law + Nano Banana 3 Transparent Portrait Law (`studio.py consistency`)** |
| Same red rubber stamp (`CASE CLOSED`, `VERIFIED`, `UNSOLVED`) slammed 5–6 times | A motif repeated that often stops meaning "important" and starts meaning "template" | **Strict per-video motif budgets** (`rubber` max 2, gap ≥ 3; `seal` 1; `tape`/`scrawl`/`tab` 3) |
| Hard-edged / clipped sticker shadows or 30px unreadable tags | Looks pasted-on and fails mobile readability | **Dual grounded contact + ambient shadows (`cinema_blend`) & mobile-safe typography** |

---

## 2. The Global Zero-Repetition Anti-Boring Law (ALL 6 Styles — Hard Gate)

Every scene transition, camera trajectory, layout, hero placement side, and item entrance is checked by `variety.py` and gated by **`ANTI-REPETITION VIOLATION`** in `render.py` (`studio.py check` / `render`):

1. **ZERO Back-to-Back Transitions (No `A → A` AND No `A → B → A` Ping-Pong):**
   - Two consecutive scenes MUST NEVER share the same `transition`.
   - Do NOT bounce `whip_paper → smooth_zoom → whip_paper` (`A → B → A`). Rotate cleanly across at least 3–4 transitions in the style's optical vocabulary.
2. **ZERO Back-to-Back Camera Moves or 3D Diorama Camera Trajectories:**
   - Two consecutive scenes MUST NEVER use the same 2D camera move (`push_in`, `drift`, `dolly_drift`, `breath`, `punch_react`, `depth25d`, `tilt_3d` — zero zoom-pumping cuts!).
   - In **`vox` / `box` `diorama_3d`**, rotate across all **6 distinct 3D camera moves** so every 3–4s world moves differently:
     1. `dolly_in` — forward pinhole push toward the towering monument & hero
     2. `yaw_orbit` — gentle horizontal orbital arc showing true multi-plane parallax
     3. `road_pan` — lateral tracking glide across the scrolling perspective road plane (`ground_plane: "auto"`)
     4. `pull_reveal` — dramatic pull-back revealing the full world & foreground foliage frame
     5. `low_sweep` — low-angle heroic sweep up toward monuments & vehicles
     6. `horizon_drift` — wide atmospheric drift across misted horizons & clouds
3. **ZERO Back-to-Back Layouts & Alternating Hero Placement Sides:**
   - Never stack identical layouts consecutively (e.g. `hero → hero` or `split → split`).
   - Alternate hero focal sides across neighboring scenes (`hero_right` ↔ `hero_left` / `x: +0.24` ↔ `-0.24`) so the viewer's eye stays actively engaged.
4. **ZERO Back-to-Back Item Entrance Animations:**
   - Never repeat the same item `enter` animation consecutively across scenes or major beats. Rotate through `blur_focus`, `rise`, `pop`, `drop`, `slide`, `slide_l`, `snap`, `fade`, `punch_zoom`, `glitch_snap`.

---

## 3. Complete 6-Style Transition, Camera & Entrance Matrix (V4.6)

| Style | Transition Pool (No `A→A`, No `A→B→A`) | Camera Vocabulary (No Repeats) | Signature Entrances | Emphasis Priority |
|---|---|---|---|---|
| **`finance`** *(V4.4 Hybrid)* | `whip_paper`, `smooth_zoom`, `luma_wipe`, `smooth_glide`, `iris_reveal`, `fade` | `dolly_drift`, `push_in`, `drift`, `depth25d`, `punch_react` | `blur_focus`, `ae_slide_up`, `ae_scale_blur`, `rise`, `slide` | `tab` → `tape` → `rubber` → `seal` → `scrawl` |
| **`vox`** *(V4.6/V5.1 3D Diorama)* | `whip_paper`, `paper_slide`, `smooth_zoom`, `luma_wipe`, `smooth_glide`, `fade` | **6 `diorama_3d` paths:** `dolly_in`, `yaw_orbit`, `road_pan`, `pull_reveal`, `low_sweep`, `horizon_drift` | `blur_focus`, `slide`, `rise`, `slide_l`, `fade` | `tape` → `tab` → `scrawl` → `rubber` → `seal` |
| **`stickman`** *(V4.5 Hybrid)* | `whip_paper`, `paper_slide`, `smooth_zoom`, `smooth_glide`, `slide` | `breath`, `dolly_drift`, `punch_react`, `drift`, `push_in` | `squash_pop`, `crash_in`, `rise`, `pop`, `slide_l` | `scrawl` → `tape` → `tab` → `seal` → `rubber` |
| **`noir`** *(V4.2 Pure 35mm)* | `film_burn`, `dip`, `iris`, `fade`, `smooth_zoom`, `luma_wipe` | `depth25d`, `tilt_3d`, `drift`, `dolly_drift`, `push_in` *(zero zoom-pumping!)* | `blur_focus`, `fade`, `rise`, `slide` *(start / rare mid / end only)* | `rubber` → `tab` → `tape` → `seal` → `scrawl` |
| **`doodle`** *(V5.1 Broadcast)* | `whip_paper`, `paper_slide`, `swish_wipe`, `smooth_zoom`, `fade` | `float`, `dolly_drift`, `drift`, `breath`, `push_in` | `sketch_draw`, `blur_reveal`, `rise`, `pop`, `slide` | `scrawl` → `tape` → `tab` → `seal` → `rubber` |
| **`arcade`** *(16-Bit + VHS)* | `pixel_dissolve`, `iris`, `slide`, `whip`, `flash` | `punch_react`, `drift`, `push_in`, `dolly_drift`, `breath` | `glitch_snap`, `snap`, `pop`, `drop`, `punch_zoom` | `seal` → `stamp` → `rubber` → `tape` → `scrawl` |

---

## 4. V4.6 Style-Specific Quality & Anti-Clutter Gates

### A. Vox / Box 3-Mode Full-World 3D Diorama (`VOX QUALITY VIOLATION` Gate)
- **Every scene MUST be a full-bleed multi-plane `diorama_3d` world** (`vox_white`, `vox_mix`, `vox_dark`) with `ground_plane: "auto"` perspective scrolling land/road, **towering monuments** (`h: 0.82–0.86`, `y: 0.90`), **real-scale grounded road vehicles** (`h: 0.28–0.32`, `y: 0.92`, `auto_wheel: true`, dual tire-contact occlusion shadows, smoky window keying), **flush Rule-of-Thirds portraits** (`y: 1.00`, `h: 0.58–0.62`, `x: ±0.24`), drifting clouds + misted `tile_x` horizon, bokeh foreground foliage (`z: 1.48`), max ONE auto-fit non-clipping Z-sandwiched gold year (`accent2`), `"captions": "vox_pill"`, and `"cue_lead": 0.0`.
- **STRICTLY FORBIDDEN:** Lone floating cutouts in empty white/black voids, toy-sized monuments dwarfed by giant cars, yellow/red `arch_orb` rings, dotted `light_cone` triangles, cropped `paper_fade` sky boxes, `torn` chin strips, white `"captions": "box"` plates on dark scenes, and pink/magenta unkeyed car windows.
- **Nano Banana 3 Transparent Portrait Law (`studio.py consistency`):** NEVER use Apple Silicon / Vision / `rembg` cuts on raw cropped web photos. Flagged `BOXY_CHOPPED_CUTOUT`, `MAGENTA_BLEED`, and `JAGGED_HALO_CUTOUT` cutouts MUST be regenerated in **Google Flow Nano Banana 3** (full torso, BOTH shoulders uncropped, flat `#FF00FF` magenta) and keyed with `core/key.py`.

### B. Noir V4.2 Pure Image-First 35mm Cinema
- **80–85% pure edge-to-edge 35mm imagery** (`items: []`, `letterbox: 0.0`).
- Clean typography ONLY at Start/Chapters, rare middle highlights (`>= 5` scenes apart, gentle `bg_blur: 7.5`), and theatrical closing title — **ZERO black redaction bars, ZERO white Polaroids, ZERO clutter boxes**.

---

## 5. Per-Video Design Motif Budgets

Repetition is allowed only as a deliberate *system* (chapter tags, consistent captions), never as a crutch:

| Motif | Max Per Video | Notes |
|---|---|---|
| `rubber` stamp (slam + shake) | **2**, at least 3 scenes apart | Loudest hit. Save for the major reveal and the final verdict |
| `seal` (oval notary seal) | **1** | Official / legal / sealed beats |
| `tape` (label tape strip) | **3** | Warnings, `"NO BREAK-IN"`, facts that interrupt |
| `scrawl` (handwritten word + pen loop) | **3** | Editorial circling on paper / doodle / stickman styles |
| `tab` (manila index tab) | **3** | Archival facts, dates, file references |
| `burst` doodle / accent ticks | **2**, at least 3 scenes apart | Radiating action ticks — never blanketed |
| `circle` / `underline` doodle accent | **2** | Hand-drawn marker loop or squiggle |
| Same keyword box design | **Never twice in a row** | Engine rotates the style's `boxes` |
| Same transition / camera / layout / entrance | **Never back-to-back** | Auto-enforced by `variety.py` + `ANTI-REPETITION VIOLATION` gate |

### Pick Emphasis by Meaning
| Narration beat | Best emphasis |
|---|---|
| Verdict / major reveal (`"UNSOLVED"`, `"GUILTY"`) | `rubber` stamp (max 2) or clean theatrical title |
| Official status (`"SEALED"`, `"APPROVED"`) | `seal` |
| Warning / interruption (`"NO BREAK-IN"`, `"DANGER"`) | `tape` |
| Core explainer takeaway (`"7 रंग"`, `"Zone 2"`) | `scrawl`, `keyword` marker, or `counter` |
| Record / archive / date (`"FILE 2018"`, `"1998"`) | `tab`, `kicker`, or Z-sandwiched gold `bigtext` (`vox`) |
| Number / growth / comparison | `odometer`, `counter`, `spline_chart`, `bar_chart`, `calc_card` — never a stamp |

---

## 6. How the Engine Enforces & Reports Variety

`python3 studio.py check` runs both the variety guardian and quality gates:

```text
design variety: emphasis rubber 2/2, seal 1/1, tape 1/3, scrawl 1/3, tab 1/3 · kickers 3 designs · transitions 5 kinds (0 back-to-back, 0 A-B-A) · cameras 6 kinds
   ↻ scene 02: stamp 'VERIFIED' re-designed as tab (rubber-stamp budget / no repeats)
   ✓ ANTI-REPETITION CHECK PASS (0 transition/camera/layout/entrance repeats)
```

* A `stamp` item WITHOUT `"design"` lets the engine pick the next on-genre family automatically.
* Kickers rotate through the style's tag designs (`bar`, `chip`, `bracket`, `rule`, `index`, `cinema_clean`).
* `"variety": {"auto": false}` at the top of `EDIT.json` switches automatic re-design to report-only mode; `"variety": {"budget": {"rubber": 1}}` tightens any budget.

---

## 7. Director's Pre-Scene Checklist (Every Single Scene)

1. **What is the ONE idea of this scene?** Everything on screen serves that beat.
2. **What did the previous TWO scenes do?** Check `transition`, `camera` (or `diorama_3d.move`), `layout`, `hero_side`, and `enter` — pick fresh ones (zero `A→A`, zero `A→B→A`).
3. **Which visual beat fits the spoken words?** Full-world 3D diorama, 2D cartoon story plate, animated chart/odometer, split comparison, multi-character moment (`studio.py character` / `CAST.json`), or pure full-bleed 35mm silence.
4. **Are cutouts & shadows physical?** Seamless `cinema_blend` optical light-wrap + dual grounded contact shadows — NEVER raw cropped web-photo cutouts (`studio.py consistency` must report 0 `BOXY_CHOPPED_CUTOUT` / `MAGENTA_BLEED` / `JAGGED_HALO_CUTOUT`).
5. **Where does the eye go 1st → 2nd → 3rd?** Focal subject → concise headline/number → subtle accent. Never three elements fighting for attention.

---

## 8. Before → After (Same Narration, Zero-Repetition V4.6 Craft)

Before (repetitive template — fails `ANTI-REPETITION VIOLATION`):
```json
{"layout": "hero", "camera": "push_in", "transition": "fade", "items": [{"type": "kicker", "text": "CASE FILE"}, {"type": "title", "text": "दरवाज़ा खुला था", "enter": "pop"}, {"type": "asset", "name": "door"}, {"type": "stamp", "text": "NO BREAK-IN"}]}
{"layout": "hero", "camera": "push_in", "transition": "fade", "items": [{"type": "kicker", "text": "CASE FILE"}, {"type": "title", "text": "11 लाशें", "enter": "pop"}, {"type": "asset", "name": "mesh"}, {"type": "stamp", "text": "MASS CASUALTY"}]}
```

After (V4.6 Zero-Repetition — distinct layouts, non-repeating cameras, distinct transitions, varied entrances & earned motifs):
```json
{"layout": "hero", "camera": "depth25d", "transition": "cut", "items": [{"type": "kicker", "text": "SANT NAGAR // HOUSE NO. 137"}, {"type": "title", "text": "दरवाज़ा *खुला* था", "enter": "blur_focus"}, {"type": "asset", "name": "door", "slot": "right"}, {"type": "stamp", "text": "NO BREAK-IN", "design": "tape"}]}
{"layout": "focus", "camera": "tilt_3d", "transition": "film_burn", "items": [{"type": "kicker", "text": "THE INNER HALL"}, {"type": "photo", "src": "mesh", "slot": "center", "enter": "rise"}, {"type": "counter", "from": 0, "to": 11, "slot": "r1"}, {"type": "callout", "text": "लोहे का जाल", "point": [0.5, 0.3], "slot": "l1"}]}
{"layout": "split", "camera": "dolly_drift", "transition": "luma_wipe", "items": [{"type": "title", "text": "हर रात का *हिसाब*", "enter": "slide"}, {"type": "asset", "name": "diary", "slot": "left"}, {"type": "asset", "name": "CHAR_01", "slot": "right", "enter": "slide_l"}]}
```
