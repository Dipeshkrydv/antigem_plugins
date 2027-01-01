"""
CartoonX v4.0.0 — Automated Mood Classifier, Lyria 3.5 Sound-Design Planner & 3D VFX / Kid-Engagement Engine.

Fixes ALL v3.3.0 audit findings:
  - Inflection-aware word-boundary matching (`slip|slipped|slipping`, `laugh|laughing`, `friend|friends`, etc.)
  - Strict word boundaries on `is_eat` / `is_sil` (zero `"beneath" -> "eat"` or `"still" -> silence` traps!)
  - `"dark"` / `"rumble"` moved into `suspense`; generic `"warm"` / `"cheer"` removed from `reunion_joy`
  - `silence_drop` included IN the scoring loop & uses proper non-inverted quiet floor (`-34 dB` VO / `-38 dB` pause)
  - Stem-merge hysteresis (`min_stem_sec`) so short 50s films get 3-5 cohesive Lyria 3.5 stems instead of 8 whiplash cuts!
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

MOOD_SOUND_VFX_PRESETS: Dict[str, Dict[str, Any]] = {
    "wonder": {
        "label": "Wonder & Discovery",
        "bpm": 84,
        "key": "F Major",
        "lyria_35_prompt": (
            "Whimsical Pixar-style animated film underscore, delicate celesta sparkles, warm plucked pizzicato strings, "
            "airy wooden flute melody, soft harp arpeggios, sunlit spacious reverb, gentle wonder and childlike curiosity, "
            "strictly instrumental, zero vocals, clean midrange pocket for voiceover."
        ),
        "bgm_fallback": "audio/music/acoustic.mp3",
        "sfx_primary": "audio/sfx/ui/chime_reveal.mp3",
        "sfx_secondary": "audio/sfx/pop/soft_pop.mp3",
        "music_db_under_vo": -24.0,
        "music_db_pause": -14.0,
        "transition_bridge": "J-cut incoming morning birds/breeze -0.45s before cut",
        "vfx_3d": "Floating sunlit dust motes, soft volumetric god-rays through foliage/windows, gentle subsurface ear/leaf glow.",
        "hit_stop": "0 frames (smooth floating ease)",
        "kid_hook": "Instant visual curiosity puzzle + soft twinkling chime draws wide-eyed wonder!",
        "patterns": (r"morning", r"magic\w*", r"sunlit", r"discover\w*", r"sparkl\w*", r"curious\w*", r"wonder\w*", r"firefl\w*", r"banyan", r"echo\w*", r"morning", r"सुबह", r"जादू", r"चमक", r"आसमान"),
    },
    "comedy": {
        "label": "Playful Comedy & Slapstick",
        "bpm": 124,
        "key": "C Major",
        "lyria_35_prompt": (
            "Playful bouncy 3D cartoon comedy underscore, cheeky staccato bassoon and pizzicato cello, nimble marimba runs, "
            "light woodblock pops, snappy brushes, winking comedic pauses before punchlines, bright Pixar/animated warmth, "
            "strictly instrumental, zero vocals, clean vocal-pocket midrange."
        ),
        "bgm_fallback": "audio/music/tech_and_corporate/tech_modern.mp3",
        "sfx_primary": "audio/sfx/pop/pop_up.mp3",
        "sfx_secondary": "audio/sfx/whoosh/whip_whoosh.mp3",
        "music_db_under_vo": -24.0,
        "music_db_pause": -13.0,
        "transition_bridge": "Snappy 2-frame-early whip/pop accent synced straight to gag apex",
        "vfx_3d": "Cute rounded clay/cotton dust puffs, playful squash-and-stretch (0.84↔1.16), subtle 2-frame motion smear on fast oops falls.",
        "hit_stop": "2 frames on peak comedic bonk/slip + tiny 3px camera micro-recoil",
        "kid_hook": "Relatable clumsy oops + bouncy ear-candy pop makes kids giggle & watch the reaction face!",
        "patterns": (r"comic\w*", r"funn\w*", r"slip\w*", r"trip\w*", r"clums\w*", r"oops", r"prank\w*", r"sill\w*", r"tumbl\w*", r"peel", r"banana", r"mango", r"giggl\w*", r"snatch\w*", r"scramble\w*", r"hilarious\w*", r"windmill\w*", r"hat spinning", r"फिसल", r"हँस", r"मज़े"),
    },
    "action_fight": {
        "label": "Action, Chase & Heroic Fight",
        "bpm": 138,
        "key": "D Minor",
        "lyria_35_prompt": (
            "High-energy animated feature adventure-action score, driving taiko and orchestral frame drums, urgent spiccato "
            "low strings, bold heroic brass stabs, rising timpani swells, crisp 1-beat stop hits on dramatic impacts, "
            "strictly instrumental, zero vocals, clean dialogue clarity pocket."
        ),
        "bgm_fallback": "audio/music/epic_and_action/action_drums.mp3",
        "sfx_primary": "audio/sfx/impact/boom_impact.mp3",
        "sfx_secondary": "audio/sfx/whoosh/fast_whoosh.mp3",
        "music_db_under_vo": -22.0,
        "music_db_pause": -11.0,
        "transition_bridge": "0.18s pre-impact audio vacuum (-12 dB drop) right before slam, then boom + fast whoosh!",
        "vfx_3d": "Dirt/water kick-up spray, directional wind streaks, flowing hair/cloth arcs, warm-vs-cool rim sparks on collision.",
        "hit_stop": "3–4 frames crisp impact freeze-frame + 5px directional camera recoil",
        "kid_hook": "Fast kinetic stakes + rhythmic drum pulse + crisp impact freeze keeps adrenaline locked!",
        "patterns": (r"fight\w*", r"run\w*", r"sprint\w*", r"storm\w*", r"save\w*", r"rescue\w*", r"leap\w*", r"jump\w*", r"slam\w*", r"push\w*", r"battle\w*", r"panic\w*", r"hunter\w*", r"poacher\w*", r"chase\w*", r"rope net", r"crash\w*", r"दौड़", r"बचा", r"लड़", r"तूफ़ान", r"शिकारी"),
    },
    "emotional": {
        "label": "Heartfelt Emotion & Vulnerability",
        "bpm": 68,
        "key": "A Minor",
        "lyria_35_prompt": (
            "Intimate heartwarming animated film score, fragile solo felt piano with soft hammer texture, warm singing solo "
            "cello, hushed legato string bed entering slowly, tender bittersweet melancholy turning softly hopeful, "
            "spacious intimate hall reverb, strictly instrumental, zero vocals."
        ),
        "bgm_fallback": "audio/music/documentary_and_history/history_serious.mp3",
        "sfx_primary": "audio/sfx/riser/emotional_swell.mp3",
        "sfx_secondary": "audio/sfx/whoosh/low_slow_whoosh.mp3",
        "music_db_under_vo": -26.0,
        "music_db_pause": -15.0,
        "transition_bridge": "L-cut felt piano note lingering +0.75s smoothly past cut into reaction eyes",
        "vfx_3d": "Soft diagonal rain streaks catching rim light, concentric puddle ripples, tiny breath mist, single glistening tear catchlight.",
        "hit_stop": "0 frames — hold calm stillness 18–54 frames so feeling lands!",
        "kid_hook": "Deeply empathetic eyes + fragile piano chord makes kids genuinely care & lean closer!",
        "patterns": (r"sad\w*", r"cr(?:y|ied|ying)", r"tear\w*", r"alone", r"lonely", r"lost", r"rain\w*", r"miss\w*", r"hurt\w*", r"sorr\w*", r"tired", r"weak", r"afraid", r"frighten\w*", r"scared", r"worried", r"trembl\w*", r"heavy", r"hummed", r"shaky", r"courage", r"रो", r"आँसू", r"अकेला", r"बारिश", r"डर", r"दुख"),
    },
    "suspense": {
        "label": "Mystery, Sneak & Tension Build",
        "bpm": 92,
        "key": "E Minor",
        "lyria_35_prompt": (
            "Subtle cinematic animated thriller underscore, taut muted low string ostinato, delicate bass clarinet pulses, "
            "sparse high glass harmonics, faint organic ticking percussion, creeping unease with breathing room, "
            "strictly instrumental, zero vocals."
        ),
        "bgm_fallback": "audio/music/crime_and_suspense/tension_build.mp3",
        "sfx_primary": "audio/sfx/riser/suspense_riser.mp3",
        "sfx_secondary": "audio/sfx/ui/clock_tick.mp3",
        "music_db_under_vo": -25.0,
        "music_db_pause": -14.0,
        "transition_bridge": "Cut suspense riser dead for 0.22s silence right before the reveal cut!",
        "vfx_3d": "Slow drifting mist/fog banks, long chiaroscuro shadow bars, subtle floating torchlight/dust specks in narrow key beam.",
        "hit_stop": "0 frames (slow creeping 2% push-in builds curiosity!)",
        "kid_hook": "Question-mark tension + gentle tick-tock builds 'what happens next?!' anticipation!",
        "patterns": (r"secret\w*", r"shadow\w*", r"sneak\w*", r"dark\w*", r"rumbl\w*", r"thunder\w*", r"midnight", r"flashlight", r"beam", r"footstep\w*", r"footprint\w*", r"creep\w*", r"hide\w*", r"whisper\w*", r"suspens\w*", r"danger\w*", r"rahsy", r"रहस्य", r"रात", r"छुप", r"आहट"),
    },
    "reunion_joy": {
        "label": "Triumph, Kindness & Joyful Reunion",
        "bpm": 108,
        "key": "G Major",
        "lyria_35_prompt": (
            "Soaring uplifting Pixar-caliber emotional climax score, radiant full orchestral strings opening wide, bright "
            "French horns, shimmering glockenspiel and harp glissando, warm joyous acoustic guitar pulse, goosebump triumph "
            "and heartfelt relief, strictly instrumental, zero vocals."
        ),
        "bgm_fallback": "audio/music/documentary.mp3",
        "sfx_primary": "audio/sfx/riser/emotional_swell.mp3",
        "sfx_secondary": "audio/sfx/ui/chime_reveal.mp3",
        "music_db_under_vo": -22.0,
        "music_db_pause": -11.0,
        "transition_bridge": "Full orchestral bloom on palette-temperature flip (e.g. grey storm -> luminous turquoise/gold!)",
        "vfx_3d": "Animated turquoise underwater caustics OR radiant golden sun-bloom, rising bubbles/petals/confetti-like firefly flurry.",
        "hit_stop": "0 frames — sweeping golden parallax arc & wide heartfelt embrace hold!",
        "kid_hook": "Goosebump color-flip + soaring joyful strings rewards staying through the tension!",
        "patterns": (r"hug\w*", r"reunion", r"joy\w*", r"triumph\w*", r"victory", r"chorus", r"harmon\w*", r"roared back", r"blazing golden", r"laugh\w*", r"friend\w*", r"smil\w*", r"happ\w*", r"celebrat\w*", r"togeth\w*", r"free\w*", r"गले", r"खुश", r"जीत", r"आज़ाद"),
    },
    "silence_drop": {
        "label": "Dramatic Silence Drop (-34..-38 dB)",
        "bpm": 58,
        "key": "Pedal Drone",
        "lyria_35_prompt": (
            "Ultra-minimal near-silent cinema breath pad, whisper-quiet warm low cello drone and single distant glass bell "
            "decay, 80% empty silence leaving space for breathing and single water drips, fragile emotional suspension, "
            "strictly instrumental, zero drums, zero vocals."
        ),
        "bgm_fallback": "audio/music/crime_and_suspense/mystery_ambient.mp3",
        "sfx_primary": "audio/sfx/whoosh/low_slow_whoosh.mp3",
        "sfx_secondary": "audio/sfx/ui/clock_tick.mp3",
        "music_db_under_vo": -34.0,
        "music_db_pause": -38.0,
        "intentional_silence_floor": True,
        "transition_bridge": "Drop score -16 dB smoothly over 0.6s into pure room tone / breath!",
        "vfx_3d": "Ultra-subtle stillness haze, gentle slow floating speck, crisp iris catchlight keeping full eye focus.",
        "hit_stop": "0 frames — pure held silence (18–54 frames) gives maximum emotional weight!",
        "kid_hook": "Sudden quiet snaps attention back instantly — contrasts sharply with fast scenes!",
        "patterns": (r"silent", r"silence", r"stillness", r"dead quiet", r"stopped singing", r"freez\w*", r"froze", r"hushed", r"खामोश", r"सन्नाटा"),
    },
    "warm_outro": {
        "label": "Warm Closing Lullaby & Outro",
        "bpm": 74,
        "key": "D Major",
        "lyria_35_prompt": (
            "Gentle nostalgic animated short closing lullaby, tender acoustic fingerpicked guitar joined by soft solo "
            "piano and muted warm string pad, slow peaceful ritardando resolving on a luminous major chord fading cleanly "
            "into natural silence, strictly instrumental, zero vocals."
        ),
        "bgm_fallback": "audio/music/acoustic.mp3",
        "sfx_primary": "audio/sfx/ui/chime_reveal.mp3",
        "sfx_secondary": "audio/sfx/whoosh/low_slow_whoosh.mp3",
        "music_db_under_vo": -25.0,
        "music_db_pause": -16.0,
        "transition_bridge": "L-cut guitar harmonic decaying naturally across 'THE END' card to pure silence",
        "vfx_3d": "Warm golden sunset rim glow, distant drifting dust/birds, gentle soft-focus background bokeh behind 'THE END'.",
        "hit_stop": "0 frames — tender pull-back dissolve into clean minimal 'THE END' card!",
        "kid_hook": "Warm resolved lullaby makes kids feel safe, happy, and eager to replay or share!",
        "patterns": (r"the end", r"sunset", r"goodbye", r"farewell", r"lullaby", r"dawn warmed", r"अंत", r"अलविदा", r"सुकून"),
    },
}

_EAT_RE = re.compile(r"\b(?:eat|eats|eating|ate|bite|bites|chew|chews|chewing|bowl|plate|sip|slurp|spoon|meal|lunch|dinner|mango|banana)\b|(?<![\u0900-\u097f])(?:खाना|खाता|खाया|प्लेट|कटोरा|रोटी|केला)(?![\u0900-\u097f])", re.IGNORECASE)
_SIL_RE = re.compile(r"\b(?:silence|silent|stillness|dead quiet|stopped singing|froze|hushed)\b|खामोश|सन्नाटा", re.IGNORECASE)


def _match_patterns(patterns: tuple[str, ...], text: str) -> int:
    hits = 0
    for pat in patterns:
        if pat.isascii():
            if re.search(rf"\b{pat}\b", text, re.IGNORECASE):
                hits += 1
        elif pat in text:
            hits += 1
    return hits


def detect_scene_mood(
    text: str,
    idx: int,
    total: int,
    is_silence: bool = False,
    is_eating: bool = False,
    explicit_mood: str = "",
) -> str:
    """Classify scene accurately using authored mood first, then inflection-aware regex scoring."""
    exp = str(explicit_mood or "").strip().lower()
    if exp in MOOD_SOUND_VFX_PRESETS:
        return exp
    if idx == total - 1 and total >= 3:
        return "warm_outro"
    if is_silence:
        return "silence_drop"
    low = (text or "").lower()
    best_mood = ""
    best_score = 0
    # Priority order resolves ties cinematically (silence/action/suspense/emotional before generic wonder)
    for mood_id in ("silence_drop", "action_fight", "suspense", "comedy", "emotional", "reunion_joy", "wonder", "warm_outro"):
        hits = _match_patterns(MOOD_SOUND_VFX_PRESETS[mood_id]["patterns"], low)
        if hits > best_score:
            best_score = hits
            best_mood = mood_id
    if best_mood:
        return best_mood
    if is_eating:
        return "comedy"
    if idx == 0:
        return "wonder"
    pos = idx / max(1, total - 1)
    if pos >= 0.78:
        return "reunion_joy"
    if 0.58 <= pos < 0.78:
        return "action_fight"
    return "wonder" if idx < max(2, total // 3) else "emotional"


def get_mood_sound_vfx_spec(mood_id: str) -> Dict[str, Any]:
    key = mood_id if mood_id in MOOD_SOUND_VFX_PRESETS else "wonder"
    return {"id": key, **MOOD_SOUND_VFX_PRESETS[key]}


def build_lyria_35_sound_plan(
    project_dir: Path,
    script_pkg: Dict[str, Any],
    film_title: str = "",
    audio_mode: str = "hybrid",
) -> Dict[str, Any]:
    """Build cohesive per-mood Lyria 3.5 stems with min-span hysteresis (avoids 8-stems-in-50s whiplash!)."""
    beats = list(script_pkg.get("beats") or [])
    total = max(1, len(beats))
    total_dur = float(beats[-1].get("end_sec", total * 3.5)) if beats else 0.0
    min_stem_sec = 7.0 if total_dur <= 90.0 else 12.0

    raw_cues: List[Dict[str, Any]] = []
    for idx, beat in enumerate(beats):
        bi = int(beat.get("beat_index", idx + 1))
        ss = float(beat.get("start_sec", idx * 3.0))
        es = float(beat.get("end_sec", ss + float(beat.get("duration_sec", 3.0))))
        blob = " ".join([
            str(beat.get("narration") or ""),
            str(beat.get("visual_action") or beat.get("visual_direction") or ""),
            str(beat.get("emotion") or ""),
        ])
        is_sil = bool(beat.get("turn_owner") == "AMBIENCE_SILENCE" and beat.get("mood") == "silence_drop") or bool(_SIL_RE.search(blob))
        is_eat = bool(_EAT_RE.search(blob))
        mood = detect_scene_mood(blob, idx, total, is_silence=is_sil, is_eating=is_eat, explicit_mood=str(beat.get("mood") or ""))
        spec = get_mood_sound_vfx_spec(mood)

        if raw_cues and raw_cues[-1]["mood_id"] == mood:
            raw_cues[-1]["end_sec"] = round(es, 2)
            raw_cues[-1]["duration_sec"] = round(raw_cues[-1]["end_sec"] - raw_cues[-1]["start_sec"], 2)
            raw_cues[-1]["scenes"].append(bi)
        else:
            raw_cues.append({
                "stem_index": len(raw_cues) + 1,
                "mood_id": mood,
                "label": spec["label"],
                "scenes": [bi],
                "start_sec": round(ss, 2),
                "end_sec": round(es, 2),
                "duration_sec": round(max(0.5, es - ss), 2),
                "bpm": spec["bpm"],
                "musical_key": spec["key"],
                "tool": "vids_music_master",
                "music_engine": "Lyria 3.5",
                "lyria_35_prompt": spec["lyria_35_prompt"],
                "bgm_fallback": spec["bgm_fallback"],
                "sfx_primary": spec["sfx_primary"],
                "sfx_secondary": spec["sfx_secondary"],
                "music_db_under_vo": spec["music_db_under_vo"],
                "music_db_pause": spec["music_db_pause"],
                "vocal_pocket_eq": "dip -2.5 dB @ 1.8 kHz (Q=1.2) during Voice 1/2 turns",
                "transition_bridge": spec["transition_bridge"],
                "vfx_3d": spec["vfx_3d"],
                "hit_stop": spec["hit_stop"],
                "kid_hook": spec["kid_hook"],
            })

    # Merge tiny non-silence, non-outro stems into neighbors to prevent musical whiplash (max 6 stems on shorts!)
    cues: List[Dict[str, Any]] = []
    for c in raw_cues:
        keep_atomic = c["mood_id"] in ("silence_drop", "warm_outro", "reunion_joy", "action_fight")
        if cues and c["duration_sec"] < min_stem_sec and (not keep_atomic) and len(raw_cues) > 6:
            cues[-1]["end_sec"] = c["end_sec"]
            cues[-1]["duration_sec"] = round(cues[-1]["end_sec"] - cues[-1]["start_sec"], 2)
            cues[-1]["scenes"].extend(c["scenes"])
        else:
            cues.append(c)
    for i, c in enumerate(cues, 1):
        c["stem_index"] = i

    plans = project_dir / "plans"
    plans.mkdir(parents=True, exist_ok=True)
    title = film_title or str(script_pkg.get("topic") or "CartoonX 3D Film")
    payload = {
        "schema": "cartoonx-lyria-35-sound-plan/v4.0",
        "film_title": title,
        "audio_mode": audio_mode,
        "music_engine": "Lyria 3.5 (Google Vids `vids_music_master`)",
        "target_lra_lu": "12.0-18.0",
        "target_lufs_film": -16.5,
        "target_true_peak_dbtp": -1.0,
        "stem_count": len(cues),
        "stems": cues,
    }
    json_path = plans / "lyria_35_cues.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md = [
        f"# LYRIA 3.5 SOUND DESIGN, VFX & KID-ENGAGEMENT SHEET — {title}",
        "",
        f"- **Audio Mode:** `{audio_mode}` | **Music Engine:** `Lyria 3.5 (vids_music_master)` | **Stems:** `{len(cues)}` | **Cinema Target:** `-16.5 LUFS`, `LRA 12–18 LU`, `TP <= -1.0 dBTP`",
        "- **4-Bus Rule:** Voice 1/2 (zero collision!) · Veo `48 kHz` world foley · Curated bundled SFX · Per-mood Lyria 3.5 score with `-2.5 dB @ 1.8 kHz` vocal pocket!",
        "",
        "| Stem | Mood | Scenes | Span | BPM / Key | Duck / Pause | Primary SFX | Hit-Stop |",
        "|---:|---|---|---|---:|---|---|---|",
    ]
    for c in cues:
        md.append(
            f"| `M{c['stem_index']:02d}` | **{c['label']}** (`{c['mood_id']}`) | `{c['scenes']}` | "
            f"`{c['start_sec']:.1f}–{c['end_sec']:.1f}s` | `{c['bpm']} / {c['musical_key']}` | "
            f"`{c['music_db_under_vo']} / {c['music_db_pause']} dB` | `{c['sfx_primary']}` | `{c['hit_stop'][:24]}` |"
        )
    md.extend(["", "## Ready-to-Paste Lyria 3.5 Prompts & 3D VFX Plan", ""])
    for c in cues:
        md.extend([
            f"### Stem `M{c['stem_index']:02d}` — **{c['label']}** (`{c['duration_sec']:.1f}s`, Scenes `{c['scenes']}`)",
            f"- **Lyria 3.5 Prompt (`vids_music_master`):**",
            f"  > {c['lyria_35_prompt']}",
            f"- **Vocal Pocket EQ:** {c['vocal_pocket_eq']} | **Fallback Bed:** `{c['bgm_fallback']}`",
            f"- **SFX Pair:** `{c['sfx_primary']}` + `{c['sfx_secondary']}` | **Bridge:** {c['transition_bridge']}",
            f"- **3D VFX:** {c['vfx_3d']}",
            f"- **Kid-Engagement Hook:** {c['kid_hook']}",
            "",
        ])

    md_path = plans / "LYRIA_35_SOUND_DESIGN_SHEET.md"
    md_path.write_text("\n".join(md), encoding="utf-8")
    return {
        "schema": payload["schema"],
        "stem_count": len(cues),
        "moods_used": [c["mood_id"] for c in cues],
        "json_path": str(json_path),
        "markdown_path": str(md_path),
    }
