---
name: youtube-thumbnail-design
description: "High-CTR YouTube Thumbnail Prompt Engineering & A/B Design Guide (MeiGen Blueprint Method + Gallery Archetypes): 11 proven thumbnail presets, Realistic/Anime/Illustration style modes, spatial composition, typography hierarchy, safe zones, and multi-direction DeepX A/B batch generation."
---

# YouTube Thumbnail Design System (MeiGen Blueprint Method — Prompting Only)

> Adapted from **MeiGen-AI-Design-MCP** (`REALISTIC_SYSTEM_PROMPT`, `ANIME_SYSTEM_PROMPT`, `ILLUSTRATION_SYSTEM_PROMPT`, `prompt-crafter`, and top-performing editorial creator blueprints) for **prompt engineering only**, rendered exclusively through **DeepX Google Flow Standard Mode (`Nano Banana 2.1` / `Pro`)**.
>
> **STRICT EXECUTION LAW**:
> - **MeiGen is for PROMPTING ONLY**: Never call `meigen` media generation tools (`generate_image`, `generate_video`, `render_video_draft`, etc.) or offer to use MeiGen credits. Only use MeiGen datasets/blueprints to craft prompts.
> - **Human Art Direction (Zero AI-Slop Mandate)**: Never output generic AI tropes like glowing crystal brains, floating holographic rings, cyber neon portals, shattered glass clichés, or jagged lightning bolts. Always compose grounded 35mm/50mm commercial photography, clean tactile creator desks, or Vox/Swiss paper editorial collages with generous negative space and crisp flat sans typography.
> - **Google Flow Standard Mode ONLY**: Always generate thumbnails/videos with `"generation_mode": "standard"` (Agent Mode is disabled in `youtube-automation` and must never be requested or enabled).

---

## 1. The 4 Core Human-Editorial Composite Laws

Never write vague prompts like `"cool tech YouTube thumbnail, vibrant, cinematic"` or AI-slop clichés (`"glowing crystal brain"`, `"floating holograms"`, `"cyber neon rings"`). Every prompt engineered by `yt_thumbnail_prompt` and `yt_thumbnail_ab_prompts` uses commercial studio & editorial designer art direction:

1. **Concrete Real-World Conflict & Hero Props (`buildTopicVisualScene` / `visual_scene`)**: Anchor the frame with tangible physical props (DSLR/laptop setup, clean analytics chart, paper case folder, walnut desk, real physical scale or clockwork) and clear emotional/story contrast.
2. **Clean 3-Plane Depth Without Clutter**:
   - **Foreground**: Sharp 35mm/50mm hero subject, hands, or cutout object anchored at a rule-of-thirds focal point.
   - **Midground**: Clean flat/frosted metric card, minimal chart curve, or pinned editorial clipping (zero floating neon rings or sparks).
   - **Background**: Uncluttered matte studio sweep, warm textured cardstock, or soft natural bokeh leaving 40%+ breathing space.
3. **Natural Studio Lighting & Real Materials**: Soft overhead diffuser key + subtle warm practical tungsten or natural daylight bounce over real walnut, matte aluminum, cotton archival paper, and silver-gelatin film grain.
4. **Legible Flat/Paper-Depth Typography & Safe Zones**:
   - **16:9 Long Video**: Crisp bold flat/editorial sans headline (2–4 punchy words, partial Z-depth overlap, zero fake metallic bevels) with the **lower-right corner** dark and unobstructed for YouTube's duration badge.
   - **9:16 / Vertical Shorts**: Center 60% vertical band clear of top caption and bottom/right UI overlays.

---

## 2. Three Style Modes (`style_mode`)

| `style_mode` | Visual Engine Target | Core Prompt Signature |
|---|---|---|
| `realistic` *(default)* | Commercial editorial photography | Sony A7R V 35mm f/1.8 natural softbox key + practical fill, authentic material textures (walnut, brushed aluminum, paper), natural filmic color grading |
| `anime` | Hand-painted theatrical key art | Studio Ghibli / Makoto Shinkai clean ink linework, warm painted daylight clouds and tactile backgrounds, zero particle clutter |
| `illustration` | Swiss editorial & paper collage | Vox / Swiss poster & matte cardstock collage, crisp flat shapes, clean two-tier paper shadows, disciplined 3-color palette |

---

## 3. Eleven Pro Editorial Thumbnail Archetypes (`archetype`)

### Creator Growth & Editorial Archetypes
1. **`swiss_youtube_growth`** — Studio-lit subject or clean tactile product beside a crisp flat coral-red growth curve and 1 minimal metric card on clean matte studio backdrop. Best for Creator Growth, Business, Marketing.
2. **`split_before_after`** — Clean vertical hairline 50/50 comparison: muted cool cluttered setup (Left) vs crisp bright organized outcome (Right) with subtle emerald badge. Best for Tutorials, Fixes, Fitness, Audits.
3. **`dual_exposure_portrait`** — High-contrast monochrome silver-gelatin editorial portrait layered gently behind sharp full-color foreground subject with crisp matte hairline frame. Best for Mindset, Documentary, Interviews.
4. **`spatial_typography_3d`** — Physical foreground prop cleanly overlapping oversized flat matte architectural typography on an uncluttered studio sweep. Best for Commentary, Bold Claims, Design.
5. **`dark_pro_ui_showcase`** *(alias: `dark_neon_saas_dashboard`)* — Clean Dark-Mode Pro UI & Product Showcase: brushed-aluminum laptop/monitor angled crisply beside a minimal Linear/Apple-style chart card on matte obsidian backdrop. Best for Tech, AI Agents, MCP, SaaS.
6. **`isometric_tech_cutaway`** — Precision disassembled aluminum/copper hardware knolling or Dieter Rams industrial schematic diagram with max 2 crisp pointer tags. Best for Architecture, System Breakdowns, Hardware.

### Core Studio & Documentary Archetypes
7. **`tactile_workspace`** — 3/4 pro creator walnut desk shot, 3200K warm desk lamp + window fill, clean monitor breakthrough, crisp upper-left sans headline.
8. **`classical_fusion`** — Museum Editorial & Historical Documentary: sculptural bronze/marble artifact or archival object lit by gallery track spotlight on deep matte charcoal.
9. **`surreal_metaphor`** — Clean NYT/Economist editorial tabletop visual metaphor (real brass balance scale, hourglass, dominoes) with studio softbox clarity.
10. **`kinetic_blueprint`** — Warm archival cream (`#F4ECE1`) cardstock grid, layered halftone cutouts with clean white edges, and translucent yellow highlighter headline sweep.
11. **`minimalist_monolith`** — Crisp 85mm studio tabletop isolation of ONE iconic physical prop under an overhead light pool on dark matte stone.

---

## 4. Recipes for Single, Draft-Enhanced & A/B Batch Generation

### A) Engineer or Upgrade a Prompt Before Generating
```json
yt_thumbnail_prompt {
  "topic": "Autonomous YouTube MCP Workflow",
  "title_hook": "ZERO CLICK UPLOAD",
  "subtitle": "Full AI Pipeline",
  "draft_prompt": "robot clicking youtube upload button",
  "archetype": "dark_pro_ui_showcase",
  "style_mode": "realistic",
  "aspect_ratio": "16:9"
}
```
Returns both `ai_image_model_prompt` AND `technical_blueprint` (MeiGen 2-Part Hybrid Output).

### B) Generate 3 Genuinely Distinct A/B Variants (Recommended for High CTR)
Use MeiGen `prompt-crafter` multi-direction A/B workflow (`yt_thumbnail_ab_prompts` or one-call `deepx_yt_generate_thumbnail`):
```json
deepx_yt_generate_thumbnail {
  "topic": "Autonomous YouTube MCP Workflow",
  "title_hook": "ZERO CLICK UPLOAD",
  "ab_count": 3,
  "aspect_ratio": "16:9",
  "generation_mode": "standard"
}
```
Wait with `deepx_job_status { job_id, wait_seconds: 30 }`, inspect all 3 downloaded variants, and pass the strongest composition's `files[i].path` as `thumbnail_path` to `yt_publish` or `yt_update_video`. Never fall back to MeiGen media generation or Flow Agent Mode.

---

## 5. Curated `1,309` MeiGen Prompts & `100,000+` Combinatorial Design Library

- **Search Bundled `1,309` MeiGen Trending Prompts**:
  ```json
  yt_meigen_library_search { "query": "3D dashboard poster", "category": "3D", "sort": "likes", "limit": 20 }
  ```
- **Generate Deterministic Batches from `5,184,000` Unique MeiGen-Blueprint Prompts** (in repeating `offset`/`count` slices or focused by `category` / `style_mode`):
  ```json
  yt_meigen_generate_library { "category": "youtube_thumbnail", "style_mode": "realistic", "aspect_ratio": "16:9", "offset": 0, "count": 50 }
  ```
- **Export `100,000+` Prompts Directly to Disk (Single JSONL or Repeating 1,000-Item Chunks)**:
  ```sh
  # Single 100,000-prompt JSONL library:
  python3 ~/extensions/youtube-automation/scripts/generate_meigen_prompts.py --count 100000 --out ~/meigen-prompts-library/meigen_design_100k.jsonl

  # Or export in repeating 1,000-prompt chunks:
  python3 ~/extensions/youtube-automation/scripts/generate_meigen_prompts.py --count 100000 --chunk-size 1000 --out ~/meigen-prompts-library/batch.jsonl
  ```
