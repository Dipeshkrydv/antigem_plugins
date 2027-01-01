"""
CartoonX v4.0.0 — 3-Mode Audio & Zero-Collision Turn-Taking Validator.

Modes:
  - `hybrid`   : User/TTS Narrator (Voice 1) + Google Vids Character Speech (Voice 2) + 48kHz Environment.
                 STRICT MUTUAL EXCLUSION: Narrator & Character NEVER overlap (>=0.25s handoff gap!).
  - `ambient`  : Pure visual + rich 48kHz environment ambience + non-verbal character micro-sounds ONLY.
  - `dialogue` : Characters speak 100% of the story inside Google Vids + 48kHz environment ambience (1 speaker/shot!).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

VALID_AUDIO_MODES = ("hybrid", "ambient", "dialogue")
ALLOWED_OWNERS = ("NARRATOR", "CHARACTER", "CHARACTER_NONVERBAL", "AMBIENCE_SILENCE")
MIN_HANDOFF_GAP_SEC = 0.25


def normalize_audio_mode(mode: str | None) -> str:
    cleaned = str(mode or "hybrid").strip().lower().replace("-", "_")
    aliases = {
        "hybrid": "hybrid", "hybrid_turn_taking": "hybrid", "with_vo": "hybrid", "vo_and_char": "hybrid",
        "ambient": "ambient", "pure_visual_ambient": "ambient", "no_vo": "ambient", "silent": "ambient", "sfx_only": "ambient",
        "dialogue": "dialogue", "full_character_dialogue": "dialogue", "char_only": "dialogue", "character_driven": "dialogue",
    }
    return aliases.get(cleaned, "hybrid")


def build_turn_audio_directive(audio_mode: str, turn_owner: str, is_silence: bool = False) -> Dict[str, str]:
    mode = normalize_audio_mode(audio_mode)
    owner = str(turn_owner or "").strip().upper()
    if mode == "ambient":
        return {
            "turn_owner": "AMBIENCE_SILENCE" if is_silence else "CHARACTER_NONVERBAL",
            "lip_sync_rule": "ZERO spoken words; only organic non-verbal mouth shapes (sigh, gasp, giggle, chew, soft smile).",
            "vids_audio_clause": (
                "48kHz embedded audio: PURE environment ambience & crisp organic foley (wind, leaves, water, footsteps, prop contact) "
                "+ subtle non-verbal character micro-sounds (soft gasp, sigh, effort grunt, chuckle). "
                "STRICTLY ZERO spoken sentences, ZERO narrator voiceover, ZERO music inside clip."
            ),
        }
    if mode == "dialogue":
        if is_silence or owner == "AMBIENCE_SILENCE":
            return {
                "turn_owner": "AMBIENCE_SILENCE",
                "lip_sync_rule": "Lips gently closed; emotional listening/reaction stillness.",
                "vids_audio_clause": "48kHz embedded audio: delicate -34..-41dB room tone / nature ambience + soft breathing ONLY. ZERO speech, ZERO music.",
            }
        return {
            "turn_owner": "CHARACTER",
            "lip_sync_rule": "Natural accurate lip-sync for ONE speaking character per shot (other characters keep mouths closed listening!).",
            "vids_audio_clause": (
                "48kHz embedded audio: character speaks their line clearly in their locked CAST.json voice profile with natural "
                "lip-sync, authentic room/outdoor reverb, and continuous environment foley (footsteps, cloth, wind, nature bed). "
                "STRICTLY ZERO off-screen narrator voice, ZERO overlapping second speaker, ZERO baked music."
            ),
        }
    if is_silence or owner == "AMBIENCE_SILENCE":
        return {
            "turn_owner": "AMBIENCE_SILENCE",
            "lip_sync_rule": "Both narrator & characters silent — pure stillness breath hold.",
            "vids_audio_clause": "48kHz embedded audio: delicate -34..-41dB environment ambience & soft exhale ONLY. ZERO speech, ZERO narrator, ZERO music.",
        }
    if owner == "CHARACTER":
        return {
            "turn_owner": "CHARACTER",
            "lip_sync_rule": "Narrator is 100% SILENT (>=0.25s breath gap before & after!). Character speaks with natural lip-sync.",
            "vids_audio_clause": (
                "48kHz embedded audio: ONLY this character speaks their exact short line in their locked CAST.json voice profile "
                "+ crisp environment foley & room acoustics. ZERO narrator overlap, ZERO second speaker."
            ),
        }
    return {
        "turn_owner": "NARRATOR",
        "lip_sync_rule": "Narrator (Voice 1) speaks — ALL on-screen character mouths STAY STRICTLY CLOSED (blink/nod/listen only, ZERO talking!).",
        "vids_audio_clause": (
            "48kHz embedded audio: ONLY subtle organic environment foley & natural ambience (water, wind, footsteps, prop contact). "
            "STRICTLY ZERO character spoken dialogue, ZERO lip movement, ZERO competing human voice!"
        ),
    }


def validate_turn_taking(
    segments: List[Dict[str, Any]],
    audio_mode: str = "hybrid",
    total_duration_sec: Optional[float] = None,
    strict_handoff: bool = False,
) -> Dict[str, Any]:
    """
    Strictly validate timed audio turns:
      - owner allowlist (catches typos like 'NARATOR' / 'CHAR')
      - no negative timestamps or invalid spans
      - speaker required on CHARACTER turns
      - zero speech-vs-speech collision AND zero speech-vs-AMBIENCE_SILENCE collision
      - >= 0.25s cross-speaker handoff gap (warning or hard error when strict_handoff=True)
      - optional full timeline duration coverage (when total_duration_sec is supplied)
    """
    mode = normalize_audio_mode(audio_mode)
    errors: List[str] = []
    warnings: List[str] = []
    speech_items: List[Dict[str, Any]] = []
    silence_items: List[Dict[str, Any]] = []
    max_end = 0.0

    for i, seg in enumerate(segments):
        owner = str(seg.get("owner") or "").strip().upper()
        if owner not in ALLOWED_OWNERS:
            errors.append(f"seg[{i}] invalid owner '{owner}' (allowed: {', '.join(ALLOWED_OWNERS)})")
            continue
        ss = float(seg.get("start_sec", 0.0))
        es = float(seg.get("end_sec", ss))
        if ss < 0.0:
            errors.append(f"seg[{i}] negative start_sec: {ss:.2f}")
            continue
        if es <= ss:
            errors.append(f"seg[{i}] invalid span: {ss:.2f} -> {es:.2f}")
            continue
        max_end = max(max_end, es)
        if mode == "ambient" and owner in ("NARRATOR", "CHARACTER"):
            errors.append(f"seg[{i}] ambient mode forbids spoken {owner} speech ({ss:.2f}-{es:.2f}s)")
        if mode == "dialogue" and owner == "NARRATOR":
            errors.append(f"seg[{i}] dialogue mode forbids NARRATOR speech ({ss:.2f}-{es:.2f}s)")
        if owner == "CHARACTER" and not str(seg.get("speaker") or "").strip():
            errors.append(f"seg[{i}] CHARACTER turn missing required speaker id/name ({ss:.2f}-{es:.2f}s)")
        if owner in ("NARRATOR", "CHARACTER"):
            speech_items.append({"idx": i, "owner": owner, "speaker": str(seg.get("speaker") or owner), "start": ss, "end": es})
        elif owner == "AMBIENCE_SILENCE":
            silence_items.append({"idx": i, "start": ss, "end": es})

    speech_items.sort(key=lambda x: (x["start"], x["end"]))
    for a_i in range(len(speech_items)):
        a = speech_items[a_i]
        for b_i in range(a_i + 1, len(speech_items)):
            b = speech_items[b_i]
            if b["start"] < a["end"] - 0.001:
                ov = round(min(a["end"], b["end"]) - b["start"], 3)
                errors.append(
                    f"COLLISION ({ov:.3f}s overlap): seg[{a['idx']}] {a['owner']}/{a['speaker']} "
                    f"({a['start']:.2f}-{a['end']:.2f}s) overlaps seg[{b['idx']}] {b['owner']}/{b['speaker']} ({b['start']:.2f}-{b['end']:.2f}s)"
                )
            elif b_i == a_i + 1 and a["speaker"] != b["speaker"]:
                gap = round(b["start"] - a["end"], 3)
                if gap < MIN_HANDOFF_GAP_SEC:
                    msg = (
                        f"TIGHT HANDOFF ({gap:.3f}s < {MIN_HANDOFF_GAP_SEC:.2f}s): "
                        f"seg[{a['idx']}] {a['owner']}/{a['speaker']} -> seg[{b['idx']}] {b['owner']}/{b['speaker']}"
                    )
                    (errors if strict_handoff else warnings).append(msg)
            else:
                break

    for sp in speech_items:
        for sil in silence_items:
            if sp["start"] < sil["end"] - 0.001 and sil["start"] < sp["end"] - 0.001:
                errors.append(
                    f"SILENCE_COLLISION: seg[{sp['idx']}] {sp['owner']}/{sp['speaker']} ({sp['start']:.2f}-{sp['end']:.2f}s) "
                    f"intrudes on AMBIENCE_SILENCE seg[{sil['idx']}] ({sil['start']:.2f}-{sil['end']:.2f}s)"
                )

    if total_duration_sec is not None and total_duration_sec > 0.0:
        if max_end < total_duration_sec - 0.50:
            errors.append(f"COVERAGE_GAP: turns end at {max_end:.2f}s but film runs {total_duration_sec:.2f}s ({total_duration_sec - max_end:.2f}s uncovered)")

    return {
        "schema": "cartoonx-audio-turn-audit/v2",
        "mode": mode,
        "segments_checked": len(segments),
        "spoken_segments": len(speech_items),
        "silence_segments": len(silence_items),
        "max_end_sec": round(max_end, 2),
        "errors": errors,
        "warnings": warnings,
        "passed": len(errors) == 0,
    }
