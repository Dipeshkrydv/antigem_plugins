# -*- coding: utf-8 -*-
"""3D Body & Medical Anatomy — smooth X-ray sculpted humans, pulsing 3D organs, and enclosed bloodstream worlds.

IDENTITY (Zero Empty Space · Smooth Anatomical 3D)
  Built for viral 3D human body, medical mystery, biology, and science Shorts/Reels. Features a smooth
  sculpted anatomical 3D human figure with translucent glowing cyan X-ray mode revealing a live beating
  3D heart, breathing translucent lungs, glowing ribcage/spine, and pulsing brain inside a 360-degree
  enclosed glowing organic bloodstream vessel tunnel (`anatomy_tunnel`) packed with flowing red blood
  cells, oxygen spheres, and clinical holographic stages. Zero Roblox blockiness, zero blank backgrounds.

VISUAL GRAMMAR
  * Sets: `anatomy_tunnel` (360° arterial vessel with flowing RBCs), `clinic` (medical scan room)
  * Cast: `anatomical` (smooth sculpted translucent X-ray human), `doctor` (smooth sculpted physician)
  * Props: `heart_3d` (72 BPM double-beat), `lungs_3d` (breathing), `brain_3d`, `dna_helix`, `pill_capsule_3d`, `synapse_3d`
  * Boom Cameras: `boom-portal-push`, `boom-orbit-360`, `boom-slam-in`, `boom-crane-swoop`, `boom-dolly-vertigo`

AVOID
  blocky toy characters, empty black voids, flat 2D medical clipart, static frozen organs.
"""

NAME = "anatomy_3d"
LABEL = "3D Body & Medical Anatomy"
ALIASES = ["anatomy", "medical_3d", "body_3d", "clinic_explainer", "biology_3d", "xray_3d", "health_3d"]

PALETTE = {
    "canvas":  {"hex": "#4A0919", "use": "deep translucent crimson vascular interior wrapping 360 degrees"},
    "ink":     {"hex": "#F8FAFC", "use": "crisp sterile medical white callouts and captions"},
    "muted":   {"hex": "#93C5FD", "use": "translucent icy cyan X-ray silhouette shell"},
    "accent1": {"hex": "#FF2442", "use": "living crimson arterial pulse, beating heart, and blood cells"},
    "accent2": {"hex": "#38BDF8", "use": "holographic medical scan blue, bio-stage rim, and oxygen glow"},
    "accent3": {"hex": "#FACC15", "use": "key physiological stat emphasis and neurotransmitter spark"},
    "rule":    "rich crimson-vs-cyan subsurface contrast, zero empty dark space, continuous organic motion",
}

TYPE = {
    "title": "display",
    "label": "editorial",
    "number": "display",
    "caption": "caption",
    "max_words": {"title": 4, "label": 3, "keyword": 3},
    "boxes": ["title", "statCounter", "pointerArrow", "alertTicker"],
}

MOTION = {
    "entrances": ["xray_fade", "vascular_rush", "organ_pulse"],
    "camera": ["boom-portal-push", "boom-orbit-360", "boom-slam-in", "boom-crane-swoop", "boom-dolly-vertigo", "boom-rocket-pullback"],
    "transitions": ["zoomthrough", "whip", "flash"],
    "never": ["static locked camera", "blocky avatars", "blank background space"],
}

STYLE = {
    "look": {
        "rig": "sculpted",
        "mood": "studio_dark",
        "caption_mode": "word",
        "caption_color": "#FFFFFF",
        "highlight_color": "#FF4D6D",
        "grade": "eq=contrast=1.08:saturation=1.14",
        "vignette": 0.22,
        "letterbox": 0.0,
        "transition": "zoomthrough",
        "camera": "boom-portal-push",
    },
    "prompt": {
        "lock": "photorealistic stylized 3D medical anatomy cutaway inside a richly detailed glowing crimson bloodstream tunnel filled with flowing biconcave red blood cells, smooth translucent cyan X-ray human torso showing glowing anatomical organs, clinical macro depth of field, zero empty space",
        "clarity": "razor-sharp foreground anatomical hero organ illuminated by cool cyan diagnostic rim light",
        "medium": "high-precision procedural 3D PBR medical CGI with translucent subsurface scattering shaders",
        "lighting": "warm crimson vascular bounce light paired with cool surgical cyan rim highlights and volumetric glow",
        "palette": "vascular crimson #FF2442, translucent X-ray cyan #38BDF8, bone white #F8FAFC, arterial deep red #4A0919",
        "camera": {"shot": "medium", "angle": "eye", "lens": "50mm", "movement": "boom-portal-push"},
        "mood": "fascinating, visceral, scientific, high-retention, crystal-clear",
        "quality": "clean smooth anatomical sculpting, realistic cardiac pulse timing, packed depth layers",
        "negative": "no blocky toy limbs, no blank black void, no gore clutter, no watermark",
        "asset_medium": "smooth sculpted 3D human anatomy rig, pulsing 3D heart/lungs/brain/DNA/capsule props, enclosed 360-degree vascular tunnel",
    },
}

RECIPES = {
    "anatomy_hook": {
        "use_for": ["hook"],
        "layout": "xray_tunnel_push",
        "shot": {
            "set": "anatomy_tunnel", "mood": "studio_dark",
            "cast": {"body": {"preset": "anatomical", "spot": "front"}},
            "props": [{"type": "heart_3d", "at": [2.2, 0.2, 2.0]}],
            "camera": {"on": "body", "shot": "full", "angle": "eye", "move": "boom-portal-push"},
            "fx": [{"alertTicker": "INSIDE THE HUMAN BODY", "at": 0.05}],
        },
    },
    "organ_stat": {
        "use_for": ["number", "fact"],
        "layout": "beating_heart_orbit",
        "shot": {
            "set": "anatomy_tunnel", "mood": "studio_dark",
            "cast": {"body": {"preset": "anatomical", "spot": "left"}},
            "props": [{"type": "heart_3d", "at": [1.8, 0.4, 1.5]}, {"type": "giant_numeral", "at": [-2.2, 0, -2.5], "text": "100,000x", "color": "#ff4d6d", "bg": "#0f172a"}],
            "camera": {"on": "body", "shot": "full", "move": "boom-orbit-360"},
            "fx": [{"statCounter": {"to": 100000, "suffix": "/DAY", "label": "HEARTBEATS"}, "at": 0.1}],
        },
    },
    "organ_compare": {
        "use_for": ["compare"],
        "layout": "lungs_vs_capsule",
        "shot": {
            "set": "anatomy_tunnel", "mood": "studio_dark",
            "cast": {"body": {"preset": "anatomical", "spot": "center"}},
            "props": [{"type": "lungs_3d", "at": [-2.6, 0.3, 1.2]}, {"type": "pill_capsule_3d", "at": [2.6, 0.3, 1.2]}],
            "camera": {"on": "body", "shot": "full", "move": "boom-crane-swoop"},
            "fx": [],
        },
    },
    "dna_revelation": {
        "use_for": ["revelation", "climax"],
        "layout": "dna_vertigo_zoom",
        "shot": {
            "set": "anatomy_tunnel", "mood": "studio_dark",
            "cast": {"doc": {"preset": "doctor", "spot": "left", "face": "surprised"}},
            "props": [{"type": "dna_helix", "at": [1.8, 0, 1.6]}],
            "camera": {"on": "doc", "shot": "medium", "move": "boom-dolly-vertigo"},
            "fx": [{"shockwave": True, "on": "doc", "at": 0.1}],
        },
    },
    "clinic_explain": {
        "use_for": ["quote", "person"],
        "layout": "sculpted_doctor_brief",
        "shot": {
            "set": "clinic", "mood": "day",
            "cast": {"doc": {"preset": "doctor", "spot": "center", "face": "smile", "do": [{"do": "talk", "at": 0}]}},
            "props": [{"type": "brain_3d", "at": [2.2, 0.2, 1.0]}],
            "camera": {"on": "doc", "shot": "medium", "move": "boom-slam-in"},
            "fx": [],
        },
    },
    "anatomy_outro": {
        "use_for": ["outro"],
        "layout": "vascular_pullback",
        "shot": {
            "set": "anatomy_tunnel", "mood": "studio_dark",
            "cast": {"body": {"preset": "anatomical", "spot": "center"}},
            "props": [{"type": "heart_3d", "at": [0, 0.4, -2.5]}],
            "camera": {"on": "body", "shot": "full", "move": "boom-rocket-pullback"},
            "fx": [],
        },
    },
}

BEAT_S = 1.15
MIX = {"scene": 0.50, "asset": 0.35, "reuse": 0.08, "text": 0.07}
MENU = {
    "scene": ["360-degree glowing organic bloodstream vessel tunnel", "bright modern medical diagnostic clinic"],
    "asset": ["smooth sculpted translucent X-ray human", "72 BPM pulsing 3D heart", "breathing 3D lungs", "glowing DNA double helix", "medical capsule with micro-granules"],
}
ACCENTS = ["crimson arterial pulse", "translucent cyan X-ray rim", "flowing red blood cells"]
DESIGN = __doc__
