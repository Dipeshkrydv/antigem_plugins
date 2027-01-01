# CartoonX — Character-Consistent Emotional Storytelling Studio (`v1.1.0`)

Standalone **AntiGem plugin & skill** following the repository standard of `Dipeshkrydv/antigem_plugins`.

CartoonX focuses **100% on one craft**: deeply emotional, meaning-rich 3D cartoon shorts & films powered natively by **Google Vids / Veo / Gemini video generation**:
- **7-Lock Character Consistency + 24fps Psychology** (measured frame-by-frame from *Quack*, `JB3gUW9mS-c`)
- **Dual-Voice Storytelling & Scripting Engine** (`STORYTELLING_AND_SCRIPT_ENGINE.md` — 5 proven emotional archetypes, breathing gaps, 125–145 WPM)
- **4-Section Prompting Engine & 7-Slot Compiler** (`PROMPT_ENGINE_AGENT.md` + `cartoonx.py compile-prompts`)
- **Dual-Voice Cinema Audio Bus** (`AUDIO_DUAL_VOICE_STANDARD.md`):
  1. **Voice 1 (You):** Your storyteller narration
  2. **Voice 2 (Google Vids Native `48 kHz` Audio):** Water, ambience, foley & expressive character vocalizations
  3. **Layer 3 (Google Vids Native Music):** Distinct per-act orchestral/acoustic stems (`LRA 10–18 LU` film / `8–14 LU` short)

## Quickstart
```bash
python3 scripts/cartoonx.py new projects/my_film
python3 scripts/cartoonx.py validate projects/my_film
python3 scripts/cartoonx.py compile-prompts projects/my_film
python3 scripts/cartoonx.py sheet final.mp4 -o qa_sheet.jpg --count 12 --cols 4
python3 scripts/cartoonx.py mix-check final.mp4 --mode film
python3 scripts/cartoonx.py self-test
```

## Directory Structure
```text
cartoonx/
├── manifest.json                         # AntiGem plugin manifest v3 (v1.1.0)
├── icon.svg                              # Warm-clay sunset cinema icon
├── SKILL.md                              # Master rule (synced to AGENT/AGENTS/CLAUDE/GEMINI.md)
├── CREATIVE_DIRECTOR.md                  # Emotional variety, 4-shot scale rotation, silence budgets
├── STORYTELLING_AND_SCRIPT_ENGINE.md     # Soul thesis, 5 archetypes, Dual-Voice script engine
├── PROMPT_ENGINE_AGENT.md                # 4-section blueprint & 7-slot clip prompt compiler
├── CHARACTER_PSYCHOLOGY_BIBLE.md         # Measured 24fps FBF psychology & 7-Lock consistency
├── AUDIO_DUAL_VOICE_STANDARD.md          # Dual-voice & Google Vids music bus
├── references/                           # Quack 60-shot + seqA-seqF proof, intake, prompts, QC
├── templates/                            # CAST, STORY_BIBLE, SHOT_LIST, project_state templates
├── scripts/cartoonx.py                   # Zero-dep CLI (new, validate, compile-prompts, mix-check, sheet, self-test)
└── skills/cartoonx.md & skills/cartoonx/SKILL.md
```
