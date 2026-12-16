#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_all_rules.py — Final Master Rule (V4.x) Synchronizer for 2D Video Editing Studio.

Writes ONE clean, simple, everyday-English Final Master Rule across:
  - Workspace: AGENTS.md, AGENT.md, CLAUDE.md, GEMINI.md, SKILL.md, skills/2d_video_editing_studio.md
  - Installed AntiGem skill: ~/.gemini/config/skills/2d-video-editing-studio/SKILL.md
  - Global user rule: ~/.gemini/config/rules/GEMINI.md

Usage:
    python3 scripts/sync_all_rules.py            # sync all rule files + run security audit
    python3 scripts/sync_all_rules.py --local    # sync workspace files only (skip ~/.gemini)
"""
from __future__ import annotations

import argparse
import os
import re
import sys

WORKSPACE_DIR = os.environ.get(
    "STUDIO_WORKSPACE_DIR",
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
)

SKILL_FRONTMATTER = """---
name: 2d-video-editing-studio
description: Simple, autonomous 2D & 2.5D/3D video studio (V4.x) for Android Termux and Desktop. Writes clear, everyday human scripts for an 11-15 audience, searches & reads real-time trending topics, asks minimal questions (Style, Topic, Duration, Language, Ratio, BG Music Yes/No, SFX Yes/No, Voiceover choice, Asset Generator: DeepX Google Flow MCP / Anti-Gravity Agent Loop / Smart Hybrid / Paid Gemini API — plus Agent vs Standard Mode ONLY when DeepX Flow is chosen), fans out parallel sub-agents & workflows for fast motion-graphic development, asset generation and long-form chapters, locks consistent characters and scenes across short and 10-20+ min long videos, supports 6 official trained styles (finance, vox, stickman, noir, doodle, arcade), 3-tier voice with 0ms sync, and resumable -14 LUFS single-bed rendering.
---
"""

QUICK_CARD_FRONTMATTER = """---
name: 2D Video Editing Studio
description: Simple V4.x autonomous 2D & 2.5D/3D video studio with live trend search, 11-15 friendly human scripts, BGM/SFX toggles, consistent Character+Scene+Location lock, 6 official styles, and resumable 10-20+ min rendering.
version: 4.1.0
---
"""

FINAL_MASTER_RULE = """# 2D Video Editing Studio — Final Master Rule (V4.x)

> Works on **Android (Termux / AntiGem)** and **Desktop (macOS / Linux / Windows)**.
> Full style details: [`STYLES.md`](./STYLES.md) · Variety budgets: [`CREATIVE_DIRECTOR.md`](./CREATIVE_DIRECTOR.md).

---

## 1. Simple Human Language & 11–15 Audience Rule
- **Talk simple:** Keep chat replies short, clear, and friendly. Never dump giant walls of jargon.
- **Write for ages 11–15:** Every script must sound like a smart, friendly human talking to an 11 to 15 year old — short sentences, everyday words, fun real-life examples, strong hooks, and zero boring textbook or corporate words.

---

## 2. Smart Intake — Ask Only Missing Basics (Never Too Many Questions)
- **Interactive Chat (Mode A):** Skip anything the user already told you. Ask ONLY what is missing in **ONE short card**:
  1. **Style** (6 Official Trained Styles: `finance`, `vox`, `stickman`, `noir`, `doodle`, `arcade`)
  2. **Topic** *(or run live `studio.py trends --read` to search & read a hot real-time topic)*
  3. **Duration** (`45–60s` Short, `2–5 min`, or `10–20 min` Long Video)
  4. **Language** (English, Hindi, Hinglish, etc.) & **Aspect Ratio** (`16:9` or `9:16`)
  5. **BG Music?** (`Yes` / `No`) & **SFX (Sound Effects)?** (`Yes` / `No`)
  6. **Voiceover?** (`Free Edge TTS ($0)`, `Cartesia Sonic 3.6`, or `Your Own Audio File`)
  7. **Asset Generator?** (`DeepX Google Flow MCP ($0)`, `Anti-Gravity Agent Loop`, `Smart Hybrid (Flow + Loop)`, or `Paid Gemini API`)
- **Conditional Card 2 (ONLY if DeepX Google Flow MCP or Smart Hybrid is chosen):**
  - Run `deepx_check_login` first (if `LOGIN_REQUIRED`, tell them to sign in and wait).
  - Ask **once**: **Agent Mode (`<=24`/part)** or **Standard Mode (per-asset + auto Agent fallback)**.
  - *(If **Anti-Gravity Agent Loop** or **Paid Gemini API** is chosen, **skip Card 2** — zero extra questions!)*
- **Zero questions after that** — run the full pipeline and render the final video (`master.mp4`) on autopilot.
- **CLI / Headless (Mode B):** Ask zero questions. Read flags/files and run straight through.
- **No legacy tools:** Never call `kokoro_vo.py`, `whisper_align.py`, `flow-auto`, or `ws://127.0.0.1:8792`.

---

## 3. Real-Time Trending Topic Search & Deep Reader (`studio.py trends` / `read-topic`)
- When the user needs a topic or wants a researched viral script, run live search + deep read (`$0`, no API key):
  ```bash
  python3 studio.py trends --style <style> --read [--pick 1] [--duration 60|600|1200] [--project projects/<name>]
  python3 studio.py read-topic "<topic or article URL>" --style <style> [--project projects/<name>]
  ```
- Searches live **Google Trends, Google News, Wikipedia Top Views, and Reddit**, **reads the real article/Wikipedia/Reddit facts and numbers**, and saves `TOPIC_RESEARCH.md` + `TOPIC_RESEARCH.json` straight into the project so Antigravity writes a real, factual, 11–15 friendly script (never guessing from a headline).

---

## 4. Six Official Trained Styles (Pick 1 Per Video — No Lip-Flap Puppets)
Lock ONE style per project (`studio.py styles` / `studio.py recipes <style>` — 6 official trained styles, 106 recipes):
1. **`finance`** *(V4.4 Hybrid)* — High-detail 2D cel-shaded cartoon storytelling (zero photorealism, zero goofy slapstick) + mixed 3D cinema data widgets (`odometer`, `spline_chart`, `bar_chart`, `calc_card`, `balance_scale`, `kpi_ring`, `clock`, `fly`), **seamless VFX `cinema_blend` optical compositing** (light-wrap + grounded floor shadows + `blur_focus` entrances — NEVER dummy cutout stickers!), bold underlined typography (zero tiny AI kickers), automatic Phase-1 `STYLE_REF`+`CHAR_01`+`LOC_XX` lock, and `--visual-mode auto | cartoon_only | explain_only`. Never hardcode a preset character — follow the user's script.
2. **`vox`** *(3-Mode 3D Diorama · aliases: `box`, `box_paper`, `documentary`)* — `vox_white`, `vox_mix`, `vox_dark` (+ `vox_linen`) combining multi-plane photorealistic Nano Banana 3 assets into one 3D camera scene (`diorama_3d`) using **seamless VFX `cinema_blend` optical light-wrap + grounded perspective contact shadows** (NEVER white cutout sticker halos or dummy pasted edges!). Minimal editorial typography only.
3. **`stickman`** *(V4.3 Hybrid)* — Full-color 2D cartoon scenes, split-sheet stickmen, die-cut stickers, palette-matched `stickman_card`s, living camera (`breath`/`punch_react`), zero burnt-in captions.
4. **`noir`** — Cinematic mystery/documentary (`80%+` full-bleed film scenes, shallow bokeh, dark `cinema_plate`, case files; PG-13 safe for ages 11–15).
5. **`doodle`** *(V5.1 Broadcast Sketchbook Cinema)* — Full-bleed hand-drawn ink & marker/watercolor worlds + 4 tactile modes (`doodle_notebook`, `doodle_chalkboard`, `doodle_blueprint`, `doodle_kraft`), **prestige upright studio fonts (`InterDisplay-Black` / `InterDisplay-ExtraBold`)**, **Apple optical `blur_reveal` titles**, **silky 2-phase Ink-First → Color-Wash `sketch_draw`**, weightless 2.5D parallax `float`, **live self-drawing `doodle_circle` & `highlighter`**, mind-maps, `state_swap` flips, and animated charts (20 recipes).
6. **`arcade`** — 16-bit pixel stages/sprites + 80s/90s VHS/CRT HUD, HP bars, RPG dialogue boxes.

---

## 5. Consistent Character & Scene Lock + Zero Dummy Art Law (Every Video)
- **ZERO DUMMY / PLACEHOLDER ART LAW:** NEVER draw cheap PIL circles, boxes, or fake programmatic stick-figures as hero art or demo visuals. EVERY scene, character, and prop MUST be generated by a real AI image engine (**Google Flow Nano Banana 3 MCP** default, **Anti-Gravity Agent Loop**, or **Paid Gemini API**).
Never let characters or repeating rooms randomly morph between shots:
- **Phase 1 (Lock Anchors First):** Generate `STYLE_REF` + every recurring character portrait (`CHAR_01..`) + every recurring place/room plate (`LOC_01..`) before regular shots. Characters always come from the user's script (zero hardcoded cast).
- **Phase 2 (Attach Multi-Refs to Every Shot):** Put comma-separated refs (`STYLE_REF,CHAR_01,LOC_01`) in `ELEMENTS.tsv` (`ref` column) or `antigravity-loop-manifest.json` (`character_refs` + `location_refs`). Keep immutable Character DNA + single-pose Anti-Lineup lock (never split turnaround grids).
- **Generation Paths (Zero Manual Pasting):**
  - **Path A — Built-in DeepX Google Flow (`$0` default):** `Nano Banana 3 -> Pro -> 2.1 -> Anti-Gravity Loop` cascade via `studio_generate_assets` / `studio.py generate` (alias: `studio.py assets`). Keyed RGBA assets (`core/key.py`) composite via **`cinema_blend` VFX optical light-wrap + grounded floor shadows** on `finance`/`vox` (NEVER dummy white sticker cutout borders!).
  - **Path B — Anti-Gravity Bulk Loop (`scripts/antigravity-bulk-loop.py`):** Resumable parallel loop (`4–6` workers on Android, up to `12–16` on Desktop) with `style_anchor`, `character_refs`, `location_refs`, and `bulk-checkpoint.json`.
  - **Smart Hybrid (Best for Characters + Long Videos):** `studio.py loop-manifest --route hybrid` sends hero character/location scenes to Google Flow and cutouts/props to Anti-Gravity Loop in parallel.
  - **Path C (Optional):** Direct Gemini API (`GEMINI_API_KEY` + `gemini-nano-banana-3`, native RGBA).
- **Visual Proof Gate:** Run `python3 studio.py consistency` before render and `--regen` any red/failed shots.

---

## 6. Long Videos (10 to 20+ Min Rule)
For any video **5 minutes or longer** (especially 10–20 min):
1. **Chapter-by-Chapter Writing:** Build the script and storyboard in **2–3 min chapters** (~140–160 words/min), then combine into one master `LINES.tsv`, `SHOTS.json`, and `EDIT.json`. Never summarize or starve later minutes.
2. **Smart Cast & Location Reuse:** Lock `1 STYLE_REF + 2–5 CHAR_XX + 4–10 LOC_XX` in Phase 1. Reuse locations with fresh camera moves, 2.5D crops, cutouts, and widgets (`~12–18` fresh unique assets/min; visual change every `2.5–4.0s`).
3. **Smart Hybrid + Checkpoints:** Use `--route hybrid` (or Anti-Gravity Loop) so hundreds of assets resume cleanly if interrupted.
4. **Voice for Long Videos:** Per-line `vo_parts/` cache avoids re-generating unchanged lines. If Cartesia free quota is low, use `$0` unlimited **Edge Neural TTS** (`--provider edge`).
5. **Music Arc (if BG Music = Yes):** Switch crossfaded music tracks every `3–4 min` (`bed_01..bed_05`) so 10–20 min videos stay fresh.
6. **Split & Lossless Single-Bed Join (Flat `<180 MB` RAM):**
   ```bash
   python3 studio.py split --project projects/<name> --part-sec 120 --render
   python3 studio.py join  --project projects/<name> --out master.mp4
   ```
   *(Auto-resumes already finished parts; pass `--force` only to re-render. Joins video-only CFR chunks with `-c:v copy` over ONE seamless `-14 LUFS` `mix.wav`.)*

---

## 7. Voice, BGM/SFX Choice, 0ms Sync & Clean Finish
- **3-Tier Voice (`core/voice.py`):** Cartesia Sonic 3.6 (`CARTESIA_API_KEY`) -> `$0` Edge Neural TTS (`--provider edge`) -> User Audio (`--input-audio VO.wav` + `studio.py sync`). Extra cleanup tools: `voice-polish`, `voice-director`, `sfx-spot`, `ref-audio`.
- **Strictly Follow User's BGM & SFX Choice:**
  - Save `"audio": {"bgm": true/false, "sfx": true/false}` in `EDIT.json` and/or pass `--no-bgm` / `--no-sfx` to `studio.py mix`, `render`, or `autopilot`.
  - Voice-only (`--no-bgm --no-sfx`), SFX-only (`--no-bgm`), BGM-only (`--no-sfx`), and Full Mix all master cleanly to **-14 LUFS / -1.5 dBTP**.
- **0ms Sync & Clean Look:** Run `sync-audit`, `pacing`, and `qc` before render. Max 2 short text items/scene, dynamic topic-matched fonts (`resolve_topic_fonts()`, HarfBuzz Latin + Devanagari), soft padded shadows, rubber stamp max 2x/video, zero jitter loops, zero hardcoded API keys.
- **Quick Pipeline:**
  ```bash
  python3 studio.py doctor && python3 studio.py new projects/<name>
  python3 studio.py trends --style <style>
  python3 studio.py script-audit --project projects/<name>
  python3 studio.py voice --project projects/<name> --voice anuj --lang en
  python3 studio.py direct --project projects/<name> --style <style> --aspect 16:9
  python3 studio.py generate --project projects/<name> --mode agent   # or `assets` / `loop-manifest --route hybrid`
  python3 studio.py key --project projects/<name>
  python3 studio.py consistency --project projects/<name>
  python3 studio.py sync-audit --project projects/<name> && python3 studio.py pacing --project projects/<name> && python3 studio.py qc --project projects/<name>
  python3 studio.py mix --project projects/<name> [--no-bgm] [--no-sfx]
  python3 studio.py render --project projects/<name> --fast           # for >=5m use `split --part-sec 120 --render` + `join`
  ```
- **Show Final Output Inline (AntiGem Native Preview — never raw HTML video tags):**
  ```markdown
  ![Storyboard QC Sheet](/abs/path/to/project/_stills/sheet.jpg)
  ![Final Master](/abs/path/to/project/master.mp4)
  ```

---

## 8. Parallel Sub-Agent Acceleration (Mandatory for Faster Motion Graphics & Production)
Never do large motion-graphic builds, multi-chapter storyboards, or bulk asset/QA work slowly one-by-one when tasks can run in parallel. **Actively fan out multiple specialized sub-agents (`invoke_subagent` / `run_workflow`)** to cut total build time by 3–5×:
1. **Motion-Graphic Development & Engine Upgrades (Parallel Builders):**
   - Split independent motion-graphic tasks across parallel sub-agents with **disjoint file/module ownership** (e.g., Sub-Agent A builds new animated widgets/charts, Sub-Agent B builds custom transitions/camera FX, Sub-Agent C builds style recipes & prompt contracts, Sub-Agent D writes & runs visual QC + `selftest` verification).
2. **Parallel Chapter Writing & Storyboarding (Especially 5–20+ Min Videos):**
   - Fan out **3–6 chapter sub-agents in parallel** so each sub-agent writes its own 2–3 min chapter (`chapter_01..06`), shot list, and motion-graphic choreography concurrently — then the coordinator merges them cleanly into one master `LINES.tsv`, `SHOTS.json`, and `EDIT.json`.
3. **Parallel Voice + Asset Generation + Keying:**
   - Run **voiceover synthesis (`studio.py voice`)** in parallel with **Phase-1 anchor generation (`STYLE_REF`, `CHAR_01..`, `LOC_01..`)**.
   - Once Phase-1 anchors lock, fan out **Phase-2 asset generation across parallel workers/sub-agents** (`scripts/antigravity-bulk-loop.py` via `run_workflow`, 4–6 workers on Android / 12–16 on Desktop, or Smart Hybrid Flow + Loop running simultaneously).
4. **Parallel Audit, Pre-Flight QC & Chunk Verification:**
   - Run independent audits (`script-audit`, `consistency`, `sync-audit`, `pacing`, `qc`) and independent visual-still checks in parallel before final render/join.
5. **Zero-Conflict Coordination Rule:**
   - Give every sub-agent a clear, disjoint scope (specific chapter, scene range, or file set) so two sub-agents never overwrite the same file; the coordinator always merges final JSONs and runs the final `qc` + `render` + visual proof check.
6. **$0 Free-Plan Crazy-Quality Fast Stack (Zero Paid APIs Needed):**
   - **Voice (`$0` unlimited):** Free Edge Neural TTS (`--provider edge`) + `voice-polish` + `-14 LUFS` warm broadcast mastering (automatic fallback if Cartesia quota is empty).
   - **Visuals (`$0` unlimited):** DeepX Google Flow MCP (`Nano Banana 3 -> Pro -> 2.1 -> Anti-Gravity Loop` auto-cascade, Agent Mode `<=24`/part or `--route hybrid` parallel workers) + Phase-1 `STYLE_REF`/`CHAR_01`/`LOC_XX` lock + seamless VFX `cinema_blend` compositing (light-wrap + grounded floor shadows — zero dummy cutout borders!).
   - **Fast Smooth Render (`$0`):** Parallel chapter/asset preparation + `studio.py render --fast` (or `split --part-sec 120 --render` + lossless `-c:v copy` `join` for 5–20+ min videos at flat `<180 MB` RAM).
"""


def write_text(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.strip() + "\n")
    print(f"  ✓ synced {path}")


def sync_rules(include_global: bool = True) -> None:
    print(">>> Syncing Final Master Rule (V4.x) across all rule & skill files...")

    # 1. Workspace rule files
    for fname in ("AGENTS.md", "AGENT.md", "CLAUDE.md", "GEMINI.md"):
        write_text(os.path.join(WORKSPACE_DIR, fname), FINAL_MASTER_RULE)

    # 2. Workspace SKILL.md & plugin quick card
    skill_doc = SKILL_FRONTMATTER + "\n" + FINAL_MASTER_RULE
    write_text(os.path.join(WORKSPACE_DIR, "SKILL.md"), skill_doc)
    write_text(
        os.path.join(WORKSPACE_DIR, "skills", "2d_video_editing_studio.md"),
        QUICK_CARD_FRONTMATTER + "\n" + FINAL_MASTER_RULE,
    )

    # 3. Installed AntiGem skill + global user GEMINI.md rule
    if include_global:
        home = os.path.expanduser("~")
        installed_skill = os.path.join(home, ".gemini", "config", "skills", "2d-video-editing-studio", "SKILL.md")
        global_rule = os.path.join(home, ".gemini", "config", "rules", "GEMINI.md")
        if os.path.isdir(os.path.dirname(installed_skill)):
            write_text(installed_skill, skill_doc)
        if os.path.isdir(os.path.dirname(global_rule)):
            write_text(global_rule, FINAL_MASTER_RULE)


def audit_security(target_dir: str) -> None:
    print("\n>>> Running API key security audit...")
    key_patterns = [
        re.compile(r"sk_car_[a-zA-Z0-9_\-]{18,}"),
        re.compile(r"AIzaSy[a-zA-Z0-9_\-]{30,}"),
        re.compile(r"cartesia_[a-zA-Z0-9_\-]{20,}"),
        re.compile(r'(?i)api[_-]?key\s*[:=]\s*["\'][a-zA-Z0-9_\-]{20,}["\']'),
    ]
    ignore_hints = ("fake", "dummy", "CARTESIA_API_KEY=", "your_key", "Create API Key", "api_key_here")
    violations = []
    for root, dirs, files in os.walk(target_dir):
        dirs[:] = [
            d for d in dirs
            if d not in (".git", "__pycache__", ".pytest_cache", "node_modules", "_stills", "elements", "backups")
        ]
        for fn in files:
            if not fn.endswith((".py", ".md", ".json", ".tsv", ".sh", ".txt", ".ass")):
                continue
            fp = os.path.join(root, fn)
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    for idx, line in enumerate(f, 1):
                        if any(h in line for h in ignore_hints):
                            continue
                        for pat in key_patterns:
                            if pat.search(line):
                                violations.append(f"{fp}:{idx}")
            except OSError:
                pass
    if violations:
        print("✗ SECURITY AUDIT FAILED! Potential API keys found:")
        for v in violations:
            print("  ", v)
        sys.exit(1)
    print("✓ Security audit passed: 0 API key leaks.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Sync the Final Master Rule (V4.x) across workspace & global config")
    ap.add_argument("--local", action="store_true", help="Sync workspace files only (skip ~/.gemini)")
    a = ap.parse_args()
    sync_rules(include_global=not a.local)
    audit_security(WORKSPACE_DIR)
    print("\n✓ All rules synchronized cleanly.")


if __name__ == "__main__":
    main()
