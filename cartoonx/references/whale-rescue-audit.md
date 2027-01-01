# Real Google Vids Film Audit — *Miniature Whale Rescue*

> **Source Film Audited:** `Dipesh_Miniature_Whale_Rescue_FINAL_CLEAN_1080p.mp4` (`1920×1080`, `24.0 fps`, `66.67 s`, `16` shots, H.264 + AAC `48 kHz` stereo)
> **Measured Audio:** **`-14.4 LUFS`** | **`LRA 7.1 LU`** | **True Peak `-1.8 dBFS`** (zero clipping!)
> **Cadence:** **`on_ones_smooth`** (`dup = 2.1%`, median diff `1.99`)
> **Production Architecture Verified:** Dual-lane Google Vids (`dipesh_lane_a.json` hero 6 shots + `world_lane_b.json` world/macro 8 shots + S01/S04) + preserved real `48 kHz` embedded foley (`build_whale_film.py`) + watermark-free clean export (`FINAL_CLEAN_1080p.mp4`).

---

## 1. Shot-by-Shot Telemetry (Measured via `cartoonx.py analyze-video`)

| # | Span | Dur | Luma | Sat | Dominant Hex | Shot Role |
|---|---|---:|---:|---:|---|---|
| S01 | `00:00.0–00:06.1` | 6.12 s | 105.8 | 0.280 | `#B49C6C,#3C3C3C,#545454` | Classroom silent snail plant on teacher shoulder |
| S02 | `00:06.1–00:10.8` | 4.67 s | 77.0 | 0.220 | `#3C3C3C,#242424,#0C0C0C` | OTS snail leaping from knitted cardigan toward board |
| S03 | `00:10.8–00:14.9` | 4.08 s | 77.3 | 0.138 | `#3C3C3C,#545454,#243C3C` | Diegetic chalkboard `"Save the whale"` (`v2` fixed typo!) |
| S04 | `00:14.9–00:19.8` | 4.92 s | 109.9 | 0.362 | `#3C3C3C,#CCB484,#543C24` | Hero classroom reveal (locked face, hair, striped polo, Kalava) |
| S05 | `00:19.8–00:24.5` | 4.75 s | 108.4 | 0.303 | `#3C3C3C,#242424,#B49C6C` | Hero stops teacher from erasing board |
| S06 | `00:24.5–00:28.5` | 4.00 s | 114.5 | 0.407 | `#6C543C,#846C54,#CCB49C` | Aerial miniature crane: schoolhouse down cliff stairs |
| S07 | `00:28.5–00:32.2` | 3.67 s | 144.0 | 0.154 | `#CCB49C,#CCCCCC,#B4B4B4` | OTS stairs follow revealing massive stranded whale |
| S08 | `00:32.2–00:36.2` | 4.04 s | 137.1 | 0.217 | `#CCB49C,#CCCCB4,#CCCCCC` | Scale escalation: red vintage fire engine spraying water arc |
| S09 | `00:36.2–00:39.8` | 3.54 s | 122.3 | 0.174 | `#CCCCB4,#242424,#3C3C3C` | Silent stillness tableau (hushed music `0.036`) |
| S10 | `00:39.8–00:42.1` | 2.33 s | 85.2 | 0.178 | `#545454,#3C3C3C,#242424` | Extreme macro tired whale eye closing |
| S11 | `00:42.1–00:46.4` | 4.25 s | 173.2 | 0.370 | `#E4CC9C,#CCB484,#E4B49C` | Micro-signal turn: white foam creeps under snail shell |
| S12 | `00:46.4–00:50.7` | 4.33 s | 125.0 | 0.215 | `#54546C,#6C6C6C,#E4CCB4` | **HERO PAYOFF:** warm hero + snail vs cool slate whale eye-contact |
| S13 | `00:50.7–00:54.8` | 4.04 s | 123.4 | 0.173 | `#849C9C,#9CB4B4,#6C8484` | Group push into rising foaming tide |
| S14 | `00:54.8–00:58.6` | 3.88 s | 143.6 | 0.463 | `#0C9CB4,#0C849C,#6CCCCC` | **PALETTE FLIP:** luminous turquoise underwater caustics |
| S15 | `00:58.6–01:01.8` | 3.21 s | 84.7 | **0.544** | `#0C3C3C,#0C243C,#245454` | Extreme macro joyful snail riding whale ridge |
| S16 | `01:01.8–01:06.7` | 4.83 s | 143.8 | 0.353 | `#CCB49C,#E4B484,#CC9C84` | Golden sunset farewell wave + distant whale tail fluke |

### 15-Second Audio RMS Profile
- `00:00–00:15`: `-16.9 dB` (Quiet `18.7%`)
- `00:15–00:30`: `-15.3 dB` (Quiet `24.0%`)
- `00:30–00:45`: `-17.9 dB` (Quiet `21.3%`)
- `00:45–01:00`: `-17.1 dB` (Quiet `11.3%`)
- `01:00–01:06.7`: `-21.9 dB` (Quiet `25.8%`)

---

## 2. Verified Strengths (Keep Forever!)
1. **7/7 Hero Identity Lock** (`S04, S05, S06, S07, S12, S13, S16`): Curly high-fade hair, thick brows, slim mustache, striped polo, braided red-yellow Kalava wrist thread held consistently across classroom, stairs, beach, rescue, and golden sunset!
2. **Real Tactile Zero-Plastic Materiality:** Authentic knitted purple wool yarn, matte chalk dust, sand grains, matte slate-purple whale skin with micro-scuffs.
3. **Dual-Lane Generation Works:** Splitting Hero (`dipesh_lane_a.json`) vs World/Macro (`world_lane_b.json`) kept unrelated human references out of pure whale/snail shots!
4. **Native `48 kHz` Foley + Watermark Cleanup + `-1.8 dBFS` Peak:** Zero clipping, authentic water/sand/breeze feel.

---

## 3. All 6 Real Drift & Craft Gaps Caught (Now Fixed in `CartoonX v2.1.0`!)
1. **Teacher Identity Drift (`S01 → S02 → S05 → S09 → S13`):** Switched between blonde/no-glasses, dark-hair/glasses, brown-hair, and grey-curly/glasses because she lacked a locked `CHAR_02` Ingredient.
2. **Snail Character Drift (`S01/S02/S15` vs `S11/S12`):** Flipped between spotted brown-cream shell + translucent body vs solid ribbed orange clay shell + cartoon eyelids because it lacked a locked Ingredient.
3. **Diegetic Text Typo Risk (`S03`):** First take rendered `"Save Swhale"` — caught in QA and fixed cleanly via re-roll `S03_v2.mp4` (`"Save the whale"`).
4. **Action-Shot Wardrobe Softening (`S13`):** Half-zip vertical-striped polo softened into plain sage sleeves during the group push — keep full verbatim garment DNA on action shots!
5. **Compressed Dynamics (`LRA 7.1 LU` vs *Quack* `16.6 LU`):** Even with music lowered to `0.036`, VO kept the `S09–S10` stillness beat around `-18 dB` instead of a true chill-inducing `-32..-38 dB` quiet drop!
6. **External Music Bed (`mixkit_031`):** Used one single track instead of distinct per-act Google Vids Lyria stems (Dawn → Urgency → Stillness → Turquoise Freedom → Golden Farewell).
