# project-intake.md — CartoonX Smart 1-Card Intake

Follow this intake rule cleanly: **read everything the user already said, skip what is already answered, and NEVER re-ask a answered question.** Save every confirmed choice immediately in `<project>/project_state.json` (never store API keys in project files).

---

## Ask Only Missing Items (ONE Clean Card)

1. **Story Idea & Soul Feeling (`Q1`):**
   - What is the story, and what **one deep feeling** should stay with the viewer when the final frame fades? (e.g., *loyalty*, *sacrifice*, *letting go*, *found family*, *silent kindness*, *hope after failure*). Or paste an existing script.
2. **Main Characters (`Q2`):**
   - Who are the `2–3` recurring characters? (Age/species, iconic headgear/outfit, contrasting color palette, height ratio, short voice sound tag — or upload reference images!).
3. **Duration, Aspect Ratio & Narrator Language (`Q3`):**
   - `60–90 s` Short (`9:16`), `2–3 min` Story (`16:9` or `2.39:1`), or `5–6 min` Short Film (`2.39:1` CinemaScope).
   - Narrator language (`Hindi`, `Hinglish`, `English`, `Nepali`, or custom).
4. **Voice 1 — Your Storyteller Voice (`Q4`):**
   - **Your own recorded voice file** (preferred for raw human soul!), OR a clean warm narration voice you supply later. *(Remember: **Voice 2** — water, ambience, foley & character speaking sounds — and **Layer 3** — cinematic music — are generated natively inside Google Vids!)*
5. **World Mood & Color Script (`Q5`):**
   - Where does the story live? (e.g., *dawn forest stream → dark cave → golden sunset lake*, *rainy mountain village → lantern hearth*, *coastal tidepool → turquoise ocean*).

---

## After Intake — Zero Unnecessary Stops
Once `Q1–Q5` are locked:
1. Initialize project folder via `python3 scripts/cartoonx.py new <project_dir>`.
2. Fill `CAST.json`, `STORY_BIBLE.json`, and `SHOT_LIST.tsv` (complete with `STORYTELLER_LEAD` / `WORLD_SPEAKS` / `SILENT_WEIGHT` audio modes).
3. Run `python3 scripts/cartoonx.py validate <project_dir>` → fix any violations before generating.
4. Generate **single-frame** `CHAR_01..CHAR_N` + `LOC_01..LOC_N` reference anchors FIRST (`references/prompt-templates.md`).
5. Generate clip-by-clip video (with native `48 kHz` audio preserved!) + separate per-act Google Vids music stems.
6. Assemble Voice 1 + Voice 2 + Layer 3, run `python3 scripts/cartoonx.py mix-check <final.mp4>`, visually inspect a character consistency sheet via `read_file`, and deliver.
