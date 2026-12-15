# Google Flow Dec 5–9, 2026 UI & Model Changes

1. **Image Generation Default (`Nano Banana 3` — Dec 8, 2026)**:
   - Default flagship model across Flow Agent Mode and Standard Mode.
   - Resolutions & Capabilities: native **1K** / **2K** generation + optional 4K / 8K upscale, up to 14 reference images, curated styles (`Add -> Style` / `@Style`), editable SVG outputs with live text, and hover object/layer actions (`Edit`, `Extract` / `Remove background` transparent `.png`, `Color`, `Remove`, `Apply # changes`).
   - Quotas: **Free** 20/day (1K), **Plus / Pro** 150/day (1K) & 75/day (2K), **Ultra** 600/day (1K) & 300/day (2K). (`Extract` / `Remove background` always uses Nano Banana 3 quota.)
   - **Automatic Quota Fallback**: When quota limits hit (`QUOTA_ERR_RE` or DOM snackbar/alert notice), DeepX cascades `Nano Banana 3` -> `Nano Banana 2.1` -> `Nano Banana 2 Lite`.

2. **Active Video Models (Post-Dec 5, 2026)**:
   - **Omni Flash 1.2** (default): 3–15s (10s free), 360p (1 credit/s) / 720p (3 credits/s) / 1080p, `@Voice`, Ingredients, Frames, and **Omni Extend**.
   - **Veo 3.1 - Lite**: 4s / 6s / 8s at 720p / 1080p (10 credits, 5 on Ultra).
   - Retired models (`Omni Flash 1.1`, `Veo 3.1 Fast`, `Veo 3.1 Quality`, `Veo Extend`) and legacy `Imagen 3` are removed from active UI/schemas and silently normalized if passed programmatically.

3. **Standard Mode Upload, Full-Screen Agent & Overlay Portals**:
   - Dec 8 DOM places `Add (+)` choices (`Upload media`, `Images`, `From device`, `Library`, `Characters`, `Style`) inside Angular Material overlay portals (`[role="menu"]`, `[role="listbox"]`, `[role="dialog"]`, `.cdk-overlay-container`).
   - DeepX strips `<mat-icon>` / `[aria-hidden="true"]` / `svg` before matching button labels (`Upload media`, `Images`, `From device`, `Browse`), captures dynamic `<input type="file">` via `MutationObserver` + temporary `HTMLInputElement.prototype.click` hook, and falls back to `DragEvent('drop')`.
   - Tile hover edit bars (`flow-image-tile`, `[class*="image-edit"]`) are excluded from composer control searches, and full-screen centered Flow Agent layouts + side panels toggle cleanly.

4. **Viewport Profiles & Generate Submit Resilience**:
   - Supports `desktop`, `mobile` (`<=640px`), and `desktop-in-phone` (wide viewport with coarse pointer / touch).
   - Scrolls targets with `{ block: 'center' }` instead of `'nearest'` so virtual keyboards and sticky bars never occlude the prompt box or Generate button.
   - Diagnostic tools: `flow_get_ui_diagnostics`, `flow_highlight_controls`, `deepx_model_status`, `flow_report_quota_and_fallback`.
