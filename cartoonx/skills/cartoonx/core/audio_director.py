"""
Backend Subsystem 5: Cinematic Beat-Mapped SFX Sound Design & Niche-Aware Sidechain BGM Audio Director (v3.1.0).

Built for Hollywood/Netflix/Viral Reel storytelling across ALL 14 genres (30s Reels to 30 min Documentaries):
  - 28 bundled standalone studio SFX + 8 genre BGM beds directly inside `skills/cartoonx/audio/`
    (zero silent renders on Android Phones, Windows, Linux, or macOS!)
  - 3 Calibrated SFX Intensity Profiles (`--sfx-intensity auto|cinema|dynamic|subtle`):
      * `cinema` (default for Shorts/Reels & story/drama/thriller/mythology/sci-fi/moral/commercial):
          - Punchy, clear, non-clipping cinema SFX (-18.5 dB to -14.5 dB, 6.8–9.5 kHz air)
          - Adaptive spacing: ~2.6s on Shorts/Reels (8–15 ear-candy hits in 30–60s!), ~5.5s on Long-Form
          - Automatically scores narration emotions & actions (English + Hindi + Hinglish):
              1. `intro_pulse`        : Sub-bass hook opener at t=0.0s
              2. `dramatic_hit`       : Impact boom/hit on shatters, crashes, shocks, yelling, betrayals, twists
              3. `tension_riser`      : Suspense riser on secrets, midnight, countdowns, diaries, reveals
              4. `emotional_swell`    : Lush string/air swell on tears, hugs, forgiveness, heart-touching morals
              5. `clock_tick`         : Time-pressure tick on seconds/deadlines/watches/late beats
              6. `story_foley`        : Phone ping, typing, camera flash/shutter, chime reveal matched to words
              7. `transition_whoosh`  : Whip/fast/cinematic whoosh bridging `xfade` / whip / zoom scene cuts (-0.12s seam!)
              8. `cutout_highlight_soft` : Crisp UI pop / shutter / paper sweep on motion graphics
              9. `scene_change_soft`  : Act / chapter breath whoosh
             10. `zoom_air_soft`      : Smooth air swell on dramatic push-in / pull-out moves
      * `dynamic` (high-energy viral Reels/Ads/Action): 2.0s spacing on Shorts, -14.0 dB ceiling
      * `subtle`  (quiet calm investigative long-form): -19.2 dB ceiling, 10.0s spacing
  - Unified 48kHz stereo float resampling + smooth sidechaincompress ducking (attack 35ms, release 480ms)
  - Broadcast YouTube/Reels -14.0 LUFS / -1.0 dBTP EBU R128 mastering
"""

from __future__ import annotations

import re

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .niches import get_niche_bible
from .platform_env import resolve_audio_asset_file

CINEMA_SFX_PROFILE: Dict[str, Dict[str, Any]] = {
    "intro_pulse": {
        "manifest_cue": "impact",
        "gain_db": -15.5,
        "subtle_gain_db": -19.2,
        "lowpass_hz": 7200,
        "subtle_lowpass_hz": 3800,
        "purpose": "Sub-bass hook anchor on Opening Cold-Open Beat 1",
    },
    "dramatic_hit": {
        "manifest_cue": "dramatic_hit",
        "gain_db": -14.8,
        "subtle_gain_db": -19.2,
        "lowpass_hz": 8500,
        "subtle_lowpass_hz": 4200,
        "purpose": "Cinematic boom/impact hit on shocks, crashes, shatters, anger, betrayals, and plot twists",
    },
    "tension_riser": {
        "manifest_cue": "riser",
        "gain_db": -16.5,
        "subtle_gain_db": -20.0,
        "lowpass_hz": 7600,
        "subtle_lowpass_hz": 4000,
        "purpose": "Suspense riser building anticipation into secrets, countdowns, mysteries, and climaxes",
    },
    "emotional_swell": {
        "manifest_cue": "emotional_swell",
        "gain_db": -17.0,
        "subtle_gain_db": -20.5,
        "lowpass_hz": 8200,
        "subtle_lowpass_hz": 4400,
        "purpose": "Warm string/air swell underscoring tearful realizations, forgiveness, and heartfelt morals",
    },
    "clock_tick": {
        "manifest_cue": "clock_tick",
        "gain_db": -17.2,
        "subtle_gain_db": -20.5,
        "lowpass_hz": 7800,
        "subtle_lowpass_hz": 4400,
        "purpose": "Crisp ticking-clock urgency pulse on time-pressure / countdown / deadline story moments",
    },
    "story_foley": {
        "manifest_cue": "alert",
        "gain_db": -16.2,
        "subtle_gain_db": -20.0,
        "lowpass_hz": 9000,
        "subtle_lowpass_hz": 4600,
        "purpose": "Narrative foley accent matched to phone alerts, messages, typing, camera flashes, or chimes",
    },
    "transition_whoosh": {
        "manifest_cue": "whip_whoosh",
        "gain_db": -16.8,
        "subtle_gain_db": -20.8,
        "lowpass_hz": 7400,
        "subtle_lowpass_hz": 4000,
        "purpose": "Directional whip/cinematic whoosh bridging dynamic visual scene cuts seamlessly",
    },
    "cutout_highlight_soft": {
        "manifest_cue": "paper_flip",
        "gain_db": -17.0,
        "subtle_gain_db": -20.5,
        "lowpass_hz": 7500,
        "subtle_lowpass_hz": 4400,
        "purpose": "Crisp pop/shutter/paper accent synced to 2.5D motion graphic or cutout card entrance",
    },
    "scene_change_soft": {
        "manifest_cue": "transition",
        "gain_db": -17.2,
        "subtle_gain_db": -20.0,
        "lowpass_hz": 6800,
        "subtle_lowpass_hz": 4000,
        "purpose": "Smooth atmospheric transition breath on major Act or location shifts",
    },
    "zoom_air_soft": {
        "manifest_cue": "transition",
        "gain_db": -18.5,
        "subtle_gain_db": -22.0,
        "lowpass_hz": 6400,
        "subtle_lowpass_hz": 3600,
        "purpose": "Subtle warm air sweep on dramatic focal push-ins or reveal pull-outs",
    },
}

# Backward-compatible alias
LOW_SOUND_SFX_PROFILE = CINEMA_SFX_PROFILE

SFX_ROTATION_POOLS: Dict[str, List[str]] = {
    "intro_pulse": [
        "audio/sfx/riser/bass_riser.mp3",
        "audio/sfx/impact/boom_impact.mp3",
        "audio/sfx/riser/riser_deep.mp3",
    ],
    "dramatic_hit": [
        "audio/sfx/impact/dramatic_hit_1.mp3",
        "audio/sfx/impact/boom_impact.mp3",
        "audio/sfx/impact/dramatic_hit_2.mp3",
        "audio/sfx/impact/punch_hit.mp3",
        "audio/sfx/impact/snap_hit.mp3",
    ],
    "tension_riser": [
        "audio/sfx/riser/suspense_riser.mp3",
        "audio/sfx/riser/riser_deep.mp3",
        "audio/sfx/riser/bass_riser.mp3",
        "audio/sfx/riser/glitch_riser.mp3",
    ],
    "emotional_swell": [
        "audio/sfx/riser/emotional_swell.mp3",
        "audio/sfx/riser/smooth_riser.mp3",
    ],
    "clock_tick": [
        "audio/sfx/ui/clock_tick.mp3",
        "audio/sfx/click/transition_click.mp3",
    ],
    "foley_alert": [
        "audio/sfx/ui/alert_ping.mp3",
        "audio/sfx/pop/soft_pop.mp3",
    ],
    "foley_typing": [
        "audio/sfx/ui/typing_ui.mp3",
    ],
    "foley_camera": [
        "audio/sfx/camera/camera_flash.mp3",
        "audio/sfx/camera/camera_shutter.mp3",
    ],
    "foley_chime": [
        "audio/sfx/ui/chime_reveal.mp3",
        "audio/sfx/pop/pop_up.mp3",
    ],
    "transition_whoosh": [
        "audio/sfx/whoosh/whip_whoosh.mp3",
        "audio/sfx/whoosh/fast_whoosh.mp3",
        "audio/sfx/whoosh/cinematic_whoosh.mp3",
        "audio/sfx/whoosh/paper_whoosh.mp3",
        "audio/sfx/whoosh/fire_whoosh.mp3",
    ],
    "cutout_polaroid": [
        "audio/sfx/camera/camera_shutter.mp3",
        "audio/sfx/camera/camera_flash.mp3",
        "audio/sfx/pop/pop_up.mp3",
    ],
    "cutout_metric": [
        "audio/sfx/pop/pop_up.mp3",
        "audio/sfx/pop/icon_pop_up_ui_sfx_05.mp3",
        "audio/sfx/ui/slide_in_ui_sfx_02.mp3",
    ],
    "cutout_paper": [
        "audio/sfx/whoosh/paper_whoosh.mp3",
        "audio/sfx/whoosh/low_slow_whoosh.mp3",
        "audio/sfx/whoosh/cinematic_whoosh.mp3",
    ],
    "scene_change_soft": [
        "audio/sfx/whoosh/cinematic_whoosh.mp3",
        "audio/sfx/whoosh/low_slow_whoosh.mp3",
        "audio/sfx/whoosh/fast_whoosh.mp3",
    ],
    "zoom_air_soft": [
        "audio/sfx/whoosh/low_slow_whoosh.mp3",
        "audio/sfx/riser/smooth_riser.mp3",
        "audio/sfx/whoosh/paper_whoosh.mp3",
    ],
}

# Bilingual (English + Hindi + Hinglish) narrative SFX trigger dictionaries
_IMPACT_KEYWORDS = (
    "shatter", "shattered", "broke", "broken", "slam", "slammed", "crash", "crashed", "shock",
    "shocked", "stunned", "scream", "shout", "yell", "yelled", "angry", "furious", "rage",
    "throw", "threw", "fall", "fell", "collapse", "collapsed", "explode", "explosion", "bang",
    "slap", "hit", "betray", "betrayal", "scam", "fraud", "arrest", "raid", "vanish", "vanished",
    "breaking news", "derail", "died", "dead", "murder", "attack", "war", "thunder", "trap",
    "पटक", "टूटा", "टूटी", "टूट", "चकनाचूर", "फेंक", "चिल्ला", "गुस्सा", "भड़क", "क्रैश",
    "धोखा", "झटका", "अचानक", "ब्रेकिंग", "बर्बाद", "तबाह", "गिरफ्तार", "छापा", "ख़त्म", "खत्म",
    "हैरान", "दंग", "चौंका", "हिल गया", "सन्नाटा", "आग", "तूफ़ान",
)
_TENSION_KEYWORDS = (
    "secret", "hidden", "mystery", "midnight", "shadow", "dark", "haunted", "ghost", "cursed",
    "diary", "opened", "box", "trunk", "letter", "clue", "whisper", "creep", "stalk", "danger",
    "warning", "suspense", "nobody knew", "what happened next", "but then", "suddenly", "twist",
    "राज़", "राज", "छिपा", "रहस्य", "आधी रात", "अंधेरा", "भूत", "डायरी", "बक्सा", "खोला",
    "खतरा", "साया", "लेकिन", "तभी", "मगर", "असली सच", "किसी को नहीं पता",
)
_EMOTIONAL_KEYWORDS = (
    "tear", "tears", "cry", "cried", "crying", "hug", "hugged", "forgive", "forgiveness",
    "sorry", "regret", "heart", "love", "mother", "father", "parents", "family", "memories",
    "memory", "lesson", "moral", "kindness", "saved", "destiny", "smile", "smiling", "peace",
    "together", "proud", "sacrifice", "never judge", "patience",
    "आँसू", "आंसू", "रो", "रोया", "रोने", "गले", "माफ़ी", "माफी", "पछतावा", "दिल", "प्यार",
    "माँ", "मां", "पिता", "परिवार", "यादें", "याद", "सीख", "नेकी", "बचा", "क़िस्मत", "किस्मत",
    "मुस्कान", "मुस्कुरा", "त्याग", "धैर्य", "रिश्ते", "अपनों",
)
_CLOCK_KEYWORDS = (
    "second", "seconds", "minute", "minutes", "clock", "watch", "countdown", "late", "deadline",
    "hours", "tick", "timer", "30 sec", "20 sec", "11:45", "8:30",
    "सेकंड", "मिनट", "घड़ी", "काउंटडाउन", "देर", "लेट", "वक्त", "वक़्त", "समय", "घंटे", "बजे",
)
_FOLEY_ALERT_KEYWORDS = (
    "phone", "message", "text", "notification", "call", "ring", "ringing", "screen", "app", "sms", "email", "alert",
    "फ़ोन", "फोन", "मैसेज", "कॉल", "स्क्रीन", "ऐप", "नोटिफिकेशन", "अलार्म",
)
_FOLEY_TYPING_KEYWORDS = (
    "typed", "typing", "keyboard", "spreadsheet", "wrote", "written", "diary entry", "ledger", "computer", "laptop",
    "लिखा था", "लैपटॉप", "टाइप", "हिसाब",
)
_FOLEY_CAMERA_KEYWORDS = (
    "photo", "photograph", "picture", "camera", "framed", "portrait", "polaroid", "newspaper", "headline", "cctv",
    "फ़ोटो", "फोटो", "तस्वीर", "अखबार", "कैमरा",
)
_FOLEY_CHIME_KEYWORDS = (
    "idea", "realized", "realization", "miracle", "success", "victory", "billionaire", "winner", "truth", "golden rule",
    "समझ आया", "असली राज़", "जीत", "चमत्कार", "सफलता",
)

CINEMA_STORY_NICHES = {
    "moral_story", "drama_emotional", "thriller_horror",
    "mythology_epic", "sci_fi_fantasy", "psychology_mind", "commercial",
}

MIN_SFX_COOLDOWN_SEC = 10.0
CUTOUT_SFX_MIN_GAP_SEC = 5.5
MAX_LOW_SFX_GAIN_DB = -19.0
MAX_CINEMA_SFX_GAIN_DB = -13.5
ALLOWED_SPARSE_SFX_CUES = tuple(CINEMA_SFX_PROFILE.keys())


def _kw_match(keywords: tuple, text_low: str) -> bool:
    for kw in keywords:
        if kw.isascii():
            if re.search(rf"\b{re.escape(kw)}\b", text_low):
                return True
        elif kw in text_low:
            return True
    return False


def resolve_sfx_intensity(sfx_intensity: str, niche: str, total_dur: float) -> str:
    req = str(sfx_intensity or "auto").strip().lower()
    if req in ("cinema", "dynamic", "subtle"):
        return req
    if total_dur <= 125.0 or niche in CINEMA_STORY_NICHES:
        return "cinema"
    return "subtle"


def collect_valid_manifest_files(manifest: Dict[str, Any]) -> set:
    valid = set()
    for cat in manifest.get("sfx_library", {}).values():
        valid.update(cat.get("files", []))
    for tracks in manifest.get("bgm_library", {}).values():
        if isinstance(tracks, list):
            for item in tracks:
                if isinstance(item, dict) and item.get("file"):
                    valid.add(item["file"])
                elif isinstance(item, str):
                    valid.add(item)
    for fonts in manifest.get("fonts_library", {}).values():
        valid.update(fonts)
    for v in manifest.get("defaults", {}).values():
        if isinstance(v, str):
            valid.add(v)
    return valid


def resolve_bgm_asset(preferred_path: str, manifest: Dict[str, Any], role: str) -> str:
    valid = collect_valid_manifest_files(manifest)
    if preferred_path in valid:
        return preferred_path
    return manifest["defaults"]["intro_bgm"] if role == "intro" else manifest["defaults"]["main_bgm"]


def _pick_sfx_asset(pool_key: str, fallback: str, valid_files: set, step_idx: int) -> str:
    cands = [p for p in SFX_ROTATION_POOLS.get(pool_key, []) if p in valid_files]
    if cands:
        return cands[step_idx % len(cands)]
    raw_pool = SFX_ROTATION_POOLS.get(pool_key, [])
    if raw_pool:
        return raw_pool[step_idx % len(raw_pool)]
    return fallback


def _detect_narrative_sfx_cue(
    beat: Dict[str, Any],
    idx: int,
    total_beats: int,
    act: int,
    prev_act: int,
    intensity: str,
) -> Tuple[Optional[str], str, float]:
    """
    Map beat narration, explicit storyboard `sfx_cue`, story role, and transition to
    (cue_key, pool_key, timing_offset_sec).
    """
    explicit = str(beat.get("sfx_cue") or "").strip().lower()
    if explicit and explicit in CINEMA_SFX_PROFILE:
        explicit_pool_map = {
            "story_foley": "foley_chime",
            "cutout_highlight_soft": "cutout_paper",
        }
        pool = explicit if explicit in SFX_ROTATION_POOLS else explicit_pool_map.get(explicit, "scene_change_soft")
        return explicit, pool, 0.0

    text = str(beat.get("narration") or "")
    low = text.lower()
    role = str(beat.get("story_beat_role") or "")
    t_hint = str(beat.get("transition_hint") or "").strip().lower()
    cut = beat.get("evidence_cutout")
    bi = int(beat.get("beat_index") or (idx + 1))

    # 1. Opening Cold-Open Hook Sting
    if bi == 1 or beat.get("overlay", {}).get("placement") == "intro_center":
        return "intro_pulse", "intro_pulse", 0.0

    # 2. Motion-Graphic / Evidence Cutout Entrance
    if cut:
        design = str(cut.get("design") or "")
        if design == "polaroid_pin":
            return "cutout_highlight_soft", "cutout_polaroid", 0.18
        if design in ("metric_badge", "stat_callout", "growth_chart", "comparison_card", "timeline_milestone", "evidence_asset", "number_counter", "apple_kpi_ring"):
            return "cutout_highlight_soft", "cutout_metric", 0.18
        if design in ("chapter_card", "lower_third_subject"):
            return "scene_change_soft", "scene_change_soft", 0.08
        return "cutout_highlight_soft", "cutout_paper", 0.18

    if intensity != "subtle":
        # 3. High-Impact Story Shocks, Shatters, Crashes, Anger, Plot Twists
        if role == "climax_surge" or _kw_match(_IMPACT_KEYWORDS, low):
            return "dramatic_hit", "dramatic_hit", 0.05

        # 4. Specific Story Foley (Phone Ping, Camera Flash, Typing, Realization Chime)
        if _kw_match(_FOLEY_ALERT_KEYWORDS, low):
            return "story_foley", "foley_alert", 0.12
        if _kw_match(_FOLEY_CAMERA_KEYWORDS, low):
            return "story_foley", "foley_camera", 0.12
        if _kw_match(_FOLEY_TYPING_KEYWORDS, low):
            return "story_foley", "foley_typing", 0.12

        # 5. Ticking Clock / Time Pressure
        if _kw_match(_CLOCK_KEYWORDS, low):
            return "clock_tick", "clock_tick", 0.08

        # 6. Emotional Payoff / Heart-Touching Climax or Finale
        if (idx >= total_beats - 2 or role == "circular_aftermath") and _kw_match(_EMOTIONAL_KEYWORDS, low):
            return "emotional_swell", "emotional_swell", 0.05
        if _kw_match(_EMOTIONAL_KEYWORDS, low) and act >= 4:
            return "emotional_swell", "emotional_swell", 0.05

        # 7. Suspense / Mystery / Diary / Secret Riser
        if role == "revelation_twist" or _kw_match(_TENSION_KEYWORDS, low):
            return "tension_riser", "tension_riser", 0.0

        # 8. Realization / Victory Chime
        if _kw_match(_FOLEY_CHIME_KEYWORDS, low):
            return "story_foley", "foley_chime", 0.14

        # 9. Seamless Transition Whoosh bridged right across visual xfade / whip / zoom cuts!
        if t_hint in ("whip_pan", "smooth_left", "smooth_right", "slide_left", "slide_right", "wipe_right", "wipe_left", "zoom_in", "match_cut", "smooth_up", "hblur"):
            return "transition_whoosh", "transition_whoosh", -0.10

    # 10. Major Act / Chapter Shift
    if act != prev_act and act in (2, 4, 5):
        return "scene_change_soft", "scene_change_soft", -0.05

    # 11. Selective Zoom / Motion Breath
    if (
        beat.get("media_role") == "vzoom_image"
        and beat.get("motion_profile") in ("vzoom_in_smooth", "subbeat_punch_zoom", "whip_settle_push", "push_in", "push_in_low", "pull_out")
    ) or t_hint in ("fade", "dissolve", "crossfade"):
        return ("transition_whoosh", "transition_whoosh", -0.08) if intensity != "subtle" else ("zoom_air_soft", "zoom_air_soft", 0.0)

    return None, "scene_change_soft", 0.0


def build_audio_direction_plan(
    script_pkg: Dict[str, Any],
    manifest: Dict[str, Any],
    vo_audio_path: str = "media/audio/voiceover.mp3",
    use_bgm: bool = True,
    use_sfx: bool = True,
    sfx_intensity: str = "auto",
    custom_bgm_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Build deterministic Beat-Mapped Cinematic SFX cue list + Niche-Matched Sidechain BGM schedule.
    Automatically matches story emotion, shocks, suspense, foley, and visual transitions to crisp
    bundled SFX (or clean pure-VO mode when `--no-bgm --no-sfx` is passed).
    """
    niche = str(script_pkg.get("niche") or "drama_emotional")
    niche_bible = get_niche_bible(niche)
    bgm_profile = niche_bible["bgm_profile"]
    cue_map = manifest.get("sfx_cue_map", {})
    valid_files = collect_valid_manifest_files(manifest)
    beats = script_pkg.get("beats", [])
    total_dur = float(script_pkg.get("estimated_runtime_sec", 0.0))

    eff_intensity = resolve_sfx_intensity(sfx_intensity, niche, total_dur)
    if eff_intensity == "subtle":
        base_cooldown = MIN_SFX_COOLDOWN_SEC
        priority_cooldown = CUTOUT_SFX_MIN_GAP_SEC
        max_gain_cap = MAX_LOW_SFX_GAIN_DB
    elif eff_intensity == "dynamic":
        base_cooldown = 2.0 if total_dur <= 105.0 else 4.2
        priority_cooldown = 1.6 if total_dur <= 105.0 else 3.2
        max_gain_cap = MAX_CINEMA_SFX_GAIN_DB
    else:  # cinema (default)
        base_cooldown = 2.6 if total_dur <= 105.0 else (4.5 if total_dur <= 300.0 else 6.5)
        priority_cooldown = 2.0 if total_dur <= 105.0 else 3.8
        max_gain_cap = MAX_CINEMA_SFX_GAIN_DB

    sfx_events: List[Dict[str, Any]] = []
    last_sfx_sec = -base_cooldown
    prev_act = -1
    act_spans: Dict[int, List[float]] = {}
    pool_counters: Dict[str, int] = {}
    total_beats = len(beats)

    for idx, beat in enumerate(beats):
        act = int(beat["act_number"])
        start_s = float(beat["start_sec"])
        end_s = float(beat["end_sec"])
        if act not in act_spans:
            act_spans[act] = [start_s, end_s]
        else:
            act_spans[act][1] = max(act_spans[act][1], end_s)

        chosen_key, pool_key, offset_s = _detect_narrative_sfx_cue(
            beat, idx, total_beats, act, prev_act, eff_intensity
        )

        is_priority = chosen_key in ("intro_pulse", "dramatic_hit", "story_foley", "cutout_highlight_soft", "emotional_swell")
        required_gap = priority_cooldown if is_priority else base_cooldown
        if eff_intensity == "subtle" and chosen_key == "zoom_air_soft":
            required_gap = MIN_SFX_COOLDOWN_SEC * 1.35

        at_sec = round(max(0.0, start_s + offset_s), 3)
        if use_sfx and chosen_key and (at_sec - last_sfx_sec) >= required_gap:
            prof = CINEMA_SFX_PROFILE[chosen_key]
            m_cue = cue_map.get(prof["manifest_cue"]) or cue_map.get("transition") or {"preferred": "audio/sfx/whoosh/cinematic_whoosh.mp3"}
            cnt = pool_counters.get(pool_key, 0)
            pool_counters[pool_key] = cnt + 1
            asset_path = _pick_sfx_asset(pool_key, m_cue["preferred"], valid_files, cnt)
            raw_gain = float(prof["subtle_gain_db"] if eff_intensity == "subtle" else prof["gain_db"])
            if eff_intensity == "dynamic":
                raw_gain += 0.8
            lp_hz = int(prof["subtle_lowpass_hz"] if eff_intensity == "subtle" else prof["lowpass_hz"])
            sfx_events.append(
                {
                    "beat_index": beat["beat_index"],
                    "cue": chosen_key,
                    "pool": pool_key,
                    "manifest_cue": prof["manifest_cue"],
                    "asset_path": asset_path,
                    "at_sec": at_sec,
                    "gain_db": round(min(max_gain_cap, raw_gain), 2),
                    "lowpass_hz": lp_hz,
                    "purpose": prof["purpose"],
                }
            )
            last_sfx_sec = at_sec
        prev_act = act

    # BGM Schedule: cohesive 1-2 track arc for shorts (<105s) vs multi-act evolving beds for longform
    intro_end = act_spans.get(0, [0.0, min(10.0, total_dur)])[1]
    bgm_beds: List[Dict[str, Any]] = []

    if not use_bgm:
        pass
    elif custom_bgm_path and str(custom_bgm_path).strip():
        custom_p = Path(str(custom_bgm_path).strip()).expanduser().resolve()
        if not custom_p.is_file():
            raise FileNotFoundError(f"Custom background music file not found: {custom_p}")
        bgm_beds.append(
            {
                "role": "custom_user_bgm",
                "act_range": "Full Video (User Custom BGM)",
                "asset_path": str(custom_p),
                "is_custom": True,
                "start_sec": 0.0,
                "end_sec": round(total_dur, 3),
                "duck_under_vo_db": -23.5,
                "pause_swell_db": -13.5,
                "fade_in_sec": 0.6,
                "fade_out_sec": 1.5,
                "loop": True,
            }
        )
    elif total_dur < 105.0:
        intro_dur = max(0.0, intro_end)
        if intro_dur >= 4.0 and bgm_profile["intro"] != bgm_profile["act_1_2"]:
            bgm_beds.append(
                {
                    "role": "intro_bgm",
                    "act_range": "Act 0",
                    "asset_path": resolve_bgm_asset(bgm_profile["intro"], manifest, "intro"),
                    "start_sec": 0.0,
                    "end_sec": round(min(total_dur, intro_end + 1.4), 3),
                    "duck_under_vo_db": -22.5,
                    "pause_swell_db": -13.0,
                    "fade_in_sec": 0.35,
                    "fade_out_sec": 1.6,
                    "loop": True,
                }
            )
            main_start = max(0.0, intro_end - 0.8)
        else:
            main_start = 0.0
        if total_dur > main_start + 0.5:
            bgm_beds.append(
                {
                    "role": "main_cohesive",
                    "act_range": "Acts 1-6",
                    "asset_path": resolve_bgm_asset(bgm_profile["act_1_2"], manifest, "main"),
                    "start_sec": round(main_start, 3),
                    "end_sec": round(total_dur, 3),
                    "duck_under_vo_db": -24.0,
                    "pause_swell_db": -14.0,
                    "fade_in_sec": 1.0 if main_start > 0 else 0.35,
                    "fade_out_sec": 1.5,
                    "loop": True,
                }
            )
    else:
        bgm_beds.append(
            {
                "role": "intro_bgm",
                "act_range": "Act 0",
                "asset_path": resolve_bgm_asset(bgm_profile["intro"], manifest, "intro"),
                "start_sec": 0.0,
                "end_sec": round(min(total_dur, intro_end + 1.5), 3),
                "duck_under_vo_db": -22.5,
                "pause_swell_db": -12.5,
                "fade_in_sec": 0.4,
                "fade_out_sec": 1.8,
                "loop": True,
            }
        )
        segments = [
            ("act_1_2", "Acts 1-2", bgm_profile["act_1_2"], [1, 2]),
            ("act_3_4", "Acts 3-4", bgm_profile["act_3_4"], [3, 4]),
            ("act_5", "Act 5 Climax", bgm_profile["act_5"], [5]),
            ("act_6", "Act 6 Aftermath", bgm_profile["act_6"], [6]),
        ]
        for role_key, label, track_path, acts_in_seg in segments:
            present = [act_spans[a] for a in acts_in_seg if a in act_spans]
            if not present:
                continue
            seg_start = max(0.0, min(s[0] for s in present) - 1.0)
            seg_end = min(total_dur, max(s[1] for s in present) + 1.0)
            if seg_end <= seg_start + 0.5:
                continue
            bgm_beds.append(
                {
                    "role": role_key,
                    "act_range": label,
                    "asset_path": resolve_bgm_asset(track_path, manifest, "main"),
                    "start_sec": round(seg_start, 3),
                    "end_sec": round(seg_end, 3),
                    "duck_under_vo_db": -24.5,
                    "pause_swell_db": -14.0,
                    "fade_in_sec": 1.6,
                    "fade_out_sec": 1.9,
                    "loop": True,
                }
            )

    return {
        "schema": "video-project-audio-plan/v3",
        "niche": niche,
        "use_bgm": bool(use_bgm),
        "use_sfx": bool(use_sfx),
        "sfx_intensity": eff_intensity,
        "voiceover": {
            "source_path": vo_audio_path,
            "highpass_hz": 80,
            "compressor": "threshold=-18dB:ratio=3:attack=15:release=180",
            "gain_db": 0.0,
        },
        "standards": {
            "target_lufs": -14.0,
            "true_peak_dbtp": -1.0,
            "bgm_ducked_db": -24.0,
            "bgm_pause_swell_db": -14.0,
            "sfx_range_db": [-22.0, max_gain_cap],
            "max_sfx_gain_db": max_gain_cap,
            "min_sfx_cooldown_sec": base_cooldown,
            "priority_sfx_cooldown_sec": priority_cooldown,
            "sfx_rule": (
                f"Beat-mapped {eff_intensity} cinema sound design matching hooks, shocks/impacts, "
                "suspense risers, emotional swells, story foley, and visual transitions cleanly under VO"
            ),
        },
        "sidechain_ducking": {
            "enabled": bool(use_bgm and bgm_beds),
            "key_track": "voiceover",
            "threshold": 0.020,
            "ratio": 6,
            "attack_ms": 35,
            "release_ms": 480,
        },
        "bgm_track": bgm_beds,
        "sfx_track": sfx_events,
    }


def build_ffmpeg_audio_master_cmd(
    audio_plan: Dict[str, Any],
    total_duration_sec: float,
    video_input: Path,
    output_mp4: Path,
    assets_root: Optional[Path],
) -> List[str]:
    """Assemble full FFmpeg audio mix command with unified 48kHz stereo layout, smooth sidechain ducking & -14 LUFS."""
    cmd: List[str] = ["ffmpeg", "-y", "-i", str(video_input)]
    vo_path = Path(audio_plan["voiceover"]["source_path"])
    has_vo = vo_path.exists()
    in_idx = 1
    filters: List[str] = []
    norm_fmt = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
    max_cap = float((audio_plan.get("standards") or {}).get("max_sfx_gain_db", MAX_CINEMA_SFX_GAIN_DB))

    resolved_bgms: List[tuple] = []
    for bed in audio_plan.get("bgm_track", []):
        p = resolve_audio_asset_file(bed["asset_path"], assets_root=assets_root, role="bgm")
        if p:
            resolved_bgms.append((bed, p))

    if has_vo:
        cmd.extend(["-i", str(vo_path)])
        vo_tail = ",asplit=2[vo_bus][vo_key]" if resolved_bgms else "[vo_bus]"
        filters.append(
            f"[{in_idx}:a]{norm_fmt},"
            f"highpass=f=85,"
            f"equalizer=f=240:t=q:w=1.2:g=1.6,"
            f"equalizer=f=3400:t=q:w=1.4:g=2.4,"
            f"acompressor=threshold=-18dB:ratio=3:attack=15:release=180"
            f"{vo_tail}"
        )
        in_idx += 1

    bgm_labels: List[str] = []
    for bi, (bed, p) in enumerate(resolved_bgms):
        dur = max(0.6, float(bed["end_sec"]) - float(bed["start_sec"]))
        delay_ms = int(round(float(bed["start_sec"]) * 1000))
        fi = float(bed.get("fade_in_sec", 1.0))
        fo = float(bed.get("fade_out_sec", 1.5))
        fo_st = max(0.0, dur - fo)
        cmd.extend(["-stream_loop", "-1", "-i", str(p)])
        lbl = f"bgm_{bi}"
        filters.append(
            f"[{in_idx}:a]{norm_fmt},atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,"
            f"volume={float(bed['pause_swell_db'])}dB,equalizer=f=1800:t=q:w=1.2:g=-2.5,"
            f"afade=t=in:st=0:d={fi:.2f},afade=t=out:st={fo_st:.3f}:d={fo:.2f},"
            f"adelay={delay_ms}|{delay_ms}[{lbl}]"
        )
        bgm_labels.append(f"[{lbl}]")
        in_idx += 1

    sfx_labels: List[str] = []
    for si, sfx in enumerate(audio_plan.get("sfx_track", [])):
        p = resolve_audio_asset_file(sfx["asset_path"], assets_root=assets_root, role="sfx")
        if not p:
            continue
        delay_ms = int(round(max(0.0, float(sfx["at_sec"])) * 1000))
        lp_hz = int(sfx.get("lowpass_hz", 7200))
        gain_db = min(max_cap, float(sfx["gain_db"]))
        cmd.extend(["-i", str(p)])
        lbl = f"sfx_{si}"
        filters.append(
            f"[{in_idx}:a]{norm_fmt},lowpass=f={lp_hz},afade=t=in:st=0:d=0.015,"
            f"volume={gain_db}dB,adelay={delay_ms}|{delay_ms}[{lbl}]"
        )
        sfx_labels.append(f"[{lbl}]")
        in_idx += 1

    if not has_vo and not bgm_labels and not sfx_labels:
        cmd.extend(["-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={total_duration_sec:.3f}"])
        cmd.extend(["-map", "0:v", "-map", f"{in_idx}:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(output_mp4)])
        return cmd

    mix_in: List[str] = []
    if has_vo:
        mix_in.append("[vo_bus]")

    if bgm_labels:
        if len(bgm_labels) > 1:
            filters.append(f"{''.join(bgm_labels)}amix=inputs={len(bgm_labels)}:duration=longest:normalize=0[bgm_sum]")
        else:
            filters.append(f"{bgm_labels[0]}acopy[bgm_sum]")
        if has_vo:
            sc = audio_plan["sidechain_ducking"]
            filters.append(
                f"[bgm_sum][vo_key]sidechaincompress=threshold={sc['threshold']}:ratio={sc['ratio']}:"
                f"attack={sc['attack_ms']}:release={sc['release_ms']}:knee=4[bgm_ducked]"
            )
            mix_in.append("[bgm_ducked]")
        else:
            mix_in.append("[bgm_sum]")

    mix_in.extend(sfx_labels)
    std = audio_plan["standards"]
    exact_dur = max(1.0, float(total_duration_sec))
    tail_trim = f"apad=whole_dur={exact_dur:.3f},atrim=0:{exact_dur:.3f},asetpts=PTS-STARTPTS"
    target_lra = float(std.get("target_lra", 14.0 if std.get("target_lufs", -14.0) <= -15.5 else 11.0))
    post_ln = f"loudnorm=I={std['target_lufs']}:TP={std['true_peak_dbtp']}:LRA={target_lra:.1f},aresample=48000,atrim=0:{exact_dur:.3f},asetpts=PTS-STARTPTS"
    if len(mix_in) > 1:
        filters.append(
            f"{''.join(mix_in)}amix=inputs={len(mix_in)}:duration=longest:normalize=0,{tail_trim},{post_ln}[a_master]"
        )
    else:
        filters.append(f"{mix_in[0]}{tail_trim},{post_ln}[a_master]")

    cmd.extend([
        "-filter_complex", ";".join(filters),
        "-map", "0:v", "-map", "[a_master]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", str(output_mp4),
    ])
    return cmd
