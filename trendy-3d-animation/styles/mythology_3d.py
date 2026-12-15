# -*- coding: utf-8 -*-
"""3D Epic Mythology & Sacred Realms — golden temples, cosmic mandalas, divine halos & majestic boom cranes.

IDENTITY (Upgraded Full 3D Mythology & Devotional Cinema Studio)
  Breathtaking golden-hour and celestial 3D mythology storytelling for Indian epics, Shri Krishna,
  Radha Rani, Vrindavan, Mahabharata, Ramayana, Shiva, and ancient parables! Staged inside our
  custom carved-sandstone golden temple courtyard (`mythology_temple` with 8 ornate pillars, lotus
  water pools, glowing brass diya lamps, sanctum halo, and live drifting fireflies) AND deep celestial
  `cosmic_realm` (glowing sacred mandala floor + 3 counter-rotating golden cosmic rings). Stylized
  `chibi` deities, sages, warriors, and devotees (`deity`, `sage`, `warrior`, `devotee`) with golden
  `mukut` crowns, peacock feathers, glowing halos, spinning `sacred_chakra`, and blooming `divine_lotus`
  shot with awe-inspiring `boom-god-reveal` and `boom-orbit-360` cinema cranes!

VISUAL GRAMMAR
  * Sets: `mythology_temple` (golden courtyard + lotus pools + fireflies), `cosmic_realm` (celestial mandala)
  * Rig: `chibi` with golden `mukut` + peacock feather, glowing halo ring, saffron `angavastram` scarf
  * Props: `sacred_chakra` (spinning glowing Sudarshana/mandala chakra), `divine_lotus`, `diya_lamp`
  * Lighting Moods: `divine` (ethereal saffron-gold volumetric bloom) & `sunset`
  * Boom Cameras: `boom-god-reveal`, `boom-crane-swoop`, `boom-orbit-360`, `boom-low-hero`, `boom-rocket-pullback`

AVOID
  disrespectful slapstick memes, glitch strobes, crime redaction bars, modern office props.
"""

NAME = "mythology_3d"
LABEL = "3D Epic Mythology & Sacred Realms"
ALIASES = ["toon_mythology", "mythology", "devotional_3d", "krishna_3d", "chibi_3d", "epic_3d"]

PALETTE = {
    "canvas":  {"hex": "#FDF3E1", "use": "warm divine sunlight and sacred cream highlights"},
    "ink":     {"hex": "#231915", "use": "carved temple shadow depth and clean caption stroke"},
    "muted":   {"hex": "#D4A36A", "use": "carved golden temple sandstone and courtyard stone"},
    "accent1": {"hex": "#D9531E", "use": "sacred saffron-vermilion robes and divine energy"},
    "accent2": {"hex": "#FFD700", "use": "radiant divine gold: halos, chakra, crowns, fireflies"},
    "accent3": {"hex": "#1B9AAA", "use": "peacock-teal lotus waters and celestial aura"},
    "rule":    "radiant golden bloom, sacred saffron & peacock-teal richness, zero harsh neon or modern clutter",
}

TYPE = {
    "title": "vintage",
    "label": "serif",
    "number": "vintage",
    "caption": "caption",
    "max_words": {"title": 5, "label": 4, "keyword": 3},
    "boxes": ["title", "sign", "say"],
}

MOTION = {
    "entrances": ["divine_rise", "golden_bloom", "lotus_emerge"],
    "camera": ["boom-god-reveal", "boom-crane-swoop", "boom-orbit-360", "boom-low-hero", "boom-rocket-pullback", "boom-spiral-dive"],
    "transitions": ["fade", "zoomthrough", "cut"],
    "never": ["slapstick glitch strobe", "crime redaction bars", "modern smartphones"],
}

STYLE = {
    "look": {
        "rig": "chibi",
        "mood": "divine",
        "caption_mode": "word",
        "caption_color": "#FDF3E1",
        "highlight_color": "#FFD700",
        "grade": "eq=contrast=1.06:saturation=1.14:gamma=1.03",
        "vignette": 0.24,
        "letterbox": 0.035,
        "transition": "fade",
        "camera": "boom-god-reveal",
    },
    "prompt": {
        "lock": "epic stylized 3D mythology courtyard bathed in radiant golden divine sunlight, ornate carved sandstone temple pillars, shimmering turquoise lotus water pools, flickering brass diya oil lamps, floating golden fireflies, stylized 3D chibi deity with golden crown and glowing celestial halo, sweeping cinema crane camera",
        "clarity": "majestic symmetrical sacred framing with warm sky breathability and radiant golden rim light",
        "medium": "stylized 3D Three.js PBR golden mythology cinema render with ethereal bloom",
        "lighting": "warm saffron-gold directional sunlight, glowing brass diya practical lights, soft celestial backlight halo",
        "palette": "divine gold #FFD700, sacred saffron #D9531E, sandstone #D4A36A, peacock teal #1B9AAA, cosmic indigo #1D1145",
        "camera": {"shot": "wide", "angle": "low", "lens": "35mm", "movement": "boom-god-reveal"},
        "mood": "awe-inspiring, sacred, mythic, emotional, transcendent",
        "quality": "luminous golden bloom, clean ornate silhouettes, majestic fluid boom crane motion",
        "negative": "no chaotic memes, no cyberpunk glitch, no modern gadgets, no distorted hands, no watermark",
        "asset_medium": "3D carved sandstone temple courtyard, cosmic mandala universe, spinning golden chakra, blooming 3D lotus, flickering diyas",
    },
}

RECIPES = {
    "divine_hook": {
        "use_for": ["hook"],
        "layout": "temple_god_reveal",
        "shot": {
            "set": "mythology_temple", "mood": "divine",
            "cast": {"deity": {"preset": "deity", "spot": "center", "face": "smile", "do": [{"do": "wave", "at": 0}]}},
            "props": [
                {"type": "sacred_chakra", "at": [0, 1.4, -3.5], "radius": 2.4},
                {"type": "divine_lotus", "at": [-3.2, .7, 1.8]},
                {"type": "diya_lamp", "at": [3.2, .7, 2.2]},
            ],
            "camera": {"on": "deity", "shot": "wide", "angle": "low", "move": "boom-god-reveal"},
            "fx": [{"sparkle": "deity", "at": 0.15}],
        },
    },
    "sacred_number": {
        "use_for": ["number", "fact"],
        "layout": "golden_era_stat",
        "shot": {
            "set": "mythology_temple", "mood": "divine",
            "cast": {"sage": {"preset": "sage", "spot": "left", "face": "happy", "do": [{"do": "point", "at": 0}]}},
            "props": [{"type": "giant_numeral", "at": [2.4, .7, -2.0], "text": "5,000 YRS", "color": "#ffd700", "bg": "#231915"}],
            "camera": {"on": "sage", "shot": "medium", "move": "boom-crane-swoop"},
            "fx": [],
        },
    },
    "dharma_compare": {
        "use_for": ["compare"],
        "layout": "courtyard_duel_orbit",
        "shot": {
            "set": "mythology_temple", "mood": "sunset",
            "cast": {
                "a": {"preset": "warrior", "spot": "left", "face": "angry"},
                "b": {"preset": "deity", "spot": "right", "face": "smile"},
            },
            "camera": {"on": ["a", "b"], "shot": "full", "move": "boom-pendulum"},
            "fx": [{"sparkle": "b", "at": 0.2}],
        },
    },
    "cosmic_climax": {
        "use_for": ["climax", "revelation"],
        "layout": "brahmanda_cosmic_orbit",
        "shot": {
            "set": "cosmic_realm", "mood": "divine",
            "cast": {"deity": {"preset": "deity", "spot": "center", "face": "proud", "do": [{"do": "float", "at": 0}]}},
            "props": [{"type": "sacred_chakra", "at": [0, 1.8, -3.2], "radius": 3.0, "speed": 3.0}],
            "camera": {"on": "deity", "shot": "wide", "angle": "low", "move": "boom-orbit-360"},
            "fx": [{"shockwave": True, "on": "deity", "at": 0.12}, {"sparkle": "deity", "at": 0.2}],
        },
    },
    "sacred_wisdom": {
        "use_for": ["quote"],
        "layout": "sanctum_close_push",
        "shot": {
            "set": "mythology_temple", "mood": "divine",
            "cast": {"sage": {"preset": "sage", "spot": "center", "face": "smile", "do": [{"do": "talk", "at": 0}]}},
            "props": [{"type": "divine_lotus", "at": [2.2, .7, 1.5]}],
            "camera": {"on": "sage", "shot": "medium", "move": "boom-low-hero"},
            "fx": [{"say": "DHARMA PROTECTS", "on": "sage", "at": 0.15}],
        },
    },
    "temple_outro": {
        "use_for": ["outro"],
        "layout": "celestial_pullback",
        "shot": {
            "set": "mythology_temple", "mood": "divine",
            "cast": {"deity": {"preset": "deity", "spot": "front", "face": "happy", "do": [{"do": "bow", "at": 0}]}},
            "props": [{"type": "diya_lamp", "at": [-2.8, .7, 3.0]}, {"type": "diya_lamp", "at": [2.8, .7, 3.0]}],
            "camera": {"on": "deity", "shot": "wide", "move": "boom-rocket-pullback"},
            "fx": [{"sparkle": "deity", "at": 0.1}],
        },
    },
}

BEAT_S = 1.25
MIX = {"scene": 0.55, "asset": 0.30, "reuse": 0.08, "text": 0.07}
MENU = {
    "scene": ["carved golden sandstone temple courtyard", "celestial cosmic mandala universe", "Vrindavan twilight lotus pool"],
    "asset": ["chibi deity/sage/warrior/devotee cast", "spinning sacred golden chakra", "blooming 3D lotus", "flickering brass diya lamps", "drifting golden fireflies"],
}
ACCENTS = ["divine golden halo bloom", "sacred saffron warmth", "peacock-teal lotus reflection"]
DESIGN = __doc__
