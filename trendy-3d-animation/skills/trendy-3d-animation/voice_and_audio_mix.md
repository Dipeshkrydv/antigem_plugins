---
name: 3d-voice-and-audio-mix
description: Multi-provider voice synthesis (Edge-TTS, Cartesia, ElevenLabs MP3 + Whisper/SRT alignment) and -14 LUFS sidechain audio mixing.
version: 1.0.0
---

# 3D Voice & Audio Mix

- `core/voice.py`: supports free `edge-tts` (`en-US-ChristopherNeural`, `hi-IN-MadhurNeural`), `cartesia` SSE word timestamps, or user-provided `audio/vo.mp3`.
- `core/align.py`: aligns every spoken word via `faster-whisper` / `openai-whisper`, SRT, JSON alignment, or energy DP so visual captions land on the exact millisecond.
- `core/mix.py`: resolves sounds from `<project>/sfx/`, `audio/sfx_blocky/` (33 WAVs), and `audio/sfx/` (12 curated risers/whooshes/pops), ducks background music under speech via envelope follower, and normalizes final `build/mix.wav` to `-14 LUFS`.
