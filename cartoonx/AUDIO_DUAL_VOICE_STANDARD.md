# AUDIO_DUAL_VOICE_STANDARD.md — Dual-Voice & Google Vids Native Music Bus

> **The CartoonX Signature:** You supply **ONLY Voice 1 (your storyteller narration)**. Google Vids generates **Voice 2 (living water, foley, ambience & in-world character vocalizations)** AND **Layer 3 (act-by-act emotional orchestral/acoustic music)**.

---

## 1. The 3-Layer Audio Architecture

| Layer | Owner / Source | Content | Target Level | Rules |
|---|---|---|---|---|
| **Voice 1 — Storyteller** | **You (User)** (close-mic recording or clean narration audio) | Deep meaning, empathy, quiet thesis, gentle wonder (`125–145 WPM`). Leave **`1.5–4.5 s` deliberate breathing gaps** at turning points! | Lead clarity (**`-16.5 LUFS`** film / **`-14.5 LUFS`** Short) | Warm natural breath, zero rushed YouTube hype shout, zero robotic flat tone. |
| **Voice 2 — Living World & Character Audio** | **Google Vids Native `48 kHz` Stereo Clip Audio** | Water splashes, rippling brook, cave water drips/rush, mossy footsteps, cracking eggshell, wind in reeds, frog ribbits, birdsong, **AND character speaking sounds** (*"hmm?"*, *"eh!"*, *"uh-oh!"*, *"peep!"*, *"quack!"*, tiny giggles, sniffles, effort grunts, hug sighs). | **`-22` to `-28 dB`** bed under Voice 1; **bloom to `-15` to `-18 dB`** inside Voice 1 pauses! | **NEVER strip `-an`!** Keep every clip's native `48 kHz` stereo track intact. |
| **Layer 3 — Emotional Score** | **Google Vids Native Music Generator** *(separate per-act stems!)* | Distinct musical chapters matching the emotional arc (Dawn harp → Playful pizzicato → Journey strings/horn → Fragile solo piano → Tremolo danger swell → Golden flute farewell → Bouncy reprise). | Sidechain/automate **`-8 to -12 dB` duck** under Voice 1; **swell up smoothly** in gaps. | **Film LRA `10–18 LU`** / **Short LRA `8–14 LU`**. Crossfade stems `2–4 s`. |

---

## 2. Three Mandatory Audio Modes (Zero Clash Law)

Assign **every shot** in `SHOT_LIST.tsv` exactly ONE audio mode so **Voice 1 and clear Voice 2 character speaking sounds NEVER fight each other**:

| Mode | Voice 1 (You) | Voice 2 (Google Vids Clip) | Layer 3 (Google Vids Music) | When to Use |
|---|---|---|---|---|
| **`STORYTELLER_LEAD`** | Speaking warmly (`125–145 WPM`) | Subtle ambient water/wind/footsteps ONLY — **no prominent character vocal** | Gentle ducked underscore (`-10 dB`) | Opening setup, inner meaning, gentle reflection |
| **`WORLD_SPEAKS`** | **Silent (`1.5–4.0 s` pause)** | **Center stage!** Character *"hmm?" / "quack!" / giggle / sigh* + crisp splash/crack foley | Swells warmly to fill emotional gap | Reactions, comedy beats, egg hatch, reunion, goodbye look |
| **`SILENT_WEIGHT`** | **Silent (`3.0–6.0 s` pause)** | Faint raw physical truth only (single water drip, soft breath, quiet wind) | **Drops to near-silence (`-32` to `-38 dB`) or 1 fragile piano note** | The fall, heartbreak, dark cave helplessness, before rescue climax |

---

## 3. Target Loudness & Dynamics (Aligned With `cartoonx.py mix-check`)

Reference benchmark (*Quack*, `JB3gUW9mS-c`): Integrated **`-16.5 LUFS`**, **`LRA 16.6 LU`**, True Peak **`-0.4 dBFS`** *(CartoonX clamps safer to `<= -1.0 dBTP`!)*.

| Format (`--mode`) | Target (Accepted Band) | Loudness Range (LRA) | True Peak Limit | Ending Tail |
|---|---:|---:|---:|---|
| **Film (`--mode film`, `16:9` / `2.39:1`)** | **`-16.5 LUFS`** (`-17.5` to `-15.5`) | **`10.0 – 18.0 LU`** | **`<= -1.0 dBTP`** | `1.5 – 2.5 s` warm reverb tail |
| **Short (`--mode short`, `9:16`)** | **`-14.5 LUFS`** (`-15.5` to `-13.5`) | **`8.0 – 14.0 LU`** | **`<= -1.0 dBTP`** | `0.8 – 1.5 s` clean fade or sound bridge |

*(Never crush a CartoonX film into a flat `LRA 1.5–2.5 LU` loudness wall — that kills the tears, the silence before the storm, and the soaring rescue swell!)*

---

## 4. Google Vids Native Audio Hygiene Checklist
1. **Prompt For Diegetic Sounds Explicitly:** Name exact physical materials (*"clear shallow brook babbling over smooth stones, soft wet moss footsteps, tiny high-pitched curious 'hmm?' vocalization, no narrator, no background music"*).
2. **Exclude Music Inside Video Clips When Generating Separate Stems:** Add *"strictly no background music, diegetic environmental sound and character vocalizations only"* to video clip prompts so baked clip music doesn't clash with per-act Layer 3 Google Vids stems!
3. **Preserve Vocal Sync:** Never cut mid-vocal or mid-word; place cuts inside natural `0.15–0.30 s` breath valleys.
4. **Banned Audio Slop:** Synthetic tick-tock beds, UI clicks/blips, notification bells, cartoon boing/zap/airhorn spam, loud generic riser whooshes on every cut, or overlapping gibberish dialogue over Voice 1.
5. **Run Verification:** `python3 scripts/cartoonx.py mix-check final_video.mp4 --mode film` (`--json` supported for automation).
