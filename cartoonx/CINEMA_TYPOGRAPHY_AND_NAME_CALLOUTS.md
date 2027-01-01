# CINEMA_TYPOGRAPHY_AND_NAME_CALLOUTS.md — Clean Feature Cartoon Typography (NOT Noisy Reel Spam!)

> **Core Philosophy (Proven From Your Real Reference Films):**
> *One Brave Trunk*, *Grizzy & the Lemmings*, *Le Mal-Aimé 2*, and *Quack* stay **visually clean on ~80–85% of frames**. Text enters ONLY when it sparks curiosity, introduces a character's name playfully, punches a rare turning point, or closes the film with heart!

---

## 1. The 5 Allowed CartoonX Cinema Typography Beats

| Beat Type | When Used | Bundled Font (`skills/cartoonx/fonts/`) | Visual Animation & Placement | Real Film Proof |
| :--- | :--- | :--- | :--- | :--- |
| **`intro_sky_title`** | **Opening Hook (`S01`, `0–4 s`)** | Latin: `Montserrat-ExtraBold.ttf` / `Baloo2-ExtraBold.ttf` · Hindi: `Baloo2-ExtraBold.ttf` / `Khand-Bold.ttf` | Placed organically in **open sky space** (optionally depth-layered slightly behind a trunk, ear, or tree!). Soft elastic spring rise (`0.86 → 1.04 → 1.00` over `0.45 s`) + warm ivory `#FFFDF7` fill + soft shadow (`0.35` alpha). **ZERO boxy banner!** | *One Brave Trunk* `S01` (`"One Brave Trunk"`), *Grizzy* `S01` (`"WEIGHTLESS BEAR"`) |
| **`char_name_intro`** | **First Appearance of Each Named Character** (`1.8–2.4 s` ONLY!) | `Baloo2-ExtraBold.ttf` (Latin & Devanagari!) or `Kalam-Bold.ttf` (hand-crafted warmth) | Playful cartoon pop (`0.78 → 1.08 → 1.00` over `0.30 s`) beside the character's shoulder in clean air with a tiny hand-drawn curved accent or soft colored highlight pill matched to the character's accent hex (`"Polly"`, `"Kulu"`, `"Momo"`, `"Rahu"`!). Soft `soft_pop` / `chime_reveal` at `-22 dB`. Vanishes cleanly and **never repeats!** | User's signature CartoonX intro-name highlight rule |
| **`mid_story_accent`** | **Rare Mid-Film Turn (MAX 1–3 per film!)** | Latin: `Kalam-Bold.ttf` · Hindi: `Khand-Bold.ttf` | Quiet whisper reveal (`0.40 s` fade, `1.6 s` hold) in negative space away from eyes: e.g. `"Day 3"`, `"Lost."`, `"WAIT..."`, `"लेकिन..."`. Zero strobe, zero vibration! | Emotional chapter punctuation |
| **`letterbox_dialogue`** | **Optional (ONLY when spoken lines exist!)** | Latin: `Manrope-SemiBold.ttf` · Hindi: `NotoSansDevanagari-Bold.ttf` | Thin crisp off-white line (`#F4F4F4`) nestled cleanly inside the bottom `2.39:1` letterbox matte below the picture — **ZERO bouncing TikTok karaoke over faces!** | *Le Mal-Aimé 2* (`"Bah si !"`, `"Euh... Je peux vous aider..."`) |
| **`outro_the_end`** | **Final Card (`S_LAST`)** | Latin: `PlayfairDisplay-Bold.ttf` · Hindi: `NotoSerifDevanagari-VF.ttf` | Minimal centered **`"THE END"`** (or 1-line heart takeaway) on pure warm cream/white `#FFFDF7` OR softly blurred darkened final shot. Slow calm `0.70 s` fade-in, `3.2 s` hold, quiet fade to silence. | *Le Mal-Aimé 2* `S50` clean white end card |

---

## 2. Example: *One Brave Trunk* Style Opening With Character Name Pops
1. **`00:00–00:04` (`intro_sky_title`):** Sunlit savanna sky opens gently → **`"ONE BRAVE TRUNK"`** pops smoothly in warm ivory behind the baby elephant's curling trunk. Music: near-silent `-38 dB` breeze + birds.
2. **`00:06–00:08` (`char_name_intro`):** Baby elephant stumbles playfully → **`"Polly"`** springs gently beside her peach-pink ear with a soft warm chime (`-22 dB`), then melts away cleanly!
3. **`00:42–00:44` (`char_name_intro`):** Old wise tortoise blinks deadpan → **`"Kulu"`** pops in earthy sage-cream beside the shell for `2.0 s`, vanishes cleanly!
4. **`01:15–01:17` (`char_name_intro`):** Poacher steps out of green shadows → **`"Hunter"`** pops briefly in cool slate-crimson!
5. **Middle Film:** Pure cinema acting, eye contact, eating/play montage, and `48 kHz` foley! Max 1–2 rare `mid_story_accent` words (`"Alone."`).
6. **Outro (`outro_the_end`):** Tender embrace holds silently → pure warm cream end card fades in: **`"THE END"`**.

---

## 3. Hard Bans (Zero Amateur Clutter!)
- **NEVER** cover character eyes, eyebrows, or mouths with text.
- **NEVER** spam news-documentary cards, stock tickers, or bouncing rainbow karaoke words across a 3D animated emotional story.
- **NEVER** keep a character's name tag permanently stuck on screen after their first intro!
- **Pass character names cleanly into our 3-page Deep Scene Compiler:**
  ```bash
  python3 skills/cartoonx/engine.py deep-scene-pack \
    --project "<project_dir>" \
    --title "One Brave Trunk" \
    --char-names "CHAR_01=Polly,CHAR_02=Kulu,CHAR_03=Hunter"
  ```
