# Google Flow Active Model & Quota Fallback Matrix (Dec 15, 2026 Live UI)

| Category | Model | Status (Dec 15, 2026) | Auto Fallback / Routing | Notes |
| --- | --- | --- | --- | --- |
| **Image (Default)** | `Nano Banana 3` | **Active (Default)** | On quota -> `Nano Banana 2.1` | Keys `BELUGA_THINKING_LOW` / `BELUGA_THINKING_MED` / `BELUGA_THINKING_HIGH`; native `1k`/`2k` + `2K`/`4K`/`8K` upscale, **Thinking level** (`Low` / `Medium` / `High`), **14 aspect ratios**, up to 14 refs, SVG/PNG, hover layer Edit/Extract |
| **Image (Fallback #1)** | `Nano Banana 2.1` | **Active** | On quota -> `Nano Banana 2 Lite` | Key `BELUGA`; high-detail model (legacy alias `Nano Banana Pro` automatically maps here) |
| **Image (Fallback #2)** | `Nano Banana 2 Lite` | **Active (Free Tier)** | Final image fallback | Key `HARBOR_SEAL`; fastest low-cost tier |
| **Video (Default)** | `Omni 1.2 Flash` *(alias `Omni Flash 1.2`)* | **Active (Default)** | — | 3–15s clips, `360p` (1 credit/s) / `720p` (3 credits/s) / `1080p`, `16:9`/`9:16`, Frames & Ingredients, `@Voice`, Omni Extend |
| **Video (Budget)** | `Veo 3.1 - Lite` | **Active** | — | 4/6/8s clips at `720p`/`1080p`, `16:9`/`9:16`, 10 credits (5 on Ultra) |

## Live Image Aspect Ratios (14 Options — Dec 15, 2026)
- **Landscape**: `8:1` (Wide Banner), `4:1` (Panoramic), `21:9` (Cinematic), `16:9` (Widescreen), `3:2` (Photo), `4:3` (TV), `5:4` (Print)
- **Portrait**: `1:8` (Skyscraper), `1:4` (Tall Banner), `9:16` (Stories), `2:3` (Poster), `3:4` (Portrait), `4:5` (Social)
- **Square**: `1:1` (Profile)

Call `deepx_model_status` or `flow_report_quota_and_fallback` to inspect active capabilities or compute the next fallback model programmatically.
