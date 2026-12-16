# Universal Cinematic, Documentary & Crime Playbook

Complete step-by-step production playbook for crafting **high-retention, agency-grade cinematic documentaries, true crime thrillers, geopolitical dossiers, historical dramas, and investigative explainers** using `"style": "noir"` inside `2d-video-editing-studio`.

---

## 1. Universal 14-Genre Preset Matrix (Zero Channel Lock)

Pick the genre that matches the user's topic to tune pacing, lighting, BGM mood, and recipe emphasis:

| Genre | Dominant Lighting & Palette Accent | Signature Recipes | Priority SFX |
| :--- | :--- | :--- | :--- |
| **True Crime / Mystery** | Hard desk lamp / rain-wet alley + `#D7263D` red | `cold_open`, `evidence_board`, `camcorder_tape`, `twist_reveal` | Camera shutter, low drone, redaction whoosh, deep boom |
| **Geopolitics / Espionage** | Tactical war-room cyan + `#F2A541` amber | `era_opener`, `dossier_glass`, `breaking_intel`, `cctv_grid` | Radar ping, typing clack, tension riser, film burn |
| **History / Ancient & Modern** | Warm 35mm tungsten + parchment archive | `era_opener`, `witness_quote`, `case_number`, `verdict` | Paper flip, orchestral swell, clock tick |
| **Finance / Scams / Business** | Dark trading floor / high-contrast vault + amber gold | `breaking_intel`, `dossier_glass`, `two_suspects`, `case_number` | Cash/vault latch, ticker chime, dramatic slam |
| **Psychology / Dark Mind** | Chiaroscuro silhouette + stark rim light | `era_opener`, `prime_suspect`, `twist_reveal`, `verdict` | Heartbeat sub-bass, glass shimmer, soft riser |
| **Tech / AI / Cyber** | Cold server-room blue + sharp optical glass | `dossier_glass`, `breaking_intel`, `cctv_grid`, `camcorder_tape` | Data pulse, crisp UI lock, deep whoosh |
| **Biography / Rise & Fall** | Anamorphic hero portraits + warm nostalgia | `era_opener`, `prime_suspect`, `witness_quote`, `verdict` | Film projector click, emotional swell |

---

## 2. Prompt Formulas for Google Flow (`SHOTS.json`)

Every prompt must specify **Shot Size + Lens + Angle + Single Practical Light Source + Negative Space**. Never use vague words like "cool", "epic", or "cinematic" alone.

### Full-Bleed Scene Prompt Formula
```text
35mm anamorphic film still, [SHOT_SIZE e.g. wide establishing shot / tense medium close-up], [SUBJECT & EXACT ACTION], illuminated by a single hard practical light source ([LIGHT e.g. flickering overhead interrogation bulb / warm sodium streetlamp in rain / glowing war-room monitor]), deep crushed shadows with desaturated teal-blue lowlights and warm amber highlights, subtle volumetric haze, heavy 35mm film grain, pitch-dark negative space on the [left/upper] third for typography, ultra sharp focus on subject, photoreal prestige documentary cinematography, no text, no watermark.
```

### Forensic Cutout Asset Prompt Formula (Keyed on `#FF00FF`)
```text
Isolated museum-archive forensic evidence photograph of [SINGLE OBJECT e.g. weathered leather ledger with red wax seal / vintage silver revolver / folded top-secret dossier folder], crisp directional studio rim lighting, sharp realistic textures, centered cleanly on flat solid #FF00FF magenta background, zero cast shadow on background, no text, no border.
```

---

## 3. Crazy-Creative `EDIT.json` Sequence Blueprint

Copy and adapt this 5-scene high-retention opening + twist + verdict structure (works in both `16:9` and `9:16`):

```json
{
  "style": "noir",
  "aspect": "16:9",
  "captions": "movie_sub",
  "scenes": [
    {
      "id": "01_era_cold_open",
      "at": "0.0",
      "layout": "era_card",
      "bg": "sc01_rain_alley",
      "camera": "push_in",
      "transition": "cut",
      "fx": "iris_spotlight",
      "captions": false,
      "items": [
        {"type": "keyword", "text": "MUMBAI · NOVEMBER 1992", "box": "era_title", "slot": "title", "at": "0.15", "enter": "cinema_track"},
        {"type": "keyword", "text": "THE NIGHT THE VAULT OPENED", "box": "float_name", "slot": "label", "at": "0.85", "enter": "mask_rise"}
      ]
    },
    {
      "id": "02_camcorder_proof",
      "at": "3.0",
      "layout": "cinematic_full",
      "bg": "sc02_security_corridor",
      "camera": "push_in",
      "transition": "film_burn",
      "fx": "camcorder_hud",
      "captions": true,
      "items": []
    },
    {
      "id": "03_rack_focus_highlight",
      "at": "5.8",
      "layout": "intel_brief",
      "bg": "sc03_war_room",
      "camera": "drift",
      "transition": "smooth_zoom",
      "bg_blur": 13.0,
      "captions": true,
      "items": [
        {"type": "title", "text": "*$4.2B* VANISHED", "font": "noir_serif", "slot": "title", "at": "6.05"},
        {"type": "asset", "name": "exhibit_keycard", "slot": "right", "at": "5.95", "enter": "depth_focus", "match_bg": true}
      ]
    },
    {
      "id": "04_plot_twist",
      "at": "9.0",
      "layout": "interrogation",
      "bg": "sc04_dark_interrogation",
      "camera": "push_in",
      "transition": "iris_wipe",
      "fx": "iris_spotlight",
      "bg_blur": 14.0,
      "captions": true,
      "items": [
        {"type": "photo", "src": "suspect_architect", "slot": "center", "frame": "cinema_plate", "caption": "THE ARCHITECT", "at": "9.15", "enter": "depth_focus", "match_bg": true}
      ]
    },
    {
      "id": "05_verdict_outro",
      "at": "12.4",
      "layout": "redacted_statement",
      "bg": "sc05_empty_office",
      "camera": "still",
      "transition": "dip",
      "captions": false,
      "items": [
        {"type": "redact", "text": "THE FILE WAS NEVER CLOSED", "at": "12.6", "reveal": "13.4"}
      ]
    }
  ]
}
```

---

## 4. Production Command Checklist

```bash
python3 studio.py new ~/videos/my_cinema_doc && cd ~/videos/my_cinema_doc
CARTESIA_API_KEY=... python3 studio.py voice --voice anuj --lang hi
python3 studio.py plan --style noir
python3 studio.py prompts
python3 studio.py generate --mode agent   # or --mode standard
python3 studio.py key
python3 studio.py check                   # zero slot overlap, cue sync, variety audit
python3 studio.py sheet --every 4         # visually inspect contact sheet!
python3 studio.py mix                     # beat-mapped cinema SFX + -14 LUFS ducked BGM
python3 studio.py render --1080p          # or --fast (720p mobile)
```
