# 3D Video Editing Studio — Creative Director Manual

## 1. Visual Variety & Pacing Law
- **One new 3D beat every 0.7s–1.4s** in Shorts (`blocky_story`, `survival_3d`, `arcade_3d`), or **1.1s–1.8s** in explainers/noir/mythology (`clinic_explainer`, `noir_3d`, `toon_mythology`).
- Never leave a single static wide frame sitting idle for more than **2.2 seconds** without a cut, camera reframe, facial reaction, prop reveal, or pose change.
- Alternate wide establishing shots (`ref-drone-descend`, `pullback-reveal`) -> medium two-shots (`ref-truck`) -> close reaction punch-ins (`ref-insert`, `ref-creep`).

## 2. Hard Design Budgets (No Template Repetition)
- **Rubber stamps (`stamp`)**: maximum **2 per video**, separated by at least 3 shots. Rotate through `sign` cards, `bulb`, `sparkle`, `icon` badges, `say` speech bubbles, and mood lighting changes (`day` / `sunset` / `night`).
- **Transitions (`in`)**: mostly clean hard cuts matched to phrase changes (`whip` / `zoom` / `flash` reserved for scene teleports and Act breaks, ~1 every 3–5 shots).
- **3-Act Energy Arc**:
  - **Act 1 Hook (0–15%)**: Immediate visual pattern interrupt (`ref-drone-descend` or sudden prop scale / `banner` title).
  - **Act 2 Proof & Contrast (15–80%)**: Split comparisons, clinical/forensic props, quantitative `sign` callouts, escalating visual stakes.
  - **Act 3 Climax & Takeaway (80–100%)**: Payoff reveal + memorable closing punchline + crowd/sparkle resolution.

## 3. Multilingual & Devanagari Safe Framing Rules
- Word-by-word captions work in English, Hindi, Hinglish, and Spanish.
- Use `*asterisks*` sparingly on **1–2 key words per phrase** (never highlight every word).
- For Hindi / Devanagari lines inside `fx[].at`, prefer numeric offsets (`"at": 0.2`) or line indices (`"at": "#0"`, `"at": {"line": 0}`) rather than English substring matching.

## 4. Zero Blocked-View & Phone Safe Zone Law
- Keep `y: 0.725` caption baseline in 9:16 so TikTok/Reels/Shorts bottom bars never cover subtitles.
- Keep `sign` and `title` banners above `y = 0.22` (outside top notch/status bar) and never overlapping character heads.
- Always run `python3 studio.py check` before rendering, and inspect a contact sheet (`python3 studio.py preview`) on multi-shot projects.
