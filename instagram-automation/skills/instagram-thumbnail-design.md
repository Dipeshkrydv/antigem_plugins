---
name: instagram-thumbnail-design
description: "Complete Instagram Cover & Thumbnail Design Guide (v1.1.0): 9:16 Reel Covers with strict center 4:5/3:4/1:1 Profile Grid Safe-Zone Lock, numeric #1 ranking preservation, 4:5 Carousel Cover Hooks with accurate Slide N prompts, Story Safe Zones, A/B cover testing concepts, and built-in DeepX Google Flow Nano Banana 3 generation."
version: 1.1.0
---

# Instagram Cover & Thumbnail Design Studio (v1.1.0)

Your Instagram Cover/Thumbnail does **two jobs at once**: stopping fast scroll in Reels/Explore AND keeping your **Instagram Profile Grid** looking cohesive, editorial, and clickable at tiny `110px` mobile widths.

---

## 1. Exact Aspect Ratios & Safe-Zone Laws

| Format | Target Pixels | Ratio | Critical Safe-Zone Rule |
|---|---|---|---|
| **Reel Cover** | `1080 × 1920` | `9:16` | **PROFILE GRID SAFE-ZONE LOCK**: Keep ALL headline text, faces, and focal subjects inside the **center `4:5` (`1080×1350`) / `1:1` (`1080×1080`) square band**! Leave top `18%` and bottom `22%` clear so nothing crops on your `3:4` / `1:1` Profile Grid or hides behind Instagram's Reels caption & heart icons. |
| **Feed Photo / Carousel Cover** | `1080 × 1350` *(or `1080 × 1440`)* | `4:5` *(or `3:4`)* | Maximum vertical mobile feed real estate! Keep `10%` breathing margin on all edges and center the headline cleanly so grid thumbnails stay legible. |
| **Square Post** | `1080 × 1080` | `1:1` | Balanced centered focal hierarchy with `10%` quiet outer margin. |
| **Story Visual** | `1080 × 1920` | `9:16` | Keep **top `14%` (`260px`)** free of text (handle + progress bar) and **bottom `20%` (`380px`)** free of text (reply/heart/send bar). |

---

## 2. Human Editorial Quality (Zero AI-Slop Mandate)

- **2–4 Giant Legible Words Max**: On a 3-column Instagram Profile Grid, each tile is barely ~120px wide on a phone! Long sentences become unreadable mush. Keep Cover Hooks to **2–4 punchy words** (e.g., `"STOP DOING THIS"`, `"3X MORE SAVES"`, `"THE REAL REASON"`).
- **One Unmistakable Focal Subject**: Clean figure-ground contrast, subtle soft dark directional scrim behind text, authentic photography/editorial lighting — zero glowing neon clichés, zero floating holograms, zero crowded stickers, zero fake Instagram/TikTok UI icons.
- **10 Built-In Visual Archetypes (`ig_thumbnail_prompt`)**:
  `editorial_minimal`, `cinematic_creator`, `tactile_workspace`, `bold_typo_poster`, `luxury_macro`, `warm_analog_film`, `infographic_blueprint`, `split_comparison`, `surreal_metaphor`, `dark_pro_tech`.

---

## 3. Generating Covers via Built-in DeepX Google Flow v1.2.9

1. **Single High-CTR Cover**:
   - Call `ig_thumbnail_prompt { topic, format: "reel" | "carousel", title_hook, archetype }` to inspect the grid-safe prompt, OR go straight to:
   - `deepx_ig_generate_cover { topic, format: "reel", title_hook: "SAVE THIS FIX", archetype: "cinematic_creator" }`
2. **3 Contrasting A/B Cover Concepts**:
   - Call `ig_thumbnail_ab_prompts { topic, format: "reel" }` to compare **Variant A (Cinematic Human Hook)** vs **Variant B (Editorial Minimalist)** vs **Variant C (Before/After Split Metaphor)** before picking the winner to generate!
3. **Local Keyframe / Resize Helper (Fallback Only)**:
   - If the user wants a crisp frame directly from their Reel MP4 instead of an AI-generated cover, `scripts/render_cover.py --video <reel.mp4> --at 1.5 --aspect 9:16 --out ~/ig-covers/cover.jpg` extracts and optimizes a clean `<1.85 MB` `1080×1920` JPEG cleanly.
4. **Uploading the Cover**:
   - Pass the final image path as `cover_path` (or `thumbnail_path`) in `ig_publish_reel`. Both Direct Instagram Web (`Select from computer` inside Cover photo panel) and Meta Business Suite (`Thumbnail -> Upload image`) inject it strictly into the Cover slot — never as a duplicate slide!
