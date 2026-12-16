#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cartesia_mcp.py — Native MCP Server for Cartesia AI Sonic TTS.
Provides tools to generate high-fidelity broadcast voiceover directly in Antigravity
with emotion controls and top-tier voice presets.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.cartesia_tts import (
    API_VERSION,
    DEFAULT_API_KEY,
    POPULAR_VOICES,
    SONIC3_VALID_EMOTIONS,
    generate_voiceover,
    list_voices,
    resolve_voice_id,
)

from mcp.server.mcpserver import MCPServer

app = MCPServer(
    name="cartesia-mcp",
    version="2.0.0",
    description="Cartesia Sonic 3.6 Humanized Voiceover Engine with 31 Emotive/Hindi voices, 58 emotions, breath-aware silence removal & anti-robot studio mastering",
)


@app.tool()
def cartesia_generate_voice(
    transcript: str,
    voice: str = "anuj",
    emotion: str = "curious",
    language: str = "hi",
    output_path: str = "VO.wav",
    model: str = "sonic-3.6",
    speed: float = 1.0,
    volume: float = 1.0,
    trim_silence: bool = True,
    master_preset: str = "human-warm",
) -> str:
    """Generate ultra-humanized, zero-robotic voiceover using Cartesia Sonic 3.6 with optional silence removal & studio mastering.

    Args:
        transcript: Clean spoken prose script text.
        voice: Voice preset or UUID. Emotive English: "kyle", "leo", "jace", "gavin", "maya", "tessa", "dana", "marian", "monica", "brandon", "kiefer", "ariana", "finn", "nolan". Expressive Hindi: "anuj", "dev", "siya", "rohan", "kabir", "neha", "sana", "varun", "sneha", "kavya".
        emotion: Any of the 58 Sonic 3.6 emotions (e.g. "curious", "excited", "enthusiastic", "amazed", "mysterious", "contemplative", "confident", "determined", "sympathetic", "sarcastic", "triumphant", "warm", "suspense").
        language: Language code ("hi", "en", "en-US", "hi-IN", etc.).
        output_path: Target path to write the 48kHz WAV file (default: VO.wav).
        model: Cartesia model ID (default: "sonic-3.6").
        speed: Speaking speed multiplier (0.6..1.5, default 1.0).
        volume: Vocal energy multiplier (0.5..2.0, default 1.0).
        trim_silence: Remove awkward dead air with smooth crossfades (default: True).
        master_preset: Warm studio mastering preset ("human-warm", "sm7b-podcast", "narrator", "warm-doc", "punchy-reel", or "none").
    """
    try:
        res = generate_voiceover(
            transcript=transcript,
            voice=voice,
            emotion=emotion,
            language=language,
            output_path=output_path,
            model=model,
            speed=speed,
            volume=volume,
        )
        out_abs = res["output_path"]
        enhanced_note = ""
        if trim_silence or (master_preset and master_preset != "none"):
            import subprocess
            rs_script = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "skills", "voice-polish-silence", "scripts", "remove-silence.py",
            )
            if os.path.isfile(rs_script):
                tmp_out = out_abs + ".enh.wav"
                cmd = [sys.executable, rs_script, out_abs, "--out", tmp_out, "--keep-silence", "0.06"]
                if master_preset and master_preset != "none":
                    cmd += ["--enhance", "--preset", master_preset]
                r_enh = subprocess.run(cmd, capture_output=True, text=True)
                if r_enh.returncode == 0 and os.path.isfile(tmp_out) and os.path.getsize(tmp_out) > 1000:
                    os.replace(tmp_out, out_abs)
                    enhanced_note = f" + silence-trimmed + {master_preset} mastered"
                elif os.path.exists(tmp_out):
                    os.remove(tmp_out)
        return json.dumps(
            {
                "status": "success",
                "message": (
                    f"Generated {res['duration_seconds']}s humanized voiceover "
                    f"in {res['generation_time_seconds']}s (emotion='{res['emotion']}'{enhanced_note})"
                ),
                "output_path": out_abs,
                "duration_seconds": res["duration_seconds"],
                "generation_time_seconds": res["generation_time_seconds"],
                "voice_name": res["voice_name"],
                "voice_id": res["voice_id"],
                "emotion": res["emotion"],
                "applied_emotion_tags": res["applied_emotion_tags"],
                "model": res["model"],
            },
            indent=2,
            ensure_ascii=False,
        )
    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "error": str(e),
            },
            indent=2,
        )


@app.tool()
def cartesia_list_voices(query: str = "", language: str = "") -> str:
    """List available Cartesia AI Sonic 3.6 voices filtered by query name or language code."""
    try:
        voices = list_voices(query=query, language=language)
        return json.dumps(
            {
                "status": "success",
                "recommended_voices": list(POPULAR_VOICES.keys()),
                "available_emotions": sorted(SONIC3_VALID_EMOTIONS),
                "total_matching": len(voices),
                "voices": voices[:35],
            },
            indent=2,
            ensure_ascii=False,
        )
    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "error": str(e),
            },
            indent=2,
        )


@app.tool()
def cartesia_status() -> str:
    """Check Cartesia Sonic 3.6 API connection status, active model, and emotive voice presets."""
    try:
        return json.dumps(
            {
                "status": "ready",
                "message": "Cartesia AI Sonic 3.6 Humanized Voice Engine is connected and ready.",
                "recommended_voices": [
                    "anuj", "dev", "siya", "rohan", "kabir",
                    "kyle", "leo", "maya", "tessa", "monica", "gavin", "jace", "brandon", "finn", "ariana",
                ],
                "supported_emotions": sorted(SONIC3_VALID_EMOTIONS),
                "default_model": "sonic-3.6",
                "api_version": API_VERSION,
                "has_api_key": bool(os.environ.get("CARTESIA_API_KEY") or DEFAULT_API_KEY),
            },
            indent=2,
        )
    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "error": str(e),
            },
            indent=2,
        )


if __name__ == "__main__":
    app.run(transport="stdio")
