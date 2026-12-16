---
name: humanized-voice
description: "Generate ultra-humanized, expressive, pronunciation-perfect voiceovers for ANY video project using Cartesia Sonic 3.6. Directs scripts beat-by-beat with emotions, speed/volume micro-dynamics, natural spoken rhythm, Hinglish code-switching, Cartesia Pronunciation Dictionaries (IPA + sounds-like), user's cloned voices, automatic anti-boring quality retries, smart silence removal, and -14 LUFS broadcast mastering."
---

# humanized-voice — Cartesia Sonic 3.6 Expressive Voiceover Director

Whenever ANY project needs Text-to-Speech (TTS) or narration — short Reels/Shorts, long-form YouTube explainers, tech demos, documentaries, Hindi/Hinglish videos, or commercial ads — **NEVER dump flat essay text into a single monotone TTS call**.

Instead, act as a **Voice Performance Director** using this skill + `voice-polish-silence`!

## Core Studio Files
- **Voice Director Engine:** `skills/humanized-voice/scripts/voice-director.py` (or `python3 studio.py voice-director ...`)
- **Pronunciation Dict Manager:** `skills/humanized-voice/scripts/pronunciation-dict.py`
- **Silence Remover & Anti-Boring Gate:** `skills/voice-polish-silence/scripts/voice-polish.py` (or `python3 studio.py voice-polish ...`)
- **Voice Profile & Roster:** `audio/voice/profile.json`
- **Master Pronunciation Rules:** `audio/voice/pronunciations.json`
- **Emotions & IPA Reference:** `references/emotions-and-ipa.md`

> **Security Law:** Never print, echo, or hardcode `CARTESIA_API_KEY` in scripts, logs, or markdown. `voice-director.py` and `pronunciation-dict.py` automatically load the key securely from `CARTESIA_API_KEY`, workspace `.env`, or `~/.config/cartesia/env`.

---

## Step 1: Rewrite Flat Text Into Spoken Human Copy (BEFORE TTS)

Clean written prose sounds synthetic when spoken aloud. Before synthesizing ANY script:
1. **Use natural contractions & spoken transitions:** `you're`, `it's`, `don't`, `here's the thing`, `Wait—`, `Look,`, `Honestly,`.
2. **Mix sentence lengths:** Pair crisp 3–7 word punchlines with flowing storytelling sentences (`Short hook. Wait — why? Because here's what actually happens next...`).
3. **Sprinkle rare natural human texture:** Occasional light disfluency (`uh,`, `hmm,`, set off with commas — Sonic 3.6 nails these!), ellipses (`...`) for suspenseful build-up, em-dashes (`—`) for pivots, and `[laugh]` (`[laughter]`) ONLY on genuinely warm/witty moments (never spam!).
4. **Never pass markdown or shouting ALL-CAPS:** No `**bold**`, `*italic*`, bullets, or `CRAZY` (Sonic spells all-caps words letter-by-letter; only keep real initialisms like `API`, `AI`, `USA`, `GPU` or wrap IDs in `<spell>AB12</spell>`).
5. **Fix ranges & fractions naturally:** Write `2024 to 2026` (not `2024-2026`), `10 to 15 dollars` (not `$10-15`), `two thirds` (not `2/3`).
6. **Hinglish Rule (Sonic 3.6):** Keep Hindi words EITHER all Romanized (`Aapka AI workflow 10x fast ho jayega.`) OR all Devanagari (`आपका AI workflow दस गुना fast हो जाएगा।`). Never mix Devanagari + Romanized Hindi in the same line!

---

## Step 2: Check Pronunciations First (Zero Butchered Names/Brands)

Scan the script for proper nouns, brands, tech terms, Indian names, or domain jargon:
1. Check `audio/voice/pronunciations.json` (56+ tech/AI/studio terms ready to sync to Cartesia and auto-attached by `voice-director.py`).
2. If the project introduces ANY new tricky brand, person, or acronym:
   ```bash
   # Add permanent rule (sounds-like or validated Sonic 3.6 IPA <<...>>) and sync to Cartesia:
   python3 skills/humanized-voice/scripts/pronunciation-dict.py \
     add "DeepSeek" "deep seek" --sync

   # Or pass a quick one-off override on voice-director.py:
   --pron "MyBrand=my-brand"
   ```
   Always follow the exact 41-symbol English IPA inventory in `references/emotions-and-ipa.md` when using `<<...|...>>`.

---

## Step 3: Cast the Right Voice (`--voice`)

List all studio & user-cloned voices anytime:
```bash
python3 skills/humanized-voice/scripts/voice-director.py --list-voices
```
- **Hindi / Hinglish Projects:**
  - `anuj` *(default for Hindi/Hinglish)* — expressive male storyteller
  - `siya` — expressive female narrator
  - `dev` — warm conversational male · `rohan`, `kabir`, `varun`, `neha`, `sana`, `sneha`
  - Or pass ANY custom Cartesia cloned voice UUID directly (`--voice <uuid>`) or register it in `audio/voice/profile.json`.
- **English Expressive / Emotional Projects (Cartesia Emotive Voices):**
  - **Male:** `kyle` *(default EN warm storyteller)*, `leo` (highest emotional range), `jace` (dynamic narrator), `gavin` (grounded documentary), `brandon` (confident presenter), `finn` (upbeat energetic)
  - **Female:** `maya` (lively expressive), `tessa` (bright engaging), `monica` (rich emotional range), `marian` (calm authority), `ariana` (warm host)

---

## Step 4: Direct Beat-by-Beat Emotions & Generate (`voice-director.py`)

**Why beat-by-beat?** Per Cartesia Sonic 3.6 documentation, generating separate beats per emotion produces dramatically richer, more authentic acting than cramming emotion shifts into one call.

### Option A — Director-Authored Inline Tags (Fastest & Most Expressive!)
Add inline tags right inside your script file (`[curious]`, `[excited speed=1.08]`, `[mysterious vol=0.96]`, `[amazed]`, `[determined]`, `[confident speed=0.95]`, `[calm]`, `[pause 260ms]`, `[laugh]`):

```bash
python3 skills/humanized-voice/scripts/voice-director.py \
  --script-file script.txt \
  --out audio/dialogue-master.wav \
  --voice kyle --lang en-US --style viral-reel --pace reel
```

### Option B — Full Beat-by-Beat JSON Plan (`--plan voice-script.json`)
Best for flagship films, commercials, multi-voice dialogues, or exact emotional arcs:
```json
{
  "voice": "anuj",
  "locale": "hi-IN",
  "normalization": "en-IN",
  "master_preset": "punchy-reel",
  "beats": [
    { "text": "Suno, ek second ruko... kya aapko pata hai ki 90 percent AI voiceovers boring kyun lagte hain?", "emotion": "curious", "speed": 1.04, "volume": 1.06, "pause_after_ms": 220 },
    { "text": "Kyunki log poora script ek hi flat tone mein generate kar dete hain!", "emotion": "frustrated", "speed": 1.08, "volume": 1.08, "pause_after_ms": 180 },
    { "text": "Lekin jab har line ko asli emotion, sahi pronunciation, aur crisp pacing milti hai... toh awaaz zinda ho jaati hai.", "emotion": "amazed", "speed": 0.96, "volume": 1.05, "pause_after_ms": 150 }
  ]
}
```
```bash
python3 skills/humanized-voice/scripts/voice-director.py \
  --plan voice-script.json --out audio/dialogue-master.wav --pace reel
```

### Option C — Auto-Directed Plain Text (Zero Markup Needed)
Pass any raw script and `--style storyteller|viral-reel|documentary|tech-explainer|suspense|warm-host` + `--pace tight|reel|youtube|podcast|documentary`. `voice-director.py` automatically:
1. Detects English / Hindi / Hinglish (`hi-IN` + `en-IN`)
2. Cleans markdown, all-caps traps, ranges & fractions
3. Attaches your synced Cartesia Pronunciation Dictionary
4. Splits into narrative beats with a 3-act emotional & speed arc
5. Audits every beat via `voice-polish.py` and **automatically retries any flat/boring beat** with stronger expression
6. Removes dead air cleanly (`--pace`) and masters to `-14 LUFS` stereo 48kHz WAV!

---

## Step 5: Verify the Voice Report & Expression Score

Every run saves `<out>.voice-report.json`. Check `final_audit.expression_score`:
- **`>= 72` (`HUMAN_EXPRESSIVE`)**: Ship directly into `vo-plan.py` / `make-motion`!
- **`58–71` (`GOOD_NATURAL`)**: Solid; tighten silence with `--pace reel` if short-form.
- **`< 58` (`MODERATE_FLAT` / `BORING_MONOTONE`)**: Rewrite the flagged `monotone_windows` with punchier spoken phrasing, stronger emotion contrast, or switch to an Emotive voice (`leo`, `kyle`, `maya`, `tessa`, `monica`) and re-run.
