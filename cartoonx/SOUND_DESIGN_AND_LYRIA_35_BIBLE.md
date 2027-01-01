# SOUND_DESIGN_AND_LYRIA_35_BIBLE.md — Master Cinema Sound Design & Lyria 3.5 Scoring Engine

> **Senior Sound Director's Law:**
> Visuals make kids *stop* scrolling; **sound design makes them *stay*, *laugh*, *cry*, and *replay*!**
> Because raw 3D renders lack an emotional musical arc, **CartoonX `v3.3.0`** layers **4 disciplined audio buses**, preserves **Google Vids native `48 kHz` foley**, and scores every emotional shift separately with **Lyria 3.5 (`vids_music_master`)** — NEVER looping one flat MP3 from start to finish!

---

## 1. The 4-Bus Cinema Sound Architecture

| Bus | Contents | Target Level / Processing | Golden Rule |
| :--- | :--- | :--- | :--- |
| **Bus 1 · Voice (`Turn-Locked`)** | Voice 1 (Narrator) **OR** Voice 2 (Character speech — *never overlapping!*, `>= 0.25 s` gap) | HPF `80 Hz`, gentle `3:1` warm comp, `-16.5 LUFS` film / `-14.5 LUFS` short anchor | Zero mud, zero clipping (`TP <= -1.0 dBTP`); strictly obey `AUDIO_THREE_MODE_TURN_TAKING.md`! |
| **Bus 2 · Living World (`48 kHz` Veo)** | Wind, rain, footsteps, grass crunch, water ripples, chewing, wood creaks, sighs/gasps | `-34 dB` (calm) to `-18 dB` (action/storm); `atempo` ONLY inside `0.83×–1.20×` | **NEVER mute or wipe Veo's `48 kHz` stereo track!** It sells tactile 3D weight! |
| **Bus 3 · Curated Spot SFX (`28` bundled)** | Hits, pops, whooshes, risers, chimes, clock ticks (`skills/cartoonx/audio/sfx/`) | `-24 dB` to `-18 dB`, soft `3.4 kHz` LP on transitions so ears never tire | **Ear Candy, NOT Noise Spam:** 1 purposeful cue per emotional/physical beat (`0.35 s+` min gap)! |
| **Bus 4 · Lyria 3.5 Score (`vids_music_master`)** | Distinct per-mood / per-act instrumental stems (zero singing vocals!) | `-24 dB` sidechain-ducked under Voice 1/2, swells to `-14..-11 dB` in silent pauses, **drops to `-36..-41 dB` in stillness!** | Gentle **`-2.5 dB` vocal pocket EQ dip** (`1.0–3.2 kHz`) so score feels HUGE *without* masking speech! |

**Cinema Dynamic Range Mandate:** Aim **`LRA 12–18 LU`** (measured benchmarks: *Big Buck Bunny* **`22.2 LU`**, *One Brave Trunk* **`17.1 LU`**, *Quack* **`16.6 LU`**). Contrast between **`-38 dB` silence** and **`-16 dB` climax** creates goosebumps!

---

## 2. The 8-Mood Lyria 3.5 Prompt Matrix (Copy-Paste Ready for `vids_music_master`)

Every mood gets a **completely distinct instrument palette, BPM, key, and bundled fallback**:

| Mood ID | Feeling & When to Use | BPM & Key | Lyria 3.5 Instrumental Prompt (`vids_music_master` — NO vocals!) | Bundled Fallback (`skills/cartoonx/audio/`) |
| :--- | :--- | :--- | :--- | :--- |
| **`wonder`** | Opening sky hook, discovery, magical world reveal (*One Brave Trunk S01*) | `84 BPM` · `F Major` | *"Whimsical Pixar-style animated film underscore, delicate celesta sparkles, warm plucked pizzicato strings, airy wooden flute melody, soft harp arpeggios, sunlit spacious reverb, gentle wonder and childlike curiosity, strictly instrumental, zero vocals, clean midrange pocket."* | `music/acoustic.mp3` + `sfx/ui/chime_reveal.mp3` |
| **`comedy`** | Clumsy oops, sneaky prank, chase gag, playful eating (*Grizzy* / *Big Buck Bunny*) | `124 BPM` · `C Major` | *"Playful bouncy 3D cartoon comedy underscore, cheeky staccato bassoon and pizzicato cello, nimble marimba runs, light woodblock pops, snappy brushes, winking comedic pauses before punchlines, bright Pixar/Looney-modern warmth, strictly instrumental, zero vocals."* | `music/tech_and_corporate/tech_modern.mp3` + `sfx/pop/soft_pop.mp3` |
| **`action_fight`** | Rescue sprint, predator chase, boss confrontation, storm struggle | `138 BPM` · `D Minor` | *"High-energy animated feature adventure-action score, driving taiko and orchestral frame drums, urgent spiccato low strings, bold heroic brass stabs, rising timpani swells, crisp rhythmic momentum with dramatic 1-beat stop hits for impacts, strictly instrumental, zero vocals."* | `music/epic_and_action/action_drums.mp3` + `sfx/impact/boom_impact.mp3` |
| **`emotional`** | Sadness, separation, quiet regret, gentle rain, tears (*Quack* / *Unloved 2*) | `68 BPM` · `A Minor` | *"Intimate heartwarming animated film score, fragile solo felt piano with soft hammer texture, warm singing solo cello, hushed legato string bed entering slowly, tender bittersweet melancholy turning softly hopeful, spacious intimate hall reverb, strictly instrumental, zero vocals."* | `music/documentary_and_history/history_serious.mp3` + `sfx/riser/emotional_swell.mp3` |
| **`suspense`** | Danger looming, sneaking shadow, ticking countdown, mystery door | `92 BPM` · `E Minor` | *"Subtle cinematic animated thriller underscore, taut muted low string ostinato, delicate bass clarinet pulses, sparse high glass harmonics, faint organic ticking percussion, creeping unease with restrained breathing room, strictly instrumental, zero vocals."* | `music/crime_and_suspense/tension_build.mp3` + `sfx/riser/suspense_riser.mp3` |
| **`reunion_joy`** | Rescue payoff, hug, victory, teamwork triumph (*Whale Rescue S14–S15*) | `108 BPM` · `G Major` | *"Soaring uplifting Pixar-caliber emotional climax score, radiant full orchestral strings opening wide, bright French horns, shimmering glockenspiel and harp glissando, warm joyous acoustic guitar pulse, goosebump triumph and heartfelt relief, strictly instrumental, zero vocals."* | `music/documentary.mp3` + `sfx/riser/emotional_swell.mp3` |
| **`silence_drop`** | Pre-climax stillness, stunned shock, cave/eye-contact beat (`-32..-41 dB`!) | Free (`58 BPM`) · Pedal | *"Ultra-minimal near-silent cinema breath pad, whisper-quiet warm low cello drone and single distant glass bell decay, 80% empty silence leaving space for breathing and single water drips, fragile emotional suspension, strictly instrumental, zero drums, zero vocals."* | `music/crime_and_suspense/mystery_ambient.mp3` *(at `-34 dB`!)* |
| **`warm_outro`** | Golden sunset wave, *"THE END"* card, wholesome memory fade | `74 BPM` · `D Major` | *"Gentle nostalgic animated short closing lullaby, tender acoustic fingerpicked guitar joined by soft solo piano and muted warm string pad, slow peaceful ritardando resolving on a luminous major chord fading cleanly into natural silence, strictly instrumental, zero vocals."* | `music/acoustic.mp3` + `sfx/ui/chime_reveal.mp3` |

---

## 3. Exact Bundled SFX Pairing Cheat-Sheet (`skills/cartoonx/audio/sfx/`)

| Story Moment | Exact Bundled File(s) | Level | Timing Trick |
| :--- | :--- |---:|---|
| Sky title / character name pop (`"Polly"`, `"Kulu"`) | `pop/soft_pop.mp3` + `ui/chime_reveal.mp3` | `-22 dB` | Hit `2 frames` early for crisp perceived snap! |
| Comedic stumble / bounce / sneaky tip-toe | `pop/pop_up.mp3` + `whoosh/whip_whoosh.mp3` | `-20 dB` | Sync peak to apex of cartoon jump/squash! |
| Fighting / heavy impact / slam / fall | `impact/boom_impact.mp3` / `impact/dramatic_hit_1.mp3` / `impact/punch_hit.mp3` | `-16 dB` | Pair with **`2–4 frame` hit-stop** + `0.08 s` music duck! |
| Fast whip transition / chase sweep | `whoosh/fast_whoosh.mp3` / `whoosh/cinematic_whoosh.mp3` | `-21 dB` | Bridge **`-0.10 s`** across the cut (`J-cut`)! |
| Danger build / big twist reveal | `riser/suspense_riser.mp3` / `riser/bass_riser.mp3` + `ui/clock_tick.mp3` | `-19 dB` | **CUT riser dead** for `0.20 s` silence right before reveal boom! |
| Tear / hug / kindness bloom | `riser/emotional_swell.mp3` + `whoosh/low_slow_whoosh.mp3` | `-21 dB` | Fade slowly over `1.5–2.5 s` — never sharp click! |
| Magic portal / water sparkle / gadget cue | `riser/glitch_riser.mp3` / `ui/alert_ping.mp3` / `sfx/camera/camera_flash.mp3` | `-21 dB` | Subtle ear-candy sparkle under bright rim light! |

---

## 4. Pro Editor's J-Cut / L-Cut & Pre-Lap Secrets (Instant Smoothness!)
1. **Audio Leads Picture (`J-Cut`, `0.25–0.60 s`):** Start the ocean wave, rain, or happy whistle *just before* cutting to the new location — cuts vanish invisibly!
2. **Tail Linger (`L-Cut`, `0.40–1.00 s`):** Let the gentle laugh, piano note, or thunder tail bleed *past* the visual cut into the character's reaction face!
3. **The Pre-Impact Vacuum (`0.18–0.35 s`):** Right before the biggest comic slam, rescue leap, or reveal, **pull music + ambience down `-12 dB` for 5–8 frames**, then slam Bus 3 + Bus 4 together. Guaranteed goosebumps & laughs!
4. **Never Stack Two Midrange Monsters:** If Voice 1/2 speaks (`250 Hz–3.5 kHz`), duck Lyria 3.5 gently (`threshold=0.025:ratio=6:attack=25:release=320`) so kids understand every syllable effortlessly on a phone speaker!

---

## 5. Generate Your Full Per-Act Lyria 3.5 Score Sheet in 1 Command
```bash
python3 skills/cartoonx/engine.py sound-plan \
  --project "<project_dir>" \
  --title "One Brave Trunk" \
  --audio-mode hybrid
```
Outputs **`plans/LYRIA_35_SOUND_DESIGN_SHEET.md`** + **`plans/lyria_35_cues.json`** ready to feed directly into `vids_music_master`!
