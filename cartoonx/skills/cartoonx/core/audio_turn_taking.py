"""
CartoonX v3.2.0 — 3-Mode Audio & Zero-Collision Turn-Taking Validator.

Modes:
  - `hybrid`   : User/TTS Narrator (Voice 1) + Google Vids Character Speech (Voice 2) + 48kHz Environment.
                 STRICT MUTUAL EXCLUSION: Narrator and Character NEVER speak at the same time (>=0.25s handoff gap!).
  - `ambient`  : Pure visual + rich 48kHz environment ambience + non-verbal character micro-sounds ONLY (0% VO, 0% spoken dialogue).
  - `dialogue` : Characters speak 100% of the story inside Google Vids + 48kHz environment ambience (0% narrator VO, 1 speaker per shot!).
"""

from __future__ import annotations

from typing import Any, Dict, List

VALID_AUDIO_MODES = ("hybrid", "ambient", "dialogue")
MIN_HANDOFF_GAP_SEC = 0.25


def normalize_audio_mode(mode: str | None) -> str:
    cleaned = str(mode or "hybrid").strip().lower().replace("-", "_")
    aliases = {
        "hybrid": "hybrid",
        "hybrid_turn_taking": "hybrid",
        "with_vo": "hybrid",
        "vo_and_char": "hybrid",
        "ambient": "ambient",
        "pure_visual_ambient": "ambient",
        "no_vo": "ambient",
        "silent": "ambient",
        "sfx_only": "ambient",
        "dialogue": "dialogue",
        "full_character_dialogue": "dialogue",
        "char_only": "dialogue",
        "character_driven": "dialogue",
    }
    return aliases.get(cleaned, "hybrid")


def build_turn_audio_directive(audio_mode: str, turn_owner: str, is_silence: bool = False) -> Dict[str, str]:
    """Return exact lip-sync + Google Vids 48kHz audio prompt clauses for a scene."""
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
        if is_silence:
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
                "lip-sync, authentic room/outdoor reverb, and continuous environment foley (footsteps, cloth, wind, kitchen/nature bed). "
                "STRICTLY ZERO off-screen narrator voice, ZERO overlapping second speaker, ZERO baked music."
            ),
        }
    # hybrid turn-taking (strict mutual exclusion!)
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


def validate_turn_taking(segments: List[Dict[str, Any]], audio_mode: str = "hybrid") -> Dict[str, Any]:
    """
    Validate a list of timed audio segments `{start_sec, end_sec, owner, speaker?, text?}`
    for zero narrator-vs-character speech collisions & clean >=0.25s breath handoffs.
    """
    mode = normalize_audio_mode(audio_mode)
    errors: List[str] = []
    warnings: List[str] = []
    speech_items: List[Dict[str, Any]] = []

    for i, seg in enumerate(segments):
        owner = str(seg.get("owner") or "").strip().upper()
        ss = float(seg.get("start_sec", 0.0))
        es = float(seg.get("end_sec", ss))
        if es <= ss:
            errors.append(f"seg[{i}] invalid span: {ss:.2f} -> {es:.2f}")
            continue
        if mode == "ambient" and owner in ("NARRATOR", "CHARACTER"):
            errors.append(f"seg[{i}] ambient mode forbids spoken {owner} speech ({ss:.2f}-{es:.2f}s); use NONVERBAL or AMBIENCE_SILENCE")
        if mode == "dialogue" and owner == "NARRATOR":
            errors.append(f"seg[{i}] dialogue mode forbids NARRATOR speech ({ss:.2f}-{es:.2f}s); characters must carry the story")
        if owner in ("NARRATOR", "CHARACTER"):
            speech_items.append({"idx": i, "owner": owner, "speaker": str(seg.get("speaker") or owner), "start": ss, "end": es})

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
                    warnings.append(
                        f"TIGHT HANDOFF ({gap:.3f}s < {MIN_HANDOFF_GAP_SEC:.2f}s): seg[{a['idx']}] {a['owner']}/{a['speaker']} -> seg[{b['idx']}] {b['owner']}/{b['speaker']}"
                    )
            else:
                break

    return {
        "schema": "cartoonx-audio-turn-audit/v1",
        "mode": mode,
        "segments_checked": len(segments),
        "spoken_segments": len(speech_items),
        "errors": errors,
        "warnings": warnings,
        "passed": len(errors) == 0,
    }
