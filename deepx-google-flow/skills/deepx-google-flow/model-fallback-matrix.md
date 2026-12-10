# Google Flow Active Model & Quota Fallback Matrix (Dec 2026)

| Category | Model | Status (Dec 9, 2026) | Auto Fallback / Routing | Notes |
| --- | --- | --- | --- | --- |
| **Image (Default)** | `Nano Banana 3` | **Active (Default)** | On quota -> `Nano Banana 2.1` | Key `BELUGA_THINKING_MED`; 1K/2K + 4K/8K upscale, 14 refs, SVG/PNG, layer Edit/Extract |
| **Image (Fallback #1)** | `Nano Banana 2.1` | **Active** | On quota -> `Nano Banana Pro` | Key `BELUGA`; up to 1,000/day shared pool on Plus/Pro/Ultra |
| **Image (Fallback #2)** | `Nano Banana Pro` | **Active** | On quota -> `Nano Banana 2 Lite` | Key `GEM_PIX_2`; pro-tier fallback before Lite |
| **Image (Fallback #3)** | `Nano Banana 2 Lite` | **Active (Free Tier)** | Final image fallback | Key `HARBOR_SEAL`; fastest low-cost tier |
| **Video (Default)** | `Omni Flash 1.2` | **Active (Default)** | — | 3–15s clips, 360p/720p/1080p, `@Voice`, Omni Extend |
| **Video (Budget)** | `Veo 3.1 - Lite` | **Active** | — | 4/6/8s clips at 720p/1080p, 10 credits (5 on Ultra) |

Call `deepx_model_status` or `flow_report_quota_and_fallback` to inspect active capabilities or compute the next fallback model programmatically.
