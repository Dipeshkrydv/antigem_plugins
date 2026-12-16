# -*- coding: utf-8 -*-
"""nano_banana.py: Verified Dual-Path Google Nano Banana 3 Engine (V4.0).

Supports BOTH verified Nano Banana 3 interfaces without inventing unsupported features:

  1. Path A (Default, $0 via Google Flow account): Built-in DeepX Google Flow Engine
     - Default model: `Nano Banana 3` (BELUGA_THINKING_MED), auto quota cascade:
       `Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana 2 Lite`.
     - Verified Flow UI parameters: `aspect_ratio` (14 live ratios), `image_resolution` (`1k` / `2k`),
       `thinking_level` (`Low` / `Medium` / `High`), up to 14 `references`, Character Studio (`@handle`),
       `2K`/`4K`/`8K` upscale, `flow_edit_image`, Agent Mode (`<=24` prompts/part) & Standard Mode.
     - Transparent cutouts via Flow: generated on solid pure magenta `#FF00FF` and extracted to
       anti-aliased RGBA via `core/key.py` (unmixing alpha + topological inner-hole detection +
       `bleed()` QC gate + Laplace sparkle removal).

  2. Path B (Optional Direct Gemini API `v1beta`, when `GEMINI_API_KEY` + `google-genai >= 3.8.0`):
     - Model: `gemini-nano-banana-3` (paid tier only; fallback `gemini-nano-banana-2.1`).
     - Verified Interactions API (`v1beta`, `timeout >= 300_000 ms`, `max_output_tokens` omitted):
       * Native alpha transparency (`response_format={"type": "image", "background": "transparent", "mime_type": "image/png"}`, alpha cleanup `< 16`)
       * Registered layer decomposition (3-6 full-canvas PNG layers, `background="auto"`, `mime_type="image/png"`, `thinking_level="high"`)
       * Hard mask-based object editing (`annotations=[{"type": "image_metadata", "reference_type": "base_image" | "mask"}]`)
       * Direct upscaling (`generation_config={"image_config": {"task": "upscale"}}`, 1-14 image-only inputs, `2K`/`4K`/`8K`; `8K` requires `>= 2K` input)
       * Editable layered SVG (`generation_config={"image_config": {"task": "svg_layering"}}`, single-turn, returns `image/svg+xml` + preview PNG)
       * Multi-turn refinement (`previous_interaction_id`, `store=True`)
       * Multi-reference conditioning (up to 14 reference images: up to 4 characters + 10 objects)
       * Exact HEX palette & typography prompt locking (`thinking_level` in `{"minimal", "medium", "high"}`; note `"low"` is invalid on Gemini API!)

Never hardcodes API keys or credentials. Always reads `GEMINI_API_KEY` from the environment.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image

FLOW_DEFAULT_MODEL = "Nano Banana 3"
FLOW_FALLBACK_CHAIN = ["Nano Banana 3", "Nano Banana 2.1", "Nano Banana 2 Lite"]
API_DEFAULT_MODEL = "gemini-nano-banana-3"
API_FALLBACK_MODEL = "gemini-nano-banana-2.1"

LIVE_ASPECT_RATIOS = (
    "8:1", "4:1", "21:9", "16:9", "3:2", "4:3", "5:4",
    "1:8", "1:4", "9:16", "2:3", "3:4", "4:5", "1:1",
)

# Verified Style Packs with locked HEX palettes & reusable Finance / Box-Stickman visual rules
STYLE_PACKS: Dict[str, Dict[str, Any]] = {
    "finance_box_stickman": {
        "name": "Finance Documentary + Box-Style Stickman",
        "palette_hex": {
            "slate_bg": "#0F172A",
            "cream_bg": "#F7F3EB",
            "ink": "#18181B",
            "emerald_gain": "#22C55E",
            "crimson_loss": "#EF4444",
            "bullion_gold": "#F5B700",
            "cobalt_trust": "#2563EB",
        },
        "character_dna": (
            "Minimalist box-style editorial stickman character: clean crisp matte white geometric "
            "rounded-circle head with thick 4px charcoal ink outline (#18181B), expressive bold eyebrows "
            "and sharp dot eyes, wearing a structured boxy slate-navy minimalist sweater (#1E293B) with "
            "a crisp white collar and subtle bullion-gold accent pin (#F5B700), clean geometric dark trousers, "
            "flat matte cel-shading with soft editorial rim light, consistent 1:4 head-to-body ratio."
        ),
        "style_lock": (
            "Premium modern finance documentary 2D editorial illustration (Bloomberg / Vox / Fern aesthetic). "
            "Clean flat-matte vector-ink finish, crisp 3-4px dark charcoal linework (#18181B), selective color "
            "accents locked strictly to emerald #22C55E, crimson #EF4444, bullion gold #F5B700, and slate #0F172A. "
            "Zero photorealism, zero 3D plastic CGI gloss, zero blurry watermarks, zero gibberish text."
        ),
    },
    "vox_editorial_collage": {
        "name": "Vox Editorial Paper Collage Documentary",
        "palette_hex": {
            "paper_bg": "#E4DDD0",
            "kraft_tape": "#CBB99B",
            "charcoal_ink": "#1E1C1A",
            "editorial_red": "#C93B32",
            "ochre_yellow": "#D9AF38",
            "archival_gray": "#5A5752",
        },
        "style_lock": (
            "Authentic Vox-style editorial magazine paper-cutout collage. Rich high-contrast monochrome B&W "
            "archival photography and lithograph print grain paired with selective saturated hero objects, "
            "hand-cut paper texture, tactile halftone micro-dots, warm cream studio light (#E4DDD0), "
            "crimson editorial accents (#C93B32). Zero glossy 3D CGI, zero neon gradients, zero random AI text."
        ),
    },
    "stickman_story": {
        "name": "Stickman Hybrid Documentary (ZIP Standard)",
        "palette_hex": {
            "card_in": "#FCF9EE",
            "card_out": "#C4DEF0",
            "ink": "#1C202C",
            "accent_orange": "#E6783C",
            "sky_blue": "#4B96C8",
            "warm_gold": "#E8B84B",
        },
        "character_dna": (
            "Simple round-head stick-figure character for a 2D cartoon history/science explainer: big perfectly "
            "round head with plain light-beige skin (or matte white in ink/painted look), two small black dot eyes, "
            "a simple curved line mouth, a thin neck, and thin stick-like arms and legs with small round hands, "
            "clean dark ink outlines, flat colours with soft shading."
        ),
        "style_lock": (
            "Hand-drawn 2D cartoon illustration for a history/science explainer channel: clean dark ink outlines, "
            "flat colours with soft shading, bright natural varied daylight palette (clear blue skies, fresh greens, "
            "clean whites, colourful objects — or chosen topic look: warm/ink/painted/night), full-bleed natural "
            "background filling the entire frame. Zero photorealism, zero 3D renders, zero text or labels."
        ),
    },
    "vox_white": {
        "name": "Vox 3D Paper Diorama — White Sunlit Mode",
        "mode": "white",
        "palette_hex": {
            "paper_floor": "#F4ECD8",
            "sky_teal": "#2B6E7D",
            "sky_gold": "#E8C57B",
            "charcoal_ink": "#1A1815",
            "editorial_crimson": "#C84038",
            "botanical_sage": "#4F7D5B",
            "kraft_sand": "#CBB99B",
        },
        "style_lock": (
            "Ultra-detailed Google Flow Nano Banana 3 photorealistic editorial photography and 3D paper-craft "
            "diorama matte-painting craft in sunlit white mode: warm archival paper floor (#F4ECD8), luminous "
            "teal-to-gold cinema sky (#2B6E7D to #E8C57B), tactile physical materials (weathered enamel, stone, "
            "brushed brass, cotton rag paper), crisp museum-grade cutouts with soft grounded contact occlusion on "
            "scenes and clean edges on isolated assets, selective crimson editorial accent (#C84038). "
            "Zero cheap cartoon clip-art, zero plastic CGI gloss, zero neon, zero gibberish AI text."
        ),
    },
    "vox_dark": {
        "name": "Vox 3D Cinema Diorama — Obsidian Dark Mode",
        "mode": "dark",
        "palette_hex": {
            "obsidian_bg": "#0E1117",
            "slate_mid": "#1B2230",
            "gold_rim": "#D4AF37",
            "ivory_ink": "#F4ECD8",
            "editorial_crimson": "#D64541",
            "teal_haze": "#1E4D5C",
        },
        "style_lock": (
            "Ultra-detailed Google Flow Nano Banana 3 photorealistic dark-mode documentary photography and 3D "
            "diorama matte painting: deep obsidian cinema backdrop (#0E1117), subtle midnight slate atmosphere "
            "(#1B2230), sculpted warm golden rim lighting (#D4AF37) defining crisp edges on tactile physical "
            "objects and architecture, subtle crimson accent (#D64541), fine 35mm optical grain. "
            "Zero cheap cartoon clip-art, zero neon cyberpunk clutter, zero plastic CGI, zero gibberish AI text."
        ),
    },
    "vox_mix": {
        "name": "Vox Dual-Contrast Cinema — White + Dark Mix",
        "mode": "mix",
        "palette_hex": {
            "paper_floor": "#F4ECD8",
            "obsidian_bg": "#0E1117",
            "sky_teal": "#2B6E7D",
            "gold_rim": "#D4AF37",
            "editorial_crimson": "#C84038",
            "charcoal_ink": "#1A1815",
        },
        "style_lock": (
            "Ultra-detailed Google Flow Nano Banana 3 dual-contrast documentary photography and 3D diorama matte "
            "painting balancing sunlit warm archival paper (#F4ECD8) daylight scenes with deep obsidian (#0E1117) "
            "dramatic turning-point scenes, unified by warm brushed gold rim highlights (#D4AF37), teal cinema "
            "atmosphere (#2B6E7D), and crimson editorial accents (#C84038). Real physical textures and crisp "
            "optical sharpness across every cutout and matte plate. Zero cartoon clip-art, zero gibberish AI text."
        ),
    },
    "finance_psychology": {
        "name": "2D Cartoon Finance Explainer & Narrative Story",
        "mode": "dark",
        "palette_hex": {
            "obsidian_bg": "#0B0F17",
            "slate_surface": "#0F172A",
            "archival_ivory": "#F7F3EB",
            "brushed_gold": "#F5B700",
            "emerald_gain": "#22C55E",
            "crimson_loss": "#EF4444",
            "muted_steel": "#64748B",
        },
        "character_dna": (
            "Composed 2D editorial cartoon guide: clean matte white rounded head or grounded human face with "
            "crisp 3px charcoal ink outlines (#18181B), thoughtful analytical eyebrows, structured boxy "
            "slate-navy sweater (#1E293B) with white collar and tiny gold lapel pin (#F5B700), zero goofy comedy."
        ),
        "style_lock": (
            "Modern 2D cel-shaded vector-ink cartoon editorial illustration (Bloomberg / Vox explainer clarity "
            "rendered in crisp 2D cartoon craft). Clean 3-4px charcoal ink outlines (#18181B), flat matte colors "
            "with soft 2-tone cel shading, palette locked to midnight slate #0F172A, warm cream #F7F3EB, "
            "emerald #22C55E, bullion gold #F5B700, and warning crimson #EF4444. ZERO photorealism, ZERO "
            "live-action stock photos, ZERO 3D plastic CGI, ZERO goofy slapstick comedy, ZERO gibberish text."
        ),
    },
    "finance_story": {
        "name": "High-Detail 2D Narrative Cartoon Storytelling (Zero-Hardcoding Craft Grammar)",
        "mode": "dark",
        "palette_hex": {
            "night_indigo": "#0F1E2E",
            "warm_amber": "#D97706",
            "office_slate": "#334155",
            "crowd_grey": "#64748B",
            "ink": "#18181B",
            "crimson_accent": "#DC2626",
            "cream_paper": "#F7F3EB",
        },
        "character_dna": (
            "Script-driven protagonist in feature-grade high-detail 2D cel-shaded webtoon-anime narrative cartoon "
            "style: exact age, gender, attire, accessories, and personality derived strictly from the user's script "
            "and character brief (NEVER hardcoded to one persona); crisp variable-weight 2-3px charcoal ink outlines "
            "(#18181B), nuanced expressive eyes, realistic clothing folds, rich multi-tone cel shading, zero goofy comedy."
        ),
        "style_lock": (
            "High-detail feature-grade full-bleed 2D cel-shaded narrative cartoon scene illustration (premium "
            "cinematic webtoon/anime editorial storytelling craft with layered 2D painted environmental depth "
            "and crisp 2D character inkwork): clean variable-weight 2-3px charcoal ink outlines (#18181B) on "
            "foreground subjects and props, rich multi-layer 2-tone cel shading with subtle rim lighting, richly "
            "detailed 2D painted environments adapted directly to the user's script location (surface textures, "
            "wood/brick grain, glass reflections, natural props, city or outdoor depth, atmospheric light beams — "
            "NEVER sparse flat empty walls), muted neutral-grey silhouettes (#64748B) for background crowds when "
            "crowd scenes occur, motivated day/night lighting, and cinematic 2D rack-focus depth when contrasting "
            "foreground vs background stakes. ZERO photorealism, ZERO 3D plastic CGI, ZERO goofy comedy, ZERO gibberish text."
        ),
    },
}

# 2D Cartoon Finance Concept & Cashflow Asset Library (Instant Props for Casual Explanations)
FINANCE_PSYCHOLOGY_ASSET_LIBRARY: Dict[str, str] = {
    "gold_bullion": (
        "2D cel-shaded cartoon stack of shiny gold bars (#F5B700) with crisp 3.5px charcoal ink outlines "
        "(#18181B) and clean flat-matte highlights, zero readable serial text, zero photorealism"
    ),
    "bank_marble": (
        "2D cel-shaded cartoon neoclassical bank building icon with crisp slate pillars, cream facade (#F7F3EB), "
        "and bullion gold roof emblem (#F5B700), clean 3.5px charcoal ink outline, zero photorealism"
    ),
    "brass_hourglass": (
        "2D cel-shaded cartoon brass-and-glass hourglass with bright golden sand (#F5B700) streaming downward, "
        "crisp 3.5px charcoal ink contours (#18181B), clean flat matte colors"
    ),
    "chess_king": (
        "2D cel-shaded cartoon dark slate chess king piece (#1E293B) with a bright gold crown ring (#F5B700), "
        "crisp 3.5px charcoal ink outline, bold readable silhouette"
    ),
    "investor_silhouette": (
        "Composed minimalist 2D cel-shaded cartoon thinker in a slate-navy sweater (#1E293B) with crisp white "
        "collar and tiny gold pin (#F5B700), hand thoughtfully on chin, calm focused expression, 3.5px ink contour"
    ),
    "ledger_vault": (
        "2D cel-shaded cartoon heavy circular steel bank vault door (#334155) with bullion gold combination wheel "
        "(#F5B700) and crisp 3.5px charcoal ink outlines (#18181B), flat matte cel shading"
    ),
    "marble_labyrinth": (
        "2D cel-shaded cartoon isometric cashflow maze in dark slate (#1E293B) and cream (#F7F3EB) with one "
        "glowing emerald escape path (#22C55E), clean 3.5px charcoal ink outline, zero photorealism"
    ),
    "silver_scales": (
        "2D cel-shaded cartoon precision balance scale (#F5B700) weighing emerald coin stack against crimson debt "
        "weight, crisp 3.5px charcoal ink outline (#18181B), clean flat matte finish"
    ),
    "currency_bundle": (
        "2D cel-shaded cartoon tied stack of emerald green banknotes (#22C55E) bound with a bullion gold band "
        "(#F5B700), isometric 3/4 view, crisp 3.5px charcoal ink outline, zero fake serial text"
    ),
    "vintage_map": (
        "2D cel-shaded cartoon rolled cream map parchment (#F7F3EB) with bold dashed route line and crimson "
        "location pin (#EF4444), clean 3.5px charcoal ink outline, zero readable gibberish words"
    ),
    "tiffin_dabba": (
        "2D cel-shaded cartoon 3-tier stainless-steel Indian tiffin box (dabba) with top wire handle, crisp "
        "3px charcoal ink outline (#18181B) and clean cool grey cel shading"
    ),
    "flowchart_gears": (
        "2D cel-shaded cartoon interlocking emerald (#22C55E) and gold (#F5B700) system gears with clean flow "
        "arrows explaining an algorithm step by step, crisp 3.5px charcoal ink outlines"
    ),
    "salary_envelope": (
        "2D cel-shaded cartoon cream paycheck envelope with crisp emerald banknotes (#22C55E) peeking out the top, "
        "clean 3.5px charcoal ink outline, zero gibberish text"
    ),
}

# Reusable Finance & Box-Stickman Asset Library Prompts (generate once -> reuse across scenes!)
FINANCE_ASSET_LIBRARY: Dict[str, str] = {
    "stickman_idle": "Standing relaxed facing three-quarter right, slight confident posture, arms resting naturally",
    "stickman_explain": "Facing three-quarter right, one hand raised gesturing cleanly toward a chart on the right, alert focused eyes",
    "stickman_shock": "Wide startled eyes, raised eyebrows, both hands up near cheeks in financial shock, slight lean back",
    "stickman_think": "One hand resting on chin, narrowed thoughtful eyes looking slightly upward, analytical expression",
    "stickman_walk": "Mid-stride energetic forward walk to the right, holding a minimalist dark leather briefcase",
    "stickman_celebrate": "Confident smile, one fist gently raised in quiet victory, crisp posture",
    "stickman_stressed": "Slumped shoulders, hand rubbing forehead, overwhelmed expression over debt/bills",
    "gold_coin": "Single minimalist editorial gold coin (#F5B700) with subtle embossed rim, flat matte vector-ink shading, crisp dark charcoal outline",
    "banknote_stack": "Neat tied stack of emerald-green editorial banknotes (#22C55E) with gold paper band (#F5B700), isometric 3/4 view, clean matte vector-ink finish",
    "credit_card": "Minimalist matte-black and gold corporate credit card angled slightly, crisp clean ink linework, zero readable fake numbers",
    "house_asset": "Minimalist modern editorial house icon with warm slate roof (#1E293B) and crisp cream walls, isometric architectural illustration",
    "office_tower": "High-contrast B&W archival financial district skyscraper cutout with subtle halftone grain and sharp edges",
    "calculator": "Retro-modern matte slate desktop calculator with emerald green button accent (#22C55E), clean top-down editorial illustration",
    "piggy_bank": "Minimalist ceramic matte-cream piggy bank with bullion gold coin slot (#F5B700), clean editorial ink outline",
    "vault_door": "Heavy circular brushed-steel bank vault door in high-contrast ink illustration, subtle gold dial accent",
    "tax_document": "Official crisp cream financial ledger sheet with minimalist bar-chart lines and crimson red stamp corner (#EF4444), zero gibberish text",
    "briefcase": "Structured dark charcoal executive briefcase (#1E293B) with brass clasp (#F5B700), clean 2D editorial illustration",
    "hourglass": "Minimalist glass and brass hourglass with fine golden sand pouring downward, symbolizing compounding time",
}


def capabilities() -> Dict[str, Any]:
    """Inspect runtime environment and return HONEST, verified Nano Banana 3 capabilities."""
    has_key = bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
    sdk_version = None
    sdk_ok = False
    try:
        import google.genai as _genai  # type: ignore
        sdk_version = getattr(_genai, "__version__", "unknown")
        # v1beta NB3 fields (background, image/png, 8K, svg_layering, upscale, hard mask) require >= 3.8.0
        parts = [int(x) for x in re.findall(r"\d+", str(sdk_version))[:3]]
        sdk_ok = tuple(parts) >= (3, 8, 0) if parts else False
    except Exception:
        sdk_version = None
        sdk_ok = False

    api_ready = has_key and sdk_ok
    return {
        "primary_free_path": "deepx_google_flow",
        "flow_model": FLOW_DEFAULT_MODEL,
        "flow_fallback_chain": FLOW_FALLBACK_CHAIN,
        "flow_features": [
            "native_1k_2k", "upscale_2k_4k_8k", "thinking_low_medium_high",
            "14_aspect_ratios", "up_to_14_references", "character_studio_handles",
            "agent_mode_24_per_part", "standard_mode_auto_fallback",
            "magenta_unmixing_alpha_key",
        ],
        "direct_api_ready": api_ready,
        "direct_api_model": API_DEFAULT_MODEL,
        "direct_api_sdk_version": sdk_version,
        "direct_api_has_key": has_key,
        "direct_api_v1beta_features": [
            "native_transparent_png", "layer_decomposition_3_to_6",
            "hard_mask_editing", "direct_upscale_2k_4k_8k",
            "editable_layered_svg", "multi_turn_refinement",
            "up_to_14_references", "exact_hex_typography_control",
        ] if api_ready else [],
        "recommended_cutout_mode": "native_transparent" if api_ready else "magenta_chroma_key",
    }


def _normalize_api_thinking(level: str) -> str:
    """Gemini API `gemini-nano-banana-3` accepts ONLY 'minimal', 'medium', 'high' ('low' fails 400)."""
    lv = str(level or "medium").strip().lower()
    if lv in ("minimal", "min"):
        return "minimal"
    if lv in ("high", "hi", "max"):
        return "high"
    # Map Flow's "Low" safely to "minimal" or "medium" on Gemini API
    if lv == "low":
        return "minimal"
    return "medium"


def _normalize_flow_thinking(level: str) -> str:
    """Google Flow UI Thinking level accepts 'Low', 'Medium', 'High'."""
    lv = str(level or "Medium").strip().lower()
    if lv in ("low", "minimal", "min"):
        return "Low"
    if lv in ("high", "hi", "max"):
        return "High"
    return "Medium"


def _encode_image_part(path: str, reference_type: Optional[str] = None) -> Dict[str, Any]:
    p = Path(path)
    ext = p.suffix.lower()
    mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }.get(ext, "image/png")
    data = base64.b64encode(p.read_bytes()).decode("utf-8")
    part: Dict[str, Any] = {"type": "image", "mime_type": mime, "data": data}
    if reference_type:
        part["annotations"] = [{"type": "image_metadata", "reference_type": reference_type}]
    return part


def _clean_transparent_alpha(png_bytes: bytes, threshold: int = 16) -> bytes:
    """Official NB3 best practice: threshold sparse near-zero alpha noise (< 16) to pure 0."""
    import io
    im = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    arr = np.asarray(im).copy()
    arr[arr[..., 3] < threshold, 3] = 0
    out = Image.fromarray(arr, "RGBA")
    bb = out.getbbox()
    if bb:
        pad = 6
        x0, y0, x1, y1 = bb
        out = out.crop((max(0, x0 - pad), max(0, y0 - pad), min(out.width, x1 + pad), min(out.height, y1 + pad)))
    buf = io.BytesIO()
    out.save(buf, format="PNG")
    return buf.getvalue()


class NanoBanana3Client:
    """Direct Gemini API `v1beta` client for `gemini-nano-banana-3` (`google-genai >= 3.8.0`).

    Gracefully reports unavailability when `GEMINI_API_KEY` or `google-genai >= 3.8.0` is absent
    so callers route seamlessly to the built-in DeepX Google Flow engine.
    """

    def __init__(self, api_key: Optional[str] = None, timeout_ms: int = 300_000):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.timeout_ms = max(300_000, int(timeout_ms))
        self._client = None

    def available(self) -> bool:
        return bool(capabilities()["direct_api_ready"] or (self.api_key and capabilities()["direct_api_sdk_version"]))

    def _get_client(self):
        if self._client is not None:
            return self._client
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY is not set. Use DeepX Google Flow (free) or set GEMINI_API_KEY.")
        from google import genai  # type: ignore
        self._client = genai.Client(
            api_key=self.api_key,
            http_options={"api_version": "v1beta", "timeout": self.timeout_ms},
        )
        return self._client

    def generate(
        self,
        prompt: str,
        out_path: str,
        aspect_ratio: str = "16:9",
        image_size: str = "2K",
        transparent: bool = False,
        thinking_level: str = "medium",
        references: Optional[Sequence[str]] = None,
        previous_interaction_id: Optional[str] = None,
        model: str = API_DEFAULT_MODEL,
    ) -> Dict[str, Any]:
        """Generate or refine an image via `gemini-nano-banana-3` (`v1beta`).

        Note: NEVER passes `max_output_tokens` (unsupported on Nano Banana models).
        """
        client = self._get_client()
        size_norm = str(image_size or "2K").upper()
        if size_norm not in ("1K", "2K", "4K", "8K"):
            size_norm = "2K"
        ar = aspect_ratio if aspect_ratio in LIVE_ASPECT_RATIOS else "16:9"

        inp: Any
        ref_files = [r for r in (references or []) if r and os.path.isfile(r)][:14]
        if ref_files:
            inp = [_encode_image_part(rf) for rf in ref_files] + [{"type": "text", "text": prompt}]
        else:
            inp = prompt

        resp_fmt: Dict[str, Any] = {
            "type": "image",
            "aspect_ratio": ar,
            "image_size": size_norm,
            "mime_type": "image/png",
        }
        if transparent:
            resp_fmt["background"] = "transparent"

        kwargs: Dict[str, Any] = {
            "model": model,
            "input": inp,
            "response_modalities": ["text", "image"],
            "generation_config": {"thinking_level": _normalize_api_thinking(thinking_level)},
            "response_format": resp_fmt,
        }
        if previous_interaction_id:
            kwargs["previous_interaction_id"] = previous_interaction_id

        res = client.interactions.create(**kwargs)
        if not getattr(res, "output_image", None) or not res.output_image.data:
            raise RuntimeError(f"Nano Banana 3 returned no image: {getattr(res, 'output_text', '')}")
        raw = base64.b64decode(res.output_image.data)
        if transparent:
            raw = _clean_transparent_alpha(raw, threshold=16)
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_bytes(raw)
        return {
            "ok": True,
            "path": str(out_path),
            "interaction_id": getattr(res, "id", None),
            "model": model,
            "transparent": transparent,
            "image_size": size_norm,
        }

    def edit_with_mask(
        self,
        base_image_path: str,
        mask_png_path: str,
        instruction: str,
        out_path: str,
        image_size: str = "2K",
        thinking_level: str = "medium",
    ) -> Dict[str, Any]:
        """Hard mask-based object editing (white > 127 edits; black stays untouched)."""
        client = self._get_client()
        inp = [
            _encode_image_part(base_image_path, reference_type="base_image"),
            _encode_image_part(mask_png_path, reference_type="mask"),
            {"type": "text", "text": instruction},
        ]
        res = client.interactions.create(
            model=API_DEFAULT_MODEL,
            input=inp,
            response_modalities=["image"],
            generation_config={"thinking_level": _normalize_api_thinking(thinking_level)},
            response_format={"type": "image", "mime_type": "image/png", "image_size": image_size.upper()},
        )
        raw = base64.b64decode(res.output_image.data)
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_bytes(raw)
        return {"ok": True, "path": str(out_path), "interaction_id": getattr(res, "id", None)}

    def decompose_layers(
        self,
        image_path: str,
        out_dir: str,
        aspect_ratio: str = "16:9",
        instruction: str = (
            "Decompose this scene into 4 registered full-canvas PNG layers without re-centering or cropping: "
            "Layer 0 opaque background environment, Layer 1 mid-ground scenery, Layer 2 main character/subject "
            "with transparent alpha, Layer 3 foreground props/accents with transparent alpha."
        ),
    ) -> Dict[str, Any]:
        """Registered layer decomposition (3-6 full-canvas PNGs, background='auto', thinking_level='high')."""
        client = self._get_client()
        res = client.interactions.create(
            model=API_DEFAULT_MODEL,
            input=[_encode_image_part(image_path), {"type": "text", "text": instruction}],
            response_modalities=["text", "image"],
            generation_config={"thinking_level": "high"},
            response_format={
                "type": "image",
                "background": "auto",
                "mime_type": "image/png",
                "aspect_ratio": aspect_ratio if aspect_ratio in LIVE_ASPECT_RATIOS else "16:9",
                "image_size": "2K",
            },
        )
        out_root = Path(out_dir)
        out_root.mkdir(parents=True, exist_ok=True)
        saved: List[str] = []
        idx = 0
        for step in getattr(res, "steps", None) or []:
            if getattr(step, "type", "") != "model_output":
                continue
            for item in getattr(step, "content", None) or []:
                if getattr(item, "type", "") == "image" and getattr(item, "data", None):
                    p = out_root / f"layer_{idx:02d}.png"
                    p.write_bytes(base64.b64decode(item.data))
                    saved.append(str(p))
                    idx += 1
        return {"ok": bool(saved), "layers": saved, "interaction_id": getattr(res, "id", None)}

    def generate_layered_svg(
        self,
        prompt: str,
        out_svg_path: str,
        aspect_ratio: str = "16:9",
        image_size: str = "2K",
        thinking_level: str = "high",
    ) -> Dict[str, Any]:
        """Editable layered SVG generation (single-turn, returns `image/svg+xml` + preview PNG)."""
        client = self._get_client()
        lvl = "high" if str(thinking_level).lower() == "high" else "medium"
        res = client.interactions.create(
            model=API_DEFAULT_MODEL,
            input=prompt,
            response_modalities=["text", "image"],
            generation_config={"image_config": {"task": "svg_layering"}, "thinking_level": lvl},
            response_format={
                "type": "image",
                "aspect_ratio": aspect_ratio if aspect_ratio in LIVE_ASPECT_RATIOS else "16:9",
                "image_size": image_size.upper(),
            },
        )
        svg_p = Path(out_svg_path)
        svg_p.parent.mkdir(parents=True, exist_ok=True)
        preview_p = svg_p.with_suffix(".png")
        got_svg = False
        got_png = False
        for step in getattr(res, "steps", None) or []:
            if getattr(step, "type", "") != "model_output":
                continue
            for item in getattr(step, "content", None) or []:
                if getattr(item, "type", "") == "image" and getattr(item, "data", None):
                    raw = base64.b64decode(item.data)
                    if "svg" in str(getattr(item, "mime_type", "")).lower():
                        svg_p.write_bytes(raw)
                        got_svg = True
                    else:
                        preview_p.write_bytes(raw)
                        got_png = True
        return {
            "ok": got_svg or got_png,
            "svg": str(svg_p) if got_svg else None,
            "preview_png": str(preview_p) if got_png else None,
        }

    def upscale(self, image_paths: Sequence[str], out_dir: str, target_size: str = "4K") -> Dict[str, Any]:
        """Direct upscaling of 1-14 images (`2K`/`4K`/`8K`; omits text prompt & aspect_ratio per spec)."""
        client = self._get_client()
        target = target_size.upper() if target_size.upper() in ("2K", "4K", "8K") else "4K"
        files = [p for p in image_paths if os.path.isfile(p)][:14]
        if not files:
            raise FileNotFoundError("No valid images supplied to upscale()")
        res = client.interactions.create(
            model=API_DEFAULT_MODEL,
            input=[_encode_image_part(p) for p in files],
            response_modalities=["image"],
            generation_config={"image_config": {"task": "upscale"}},
            response_format={"type": "image", "image_size": target, "mime_type": "image/png"},
        )
        out_root = Path(out_dir)
        out_root.mkdir(parents=True, exist_ok=True)
        saved: List[str] = []
        idx = 0
        for step in getattr(res, "steps", None) or []:
            if getattr(step, "type", "") != "model_output":
                continue
            for item in getattr(step, "content", None) or []:
                if getattr(item, "type", "") == "image" and getattr(item, "data", None):
                    stem = Path(files[min(idx, len(files) - 1)]).stem
                    p = out_root / f"{stem}_{target}.png"
                    p.write_bytes(base64.b64decode(item.data))
                    saved.append(str(p))
                    idx += 1
        return {"ok": bool(saved), "outputs": saved, "target_size": target}


def extract_palette_lock(image_paths: Sequence[str], palette_id: str = "STYLE_PALETTE_01") -> Dict[str, Any]:
    """Deterministic Pure-PIL palette extractor (inspired by DeepDoc v3.1.1 — zero ML dependencies).

    Stitches up to 8 reference images into a strip, quantizes to 12 MEDIANCUT swatches, and derives
    5 locked HEX tokens (`shadow_hex`, `midtone_hex`, `surface_hex`, `highlight_hex`, `accent_hex`)
    plus an injectable Nano Banana 3 prompt lock string.
    """
    valid = [p for p in image_paths if p and os.path.isfile(p)][:8]
    if not valid:
        return {
            "palette_id": palette_id,
            "swatches": STYLE_PACKS["finance_box_stickman"]["palette_hex"],
            "prompt_lock": (
                f"Unified Palette [{palette_id}]: deep slate #0F172A, warm cream #F7F3EB, "
                "charcoal ink #18181B, emerald accent #22C55E, bullion gold #F5B700."
            ),
        }
    tiles = [Image.open(p).convert("RGB").resize((120, 120), Image.LANCZOS) for p in valid]
    strip = Image.new("RGB", (120 * len(tiles), 120))
    for i, t in enumerate(tiles):
        strip.paste(t, (i * 120, 0))
    arr = np.asarray(strip, np.float32)
    avg_luma = float((arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114).mean())
    avg_warmth = float((arr[..., 0] - arr[..., 2]).mean())

    q = strip.quantize(colors=12, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:36]
    rgb_list = [(pal[i], pal[i + 1], pal[i + 2]) for i in range(0, len(pal), 3)]
    by_luma = sorted(rgb_list, key=lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2])
    by_sat = sorted(rgb_list, key=lambda c: max(c) - min(c), reverse=True)
    to_hex = lambda c: "#{:02X}{:02X}{:02X}".format(*c)
    swatches = {
        "shadow_hex": to_hex(by_luma[0]),
        "midtone_hex": to_hex(by_luma[len(by_luma) // 2]),
        "surface_hex": to_hex(by_luma[-2]),
        "highlight_hex": to_hex(by_luma[-1]),
        "accent_hex": to_hex(by_sat[0]),
    }
    temp = "warm editorial" if avg_warmth > 8 else ("cool slate" if avg_warmth < -8 else "neutral balanced")
    prompt_lock = (
        f"Unified Palette [{palette_id}] ({temp}): shadow {swatches['shadow_hex']}, "
        f"midtone {swatches['midtone_hex']}, surface {swatches['surface_hex']}, "
        f"highlight {swatches['highlight_hex']}, focal accent {swatches['accent_hex']}."
    )
    return {
        "palette_id": palette_id,
        "avg_luma": round(avg_luma, 1),
        "avg_warmth": round(avg_warmth, 1),
        "temperature": temp,
        "swatches": swatches,
        "prompt_lock": prompt_lock,
    }


def build_asset_library_spec(
    style: str = "finance",
    character_name: str = "alex_hero",
    assets: Optional[Sequence[str]] = None,
    use_transparent_api: Optional[bool] = None,
    mode: str = "white",
) -> List[Dict[str, Any]]:
    """Build generation specs for reusable style assets (mature finance psychology, 3-mode Vox, or stickman)."""
    st = str(style or "finance").strip().lower()
    m_key = str(mode or "white").strip().lower()
    if m_key not in ("white", "dark", "mix"):
        m_key = "white"

    if st in ("vox", "documentary", "box"):
        pack = STYLE_PACKS[f"vox_{m_key}"]
    elif st == "stickman":
        pack = STYLE_PACKS["stickman_story"]
    else:
        pack = STYLE_PACKS["finance_psychology"]

    api_trans = bool(capabilities()["direct_api_ready"]) if use_transparent_api is None else bool(use_transparent_api)
    bg_clause = (
        "Isolated single object centered on pure transparent background with zero drop shadow and crisp edges."
        if api_trans else
        "Isolated single object centered on a flat solid pure magenta chroma-key background (#FF00FF), "
        "zero floor shadow, zero magenta tint on the subject, crisp anti-aliased edge."
    )
    if assets:
        wanted = list(assets)
    elif st == "stickman":
        wanted = [
            "stickman_idle", "stickman_explain", "stickman_shock", "stickman_think",
            "gold_coin", "banknote_stack", "house_asset", "tax_document",
        ]
    else:
        wanted = [
            "gold_coin", "banknote_stack", "wallet_cutout", "credit_card",
            "calculator", "piggy_bank", "house_asset", "tax_document",
            "vault_door", "hourglass", "flowchart_gears", "salary_envelope",
        ]

    out: List[Dict[str, Any]] = []
    master_ref = None
    for name in wanted:
        desc = (
            FINANCE_PSYCHOLOGY_ASSET_LIBRARY.get(name)
            or FINANCE_ASSET_LIBRARY.get(name)
            or name.replace("_", " ")
        )
        is_char = name.startswith("stickman_")
        if is_char:
            out_name = name.replace("stickman_", f"{character_name}_")
            dna = pack.get("character_dna", STYLE_PACKS["stickman_story"]["character_dna"])
            anti_lineup = (
                "STRICT SINGLE POSE ONLY — one full-body character centered in frame, NEVER a multi-pose "
                "turnaround sheet or split panel."
            )
            prompt = f"Pose: {desc}. {dna} {pack['style_lock']} {anti_lineup} {bg_clause}"
            refs = [master_ref] if master_ref else []
            if master_ref is None:
                master_ref = out_name
        else:
            out_name = name
            prompt = f"{desc}. {pack['style_lock']} {bg_clause}"
            refs = []
        out.append({
            "name": out_name,
            "kind": "asset",
            "aspect": "1:1",
            "model": API_DEFAULT_MODEL if api_trans else FLOW_DEFAULT_MODEL,
            "thinking_level": "High" if (is_char and not refs) else "Medium",
            "image_resolution": "2k",
            "transparent": api_trans,
            "references": refs,
            "prompt": prompt,
        })
    return out


def build_diorama_layer_prompts(
    subject: str,
    stops: Optional[Sequence[Any]] = None,
    mode: str = "white",
    use_transparent_api: Optional[bool] = None,
) -> List[Dict[str, Any]]:
    """Build cleanly separated Google Flow Nano Banana 3 prompts for every 3D-camera Vox diorama layer.

    Returns ordered layer specs for:
      - `sky` (full-bleed 16:9 cinema matte-painted sky)
      - `mountains` (panoramic distant horizon/mountain parallax strip)
      - `landmark_1..N` (isolated photorealistic architectural/regional landmark per stop)
      - `signboard_1..N` (isolated tactile painted place signboard per stop)
      - `hero_vehicle` (main traveling subject/vehicle cutout in clean side-3/4 profile)
      - `wheel` (matching standalone rotating wheel cutout at identical patina & lighting)
      - `fg_tree` (foreground framing botanical tree/foliage silhouette for fast near-camera parallax)

    All layers carry exact HEX locks and unified camera-ready lighting harmony for `mode` in
    {"white", "dark", "mix"}.
    """
    m_key = str(mode or "white").strip().lower()
    if m_key not in ("white", "dark", "mix"):
        m_key = "white"
    pack = STYLE_PACKS[f"vox_{m_key}"]
    pal = pack["palette_hex"]
    subj_clean = re.sub(r"\s+", " ", str(subject or "historical trade journey")).strip()

    # Normalize stops flexibly (int, list of strings, or list of dicts)
    norm_stops: List[Dict[str, str]] = []
    if isinstance(stops, int):
        for i in range(max(1, stops)):
            norm_stops.append({"label": f"Stop {i + 1}", "landmark": f"historic landmark for {subj_clean} stop {i + 1}"})
    elif stops:
        for i, st in enumerate(stops):
            if isinstance(st, dict):
                lbl = str(st.get("label") or st.get("place") or st.get("name") or f"Stop {i + 1}").strip()
                lm = str(st.get("landmark") or st.get("visual") or lbl).strip()
                norm_stops.append({"label": lbl, "landmark": lm})
            else:
                lbl = str(st or f"Stop {i + 1}").strip()
                norm_stops.append({"label": lbl, "landmark": lbl})
    else:
        norm_stops = [
            {"label": "Origin", "landmark": f"origin gateway architecture of {subj_clean}"},
            {"label": "Destination", "landmark": f"destination skyline monument of {subj_clean}"},
        ]

    api_trans = bool(capabilities()["direct_api_ready"]) if use_transparent_api is None else bool(use_transparent_api)
    cutout_bg = (
        "isolated single subject centered with generous margin on pure transparent alpha background "
        "(RGBA transparency, zero backdrop, zero checkerboard), crisp clean edges, no drop shadow, no floor shadow"
        if api_trans else
        "isolated single subject centered with generous margin on a solid flat pure chroma-key magenta background "
        "hex #FF00FF filling every background pixel and inner opening, zero magenta or pink inside the subject, "
        "crisp hard edges, no cast shadow, no drop shadow, no floor"
    )
    strip_bg = (
        "wide horizontal panoramic strip spanning edge to edge with clean flat bottom edge, pure transparent alpha "
        "above the silhouette, no characters, no text"
        if api_trans else
        "wide horizontal panoramic strip spanning edge to edge with clean flat bottom edge, solid flat pure "
        "chroma-key magenta hex #FF00FF filling the entire upper sky area above the silhouette, zero magenta inside "
        "the landscape, crisp silhouette edge, no characters, no text"
    )

    if m_key == "white":
        sky_desc = (
            "Wide 16:9 cinema matte-painted daylight sky transitioning smoothly from serene atmospheric teal "
            f"({pal['sky_teal']}) at the zenith to luminous warm sunlit paper-gold ({pal['sky_gold']}) and soft "
            f"archival cream ({pal['paper_floor']}) along the horizon, delicate wispy editorial cumulus clouds, "
            "subtle cotton-rag matte paper grain, no mountains, no buildings, no ground, no text"
        )
        light_harmony = (
            f"consistent upper-left warm golden daylight (#E8C57B) with soft cool teal sky fill (#2B6E7D) and "
            f"warm archival paper bounce ({pal['paper_floor']}), crimson editorial detail accent ({pal['editorial_crimson']})"
        )
        horizon_tone = f"soft atmospheric misty teal-slate (#2B6E7D) and warm parchment sand ({pal['kraft_sand']})"
    elif m_key == "dark":
        sky_desc = (
            "Wide 16:9 obsidian cinema dark-mode matte-painted night-dusk sky transitioning from deep obsidian "
            f"({pal['obsidian_bg']}) at the zenith through midnight slate ({pal['slate_mid']}) to subtle muted teal "
            f"horizon haze ({pal['teal_haze']}) and a faint warm gold atmospheric band ({pal['gold_rim']}), "
            "fine 35mm optical grain, no mountains, no buildings, no ground, no text"
        )
        light_harmony = (
            f"consistent sculpted warm golden rim lighting ({pal['gold_rim']}) from upper-left against deep "
            f"obsidian shadow core ({pal['obsidian_bg']}) and cool teal ambient fill ({pal['teal_haze']}), "
            f"subtle crimson accent ({pal['editorial_crimson']})"
        )
        horizon_tone = f"deep obsidian-slate silhouette ({pal['slate_mid']}) with delicate golden rim ridge ({pal['gold_rim']})"
    else:
        sky_desc = (
            "Wide 16:9 dual-contrast cinema matte-painted horizon sky blending dramatic twilight obsidian-teal "
            f"({pal['obsidian_bg']} to {pal['sky_teal']}) aloft with a luminous sunlit archival cream-gold horizon "
            f"band ({pal['paper_floor']} and {pal['gold_rim']}), refined 35mm film grain, no ground, no buildings, no text"
        )
        light_harmony = (
            f"dual-contrast cinema key light: crisp warm ivory-gold highlights ({pal['paper_floor']}, {pal['gold_rim']}) "
            f"paired with deep obsidian shadow modeling ({pal['obsidian_bg']}) and crimson accent ({pal['editorial_crimson']})"
        )
        horizon_tone = f"layered charcoal-teal silhouette ({pal['sky_teal']}, {pal['obsidian_bg']}) kissed with warm gold rim ({pal['gold_rim']})"

    model_name = API_DEFAULT_MODEL if api_trans else FLOW_DEFAULT_MODEL
    layers: List[Dict[str, Any]] = []

    def _entry(
        name: str,
        layer_role: str,
        kind: str,
        aspect: str,
        prompt: str,
        thinking: str = "Medium",
    ) -> Dict[str, Any]:
        return {
            "name": name,
            "layer": layer_role,
            "kind": kind,
            "aspect": aspect,
            "model": model_name,
            "thinking_level": thinking,
            "image_resolution": "2k" if layer_role in ("sky", "hero_vehicle") else "1k",
            "transparent": api_trans and kind == "prop",
            "mode": m_key,
            "palette_hex": dict(pal),
            "prompt": prompt,
        }

    # 1. Sky backdrop
    layers.append(_entry(
        "diorama_sky",
        "sky",
        "bg",
        "16:9",
        f"{sky_desc}. {pack['style_lock']} Avoid: no text, no watermark, no buildings, no people, no borders.",
        thinking="High",
    ))

    # 2. Distant mountains / horizon parallax strip
    layers.append(_entry(
        "diorama_mountains",
        "mountains",
        "prop",
        "16:9",
        (
            f"Ultra-detailed photorealistic matte-painted distant mountain range and atmospheric terrain ridge "
            f"evoking {subj_clean}, rendered in {horizon_tone}, {light_harmony}. {strip_bg}. "
            f"{pack['style_lock']} Avoid: no text, no watermark, no foreground objects, no cartoon."
        ),
        thinking="Medium",
    ))

    # 3. Landmarks (landmark_1..N) and Signboards (signboard_1..N)
    for idx_s, stop in enumerate(norm_stops, 1):
        lbl = stop["label"]
        lm = stop["landmark"]
        layers.append(_entry(
            f"landmark_{idx_s}",
            f"landmark_{idx_s}",
            "prop",
            "4:3",
            (
                f"Ultra-detailed photorealistic architectural editorial cutout of {lm} (stop {idx_s} of {subj_clean}), "
                f"straight-on orthographic eye-level miniature diorama scale with realistic stone, brick, timber, and "
                f"metal patina, {light_harmony}. {cutout_bg}. {pack['style_lock']} "
                "Avoid: no text, no gibberish letters, no people, no ground slab, no cartoon."
            ),
            thinking="High" if idx_s == 1 else "Medium",
        ))
        layers.append(_entry(
            f"signboard_{idx_s}",
            f"signboard_{idx_s}",
            "prop",
            "3:2",
            (
                f"Ultra-detailed photorealistic weathered vintage enamel-and-timber roadside place signboard mounted on "
                f"a short dark steel post for stop {idx_s} ({lbl}), clean blank matte archival plaque surface ready "
                f"for editorial date/place overlay, subtle riveted border in {pal.get('editorial_crimson', '#C84038')} "
                f"and charcoal ink, {light_harmony}. {cutout_bg}. {pack['style_lock']} "
                "Avoid: no gibberish letters, no random AI words, no watermark, no cartoon."
            ),
            thinking="Medium",
        ))

    # 4. Hero traveling vehicle / diorama subject
    layers.append(_entry(
        "hero_vehicle",
        "hero_vehicle",
        "prop",
        "3:2",
        (
            f"Ultra-detailed photorealistic editorial hero vehicle cutout representing {subj_clean}, crisp side "
            f"profile facing right with slight three-quarter depth, authentic lacquered enamel paint, chrome and "
            f"weathered mechanical textures, clean unobstructed wheel arches for animated spinning wheels, "
            f"{light_harmony}. {cutout_bg}. {pack['style_lock']} "
            "Avoid: no motion blur, no road surface, no cast shadow, no text, no watermark, no cartoon."
        ),
        thinking="High",
    ))

    # 5. Matching standalone wheel
    layers.append(_entry(
        "wheel",
        "wheel",
        "prop",
        "1:1",
        (
            f"Ultra-detailed photorealistic standalone circular wheel cutout perfectly matching the hero vehicle of "
            f"{subj_clean}, dead-on orthographic side view centered in square frame, realistic treaded rubber tire "
            f"and weathered steel/brass rim hubcap, symmetrical for smooth 360-degree rotation, {light_harmony}. "
            f"{cutout_bg}. {pack['style_lock']} "
            "Avoid: no perspective tilt, no car body, no ground shadow, no motion blur, no text."
        ),
        thinking="Medium",
    ))

    # 6. Foreground framing tree / foliage
    layers.append(_entry(
        "fg_tree",
        "fg_tree",
        "prop",
        "3:4",
        (
            f"Ultra-detailed photorealistic botanical tree and leafy branch silhouette suited to the regional world "
            f"of {subj_clean}, upright natural trunk and rich organic foliage canopy for fast foreground camera "
            f"parallax framing, {light_harmony}. {cutout_bg}. {pack['style_lock']} "
            "Avoid: no ground soil, no pot, no cast shadow, no cartoon, no text."
        ),
        thinking="Medium",
    ))

    return layers


if __name__ == "__main__":
    print(json.dumps(capabilities(), indent=2))
