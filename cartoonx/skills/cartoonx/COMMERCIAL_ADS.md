# DEEPDOC COMMERCIAL & BRAND AD PRODUCTION PLAYBOOK (`30s–90s` DUAL `9:16` + `16:9`)

While CartoonX focuses primarily on **long-form & short-form documentaries**, use this playbook whenever the user wants a **promotional video ad, local service commercial, product showcase, or brand promo reel** (for example: construction/waterproofing, real estate, clinic, café, SaaS, or coaching brands).

---

## 1. Commercial Intake Checklist (Ask Only Missing Essentials)

Read `PROJECT_INTAKE.md` first and reuse every supplied answer from the current project. Collect only missing essentials together; a complete brief needs no additional confirmation. The fields below are a working checklist, not questions to repeat:
1. **Brand Details**: Exact business name, location/address lines, phone/WhatsApp number, offer/warranty (e.g., `10 Years Warranty`), and up to 4 service pillars.
2. **Client Real Media**: Brand logo PNG/JPG + any real photos/clips of the site, team, or product (preferred for middle proof beats — never fabricate testimonials when real work footage exists).
3. **Target Aspect Ratios & Duration**: `9:16` (Reels/Shorts/TikTok), `16:9` (YouTube/Facebook), or **both** (`30s`–`90s` tight commercial structure).
4. **Voiceover Language & Script**: Existing WAV/MP3 voiceover OR generate via Cartesia/Gemini/ElevenLabs (`nepali`, `hindi`, `hinglish`, `english`), plus exact **Agent Mode vs. Standard Mode** choice after `vids_instant_handshake`.

---

## 2. Winning 7-Beat Commercial Story Structure (`35s–60s`)

Unlike 7-Act documentaries, commercial ads compress trust into **7 high-retention visual beats**:

| Beat | Window | Role | Visual Rule |
| :---: | :--- | :--- | :--- |
| **1. Hook Problem** | `0:00 – 0:08` | Pain point in **3 fast real-time (`1.0x`) cuts** | Never slow down (`0.6x`) a single looping problem clip; use 3 crisp `1.0x` angles (exterior crisis, indoor symptom, close-up damage) |
| **2. Brand Solution Reveal** | `0:08 – 0:13` | Brand entrance + team authority | Photorealistic Flow hero shot (`Omni 1.2 Flash`) + clean slide-in Brand Lower Third (`<brand_name> · <location>`) |
| **3. Core Services Montage** | `0:13 – 0:23` | Proof of craft (real + Flow hybrid) | Rapid `0.7s–2.6s` cuts mixing **real client footage/photos** with macro/process shots + clean left/bottom numbered service tags (`01 / ...`, `02 / ...`) |
| **4. Quality & Craft Edge** | `0:23 – 0:30` | Precision & clean materials | Low-angle roller/application + extreme macro proof (e.g., water beading / clean finish) |
| **5. Guarantee / Trust Proof** | `0:30 – 0:36` | Risk reversal | Warm client-team handshake + spring-in Gold Warranty Shield top-right (`10 Years Warranty`) |
| **6. Urgent Call-to-Action** | `0:36 – 0:42` | Clear direct contact | Crisp exterior reveal + bounce-in **Phone CTA Pill (`CALL NOW >> 98XXXXXXXX`)** in safe zone |
| **7. Warm Brand End Card** | `0:42 – end` | Memory lockup | Blurred darkened family/result shot (`gblur`) + crisp full Brand Card (with services icons) + Tagline + Location + Phone CTA |

---

## 3. Production Design Rules for Ads (Zero Amateur Look)

### A. Contoured Transparent Floating Logo Bug (Never a White Box!)
- Never slap an opaque white rectangle JPG logo directly onto full-bleed footage.
- Extract clean foreground contours onto `RGBA` using floodfill background removal (keeping white inside crisp badge geometry intact), add a **subtle `1.5–2.5px` soft dark halo / drop shadow** for legibility against bright blue skies AND dark interiors, and float top-left (`~295–315px` wide, opacity fade-in at `0.35s`, fade-out cleanly before the full End Card at `42.55s`).

### B. Multi-Language Animated Commercial Captions (`Baloo 2 ExtraBold` / `Montserrat`)
- Always run **Whisper `--word_timestamps True`** (or acoustic/DP match) on the commercial WAV before building captions so every chunk locks to the millisecond.
- Chunk captions into **2–4 punchy words** per beat — never wall-of-text paragraphs.
- Style with **4 synchronized ASS layers**:
  1. `Layer 0` (`Pill`): `\p1` rounded vector dark-navy frosted glass card (`&H2C200F06`) with crisp thin frosted border (`&H66FFFFFF`) + subtle spring settle (`\fscx103\fscy103 -> 100`).
  2. `Layer 1` (`Accent`): centered brand-gold top hairline tab inside the upper rim (`&H0015CCFA`).
  3. `Layer 2` (`Glow`): subtle soft dark/white halo (`Outline=6`).
  4. `Layer 3` (`Main`): crisp `#FFFFFF` -> Everest/Brand Gold (`&H0015CCFA`) smooth word-by-word `\kf<cs>` karaoke sweep.
- **CRITICAL DEVANAGARI / INDIC RULE**: Place `{\kf<cs>}` **strictly at spaces** (never mid-word) and always pass `:fontsdir='<fonts_dir>'` to FFmpeg `ass=` with `Baloo 2 ExtraBold` (`Baloo2-ExtraBold.ttf`) so CoreText/HarfBuzz renders crisp conjuncts (`क्ष`, `प्र`, `त्र`, `द्ध`) with zero broken vowel signs.

### C. Strict Dual `9:16` + `16:9` Safe-Zone Separation
- **Generate dedicated `.ass` caption files** for `1080x1920` (`pill_cy ≈ 1745`) and `1920x1080` (`pill_cy ≈ 1002`) instead of naive string-replacing PlayRes headers.
- Guarantee **>= 20–70 px clean vertical clearance** between animated Phone CTA / Service Tag overlays (`9:16` Phone CTA `y=1375`, `16:9` Phone CTA `y=746`) and bottom caption pills so badges NEVER collide with captions.
- In `16:9` widescreen masters built from `9:16` vertical clips, place blurred darkened side wings behind sharp `scale=-1:1080` center video AND blend native `16:9` real client clips / Flow `16:9` stills full-bleed wherever horizontal framing exists.

### D. Clean Restrained Commercial Audio (`-14 LUFS`, Zero SFX Overload)
- High-pass VO cleanly at `80 Hz`, sidechain-duck subtle upbeat corporate acoustic/warm background track underneath narration (`threshold=0.025:ratio=6:attack=20:release=320`), and limit SFX to **2–4 tasteful low-passed UI accents** (e.g., `-22 dB` subtle pop only on the Warranty badge and Phone CTA entrance).
- Normalize master output strictly to **`-14.0 LUFS / <= -1.0 dBTP`**.

### E. Mandatory Visual Frame Inspection Before Final Delivery
- After rendering `9:16` and `16:9` commercial masters, always inspect `ffprobe` streams plus a tiled contact sheet (`fps=1/3.5`) and full-res spot frames on Hook, Service Tag, Phone CTA, and End Card using `read_file` to confirm zero clipping, zero Devanagari glyph breaks, and zero badge overlap.
