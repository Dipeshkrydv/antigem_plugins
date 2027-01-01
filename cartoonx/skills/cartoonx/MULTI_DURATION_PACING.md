# MULTI-DURATION PACING & SMOOTH V-ZOOM MOTION MATRIX (`3s | 4s | 10s | 15s`)

This specification defines exact narration word budgets, timestamp slicing, hybrid Video/Image allocation, and **Smooth V-Zoom / 2.5D Ken Burns** motion design so documentaries from 3 minutes to **30 minutes** feel effortlessly cinematic, natural, and gripping—never frantic, never robotic, and never boring.

---

## 1. The 4 Clip Generation Modes

| Mode | Clip Length | Hindi/Hinglish Words (`195 WPM`) | English Words (`160 WPM`) | Clips per 12 Min | Clips per 25 Min | Best Pacing Use Case |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`3s`** | `3.0s` | `9 – 11 words` | `7 – 9 words` | `240 beats` | `500 beats` | Pure CartoonX 3D hyper-retention, rapid cold opens, financial panics, countdown sequences |
| **`4s`** | `4.0s` | `12 – 14 words` | `10 – 11 words` | `180 beats` | `375 beats` | **Default Balanced Documentary** — natural breathing room for character actions & V-Zoom |
| **`10s`** | `10.0s` | `30 – 34 words` | `25 – 28 words` | `72 clips` *(with 3.3s sub-beats)* | `150 clips` | Extended Google Vids Veo Native continuous tracking shots, dialogues, and layered storytelling |
| **`15s`** | `15.0s` | `45 – 52 words` | `37 – 42 words` | `48 clips` *(with 3.75s sub-beats)* | `100 clips` | Master cinematic long takes (extended via `vids_frame_chain_plan` / `vids_frame_chain_plan`) + smooth multi-stage V-Zoom reframing |

---

## 2. Sub-Beat Detailing Rules (Anti-Static Guarantee for `10s` & `15s` Modes)

Leaving a viewer on a single unchanging visual for 10 or 15 seconds destroys retention. Therefore, every `10s` and `15s` beat MUST declare **internal sub-beats every 3.0–3.75 seconds**:

- **`10s` Clip Structure (3 Internal Sub-Beats)**:
  - `0.0s – 3.3s` (**Establish**): Wide/medium framing, subject enters or atmospheric layer drifts.
  - `3.3s – 6.7s` (**Develop**): Smooth camera push-in (`1.00x → 1.07x`) or subject turns toward key evidence/document.
  - `6.7s – 10.0s` (**Punch / Bridge**): Subtle focus shift, micro-expression change, or environmental cue leading cleanly into the next cut.
- **`15s` Clip Structure (4 Internal Sub-Beats)**:
  - `0.0s – 3.75s`: Establishing movement / environment reveal.
  - `3.75s – 7.50s`: Action progression / dialogue delivery or smooth V-Zoom into focal subject.
  - `7.50s – 11.25s`: Reaction beat / secondary focal point pan (`pan_x` / `pan_y` ease-in-out).
  - `11.25s – 15.0s`: Tension hold / atmospheric drift / J-cut audio lead-in to next scene.

---

## 3. Hybrid Video Model + Smooth V-Zoom Image Strategy (12–30 Min Engine)

To produce 12–30 minute documentaries that look premium without AI video morphing fatigue:

### Beat Asset Routing Rules
1. **Use Google Vids Veo Native Video (`vids_generate` / `vids_avatar_to_video`) (`hero_video` — ~55% of beats)** when the beat involves:
   - Active human motion (walking, entering a room, signing, arguing, fleeing).
   - Direct on-screen dialogue (requires natural lip-sync).
   - Crowds, protests, trading floors, moving convoys, rainstorms, or aerial flyovers.
   - Act 0 Cold Open (100% video preferred for first 30s) and Act 5 Climax (70%+ video).
2. **Use Google Vids 3D Image Engine (`vids_generate`) (`Google Vids 3D Image` -> `2.1` -> `Pro` -> `2 Lite`) + Smooth V-Zoom (`vzoom_image` — ~45% of beats, or 100% in `image_only`)** when the beat involves:
   - Documents, bank cheques, ledgers, contracts, newspaper front pages, classified files.
   - Illustrated geopolitical/city maps and financial flow diagrams.
   - Executive Portrait-Office tension holds and silent psychological realizations.
   - Atmospheric establishing buildings, empty corridors, or historical artifacts.
3. **Strict Anti-Monotony Interleaving**:
   - Max **3 consecutive** `vzoom_image` beats before inserting a `hero_video` beat.
   - Max **2 consecutive** character portrait beats before inserting an environment, map, insert, or wide shot.
   - Never apply the exact same V-Zoom direction twice in a row (alternate zoom-in → gentle lateral pan → slow zoom-out reveal → diagonal drift).

---

## 4. Natural Smooth V-Zoom & 2.5D Motion Library

Cheap linear zooms look jittery and robotic. Every `vzoom_image` beat uses **oversampled sub-pixel sinusoidal / cubic ease-in-out curves** (rendered at `2x` intermediate scale before downsampling to `1080p` in FFmpeg so pixel stepping is mathematically eliminated):

| Motion Profile ID | Visual Feel | Zoom Curve (`z`) | Pan Curve (`x`, `y`) | Best Shot Type |
| :--- | :--- | :--- | :--- | :--- |
| **`vzoom_in_smooth`** | Cinematic slow push-in (ease-in-out) | `1.00 → 1.12` via cosine ease `0.5*(1-cos(pi*t))` | Centered on rule-of-thirds focal point `(fx, fy)` | Facial tension, Portrait-Office, key reveal |
| **`vzoom_out_reveal`** | Dramatic pull-back revealing context | `1.14 → 1.00` via cosine ease | Pulls back smoothly from subject to full room/city | Twist reveal, isolation, Act endings |
| **`parallax_pan_lr`** | Smooth horizontal documentary glide | Constant `1.10` | `x: 0.15 → 0.85` eased smoothly | Wide street, trading floor, convoy, timeline wall |
| **`parallax_pan_rl`** | Reverse horizontal documentary glide | Constant `1.10` | `x: 0.85 → 0.15` eased smoothly | Alternating wide/crowd establishing shots |
| **`tilt_up_monument`** | Authoritative vertical rise | `1.08 → 1.12` | `y: 0.80 → 0.25` eased smoothly | Skyscrapers, RBI/Parliament/Bank facades |
| **`tilt_down_desk`** | Investigative drop onto evidence | `1.06 → 1.14` | `y: 0.20 → 0.78` eased smoothly | Top-down desk, cheques, ledgers, maps |
| **`subbeat_punch_zoom`** | Two-stage V-Zoom for `10s`/`15s` clips | Smooth `1.00→1.07` (first half) then gentle hold + `1.07→1.15` (second half) | Drifts gently toward secondary focal point | Long analytical or narrative image beats |
| **`micro_breathe_hold`** | Subtle living handheld documentary breath | `1.03 + 0.012*sin(pi*t)` | Micro-drift `±8px` sinusoidal | Quiet emotional beat or aftermath hold |

### Smoothness Physics Formula (Zero Jitter)
For normalized progress $p = \text{clamp}(n / N, 0, 1)$ where $n$ is frame index and $N$ is total clip frames:
$$E_{\text{smooth}}(p) = \frac{1 - \cos(\pi p)}{2}$$
- Velocity starts at `0`, accelerates smoothly through the middle of the beat, and decelerates cleanly to `0` right before the cut—eliminating the jarring "sudden stop" or robotic linear crawl that causes viewer fatigue.

---

## 5. Word-Level Timestamp Sync Rules (`sync_narration_ledger.py`)

1. **Zero Dropped / Paraphrased Words**: Every single word of the approved script is tokenized and mapped sequentially to beats. `qa_validator.py` verifies `joined_beat_words == original_script_words` with **100% exact equality**.
2. **Clause-Boundary Slicing**:
   - Prefer splitting at punctuation (`.`, `।`, `?`, `!`, `,`, `—`, `;`) within `±18%` of the target beat word budget so visual cuts land on natural breath pauses rather than mid-syllable.
3. **Real Audio Alignment Mode**:
   - When Whisper / Cartesia / ElevenLabs word-level timestamps (`vo_words.json`) are provided, `sync_narration_ledger.py` snaps every clip `start_sec` and `end_sec` directly to actual spoken word boundaries (`drift <= 0.12s`).
   - When estimating pre-TTS, it computes exact durations from calibrated WPM (`195 WPM` Hindi/Hinglish; `160 WPM` English) plus natural punctuation pauses (`+0.35s` period/danda, `+0.18s` comma, `+0.55s` act break).
4. **Lip-Sync Tagging**:
   - Any narration slice wrapped in dialogue quotes (`"..."`) or prefixed with `[DIALOGUE: CHAR_XX]` automatically sets `lip_sync: true` and routes the beat to `hero_video`.
   - All off-screen narrator beats set `lip_sync: false` with explicit prompt constraint: `"natural blinking and physical motion, mouth closed, NO lip movement"`.
