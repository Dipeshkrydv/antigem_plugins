# Hybrid Retro Video Editing Playbook (16-Bit Arcade + 80s/90s VHS/CRT)

Complete production playbook for building **high-energy, nostalgia-charged Hybrid Retro explainers, stories, tech/business breakdowns, and viral Shorts** using `"style": "arcade"` inside `2d-video-editing-studio`.

---

## 1. Dual-World Prompt Formulas for Google Flow (`SHOTS.json`)

The magic of **Hybrid Retro** is contrasting **razor-sharp 16-bit pixel worlds** with **moody 80s/90s analog VHS/synthwave backdrops** — while keeping every shot inside ONE unified palette (`#10101C` deep navy, `#FFD700` gold, `#00E1FF` cyan, `#FF325F` crimson).

### A. 16-Bit Pixel Stage Backdrop Prompt
```text
Authentic 16-bit console era pixel art side-scrolling level backdrop of [LOCATION e.g. neon rain-soaked Wall Street alley / ancient dungeon vault / cyber server citadel], consistent pixel size across the entire frame, hard crisp pixel edges, zero anti-aliasing, rich dithered shading, limited palette of deep navy night sky, arcade gold, retro cyan and crimson accents, clean dark upper sky reserved for HUD typography, no text, no UI, no characters, no watermark.
```

### B. 16-Bit Hero / Boss / Item Sprite Cutout Prompt (Keyed on `#FF00FF`)
```text
Isolated 16-bit console pixel art sprite of [SINGLE CHARACTER OR ITEM e.g. determined pixel founder in hoodie holding glowing laptop / giant red mechanical corporate boss / golden treasure chest], bold readable silhouette, hard crisp pixel edges, consistent pixel grid, dithered highlights, centered cleanly on flat solid #FF00FF magenta background, zero shadow on background, no text, no border.
```

### C. 80s/90s VHS / Synthwave Archive Scene Prompt (for `vhs_cold_open` & `vhs_rewind_flashback`)
```text
Nostalgic 1989 retro synthwave & analog CRT broadcast illustration of [SUBJECT e.g. vintage desktop computer glowing in a dark midnight bedroom / glowing cassette deck on a retro desk / neon grid highway toward distant city skyline], warm CRT phosphor bloom, deep indigo shadows, electric cyan and magenta rim highlights, subtle analog grain, clean negative space at top for VHS HUD and chrome title, no text, no letters, no watermark.
```

---

## 2. Crazy-Creative Hybrid Retro `EDIT.json` Blueprint

Copy and customize this 5-scene vertical/widescreen showcase combining **VHS Cold Open -> 16-Bit VS Showdown -> Live Boss HP Drain -> Synthwave Stat Hit -> CRT Power-Off Game Over**:

```json
{
  "style": "arcade",
  "aspect": "9:16",
  "captions": "arcade_hud",
  "highlight_words": ["crash", "99000", "boss", "over"],
  "scenes": [
    {
      "id": "01_vhs_hook",
      "at": "0.0",
      "layout": "vhs_tape",
      "bg": "sc01_retro_desk",
      "camera": "drift",
      "transition": "cut",
      "fx": "vhs_cam",
      "items": [
        {"type": "keyword", "text": "PLAY >  SP 1989", "box": "vhs_hud", "slot": "tag", "at": "0.10", "enter": "glitch_snap"},
        {"type": "keyword", "text": "THE GLITCH THAT BROKE IT", "box": "chrome_80s", "slot": "title", "at": "0.35", "enter": "punch_zoom"}
      ]
    },
    {
      "id": "02_vs_showdown",
      "at": "2.8",
      "layout": "vs_arena",
      "bg": "sc02_pixel_city",
      "camera": "pan_right",
      "transition": "vhs_glitch",
      "items": [
        {"type": "hp_bar", "label": "STARTUP", "from": 18, "to": 94, "max": 100, "slot": "tag", "at": "3.0"},
        {"type": "hp_bar", "label": "GIANT CORP", "from": 98, "to": 35, "max": 100, "slot": "stamp", "at": "3.1"},
        {"type": "asset", "name": "sprite_hero", "slot": "a", "at": "2.95", "enter": "slide_l"},
        {"type": "asset", "name": "sprite_rival", "slot": "b", "at": "3.05", "enter": "slide"},
        {"type": "keyword", "text": "VS", "box": "glitch_rgb", "slot": "title", "at": "3.2", "enter": "punch_zoom"},
        {"type": "keyword", "text": "ROUND 1 // FIGHT!", "box": "rpg", "slot": "label", "at": "3.5", "enter": "pop"}
      ]
    },
    {
      "id": "03_boss_hp_twist",
      "at": "6.0",
      "layout": "boss_stage",
      "bg": "sc03_boss_arena",
      "camera": "still",
      "transition": "crt_power",
      "items": [
        {"type": "keyword", "text": "CRITICAL HIT!", "box": "combo_pop", "slot": "tag", "at": "6.15", "enter": "punch_zoom"},
        {"type": "keyword", "text": "SYSTEM CRASH", "box": "glitch_rgb", "slot": "title", "at": "6.35", "enter": "glitch_snap"},
        {"type": "asset", "name": "sprite_boss", "slot": "center", "at": "6.1", "enter": "drop"},
        {"type": "hp_bar", "label": "BOSS HP", "from": 100, "to": 12, "max": 100, "slot": "label", "at": "6.6", "dur": 1.2}
      ]
    },
    {
      "id": "04_synthwave_stat",
      "at": "9.2",
      "layout": "hud_score",
      "bg": "sc04_neon_highway",
      "camera": "drift",
      "transition": "vhs_glitch",
      "items": [
        {"type": "keyword", "text": "COMBO x10!", "box": "combo_pop", "slot": "tag", "at": "9.35", "enter": "punch_zoom"},
        {"type": "counter", "to": 99000, "prefix": "$", "slot": "stamp", "at": "9.45"},
        {"type": "asset", "name": "sprite_coin", "slot": "center", "at": "9.3", "enter": "pop"},
        {"type": "keyword", "text": "HIGH SCORE", "box": "chrome_80s", "slot": "l1", "at": "9.8", "enter": "glitch_snap"}
      ]
    },
    {
      "id": "05_crt_game_over",
      "at": "12.0",
      "layout": "game_over",
      "bg": "sc05_starry_sky",
      "camera": "still",
      "transition": "crt_power",
      "items": [
        {"type": "keyword", "text": "GAME OVER", "box": "glitch_rgb", "slot": "title", "at": "12.2", "enter": "glitch_snap"},
        {"type": "keyword", "text": "CONTINUE? 9...", "box": "neon", "slot": "label", "at": "12.8", "enter": "pop"}
      ]
    }
  ]
}
```

---

## 3. Beat-Mapped Retro SFX Cue Sheet

- **VHS Cold Open / Flashback**: Tape insert click + brief static hiss (`-20 dB`) + synthwave bass pulse.
- **Stage Transition (`whip` / `vhs_glitch`)**: Fast retro whoosh / tape-tracking glitch zip bridged `-0.08s` across the cut.
- **Boss Drop & HP Drain**: Heavy 8-bit/sub-bass impact hit on `drop` + rapid descending blip/chime while `hp_bar` drains!
- **Combo Pop & Score Counter**: Crisp arcade coin/power-up chime (`+0 dB` relative to SFX bus, `-18 dB` under `-14 LUFS` voice).
- **CRT Power-Off (`crt_power`)**: Classic tube-TV power-down zap (`zzip!`).

---

## 4. Production Command Checklist

```bash
python3 studio.py new ~/videos/my_retro_video && cd ~/videos/my_retro_video
CARTESIA_API_KEY=... python3 studio.py voice --voice anuj --lang hi
python3 studio.py plan --style arcade
python3 studio.py prompts
python3 studio.py generate --mode agent   # or --mode standard
python3 studio.py key
python3 studio.py check
python3 studio.py sheet --every 4
python3 studio.py mix
python3 studio.py render --1080p          # or --fast (720p mobile)
```
