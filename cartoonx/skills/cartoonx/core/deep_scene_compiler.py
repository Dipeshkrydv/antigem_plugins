"""
CartoonX v3.1.0 — Deep 3-to-4-Page-Per-Scene Director's Bible & Google Vids Prompt Compiler.

Produces two synchronized artifacts per scene from `script_package.json` + optional `prompt_pack.json`:
  1. `plans/scenes/SCENE_XX_DEEP_SPEC.md` (20 mandatory production sections, ~1,300–1,900 words =
     3–4 printed pages PER SCENE covering world continuity, 3-Slot Ingredients, verbatim Character DNA,
     frame-by-frame 24fps expression choreography, physical movement & eating/prop physics, 3-plane
     location & set dressing, Kelvin lighting & 5-hex color script, camera lens/180-deg axis,
     cartoon sky-title / character-name intro ("Polly", "Kulu") / "THE END" outro typography,
     voiceover script & breath timing, native 48kHz Voice-2 vocalizations, spot foley/SFX cues,
     ambience & -32..-41dB silence drop, per-act Lyria music stem, MUST-FIX / KEEP-CONSISTENT
     checklist, distilled Google Vids CREATE/ANIMATE/EDIT prompt, and QA acceptance table).
  2. `plans/MASTER_DIRECTOR_SCREENPLAY.md` + `plans/google_vids_dispatch.json` (compact,
     zero-dilution prompts ready for `vids_generate` & `vids_music_master`!).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .niches import get_niche_bible, get_visual_style
from .audio_turn_taking import build_turn_audio_directive, normalize_audio_mode
from .sound_vfx_engine import detect_scene_mood, get_mood_sound_vfx_spec
from .vids_bridge import infer_vids_mode, pack_three_slot_ingredients

# Exact playful-cartoon & clean-cinema font routing (all 14 fonts bundled in skills/cartoonx/fonts/)
CARTOON_TYPOGRAPHY_PRESETS: Dict[str, Dict[str, Any]] = {
    "intro_sky_title": {
        "placement": "sky_depth_layered_behind_hero_or_open_sky",
        "latin_font": "Montserrat-ExtraBold.ttf",
        "devanagari_font": "Baloo2-ExtraBold.ttf",
        "animation": "soft elastic spring rise (scale 0.86->1.04->1.00 over 0.45s), gentle parallax drift, clean fade-out 0.35s",
        "styling": "warm ivory #FFFDF7 fill, subtle soft dark drop shadow (0.35 alpha, blur 14px), ZERO boxy news banner",
        "reference": "One Brave Trunk S01 / Grizzy & the Lemmings S01",
    },
    "char_name_intro": {
        "placement": "beside_character_shoulder_clear_air",
        "latin_font": "Baloo2-ExtraBold.ttf",
        "devanagari_font": "Baloo2-ExtraBold.ttf",
        "animation": "playful cartoon pop-in (0.78->1.08->1.00 over 0.30s) + subtle curved hand-drawn accent pointer, hold 2.0s, soft shrink-fade 0.25s",
        "styling": "highlighted character accent color border or soft cream pill, warm drop shadow, 1-2 words MAX (e.g. 'Polly', 'Kulu', 'Momo')",
        "reference": "User CartoonX signature name-highlight rule (first appearance ONLY)",
    },
    "mid_story_accent": {
        "placement": "upper_negative_space_away_from_eyes",
        "latin_font": "Kalam-Bold.ttf",
        "devanagari_font": "Khand-Bold.ttf",
        "animation": "gentle wipe or letter-by-letter fade (0.40s), hold 1.6s, quiet dissolve (0.35s)",
        "styling": "whispered off-white or muted amber, zero shake/strobe, max 1-3 beats per entire film",
        "reference": "Restrained emotional punctuation ('Day 3', 'Lost.', 'Wait...')",
    },
    "outro_the_end": {
        "placement": "dead_center_clean_canvas",
        "latin_font": "PlayfairDisplay-Bold.ttf",
        "devanagari_font": "NotoSerifDevanagari-VF.ttf",
        "animation": "calm slow fade-in (0.70s), steady hold 3.2s, tender fade to silence (0.80s)",
        "styling": "minimal clean typography on pure warm cream/white (#FFFDF7) or gently darkened blurred final frame",
        "reference": "Le Mal-Aimé 2 S50 / Classic Theatrical Animated Short",
    },
    "letterbox_dialogue": {
        "placement": "bottom_letterbox_matte_below_picture",
        "latin_font": "Manrope-SemiBold.ttf",
        "devanagari_font": "NotoSansDevanagari-Bold.ttf",
        "animation": "clean straight opacity cut synced to spoken clause (ZERO bouncing TikTok karaoke over faces!)",
        "styling": "small refined crisp white (#F4F4F4), zero box, never covers character eyes or mouth",
        "reference": "Le Mal-Aimé 2 cinema subtitle placement",
    },
    "none": {
        "placement": "none",
        "latin_font": "none",
        "devanagari_font": "none",
        "animation": "zero overlay — let 3D acting, lighting, eyes and foley carry 100% of emotion",
        "styling": "pure unobstructed cinema frame (~80-85% of all scenes!)",
        "reference": "Quack / One Brave Trunk / Grizzy pure-cinema frames",
    },
}

EATING_KEYWORDS = (
    "eat", "eating", "bite", "chew", "food", "plate", "bowl", "soup", "banana",
    "drink", "sip", "slurp", "cup", "tea", "bread", "roti", "dinner", "meal",
    "snack", "cook", "chop", "spoon", "jar", "honey", "berry", "fruit",
    "खा", "खिला", "प्लेट", "कटोरा", "रोटी", "चाय", "पानी", "पी", "फल", "केला",
)


def _fmt_tc(sec: float) -> str:
    sec = max(0.0, float(sec))
    m = int(sec // 60)
    s = sec - m * 60
    return f"{m:02d}:{s:05.2f}"


def _parse_char_names(raw: str | Dict[str, str] | None) -> Dict[str, str]:
    if isinstance(raw, dict):
        return {str(k).strip().upper(): str(v).strip() for k, v in raw.items() if str(v).strip()}
    out: Dict[str, str] = {}
    for pair in str(raw or "").split(","):
        if "=" in pair:
            k, v = pair.split("=", 1)
            if k.strip() and v.strip():
                out[k.strip().upper().lstrip("@")] = v.strip()
    return out


def _detect_eating_or_prop_action(text: str) -> bool:
    return bool(re.search(r"\b(?:eat|eats|eating|ate|bite|bites|chew|chews|chewing|bowl|plate|sip|slurp|spoon|meal|lunch|dinner|mango|banana|fruit)\b|(?<![\u0900-\u097f])(?:खाना|खाता|खाया|प्लेट|कटोरा|रोटी|केला)(?![\u0900-\u097f])", text or "", re.IGNORECASE))


def _detect_silence_drop(act_label: str, idx: int, total: int, text: str, explicit_mood: str = "", explicit_owner: str = "") -> bool:
    if str(explicit_mood or "").strip().lower() == "silence_drop" or str(explicit_owner or "").strip().upper() == "AMBIENCE_SILENCE":
        return True
    if str(explicit_mood or "").strip().lower() in ("action_fight", "comedy", "reunion_joy", "wonder", "warm_outro"):
        return False
    blob = (text or "") + " " + (act_label or "")
    return bool(re.search(r"\b(?:silence|silent|stillness|dead quiet|stopped singing|froze|hushed|whisper)\b|खामोश|सन्नाटा", blob, re.IGNORECASE))


def _pick_typography_event(
    idx: int,
    total: int,
    scene_chars: List[str],
    seen_chars: set,
    char_names: Dict[str, str],
    film_title: str,
    narration: str,
) -> Dict[str, Any]:
    if idx == 0 and film_title:
        spec = dict(CARTOON_TYPOGRAPHY_PRESETS["intro_sky_title"])
        spec["mode"] = "intro_sky_title"
        spec["text"] = film_title
        return spec
    if idx == total - 1 and total >= 3:
        spec = dict(CARTOON_TYPOGRAPHY_PRESETS["outro_the_end"])
        spec["mode"] = "outro_the_end"
        spec["text"] = "THE END"
        return spec
    for cid in scene_chars:
        if cid not in seen_chars and cid in char_names:
            seen_chars.add(cid)
            spec = dict(CARTOON_TYPOGRAPHY_PRESETS["char_name_intro"])
            spec["mode"] = "char_name_intro"
            spec["text"] = char_names[cid]
            spec["target_character"] = cid
            return spec
    # Rare emotional mid-story accent at ~50% midpoint only if narration has sharp turn
    if total >= 6 and idx == total // 2:
        low = (narration or "").lower()
        for trig, label in (("but ", "Wait..."), ("लेकिन", "लेकिन..."), ("suddenly", "Suddenly."), ("days", "Days Later")):
            if trig in low:
                spec = dict(CARTOON_TYPOGRAPHY_PRESETS["mid_story_accent"])
                spec["mode"] = "mid_story_accent"
                spec["text"] = label
                return spec
    spec = dict(CARTOON_TYPOGRAPHY_PRESETS["none"])
    spec["mode"] = "none"
    spec["text"] = ""
    return spec


def _pick_lens_and_camera(idx: int, total: int, is_eating: bool, is_silence: bool, has_multi: bool) -> Dict[str, str]:
    if idx == 0:
        return {
            "lens": "24mm wide establishing prime (f/4.0, subtle edge softness)",
            "move": "Slow floating crane drift forward (+3.5% scale) revealing open sky for title hook",
            "height": "Gentle high-to-eye-level descent",
            "axis": "Establish primary 180-degree master line (Hero LEFT looking RIGHT, goal/world RIGHT)",
            "rhythm": "Opening Breath Hold (3.0s–5.0s, mirroring One Brave Trunk S01 / Grizzy S01)",
        }
    if idx == total - 1:
        return {
            "lens": "35mm nostalgic cinema prime (f/2.8, soft warm background bloom)",
            "move": "Slow gentle dolly pull-back widening the horizon as the story resolves",
            "height": "Eye-level slightly lowered for heartfelt stature",
            "axis": "Match opening compass orientation for visual circular payoff",
            "rhythm": "Resolution Hold (4.5s–8.0s tender fade into THE END)",
        }
    if is_eating:
        return {
            "lens": "90° locked overhead tabletop macro (50mm f/2.8) cutting to 85mm reaction CU",
            "move": "Dead-locked tripod overhead for match-cut geometry OR gentle 2% breathe push-in",
            "height": "Direct 90° bird's-eye over food bowl/plate (mirroring Le Mal-Aimé 2 S24/S30/S32!)",
            "axis": "Maintain exact bowl/plate center coordinates across repeated meal cuts",
            "rhythm": "Crisp montage beat (1.4s–2.8s) paired with chewing/utensil foley",
        }
    if is_silence:
        return {
            "lens": "85mm intimate portrait prime (f/1.8, silky shallow bokeh isolating eyes)",
            "move": "Near-locked tripod with whisper-slow 2% dolly push-in (ZERO whip zoom, ZERO shake!)",
            "height": "Exact eye-level matching character pupil line for instant empathy",
            "axis": "Strict 180-degree eye-line lock (never mirror left/right across cuts!)",
            "rhythm": "Silence-Drop Emotional Hold (3.5s–12.0s; mirrors Quack cave & One Brave Trunk S142)",
        }
    if has_multi:
        return {
            "lens": "50mm natural cinema prime (f/2.2, crisp two-shot depth separation)",
            "move": "Subtle lateral slider pan tracking interaction gaze between Character A and B",
            "height": "Shoulder/eye height of the smaller protagonist to stay inside their world",
            "axis": "Character A anchored LEFT looking screen-RIGHT; Character B anchored RIGHT looking screen-LEFT",
            "rhythm": "Shot-reverse-shot dialogue/reaction cadence (1.5s–3.5s)",
        }
    return {
        "lens": "35mm storytelling cinema prime (f/2.8, natural 3-plane depth)",
        "move": "Smooth Steadicam follow glide at character stride speed, settling gently before cut",
        "height": "Waist-to-eye level emphasizing scale & environment obstacles",
        "axis": "Left-to-right forward progression matching previous shot travel direction",
        "rhythm": "Dynamic narrative beat (1.8s–3.6s; alternate brisk 0.8s inserts with 3.5s holds)",
    }


def _build_frame_table(dur_sec: float, is_eating: bool, is_silence: bool, emotion: str) -> str:
    n_frames = max(24, int(round(dur_sec * 24)))
    f_b1 = max(5, int(n_frames * 0.14))
    f_b2 = max(f_b1 + 8, int(n_frames * 0.34))
    f_b3 = max(f_b2 + 12, int(n_frames * 0.68))
    f_b4 = max(f_b3 + 6, n_frames - 1)
    if is_eating:
        return "\n".join([
            f"| `f000–f{f_b1:03d}` | **Anticipation & Gaze Lock** | Eyes drop onto meal/prop; eyebrows lift `+6°` with eager curiosity; nostrils widen subtly for steam aroma; 5-frame natural blink before reach. |",
            f"| `f{f_b1:03d}–f{f_b2:03d}` | **Hand / Utensil Contact & Bite** | Hand/paw/trunk arcs smoothly toward bowl; fingers/lips wrap with exact surface contact (zero clipping!); slight squash anticipation (`0.96`) on lean-in. |",
            f"| `f{f_b2:03d}–f{f_b3:03d}` | **Chewing Rhythm & Micro-Reaction** | Jaw cycles naturally every `9–11 frames`; cheeks puff slightly on full chew; ears/brows respond honestly (skeptical furrow → surprise widen → warm delight!). |",
            f"| `f{f_b3:03d}–f{f_b4:03d}` | **Swallow, Exhale & Settle Hold** | Gentle swallow dip of chin (`-3°`), shoulders relax downward, tiny satisfied mouth-corner lift (`{emotion}`), eye catchlights brighten before clean cut. |",
        ])
    if is_silence:
        return "\n".join([
            f"| `f000–f{f_b1:03d}` | **5-Frame Blink & Still Entry** | Hold steady breathing posture; natural 5-frame upper-lid blink (eyelids curve over iris highlight); chest lowers slowly on exhale. |",
            f"| `f{f_b1:03d}–f{f_b2:03d}` | **12-Frame Consent / Processing Pause** | Deliberate stillness while character processes the emotional weight; inner eyebrows angle gently upward (`+8°`), lower eyelids soften slightly. |",
            f"| `f{f_b2:03d}–f{f_b3:03d}` | **Subtle Gaze Shift & Micro-Emotion** | Pupils dart `~4°` toward partner/prop, head turns with 3-frame neck lag, slight trembling lower lip or misty sclera highlight (`{emotion}`); ZERO exaggerated cartoon flailing. |",
            f"| `f{f_b3:03d}–f{f_b4:03d}` | **Linger Hold & Exit Breath** | Hold quiet honest eye contact 18–30 frames (mirroring Quack embrace & One Brave Trunk hug!) so the viewer FEELS the pause before cutting. |",
        ])
    return "\n".join([
        f"| `f000–f{f_b1:03d}` | **Entry & Anticipation** | Subtle crouch/head-dip anticipation (`4–6 frames`); eyes lead head turn by `3 frames`; dual catchlights lock onto the shot's focal target. |",
        f"| `f{f_b1:03d}–f{f_b2:03d}` | **Primary Physical Beat** | Weight transfers crisply across planted feet (zero sliding!); torso follows hip arc; ears/fur/hair/cloth trail `2–4 frames` behind main motion. |",
        f"| `f{f_b2:03d}–f{f_b3:03d}` | **Expression Peak (`{emotion}`)** | Brows, upper eyelids, cheek volume, mouth corners, and nostrils align cleanly to one unmistakable readable emotion at `160×90` phone scale. |",
        f"| `f{f_b3:03d}–f{f_b4:03d}` | **Follow-Through & Clean Settle** | Overshoot settles gently (`1.04 → 1.00`), natural blink, breath inhale prepares exit direction cleanly for Shot `N+1` match-cut. |",
    ])


def _render_scene_markdown(
    idx: int,
    total: int,
    beat: Dict[str, Any],
    prompt_item: Dict[str, Any],
    script_pkg: Dict[str, Any],
    char_map: Dict[str, Dict[str, Any]],
    loc_map: Dict[str, Dict[str, Any]],
    char_names: Dict[str, str],
    seen_chars: set,
    film_title: str,
    prev_state: str,
    audio_mode: str = 'hybrid',
) -> Dict[str, Any]:
    bi = int(beat.get("beat_index", idx + 1))
    start_s = float(beat.get("start_sec", idx * 3.0))
    end_s = float(beat.get("end_sec", start_s + float(beat.get("duration_sec", 3.0))))
    dur_s = max(0.5, round(end_s - start_s, 2))
    n_frames = int(round(dur_s * 24))
    narration = str(beat.get("narration") or "").strip()
    act_label = str(beat.get("act_label") or beat.get("act_name") or beat.get("act") or f"Act {1 + min(3, idx * 4 // max(1, total))}")
    emotion = str(beat.get("emotion") or beat.get("mood") or "warm fragile empathy").strip()
    raw_va = str(prompt_item.get("visual_action") or beat.get("visual_action") or beat.get("visual_direction") or "").strip()
    visual_action = raw_va if (raw_va and not re.search(r"[\u0900-\u097f]", raw_va)) else "Expressive 3D character beat matching the spoken moment."
    niche_key = str(script_pkg.get("niche") or "drama_emotional")
    style_key = str(script_pkg.get("visual_style") or "pixar_3d_cartoon")
    niche = get_niche_bible(niche_key)
    style = get_visual_style(style_key)
    pal = script_pkg.get("color_palette_bible") or niche.get("color_palette_bible") or {}

    raw_refs = list(prompt_item.get("scene_refs") or beat.get("character_refs") or [])
    lead_id = next(iter(char_map.keys()), "CHAR_01")
    packed = pack_three_slot_ingredients(raw_refs, lead_char=lead_id)
    scene_chars = [r for r in packed["ingredients_list"] if r.startswith("CHAR_")]
    scene_locs = [r for r in packed["ingredients_list"] if r.startswith("LOC_")]
    if not scene_locs and loc_map:
        scene_locs = [next(iter(loc_map.keys()))]
    media_role = str(prompt_item.get("media_role") or beat.get("media_role") or "hero_video")
    vids_mode = infer_vids_mode(prompt_item, media_role)
    lane = "lane_a_hero" if lead_id in scene_chars else ("lane_b_world_macro" if not scene_chars else "lane_c_supporting_cast")

    is_eating = _detect_eating_or_prop_action(narration + " " + visual_action)
    is_silence = _detect_silence_drop(act_label, idx, total, narration + ' ' + visual_action, explicit_mood=str(beat.get('mood') or ''), explicit_owner=str(beat.get('turn_owner') or ''))
    has_multi = len(scene_chars) >= 2
    cam = _pick_lens_and_camera(idx, total, is_eating, is_silence, has_multi)
    if prompt_item.get("lens") or beat.get("lens"):
        cam["lens"] = str(prompt_item.get("lens") or beat.get("lens"))
    if prompt_item.get("camera_behavior") or beat.get("camera_behavior"):
        cam["move"] = str(prompt_item.get("camera_behavior") or beat.get("camera_behavior"))
    typo = _pick_typography_event(idx, total, scene_chars, seen_chars, char_names, film_title, narration)
    cur_state = str(beat.get("continuity_state") or prev_state or "clean_default_warm_dry").strip()
    mood_id = detect_scene_mood(narration + ' ' + visual_action + ' ' + emotion, idx, total, is_silence=is_silence, is_eating=is_eating, explicit_mood=str(beat.get('mood') or ''))
    mood_spec = get_mood_sound_vfx_spec(mood_id)
    amode = normalize_audio_mode(audio_mode)
    raw_owner = str(beat.get('turn_owner') or ('CHARACTER' if (amode == 'dialogue' or beat.get('lip_sync')) else ('AMBIENCE_SILENCE' if is_silence else 'NARRATOR')))
    turn_dir = build_turn_audio_directive(amode, raw_owner, is_silence=is_silence)
    tension = int(beat["tension"]) if beat.get("tension") is not None else (3 if idx == 0 else (2 if idx == total - 1 else (9 if is_silence and idx > total // 2 else (6 if has_multi else 5))))

    # Build full verbatim DNA blocks for every character present in this scene
    char_blocks: List[str] = []
    if scene_chars:
        for cid in scene_chars:
            c = char_map.get(cid, {})
            display = char_names.get(cid) or c.get("name") or cid
            dna = c.get("character_dna_fingerprint") or c.get("safe_physical_descriptor") or "Recurring 3D animated character matching locked portrait reference."
            char_blocks.append(
                f"### `{cid}` — **{display}** *(Locked Ingredient)*\n"
                f"- **Full Verbatim Character DNA (NEVER abbreviate on wide/action shots!):** {dna}\n"
                f"- **Identity Anchors:** Distinct silhouette outline readable at `160×90`, consistent iris hex with dual crisp catchlights, consistent brow shape, muzzle/jaw proportion, hair/fur groom direction, exact garment seam/stripe/thread colors, and locked signature prop anchor (`{c.get('signature_prop') or 'consistent wardrobe prop'}`), eye color `{c.get('eye_color_hex') or 'locked'}`, height ratio `{c.get('height_ratio') or 'locked'}`.\n"
                f"- **Surface Shader Rule:** Soft subsurface-scattered matte skin/ears/fur/clay micro-texture — **ZERO glossy plastic toy sheen**, **ZERO rubbery AI face morphing**, **ZERO eye-color drift across warm/cool light flips**.\n"
                f"- **Single-Frame Reference Rule:** Bound strictly to single continuous 3/4 portrait `@{cid}` (NEVER a 4-panel turnaround split collage!)."
            )
    else:
        char_blocks.append(
            "- **Pure World / Macro Scene (`lane_b_world_macro`):** ZERO unrelated human character Ingredients attached so animals, environments, props, and food inserts stay 100% pure without stray face bleed."
        )

    loc_id = scene_locs[0] if scene_locs else "LOC_01"
    loc_info = loc_map.get(loc_id, {})
    loc_desc = loc_info.get("visual_description") or loc_info.get("establishing_prompt") or loc_info.get("plate_prompt") or f"Consistent 3D establishing set matching {niche['aerial_landmarks']}."

    # Compact ready-to-paste Google Vids prompts (Start-Frame / Motion+Audio / Edit Delta)
    char_inline = "; ".join(
        f"@{cid} ({(char_map.get(cid, {}).get('character_dna_fingerprint') or char_map.get(cid, {}).get('safe_physical_descriptor') or cid)})"
        for cid in scene_chars
    ) or "pure world/macro shot (no human characters)"
    vids_start_frame = (
        f"[START FRAME | {style['display_name']} | @{loc_id}] {visual_action}. "
        f"Characters: {char_inline}. Continuity state: {cur_state}. "
        f"Camera: {cam['lens']}, {cam['height']}. "
        f"Lighting & Color Script: {pal.get('temperature_lock', niche['lighting_signature'])}; "
        f"palette {pal.get('shadow_hex', '#1A1614')} shadows, {pal.get('midtone_hex', '#4B3F35')} mids, "
        f"{pal.get('key_highlight_hex', '#E4A853')} key, {pal.get('single_accent_hex', '#E05A2B')} accent. "
        f"Tactile matte zero-plastic 3D feature render, soft subsurface scatter, rich 3-plane bokeh. "
        f"STRICTLY NO baked-in text/subtitles/watermarks, NO flat 2D, NO glossy plastic toy sheen, NO split-panel collage."
    )
    vids_motion_audio = (
        f"[ANIMATE 24fps | {dur_s:.2f}s | {n_frames}f | mode={vids_mode}] From locked start frame: "
        f"{cam['move']}. Acting arc: blink/anticipation -> {emotion} micro-expression (eyes lead head by 3f, planted feet, "
        f"{'realistic chewing/utensil/steam eating physics' if is_eating else 'natural chest breathing & ear/hair/cloth follow-through'}) -> clean settle hold. "
        f"{turn_dir['vids_audio_clause']}"
    )
    vids_edit_delta = (
        f"[EDIT DELTA | preserve exact camera, pose, face & wardrobe geometry] "
        f"Apply ONLY cumulative state change `{cur_state}` (or exact prop spelling fix) while keeping every pixel of "
        f"character identity, eye color, lighting Kelvin, and background layout 100% locked."
    )

    prop_physics_block = (
        '- Track exact hand/paw/trunk grip on spoon, bowl, plate, or fruit (zero finger pass-through!).\n'
        '  - Show tactile crumbs, glistening glaze, rising translucent steam wisps, and believable bite/chew jaw cycles (`9–11 frames/chew`) with matching cheek squash.\n'
        '  - Maintain exact 90° plate geometry if repeating overhead food match-cuts (Le Mal-Aimé 2 `S24→S30→S32` signature!).'
        if is_eating else
        '- Every touched prop (door, chalk, branch, diary, lantern, strap) carries real inertia, slight delayed settle, and audible contact foley.\n'
        '  - Keep background elements alive subtly: drifting dust motes, leaf sway, cloth hem drag, distant water ripples.'
    )

    sfx_table = "\n".join([
        f"| `00:00.00` | Soft room-tone / scene-cut bridge (`low_slow_whoosh` or pure L-cut ambience) | `-26 dB` | `3.4 kHz LP` | Seamless entry without TikTok jump-scare |",
        f"| `{max(0.15, dur_s * 0.25):05.2f}s` | {'Ceramic/utensil/bite foley (diegetic 48kHz Veo + `soft_pop` accent)' if is_eating else 'Footstep / cloth rustle / prop contact (native 48kHz Veo audio)'} | `-20 dB` | `natural` | Grounded physical weight & contact |",
        f"| `{max(0.30, dur_s * 0.55):05.2f}s` | {'Playful `chime_reveal` / `soft_pop` matching `' + typo['text'] + '` name/title pop' if typo['mode'] in ('intro_sky_title', 'char_name_intro') else ('Near-silent breath/heartbeat floor' if is_silence else 'Micro-expression subtle air/foliage swell')} | `{'-22 dB' if typo['mode'] != 'none' else '-34 dB'}` | `soft` | Supports feeling — never masks eyes or VO |",
        f"| `{max(0.50, dur_s - 0.35):05.2f}s` | J-cut pre-lap ambience entering from Scene `{bi + 1:02d}` | `-28 dB` | `warm LP` | Invisible cinema cut (95% straight cuts!) |",
    ])

    md = f"""# SCENE {bi:02d} / {total:02d} — DEEP 3D DIRECTOR'S BIBLE (`{film_title or script_pkg.get('topic', 'CartoonX Film')}`)

> **Whole-Film Benchmark Lock:** Derived from *Quack* (`JB3gUW9mS-c`), *Le Mal-Aimé 2* (`Mm8IyhCiK8A`), *One Brave Trunk* (`QhOEUWK3QQE`), *Grizzy & the Lemmings* (`tF4Sx8o-Uhc`), and *Miniature Whale Rescue* (`whale-rescue-audit.md`). **100% Google Vids (`vids_*` MCP ONLY — zero Google Flow!).**

---

## 1. Scene Header, Timeline Slot & Emotional Arc Position
- **Film / Topic:** `{film_title or script_pkg.get('topic', 'Untitled 3D Film')}`
- **Act & Beat:** `{act_label}` · **Scene `{bi:02d}` of `{total:02d}`** · **Timecode:** `{_fmt_tc(start_s)} → {_fmt_tc(end_s)}`
- **Duration & Frame Budget:** **`{dur_s:.2f} s` (`{n_frames}` frames @ `24 fps` on ones — smooth cinema motion!)**
- **Aspect & Framing Standard:** `{script_pkg.get('aspect_ratio', '16:9')}` (optional `2.39:1` cinema letterbox bars for theatrical feel)
- **Emotional Core / Feeling:** **`{emotion}`** · **Tension Level:** **`{tension}/10`**
- **Pacing Contrast Role:** `{cam['rhythm']}`
- **Exit → Entry Transition Logic:** Straight cinema cut (`95%` default) driven by eye-line/motion momentum from Scene `{max(1, bi - 1):02d}` into Scene `{min(total, bi + 1):02d}` (use `0.45s` dissolve ONLY on major act/time-jump boundaries!).

## 2. Whole-Film World & Continuity State Ledger
- **Genre & 3D Medium:** `{niche['display_name']}` rendered in **`{style['display_name']}`** (`{style_key}`)
- **Carry-Over Continuity State (from Scene `{max(1, bi - 1):02d}`):** `{prev_state or 'clean_default_warm_dry'}`
- **Active State Entering/Exiting Scene `{bi:02d}`:** **`{cur_state}`** *(if mud, dust smudge, wetness, tears, bandage, or chewed food changes, trigger `vids_mode = edit` to preserve geometry!)*
- **Global Environment & Props Anchor:** {niche['environment_props']}. Weather/time-of-day stays continuous within the same act — never teleport sun direction mid-sequence!
- **Spatial Compass Lock:** Keep interior walls, doorway hinge side, window light side, horizon line, and travel direction identical to `{loc_id}` so the viewer always reads geography in `0.2 s` (exact *Grizzy* cabin / *Le Mal-Aimé 2* kitchen rule!).

## 3. Google Vids 3-Slot Ingredients Lock & Dual-Lane Routing
- **Active Generation Lane:** **`{lane}`** *(`lane_a_hero` = lead human/protagonist shots; `lane_b_world_macro` = pure animal/object/world shots with zero human ref bleed!)*
- **Google Vids Mode:** **`vids_mode = {vids_mode}`** (`create` = fresh shot · `animate` = locked start-frame Veo 24fps + 48kHz · `edit` = state-delta fix)
- **Slot 1 Ingredient (`vids_lock_reference`):** `{packed['slots']['slot_1'] or 'NONE'}`
- **Slot 2 Ingredient (`vids_lock_reference`):** `{packed['slots']['slot_2'] or 'NONE'}`
- **Slot 3 Ingredient (`vids_lock_reference`):** `{packed['slots']['slot_3'] or loc_id}`
- **Prompt Style Anchors:** `@STYLE_REF_01` + `ANCHOR_SCENE_01` (once Wave-1 Pilot passes visual inspection)
- **Overflow Warning:** `{packed['overflow_refs'] if packed['overflow_refs'] else 'NONE — clean 3-slot fit!'}`

## 4. Full Verbatim Character DNA Lock & Micro-Anatomy
{chr(10).join(char_blocks)}

## 5. Facial Expression & 24 fps Micro-Acting Choreography
- **Acting Philosophy:** *Never animate cartoon flailing on emotional beats!* Eyes ALWAYS lead the head turn by `3 frames`; every big realization takes a `12-frame` stillness pause; every hug/embrace lingers `24–54 frames` (*Quack* / *One Brave Trunk* rule).
- **Primary Emotional Read:** `{emotion}` — readable cleanly in BOTH full-screen AND `160×90` tiny mobile thumbnail check!

| Frame Window (`24 fps`) | Acting Phase | Exact Eyes, Brows, Mouth, Nose & Head Choreography |
|---|---|---|
{_build_frame_table(dur_s, is_eating, is_silence, emotion)}

## 6. Physical Movement, Eating / Prop Interaction & Secondary Physics
- **Scene Action Blueprint:** {visual_action}
- **Weight, Balance & Foot Contact:** Planted feet lock firmly onto ground/floor with crisp soft contact AO shadows (ZERO moonwalk sliding, ZERO floating gap!). Every lift/push shows hip anticipation and shoulder counter-tilt.
- **{'Eating / Drinking / Kitchen Micro-Physics (ACTIVE!)' if is_eating else 'Prop & Environmental Contact Physics'}:**
  {prop_physics_block}
- **Secondary Motion Drag:** Ears, fur tufts, hair curls, coat hems, scarves, tails, and whiskers lag `2–4 frames` behind main body motion and settle with gentle damped ease (`1.04 → 1.00`, zero jitter!).
- **Living Breathing Loop:** Ribcage rises subtly across `~1.8 s` inhale / `~2.2 s` exhale so held frames NEVER look frozen like a JPG slide!

## 7. Location Architecture, 3-Plane Depth Stack & Set Dressing
- **Locked Location Plate:** **`@{loc_id}`** — {loc_desc}
- **Foreground Plane (Soft Framing Bokeh):** Out-of-focus silhouette element framing one edge (doorjamb, foliage leaf, table cup rim, window frost, snow twig) at `f/1.8–f/2.8` blur to create theatrical 3D parallax depth!
- **Midground Plane (Hero Clarity Zone):** Tack-sharp focal action plane holding characters, key props, hands, and unobstructed face sightlines with generous headroom/sky clearance when title/name typography fires.
- **Background Plane (Atmospheric World):** Layered depth haze, distant trees/skyline/hills/hearth glow fading cleanly in saturation & contrast so the hero pops immediately without visual clutter.

## 8. Lighting Design, Shadow Physics & Color Grading Script
- **Palette ID:** `{pal.get('palette_id', 'PALETTE_CARTOONX_CINEMA')}`
- **Temperature Key-vs-Fill Formula:** `{pal.get('temperature_lock', niche['lighting_signature'])}`
- **5-Hex Scene Color Script:**
  - Deep Shadows: **`{pal.get('shadow_hex', '#14181F')}`** (rich colored shadow — NEVER muddy dead `#000000` crush!)
  - Midtones: **`{pal.get('midtone_hex', '#4B3F35')}`**
  - Natural Surfaces: **`{pal.get('surface_hex', '#E7DEC8')}`**
  - Key Highlight: **`{pal.get('key_highlight_hex', '#E4A853')}`**
  - Single Story Accent: **`{pal.get('single_accent_hex', '#E05A2B')}`** (used with discipline for instant eye lock!)
- **Lighting Setup:** Motivated directional key light (sunbeam, frost window, hearth candle, or overcast monsoon sky) + soft cool bounce fill + delicate warm rim halo tracing hair/fur/ear silhouettes + subsurface scattering glow through thin ears/cheeks/leaves!
- **Grading Integrity:** `preserve_palette = True` — ZERO dark muddy corner vignettes, subtle organic 35mm-style film grain (`2–4%`), crisp matte PBR roughness (`0.55–0.85` on skin/wood/wool/clay — **NO cheap wet plastic specular hotspots!**).

## 9. Camera Optics, Movement & 180° Axis Blocking
- **Lens & Aperture:** `{cam['lens']}`
- **Camera Height & POV:** `{cam['height']}`
- **Camera Movement Curve:** `{cam['move']}` (cosine ease-in-out — **banned:** chaotic handheld shake, linear robotic zoom, whip-zooms on emotional close-ups!)
- **180° Axis Blocking Rule:** `{cam['axis']}`
- **Phone-Scale `160×90` Readability Check:** Hero head/silhouette occupies a clean dominant zone with high value contrast against background; zero tangled limbs behind foreground props; eye direction reads immediately even on a tiny phone screen!

## 10. Playful Cartoon Typography & Minimal Title / Name Callout Spec
- **Active Typography Mode:** **`{typo['mode']}`**
- **Exact On-Screen Text:** `{repr(typo['text']) if typo['text'] else '(NONE — Pure unobstructed cinema frame!)'}`
- **Placement Zone:** `{typo['placement']}`
- **Bundled Font Pair (`skills/cartoonx/fonts/`):** Latin **`{typo['latin_font']}`** · Devanagari/Hindi **`{typo['devanagari_font']}`**
- **Animation & Timing:** {typo['animation']}
- **Visual Styling:** {typo['styling']}
- **Reference Inspiration:** {typo['reference']}
- **Hard Anti-Clutter Rule:** ZERO TikTok rainbow bouncing captions over character faces, ZERO news-anchor banners, ZERO multi-line paragraph cards! Keep `~80–85%` of the film visually pure!

## 11. Voiceover / Narration Script & Vocal Delivery Spec (Voice 1)
- **Exact Spoken Line (this scene):** `{narration if narration else '(SILENT BEAT — let acting, eyes, music & 48kHz foley tell the story!)'}`
- **Delivery Emotion & Pace:** `{emotion}` · Target gentle storytelling cadence (`145–165 WPM` English / `165–185 WPM` Hindi/Hinglish) — leave natural breathing pauses at sentence ends (`<short pause>`, `<breath>`, `<sigh>`, **ZERO `[square brackets]`!**).
- **Active Audio Mode:** **`{amode}`** · **Turn Owner:** **`{turn_dir['turn_owner']}`** *(0% narrator-vs-character collision!)*
- **Voice Sync & Lip-Sync Rule:** {turn_dir['lip_sync_rule']}
- **Mix Target:** Integrated film `-16.5 LUFS` (accept `-17.5..-15.5`), shorts `-14.5 LUFS`, True Peak `<= -1.0 dBTP`.

## 12. Native Google Vids Character Sound (Voice 2 — Embedded `48 kHz`)
- **Non-Verbal Performance Cues:** {'Soft bite crunch, tiny delighted hum, natural lip smack / sip swallow' if is_eating else ('Delicate shaky inhale, soft quiet sigh, tiny sniffle or warm relieved exhale' if is_silence else 'Subtle effort grunt, gentle chuckle, startled breath gasp, soft footstep cadence')}.
- **Preservation Law:** KEEP the native `48 kHz` stereo track embedded inside every Veo clip — NEVER wipe it with silence! Conforming speed MUST stay inside `0.83×–1.20×` (`atempo`) so pitch stays natural and organic!

## 13. Timestamped Foley & Spot SFX Cue Sheet
| Time (in scene) | SFX / Foley Layer (`skills/cartoonx/audio/sfx/` + native Veo `48 kHz`) | Target Level | Filter | Purpose |
|---|---|---:|---|---|
{sfx_table}

## 14. Whole-Scene Sound Environment, Ambience & Silence Drop
- **Acoustic Space & Bed:** Continuous believable environment tone (room fireplace crackle / gentle wind through pines / savanna grass crickets / monsoon rain on leaves / coastal surf breeze) at `-34 dB` to `-28 dB`.
- **Dynamic Silence Drop Target:** **`{'ACTIVE (-32 dB to -41 dB quiet floor! Drop score & narration so ONE breath/drip hits the heart — mirroring One Brave Trunk -41.2dB opening & Quack -38.1dB cave!)' if is_silence else 'Balanced dynamic floor (-26 dB to -18 dB) saving peak loudness strictly for Act 3/4 climax (+14–20 dB swing!)'}`**
- **Whole-Film Dynamic Range Goal:** **`LRA 10.0–18.0 LU`** (aim `14–17 LU` — NEVER over-compress to flat `6–7 LU`!).

## 15. Lyria 3.5 Mood-Matched Music Stem (`vids_music_master`)
- **Detected Mood Mode:** **`{mood_spec['label']}` (`{mood_id}`)** · **Tempo / Key:** **`{mood_spec['bpm']} BPM · {mood_spec['key']}`**
- **Mix Levels & EQ Pocket:** Under Voice `{mood_spec['music_db_under_vo']} dB` · Pauses `{mood_spec['music_db_pause']} dB` · Vocal Pocket EQ `-2.5 dB @ 1.8 kHz (Q=1.2)`
- **Exact Lyria 3.5 Prompt (`vids_music_master`):**
  > {mood_spec['lyria_35_prompt']}
- **Bundled Fallback Bed & SFX Pair:** `{mood_spec['bgm_fallback']}` · `{mood_spec['sfx_primary']}` + `{mood_spec['sfx_secondary']}`
- **J-Cut / L-Cut Smoothness Bridge:** {mood_spec['transition_bridge']}
- **Rule:** NEVER loop one flat MP3 across the whole film! Generate a distinct Lyria 3.5 stem for every emotional shift (`wonder`, `comedy`, `action_fight`, `emotional`, `suspense`, `reunion_joy`, `silence_drop`, `warm_outro`).

## 16. Strict "MUST FIX / KEEP CONSISTENT" Lock Checklist
**Must Keep 100% Consistent From Scene `{max(1, bi - 1):02d}`:**
1. Exact iris color & dual catchlight shape for every character present.
2. Exact silhouette & head-to-body ratio (no sudden age/height stretch!).
3. Exact wardrobe colors, stripes, stitching, and signature prop anchor (NEVER soften on wide/action shots!).
4. Supporting cast & animals locked in `CAST.json` (zero Whale-Rescue teacher/snail drift!).
5. Spatial compass & `180°` eye-line direction inside `@{loc_id}`.
6. Cumulative dirt/mud/wetness/dust/tear state (`{cur_state}`).
7. Tactile matte zero-plastic PBR shader roughness & 5-hex color script.
8. Real `48 kHz` native foley continuity across the straight cut.

**Top 5 AI Errors to Catch & Re-Roll Immediately:**
1. **Diegetic text typo** on signs/chalkboards/jars (re-roll cleanly with `vids_mode = edit`!).
2. **4-panel turnaround split grid** leaking border lines into the frame (flagged automatically by `verify-media`).
3. **Glossy plastic toy shine** or uncanny live-action skin pores replacing stylized 3D feature softness.
4. **Unrelated human ref bleed** on pure animal/prop/food shots (prevented by `lane_b_world_macro`!).
5. **Action-shot garment/eye-color drift** or missing ears/extra fingers/floating feet.

## 17. Distilled Ready-to-Paste Google Vids Prompts (Zero-Dilution Dispatch!)
> *Why both?* This 3–4 page bible gives complete directorial control for humans, agents, QA, audio, typography & color; Google Vids itself executes sharpest from the focused high-density prompts below:

- **Start-Frame Prompt (`CREATE`, `vids_generate`):**
  ```text
  {vids_start_frame}
  ```
- **Motion + Native `48 kHz` Audio Prompt (`ANIMATE`, `24 fps`):**
  ```text
  {vids_motion_audio}
  ```
- **State-Delta / Typo Fix Prompt (`EDIT`, use only when refining an existing frame):**
  ```text
  {vids_edit_delta}
  ```

## 18. Shot QA Acceptance Criteria (Before Locking Into `vids_take_manifest`)
- [ ] Single continuous frame (zero split-grid seams) verified via `read_file` & `engine.py verify-media`.
- [ ] Character face, eye color, hair/fur, outfit details, and prop anchor match `CHAR_XX` master 1:1.
- [ ] Emotional read passes `160×90` tiny mobile thumbnail test in `< 0.5 s`.
- [ ] Any visible prop/chalkboard text spells correctly (zero typos!).
- [ ] No Gemini/Google Vids corner watermark remaining after clean pass.
- [ ] Native `48 kHz` stereo foley audible, zero clipping (`TP <= -1.0 dBTP`), and timing fits `±15%` (`0.83×–1.20×` max speed tweak).

## 19. 3D VFX Polish, Hit-Stop & Optical Smoothness Plan
- **Motivated 3D VFX Layers:** {mood_spec['vfx_3d']}
- **Hit-Stop & Micro-Recoil:** `{mood_spec['hit_stop']}`
- **Smoothness Guarantee:** True `24 fps` with cosine camera easing (`0.5*(1-cos(pi*p))`), `4–6f` anticipation, `2–4f` secondary ear/fur/cloth drag, `J-cut` audio pre-lap, and `ZERO` rainbow glare / RGB glitch / eye-blocking particles!

## 20. Kid-Psychology Anti-Scroll Engagement Check
- **Why Kids Won't Scroll On This Shot:** {mood_spec['kid_hook']}
- **Pattern Reset:** Shifts camera scale, facial micro-expression, ear-candy SFX, or physical gag/surprise relative to Scene `{max(1, bi - 1):02d}`!
- **Tactile Ear-Candy Pair:** `{mood_spec['sfx_primary']}` + native `48 kHz` contact foley.
- **Relatability & Wholesome Payoff Check:** One unmistakable primary emotion (`{emotion}`) readable at `160×90` phone scale — builds empathy, curiosity, laughter, or wonder leading safely toward the heartwarming ending!
"""

    return {
        "beat_index": bi,
        "filename": f"SCENE_{bi:02d}_DEEP_SPEC.md",
        "word_count": len(md.split()),
        "lane": lane,
        "vids_mode": vids_mode,
        "typography_mode": typo["mode"],
        "typography_text": typo["text"],
        "ingredients_3_slots": packed["slots"],
        "continuity_state": cur_state,
        "is_eating_or_prop": is_eating,
        "mood_id": mood_id,
        "bpm": mood_spec["bpm"],
        "musical_key": mood_spec["key"],
        "audio_mode": amode,
        "turn_owner": turn_dir["turn_owner"],
        "is_silence_drop": is_silence,
        "start_frame_prompt": vids_start_frame,
        "motion_audio_prompt": vids_motion_audio,
        "edit_delta_prompt": vids_edit_delta,
        "markdown": md,
    }


def build_deep_scene_pack(
    project_dir: Path,
    script_pkg: Dict[str, Any],
    prompt_pack: Optional[Dict[str, Any]] = None,
    film_title: str = "",
    char_names_raw: str | Dict[str, str] | None = None,
    audio_mode: str = "hybrid",
) -> Dict[str, Any]:
    """Compile 20-section ~3-4 page Director Bibles for every beat + combined screenplay + Google Vids JSON."""
    beats = list(script_pkg.get("beats") or [])
    p_by_idx = {int(p.get("beat_index", i + 1)): p for i, p in enumerate((prompt_pack or {}).get("prompts") or [])}
    char_map = {str(c.get("id") or f"CHAR_{i+1:02d}").upper(): c for i, c in enumerate(script_pkg.get("character_bible") or [])}
    loc_map = {str(l.get("id") or f"LOC_{i+1:02d}").upper(): l for i, l in enumerate(script_pkg.get("environment_library") or script_pkg.get("location_bible") or [])}
    char_names = _parse_char_names(char_names_raw)
    for cid, c in char_map.items():
        if cid not in char_names and c.get("name"):
            char_names[cid] = str(c["name"]).strip()

    scenes_dir = project_dir / "plans" / "scenes"
    scenes_dir.mkdir(parents=True, exist_ok=True)

    seen_chars: set = set()
    prev_state = "clean_default_warm_dry"
    scene_docs: List[Dict[str, Any]] = []
    combined_parts: List[str] = [
        f"# MASTER 3D DIRECTOR'S SCREENPLAY — {film_title or script_pkg.get('topic', 'CartoonX Film')}",
        "",
        f"- **Style:** `{script_pkg.get('visual_style', 'pixar_3d_cartoon')}` | **Genre:** `{script_pkg.get('niche', 'drama_emotional')}` | **Scenes:** `{len(beats)}` | **Aspect:** `{script_pkg.get('aspect_ratio', '16:9')}`",
        "- **Backend:** `100% Google Vids (vids_* MCP ONLY — zero Google Flow)`",
        "- **Reference Craft:** *Quack* (`JB3gUW9mS-c`), *Le Mal-Aimé 2* (`Mm8IyhCiK8A`), *One Brave Trunk* (`QhOEUWK3QQE`), *Grizzy & the Lemmings* (`tF4Sx8o-Uhc`), *Miniature Whale Rescue*",
        "",
        "---",
        "",
    ]

    dispatch_items: List[Dict[str, Any]] = []
    for idx, beat in enumerate(beats):
        bi = int(beat.get("beat_index", idx + 1))
        p_item = p_by_idx.get(bi, {})
        res = _render_scene_markdown(
            idx=idx, total=len(beats), beat=beat, prompt_item=p_item,
            script_pkg=script_pkg, char_map=char_map, loc_map=loc_map,
            char_names=char_names, seen_chars=seen_chars,
            film_title=film_title, prev_state=prev_state, audio_mode=audio_mode,
        )
        prev_state = res["continuity_state"]
        out_md = scenes_dir / res["filename"]
        out_md.write_text(res["markdown"], encoding="utf-8")
        combined_parts.append(res["markdown"])
        combined_parts.append("\n---\n")
        scene_docs.append({k: v for k, v in res.items() if k != "markdown"})
        dispatch_items.append({
            "beat_index": bi,
            "lane": res["lane"],
            "vids_mode": res["vids_mode"],
            "ingredients_3_slots": res["ingredients_3_slots"],
            "typography_mode": res["typography_mode"],
            "typography_text": res["typography_text"],
            "start_frame_prompt": res["start_frame_prompt"],
            "motion_audio_prompt": res["motion_audio_prompt"],
            "mood_id": res["mood_id"],
            "bpm": res["bpm"],
            "musical_key": res["musical_key"],
            "audio_mode": res["audio_mode"],
            "turn_owner": res["turn_owner"],
            "is_silence_drop": res["is_silence_drop"],
            "continuity_state": res["continuity_state"],
            "edit_delta_prompt": res["edit_delta_prompt"],
        })

    master_md = project_dir / "plans" / "MASTER_DIRECTOR_SCREENPLAY.md"
    master_md.write_text("\n".join(combined_parts), encoding="utf-8")

    dispatch_json = project_dir / "plans" / "google_vids_dispatch.json"
    avg_words = round(sum(d["word_count"] for d in scene_docs) / max(1, len(scene_docs)), 1)
    payload = {
        "schema": "cartoonx-deep-scene-dispatch/v3.1",
        "backend": "google_vids_only",
        "film_title": film_title or script_pkg.get("topic", ""),
        "audio_mode": normalize_audio_mode(audio_mode),
        "scene_count": len(scene_docs),
        "avg_words_per_scene_bible": avg_words,
        "master_screenplay_path": str(master_md.name),
        "scenes_dir": "plans/scenes",
        "character_names_registered": char_names,
        "items": dispatch_items,
    }
    dispatch_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "schema": payload["schema"],
        "scene_count": len(scene_docs),
        "avg_words_per_scene_bible": avg_words,
        "scenes_dir": str(scenes_dir),
        "master_screenplay": str(master_md),
        "dispatch_json": str(dispatch_json),
        "audio_mode": normalize_audio_mode(audio_mode),
        "typography_events": [
            {"scene": d["beat_index"], "mode": d["typography_mode"], "text": d["typography_text"]}
            for d in scene_docs
            if d["typography_mode"] != "none"
        ],
    }
