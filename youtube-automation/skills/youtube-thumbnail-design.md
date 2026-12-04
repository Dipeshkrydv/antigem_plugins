---
name: youtube-thumbnail-design
description: "Human Creator & Documentary YouTube Thumbnail Art-Direction System: genuine 35mm photography & Vox/editorial collage prompting (zero AI-slop, zero fake UI dashboards, zero Canva promo pills), clean_artwork + local DIN/Impact/Baloo 2 <2MB typography compositor (scripts/render_thumbnail.py), 0.3s mobile feed legibility checks (scripts/analyze_thumbnail.py), and Google Flow Standard Mode A/B workflows."
---

# YouTube Thumbnail Art-Direction & Packaging System

> **Core Standard**: Every thumbnail produced by `youtube-automation` must look like it was shot and designed by a **top-tier YouTube creator's human creative director** (Johnny Harris, Vox, Veritasium, MKBHD, Fern, Ali Abdaal) — **never** an AI-generated stock template.

---

## 1. Why AI Thumbnails Look Unprofessional (Strict Ban List)

Never let generated prompts or finished artwork commit any of these 6 amateur "AI-thumbnail" mistakes:
1. **Fake Monitor / Phone Screen Text**: Asking Flow to draw *"a dashboard showing metrics"* or *"workflow charts"* produces garbled alien text. Keep screens turned slightly away, softly out of focus, or replaced by a clear physical prop.
2. **Cheesy Double Promo Pills**: Never cram both a headline AND a secondary pill tag like `"FULL GUIDE"`, `"AUTOPILOT"`, `"PRO SYSTEM"`, or `"2026"` into the artwork. Leave `subtitle` empty unless the caller explicitly wants a tiny tag.
3. **Title Repetition**: The thumbnail hook must **complement** the video title with tension (`"IT BROKE."`, `"ONE FIX"`, `"$0 COST"`, `"99% MISS"`, `"NO ONE KNEW"`), never repeat the same 4 words as the YouTube title.
4. **AI Prompt Buzzword Bloat**: Avoid fake prompt filler like `"High-CTR"`, `"frosted metric card"`, `"tactile real-world textures"`, `"gentle softbox gradient falloff"`, or `"clean negative space for legibility"`. Describe a real physical moment, camera lens, practical light, and real materials instead.
5. **Plastic CGI Clichés**: Strictly forbid glowing crystal brains, neon sci-fi rings, floating holographic interfaces, robot hands, lightning bolts, and airbrushed symmetrical O-face cutouts.
6. **Over-Stuffed Scenes**: Keep **2–3 focal elements maximum** (`Subject / Expression` + `One Symbolic Prop` + `Quiet Dark/Light Open Third`).

---

## 2. Two Production Workflows (Pick Hybrid Clean-Artwork First!)

### Workflow A — Gold Standard (Recommended: Zero Garbled AI Text)
1. **Generate Clean Artwork Only** (`text_mode: "clean_artwork"` or `no_text: true`):
   ```json
   deepx_yt_generate_thumbnail {
     "topic": "Why Our YouTube Views Stopped Overnight",
     "visual_scene": "Tired filmmaker sitting beside a real cinema camera in a dim evening room staring at a single torn red note, open shadowy wall on the left",
     "style_mode": "realistic",
     "archetype": "swiss_youtube_growth",
     "text_mode": "clean_artwork",
     "no_text": true,
     "aspect_ratio": "16:9"
   }
   ```
   Wait with `deepx_job_status { job_id, wait_seconds: 30 }`. Flow outputs an **uncluttered photograph/collage with ZERO AI-mangled letters**.

2. **Composite Razor-Sharp Typography (`scripts/render_thumbnail.py`)**:
   Layer crisp `DIN Condensed Bold` / `Impact` / `Montserrat` / `Baloo 2` (for Hindi/Devanagari) display lettering onto the open left/top third with natural directional shading and `< 1.85 MB` JPEG export:
   ```sh
   python3 ~/extensions/youtube-automation/scripts/render_thumbnail.py \
     --image "<flow_image_path>" \
     --text "IT STOPPED." \
     --aspect 16:9 \
     --position top_left \
     --accent-color red \
     --out ~/yt-thumbs/final_thumb.jpg
   ```
   You can also pull a real frame directly from the user's edited video with `--video "<video_path>" --at 4.5`!

3. **Mobile Feed Audit (`scripts/analyze_thumbnail.py`)**:
   Verify `< 2 MB`, luminance contrast (`contrast_stddev >= 45`), and visually inspect the `120x68` / `246x138` mobile previews before uploading:
   ```sh
   python3 ~/extensions/youtube-automation/scripts/analyze_thumbnail.py ~/yt-thumbs/final_thumb.jpg
   ```

### Workflow B — Direct Single-Pass Flow Generation (`text_mode: "minimal_text"`)
When rendering text inside Flow directly (e.g. A/B concept exploration):
- Pass a **`1–3` word** curiosity hook (`title_hook`: `"IT BROKE."`, `"ONE FIX"`, `"THE TRAP"`) — never 4+ word sentences.
- Keep `subtitle` blank (`""`).
- Push the hero subject onto the **right third** so the left third holds clean matte flat typography cleanly above the dark bottom-right timestamp corner.

---

## 3. Style Modes (`style_mode`) & Story Archetypes (`archetype`)

| `style_mode` | Visual Look | Best For |
|---|---|---|
| `realistic` *(default)* | Kodak Portra 400 / Sony FX3 35mm documentary still, natural skin & fabric detail, practical lighting, honest grain | Creator growth, tech/hardware, psychology, coding stories, reviews |
| `documentary` | Leica 35mm archival tabletop & investigative lighting, warm reading lamp vs deep charcoal shadows | True crime, geopolitics, business scandals, history dossiers |
| `illustration` | Authentic Vox / NYT cut-paper collage on `#F4ECE1` cream cardstock, B&W halftone + one saturated flat shape | Explainers, economics, policy, data stories |
| `anime` | 1990s theatrical painted cel still, clean ink & gouache background, zero sparkling digital clutter | Storytelling, animated essays, gaming narratives |

### 11 Archetypes (Use Concrete Subject Tension, Not Generic Desks!)
1. **`swiss_youtube_growth`** — Right-third creator/prop tension + bold left-third space & crimson marker highlight (Creator Growth, Essays).
2. **`split_before_after`** — Honest 50/50 split with straight white center divider: overcast failure left vs sunlit calm outcome right (Tutorials, Fixes, Lifestyle Audits).
3. **`dual_exposure_portrait`** — Candid 85mm expression portrait over quiet monochrome silver-gelatin documentary backdrop (Biography, Interviews, Mindset).
4. **`spatial_typography_3d`** — Iconic real hero prop anchored firmly in front of oversized flat matte wall lettering (Bold Claims, Commentary).
5. **`dark_pro_ui_showcase`** *(alias `dark_neon_saas_dashboard`)* — Dark-mode hardware/hands in warm tungsten lamp glow with laptop/screen turned off-axis in shallow bokeh (no fake UI widgets!).
6. **`isometric_tech_cutaway`** — Clean overhead shop photography of real disassembled metal/wire hardware on slate cutting mat (Hardware Teardowns, Engineering).
7. **`tactile_workspace`** — Candid over-the-shoulder creator desk POV with practical light & real lens/mic (Behind-The-Scenes, Dev Logs).
8. **`classical_fusion`** — Investigative manila evidence file, vintage silver print & red grease-pencil circle under single reading lamp (History, True Crime, Mysteries).
9. **`surreal_metaphor`** — Physical tabletop visual metaphor shot like a real studio still-life (brass scale with torn bills, heavy padlock, burning match) (Finance, Essays).
10. **`kinetic_blueprint`** — True Vox cut-paper collage: B&W halftone subject clipped over solid flat vermilion/cobalt circle on cream graph paper (Systems, Journalism).
11. **`minimalist_monolith`** — 85mm macro isolation of ONE iconic real physical object sculpted out of deep dark obsidian shadow (Flagship Reviews, Deep Dives).

---

## 4. Niche Prompt Recipes (Human Art Direction Examples)

- **Coding / Automation Fix** *(never show messy AI terminal screenshots!)*:
  `topic`: `"Why Your Python Bot Keeps Crashing"` -> `text_mode: "clean_artwork"`, `title_hook: "IT BROKE."`, `visual_scene`: `"Over-the-shoulder photograph of a tired developer looking at an analog brass stopwatch beside an out-of-focus dark laptop monitor glowing softly warm on the right half"`
- **Finance / Business Trap**:
  `archetype: "surreal_metaphor"`, `style_mode: "documentary"`, `title_hook: "THE TRAP"`, `visual_scene`: `"Heavy brass balance scale on dark walnut tipped sharply down by worn bills against one small gold bar under warm overhead reading lamp"`
- **Hindi / Hinglish Documentary (`render_thumbnail.py` with `Baloo 2`!)**:
  Generate clean no-text dramatic scene with `style_mode: "documentary", no_text: true`, then run:
  ```sh
  python3 ~/extensions/youtube-automation/scripts/render_thumbnail.py \
    --image "<flow_image_path>" --text "असली सच" --aspect 16:9 --accent-color amber
  ```
- **`9:16` Shorts Cover**:
  Keep `aspect_ratio: "9:16"`, center subject in middle 60% vertical band, and render `1–2` words in `top_center` (`--aspect 9:16 --position top_center`) away from bottom captions and buttons.

---

## 5. Prompt Library Access (`yt_meigen_*`, Prompting Only)
- Search `1,309` reference compositions: `yt_meigen_library_search { "query": "documentary portrait", "sort": "likes", "limit": 20 }`
- Generate batches cleanly with `text_mode: "clean_artwork"` (`no_text: true`) or `minimal_text`: `yt_meigen_generate_library { "category": "youtube_thumbnail", "style_mode": "realistic", "offset": 0, "count": 20 }`
- **Rule**: Keep generation strictly on **DeepX Google Flow Standard Mode** (`generation_mode: "standard"`). Never call external `meigen` media generation tools.
