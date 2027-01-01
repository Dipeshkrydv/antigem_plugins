# THUMBNAIL ENGINE & YOUTUBE PACKAGING (GOOGLE FLOW IMAGE MODEL)

High-retention CartoonX 3D documentaries live or die by the click. Every finished project automatically produces **3 to 5 distinct `16:9` high-CTR thumbnail concepts** via **Google Vids (`vids_generate`, 3D Image)** using the locked `CHAR_01` character identity so the thumbnail and the first 3 seconds of the video share seamless visual DNA.

---

## 1. Visual Psychology & Composition Rules (Non-Negotiable)

1. **Rule of Thirds Framing**: Place `CHAR_01` (dominant expressive close-up or chest-up portrait) strictly on the left or right third, leaving clean breathing space on the opposite third for the single dramatic focal object (burning vault, falling stock ticker, radar map, top-secret dossier) and optional 2–4 word overlay text.
2. **Maximum 3–4 Visual Elements**:
   - Element 1: Expressive locked `CHAR_01` face (eyes focused, high-stakes emotion: defiance, shock, dread, or cold calculation).
   - Element 2: Primary symbolic story object (e.g., ₹500 Cr cheque, crashing chart, Siachen glacier ridge, handcuffs).
   - Element 3: Atmospheric 3-layer background establishing era & stakes (softly blurred depth, dramatic rim light).
   - Element 4 *(Optional, added in post or cleanly minimal)*: 2–4 bold high-contrast words (`"48 HOURS"`, `"₹5,000 CR SCAM"`, `"ZERO SURVIVORS"`) — NEVER clutter with sentences.
3. **Zero Baked-In Gibberish Text**: Always generate the base thumbnail artwork with **`NO text, NO letters, NO watermarks`** in Google Vids (`vids_*`) (`Google Vids 3D Image`), then optionally composite crisp Montserrat/Khand title text via FFmpeg `drawtext` so typography is razor-sharp even on 160px mobile feeds.
4. **3-Part Niche Color Palettes (High Mobile Scroll-Stop Contrast)**:
   - **Finance / Banking / Scam**: Deep Obsidian Slate (`#0E1117`) + Urgent Crimson (`#E63946`) + Warm Gold/Amber (`#F4B400`).
   - **Geopolitics / Military / Spy**: Cold Steel Navy (`#0B1F3A`) + Tactical Cyan/Ice (`#38BDF8`) + Alert Amber (`#F97316`).
   - **History / Crime / Biography**: Archival Sepia Charcoal (`#1A1614`) + Warm Tungsten Ochre (`#D97706`) + Stark Bone White (`#F8FAFC`).

---

## 2. Exact Google Vids (`vids_*` MCP ONLY) Thumbnail Generation Call

Always reference the locked `CHAR_01` sheet from the Flow library so the thumbnail face matches the documentary 100%:

```json
// Tool: vids_generate
{
  "generation_mode": "standard",
  "media_type": "image",
  "image_model": "Google Vids 3D Image",
  "aspect_ratio": "16:9",
  "count": 3,
  "references": ["CHAR_01"],
  "download": true,
  "project_id": "<vids_project_id>",
  "prompts": [
    "#THUMB_01 Cinematic semi-realistic 3D animated feature documentary YouTube thumbnail, Rule of Thirds: intense close-up of CHAR_01 on right third looking sharply toward viewer with cold determination, glowing red crashing stock ticker lines and flying 1992 paper bank receipts on left third, dark obsidian slate and crimson rim lighting, 3-layer depth, high contrast mobile legibility, NO text, NO watermark",
    "#THUMB_02 Cinematic semi-realistic 3D animated feature documentary YouTube thumbnail, dramatic split tension: CHAR_01 in left third shadowed by towering Bombay Stock Exchange facade in stormy monsoon rain, stark warm gold key light against deep indigo sky, extreme emotional tension, NO text, NO watermark",
    "#THUMB_03 Cinematic semi-realistic 3D animated feature documentary YouTube thumbnail, over-the-shoulder suspense composition: CHAR_01 standing in darkened executive office looking out over illuminated Mumbai skyline while red audit folders burn softly on foreground desk, high-contrast rim lighting, NO text, NO watermark"
  ],
  "wait_seconds": 30
}
```

---

## 3. YouTube SEO, Curiosity-Gap Titles & Synchronized Chapters

Deliver a complete packaging file (`output/youtube_package.md`) alongside `final_master.mp4`:
1. **5 Curiosity-Gap Titles** (under 62 characters each, pairing concrete scale/number + tension hook; never clickbait lies):
   - *Formula A (Countdown)*: `How [Entity] Collapsed in Just [Exact Hours/Days]`
   - *Formula B (Hidden Mechanism)*: `The [Exact Amount] Loophole That Broke [System]`
   - *Formula C (Human Stakes)*: `Inside the Night [Event] Changed [Country] Forever`
   - *Formula D (Hindi/Hinglish CartoonX 3D)*: `₹[Amount] Ka Woh Raaz Jisne [System] Hila Diya | Full Documentary`
   - *Formula E (Question Hook)*: `Why Nobody Stopped [Subject] Until It Was Too Late`
2. **SEO Description**: First 2 lines mirror the Cold Open stakes (without spoiling the Twist), followed by exact sourced citations, disclaimer/journalistic attribution note, and 5 focused hashtags.
3. **Auto-Generated YouTube Chapters**: Extracted directly from Act boundaries in `timeline_plan.json` (`00:00 Cold Open`, `00:45 Act 1: ...`, up to Act 6) with exact `MM:SS` formatting.
