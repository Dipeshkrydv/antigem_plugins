# -*- coding: utf-8 -*-
"""prompt_engine.py: Creative Nano Banana 3 Prompt Director (V4.0).

Turns a structured SHOTS.json into clean, production-grade prompts for DeepX Google Flow
(Nano Banana 3 default, $0) or direct Gemini API v1beta (`--transparent` native RGBA PNGs).

Supports ALL 6 official styles (`finance`, `vox`, `stickman`, `noir`, `doodle`, `arcade`),
Anti-Lineup Character Reference Locking (`FIX`), 5 Stickman topic looks (`bright`, `warm`, `ink`,
`painted`, `night`), `state_swap` 2-frame reaction pairs, `"no people"` inanimate object guards,
prompt sanitization (Devanagari/gibberish removal, banned AI hype stripping, camera-conflict
resolution, smart 2000-char cap preserving HEX & Style locks), and clean TSV serialization with
zero `#name` twin-deduplication poisoning.

Output: ELEMENTS.tsv (id, name, prompt, kind, aspect_ratio, parts, ref, thinking_level, resolution, transparent),
        PROMPTS.md (human-readable review sheet), and BEATS.json (when shots carry `line`).

usage:  python core/prompt_engine.py SHOTS.json            # validate + write
        python core/prompt_engine.py SHOTS.json --check    # validate only
        python core/prompt_engine.py SHOTS.json --transparent
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import styles  # noqa: E402

# ---------------------------------------------------------------------------
# Background & Reference Locks (Flow Magenta vs Direct Gemini API Transparent)
# ---------------------------------------------------------------------------
MAGENTA = (
    "isolated single object centred with generous empty margin on all sides, on a solid flat pure "
    "chroma-key magenta background, uniform pure magenta hex #FF00FF filling the whole background and every gap or "
    "opening, the object itself contains no magenta or pink, crisp hard edges, no drop shadow, "
    "no cast shadow, no reflection, no glow, no blur"
)
TRANSPARENT_BG = (
    "isolated single object centred with generous empty margin on all sides, on a pure clean transparent "
    "alpha background (RGBA transparency, zero backdrop, zero checkerboard), crisp clean anti-aliased edges, "
    "no drop shadow, no cast shadow, no floor shadow, no reflection, no glow"
)

SHEET_BG = (
    "on a solid flat pure chroma-key magenta background, uniform pure magenta hex #FF00FF filling the whole "
    "background and every gap between and inside the objects, the objects contain no magenta or pink, "
    "crisp hard edges, no drop shadows, no cast shadows, no reflections, no glow"
)
SHEET_TRANSPARENT_BG = (
    "on a pure clean transparent alpha background (RGBA transparency, zero backdrop, zero checkerboard) "
    "filling the whole background and every gap between and inside the objects, crisp clean anti-aliased edges, "
    "no drop shadows, no cast shadows, no reflections, no glow"
)
GRIDS = {2: (1, 2, "16:9"), 3: (1, 3, "16:9"), 4: (2, 2, "1:1"), 5: (2, 3, "16:9"), 6: (2, 3, "16:9")}

CHAR_BG = (
    "full body from the top of the head to the shoes, the whole character inside the frame with generous empty "
    "margin, feet near the bottom edge, on a solid flat pure chroma-key magenta background, uniform pure magenta "
    "hex #FF00FF filling the whole background and every gap between arms, legs and body, the character contains no "
    "magenta (blush and lips in warm peach and coral tones), crisp clean outline, no ground, no floor, no cast "
    "shadow, no drop shadow, no props unless described, no text"
)
CHAR_TRANSPARENT_BG = (
    "full body from the top of the head to the shoes, the whole character inside the frame with generous empty "
    "margin, feet near the bottom edge, on a pure clean transparent alpha background (RGBA transparency, zero "
    "backdrop, zero checkerboard), crisp clean outline, no ground, no floor, no cast shadow, no drop shadow, "
    "no props unless described, no text"
)

CHAR_MEDIUM = (
    "cute, appealing 2D cartoon character illustration in a modern illustrated storytelling style: clean "
    "confident dark outlines of even weight, big expressive eyes, rounded friendly shapes, recognisable "
    "silhouette, flat colours with one soft cel-shade tone, appealing harmonious palette, polished "
    "animation-ready character design"
)

# Anti-Lineup Character Reference Lock (FIX) — injected whenever `ref` points to a character/hero master image
FIX = (
    "STRICT SINGLE POSE ONLY — match the exact face, proportions, outfit, and line weight of the reference image; "
    "draw this subject only once inside the scene; ignore the reference backdrop and NEVER copy a turnaround "
    "lineup or split panel."
)
ANTI_LINEUP_FIX = FIX

POSES = {
    "idle": "standing relaxed in a three-quarter view facing to the RIGHT, arms loose at the sides, weight on both feet, "
            "friendly closed-mouth smile, looking at the viewer",
    "talk": "EXACTLY the idle pose and angle, but the mouth OPEN mid-word as if talking, eyebrows slightly raised",
    "blink": "EXACTLY the idle pose and angle, eyes CLOSED in a natural blink, mouth closed",
    "walk1": "walking to the RIGHT, side three-quarter view, contact pose: left leg forward heel down, right leg back, "
             "right arm swinging forward, left arm back",
    "walk2": "walking to the RIGHT, passing pose: legs together under the body, body at its highest point, arms close to the sides",
    "walk3": "walking to the RIGHT, contact pose: right leg forward heel down, left leg back, left arm swinging forward, right arm back",
    "walk4": "walking to the RIGHT, passing pose with the other leg: legs together under the body, arms close to the sides",
    "run1": "running to the RIGHT, big stride, body leaning forward, left leg forward, right arm pumping forward, both feet off the ground",
    "run2": "running to the RIGHT, big stride, body leaning forward, right leg forward, left arm pumping forward",
    "point": "pointing to the RIGHT with the right arm fully extended at something off-frame, head turned to look where they point, mouth slightly open",
    "wow": "amazed: both hands on the cheeks, eyes wide, eyebrows high, mouth open in an O",
    "think": "thinking: one hand on the chin, eyes looking up, slight frown, the other arm across the waist",
    "happy": "delighted: both fists raised in joy at shoulder height, big open smile, eyes squeezed happily",
    "wave": "waving hello with the right hand raised beside the head, big smile",
    "sad": "sad: shoulders dropped, head slightly down, eyebrows tilted up in the middle, small frown",
    "look": "looking back over the left shoulder, body still facing right, curious expression",
    "hold": "holding a small object with both hands in front of the chest, looking at the viewer",
    "shrug": "shrugging: palms up at the sides, shoulders raised, eyebrows raised, half smile",
}
DEFAULT_POSES = ["idle", "talk", "blink", "walk1", "walk2", "walk3", "walk4", "point", "wow", "think", "happy"]

LAYER_ROLE = {
    "sky": "the sky only: gentle gradient and a few soft clouds, no ground, no mountains, no buildings",
    "far": "the most distant background layer only: a wide panoramic skyline / mountain range, low detail, hazy atmospheric colour",
    "mid": "a middle-distance background layer only: hills, trees, houses or streets at medium detail",
    "near": "a near background layer only: bushes, walls, fences, stalls close to the path, higher detail",
    "ground": "the walking surface only: a long flat path / road / grass strip seen from the side, flat top edge",
    "fg": "foreground framing elements only: tall grass, flowers, leaves or posts very close to the camera, partly cut by the bottom edge",
}
STRIP = (
    "a wide horizontal panoramic strip spanning the full image width edge to edge, seamless and continuous so the "
    "left and right ends can repeat, flat bottom edge, on a solid flat pure chroma-key magenta background hex #FF00FF "
    "above it and in every gap, no magenta in the art, no characters, no people, no text"
)
STRIP_TRANSPARENT = (
    "a wide horizontal panoramic strip spanning the full image width edge to edge, seamless and continuous so the "
    "left and right ends can repeat, flat bottom edge, on a pure clean transparent alpha background above it "
    "and in every gap, no characters, no people, no text"
)

# ---------------------------------------------------------------------------
# 7 Official Style Creative Intelligence (Finance, Vox, Stickman, Sticker, Noir, Doodle, Arcade)
# ---------------------------------------------------------------------------
FINANCE_ALIASES = {
    "finance", "finance_editorial", "finance_doc", "finance_stickman",
    "money", "wealth", "investing", "fintech", "economics", "pov_finance",
}

FINANCE_CHARACTER_DNA = (
    "Composed minimalist 2D editorial cartoon guide: clean matte white geometric rounded-circle head "
    "with thick 3.5px charcoal ink outline (#18181B), thoughtful analytical eyebrows and dot eyes (zero goofy comedy), "
    "wearing a structured boxy slate-navy minimalist sweater (#1E293B) with a crisp cream collar (#F7F3EB) and tiny "
    "bullion-gold lapel pin (#F5B700), clean geometric dark trousers, flat matte cel-shading"
)

# Universal high-detail 2D narrative craft guidelines (ZERO hardcoded character identity/ethnicity/gender/props;
# protagonist appearance, wardrobe, and setting ALWAYS come dynamically from the user's script & world.characters!)
FINANCE_STORY_CRAFT_DNA = (
    "Consistent character design matching the script's exact protagonist, wardrobe, age, and setting across shots, "
    "nuanced expressive facial acting, natural clothing folds, zero goofy slapstick comedy"
)

FINANCE_STORY_HIGH_DETAIL_DIRECTIVE = (
    "HIGH-DETAIL 2D ENVIRONMENT: richly layered feature-film 2D painted backgrounds tailored to the script's location "
    "(fine surface textures, wood/brick grain, glass reflections, sky/city depth, atmospheric light beams, everyday props — "
    "NEVER sparse flat empty walls; simplify crowds to muted neutral-grey silhouettes only when crowd scenes occur)"
)

# Backwards-compatible aliases (non-hardcoded craft directives)
FINANCE_STORY_CHARACTER_DNA = FINANCE_STORY_CRAFT_DNA
FINANCE_STORY_BOSS_DNA = (
    "Grounded authority figure in matching high-detail 2D cel-shaded narrative cartoon style, appearance and setting "
    "derived strictly from the user's script and world specification"
)

# Built-in 2D Cartoon Finance Explainer & Narrative Story flagship fallback
FINANCE_STYLE: Dict[str, Any] = {
    "canonical": "finance",
    "look": {
        "bg": (11, 15, 23), "ink": (245, 247, 250), "muted": (148, 163, 184),
        "accent": (34, 197, 94), "accent2": (245, 183, 0), "accent3": (239, 68, 68),
        "panel": (19, 26, 38, 240), "paper": False,
        "caption": "box", "asset_frame": "clean", "photo_frame": "card",
        "title_font": "headline", "camera": "push_in", "transition": "slide",
    },
    "prompt": {
        "lock": (
            "Modern 2D cel-shaded vector-ink cartoon editorial illustration (Google Flow Nano Banana 3): "
            "clean 2.5-4px dark charcoal ink outlines #18181B, crisp matte flat colors with subtle 2-tone cel "
            "shading, palette locked to midnight slate #0F172A, obsidian #0B0F17, warm editorial cream #F7F3EB, "
            "emerald #22C55E, bullion gold #F5B700, warning crimson #EF4444, and muted grey crowd silhouettes #64748B; "
            "ZERO photorealism, ZERO live-action photos, ZERO 3D plastic CGI, ZERO goofy slapstick comedy"
        ),
        "clarity": (
            "For concept/algorithm explainers: ONE unmistakable 2D cartoon prop or diagram with clean silhouette "
            "and generous uncluttered negative space. For deep story scenes: full-bleed 2D narrative cartoon framing "
            "with clear emotional acting, greyed-out background crowds, and atmospheric lighting"
        ),
        "medium": (
            "2D cel-shaded editorial cartoon illustration and webtoon-grade narrative background art with crisp "
            "charcoal ink contours (#18181B) and clean matte colors"
        ),
        "lighting": (
            "clean 2D cel-shaded lighting for concept explainers; motivated day/night emotional narrative lighting "
            "(cool midnight blue vs warm doorway amber, or clear office daylight) for deep story scenes"
        ),
        "palette": "midnight slate #0F172A, obsidian #0B0F17, editorial cream #F7F3EB, gold #F5B700, emerald #22C55E, crimson #EF4444",
        "camera": {"shot": "clean editorial explainer or narrative story framing", "lens": "2D illustration perspective", "angle": "eye level or OTS story framing", "movement": "slow push-in or rack focus"},
        "mood": "clear, grounded, relatable, emotionally resonant, zero goofy comedy",
        "quality": "razor-sharp 2D vector-ink linework, clean matte color fills, smooth cel-shade separation, zero photoreal textures",
        "negative": (
            "no photorealism, no live-action photograph, no real-world stock photo, no 3D plastic CGI, "
            "no goofy slapstick comedy, no rubber-hose exaggeration, no neon cyberpunk glow, no text, "
            "no letters, no random fake numbers, no UI chrome, no watermark, no logo, no borders, no split panels"
        ),
        "asset_medium": (
            "isolated single 2D cel-shaded cartoon finance prop illustration (coin, banknote stack, wallet, "
            "credit card, calculator, piggy bank, house, vault door, tax ledger, briefcase, hourglass, tiffin box) "
            "with crisp 3.5px charcoal ink outline (#18181B) and flat matte 2-tone cel shading, zero photorealism"
        ),
    },
}

# 3-Mode Vox Diorama & Editorial Cinema Lighting / Grading Cues (white | dark | mix)
VOX_MODE_CUES: Dict[str, Dict[str, str]] = {
    "white": {
        "lighting": (
            "sunlit warm museum editorial daylight from upper-left with luminous teal-gold sky fill "
            "(#2B6E7D to #E8C57B) and soft warm archival paper bounce (#F4ECD8), grounded natural contact occlusion"
        ),
        "palette": (
            "warm sunlit archival paper #F4ECD8, atmospheric teal-gold cinema sky (#2B6E7D, #E8C57B), "
            "charcoal ink #1A1815, selective editorial crimson #C84038, botanical sage #4F7D5B"
        ),
        "lock": (
            "ultra-detailed Google Flow Nano Banana 3 photorealistic editorial photography and 3D paper-craft "
            "diorama matte painting in sunlit white mode: warm archival paper floor #F4ECD8, teal-gold cinema sky "
            "(#2B6E7D, #E8C57B), authentic physical textures (enamel, masonry, brass, cotton rag), crisp museum-grade "
            "cutouts with grounded soft contact shadows on scenes, selective crimson #C84038 accent; zero cheap cartoon"
        ),
    },
    "dark": {
        "lighting": (
            "sculpted obsidian cinema dark-mode studio lighting with warm golden rim light (#D4AF37), "
            "subtle midnight teal atmospheric haze (#1E4D5C), and crisp specular edge separation"
        ),
        "palette": (
            "deep obsidian #0E1117, midnight slate #1B2230, warm brushed gold rim #D4AF37, "
            "ivory highlight #F4ECD8, editorial crimson #D64541, muted teal haze #1E4D5C"
        ),
        "lock": (
            "ultra-detailed Google Flow Nano Banana 3 photorealistic dark-mode documentary photography and 3D "
            "diorama matte painting: obsidian cinema ground #0E1117, midnight slate atmosphere #1B2230, golden "
            "rim lighting #D4AF37, realistic tactile materials and crisp silhouette edges, fine 35mm optical grain; "
            "zero cheap cartoon, zero neon cyberpunk clutter"
        ),
    },
    "mix": {
        "lighting": (
            "dual-contrast documentary cinema lighting pairing warm sunlit archival highlights (#F4ECD8) with "
            "deep obsidian shadow modeling (#0E1117) and sculpted brushed-gold rim accents (#D4AF37)"
        ),
        "palette": (
            "dual-contrast sunlit paper #F4ECD8 and obsidian #0E1117, atmospheric teal #2B6E7D, "
            "brushed gold rim #D4AF37, editorial crimson #C84038, charcoal ink #1A1815"
        ),
        "lock": (
            "ultra-detailed Google Flow Nano Banana 3 dual-contrast documentary photography and 3D diorama matte "
            "painting balancing sunlit archival ivory (#F4ECD8) and obsidian cinema shadow (#0E1117), unified by "
            "warm gold rim lighting (#D4AF37) and realistic physical material craft; zero cheap cartoon"
        ),
    },
}

# 5 Authentic ZIP Stickman Topic Looks (`skills/stickman-hybrid/looks/*.md`)
STICKMAN_LOOKS: Dict[str, str] = {
    "bright": (
        "hand-drawn 2D cartoon illustration for a history explainer channel, clean dark ink outlines, "
        "flat colours with soft shading, a bright natural and varied colour palette like a modern flat cartoon: "
        "clear blue skies, fresh greens, clean whites, light pastel walls, colourful objects, balanced neutral "
        "daylight. Not sepia, not brown, not golden or orange colour cast. Full-bleed background that fills the "
        "whole frame, simple and readable. People are simple round-head stick-figure characters with dot eyes and "
        "thin limbs. Crisp clean linework, clear readable composition, sharp high-quality detail, no blur, no muddy colours"
    ),
    "warm": (
        "warm hand-drawn 2D cartoon illustration for a history explainer channel, thick clean dark-brown ink "
        "outlines, flat warm colours with soft painterly shading and subtle paper grain, golden ochre and amber "
        "dominant palette, a full-bleed colourful background that fills the entire frame (never a white or blank "
        "background), cinematic warm light, simple and readable. People are simple round-head stick-figure "
        "characters with dot eyes and thin limbs"
    ),
    "ink": (
        "hand-drawn 2D stick figure explainer illustration, clean black ink outlines of even weight like a "
        "felt-tip pen, flat colour fills limited to a few clear accents (sky blue, grass green, skin beige, one "
        "red), simple readable full-bleed backgrounds drawn in the same ink style (rooms, landscapes, streets), "
        "off-white paper tone, generous empty space. People are classic stickmen: a perfectly round white head "
        "outlined in black, two small black dot eyes, a simple line mouth, thin black stick limbs"
    ),
    "painted": (
        "2D illustrated graphic-novel style, detailed hand-painted backgrounds with realistic perspective and "
        "muted natural colours (stone greys, cool blues, rust, faded greens), soft cinematic light, a full-bleed "
        "scene that fills the whole frame. Characters are simple stick figures drawn in clean ink: a round white "
        "head with two small black dot eyes and a simple mouth, thin black stick limbs, with real clothing items "
        "and accessories drawn over the stick body"
    ),
    "night": (
        "hand-drawn 2D cartoon illustration for a mystery explainer channel, clean dark outlines, flat colours "
        "with soft shading, a moody night palette of deep blues and teals lit by warm firelight, lantern light "
        "or moonlight (keep characters' faces clearly lit by a nearby light source), a full-bleed background "
        "that fills the whole frame, readable contrast. People are simple round-head stick-figure characters "
        "with dot eyes and thin limbs"
    ),
}

# Creative Prompt Overrides / Enrichments for Official Styles
STYLE_TEMPLATES: Dict[str, Dict[str, str]] = {
    "finance": {
        "scene_medium": (
            "clean 2D cel-shaded vector-ink editorial cartoon explainer backdrop (midnight slate #0F172A or warm "
            "editorial cream #F7F3EB), crisp geometric depth and matte flat colors, zero photorealism"
        ),
        "story_scene_medium": (
            "high-detail feature-grade full-bleed 2D cel-shaded anime/webtoon narrative cartoon illustration "
            "with richly layered 2D painted environments, crisp 2-3px charcoal ink outlines (#18181B), rich "
            "multi-tone cel shading, and fine prop/architectural micro-detail, zero photorealism, zero goofy comedy"
        ),
        "asset_medium": (
            "isolated 2D cel-shaded cartoon editorial cutout prop with crisp 3.5px charcoal ink outline (#18181B) "
            "and clean flat-matte 2-tone shading, locked to #0F172A, #F7F3EB, #22C55E, #EF4444, #F5B700, "
            "zero photorealism, zero 3D plastic CGI"
        ),
        "lock": FINANCE_STYLE["prompt"]["lock"],
        "negative": FINANCE_STYLE["prompt"]["negative"],
    },
    "vox": {
        "scene_medium": (
            "ultra-detailed Google Flow Nano Banana 3 photorealistic editorial documentary photography and 3D "
            "diorama matte painting, authentic tactile materials, crisp optical sharpness, subtle organic 35mm film grain"
        ),
        "scene_lock": VOX_MODE_CUES["white"]["lock"],
        "asset_medium": (
            "ultra-detailed photorealistic museum-grade natural-color isolated editorial cutout photograph with "
            "authentic physical surface texture (stone, weathered enamel, brass, timber, archival paper), crisp optical "
            "silhouette ready for 3D diorama parallax and layered documentary framing"
        ),
        "asset_bw_medium": (
            "high-contrast silver-gelatin black-and-white archival cutout photograph, crisp optical detail, "
            "fine organic 35mm grain, NO chunky halftone polka dots"
        ),
        "blueprint_medium": (
            "authentic vintage technical patent line-art blueprint diagram on clean archival paper, crisp fine "
            "drafting ink lines, precise geometric orthographic projection, zero gibberish letters or labels"
        ),
        "sheet_medium": (
            "modular editorial assembly sheet of ultra-detailed photorealistic isolated documentary cutouts with "
            "matching studio lighting, consistent scale logic, crisp silhouettes ready for 3D diorama assembly"
        ),
        "negative": (
            "no cheap cartoon, no flat clip-art, no chunky halftone polka dots, no 3D plastic toy CGI, "
            "no neon glow, no text, no letters, no numbers, no watermark, no logo, no UI, no borders, no frames"
        ),
    },
    "box": {
        "scene_medium": (
            "ultra-detailed Google Flow Nano Banana 3 photorealistic editorial documentary photography and 3D "
            "diorama matte painting, tactile archival craft, crisp optical sharpness, fine organic film grain"
        ),
        "scene_lock": VOX_MODE_CUES["white"]["lock"],
        "asset_medium": (
            "ultra-detailed photorealistic editorial cutout photograph with authentic tactile materials and crisp "
            "clean silhouette, studio-lit for layered documentary composition, zero cartoon clip-art"
        ),
        "asset_bw_medium": (
            "high-contrast silver-gelatin black-and-white archival cutout photograph, crisp optical detail, "
            "fine organic grain, NO chunky halftone polka dots"
        ),
        "blueprint_medium": (
            "authentic vintage technical patent line-art blueprint diagram on clean archival paper, crisp fine "
            "drafting ink lines, zero gibberish letters"
        ),
        "sheet_medium": (
            "modular editorial sheet of ultra-detailed photorealistic isolated documentary cutouts with matching "
            "studio lighting and consistent scale"
        ),
        "negative": (
            "no cheap cartoon, no flat clip-art, no chunky halftone polka dots, no plastic CGI gloss, "
            "no neon glow, no text, no letters, no numbers, no watermark, no logo, no UI, no borders, no frames"
        ),
    },
    "stickman": {
        "scene_medium": (
            "hand-drawn 2D cartoon illustration for a history and science explainer channel: clean dark ink outlines, "
            "flat colours with soft shading, full-bleed colourful natural background filling the entire frame, "
            "simple round-head stick-figure characters with two small black dot eyes, simple curved line mouth and thin limbs"
        ),
        "asset_medium": (
            "hand-drawn 2D cartoon sticker for a stickman explainer: clean dark ink outline, flat bright colours "
            "with soft shading, ONE single isolated subject centred with generous empty margin, hard crisp edges, "
            "no drop shadow, no glow, no ground, no scenery"
        ),
        "lock": (
            "consistent hand-drawn 2D cartoon explainer illustration with crisp clean ink linework, flat colours with "
            "soft shading, simple round-head stick-figure characters with dot eyes and thin limbs, full-bleed "
            "readable composition, zero photorealism, no 3D CGI render"
        ),
        "negative": (
            "no photorealism, no live-action photograph, no 3D CGI render, no photographic skin, no glossy gradients, "
            "no text, no letters, no numbers, no labels, no captions, no watermark, no logo, no UI, no frame, "
            "no split panel, no blur, no muddy colours"
        ),
    },
    "noir": {
        "scene_medium": "cinematic photoreal 35mm anamorphic true-crime documentary still, low-key chiaroscuro lighting",
        "asset_medium": "photoreal forensic museum-archive evidence photograph, crisp studio edge detail, realistic tactile material",
        "lock": (
            "cinematic photoreal 35mm anamorphic documentary still, low-key chiaroscuro from a single hard practical "
            "light source, deep desaturated teal-black shadows, warm amber practical pool, fine 35mm film grain"
        ),
        "negative": (
            "no cartoon, no illustration, no sticker, no neon glow, no text, no letters, no captions, "
            "no watermark, no logo, no UI, no borders, no frames, no split screen"
        ),
    },
    "doodle": {
        "scene_medium": (
            "rich full-bleed editorial hand-drawn fountain-pen ink and vibrant marker/watercolor sketchbook illustration "
            "(modern Ted-Ed and illustrated storybook craft) with lively cross-hatching, expressive characters, and dynamic depth"
        ),
        "asset_medium": (
            "isolated high-craft hand-drawn fountain-pen ink and vibrant marker/crayon doodle illustration with expressive "
            "charcoal ink contours, crisp cross-hatching, and vivid sunflower gold / electric cobalt / tomato red marker wash"
        ),
        "lock": (
            "rich editorial hand-drawn fountain-pen ink and vibrant marker/watercolor sketchbook cinema aesthetic on warm "
            "textured paper (#F8F6EF), expressive charcoal contours with cross-hatching, vivid red/gold/cobalt marker washes, zero photorealism"
        ),
        "negative": "no photorealism, no 3D CGI render, no glossy plastic gradients, no boring empty clipart, no dummy geometric shapes, no text, no letters, no watermark",
    },
    "arcade": {
        "scene_medium": "authentic 16-bit retro arcade pixel-art game scene with crisp integer pixel grid and rich limited palette",
        "asset_medium": "isolated 16-bit retro pixel-art game sprite with crisp unblurred integer pixel edges and clean silhouette",
        "lock": "authentic 16-bit retro pixel-art arcade aesthetic, crisp unblurred pixel clusters, cohesive limited arcade palette, zero 3D blur",
        "negative": "no photorealism, no smooth anti-aliased 3D CGI, no blurry gradients, no text, no HUD letters, no watermark, no borders",
    },
}

REQUIRED = {
    "scene": ["subject", "location", "time", "camera", "lighting", "palette", "mood", "composition", "focal"],
    "asset": ["subject", "material", "view"],
    "video": ["subject", "action", "location", "time", "camera", "lighting", "palette", "mood", "beats"],
    "sheet": ["items"],
    "character": ["look"],
    "layer": ["subject", "depth"],
    "state_swap": ["subject"],
}

VAGUE = {"nice", "beautiful", "cool", "good", "amazing", "awesome", "stuff", "thing", "something"}
BANNED_HYPE = (
    "stunning", "breathtaking", "masterpiece", "epic", "awesome",
    "award-winning", "trending on artstation", "hyper-realistic", "hyperrealistic",
    "mind-blowing", "mindblowing",
)

CAMERA_CONFLICTS: List[Tuple[str, str]] = [
    (r"\b(?:zoom(?:ing)?\s+in|push[-\s]?in|dolly[-\s]?in)\b",
     r"\b(?:zoom(?:ing)?\s+out|pull[-\s]?out|dolly[-\s]?out)\b"),
    (r"\bpan(?:ning)?\s+left\b", r"\bpan(?:ning)?\s+right\b"),
    (r"\btilt(?:ing)?\s+up\b", r"\btilt(?:ing)?\s+down\b"),
    (r"\b(?:wide\s+establishing(?:\s+shot)?|wide\s+shot)\b",
     r"\b(?:extreme\s+close[-\s]?up|macro\s+detail(?:\s+shot)?)\b"),
]

_PEOPLE_RE = re.compile(
    r"\b(?:stickman|stick\s*figure|character|person|people|man|woman|boy|girl|host|narrator|"
    r"founder|investor|trader|ceo|soldier|general|crowd|human|worker|student|teacher|doctor|"
    r"portrait|face|hand|hands|actor|figure|hero|protagonist)\b",
    re.I,
)
_CHAR_REF_RE = re.compile(
    r"(?:char|hero|stickman|protagonist|master|idle|pose|host|avatar|person|portrait|speaker|"
    r"narrator|founder|investor|mira|alex)",
    re.I,
)
_HEX_RE = re.compile(r"(?:#|0x)[0-9A-Fa-f]{6}\b")
_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F\u0964\u0965]+")
_EMOJI_RE = re.compile(r"[\uFFFD\u25A0-\u25FF\U0001F000-\U0001FAFF\u2600-\u27BF]+")
_QUOTED_TEXT_TRIGGER_RE = re.compile(
    r'\b(?:text|label|labeled|caption|subtitle|headline|titled|saying|reads|reading|written|stamped)\s*[:=]?\s*'
    r'(?:"[^"]*"|\'[^\']*\'|“[^”]*”|‘[^’]*’)',
    re.I,
)

# Automatic variation: when a shot does not fix its own framing (camera missing or "auto")
ROT = {
    "wide": [("wide establishing shot", "24mm", "low angle", "slow push-in"),
             ("high-angle wide shot", "28mm", "high angle looking down", "slow crane down"),
             ("wide shot with the subject small in the frame", "20mm", "eye level", "slow lateral track")],
    "medium": [("medium shot", "35mm", "eye level", "slow dolly-in"),
               ("over-the-shoulder medium shot", "50mm", "shoulder height", "slow lateral track"),
               ("low-angle medium shot", "35mm", "low angle", "slow tilt up")],
    "close": [("close-up portrait", "85mm", "eye level", "slow push-in"),
              ("profile close-up", "85mm", "side-on", "slow pan"),
              ("tight close-up", "100mm", "slightly above eye level", "slow push-in")],
    "detail": [("extreme close-up insert", "100mm macro", "top-down", "slow drift"),
               ("macro detail shot", "100mm macro", "eye level", "slow rack focus"),
               ("insert shot of hands at work", "85mm", "over the hands", "slow push-in")],
}
SIZE_CYCLE = ["wide", "medium", "close", "detail", "medium", "close"]
TEXT_SPACE = [
    "main subject on the right third, clean uncluttered left half reserved for a headline",
    "main subject on the left third, clean uncluttered right half reserved for a headline",
    "main subject in the lower two thirds, clean uncluttered upper third reserved for a headline",
    "main subject centred, quiet uncluttered margins on every side for overlays",
]


def _tsv_cell(val: Any) -> str:
    """Sanitize a TSV cell so tabs/newlines can never corrupt ELEMENTS.tsv column alignment."""
    return re.sub(r"[\t\r\n]+", " ", str(val if val is not None else "")).strip()


def resolve_style(name: str) -> Dict[str, Any]:
    """Resolve style pack via `core/engine/styles.py`, with built-in V4.0 `finance` fallback."""
    key = str(name or "noir").strip()
    if key in styles.STYLES:
        return styles.get(key)
    if key.lower() in FINANCE_ALIASES:
        return FINANCE_STYLE
    return styles.get(key)


def _detect_style_key(style: Dict[str, Any], style_name: Optional[str] = None) -> str:
    """Detect canonical style key (`finance`, `vox`, `stickman`, `noir`, `doodle`, `arcade`, etc.)."""
    raw = str(style_name or style.get("canonical") or style.get("name") or "").strip().lower()
    if not raw:
        for k, v in styles.STYLES.items():
            if v is style or (v.get("look") and v.get("look") == style.get("look")):
                raw = str(styles.canonical(k)).lower()
                break
    if not raw:
        bg_kind = str((style.get("look") or {}).get("bg_kind") or "").lower()
        if bg_kind in ("finance_obsidian", "finance_slate", "cinema_3d_dark", "cinema_3d_light"):
            raw = "finance"
    if raw in FINANCE_ALIASES:
        return "finance"
    if raw in ("documentary", "vox", "vox_documentary", "paper", "collage", "box_paper"):
        return "vox"
    if raw in ("stickman", "stickman_hybrid", "explainer", "stick_figure"):
        return "stickman"
    if raw in ("noir", "crime", "suspense", "truecrime", "suspense_crime", "thriller"):
        return "noir"
    if raw in ("doodle", "arcade", "box", "cinematic", "cute_toon", "kinetic_typography"):
        return raw
    return raw or "noir"


def _is_dark_or_noir(style: Dict[str, Any], style_name: Optional[str] = None) -> bool:
    """Accurately detect noir / dark non-paper styles without relying on missing `style['name']`."""
    key = _detect_style_key(style, style_name)
    if key in ("noir", "cinematic", "finance"):
        return True
    look = style.get("look") or {}
    if look.get("paper") is False:
        return True
    if look.get("paper") is True:
        return False
    bg = look.get("bg")
    if isinstance(bg, (tuple, list)) and len(bg) >= 3:
        luma = 0.299 * float(bg[0]) + 0.587 * float(bg[1]) + 0.114 * float(bg[2])
        if luma < 65.0:
            return True
    return str(look.get("kicker_prefix", "")).upper() == "CASE FILE"


def _is_character_ref(shot: Dict[str, Any], world: Dict[str, Any], ref: str) -> bool:
    if not ref:
        return False
    ref_type = str(shot.get("ref_type") or "").strip().lower()
    if ref_type == "style":
        return False
    if ref_type in ("character", "hero", "pose"):
        return True
    if shot.get("kind") in ("character", "state_swap") or shot.get("cast"):
        return True
    if _CHAR_REF_RE.search(ref):
        return True
    chars = world.get("characters") or {}
    ref_l = ref.lower()
    return any(str(c).lower() in ref_l for c in chars)


def _clean_punctuation(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s*,\s*,+", ", ", text)
    text = re.sub(r"\s*;\s*;+", "; ", text)
    text = re.sub(r"\(\s*\)", "", text)
    text = re.sub(r"\[\s*\]", "", text)
    text = re.sub(r'""|\'\'|“”|‘’', "", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"([,;:])\s*\.", ".", text)
    text = re.sub(r"\.\s*\.", ".", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text.strip(" ,;")


def sanitize_prompt(text: str, max_chars: int = 2000) -> str:
    """Sanitize a Nano Banana 3 prompt:
    1. Strip emojis/control chars, Devanagari script, and quoted gibberish text triggers.
    2. Strip banned AI hype words (`stunning`, `breathtaking`, `masterpiece`, `epic`, `awesome`, ...).
    3. Resolve contradictory camera pairs (`zoom in` vs `zoom out`, `pan left` vs `pan right`, etc.).
    4. Cap cleanly at `max_chars` (default 2000) while preserving HEX palette locks and `Style lock:`.
    """
    out = str(text or "")
    out = re.sub(r"[\t\r\n]+", " ", out)
    out = _EMOJI_RE.sub("", out)
    # Remove quoted text-overlay triggers (e.g. text "Hello", saying "कुछ भी")
    out = _QUOTED_TEXT_TRIGGER_RE.sub("", out)
    # Remove any quoted string containing Devanagari or non-Latin gibberish
    out = re.sub(r'["\'“‘][^"\'”’]*[\u0900-\u097F][^"\'”’]*["\'”’]', "", out)
    # Strip any remaining Devanagari characters
    out = _DEVANAGARI_RE.sub("", out)

    # Strip banned AI hype words
    for word in BANNED_HYPE:
        out = re.sub(rf"\b{re.escape(word)}\b", "", out, flags=re.I)

    # Resolve contradictory camera pairs (keep the earliest-specified move, remove the later conflict)
    for pat_a, pat_b in CAMERA_CONFLICTS:
        ma = re.search(pat_a, out, flags=re.I)
        mb = re.search(pat_b, out, flags=re.I)
        if ma and mb:
            drop_pat = pat_b if mb.start() > ma.start() else pat_a
            out = re.sub(drop_pat, "", out, flags=re.I)

    out = _clean_punctuation(out)
    if len(out) <= max_chars:
        return out

    # Smart truncation preserving opening subject, HEX palette locks, Style lock, ANTI_LINEUP_FIX, and bg/avoid clauses
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", out) if s.strip()]
    if len(sentences) <= 1:
        # Preserve any HEX tokens if present inside a single long sentence
        hexes = list(dict.fromkeys(_HEX_RE.findall(out)))
        suffix = (" Palette: " + ", ".join(hexes) + ".") if hexes else ""
        budget = max(40, max_chars - len(suffix))
        clipped = out[:budget].rsplit(" ", 1)[0].rstrip(" ,;:")
        return (clipped + suffix)[:max_chars]

    def _is_pose_sent(s: str) -> bool:
        sl = s.lower().lstrip()
        return bool(
            sl.startswith("pose:")
            or "pose:" in sl[:24]
            or sl.startswith("pose/action:")
            or "pose/action:" in sl[:28]
        )

    def _is_protected(idx: int, s: str) -> bool:
        if idx <= 1:
            return True
        sl = s.lower()
        return bool(
            _HEX_RE.search(s)
            or "style lock:" in sl
            or "strict single pose only" in sl
            or "transparent alpha background" in sl
            or "chroma-key magenta" in sl
            or sl.startswith("avoid:")
            or sl.startswith("pose:")
            or "pose:" in sl[:24]
            or sl.startswith("pose/action:")
            or "pose/action:" in sl[:28]
        )

    keep = list(range(len(sentences)))
    # Drop unprotected middle sentences from back to front first
    for idx in reversed(range(1, len(sentences))):
        if len(" ".join(sentences[i] for i in keep)) <= max_chars:
            break
        if not _is_protected(idx, sentences[idx]):
            keep.remove(idx)

    joined = " ".join(sentences[i] for i in keep)
    if len(joined) <= max_chars:
        return joined

    # If still over budget, compress the longest sentence that does not carry Pose / HEX / Style lock
    kept_sents = [sentences[i] for i in keep]
    over = len(joined) - max_chars
    candidates = [
        j for j in range(1, len(kept_sents))
        if not _is_pose_sent(kept_sents[j])
        and "style lock:" not in kept_sents[j].lower()
        and not _HEX_RE.search(kept_sents[j])
    ]
    # Only compress sentence 0 after non-lock middle sentences, and preserve any embedded Pose clause
    if not _is_pose_sent(kept_sents[0]):
        candidates.append(0)
    for j in candidates:
        if over <= 0:
            break
        s = kept_sents[j]
        min_keep = 60 if j == 0 else 24
        if len(s) > min_keep:
            cut = min(over, len(s) - min_keep)
            trimmed = s[: len(s) - cut].rsplit(" ", 1)[0].rstrip(" ,;:") + "."
            over -= (len(s) - len(trimmed))
            kept_sents[j] = trimmed

    joined = " ".join(kept_sents)
    if len(joined) <= max_chars:
        return joined

    # Final hard safety cap while keeping Pose sentences + protected Style lock / HEX tail intact
    pose_sents = [s for s in kept_sents[1:] if _is_pose_sent(s)]
    protected_tail = [
        s for s in kept_sents[1:]
        if not _is_pose_sent(s) and ("style lock:" in s.lower() or _HEX_RE.search(s))
    ]
    priority_parts = pose_sents + protected_tail
    tail_str = " ".join(priority_parts)
    if tail_str and len(tail_str) + 40 < max_chars:
        head_budget = max_chars - len(tail_str) - 1
        head_str = kept_sents[0][:head_budget].rsplit(" ", 1)[0].rstrip(" ,;:")
        if not head_str.endswith("."):
            head_str = head_str[: max(1, head_budget - 1)] + "."
        return f"{head_str} {tail_str}"[:max_chars]
    return joined[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:")


def pick_camera(shot: Dict[str, Any], idx: int) -> Dict[str, str]:
    size = shot.get("size") or SIZE_CYCLE[idx % len(SIZE_CYCLE)]
    if size not in ROT:
        size = SIZE_CYCLE[idx % len(SIZE_CYCLE)]
    shot_, lens, angle, move = ROT[size][(idx // len(SIZE_CYCLE) + idx) % 3]
    return {"shot": shot_, "lens": lens, "angle": angle, "movement": move}


def _cam(c: Optional[Dict[str, Any]], style_cam: Dict[str, Any], kind: str) -> str:
    merged = dict(style_cam or {}, **(c or {}))
    parts = [
        str(merged.get("shot", "medium shot")),
        f"{merged.get('lens', '35mm')} lens",
        str(merged.get("angle", "eye level")),
    ]
    if kind == "video" and merged.get("movement"):
        parts.append(f"camera movement: {merged['movement']}")
    elif merged.get("movement") and kind == "scene":
        parts.append("framed with safe margins for a slow camera move")
    return ", ".join(parts)


def _stickman_look_clause(shot: Dict[str, Any], world: Dict[str, Any]) -> str:
    raw = str(shot.get("topic_look") or shot.get("look_preset") or world.get("topic_look") or "bright").strip().lower()
    return STICKMAN_LOOKS.get(raw, STICKMAN_LOOKS["bright"])


def _is_blueprint_shot(shot: Dict[str, Any]) -> bool:
    tpl = str(shot.get("template") or shot.get("variant") or "").strip().lower()
    if tpl in ("blueprint", "patent", "patent_blueprint"):
        return True
    blob = f"{shot.get('archetype', '')} {shot.get('subject', '')}".lower()
    return "blueprint" in blob or "patent" in blob


def _needs_no_people_guard(style_key: str, shot: Dict[str, Any]) -> bool:
    if style_key != "stickman":
        return False
    if shot.get("kind") != "asset" or shot.get("cast"):
        return False
    subj = str(shot.get("subject") or "")
    return not bool(_PEOPLE_RE.search(subj))


def _bg_clause(kind: str, transparent: bool) -> str:
    if kind == "sheet":
        return SHEET_TRANSPARENT_BG if transparent else SHEET_BG
    if kind == "character":
        return CHAR_TRANSPARENT_BG if transparent else CHAR_BG
    if kind == "layer":
        return STRIP_TRANSPARENT if transparent else STRIP
    return TRANSPARENT_BG if transparent else MAGENTA


def _resolve_vox_mode(shot: Dict[str, Any], world: Dict[str, Any]) -> str:
    raw = str(
        shot.get("vox_mode")
        or shot.get("mode")
        or world.get("vox_mode")
        or world.get("mode")
        or "white"
    ).strip().lower()
    return raw if raw in VOX_MODE_CUES else "white"


def _extract_pose_clause(subject: str) -> Tuple[str, str]:
    """Split an embedded `Pose: ...` or `Pose/Action: ...` clause from a shot subject.

    Returns `(pose_clause, base_subject)` so callers can hoist `Pose: ...` right up front
    and guarantee distinct prompts across multiple character poses.
    """
    text = str(subject or "").strip()
    m = re.search(r"\b(Pose(?:/Action)?:\s*[^.]+(?:\.)?)", text, flags=re.I)
    if not m:
        return "", text
    pose_clause = m.group(1).strip()
    if not pose_clause.lower().startswith("pose"):
        pose_clause = f"Pose: {pose_clause}"
    before = text[: m.start()].strip(" ,;.")
    after = text[m.end():].strip(" ,;.")
    base = ". ".join(p for p in (before, after) if p).strip()
    return pose_clause.rstrip("."), base


def _subject_has_dna(subject: str, dna: str) -> bool:
    """Return True if `subject` already embeds a character DNA prefix (prevents double-DNA bloat)."""
    if not subject or not dna:
        return False
    sl = subject.lower()
    markers = (
        "head-to-body ratio",
        "box-style editorial stickman",
        "box-style comic stickman",
        "charcoal ink outline",
        "minimalist sweater",
        "rounded-circle head",
        "circular head",
    )
    if any(mk in sl for mk in markers):
        return True
    dna_words = [w for w in re.findall(r"[a-z0-9]+", dna.lower()) if len(w) > 3][:10]
    if not dna_words:
        return False
    hits = sum(1 for w in dna_words if w in sl)
    return hits >= max(4, int(len(dna_words) * 0.5))


def build(
    shot: Dict[str, Any],
    style: Dict[str, Any],
    world: Dict[str, Any],
    idx: int = 0,
    transparent: Optional[bool] = None,
    style_name: Optional[str] = None,
) -> str:
    sp = style.get("prompt", {})
    style_key = _detect_style_key(style, style_name)
    tpl = STYLE_TEMPLATES.get(style_key, {})
    kind = shot.get("kind", "scene")
    use_trans = bool(shot.get("transparent", False)) if transparent is None else bool(transparent)
    vox_mode = _resolve_vox_mode(shot, world)
    vox_cue = VOX_MODE_CUES[vox_mode]

    cast_map = world.get("characters", {}) or {}
    def _fmt_cast_entry(val: Any) -> str:
        if isinstance(val, dict):
            return str(val.get("dna") or val.get("description") or val.get("prompt") or val.get("name") or "").strip()
        return str(val or "").strip()
    cast = "; ".join(_fmt_cast_entry(cast_map[c]) for c in shot.get("cast", []) if c in cast_map and _fmt_cast_entry(cast_map[c]))
    era = shot.get("era", world.get("era", ""))
    ref = str(shot.get("ref") or "").strip()
    ref_fix = ANTI_LINEUP_FIX if _is_character_ref(shot, world, ref) else ""

    if kind == "sheet":
        n = len(shot["items"])
        rows, cols, _ = GRIDS[n]
        objs = "; ".join(
            f"({i + 1}) {it['subject']}"
            + (f", {it['material']}" if it.get("material") else "")
            + (f", {it['condition']}" if it.get("condition") else "")
            + f", {it.get('view', 'three-quarter view')}"
            for i, it in enumerate(shot["items"])
        )
        sheet_med = tpl.get("sheet_medium") or tpl.get("asset_medium") or sp.get("asset_medium", "editorial photography")
        lock = vox_cue["lock"] if style_key in ("vox", "box") else (tpl.get("lock") or sp.get("lock", ""))
        neg = tpl.get("negative") or sp.get("negative", "")
        bg = _bg_clause("sheet", use_trans)
        mode_lighting = f"Lighting ({vox_mode} mode): {vox_cue['lighting']}. " if style_key in ("vox", "box") else ""
        raw_prompt = (
            f"{sheet_med}: a modular reference sheet of exactly {n} separate objects arranged in a neat grid of "
            f"{rows} row{'s' if rows > 1 else ''} by {cols} columns, read left to right, top to bottom, each object "
            f"fully isolated with wide empty margins, no object touching or overlapping another. Objects: {objs}. "
            f"Same lighting, scale logic and style for all objects"
            + (f", period {era}" if era else "")
            + f". {mode_lighting}"
            + (f"Style lock: {lock}. " if lock else "")
            + f"{sp.get('quality', 'crisp sharp optical detail')}. {bg}. "
            + (f"{ref_fix} " if ref_fix else "")
            + f"Avoid: {neg or 'no text, no numbers, no labels, no watermark'}."
        )
        return sanitize_prompt(raw_prompt)

    if kind == "asset":
        raw_subj = str(shot["subject"]).strip()
        pose_clause, base_subj = _extract_pose_clause(raw_subj)
        explicit_pose = str(shot.get("pose") or "").strip()
        if explicit_pose and not pose_clause:
            pose_clause = f"Pose: {explicit_pose}"

        if style_key in ("vox", "box"):
            asset_light = shot.get("lighting") or vox_cue["lighting"]
            if _is_blueprint_shot(shot):
                asset_med = tpl["blueprint_medium"]
                lock = "authentic vintage technical patent ink blueprint on archival stock, crisp orthographic linework"
            elif shot.get("bw") or shot.get("monochrome"):
                asset_med = tpl["asset_bw_medium"]
                lock = (
                    "authentic silver-gelatin black-and-white archival editorial photograph with rich mid-tones, "
                    "crisp optical detail, fine 35mm grain, NO chunky halftone polka dots"
                )
            else:
                asset_med = tpl["asset_medium"]
                lock = vox_cue["lock"]
        elif style_key == "finance":
            asset_light = shot.get("lighting") or FINANCE_STYLE["prompt"]["lighting"]
            asset_med = tpl["asset_medium"]
            lock = tpl["lock"]
        else:
            asset_light = shot.get("lighting") or sp.get("lighting", "soft even studio light from the upper left")
            asset_med = tpl.get("asset_medium") or sp.get("asset_medium", "editorial illustration")
            lock = tpl.get("lock") or sp.get("lock", "")

        extra_dna = ""
        if style_key == "finance":
            if any(k in raw_subj.lower() for k in ("stickman", "guide", "thinker")) and not _subject_has_dna(raw_subj, FINANCE_CHARACTER_DNA):
                extra_dna = FINANCE_CHARACTER_DNA
        elif style_key == "stickman":
            stick_look = _stickman_look_clause(shot, world)
            if not _subject_has_dna(raw_subj, stick_look):
                extra_dna = stick_look

        # Avoid duplicating character DNA if cast already echoes the subject prefix
        cast_clause = ""
        if cast and not _subject_has_dna(raw_subj, cast):
            cast_clause = f"Characters: {cast}"

        no_people = "isolated inanimate object only, no people, no characters, no hands" if _needs_no_people_guard(style_key, shot) else ""
        bg = _bg_clause("asset", use_trans)
        neg = tpl.get("negative") or sp.get("negative", "no text, no letters, no watermark")
        mode_palette = f"Mode grading ({vox_mode}): {vox_cue['palette']}" if style_key in ("vox", "box") else ""

        # Hoist `Pose: ...` right up front (as a dedicated protected sentence!) so multiple poses NEVER collapse
        lead_subject = f"{asset_med} of {base_subj or raw_subj}"
        bits = [
            lead_subject,
            pose_clause,
            f"made of {shot['material']}" if shot.get("material") else "",
            f"condition: {shot['condition']}" if shot.get("condition") else "",
            f"period: {era}" if era else "",
            f"{shot.get('view', 'three-quarter view')}",
            cast_clause,
            extra_dna,
            no_people,
            f"hook: {shot['hook']}" if shot.get("hook") else "",
            shot["accent"] if shot.get("accent") else "",
            "one bold readable object with a strong clear silhouette, instantly recognisable at small size",
            f"details: {', '.join(shot['details'])}" if shot.get("details") else "",
            asset_light,
            mode_palette,
            f"Style lock: {lock}" if lock else "",
            FINANCE_STYLE["prompt"]["quality"] if style_key == "finance" else sp.get("quality", ""),
            bg,
            ref_fix,
            f"Avoid: {neg}",
        ]
        return sanitize_prompt(". ".join(b.rstrip(". ") for b in bits if b) + ".")

    # Scene / Video / State-Swap
    if style_key in ("vox", "box") and _is_blueprint_shot(shot):
        medium = tpl["blueprint_medium"]
        lock = "authentic vintage technical patent line-art blueprint, crisp drafting ink, zero gibberish text"
    elif style_key in ("vox", "box"):
        medium = tpl["scene_medium"]
        if shot.get("diorama") or "diorama" in str(shot.get("archetype") or "").lower():
            medium = (
                "ultra-detailed Google Flow Nano Banana 3 photorealistic 3D paper-craft diorama matte painting "
                "and editorial documentary cinema scene with layered depth perspective"
            )
        lock = vox_cue["lock"]
    elif style_key == "finance":
        is_story_scene = (
            shot.get("narrative_mode") == "story"
            or bool(shot.get("story_scene"))
            or any(
                k in str(shot.get("subject") or "").lower()
                for k in ("commute", "metro", "office desk", "boss", "family photo", "tiffin", "doorway", "narrative", "story scene")
            )
        )
        medium = tpl["story_scene_medium"] if is_story_scene else tpl["scene_medium"]
        lock = tpl["lock"]
    else:
        medium = tpl.get("scene_medium") or sp.get("medium", "editorial illustration")
        lock = tpl.get("lock") or sp.get("lock", "")

    if kind == "video":
        medium = sp.get(
            "video_medium",
            medium.replace("film still", "live-action film footage").replace(" still", " footage"),
        )

    cam = shot.get("camera")
    if not isinstance(cam, dict):
        cam = pick_camera(shot, idx)
    comp = shot.get("composition")
    if not comp or comp == "auto":
        comp = TEXT_SPACE[idx % len(TEXT_SPACE)]

    subj = str(shot["subject"]).strip()
    pose_clause, base_subj = _extract_pose_clause(subj)
    eff_subj = base_subj or subj
    head_subj = (eff_subj[0].upper() + eff_subj[1:]) if eff_subj else "Editorial scene"
    # Put the actual scene subject FIRST so Nano Banana prioritizes it and truncation can never clip it
    head = f"{head_subj} — {medium}"
    if shot.get("action"):
        head += f", {shot['action']}"

    palette_str = shot.get("palette") or (
        FINANCE_STYLE["prompt"]["palette"] if style_key == "finance" else sp.get("palette", "")
    )
    if style_key == "stickman" and not shot.get("palette"):
        palette_str = _stickman_look_clause(shot, world)
    elif style_key in ("vox", "box") and not _is_blueprint_shot(shot) and not shot.get("palette"):
        palette_str = vox_cue["palette"]

    lighting_str = shot.get("lighting") or (
        vox_cue["lighting"] if style_key in ("vox", "box")
        else (FINANCE_STYLE["prompt"]["lighting"] if style_key == "finance" else sp.get("lighting", ""))
    )

    finance_char = ""
    if style_key == "finance":
        low_sa = f"{subj} {shot.get('action', '')}".lower()
        is_story_scene = (
            shot.get("narrative_mode") == "story"
            or bool(shot.get("story_scene"))
            or any(k in low_sa for k in ("commute", "metro", "office desk", "boss", "family photo", "tiffin", "doorway", "narrative", "story scene"))
        )
        if is_story_scene:
            # Zero-hardcoding rule: inject high-detail 2D craft & environmental directive ONLY;
            # character identity comes exclusively from world.characters / shot.cast / script subject!
            finance_char = f"{FINANCE_STORY_CRAFT_DNA}. {FINANCE_STORY_HIGH_DETAIL_DIRECTIVE}"
        elif any(k in low_sa for k in ("stickman", "guide", "thinker")) and not _subject_has_dna(subj, FINANCE_CHARACTER_DNA):
            finance_char = f"Character design: {FINANCE_CHARACTER_DNA}."

    loc = shot.get("location", world.get("location", ""))
    setting_bits = [b for b in (loc, era, shot.get("time", ""), shot.get("weather", "")) if b]

    sections = [
        head + ".",
        f"{pose_clause}." if pose_clause else "",
        f"Characters: {cast}." if (cast and not _subject_has_dna(subj, cast)) else "",
        finance_char,
        f"Setting: {', '.join(setting_bits)}." if setting_bits else "",
        f"Camera: {_cam(cam, sp.get('camera', {}), kind)}.",
        f"Lighting ({vox_mode} mode): {lighting_str}." if style_key in ("vox", "box") else f"Lighting: {lighting_str}.",
        f"Colour palette: {palette_str}" + (f"; {shot['accent']}" if shot.get("accent") else "") + ".",
        f"Mood and theme: {shot.get('mood') or (FINANCE_STYLE['prompt']['mood'] if style_key == 'finance' else sp.get('mood', ''))}"
        + (f"; {shot['theme']}" if shot.get("theme") else "") + ".",
        f"Composition: {comp}.",
        f"Focal point: {shot['focal']}." if shot.get("focal") else "",
        f"Hook: {shot['hook']}." if shot.get("hook") else "",
        f"Clarity: {FINANCE_STYLE['prompt']['clarity'] if style_key == 'finance' else sp.get('clarity', '')}."
        if (style_key == "finance" or sp.get("clarity")) else "",
        f"Key details: {', '.join(shot['details'])}." if shot.get("details") else "",
        ref_fix,
    ]
    if kind == "video":
        beats_timeline = []
        effects_used = []
        for i_b, b in enumerate(shot.get("beats", []), 1):
            eff = b.get("effect", "cinematic camera motion")
            effects_used.append(eff)
            trans = b.get("transition", "smooth visual momentum")
            cam_b = b.get("camera", _cam(cam, sp.get("camera", {}), kind))
            beats_timeline.append(
                f"SHOT {i_b} ({b.get('t', '0-3s')}): EFFECT: {eff}. Visual: {b['action']}. "
                f"Camera: {cam_b}. Speed: {b.get('speed', 'natural motion')}. Transition: {trans}."
            )
        timeline_str = " ".join(beats_timeline)
        inv = f"Master Effects: {', '.join(dict.fromkeys(effects_used))}." if effects_used else ""
        density = f"Effects Density: {shot.get('density', 'HIGH DENSITY dynamic contrast')}."
        arc = f"Energy Arc: {shot.get('arc', 'Act 1 hook -> Act 2 signature beat -> Act 3 resolution')}."
        sections += [
            f"Duration {shot.get('duration', 8)} seconds, one continuous sequence.",
            f"Effects Timeline: {timeline_str}",
            inv, density, arc,
            f"Sound: {shot['sound']}." if shot.get("sound") else "",
            "Physically plausible motion, stable anatomy, no morphing, no sudden cuts.",
        ]

    neg = tpl.get("negative") or sp.get("negative", "")
    qual = FINANCE_STYLE["prompt"]["quality"] if style_key == "finance" else sp.get("quality", "")
    sections += [
        f"Style lock: {lock}." if lock else "",
        f"Style: {qual}." if qual else "",
        f"Avoid: {neg}." if neg else "",
    ]
    return sanitize_prompt(" ".join(s for s in sections if s))


def state_swap_rows(
    shot: Dict[str, Any],
    style: Dict[str, Any],
    world: Dict[str, Any],
    idx: int = 0,
    transparent: Optional[bool] = None,
    style_name: Optional[str] = None,
) -> List[Tuple[str, str, str, str, str, str, str, str, bool]]:
    """Expand a `state_swap` reaction pair into two locked frames (`<name>_a` master -> `<name>_b` referencing `_a`)."""
    spec = shot.get("state_swap")
    if isinstance(spec, dict):
        state_a = str(spec.get("before") or spec.get("a") or "calm neutral expression").strip()
        state_b = str(spec.get("after") or spec.get("b") or "surprised wide-eyed reaction").strip()
    elif isinstance(spec, (list, tuple)) and len(spec) >= 2:
        state_a, state_b = str(spec[0]).strip(), str(spec[1]).strip()
    else:
        state_a = str(shot.get("before") or "calm composed pose").strip()
        state_b = str(shot.get("after") or "shocked wide-eyed reaction pose").strip()

    base_name = shot["name"]
    sub_kind = "asset" if shot.get("asset") or shot.get("kind") == "asset" else "scene"
    ar = shot.get("aspect", "1:1" if sub_kind == "asset" else "16:9")
    use_trans = bool(shot.get("transparent", False)) if transparent is None else bool(transparent)
    res = str(shot.get("resolution") or "2k")
    think = str(shot.get("thinking_level") or "High")

    s_a = dict(shot, kind=sub_kind, name=f"{base_name}_a", action=f"{shot.get('action', '')} — state A: {state_a}".strip(" —"))
    s_b = dict(
        shot,
        kind=sub_kind,
        name=f"{base_name}_b",
        ref=f"{base_name}_a",
        ref_type="character",
        action=(
            f"IDENTICAL framing, camera angle, lighting, outfit and background to reference {base_name}_a; "
            f"ONLY facial expression and gesture change to state B: {state_b}"
        ),
    )
    if sub_kind == "asset":
        s_a["subject"] = f"{shot['subject']}, {state_a}"
        s_b["subject"] = f"{shot['subject']}, {state_b} (exact same framing and proportions as reference)"
    p_a = build(s_a, style, world, idx, transparent=use_trans, style_name=style_name)
    p_b = build(s_b, style, world, idx, transparent=use_trans, style_name=style_name)
    out_kind = "prop" if sub_kind == "asset" else "bg"
    return [
        (f"{base_name}_a", p_a, out_kind, ar, "", str(shot.get("ref") or ""), think, res, use_trans and out_kind == "prop"),
        (f"{base_name}_b", p_b, out_kind, ar, "", f"{base_name}_a", think, res, use_trans and out_kind == "prop"),
    ]


def character_rows(
    shot: Dict[str, Any],
    style: Dict[str, Any],
    world: Dict[str, Any],
    transparent: Optional[bool] = None,
    style_name: Optional[str] = None,
) -> List[Tuple[str, str, Optional[str]]]:
    """kind "character" -> [(name, prompt, ref)] : master pose first, every pose referencing it with ANTI_LINEUP_FIX."""
    sp = style.get("prompt", {})
    style_key = _detect_style_key(style, style_name)
    tpl = STYLE_TEMPLATES.get(style_key, {})
    medium = sp.get("character_medium") or (FINANCE_CHARACTER_DNA if style_key == "finance" else CHAR_MEDIUM)
    look = shot["look"]
    pers = f" Personality shown through expression and body language: {shot['personality']}." if shot.get("personality") else ""
    poses = shot.get("poses") or DEFAULT_POSES
    if "idle" not in poses:
        poses = ["idle"] + list(poses)
    poses = ["idle"] + [p for p in poses if p != "idle"]
    use_trans = bool(shot.get("transparent", False)) if transparent is None else bool(transparent)
    bg = _bg_clause("character", use_trans)
    lock = tpl.get("lock") or sp.get("lock", "")
    out: List[Tuple[str, str, Optional[str]]] = []
    for p in poses:
        desc = (shot.get("pose_notes") or {}).get(p) or POSES.get(p) or p.replace("_", " ")
        same = "" if p == "idle" else f" {ANTI_LINEUP_FIX}"
        char_look = "" if _subject_has_dna(look, medium) else f" Character: {look}."
        raw_p = (
            f"{medium}. Pose: {desc}.{char_look}{pers}{same}"
            + (f" Style lock: {lock}." if lock else "")
            + f" Single full-body pose filling about 85% of the image height. {bg}."
        )
        out.append((
            f"{shot['name']}_{p}",
            sanitize_prompt(raw_p),
            None if p == "idle" else f"{shot['name']}_idle",
        ))
    return out


def layer_prompt(
    shot: Dict[str, Any],
    style: Dict[str, Any],
    world: Dict[str, Any],
    transparent: Optional[bool] = None,
    style_name: Optional[str] = None,
) -> str:
    sp = style.get("prompt", {})
    style_key = _detect_style_key(style, style_name)
    vox_mode = _resolve_vox_mode(shot, world)
    vox_cue = VOX_MODE_CUES[vox_mode]
    use_trans = bool(shot.get("transparent", False)) if transparent is None else bool(transparent)
    if style_key in ("vox", "box"):
        medium = (
            "ultra-detailed Google Flow Nano Banana 3 photorealistic 3D paper-craft diorama matte painting "
            f"layer ({vox_mode} mode), tactile physical material craft, crisp optical edges"
        )
        pal_default = vox_cue["palette"]
        lock_clause = f"Style lock: {vox_cue['lock']}"
        light_clause = f"lighting ({vox_mode} mode): {vox_cue['lighting']}"
    else:
        medium = sp.get(
            "layer_medium",
            "flat illustrated background art for a 2D animated story, soft painterly flat shading, "
            "clean shapes, appealing colours",
        )
        pal_default = sp.get("palette", "")
        lock_clause = ""
        light_clause = ""
    role = LAYER_ROLE.get(shot["depth"], LAYER_ROLE["mid"])
    bits = [
        f"{medium}. Parallax layer ({shot['depth']}): {role}. Subject: {shot['subject']}",
        f"setting: {shot.get('location', world.get('location', ''))}" if shot.get("location") or world.get("location") else "",
        f"time: {shot['time']}" if shot.get("time") else "",
        light_clause,
        f"palette: {shot.get('palette') or pal_default}",
        f"details: {', '.join(shot['details'])}" if shot.get("details") else "",
        lock_clause,
    ]
    tail = (
        "full-frame image, no characters, no people, no text, no watermark"
        if shot["depth"] == "sky"
        else _bg_clause("layer", use_trans)
    )
    return sanitize_prompt(". ".join(b.rstrip(". ") for b in bits if b) + f". {tail}.")


def auto_heal_shot(
    shot: Dict[str, Any],
    style: Dict[str, Any],
    world: Dict[str, Any],
    idx: int = 0,
    style_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Auto-complete missing fields cleanly BEFORE validate() runs so valid shots never fail unnecessarily."""
    kind = shot.get("kind", "scene")

    # Guard missing shot name gracefully
    raw_name = str(shot.get("name") or "").strip()
    shot["name"] = re.sub(r"[\t\r\n]+", "_", raw_name) if raw_name else f"shot_{idx + 1:02d}"

    # Strip accidental emojis/dingbats/control whitespace from text fields
    for fld in ("subject", "action", "hook", "focal", "location", "composition", "material", "view"):
        val = shot.get(fld)
        if isinstance(val, str):
            cleaned = _EMOJI_RE.sub("", val)
            cleaned = re.sub(r"[\t\r\n]+", " ", cleaned).strip()
            shot[fld] = cleaned

    # Do NOT inject bogus `subject` into `kind == "sheet"` or `kind == "character"`!
    if kind == "sheet":
        items = shot.get("items")
        if isinstance(items, list):
            for j, it in enumerate(items):
                if isinstance(it, dict):
                    if not str(it.get("name") or "").strip():
                        it["name"] = f"{shot['name']}_item{j + 1}"
                    if isinstance(it.get("subject"), str):
                        it["subject"] = _EMOJI_RE.sub("", it["subject"]).strip()
                    if not str(it.get("subject") or "").strip():
                        it["subject"] = str(it["name"]).replace("_", " ")
        return shot

    if kind == "character":
        look = str(shot.get("look", "")).strip()
        if len(look.split()) < 12:
            shot["look"] = f"{look}, expressive eyes, clean consistent 2D illustration style, distinct outfit and proportions".strip(", ")
        return shot

    # Clean subject (keep concise valid subjects like "brass compass" or "gold coin" UNTOUCHED!)
    subj = str(shot.get("subject", "")).strip()
    if subj:
        words = [w for w in subj.split() if w.lower().strip(",.!?") not in VAGUE]
        subj = " ".join(words) if words else subj
    elif kind in ("scene", "asset", "video", "layer", "state_swap"):
        subj = shot["name"].replace("_", " ")
    shot["subject"] = subj

    dark_style = _is_dark_or_noir(style, style_name)

    if kind in ("scene", "state_swap"):
        if not shot.get("location"):
            shot["location"] = world.get("location") or "atmospheric studio environment matching the story setting"
        if not shot.get("time"):
            shot["time"] = world.get("time") or ("dramatic night lighting" if dark_style else "crisp editorial daylight")
        if not shot.get("focal"):
            shot["focal"] = shot.get("hook") or shot["subject"]
        comp = shot.get("composition")
        if not comp or comp == "auto" or not any(
            k in str(comp).lower() for k in ("third", "left", "right", "upper", "lower", "centre", "center", "space")
        ):
            shot["composition"] = TEXT_SPACE[idx % len(TEXT_SPACE)]
    elif kind == "video":
        # Heal location, time, action, and beats BEFORE validate() runs!
        if not shot.get("location"):
            shot["location"] = world.get("location") or "atmospheric studio environment matching the story setting"
        if not shot.get("time"):
            shot["time"] = world.get("time") or ("dramatic night lighting" if dark_style else "crisp editorial daylight")
        if not shot.get("focal"):
            shot["focal"] = shot.get("hook") or shot["subject"]
        beats = shot.get("beats")
        if not shot.get("action"):
            first_beat_action = ""
            if isinstance(beats, list) and beats and isinstance(beats[0], dict):
                first_beat_action = str(beats[0].get("action") or "").strip()
            shot["action"] = first_beat_action or shot.get("hook") or f"controlled cinematic motion focused on {shot['subject']}"
        if not isinstance(beats, list) or not beats:
            dur = shot.get("duration", 4)
            shot["beats"] = [{"t": f"0-{dur}s", "action": shot["action"]}]
        else:
            healed_beats = []
            for bi, b in enumerate(beats):
                if isinstance(b, dict):
                    b_copy = dict(b)
                    b_copy.setdefault("t", f"{bi * 2}-{(bi + 1) * 2}s")
                    if not str(b_copy.get("action") or "").strip():
                        b_copy["action"] = shot["action"]
                    healed_beats.append(b_copy)
            shot["beats"] = healed_beats or [{"t": f"0-{shot.get('duration', 4)}s", "action": shot["action"]}]
    elif kind == "asset":
        if not shot.get("material"):
            shot["material"] = "crisp high-contrast studio illustration with tactile surface detail"
        if not shot.get("view"):
            shot["view"] = "three-quarter view, centred with clean silhouette"
    elif kind == "layer":
        if shot.get("depth") not in LAYER_ROLE:
            shot["depth"] = "mid"
    return shot


def validate(shot: Dict[str, Any], style: Dict[str, Any]) -> List[str]:
    kind = shot.get("kind", "scene")
    errs: List[str] = []
    if kind not in REQUIRED:
        return [f"kind must be one of {list(REQUIRED)}"]
    sp = style.get("prompt", {})
    for f in REQUIRED[kind]:
        if (
            not shot.get(f)
            and not (f in ("lighting", "palette", "mood", "camera") and sp.get(f))
            and not (f == "composition" and kind == "scene")
        ):
            errs.append(f"missing '{f}'")
    if shot.get("size") and shot["size"] not in ROT:
        shot["size"] = SIZE_CYCLE[0]
    if kind == "character":
        bad = [p for p in shot.get("poses", []) if p not in POSES and not (shot.get("pose_notes") or {}).get(p)]
        if bad:
            shot["poses"] = [p for p in shot.get("poses", []) if p in POSES] or ["idle", "talk"]
        return errs
    if kind in ("layer", "state_swap"):
        return errs
    if kind == "sheet":
        items = shot.get("items", [])
        if not 2 <= len(items) <= 6:
            errs.append("a sheet needs 2-6 items")
        for it in items:
            if not it.get("name"):
                errs.append("sheet item needs a name")
            elif not str(it.get("subject") or "").strip():
                it["subject"] = str(it["name"]).replace("_", " ")
        return errs
    if kind == "video":
        if not shot.get("beats"):
            shot["beats"] = [{"t": "0-4s", "action": shot.get("action") or shot.get("subject", "motion")}]
    return errs


def main(argv: Optional[Sequence[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="Compile SHOTS.json into clean Nano Banana 3 ELEMENTS.tsv prompts")
    ap.add_argument("shots", nargs="?", default="SHOTS.json")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default="ELEMENTS.tsv")
    ap.add_argument("--transparent", action="store_true", help="Use native RGBA transparent background phrasing (Gemini API)")
    a = ap.parse_args(argv)

    with open(a.shots, encoding="utf-8") as fh:
        spec = json.load(fh)
    style_name = spec.get("style", "noir")
    style = resolve_style(style_name)
    world = dict(spec.get("world", {}) or {})
    if spec.get("vox_mode") and "vox_mode" not in world:
        world["vox_mode"] = spec["vox_mode"]
    elif spec.get("mode") and "mode" not in world:
        world["mode"] = spec["mode"]
    default_trans = bool(a.transparent or spec.get("transparent", False))
    default_res = str(spec.get("resolution") or "2k")

    bad = 0
    # Tuple: (name, prompt, kind, aspect_ratio, parts, ref, thinking_level, resolution, transparent)
    rows: List[Tuple[str, str, str, str, str, str, str, str, bool]] = []
    seen_prompt_hash: Dict[str, str] = {}
    seen_name: Dict[str, int] = {}
    beats: List[Dict[str, Any]] = []
    renamed = 0

    for i, s in enumerate(spec.get("shots", [])):
        s = auto_heal_shot(s, style, world, i, style_name=style_name)
        errs = validate(s, style)
        if errs:
            bad += 1
            print(f"✗ {s.get('name')}: " + "; ".join(errs))
            continue

        kind = s.get("kind", "scene")
        shot_trans = bool(s.get("transparent", default_trans))
        shot_res = str(s.get("resolution") or default_res)
        shot_think = str(s.get("thinking_level") or ("High" if kind in ("character", "sheet", "state_swap") else "Medium"))

        if kind == "character":
            for n, p, ref in character_rows(s, style, world, transparent=shot_trans, style_name=style_name):
                if n in seen_name:
                    continue
                ar = s.get("aspect", "3:4")
                p_hash = hashlib.sha256(f"{ar}|{ref or ''}|{p}".encode("utf-8")).hexdigest()
                seen_name[n] = i
                seen_prompt_hash.setdefault(p_hash, n)
                rows.append((n, p, "prop", ar, "", ref or "", "High" if ref is None else "Medium", shot_res, shot_trans))
            continue

        if kind == "state_swap" or s.get("state_swap"):
            for row in state_swap_rows(s, style, world, i, transparent=shot_trans, style_name=style_name):
                n = row[0]
                if n in seen_name:
                    n = f"{n}_{i + 1}"
                    row = (n,) + row[1:]
                seen_name[n] = i
                p_hash = hashlib.sha256(f"{row[3]}|{row[5]}|{row[1]}".encode("utf-8")).hexdigest()
                seen_prompt_hash.setdefault(p_hash, n)
                rows.append(row)
                if s.get("line") is not None:
                    beats.append({"name": n, "kind": kind, "line": str(s["line"]), "cue": s.get("cue"),
                                  "archetype": s.get("archetype"), "size": s.get("size")})
            continue

        if kind == "layer":
            n = s["name"]
            p = layer_prompt(s, style, world, transparent=shot_trans, style_name=style_name)
            ar = s.get("aspect", "16:9")
            out_kind = "bg" if s["depth"] == "sky" else "prop"
            seen_name[n] = i
            p_hash = hashlib.sha256(f"{ar}||{p}".encode("utf-8")).hexdigest()
            seen_prompt_hash.setdefault(p_hash, n)
            rows.append((n, p, out_kind, ar, "", "", shot_think, shot_res, shot_trans and out_kind == "prop"))
            continue

        parts = ""
        if kind == "sheet":
            r_, c_, aspect = GRIDS[len(s["items"])]
            parts = ",".join(it["name"] for it in s["items"]) + f"|{r_}x{c_}"
        else:
            aspect = s.get("aspect", "1:1" if kind == "asset" else spec.get("aspect", "16:9"))

        if s["name"] in seen_name:
            new_name = f"{s['name']}_{i + 1}"
            print(f"  ↻ duplicate shot name {s['name']!r} -> {new_name!r} (SHOTS.json updated so the edit uses the same name)")
            s["name"] = spec["shots"][i]["name"] = new_name
            renamed += 1

        prompt = build(s, style, world, i, transparent=shot_trans, style_name=style_name)
        ref = str(s.get("ref") or "").strip()
        # Hash clean prompt WITHOUT per-row `#name` poisoning so twin deduplication works cleanly!
        p_hash = hashlib.sha256(f"{aspect}|{ref}|{prompt}".encode("utf-8")).hexdigest()
        if p_hash in seen_prompt_hash:
            print(f"  ↻ twin prompt {s['name']!r} matches {seen_prompt_hash[p_hash]!r} (will reuse/copy without re-generating)")
        else:
            seen_prompt_hash[p_hash] = s["name"]

        seen_name[s["name"]] = i
        out_kind = {"asset": "prop", "video": "video", "sheet": "sheet"}.get(kind, "bg")
        is_trans_row = shot_trans and out_kind in ("prop", "sheet")
        rows.append((s["name"], prompt, out_kind, aspect, parts, ref, shot_think, shot_res, is_trans_row))
        if s.get("line") is not None:
            beats.append({
                "name": s["name"], "kind": kind, "line": str(s["line"]), "cue": s.get("cue"),
                "archetype": s.get("archetype"), "size": s.get("size"),
            })

    if bad:
        sys.exit(f"{bad} shot(s) rejected -- fix them; vague or malformed shots make generic or broken images.")
    print(f"✓ {len(rows)} shots valid")
    if a.check:
        return

    if renamed:
        with open(a.shots, "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=1)

    with open(a.out, "w", encoding="utf-8") as f:
        f.write("id\tname\tprompt\tkind\taspect_ratio\tparts\tref\tthinking_level\tresolution\ttransparent\n")
        for n, p, k, ar, parts, ref, think, res, trans in rows:
            cells = [
                _tsv_cell(n),
                _tsv_cell(n),
                _tsv_cell(p),
                _tsv_cell(k),
                _tsv_cell(ar),
                _tsv_cell(parts),
                _tsv_cell(ref),
                _tsv_cell(think),
                _tsv_cell(res),
                "true" if trans else "false",
            ]
            f.write("\t".join(cells) + "\n")

    with open("PROMPTS.md", "w", encoding="utf-8") as f:
        f.write(f"# Prompt sheet ({spec.get('style')}, {spec.get('aspect', '16:9')})\n\n")
        for n, p, k, ar, parts, ref, think, res, trans in rows:
            meta = [f"{n}", k, ar, res, f"thinking:{think}"]
            if trans:
                meta.append("transparent")
            if parts:
                meta.append(f"parts: {parts}")
            if ref:
                meta.append(f"reference: {ref}")
            f.write(f"## {'  ·  '.join(meta)}\n\n{p}\n\n")

    n_sheet_parts = sum(len(r[4].split("|")[0].split(",")) for r in rows if r[4])
    print(
        f"Flow prompts: {len(rows)} -> assets: {sum(1 for r in rows if r[2] == 'bg')} scenes, "
        f"{sum(1 for r in rows if r[2] == 'prop') + n_sheet_parts} cut-outs ({n_sheet_parts} from sheets), "
        f"{sum(1 for r in rows if r[2] == 'video')} videos"
    )
    if beats:
        with open("BEATS.json", "w", encoding="utf-8") as bf:
            json.dump(beats, bf, ensure_ascii=False, indent=1)
    print(f"wrote {a.out} and PROMPTS.md" + (" and BEATS.json (line/cue per image, for the edit)" if beats else ""))


if __name__ == "__main__":
    main()
