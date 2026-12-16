# Film-Level Cinematic Documentary & Crime Playbook (V4.1)

Exact copy-paste blueprints, 35mm prompt formulas, blur/FX specs, and 10–15 minute chapter architecture for crafting **feature-film / Netflix Original documentaries and crime thrillers** using `"style": "noir"` inside `2d-video-editing-studio`.

---

## 1. Universal Genre Matrix (Zero Channel Lock)

| Genre | Dominant 35mm Lighting & Accent | Priority Beats | Priority SFX |
| :--- | :--- | :--- | :--- |
| **True Crime / Heist / Mystery** | Single overhead tungsten / rain-wet sodium street + `#D7263D` red | `era_opener`, `camcorder_tape`, `dossier_glass`, `twist_reveal`, `verdict` | Sub-bass pulse, film burn, camera shutter, tension riser, deep boom |
| **Geopolitics / Espionage** | Tactical war-room cyan + `#F2A541` amber | `era_opener`, `cinematic_scene`, `dossier_glass`, `breaking_intel` | Radar ping, radio static, low drone, crisp mechanical lock |
| **History / Empires / War** | Warm 35mm tungsten + archival parchment shadows | `era_opener`, `cinematic_scene`, `witness_quote`, `verdict` | Paper turn, slow cello swell, distant clock tick |
| **Financial Scams / Collapse** | Dark bank vault / late-night trading floor + `#F2A541` gold | `era_opener`, `dossier_glass`, `breaking_intel`, `twist_reveal` | Vault latch, ticker pulse, dramatic impact hit |
| **Tech / Cyber / AI Thrillers** | Cold server-vault cyan + single amber LED rim | `camcorder_tape`, `dossier_glass`, `cinematic_scene`, `twist_reveal` | Data pulse, server hum, glitch cut, deep whoosh |
| **Psychology / Dark Biography** | Chiaroscuro silhouettes + stark rim light | `era_opener`, `cinematic_scene`, `twist_reveal`, `witness_quote`, `verdict` | Heartbeat sub-bass, glass shimmer, soft riser |

---

## 2. Exact Film-Level `EDIT.json` Blueprint (Matches the Approved Film-Level Demo 1:1!)

> Note: Running `python3 studio.py direct --project projects/<name> --style noir --aspect 16:9` generates this EXACT structure automatically! Use this blueprint whenever customizing or hand-polishing key beats.

```json
{
  "style": "noir",
  "aspect": "16:9",
  "fps": 24,
  "captions": "movie_sub",
  "scenes": [
    {
      "id": "01",
      "at": "@01",
      "layout": "era_card",
      "bg": "bg_s01_rain_street",
      "camera": "push_in",
      "transition": "cut",
      "fx": ["iris_spotlight", "light_leak"],
      "captions": false,
      "items": [
        {
          "type": "keyword",
          "text": "MUMBAI · NOVEMBER 1992",
          "box": "era_title",
          "slot": "title",
          "at": "0.15",
          "enter": "ae_glow_reveal",
          "light_sweep": true
        },
        {
          "type": "keyword",
          "text": "THE NIGHT THE VAULT OPENED",
          "box": "float_name",
          "slot": "label",
          "at": "0.75",
          "enter": "ae_slide_up",
          "glow": 0.35
        }
      ]
    },
    {
      "id": "02",
      "at": "@02",
      "layout": "cinematic_full",
      "bg": "bg_s02_corridor",
      "camera": "push_in",
      "transition": "film_burn",
      "fx": "camcorder_hud",
      "captions": true,
      "items": []
    },
    {
      "id": "03",
      "at": "@03",
      "layout": "intel_brief",
      "bg": "bg_s03_war_room",
      "camera": "drift",
      "transition": "smooth_zoom",
      "bg_blur": 13.0,
      "fx": "light_leak",
      "captions": true,
      "items": [
        {
          "type": "title",
          "text": "*$4.2B* VANISHED",
          "font": "noir_serif",
          "slot": "title",
          "at": "billion",
          "material": "silver-3d",
          "glow": 0.48,
          "glow_color": "#F2A541"
        },
        {
          "type": "asset",
          "name": "prop_exhibit_ledger",
          "slot": "right",
          "at": "ledger",
          "enter": "depth_focus",
          "match_bg": true
        }
      ]
    },
    {
      "id": "04",
      "at": "@04",
      "layout": "cinematic_full",
      "bg": "bg_s04_rain_exterior",
      "camera": "pan_right",
      "transition": "dip",
      "captions": true,
      "items": []
    },
    {
      "id": "05",
      "at": "@05",
      "layout": "interrogation",
      "bg": "bg_s05_interrogation_room",
      "camera": "push_in",
      "transition": "iris_wipe",
      "fx": ["iris_spotlight", "light_leak"],
      "bg_blur": 14.0,
      "captions": true,
      "items": [
        {
          "type": "photo",
          "src": "CHAR_01",
          "slot": "center",
          "frame": "cinema_plate",
          "caption": "THE ARCHITECT",
          "at": "architect",
          "enter": "depth_focus",
          "match_bg": true
        }
      ]
    },
    {
      "id": "06",
      "at": "@06",
      "layout": "redacted_statement",
      "bg": "bg_s06_empty_vault",
      "camera": "still",
      "transition": "dip",
      "bg_blur": 13.0,
      "fx": "iris_spotlight",
      "captions": false,
      "items": [
        {
          "type": "redact",
          "text": "THE FILE WAS NEVER CLOSED",
          "slot": "title",
          "reveal": "closed"
        }
      ]
    }
  ]
}
```

---

## 3. Exact 35mm Nano Banana 3 Prompt Formulas (Zero Cartoon Leaks!)

### A. Phase-1 `STYLE_REF` Master Color-Grade Plate (Google Flow)
```text
Photorealistic 35mm anamorphic feature-film documentary master frame establishing the exact chiaroscuro color grade for [TOPIC]: deep crushed obsidian shadows, cold desaturated teal-blue lowlights, warm practical amber tungsten highlights, subtle volumetric haze, authentic 35mm Kodak film grain, balanced wide cinematic framing, zero text, zero captions, zero cartoon or illustration artifacts.
```

### B. Phase-1 `CHAR_01` Central Figure Portrait (Google Flow · `3:4` · Doubles as `cinema_plate`!)
```text
Single dramatic 35mm anamorphic chiaroscuro close-up portrait of [AGE/IDENTITY/EXACT WARDROBE], front three-quarter view emerging from deep obsidian shadow, single hard overhead practical tungsten light with cold cyan rim falloff, authentic 35mm film grain, razor-sharp eyes, single portrait frame only (never a multi-panel grid or turnaround sheet), no text, no border, no cartoon.
```

### C. Voiceover-Literal Full-Bleed 35mm Scene Plate (Google Flow · `ref: STYLE_REF[,LOC_XX][,CHAR_01]`)
```text
Photorealistic 35mm anamorphic feature-film documentary still ([WIDE ESTABLISHING / 50MM MEDIUM CLOSE-UP / LOW-ANGLE OVER-THE-SHOULDER / HIGH-ANGLE SURVEILLANCE]), directly depicting: [EXACT SPOKEN VOICEOVER MOMENT], set in [RECURRING LOCATION], illuminated by a single hard practical light source ([PRACTICAL LIGHT]), deep crushed obsidian shadows with desaturated teal lowlights and warm amber highlights, subtle volumetric haze, 35mm Kodak film grain, dark uncluttered negative space on the [left/upper] third, zero text, zero UI, zero cartoon.
```

### D. Foreground Forensic Cutout Prop (Anti-Gravity Nano Banana 3 Loop · `1:1` · `#FF00FF` → `core/key.py`)
```text
Isolated photoreal museum-archive forensic evidence photograph of [SINGLE VOICEOVER-MATCHED OBJECT e.g. weathered dark-leather ledger bound with twine and crimson wax seal], crisp directional tungsten rim lighting matching STYLE_REF, authentic tactile surface micro-detail, centered cleanly on flat solid #FF00FF magenta background, zero cast shadow on background, zero text, zero cartoon outline.
```

---

## 4. 10–15 Minute Long-Form Chapter Recipe (Anti-Dropoff Pacing Blueprint)

When building a **10–15 minute** documentary (1,400–2,400 spoken words, 100–190 lines):
1. **Break into 5–6 Chapters (2–3 minutes each):**
   - **Chapter 1 (`00:00–02:30`):** Cold Open (`era_card`, `captions: false`) → Immediate crisis footage (`cinematic_full` + `camcorder_hud`) → First shocking number (`intel_brief`, `bg_blur: 13.0`) → Open Loop question.
   - **Chapter 2 (`02:30–05:00`):** `era_card` (`CHAPTER II · THE ARCHITECT`, `captions: false`) → Pure 35mm world-building (`cinematic_full` x3) → Suspect reveal (`interrogation`, `bg_blur: 14.0`, `cinema_plate` `CHAR_01`).
   - **Chapter 3 (`05:00–08:00`):** `era_card` (`CHAPTER III · THE HIDDEN TRAIL`, `captions: false`) → Escalating clues alternating 2–3 pure film shots with 1 `intel_brief` (`bg_blur: 13.0`) + forensic cutouts.
   - **Chapter 4 (`08:00–11:00`):** `era_card` (`CHAPTER IV · THE BREAKING POINT`, `captions: false`) → **Signature 65% Twist** (`interrogation`, `bg_blur: 14.0`, `iris_wipe`, `iris_spotlight`, `light_leak`).
   - **Chapter 5 (`11:00–13:30`):** `era_card` (`CHAPTER V · THE FALLOUT`, `captions: false`) → Surveillance proof (`camcorder_hud`), testimony (`witness_quote`, `captions: false`), high-tension confrontation.
   - **Chapter 6 (`13:30–15:00`):** Closing revelations → Final `redacted_statement` Verdict (`bg_blur: 13.0`, `captions: false`) resolving the opening loop.
2. **Never Burn 200 Unlinked Prompts:** Lock `STYLE_REF` + `CHAR_01` + `LOC_01..LOC_06` first, use Smart Hybrid routing (`--route hybrid`), and render via `studio.py split --part-sec 120 --render` + `studio.py join --out master.mp4` for flat `<180 MB` mobile RAM!
