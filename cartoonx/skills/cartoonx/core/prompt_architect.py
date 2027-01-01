"""
Backend Subsystem 3: Creative Director Prompt Engine v3.4 + Anti-Dummy-Error Sanitizer.

Modeled on the 4-Section Video Prompt Builder framework (Shot-by-Shot Effects Timeline,
Master Effects Inventory, Effects Density Map, and Three-Act Energy Arc) engineered
specifically for Google Vids (`vids_*` MCP tools, Veo Native 24fps + 48kHz audio & 3-Slot Ingredients):

  1. 100% Voiceover-to-Visual Logical Alignment (`vo_visual_bridge` + concrete visual
     storytelling front-loaded in the first 350 chars where video/image models attend most)
  2. Technical Specificity over Vague Fluff: exact lenses (24mm/35mm/50mm/85mm/100mm),
     exact camera angles/roll degrees, exact speed percentages (~20-25% slow-motion,
     accelerating/decelerating speed ramps), and explicit Exit->Entry transition logic
  3. Contrast-Driven Effects Density: alternates HIGH / MEDIUM / LOW density across
     a calibrated Three-Act Energy Arc with explicit SIGNATURE VISUAL EFFECT hero beats
  4. Full-Body 3D Character Acting + Zero-Plastic Subsurface/Clay Tactile Consistency
     (`@STYLE_REF_01`, `@CHAR_XX`, `@LOC_XX`, 100% Keyframe-First Start-Frame Video Lock)
  5. Exports `plans/director_prompt_blueprint.md` (all 4 mandatory sections) alongside
     `plans/prompt_pack.json` and 4 High-CTR 16:9 Thumbnail prompts
"""

from __future__ import annotations

import gc
import re
import time
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from .niches import get_niche_bible, get_visual_style, is_photoreal_style

# ---------------------------------------------------------------------------
# Technical Camera & Staging Vocabulary (Zero Vague Adjectives)
# ---------------------------------------------------------------------------

LENS_AND_STAGING: Dict[str, Dict[str, str]] = {
    "aerial_establishing": {
        "lens": "24mm wide cinema lens, deep depth of field, high-altitude 35-degree downward vantage",
        "layers": "foreground drifting mist or rooftop edge, midground arterial period streets, background distant skyline",
        "camera_video": "slow continuous aerial glide pushing steadily forward across the horizon",
        "camera_image": "wide layered vista composed with clean negative space for lateral parallax glide",
        "speed_video": "100% steady real-time aerial glide",
        "transition_exit": "descends cleanly toward street level to bridge into the next interior or subject beat",
    },
    "medium_action": {
        "lens": "35mm documentary lens, eye-level perspective, crisp foreground-to-subject depth separation",
        "layers": "foreground architectural frame edge, midground full-body subject in purposeful physical motion, background period room depth",
        "camera_video": "steady eye-level lateral tracking shot moving in sync with the subject's stride",
        "camera_image": "rule-of-thirds medium framing with 12% margin for slow Steadicam push-in",
        "speed_video": "100% natural real-time motion",
        "transition_exit": "tracks past a dark foreground pillar to hand off smoothly to the next shot",
    },
    "object_insert": {
        "lens": "100mm macro insert lens, razor-thin shallow depth of field, oblique side light on paper and metal texture",
        "layers": "foreground crisp edge of focal artifact, midground tactile physical proof (abstract marks only, zero readable letters), background warm blurred desk bokeh",
        "camera_video": "in-camera rack focus pulling from blurred foreground edge onto the focal artifact with ultra-slow 5% push-in",
        "camera_image": "macro close-up framed slightly off-center for gentle optical tilt-down reveal",
        "speed_video": "slow deliberate macro push (~60% tempo) emphasizing tactile weight",
        "transition_exit": "racks focus out cleanly to match-cut into the subject reacting",
    },
    "ots_interaction": {
        "lens": "50mm cinema lens, over-the-shoulder two-shot framing, shallow background falloff",
        "layers": "foreground dark soft-focus shoulder of listener, midground facing character reacting with tense brow, background glass partition or corridor light",
        "camera_video": "subtle handheld breathing hold with 4% creeping dolly push toward the facing character's eyes",
        "camera_image": "over-the-shoulder two-shot framed on rule of thirds for calm breathing zoom",
        "speed_video": "100% real-time subtle micro-expression hold",
        "transition_exit": "holds eye-line tension for a sharp hard cut on the narrator's key word",
    },
    "illustrated_map": {
        "lens": "40mm overhead editorial camera, crisp architectural cartography lighting",
        "layers": "foreground dark desk edge, midground hand-illustrated 2.5D topographic route map with luminous amber connecting arcs (zero text labels), background textured parchment",
        "camera_video": "smooth overhead tracking glide tracing an illuminated route line from origin to target district",
        "camera_image": "layered 2.5D illustrated cartography composed for horizontal parallax pan",
        "speed_video": "measured continuous glide (100% steady pace)",
        "transition_exit": "zooms inward toward the destination pin to transition directly into that location",
    },
    "facial_closeup": {
        "lens": "85mm portrait cinema lens, tight eye-level framing, crisp catchlights in eyes, soft background falloff",
        "layers": "foreground faint drifting dust motes, midground intimate close-up of character absorbing the beat's emotional turn, background moody contrasting shadows",
        "camera_video": "measured slow dolly push-in capturing natural eye shift, subtle brow tension, and steady breathing",
        "camera_image": "authoritative 85mm close-up portrait anchored on upper-third eye line for gentle V-Zoom",
        "speed_video": "controlled ~75% heightened dramatic tempo",
        "transition_exit": "ends on a locked eye-line hold cutting cleanly to the consequence",
    },
    "wide_environment": {
        "lens": "28mm architectural wide lens, grounded human scale, strong atmospheric perspective",
        "layers": "foreground period columns or street railings, midground institutional facade or bustling hall, background moody weather sky",
        "camera_video": "smooth slow lateral dolly gliding across the architectural depth planes",
        "camera_image": "expansive multi-plane architectural illustration composed for gentle zoom-out reveal",
        "speed_video": "100% calm atmospheric pace",
        "transition_exit": "glides laterally across the building edge to motivate the next interior cut",
    },
    "top_down_desk": {
        "lens": "50mm bird's-eye 90-degree overhead lens, focused downward pool of warm banker-lamp light",
        "layers": "foreground hands entering frame edge, midground geometric layout of ledgers, currency stacks, or blueprints (zero readable words), background dark mahogany wood",
        "camera_video": "slow vertical descending crane push closing in on the focal evidence on the desk",
        "camera_image": "symmetric overhead flat-lay composition framed for slow vertical descent",
        "speed_video": "100% deliberate investigative pace",
        "transition_exit": "pushes cleanly into the central document to dissolve into the next era",
    },
    "layered_crowd": {
        "lens": "35mm documentary lens, deep multi-plane staging across foreground, midground, and background figures",
        "layers": "foreground silhouetted shoulders moving across edge, midground surging period crowd gesturing urgently, background civic hall pierced by angled shafts of light",
        "camera_video": "sweeping crane glide moving sideways through the surging crowd energy with subtle parallax separation",
        "camera_image": "deep multi-plane crowd illustration composed for smooth horizontal parallax pan",
        "speed_video": "speed ramp from 100% energetic motion decelerating to ~35% on the central focal figure",
        "transition_exit": "whip-glides across a passing silhouette into a tight reaction shot",
    },
    "portrait_office": {
        "lens": "85mm executive portrait lens, sculpted side key light and crisp rim separation",
        "layers": "foreground polished desk edge, midground chest-up subject in tailored period wardrobe, background frosted glass and warm tungsten lamp",
        "camera_video": "calm locked-off micro push-in as subject shifts posture and turns gaze decisively",
        "camera_image": "refined chest-up 3D animated character composition framed for subtle Smooth V-Zoom push-in",
        "speed_video": "100% composed real-time hold",
        "transition_exit": "clean deliberate cut into the documentary evidence",
    },
    "dutch_tension": {
        "lens": "28mm wide dramatic lens tilted 14 degrees on a clockwise Dutch axis, stark high-contrast key light",
        "layers": "foreground skewed architectural column, midground subject or crisis focal point off-balance in harsh shadow, background towering distorted ceiling or storm sky",
        "camera_video": "slow uneasy creeping dolly push while the horizon rolls an additional 5 degrees clockwise",
        "camera_image": "tilted 14-degree Dutch-angle illustration composed for tight slow V-Zoom",
        "speed_video": "tense ~40% decelerated slow-motion underscoring psychological pressure",
        "transition_exit": "exits with an abrupt directional light flash into a clean wide release",
    },
    "silhouette_metaphor": {
        "lens": "50mm cinema lens, stark backlit chiaroscuro and volumetric cone of warm projector light",
        "layers": "foreground dark ink silhouette frame, midground sweeping light beam illuminating a visual metaphor prop, background deep textured slate with generous negative space",
        "camera_video": "slow hypnotic push-in gliding through drifting dust inside the luminous cone of light",
        "camera_image": "high-contrast symbolic silhouette composition framed for calm centered push-in",
        "speed_video": "slow contemplative ~30% drift tempo",
        "transition_exit": "dissolves smoothly through the light beam into the real-world counterpart",
    },
    "whip_transition": {
        "lens": "24mm kinetic cinema lens, crisp center anchor with directional peripheral motion lines",
        "layers": "foreground streaking architectural pillar or passing vehicle, midground focal subject snapping sharp out of lateral momentum, background sweeping streetscape",
        "camera_video": "enters mid-whip-pan with directional motion blur, decelerates sharply onto the subject, then carries forward",
        "camera_image": "kinetic horizontal composition framed for brisk lateral parallax glide",
        "speed_video": "speed ramp (fast whip entry decelerating rapidly to 100% sharp lock)",
        "transition_exit": "whip-pans right-to-left with clean directional motion smear connecting seamlessly into Shot N+1",
    },
    "match_cut_detail": {
        "lens": "35mm precision lens, dead-center symmetric framing for geometric match-cut alignment",
        "layers": "foreground subtle circular frame edge, midground centered physical symbol (clock gear, vault dial, coin, scale, or pupil), background clean atmospheric depth",
        "camera_video": "centered rhythmic push-in locking focus on exact frame-center geometry",
        "camera_image": "dead-center symmetric geometric composition framed for smooth symmetrical push-in",
        "speed_video": "crisp accelerating push-in into the match-cut seam",
        "transition_exit": "geometric match-cut on the centered circular object directly into the next shot's matching shape",
    },
    "pan_wide": {
        "lens": "24mm wide widescreen lens, expansive horizontal street and architectural corridor with deep perspective",
        "layers": "foreground dark lampposts or shop awnings sliding smoothly across frame edge, midground full-body subject walking along horizontal avenue, background layered distant buildings",
        "camera_video": "smooth continuous horizontal lateral pan tracking steadily left-to-right across the wide corridor",
        "camera_image": "full-bleed 16:9 widescreen establishing composition with horizontal panning lane and layered parallax depth",
        "speed_video": "100% steady fluid tracking glide matching walking rhythm",
        "transition_exit": "glides past a foreground streetlamp or pillar into the tighter reaction shot",
    },
    "push_in": {
        "lens": "50mm-to-85mm cinema portrait lens, crisp eye-line catchlights and layered background falloff",
        "layers": "foreground clean air margin, midground expressive upper-torso subject centered in natural posture, background softly layered street cafes and windows",
        "camera_video": "steady forward dolly push-in closing smoothly toward the subject's eyes while background subtly blurs",
        "camera_image": "balanced 16:9 widescreen portrait-depth frame anchored on clear eyes built for smooth forward dolly push-in",
        "speed_video": "measured ~75% expressive forward glide underscoring psychological turn",
        "transition_exit": "locks onto the subject's eye focus before cutting cleanly into the listener's view",
    },
    "ots": {
        "lens": "50mm cinema lens, classic 16:9 over-the-shoulder two-plane spatial dialogue framing",
        "layers": "foreground soft-focus listener shoulder anchored on left third, midground facing expressive speaker on right third, background sunlit street depth and park greenery",
        "camera_video": "gentle Steadicam breathing drift behind the foreground shoulder tracking slowly toward the facing speaker",
        "camera_image": "16:9 over-the-shoulder two-plane composition framing listener foreground silhouette against active midground reaction",
        "speed_video": "100% calm conversational tracking hold",
        "transition_exit": "carries eye-line momentum smoothly across the axis into a dynamic reaction swing",
    },
    "whip_pan": {
        "lens": "28mm kinetic cinema lens, crisp central posture with clean horizontal whip-pan air room",
        "layers": "foreground dynamic gesture or lifted arm, midground startled or expressive reaction across open frame width, background crisp receding facades",
        "camera_video": "brisk horizontal whip-pan tracking swing snapping cleanly onto the startled subject's expression",
        "camera_image": "energetic 16:9 horizontal reaction composition with open whip-pan lead space and directional posture momentum",
        "speed_video": "fast whip entry decelerating cleanly to 100% sharp emotional lock",
        "transition_exit": "whip-swings laterally across the frame into the lateral chase or movement shot",
    },
    "side_tracking": {
        "lens": "35mm widescreen tracking lens, continuous parallel lateral runway parallel to storefront facades",
        "layers": "foreground passing awnings or wrought-iron posts, midground lateral side-profile figure striding briskly left-to-right, background richly detailed shopfronts",
        "camera_video": "continuous parallel side-tracking dolly moving briskly left-to-right matching the subject's lateral pace",
        "camera_image": "16:9 lateral side-profile tracking composition along continuous storefront facades with distinct foreground-to-background parallax lanes",
        "speed_video": "100% energetic parallel dolly tracking stride",
        "transition_exit": "tracks seamlessly past an architectural edge into a winding alley glide",
    },
    "scurve_tracking": {
        "lens": "28mm Steadicam corridor lens, deep sinuous S-curve leading lines winding through cobblestone walls",
        "layers": "foreground curved curb stones, midground winding S-shaped cobblestone alley/corridor drawing the eye forward, background warm sunlit arch around the bend",
        "camera_video": "fluid S-curve Steadicam tracking glide flowing smoothly forward around the winding street bend",
        "camera_image": "16:9 winding S-curve architectural alley composition guiding depth smoothly around bending walls for forward tracking",
        "speed_video": "smooth continuous curved Steadicam glide (~90% tempo)",
        "transition_exit": "rounds the alley bend cleanly to tilt upward at steep stairs ahead",
    },
    "low_angle": {
        "lens": "24mm wide worm's-eye low-angle lens looking ~30 degrees upward past stone steps",
        "layers": "foreground ascending stone steps at bottom edge, midground towering figures poised near top balustrade, background dramatic backlit facades and sky",
        "camera_video": "slow upward low-angle tracking crane climbing smoothly along the stone staircase toward elevated subjects",
        "camera_image": "dramatic 16:9 low-angle upward perspective looking past wide stone steps toward elevated figures and bright sky",
        "speed_video": "deliberate upward ascent (~80% weight) building vertical scale",
        "transition_exit": "crests the top step cleanly into first-person forward movement",
    },
    "pov": {
        "lens": "24mm subjective first-person eye-level lens capturing active foreground hands along a park pathway",
        "layers": "foreground dark silhouetted hands/coat sleeves entering from bottom-left and bottom-right corners reaching forward, midground focal path or departing figure, background trees and fountain light",
        "camera_video": "natural eye-level handheld POV tracking walk gliding smoothly forward past reaching foreground hands",
        "camera_image": "16:9 subjective first-person POV composition with foreground sleeves/hands reaching down a sunlit pathway toward focal subject",
        "speed_video": "100% immersive forward first-person tracking momentum",
        "transition_exit": "reaches forward cleanly to widen into a revealing plaza confrontation",
    },
    "push_out": {
        "lens": "35mm reveal cinema lens opening wide from intimate center interaction onto surrounding plaza",
        "layers": "foreground central standing confrontation or reflective couple near lower center, midground fountain rim and square paving, background broad sky and civic facade",
        "camera_video": "measured backward tracking pull-out revealing the surrounding plaza architecture and spatial distance",
        "camera_image": "16:9 central confrontation framed with generous perimeter architecture designed for smooth camera pull-out reveal",
        "speed_video": "100% calm revealing backward glide",
        "transition_exit": "pulls steadily wider into an axial reverse-tracking boulevard lead",
    },
    "reverse_tracking": {
        "lens": "35mm front-facing Steadicam tracking lens gliding backward ahead of advancing subject",
        "layers": "foreground clear pathway space ahead of stepping feet, midground front-facing subject(s) walking toward lens, background symmetrical boulevard trees and receding street",
        "camera_video": "smooth reverse-tracking Steadicam glide rolling straight backward while staying ahead of the walking subject",
        "camera_image": "symmetrical 16:9 receding tree-lined boulevard framing advancing subject head-on for backward lead tracking",
        "speed_video": "100% steady front-facing reverse Steadicam pace",
        "transition_exit": "glides smoothly back into an intimate balanced two-shot dialogue pause",
    },
    "two_shot": {
        "lens": "50mm balanced horizontal widescreen two-shot lens holding dual character profiles on thirds",
        "layers": "foreground soft leaves or ambient rim edges, midground two characters positioned across left and right thirds in expressive connection, background luminous airy sky/interior",
        "camera_video": "subtle floating horizontal dolly arc keeping both characters balanced in quiet conversational equilibrium",
        "camera_image": "balanced 16:9 widescreen two-shot holding clean horizontal eye-line tension across atmospheric negative space",
        "speed_video": "calm ~85% intimate conversational float",
        "transition_exit": "drifts softly outward into an elevated crane reveal overlooking the whole horizon",
    },
    "crane_out": {
        "lens": "24mm sweeping elevated crane lens overlooking riverside promenade and distant city skyline",
        "layers": "foreground overhanging blossoms or architectural canopy framing top edge, midground subject(s) resting on bench or terrace overlook, background winding river, bridges, and misty cityscape",
        "camera_video": "graceful elevated crane ascent gliding upward and outward beneath foreground canopy to unveil the sweeping skyline",
        "camera_image": "expansive 16:9 elevated vista anchored by foreground canopy blossoms, bench overlooking winding river, bridges, and horizon",
        "speed_video": "smooth sweeping ~80% orchestral crane ascent",
        "transition_exit": "ascends gently into reflective atmospheric resolution and clean fade",
    },
}

TRACKING_ANGLE_NOTES: Dict[str, str] = {
    "pan_wide": "wide 16:9 lateral panning corridor across layered street architecture",
    "push_in": "forward dolly push-in composition anchored cleanly on expressive eyes",
    "ots": "over-the-shoulder two-plane dialogue angle past foreground listener onto speaker",
    "whip_pan": "dynamic horizontal whip-pan reaction composition across open wide lead room",
    "side_tracking": "parallel lateral side-tracking profile moving briskly left-to-right along facades",
    "scurve_tracking": "curved winding S-shape street tracking perspective with deep vanishing lines",
    "low_angle": "dramatic low-angle upward vantage ascending stone steps toward towering figures",
    "pov": "subjective first-person POV framing with foreground arms reaching forward along the path",
    "push_out": "central confrontation staged inside broad civic square for backward camera pull-out reveal",
    "reverse_tracking": "front-facing reverse-tracking boulevard angle ahead of walking figure",
    "two_shot": "balanced 16:9 widescreen two-shot across left and right thirds",
    "crane_out": "elevated crane overlook ascending past foreground blossoms above river and bridges",
}

# ---------------------------------------------------------------------------
# Named Optical / Motion Effects Palette (Seedance / Video Prompt Builder Style)
# ---------------------------------------------------------------------------

EFFECT_PALETTE: Dict[str, Dict[str, str]] = {
    "speed_ramp_decel": {
        "name": "Speed ramp (deceleration) + directional motion blur",
        "role": "Throws the viewer directly into the hook or turning point, decelerating from kinetic blur into sharp focus",
        "visual_cue": "enters with subtle camera glide and settles gently into crisp 3D optical clarity",
        "density": "HIGH",
    },
    "whip_pan_exit": {
        "name": "Whip pan exit transition (right-to-left)",
        "role": "Connects escalating narrative beats without a dead cut using directional lateral motion smear",
        "visual_cue": "tracks subject cleanly then whips briskly right-to-left with directional motion blur at the beat's end",
        "density": "HIGH",
    },
    "rack_focus": {
        "name": "Focus pull (in-camera rack focus)",
        "role": "Guides the viewer's eye from foreground context to the exact physical evidence mentioned in the voiceover",
        "visual_cue": "optical depth-of-field rack focus shifting cleanly from soft foreground silhouette onto crisp focal detail",
        "density": "MEDIUM",
    },
    "deep_slow_mo": {
        "name": "Deep slow-motion (~25% speed)",
        "role": "Suspends peak physical action or emotional realization so every micro-movement lands with weight",
        "visual_cue": "rendered at approximately 25% slow-motion speed highlighting fabric momentum, falling particles, and facial tension",
        "density": "MEDIUM",
    },
    "dutch_roll": {
        "name": "Dynamic Dutch roll (~15-degree clockwise tilt)",
        "role": "Visualizes systemic imbalance, hidden deception, or rising psychological dread during an exposé",
        "visual_cue": "frame rotates smoothly clockwise by approximately 15 degrees during the dolly push to amplify unease",
        "density": "HIGH",
    },
    "light_bloom_entry": {
        "name": "Optical light bloom flash (entry) + scale push-in",
        "role": "Marks a dramatic revelation or major chapter pivot with an overexposed warm highlight flare settling clean",
        "visual_cue": "emerges through a brief warm highlight bloom into a crisp, assertive push-in on the focal subject",
        "density": "HIGH",
    },
    "time_slice_clone": {
        "name": "Multi-exposure time-slice motion trail (SIGNATURE VISUAL EFFECT)",
        "role": "Signature hero visual showing rapid escalation, compounding repetition, or multi-stage movement in one frame",
        "visual_cue": "graceful stylized 3D motion-blur trails trace the subject's expressive arc across the scene",
        "density": "HIGH",
    },
    "match_cut_symmetry": {
        "name": "Geometric match-cut push-in",
        "role": "Links cause and effect across time or location by locking two distinct objects onto exact frame center",
        "visual_cue": "dead-center symmetric push-in aligning the focal object cleanly for a geometric match-cut handoff",
        "density": "MEDIUM",
    },
    "clean_breathing_hold": {
        "name": "Clean optical breathing hold (low-density contrast)",
        "role": "Provides deliberate visual calm after high-density sequences so key voiceover lines land with authority",
        "visual_cue": "zero digital gimmicks — calm optical 4% breathing drift with crisp atmospheric light and subtle dust motes",
        "density": "LOW",
    },
    "parallax_glide": {
        "name": "Multi-plane 2.5D Steadicam parallax glide",
        "role": "Gives illustrated stills living cinematic depth so image beats blend seamlessly between hero video clips",
        "visual_cue": "smooth multi-plane Steadicam parallax arc separating foreground silhouettes from deep architectural midground",
        "density": "LOW",
    },
}

EMOTION_CUES = [
    (("shock", "shocked", "stunned", "gasp", "unbelievable", "jaw", "sudden", "twist", "चौंका", "हैरान", "दंग", "होश"), "sudden realization and shock, widened alarmed eyes, stiffened upright posture, dramatic key-light pop"),
    (("angry", "anger", "furious", "rage", "yell", "shout", "slam", "conflict", "गुस्सा", "भड़क", "नाराज़", "चीख"), "intense anger and confrontation, deeply furrowed brows, clenched jaw, leaning forward with tense hand gesture"),
    (("sad", "grief", "cry", "tears", "lonely", "heartbreak", "loss", "regret", "depressed", "दुखी", "रो", "अकेला", "टूटा", "अफसोस"), "heavy sorrow and quiet defeat, downcast glistening eyes, drooping shoulders, cool desaturated slate tone"),
    (("panic", "chaos", "crash", "collapse", "alarm", "raid", "crisis", "fear", "scared", "nervous", "gayab", "hila", "बर्बाद", "तबाह", "डर", "घबरा"), "urgent dread and high-stakes alarm, tense brows, guarded posture, stark shadowed contrast"),
    (("test", "experiment", "try", "challenge", "proof", "check", "analyze", "study", "परीक्षा", "टेस्ट", "जांच", "प्रयोग"), "intense analytical focus, squinting thoughtfully toward the test subject, leaning close over the experiment"),
    (("grow", "growth", "rise", "empire", "success", "victory", "proud", "smile", "happy", "crore", "billion", "power", "crown", "king", "जीत", "करोड़", "साम्राज्य", "बढ़", "खुश"), "confident upward momentum and breakthrough clarity, alert lifted chin, warm golden rim illumination"),
    (("secret", "hidden", "raaz", "mystery", "whisper", "midnight", "classified", "spy", "छिपा", "राज", "गुपचुप"), "quiet suspicion and covert tension, sideways guarded glance, nocturnal shadows"),
    (("betray", "scam", "fraud", "guilty", "arrest", "court", "prison", "fall", "tragedy", "धोखा", "घोटाला", "गिरफ्तार"), "heavy realization and impending downfall, clenched lips, cool desaturated slate shadows"),
    (("struggle", "humble", "childhood", "dream", "origin", "began", "started", "first", "बचपन", "शुरुआत", "गरीब"), "quiet resilience and grounded determination, steady eyes, warm nostalgic slant light"),
]

EMOTION_POSE_RULES: List[Tuple[Tuple[str, ...], str]] = [
    (("shock", "shocked", "stunned", "gasp", "realize", "twist", "चौंका", "हैरान", "दंग"), "widened shocked eyes, raised eyebrows, frozen pause mid-action reacting in disbelief"),
    (("angry", "anger", "furious", "rage", "argue", "slam", "गुस्सा", "भड़क", "नाराज़"), "tightly furrowed brows, intense glare, squared shoulders, tensed fist or pointed hand"),
    (("sad", "grief", "cry", "lonely", "fail", "lost", "regret", "दुखी", "रो", "अकेला", "हार"), "downcast heavy eyes, slightly slouched posture, hand resting slowly on table or brow in quiet sorrow"),
    (("fear", "scared", "panic", "anxious", "nervous", "डर", "घबरा"), "tense watchful eyes glancing sideways, hunched protective stance, stiff fingers"),
    (("happy", "joy", "proud", "win", "victory", "grow", "growth", "succeed", "खुश", "जीत", "मुस्कान"), "bright engaged eyes, subtle confident smile, upright energetic posture leaning into progress"),
    (("test", "experiment", "compare", "check", "think", "wonder", "question", "जांच", "टेस्ट", "सोच", "सवाल"), "focused leaning posture, raised analytical eyebrow, hand gesturing toward the visual evidence"),
]

# Banned hype / non-visual marketing adjectives (per claude video prompt builder/SKILL.md)
BANNED_HYPE_RE = re.compile(
    r"\b(stunning|breathtaking|jaw[- ]dropping|mind[- ]blowing|cinematic masterpiece|masterpiece|ultra[- ]epic|epic|awesome|amazing|incredible|beautifully rendered)\b",
    re.IGNORECASE,
)

RECYCLED_FILLER_RE = re.compile(
    r"alternate angle\s*#?\d*|shifted lighting\s*&\s*framing|variation\s*#?\d+|\[DESCRIBE EXACT",
    re.IGNORECASE,
)

STRICT_NEGATIVE_GUARDS = (
    "STRICTLY NO text, NO letters, NO numbers, NO watermarks, NO logos, NO subtitles; "
    "NEVER flat 2D illustration, NEVER live-action photograph, NEVER cheap glossy plastic toy sheen, "
    "NEVER split screen, NEVER multi-panel collage, NEVER deformed hands"
)

PHOTOREAL_NEGATIVE_GUARDS = (
    "STRICTLY NO text, NO letters, NO numbers, NO watermarks, NO logos, NO subtitles; "
    "NEVER 2D cartoon, NEVER anime, NEVER cheap glossy plastic toy sheen, "
    "NEVER split screen, NEVER multi-panel turnaround collage, NEVER deformed hands"
)

STYLE_NEGATIVE_GUARDS: Dict[str, str] = {
    "pixar_3d_cartoon": STRICT_NEGATIVE_GUARDS + ", NEVER uncanny valley realism",
    "clay_stop_motion_3d": STRICT_NEGATIVE_GUARDS + ", NEVER shiny wet digital CGI",
    "miniature_storybook_3d": STRICT_NEGATIVE_GUARDS + ", NEVER gritty dark noir shadows",
    "cinematic_3d_doc": STRICT_NEGATIVE_GUARDS + ", NEVER chibi or slapstick exaggeration",
    "painterly_3d_arcane": STRICT_NEGATIVE_GUARDS + ", NEVER smooth sterile plastic shading",
    "anime_3d_cel": STRICT_NEGATIVE_GUARDS + ", NEVER flat Western clip-art",
    "noir_3d_thriller": STRICT_NEGATIVE_GUARDS + ", NEVER bright saturated cartoon flat fills",
    "diorama_editorial_3d": STRICT_NEGATIVE_GUARDS + ", NEVER cluttered photorealistic backgrounds",
    "minimal_3d_clay_edu": STRICT_NEGATIVE_GUARDS + ", NEVER noisy high-gloss textures",
    "photoreal_3d_commercial": PHOTOREAL_NEGATIVE_GUARDS,
}

STYLE_REF_CLAUSES: Dict[str, str] = {
    "pixar_3d_cartoon": "anchored to @STYLE_REF_01 for uniform 3D feature subsurface skin, eyes, hair, and exact palette",
    "clay_stop_motion_3d": "anchored to @STYLE_REF_01 for uniform matte clay thumbprints, knit wool weave, and miniature scale",
    "miniature_storybook_3d": "anchored to @STYLE_REF_01 for uniform sunlit miniature 3D diorama textures and exact palette",
    "cinematic_3d_doc": "anchored to @STYLE_REF_01 for uniform grounded matte 3D PBR shading, proportions, and palette",
    "painterly_3d_arcane": "anchored to @STYLE_REF_01 for uniform painterly 3D gouache brushwork and rim lighting",
    "anime_3d_cel": "anchored to @STYLE_REF_01 for uniform 3D anime cel-shaded edge lines and volumetric sky glow",
    "noir_3d_thriller": "anchored to @STYLE_REF_01 for uniform chiaroscuro noir 3D contrast, fog, and palette",
    "diorama_editorial_3d": "anchored to @STYLE_REF_01 for uniform tactile cardstock 3D diorama scale and spot accents",
    "minimal_3d_clay_edu": "anchored to @STYLE_REF_01 for uniform unglazed matte plaster 3D shading and ivory studio GI",
    "photoreal_3d_commercial": "anchored to @STYLE_REF_01 for uniform photorealistic 3D PBR materials, lens optics, and lighting",
}

def _style_negative_guards(style_key: str, custom_style: str = "") -> str:
    if is_photoreal_style(style_key, custom_style):
        return PHOTOREAL_NEGATIVE_GUARDS
    return STYLE_NEGATIVE_GUARDS.get(style_key, STRICT_NEGATIVE_GUARDS)


def _style_ref_clause(style_key: str, custom_style: str = "") -> str:
    if is_photoreal_style(style_key, custom_style):
        return STYLE_REF_CLAUSES["photoreal_3d_commercial"]
    return STYLE_REF_CLAUSES.get(style_key, STYLE_REF_CLAUSES["pixar_3d_cartoon"])

CONFLICTING_CAMERA_PAIRS = [
    ("zoom in", "zoom out"),
    ("push-in", "pull-back"),
    ("static camera", "tracking shot"),
    ("static camera", "dolly"),
]

# Rich Visual Storytelling & Metaphor Dictionary (English + Hindi/Hinglish)
# Translates concrete AND abstract voiceover concepts into explained visual scenes
VISUAL_STORYTELLING_LIBRARY: List[Tuple[Tuple[str, ...], str, str]] = [
    # (keywords, visual_scene_description, vo_visual_bridge)
    (("vault", "empty", "safe", "locker", "gold", "तिजोरी", "खाली", "सोना"),
     "heavy riveted steel bank vault door standing wide open revealing cavernous dark empty shelves while cold corridor light spills across bare concrete",
     "Shows the hollow vault directly visualizing missing reserves described in the narration"),
    (("auditor", "audit", "balance", "missing", "ledger", "account", "ऑडिट", "हिसाब", "खाता", "गड़बड़ी"),
     "thick leather-bound accounting ledgers opened beneath a green glass banker lamp as gloved hands slide a ruler across mismatched crimson ink column marks",
     "Depicts the physical ledger audit uncovering the financial discrepancy spoken in the voiceover"),
    (("cheque", "receipt", "bank receipt", "transfer", "routing", "bank", "चेक", "रसीद", "पर्ची", "बैंक"),
     "crisp numbered paper bank receipts sliding quietly across a dark polished mahogany counter between two shadowed silhouettes in hushed tungsten lamplight",
     "Visualizes the exact paper receipt routing mechanism explained by the narrator"),
    (("stock", "exchange", "trading", "sensex", "market", "floor", "traders", "surge", "rally", "शेयर", "बाजार", "सेंसेक्स"),
     "crowded period stock exchange trading ring buzzing with urgent brokers raising hands beneath tall slate ticker boards and drifting sunlit chalk dust",
     "Captures the frenzied market surge and crowd euphoria described in the narration"),
    (("compounding", "compound", "exponential", "snowball", "interest", "return", "कंपाउंडिंग", "ब्याज", "चक्रवृद्धि"),
     "single brass coin tipping a small line of dominoes that cascades into towering stacked columns of gleaming golden bars across a dark drafting table",
     "Uses a concrete physical chain-reaction metaphor to visually explain exponential compounding"),
    (("newspaper", "front-page", "journalist", "published", "press", "report", "media", "अखबार", "पत्रकार", "खबर"),
     "heavy iron printing-press rollers churning out fresh morning broadsheets while an investigative reporter leans intently over a lamp-lit proof desk",
     "Directly depicts the breaking press exposé narrated in this beat"),
    (("arrest", "cbi", "police", "court", "raid", "prison", "officers", "judge", "गिरफ्तार", "पुलिस", "छापा", "अदालत", "जेल"),
     "rain-slicked granite courthouse steps illuminated by sweeping blue-amber patrol beacons as uniformed officers stride briskly carrying strapped file boxes",
     "Translates the legal raid/arrest beat into grounded investigative action"),
    (("vanish", "savings", "panic", "crash", "crashed", "investors", "collapse", "बचत", "डूब", "बर्बाद", "गिरावट"),
     "stunned ordinary depositors standing motionless outside shuttered glass bank doors in cold twilight rain as torn paper slips drift across wet pavement",
     "Shows the human cost of vanishing savings and market collapse directly matching the voiceover"),
    (("reform", "sebi", "law", "parliament", "reshaped", "forever", "policy", "कानून", "सुधार", "नियम", "संसद"),
     "grand sunlit stone institutional pillars and a calm ordered governance chamber where heavy brass doors lock firmly into place",
     "Symbolizes lasting institutional reform and regulatory transformation"),
    (("apartment", "mansion", "house", "villa", "luxury", "palace", "बंगला", "महल", "घर", "आलीशान"),
     "towering glass-walled luxury mansion glowing with warm golden chandeliers at twilight, framed against dark manicured palm gardens and iron gates",
     "Establishes the scale of private wealth and architecture referenced in the narration"),
    (("poor", "humble", "janitor", "modest", "torn", "safety pin", "coat", "गरीब", "साधारण", "फटा", "मजदूर"),
     "modest sunlit wooden porch where an elderly man in a neatly patched wool flannel jacket carefully fastens a brass pin while walking to work",
     "Grounds the character's humble lifestyle and physical habits mentioned in the narration"),
    (("brain", "dopamine", "mind", "psychology", "ego", "greed", "fear", "दिमाग", "मनोविज्ञान", "लालच", "डर", "इमोशन"),
     "tight profile silhouette of a human head overlaid with luminous warm amber neural filaments firing toward a glowing temptation icon inside dark slate negative space",
     "Visualizes the internal psychological trigger described by the narrator without literal text"),
    (("trap", "illusion", "mirage", "facade", "shadow", "जाल", "भ्रम", "दिखावा", "मायाजाल"),
     "tall fractured glass mirror standing in a dim corridor, reflecting glittering golden chandeliers on one side and bare cracked concrete on the other",
     "Uses a stark architectural contrast metaphor to illustrate illusion versus reality"),
    (("phone", "smartphone", "screen", "trial", "app", "notification", "फोन", "स्क्रीन", "ऐप", "मोबाइल"),
     "glowing smartphone resting on a dark bedside desk casting cool blue light across an anxious face while endless glowing circular alert dots rise around the screen",
     "Depicts the exact digital distraction or subscription loop explained in the voiceover"),
    (("wallet", "pocket", "coin", "rupee", "money", "salary", "debt", "जेब", "सिक्का", "रुपये", "पैसा", "पैसे", "कर्ज", "सैलरी"),
     "worn leather wallet lying open on a shadowed tabletop as silver coins roll steadily off the wooden edge into a dark abyss",
     "Physically visualizes silent financial drain or cash flow described in the narration"),
    (("border", "glacier", "army", "soldiers", "helicopter", "mountain", "war", "सीमा", "सेना", "सैनिक", "युद्ध", "पहाड़"),
     "jagged snow-swept alpine ridge at freezing blue dawn as uniformed mountain soldiers advance single-file through whipping wind and mist",
     "Grounds the military operation in authentic high-altitude geography and physical effort"),
    (("spy", "intelligence", "raw", "cia", "isi", "agent", "classified", "mission", "जासूस", "खुफिया", "मिशन", "एजेंट"),
     "cluttered nocturnal intelligence briefing table lit by a single overhead cone lamp, covered with grainy surveillance photographs linked by taut crimson string",
     "Visualizes covert intelligence tracking and hidden connections narrated in the beat"),
    (("village", "courtyard", "haveli", "rural", "road", "jeep", "गांव", "हवेली", "जीप", "सड़क"),
     "sun-baked terracotta village courtyard framed by mud-brick roofs, green fields, and old shade trees bathed in warm morning light",
     "Establishes authentic regional village geography matching the story setting"),
    (("tubewell", "well", "water", "stream", "pond", "paani", "dhaar", "taalaab", "kund", "पानी", "तालाब", "कुआं"),
     "weathered metal irrigation pipe pouring a sparkling clear stream of cool water into a damp earthen basin beside lush morning fields against a golden sunrise",
     "Directly depicts the life-giving water source described in the voiceover"),
    (("matka", "pot", "clay", "palm", "tree", "khajoor", "ped", "मटका", "पेड़", "खजूर"),
     "terracotta clay water pot tied securely with hemp rope onto the rough trunk of a tall date palm tree overlooking sunlit green village fields",
     "Visualizes the exact act of tying a clay water pot onto the tree from the narration"),
    (("bird", "birds", "myna", "sparrow", "pakshi", "chidiya", "jhund", "पक्षी", "चिड़िया"),
     "pair of warm-brown Indian myna birds perched delicately on the damp rim of a terracotta clay pot, dipping their beaks toward shimmering water under soft dawn sky",
     "Captures the thirsty birds finding water exactly as narrated"),
    (("farmer", "kisan", "crop", "harvest", "fasal", "khet", "seed", "beej", "किसान", "फसल", "खेत", "बीज"),
     "humble rural farmer standing peacefully at the edge of lush emerald sunlit crop rows inspecting healthy dewy leaves in golden sunrise light",
     "Shows the farmer's thriving harvest and quiet devotion matching the narration"),
    (("kindness", "neki", "help", "madad", "karma", "seekh", "lesson", "नेकी", "मदद", "सीख", "कर्म"),
     "warm sunlit wide vista of a thriving village morning where neighbors gather calmly beneath shady trees hung with terracotta pots while birds glide across golden sky",
     "Visually lands the moral payoff showing quiet kindness multiplying across the community"),
    (("plate", "shatter", "cracks", "ceramic", "dish", "roti", "dinner", "table", "प्लेट", "चकनाचूर", "दरार", "रोटी", "खाना"),
     "warm sunlit wooden family dining table and stone courtyard floor where shards of a shattered ceramic plate glint in slanted afternoon light beside untouched meals",
     "Directly visualizes the fragile family bond and breaking-point dinner conflict narrated in this beat"),
    (("diary", "trunk", "wooden box", "letter", "teardrop", "memory", "photo", "डायरी", "बक्सा", "आँसू", "तस्वीर", "यादें"),
     "sunbeams slicing through quiet bedroom dust onto an opened antique wooden trunk revealing a weathered handwritten diary with a single glistening teardrop falling onto yellowed ink pages",
     "Grounds the emotional revelation in the tangible diary/memory artifact spoken by the narrator"),
    (("ghost", "haunted", "corridor", "flashlight", "midnight", "door", "curse", "भूत", "अंधेरा", "आधी रात", "रहस्य", "खौफ"),
     "long mist-choked midnight hallway illuminated only by a narrow trembling amber flashlight beam revealing a half-open carved wooden door and elongated shadows stretching across cold tiles",
     "Creates visceral thriller atmosphere matching the suspense beat"),
    (("temple", "krishna", "shiva", "divine", "chariot", "lotus", "flute", "मंदिर", "कृष्ण", "शिव", "राम", "धर्म", "पुराण"),
     "towering carved sandstone temple pillars bathed in volumetric saffron dawn sunbeams rising over a misted sacred river and glowing brass oil lamps",
     "Establishes epic mythological grandeur aligned with the narration"),
    (("future", "cyberpunk", "portal", "spaceship", "galaxy", "hologram", "ai world", "भविष्य", "अंतरिक्ष", "टाइम ट्रैवल"),
     "soaring rain-slicked futuristic skyline pierced by luminous cyan holographic arcs and a swirling golden-blue temporal portal reflecting across wet glass",
     "Builds unmistakable sci-fi/fantasy world scale matching the narration"),
    (("election", "votes", "rally", "crowd", "speech", "leader", "चुनाव", "वोट", "रैली", "भीड़", "नेता"),
     "dense sea of period supporters waving cloth banners down a narrow town bazaar as a lead vehicle edges forward through showered marigold petals",
     "Captures political momentum and public spectacle directly referenced in the voiceover"),
    (("clock", "time", "decade", "years", "countdown", "midnight", "deadline", "समय", "साल", "दशक", "घड़ी"),
     "macro brass pocket watch resting in slanted golden light as its slender shadow sweeps rapidly across weathered wooden floorboards",
     "Visualizes the relentless passage of time or looming deadline spoken by the narrator"),
    (("chess", "strategy", "move", "rival", "checkmate", "power", "शतरंज", "चाल", "रणनीति", "मुकाबला"),
     "carved dark-wood chessboard under stark side-lighting as a steady hand slides a solitary king across towering cast shadows",
     "Translates strategic maneuvering and rivalry into a sharp visual metaphor"),
    (("train", "railway", "station", "journey", "departure", "ट्रेन", "रेलवे", "स्टेशन", "सफर"),
     "wet vintage railway platform shrouded in billowing white locomotive steam and warm amber lantern halos as silhouettes board departing carriages",
     "Visualizes departure, transition, or historical journey described in the narration"),
    (("startup", "founder", "company", "business", "factory", "ceo", "कंपनी", "बिजनेस", "फैक्ट्री", "स्टार्टअप"),
     "late-night workshop desk cluttered with rolled industrial blueprints, glowing monitor light, and a determined founder sketching structural arcs",
     "Depicts early entrepreneurial grit and enterprise building matching the beat"),
    (("secret", "conspiracy", "handshake", "deal", "meeting", "सौदा", "बैठक", "साजिश", "हाथ मिलाया"),
     "dim lantern-lit back room where two men lock eyes across a narrow wooden crate and seal a quiet handshake while armed silhouettes watch from the corners",
     "Visualizes the covert pact or behind-the-scenes alliance narrated in this beat"),
    (("debt", "loan", "emi", "credit", "interest", "mortgage", "कर्ज", "लोन", "किस्त", "ईएमआई"),
     "lone wooden chair weighed down by heavy coiled iron chains stretching across a dark floorboards floor toward a towering stack of stamped ledger bills",
     "Uses a physical weight-and-chain metaphor to explain mounting debt pressure from the voiceover"),
    (("office", "job", "boss", "salary", "corporate", "desk", "cubicle", "नौकरी", "ऑफिस", "बॉस", "दफ्तर"),
     "long geometric rows of pale fluorescent office cubicles receding into deep slate shadow while one figure sits hunched beside a glowing monitor",
     "Depicts the corporate workplace pressure and routine directly referenced in the narration"),
    (("hospital", "doctor", "patient", "medicine", "surgery", "ambulance", "अस्पताल", "डॉक्टर", "मरीज", "दवा"),
     "sterile cool-blue hospital corridor lit by overhead glass panels as a silhouette hurries past swinging ward doors toward an illuminated room",
     "Grounds the medical emergency or health turning point in authentic visual atmosphere"),
    (("school", "college", "student", "exam", "teacher", "study", "book", "स्कूल", "कॉलेज", "छात्र", "परीक्षा", "किताब", "पढ़ाई"),
     "quiet wooden library table lit by slanted afternoon window dust where open textbooks and handwritten notebook pages lie beside a focused student",
     "Depicts academic dedication and early learning directly matching the spoken beat"),
    (("car", "highway", "drive", "traffic", "accident", "road", "convoy", "कार", "गाड़ी", "हाईवे", "सड़क", "ट्रैफिक", "हादसा"),
     "wet nocturnal asphalt highway streaked with warm amber taillights and sweeping twin headlights cutting through drifting mist",
     "Translates the vehicle movement or roadside turning point into kinetic visual staging"),
    (("grow", "growth", "improve", "progress", "habit", "build", "step", "बढ़", "आदत", "तरक्की", "सुधार"),
     "ascending stone staircase or rising illuminated bar pedestals stretching from dim shadows into warm golden horizon light as the subject climbs step by step",
     "Physically visualizes steady upward growth and measurable daily progress"),
    (("test", "experiment", "proof", "trial", "compare", "result", "टेस्ट", "प्रयोग", "सबूत", "रिजल्ट"),
     "split laboratory-style wooden workbench lit by an overhead spotlight holding two contrasting physical specimens side-by-side under inspection instruments",
     "Visually demonstrates the comparison/test principle spoken in the voiceover"),
    (("family", "father", "mother", "home", "dinner", "child", "parents", "परिवार", "पिता", "मां", "घर", "बच्चा"),
     "warm lamp-lit domestic courtyard table where simple brass plates sit untouched as family silhouettes exchange worried glances in soft evening light",
     "Grounds the personal family stakes and emotional anchor spoken in the voiceover"),
    (("fire", "explosion", "burn", "ash", "smoke", "disaster", "आग", "धमाका", "धुआं", "राख", "तबाही"),
     "towering billows of dark charcoal smoke and rising glowing orange embers drifting across a dramatic dusk skyline above silhouetted rooftops",
     "Visualizes catastrophic fallout and disruption matching the narration's stakes"),
    (("tech", "ai", "computer", "chip", "server", "code", "algorithm", "data", "टेक", "कंप्यूटर", "डेटा", "एआई", "सर्वर"),
     "vast dark symmetrical aisle of humming matte-black server racks lined with tiny rhythmic cyan indicator lights and snaking insulated power cables",
     "Visualizes hidden technological infrastructure and algorithmic scale without readable UI text"),
    (("prison", "jail", "cell", "interrogation", "bars", "handcuffs", "जेल", "कैद", "पूछताछ", "हथकड़ी"),
     "stark interrogation room lit by a single hanging bare bulb casting crisp diagonal bar shadows across a scratched steel table and waiting chair",
     "Depicts confinement, interrogation, or legal reckoning described by the narrator"),
    (("betrayal", "argue", "fight", "conflict", "enemy", "split", "धोखा", "झगड़ा", "दुश्मन", "टकराव", "बगावत"),
     "two tense silhouettes standing on opposite sides of a heavy rain-streaked glass window, separated by a sharp vertical dark mullion shadow",
     "Uses visual framing division to depict betrayal and fractured trust from the voiceover"),
    (("celebration", "festival", "fireworks", "wedding", "party", "victory", "जश्न", "पटाखे", "शादी", "त्योहार", "पार्टी"),
     "night courtyard illuminated by warm string lanterns and distant golden fireworks blooming across an indigo sky while dressed figures gather below",
     "Captures public celebration and triumph directly aligned with the narration"),
    (("grief", "death", "funeral", "silence", "loss", "empty chair", "मौत", "मातम", "खामोशी", "शोक"),
     "still rain-misted veranda at pale dawn featuring a single empty weathered wooden chair and a flickering brass oil lamp fading in cool mist",
     "Conveys quiet grief and absence with dignified cinematic restraint"),
    (("airport", "flight", "plane", "escape", "abroad", "foreign", "border", "एयरपोर्ट", "फ्लाइट", "विदेश", "हवाई"),
     "wide glass airport departure hall at blue pre-dawn as a solitary silhouette carrying a leather briefcase walks toward distant runway lights",
     "Visualizes departure, international flight, or escape described in this beat"),
    (("inflation", "price", "expensive", "cost", "groceries", "economy", "महंगाई", "कीमत", "अर्थव्यवस्था", "खर्च"),
     "classic brass balance scale on a dark counter tilting sharply downward under heavy stacked paper bills while a tiny pile of grain sits high on the opposite pan",
     "Uses a crisp physical balance-scale metaphor to visually explain inflation and rising costs"),
    (("habit", "loop", "routine", "repeat", "addiction", "आदत", "लूप", "रोज़", "लत"),
     "overhead spiral staircase descending in concentric geometric rings as a lone figure walks in an endless circular shadow path",
     "Visualizes repetitive behavioral loops and habit traps described in the narration"),
    (("fame", "stage", "spotlight", "applause", "camera", "star", "मंच", "शोहरत", "स्टार", "ताली", "कैमरा"),
     "lone dark silhouette stepping onto a polished wooden stage bathed in a blazing overhead cone of white spotlight while blurred camera flashes spark in the dark hall",
     "Captures public fame, scrutiny, and sudden spotlight matching the voiceover"),
    (("factory", "worker", "industry", "steel", "machine", "production", "फैक्ट्री", "मजदूर", "मशीन", "उद्योग"),
     "vast industrial foundry interior filled with towering steel gantries, sparks cascading from molten ladles, and rhythmic silhouettes along the assembly floor",
     "Grounds industrial scale and labor effort directly referenced in the beat"),
    (("secret", "whisper", "rumor", "leak", "phone call", "अफवाह", "लीक", "कॉल", "फुसफुसाहट"),
     "shadowed hallway corner where a hand grips a vintage rotary telephone receiver tightly beneath a thin shaft of warm corridor light",
     "Visualizes whispered leaks, covert calls, and spreading rumors from the narration"),
    (("free", "zero price", "zero cost", "shunya", "muft", "फ्री", "शून्य", "मुफ्त"),
     "gleaming neon-lit glass showcase pedestal cradling a hollow golden gift box while heavy iron shadow chains coil unseen behind the plinth",
     "Visualizes the zero-price lure masking hidden long-term hooks described in the voiceover"),
    (("autopay", "auto-pay", "subscription", "recurring", "deduct", "cut", "silent drain", "ऑटोपे", "सब्सक्रिप्शन", "कट", "पर्ची", "चुपचाप"),
     "clockwork brass chute sliding endless identical stamped parchment slips silently down into a shadowy ledger vault while a sleeper misses the dial",
     "Physically demonstrates quiet recurring micro-charges draining unnoticed from an account"),
    (("cancel", "hidden", "maze", "button", "unsub", "bury", "buried", "कैंसल", "बटन", "छिपा", "स्क्रीन"),
     "tilted glass display frame where a giant glowing bright-colored latch dominates the foreground while a microscopic latch sits veiled inside nested fogged glass corners",
     "Translates dark-pattern buried cancel friction into immediate visual spatial hierarchy"),
    (("alarm", "warning", "alert", "danger", "risk", "threat", "खतरा", "अलार्म", "चेतावनी"),
     "quiet nocturnal studio console where an amber warning beacon flickers softly dark beside calm sleeping dials while red shadow ripples spread outward",
     "Depicts dulled mental hazard alarms described in the voiceover without any screen text"),
    (("reminder", "calendar", "alert", "wake", "timer", "countdown", "रिमाइंडर", "कैलेंडर", "तुरंत", "अलर्ट"),
     "bright brass alarm bell poised above an open pocket hourglass desk calendar as crisp hand-circled red ink rings mark the cutoff dusk",
     "Visualizes setting an immediate safeguard reminder before charges lock in"),
    (("pain", "hurt", "loss", "sting", "regret", "painful", "दर्द", "नुकसान", "चोट"),
     "tight shadow study of an open ledger snapping shut onto a gloved palm under cold crimson rim light, jolting the posture upright",
     "Converts psychological pain-of-paying into a crisp physical flinch metaphor"),
    (("micro", "tiny", "small", "penny", "coin", "dropped", "माइक्रो", "दो", "छोटे", "छोटा"),
     "stream of tiny tarnished coins dripping drop-by-drop down an angled slate funnel into a brimming deep bucket overshadowed behind an oversized gilded decoy coin",
     "Visualizes how invisible tiny micro-amounts accumulate into an overwhelming hidden pile"),
    (("percentage", "majority", "crowd", "people", "80", "percent", "प्रतिशत", "अस्सी", "लोगों"),
     "symmetrical wide shelf lined with ten minimalist matte busts where eight stand bathed in stark red warning light and only two remain in cool twilight shadow",
     "Communicates overwhelming crowd proportion visually without rendering any printed digits"),
]

_COMPILED_KW_CACHE: Dict[str, re.Pattern] = {}


def _keyword_hit(kw: str, text: str) -> bool:
    """Word/stem-boundary aware keyword match (blocks false substrings like 'ai' in 'brain' or 'war' in 'forward')."""
    if not kw or not text:
        return False
    k = kw.strip().lower()
    pat = _COMPILED_KW_CACHE.get(k)
    if pat is None:
        esc = re.escape(k)
        # Hindi inflections often attach suffixes directly to short verb/noun stems (बढ़ -> बढ़ता); Latin tokens require strict word boundaries.
        is_dev = bool(re.search(r"[\u0900-\u097f]", k))
        if is_dev:
            pat = re.compile(rf"(?<![\u0900-\u097f]){esc}", re.UNICODE)
        else:
            pat = re.compile(rf"(?<![a-z0-9]){esc}(?:s|ed|ing)?(?![a-z0-9])", re.IGNORECASE)
        _COMPILED_KW_CACHE[k] = pat
    return bool(pat.search(text))


def _extract_numeric_visual_cue(narration: str) -> str:
    """Turn spoken percentages, day counts, or rupee/dollar figures into clean non-text visual imagery cues."""
    low = narration.lower()
    if any(k in low for k in ("80%", "80 ", "अस्सी प्रतिशत")):
        return "visual proportion: eight illuminated silhouettes contrasted against two muted figures in background rows"
    if any(k in low for k in ("7 दिन", "सात दिन", "7 days", "seven days")):
        return "seven crisp desk calendar pages fluttering off a brass spindle across golden side-light"
    if any(k in low for k in ("zero", "शून्य", "0 ")):
        return "luminous hollow translucent ring floating beside darkened cautionary beacons"
    if re.search(r"(?:16,000|16000|सोलह हजार|lakh|crore|billion|million|लाख|करोड़)", low):
        return "towering steep mountain of stacked bound parchment packets dwarfing a single foreground coin"
    if re.search(r"(?:₹\s*\d+|\$\s*\d+|दो रुपये|199|निन्यानवे)", low):
        return "tiny modest foreground coin glinting beside a hidden dark chute filled with recurring slips"
    return ""

AMBIENT_VIDEO_MOTION = [
    "Full-body movement: purposeful walking stride across frame with natural arm swing, coat/kurta fabric momentum, and head turning to scan surroundings",
    "Full-body movement: subject leaning forward over the table, sliding key artifacts with decisive hand gestures, and shifting shoulder weight",
    "Full-body movement: standing smoothly from seated position and stepping toward window light as wind rustles garments and loose papers",
    "Full-body movement: figures striding through rain-slicked surfaces with umbrella/garment sway while angled rain streaks catch directional rim light",
    "Full-body movement: multi-plane crowd surging and gesturing organically while dust motes and warm light shafts drift across depth layers",
    "Full-body movement: crisp torso rotation and expressive hand interaction with foreground prop while background shadows shift gently",
]

TIME_WEATHER_CUES = [
    (("subah", "morning", "dawn", "sunrise", "surya", "सुबह"), "early morning golden-slate slant light, crisp long shadows, faint cool mist"),
    (("midnight", "raat", "night", "dark", "late-night", "रात", "अंधेरा"), "deep nocturnal indigo darkness pierced by isolated warm tungsten lamp pools"),
    (("rain", "barish", "monsoon", "wet", "storm", "बारिश", "तूफान"), "glistening monsoon wet surfaces, angled rain streaks catching rim light, stormy sky"),
    (("dusk", "evening", "shaam", "twilight", "शाम"), "amber-cobalt twilight glow reflecting off period glass and stone facades"),
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fmt_ts(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def _scene_action_tokens(text: str) -> set:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    stop = {
        "the", "and", "with", "into", "from", "over", "under", "near", "that", "this", "while",
        "shot", "frame", "scene", "camera", "lens", "light", "lighting", "smooth", "subtle",
        "cinematic", "documentary", "illustrated", "mouth", "closed", "movement", "blinking",
        "full", "body", "natural", "period", "warm", "dark", "crisp", "clean", "subject",
    }
    return {w for w in cleaned.split() if len(w) > 3 and w not in stop}


def _short_shot_title(narration: str, shot_type: str, idx: int) -> str:
    words = [re.sub(r"[^a-zA-Z0-9\u0900-\u097f\-₹%]", "", w) for w in narration.split()]
    meaningful = [w for w in words if len(w) >= 3][:4]
    if meaningful:
        return " ".join(meaningful).title()[:38]
    return shot_type.replace("_", " ").title() + f" #{idx + 1}"


def _choose_density_and_effect(
    idx: int,
    total_beats: int,
    act_num: int,
    shot_type: str,
    is_video: bool,
    narration: str,
    prev_effect_key: str,
) -> Tuple[str, str, bool]:
    """
    Assign a contrast-driven (effect_key, density_level, is_signature_shot) triple.
    Alternates HIGH / MEDIUM / LOW density so every video breathes and peaks deliberately.
    """
    low = narration.lower()
    frac = idx / max(1.0, float(total_beats - 1))

    # Signature visual hero beats: ~55-68% peak turning point (and ~20% hook shock on longer videos)
    sig_primary = max(1, int(round((total_beats - 1) * 0.62)))
    sig_secondary = max(2, int(round((total_beats - 1) * 0.25))) if total_beats >= 12 else -1
    is_sig = (idx == sig_primary) or (idx == sig_secondary)

    if not is_video:
        if idx == 0:
            return "speed_ramp_decel", "HIGH", False
        if idx >= total_beats - 1 or frac >= 0.88:
            return "clean_breathing_hold", "LOW", False
        if is_sig:
            return "light_bloom_entry", "HIGH", True
        img_cycle = ("parallax_glide", "rack_focus", "clean_breathing_hold", "match_cut_symmetry")
        chosen = img_cycle[idx % len(img_cycle)]
        if chosen == prev_effect_key:
            chosen = img_cycle[(idx + 1) % len(img_cycle)]
        return chosen, EFFECT_PALETTE[chosen]["density"], False

    # Opening impact (Beat 0)
    if idx == 0:
        return "speed_ramp_decel", "HIGH", False

    # Closing resolution (final beat or last 12%)
    if idx >= total_beats - 1 or frac >= 0.88:
        return "clean_breathing_hold", "LOW", False

    if is_sig:
        if any(k in low for k in ("compounding", "cycle", "multipl", "8 ", "surge", "crowd", "surge", "रैली", "चक्र")):
            return "time_slice_clone", "HIGH", True
        return "light_bloom_entry", "HIGH", True

    if shot_type in ("whip_transition", "whip_pan"):
        return "whip_pan_exit", "HIGH", False
    if shot_type == "dutch_tension":
        return "dutch_roll", "HIGH", False
    if shot_type == "match_cut_detail":
        return "match_cut_symmetry", "MEDIUM", False
    if shot_type in ("object_insert", "top_down_desk"):
        return "rack_focus", "MEDIUM", False
    if shot_type in ("push_out", "crane_out", "reverse_tracking", "two_shot"):
        return "clean_breathing_hold" if idx % 2 == 0 else "parallax_glide", "LOW", False
    if shot_type in ("pan_wide", "side_tracking", "scurve_tracking", "low_angle", "pov"):
        return "parallax_glide" if idx % 2 == 0 else "rack_focus", ("LOW" if idx % 2 == 0 else "MEDIUM"), False
    if shot_type in ("facial_closeup", "portrait_office", "ots_interaction", "push_in", "ots"):
        # Alternate slow-mo tension vs clean breathing hold
        if prev_effect_key in ("speed_ramp_decel", "whip_pan_exit", "dutch_roll", "light_bloom_entry"):
            return "clean_breathing_hold", "LOW", False
        return "deep_slow_mo", "MEDIUM", False

    # Contrast rhythm: follow HIGH with LOW or MEDIUM; never chain 3 HIGH shots in a row
    if prev_effect_key in ("speed_ramp_decel", "whip_pan_exit", "dutch_roll", "light_bloom_entry", "time_slice_clone"):
        return "clean_breathing_hold" if idx % 2 == 0 else "rack_focus", ("LOW" if idx % 2 == 0 else "MEDIUM"), False

    cycle = ["rack_focus", "deep_slow_mo", "whip_pan_exit", "clean_breathing_hold", "match_cut_symmetry"]
    chosen = cycle[idx % len(cycle)]
    if chosen == prev_effect_key:
        chosen = cycle[(idx + 1) % len(cycle)]
    return chosen, EFFECT_PALETTE[chosen]["density"], False


_MICRO_ACTION_ANGLES = [
    "wide framing capturing body weight shift and environment scope",
    "tight three-quarter framing emphasizing facial micro-reaction",
    "low-angle perspective highlighting dramatic vertical scale",
    "over-the-shoulder angle pointing toward the focal evidence",
    "close hand-level angle isolating tactile prop interaction",
    "side profile silhouette balancing subject against background light",
    "diagonal depth framing cutting from foreground object to face",
    "eye-level direct composition centered on emotional shift",
]

_FALLBACK_STAGING_VERBS = [
    "striding forward with determined coat sway and purposeful eye line",
    "pausing beside an illuminated surface while studying a revealing detail",
    "leaning tensely forward with braced hands reacting to unfolding events",
    "turning sharply over the shoulder as contrasting light sweeps the room",
    "holding still in watchful tension amid stark foreground shadows",
    "reaching deliberately toward a key artifact on the worktable",
]


def _infer_vo_matched_scene(
    narration: str,
    shot_type: str,
    niche_bible: Dict[str, Any],
    lip_sync: bool,
    beat_idx: int,
    recently_used_scenes: List[str],
    char_handle: Optional[str] = None,
    context_narration: str = "",
) -> Tuple[str, str, str, str, bool]:
    """
    Translate a beat's primary narration (with bounded boundary-aware keyword scoring and
    secondary adjacent-context tie-breaking) into a concrete, fluent visual scene.
    """
    primary = narration.lower().strip()
    ctx = context_narration.lower().strip()

    mood = "focused investigative poise, grounded documentary tension"
    for keywords, cue in EMOTION_CUES:
        if any(_keyword_hit(k, primary) for k in keywords) or (
            not any(_keyword_hit(k2, primary) for klist, _ in EMOTION_CUES for k2 in klist)
            and any(_keyword_hit(k, ctx) for k in keywords)
        ):
            mood = cue
            break

    pose_cue = "grounded purposeful posture, attentive eyes focused clearly on the focal action"
    for p_keys, p_desc in EMOTION_POSE_RULES:
        if any(_keyword_hit(k, primary) for k in p_keys) or any(_keyword_hit(k, ctx) for k in p_keys):
            pose_cue = p_desc
            break

    atmo_cue = "directional period atmospheric depth with crisp shadow separation"
    combined_ctx = f"{primary} {ctx}".strip()
    for keys, desc in TIME_WEATHER_CUES:
        if any(_keyword_hit(k, combined_ctx) for k in keys):
            atmo_cue = desc
            break

    recent_set = set(recently_used_scenes)
    scored: List[Tuple[float, int, str, str]] = []
    for lib_idx, (keys, visual_desc, bridge) in enumerate(VISUAL_STORYTELLING_LIBRARY):
        p_hits = sum(1 for k in keys if _keyword_hit(k, primary))
        c_hits = sum(1 for k in keys if _keyword_hit(k, ctx))
        if p_hits == 0 and c_hits == 0:
            continue
        score = (p_hits * 3.0) + (c_hits * 0.45) - (1.8 if visual_desc in recent_set else 0.0)
        scored.append((score, -lib_idx, visual_desc, bridge))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    pick = (scored[0][2], scored[0][3]) if scored else None

    num_cue = _extract_numeric_visual_cue(primary)
    angle_note = TRACKING_ANGLE_NOTES.get(shot_type) or _MICRO_ACTION_ANGLES[beat_idx % len(_MICRO_ACTION_ANGLES)]
    used_fallback = False
    is_char_closeup = shot_type in (
        "medium_action", "facial_closeup", "portrait_office", "ots_interaction", "dutch_tension",
        "push_in", "ots", "two_shot", "whip_pan", "side_tracking", "reverse_tracking",
    )

    if shot_type == "pov" and pick:
        base_scene, bridge = pick
        scene = f"first-person POV angle looking past foreground reaching hands across {base_scene}"
    elif pick:
        base_scene, bridge = pick
        if char_handle and is_char_closeup:
            scene = f"{char_handle} ({pose_cue}) positioned in {angle_note} within {base_scene}"
        elif char_handle:
            scene = f"{base_scene} ({angle_note}), featuring {char_handle} ({pose_cue})"
        else:
            scene = f"{base_scene} framed via {angle_note}"
    else:
        used_fallback = True
        niche_props = [p.strip() for p in niche_bible.get("environment_props", "").split(",") if p.strip()]
        anchor = niche_props[beat_idx % len(niche_props)] if niche_props else "period architectural surroundings"
        if any(_keyword_hit(k, primary) for k in ("walk", "step", "enter", "arrived", "left", "चल", "निकला", "पहुंच", "आया")):
            action_verb = "striding purposefully across the frame with natural arm swing"
        elif any(_keyword_hit(k, primary) for k in ("look", "watch", "saw", "notice", "realize", "देख", "नज़र", "समझ")):
            action_verb = "pausing beside the threshold with a sharp observant glance"
        elif any(_keyword_hit(k, primary) for k in ("sign", "write", "read", "check", "open", "लिख", "पढ़", "खोल", "साइन")):
            action_verb = "leaning closely over the lamp-lit table examining crisp documents"
        else:
            action_verb = _FALLBACK_STAGING_VERBS[beat_idx % len(_FALLBACK_STAGING_VERBS)]
        if shot_type == "pov":
            scene = f"first-person POV perspective with foreground sleeves/hands reaching through {angle_note} around {anchor}"
        elif char_handle:
            scene = f"{char_handle} {action_verb} ({pose_cue}; {angle_note}) around {anchor}"
        else:
            scene = f"layered documentary composition anchored on {anchor} using {angle_note}"
        bridge = f"Grounds the beat in concrete physical staging around {anchor} matching this moment of narration"

    if num_cue and num_cue not in scene:
        scene = f"{scene}; {num_cue}"

    return scene, bridge, mood, atmo_cue, used_fallback


# ---------------------------------------------------------------------------
# Storyboard Template Generator (v3.2 — Creative Director Fields)
# ---------------------------------------------------------------------------

def build_visual_storyboard_template(script_pkg: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a ready-to-author beat-by-beat visual_storyboard.json v3.2 synced 1-to-1 with voiceover."""
    beats_out: List[Dict[str, Any]] = []
    prev_eff = ""
    total_beats = len(script_pkg.get("beats", []))
    for idx, b in enumerate(script_pkg.get("beats", [])):
        is_vid = b["media_role"] == "hero_video"
        eff_key, density, is_sig = _choose_density_and_effect(
            idx, total_beats, int(b.get("act_number", 1)), b["shot_type"], is_vid, b["narration"], prev_eff
        )
        prev_eff = eff_key
        staging = LENS_AND_STAGING.get(b["shot_type"], LENS_AND_STAGING["medium_action"])
        eff_meta = EFFECT_PALETTE[eff_key]
        beats_out.append({
            "beat_index": b["beat_index"],
            "time_window": f"{_fmt_ts(b['start_sec'])}-{_fmt_ts(b['end_sec'])} ({b['start_sec']:.2f}s-{b['end_sec']:.2f}s)",
            "narration": b["narration"],
            "media_role": b["media_role"],
            "shot_title": _short_shot_title(b["narration"], b["shot_type"], idx),
            "camera_shot": b["shot_type"],
            "character_refs": b.get("character_refs", []),
            "location_id": b.get("location_id", "LOC_01"),
            "vo_visual_bridge": f"[EXPLAIN IN 1 LINE WHY THIS VISUAL MATCHES: {b['narration'][:80]}]",
            "visual_action": b.get("visual_direction") or f"[WRITE CONCRETE, EXPLAINED 3D ANIMATED SCENE DEPICTING: {b['narration'][:95]}]",
            "effect_stack": eff_meta["name"],
            "density": density,
            "is_signature_shot": is_sig,
            "camera_behavior": f"{staging['lens']}; {staging['camera_video'] if is_vid else staging['camera_image']}",
            "timing_arc": staging["speed_video"] if is_vid else "clean keyframe hold with smooth 2.5D Steadicam parallax drift",
            "transition_exit": staging["transition_exit"],
            "lighting_mood": b.get("lighting_mood_override") or "",
            "frame_fx": b.get("frame_fx", ""),
            "sfx_cue": b.get("sfx_cue", ""),
            "transition_hint": b.get("transition_hint", ""),
            "motion_graphic": b.get("evidence_cutout"),
        })

    return {
        "schema": "video-project-visual-storyboard/v3.2",
        "topic": script_pkg.get("topic", "Untitled Documentary"),
        "editorial_mode": script_pkg.get("editorial_mode", "anidoc_cinema"),
        "prompt_engine_protocol": "PROMPT_ENGINE_AGENT.md (4-Section Director Blueprint: Shot Timeline + Master Effects Inventory + Density Map + Energy Arc)",
        "instructions": (
            "Act as a Senior Creative Director & Prompting Agent (read PROMPT_ENGINE_AGENT.md). "
            "For EVERY beat: (1) Write `vo_visual_bridge` explaining the exact logical link between the spoken narration and the picture. "
            "(2) Write a highly explained, concrete `visual_action` depicting THAT exact spoken phrase (use sharp visual metaphors for abstract ideas; zero generic filler, zero hype words like 'stunning' or 'epic'). "
            "(3) Specify `effect_stack`, `density` (alternate HIGH/MEDIUM/LOW for contrast), `camera_behavior`, `timing_arc` (with speed %), and `transition_exit` (how Shot N exits into Shot N+1). "
            "(4) Mark 1-3 peak moments with `is_signature_shot: true`. "
            "(5) Keep `motion_graphic` as `null` on regular narrative beats — use Apple UI graphics ONLY when genuinely needed."
        ),
        "characters": [
            {
                "id": c["id"],
                "name": c["name"],
                "aliases": c.get("aliases", []),
                "role": c["role"],
                "parent_ref": c.get("parent_ref"),
                "identity_anchors": c.get("identity_anchors", {}),
                "safe_physical_descriptor": c["safe_physical_descriptor"],
            }
            for c in script_pkg.get("character_bible", [])
        ],
        "locations": [
            {
                "id": l["id"],
                "name": l["name"],
                "parent_ref": l.get("parent_ref"),
                "region_era": l["region_era"],
                "lighting": l["lighting"],
                "props": l["props"],
            }
            for l in script_pkg.get("environment_library", [])
        ],
        "beats": beats_out,
    }


# ---------------------------------------------------------------------------
# Anti-Dummy-Error & Anti-Fluff Prompt Sanitizer
# ---------------------------------------------------------------------------

def sanitize_prompt_anti_dummy_error(
    prompt: str,
    lip_sync: bool,
    has_character: bool,
    style_key: str = "pixar_3d_cartoon",
    custom_style: str = "",
) -> Tuple[str, List[str]]:
    """
    Sanitize Flow prompts BEFORE generation:
      - Strips quoted strings that cause gibberish AI text
      - Strips vague hype words ('stunning', 'breathtaking', 'epic', 'masterpiece')
      - Resolves contradictory camera directions
      - Preserves front-loaded visual action + camera/lighting/effect clarity within 1950 chars
      - Enforces lip-sync or mouth-closed guards and strict negative guards
    """
    fixes: List[str] = []
    cleaned = prompt

    if re.search(r"[\u0900-\u097f]+", cleaned):
        cleaned = re.sub(r"\([^)]*[\u0900-\u097f]+[^)]*\)", "", cleaned)
        cleaned = re.sub(r"[\u0900-\u097f]+", "", cleaned)
        fixes.append("stripped_devanagari_text_from_visual_prompt")

    if re.search(r'["“][^"”]+["”]', cleaned):
        cleaned = re.sub(r'["“][^"”]+["”]', "", cleaned)
        fixes.append("stripped_quoted_text_to_prevent_gibberish_rendering")

    if BANNED_HYPE_RE.search(cleaned):
        cleaned = BANNED_HYPE_RE.sub("", cleaned)
        fixes.append("stripped_vague_hype_adjectives")

    if re.search(r"(\*\*|__|```|\s{2,})", cleaned):
        cleaned = re.sub(r"(\*\*|__|```)", "", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
        fixes.append("cleaned_markdown_and_whitespace")

    cleaned = re.sub(r"\s+([.,;:])", r"\1", cleaned)
    cleaned = re.sub(r"\.{2,}", ".", cleaned)

    low = cleaned.lower()
    for move_a, move_b in CONFLICTING_CAMERA_PAIRS:
        if move_a in low and move_b in low:
            cleaned = re.sub(re.escape(move_b), "", cleaned, flags=re.IGNORECASE)
            fixes.append(f"resolved_camera_conflict_{move_a}_vs_{move_b}")

    head, sep, tail = cleaned.partition(" — STRICTLY NO text")
    default_neg = _style_negative_guards(style_key, custom_style)
    suffix = (sep + tail) if sep else f" — {default_neg}"
    if not sep:
        fixes.append("appended_strict_negative_guards")

    lip_clause = ""
    if has_character:
        if lip_sync and "lip-sync" not in head.lower():
            lip_clause = ". Natural synchronized lip-sync speaking dialogue."
            fixes.append("enforced_dialogue_lipsync")
        elif not lip_sync and "no lip movement" not in head.lower():
            lip_clause = ". Natural blinking and steady breathing, mouth closed, NO lip movement."
            fixes.append("enforced_vo_mouth_closed")

    # Extract & preserve (Unified) Palette [PALETTE_...] token without merging neighboring sentences (100% Gate G18 & G06 safe!)
    had_style_ref = "@STYLE_REF_01" in head
    style_marker = str(get_visual_style(style_key, custom_style=custom_style).get("qa_marker") or "").strip()
    had_style_marker = bool(style_marker and style_marker.lower() in head.lower())
    pal_clause = ""
    pal_m = re.search(r"(?:^|\.\s*)((?:Unified\s+)?Palette\s*\[[A-Z0-9_]+\][^.]*(?:\.|$))", head)
    if pal_m:
        pal_text = pal_m.group(1).strip().rstrip(".") + "."
        pal_clause = " " + pal_text
        before = head[: pal_m.start(1)].rstrip()
        after = head[pal_m.end(1) :].lstrip()
        head = (before + (" " if before and after else "") + after).strip()
        head = re.sub(r"\s{2,}", " ", head)

    reserve_tail = (len(style_marker) + 18 if had_style_marker else 0) + (22 if had_style_ref else 0)
    budget = max(450, 2200 - len(suffix) - len(lip_clause) - len(pal_clause) - reserve_tail)
    if len(head) > budget:
        for opt_sec in (
            r"\.\s*(?:Depth Layers|Depth):\s*[^.]*",
            r"\.\s*Transition:\s*[^.]*",
            r"\.\s*Atmosphere:\s*[^.]*",
            r"\.\s*(?:Optical Effect|Effect):\s*[^.]*",
            r"\.\s*Living 0s->mid->end choreography:\s*[^.]*",
            r"\.\s*(?:VO-to-Visual|Visual Intent):\s*[^.]*",
        ):
            if len(head) <= budget:
                break
            reduced = re.sub(opt_sec, "", head, count=1).strip()
            if len(reduced) < len(head):
                head = reduced
                fixes.append("trimmed_optional_section_for_budget")
    if len(head) > budget:
        cut = head[:budget]
        last_dot = cut.rfind(".")
        head = cut[: last_dot + 1] if last_dot > 300 else cut.rsplit(" ", 1)[0]
        fixes.append("trimmed_at_sentence_boundary")

    if pal_clause:
        head = head.rstrip(" .") + "." + pal_clause
    if had_style_marker and style_marker.lower() not in head.lower():
        head = head.rstrip(" .") + f". {style_marker} visual style."
    if had_style_ref and "@STYLE_REF_01" not in head:
        head = head.rstrip(" .") + ". Match @STYLE_REF_01."
    if lip_clause:
        head = head.rstrip(" .") + lip_clause

    cleaned = head.strip() + suffix
    if len(cleaned) > 2200:
        overflow = len(cleaned) - 2200
        # Trim the core head (never suffix or Camera/Lighting guards) to guarantee strict <=2200 chars
        trim_to = max(320, len(head) - overflow - 4)
        cut = head[:trim_to]
        last_sp = cut.rfind(" ")
        head = (cut[:last_sp] if last_sp > 200 else cut).rstrip(" ,.;") + "."
        cleaned = head.strip() + suffix
        fixes.append("strict_2200_final_cap")
    return cleaned.strip(), fixes


# ---------------------------------------------------------------------------
# 4-Section Director Prompt Blueprint Markdown Renderer
# ---------------------------------------------------------------------------

def render_director_prompt_blueprint_md(prompt_pack: Dict[str, Any]) -> str:
    """
    Render the complete 4-Section Creative Director Prompt Blueprint (`director_prompt_blueprint.md`)
    modeled directly on `claude video prompt builder/SKILL.md`:
      1. SHOT-BY-SHOT EFFECTS & VISUAL TIMELINE
      2. MASTER EFFECTS INVENTORY
      3. EFFECTS DENSITY MAP
      4. THREE-ACT ENERGY ARC
    """
    pal = prompt_pack.get("color_palette_bible") or {}
    pal_line = (
        f"Unified Color Palette Lock: `{pal.get('palette_id', 'LOCKED')}` — "
        f"Shadow `{pal.get('shadow_hex', '')}` · Midtone `{pal.get('midtone_hex', '')}` · "
        f"Surface `{pal.get('surface_hex', '')}` · Key `{pal.get('key_highlight_hex', '')}` · "
        f"Accent `{pal.get('single_accent_hex', '')}` ({pal.get('temperature_lock', '')})"
        if pal
        else ""
    )
    lines: List[str] = [
        f"# DIRECTOR PROMPT BLUEPRINT — {prompt_pack.get('topic', 'Untitled Documentary')}",
        f"Style: `{prompt_pack.get('visual_style', 'pixar_3d_cartoon')}` · Niche: `{prompt_pack.get('niche', 'finance')}` · Mode: `{prompt_pack.get('mode', '4s')}` · Total Shots: `{prompt_pack.get('total_prompts', 0)}`",
        *([pal_line] if pal_line else []),
        "",
        "## 1. SHOT-BY-SHOT EFFECTS & VISUAL TIMELINE",
        "",
    ]

    for p in prompt_pack.get("prompts", []):
        role_badge = "VIDEO" if p.get("media_role") == "hero_video" else "2.5D IMAGE"
        sig_tag = "  ★ SIGNATURE VISUAL EFFECT" if p.get("is_signature_shot") else ""
        lines.append(
            f"SHOT {p['beat_index']} ({p.get('time_range', '00:00-00:04')}) — {p.get('shot_title', 'Scene')} [{role_badge} | {p.get('density', 'MEDIUM')} DENSITY]{sig_tag}"
        )
        lines.append(f"• VOICEOVER: \"{p.get('narration', '')}\"")
        lines.append(f"• VO-TO-VISUAL LOGIC: {p.get('vo_visual_bridge', '')}")
        lines.append(f"• EFFECT: {p.get('effect_stack', '')}")
        lines.append(f"• VISUAL ACTION: {p.get('visual_action', '')}")
        lines.append(f"• CAMERA & LENS: {p.get('camera_behavior', '')}")
        lines.append(f"• TIMING & SPEED: {p.get('timing_arc', '')}")
        lines.append(f"• TRANSITION LOGIC: {p.get('transition_exit', '')}")
        if p.get("scene_refs"):
            lines.append(f"• LOCKED REFS: {', '.join('@' + r for r in p['scene_refs'])}")
        lines.append("")

    lines.append("## 2. MASTER EFFECTS INVENTORY")
    lines.append("")
    for idx, inv in enumerate(prompt_pack.get("effects_inventory", []), start=1):
        shot_csv = ", ".join(str(s) for s in inv.get("shots", []))
        lines.append(f"{idx}. {inv['name'].upper()} (used {inv['count']}x)")
        lines.append(f"   — Shots {shot_csv}")
        lines.append(f"   — {inv['role']}")
    lines.append("")

    lines.append("## 3. EFFECTS DENSITY MAP")
    lines.append("")
    for seg in prompt_pack.get("density_map", []):
        lines.append(
            f"{seg['range']} = {seg['density']} DENSITY ({seg['summary']} — {seg['shot_count']} shots in {seg['duration_sec']:.1f}s)"
        )
    lines.append("")

    lines.append("## 4. ENERGY ARC")
    lines.append("")
    for act_line in prompt_pack.get("energy_arc", []):
        lines.append(f"- {act_line}")
    lines.append("")
    lines.append("================================================================")
    lines.append("END OF DIRECTOR PROMPT BLUEPRINT")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Main Creative Prompt Engine Builder
# ---------------------------------------------------------------------------

def build_prompt_pack(
    script_pkg: Dict[str, Any],
    visual_storyboard: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Creative Director Prompt Engine v3.2:
      - Front-loads concrete, logically explained VO-matched scene visuals so Google Vids
        (Omni Flash 1.2 / Veo 3.1 / Nano Banana 3 -> 2.1 -> Pro -> 2 Lite) faithfully depicts every voiceover beat
      - Enforces Seedance / Video-Prompt-Builder structure: named optical effects, exact lenses,
        speed percentages, Exit->Entry transition logic, density contrast (HIGH/MEDIUM/LOW),
        and Signature Visual Effect hero beats
      - Builds all 4 blueprint sections (`effects_inventory`, `density_map`, `energy_arc`,
        `director_blueprint_md`) alongside clean `final_prompt` + `keyframe_prompt`
    """
    niche = script_pkg["niche"]
    niche_bible = get_niche_bible(niche)
    color_palette_bible = script_pkg.get("color_palette_bible") or niche_bible.get("color_palette_bible", {})
    palette_lock_prompt = color_palette_bible.get("palette_lock_prompt") or f"Unified Palette: {niche_bible['color_grade']}"
    palette_id = color_palette_bible.get("palette_id") or f"PALETTE_{niche.upper()}"
    style_key = script_pkg.get("visual_style", "pixar_3d_cartoon")
    custom_style = str(script_pkg.get("custom_style") or "").strip()
    custom_palette = str(script_pkg.get("custom_palette") or "").strip()
    custom_bg = str(script_pkg.get("custom_bg") or "").strip()
    style_profile = get_visual_style(
        style_key,
        custom_style=custom_style,
        custom_palette=custom_palette,
        custom_bg=custom_bg,
    )
    style_lock = style_profile["style_lock"]
    style_marker = style_profile["qa_marker"]
    # Compact style clause anchored by exact style marker (zero premature truncation, zero conflicting style leaks)
    style_lock_compact = style_lock.split("—")[0].split("(")[0].strip().rstrip(".,;")
    if style_key == "pixar_3d_cartoon" and not custom_style:
        style_lock_compact = "Pixar-style 3D animated feature render, soft subsurface skin, dual-catchlight eyes, matte tactile fabrics"
    elif style_marker not in style_lock_compact.lower():
        style_lock_compact = f"{style_marker}: {style_lock_compact}"
    if len(style_lock_compact) > 155:
        style_lock_compact = style_lock_compact[:155].rsplit(" ", 1)[0]
    style_lock_compact = style_lock_compact.rstrip(".,;: ")
    style_neg_guards = _style_negative_guards(style_key, custom_style)
    style_ref_suffix = _style_ref_clause(style_key, custom_style)
    is_image_only = str(script_pkg.get("generation_pipeline") or "").strip().lower() == "image_only"
    # Compact palette string retains palette_id and 5 calibrated swatches while freeing prompt budget for action.
    if color_palette_bible.get("shadow_hex"):
        compact_palette_clause = (
            f"Palette [{palette_id}]: shadow {color_palette_bible['shadow_hex']}, "
            f"midtone {color_palette_bible['midtone_hex']}, surface {color_palette_bible['surface_hex']}, "
            f"highlight {color_palette_bible['key_highlight_hex']}, accent {color_palette_bible['single_accent_hex']}"
        )
    else:
        compact_palette_clause = f"Palette [{palette_id}]: {niche_bible['color_grade']}"
    char_by_id = {c["id"]: c for c in script_pkg.get("character_bible", [])}
    loc_by_id = {l["id"]: l for l in script_pkg.get("environment_library", [])}
    mode = script_pkg["mode"]
    aspect_ratio = str(script_pkg.get("aspect_ratio") or "16:9").strip()
    is_16_9 = aspect_ratio == "16:9"

    sb_by_beat: Dict[int, Dict[str, Any]] = {}
    if isinstance(visual_storyboard, dict):
        for sb_b in visual_storyboard.get("beats", []) or []:
            if isinstance(sb_b, dict) and sb_b.get("beat_index") is not None:
                sb_by_beat[int(sb_b["beat_index"])] = sb_b

    prompts: List[Dict[str, Any]] = []
    total_auto_fixes = 0
    recent_scenes: List[str] = []
    storyboard_directed_beats = 0
    vo_bridge_authored_beats = 0
    vo_fallback_beats = 0
    recycled_filler_count = 0
    hype_adjectives_stripped = 0
    action_token_sets: List[Tuple[int, set]] = []
    prev_effect_key = ""
    total_beats = len(script_pkg["beats"])

    effects_usage: Dict[str, Dict[str, Any]] = {}
    density_counts: Counter = Counter()

    for idx, beat in enumerate(script_pkg["beats"]):
        sb_b = sb_by_beat.get(int(beat["beat_index"]), {})
        shot_type = sb_b.get("camera_shot") or beat["shot_type"]
        staging = LENS_AND_STAGING.get(shot_type, LENS_AND_STAGING["medium_action"])
        loc_id = str(sb_b.get("location_id") or sb_b.get("location_ref") or beat.get("location_id") or beat.get("location_ref") or "LOC_01").upper()
        loc = loc_by_id.get(
            loc_id,
            {
                "id": loc_id,
                "region_era": f"{script_pkg['region_lock']}, {script_pkg['era_lock']}",
                "lighting": niche_bible["lighting_signature"],
            },
        )
        is_video = beat["media_role"] == "hero_video"
        lip_sync = bool(beat["lip_sync"])
        char_refs = [
            str(c).upper()
            for c in (sb_b.get("character_refs") if isinstance(sb_b.get("character_refs"), list) else beat.get("character_refs", []))
        ]
        # ALWAYS lock STYLE_REF_01 FIRST alongside CHAR_XX and LOC_XX (up to 4 refs) — NEVER drop STYLE_REF_01 on character+location beats!
        scene_refs = ["STYLE_REF_01"]
        for cid in char_refs:
            if cid not in scene_refs:
                scene_refs.append(cid)
        if loc_id not in scene_refs and shot_type != "illustrated_map":
            scene_refs.append(loc_id)
        scene_refs = scene_refs[:4]
        no_refs = False
        has_char = len(char_refs) > 0

        # Compact Character Lock (exact facial/wardrobe anchors without bloating >2200 char budget)
        char_clause = ""
        safe_char_clause = ""
        if has_char:
            char_parts = []
            safe_parts = []
            per_char_cap = 360 if len(char_refs) <= 1 else (230 if len(char_refs) == 2 else 160)
            for cid in char_refs:
                ch = char_by_id.get(cid)
                if ch:
                    raw_dna = str(ch.get("character_dna_fingerprint") or ch["safe_physical_descriptor"])
                    short_desc = re.sub(r",\s*era\s+[^,)]+", "", raw_dna).strip()
                    short_desc = re.sub(r"^(?:South Asian / Indian|United States|European|East Asian|region-authentic documentary subject)\s+protagonist\s*/\s*central figure,\s*", "", short_desc, flags=re.IGNORECASE)
                    if len(short_desc) > per_char_cap:
                        short_desc = short_desc[:per_char_cap].rsplit(" ", 1)[0]
                    short_desc = short_desc.rstrip(".,;: ")
                    if short_desc:
                        char_parts.append(f"@{ch['id']} ({short_desc})")
                        safe_parts.append(short_desc)
            if char_parts:
                lip_rule = " Synchronized lip-sync speaking dialogue." if lip_sync else " Natural blinking, mouth closed, NO lip movement."
                char_clause = f"STRICT IDENTITY LOCK — preserve 100% identical face, age, hair, and exact wardrobe of {', '.join(char_parts)}.{lip_rule} "
                safe_char_clause = f"Subject: {'; '.join(safe_parts)}.{lip_rule} "

        # Resolve bespoke storyboard fields vs intelligent VO-matched director defaults
        bespoke_action = str(sb_b.get("visual_action") or sb_b.get("action") or sb_b.get("prompt") or sb_b.get("visual_direction") or beat.get("visual_action") or beat.get("visual_direction") or "").strip()
        if bespoke_action.startswith("[WRITE CONCRETE") or bespoke_action.startswith("[DESCRIBE EXACT"):
            bespoke_action = ""

        bespoke_bridge = str(sb_b.get("vo_visual_bridge") or beat.get("vo_visual_bridge") or "").strip()
        if bespoke_bridge.startswith("[EXPLAIN IN 1 LINE"):
            bespoke_bridge = ""

        raw_beats = script_pkg.get("beats", [])
        win_start = max(0, idx - 1)
        win_end = min(len(raw_beats), idx + 2)
        ctx_narr = " ".join(str(raw_beats[k].get("narration") or "") for k in range(win_start, win_end) if k != idx)
        inferred_action, inferred_bridge, mood, atmo_cue, used_fallback = _infer_vo_matched_scene(
            beat["narration"],
            shot_type,
            niche_bible,
            lip_sync,
            beat_idx=idx,
            recently_used_scenes=recent_scenes[-3:],
            char_handle=f"@{char_refs[0]}" if has_char else None,
            context_narration=ctx_narr,
        )

        if bespoke_action:
            action = bespoke_action
            storyboard_directed_beats += 1
            if has_char and not any(f"@{c}" in action for c in char_refs):
                action = f"@{char_refs[0]} — {action}"
        else:
            action = inferred_action
            if used_fallback:
                vo_fallback_beats += 1
        recent_scenes.append(action)

        vo_visual_bridge = bespoke_bridge or inferred_bridge
        if bespoke_bridge:
            vo_bridge_authored_beats += 1

        if sb_b.get("lighting_mood") or beat.get("lighting_mood_override"):
            mood = str(sb_b.get("lighting_mood") or beat.get("lighting_mood_override")).strip()

        eff_key, auto_density, auto_sig = _choose_density_and_effect(
            idx, total_beats, int(beat.get("act_number", 1)), shot_type, is_video, beat["narration"], prev_effect_key
        )
        prev_effect_key = eff_key
        eff_meta = EFFECT_PALETTE[eff_key]

        effect_stack = str(sb_b.get("effect_stack") or eff_meta["name"]).strip()
        density = str(sb_b.get("density") or auto_density).upper().strip()
        if density not in ("HIGH", "MEDIUM", "LOW"):
            density = auto_density
        is_signature = bool(sb_b.get("is_signature_shot")) if ("is_signature_shot" in sb_b) else auto_sig
        shot_title = str(sb_b.get("shot_title") or _short_shot_title(beat["narration"], shot_type, idx)).strip()
        closeup_motion = "subtle hand/finger interaction on key prop, slight shoulder lean, and gentle paper or rim-light shimmer"
        default_motion = closeup_motion if shot_type in ("facial_closeup", "portrait_office", "object_insert", "top_down_desk", "ots_interaction", "match_cut_detail", "push_in", "ots", "two_shot") else AMBIENT_VIDEO_MOTION[idx % len(AMBIENT_VIDEO_MOTION)].replace("Full-body movement: ", "")
        cam_track_prefix = "16:9 camera tracking — " if is_16_9 else ""
        if sb_b.get("camera_behavior"):
            camera_behavior = str(sb_b.get("camera_behavior")).strip()
        elif is_video:
            camera_behavior = f"{staging['lens']}; {cam_track_prefix}{staging['camera_video']}".strip()
        else:
            camera_behavior = f"{staging['lens']}; {staging['camera_image']}; {cam_track_prefix}{staging['camera_video']}".strip()
        timing_arc = str(
            sb_b.get("timing_arc")
            or (
                f"{default_motion} ({staging['speed_video']})"
                if is_video
                else (
                    f"16:9 camera tracking keyframe staged for {staging['camera_video']}"
                    if is_16_9
                    else "Clean still keyframe with uncluttered lower third for smooth 2.5D Steadicam parallax"
                )
            )
        ).strip()
        transition_exit = str(sb_b.get("transition_exit") or staging["transition_exit"]).strip()

        # Track inventory & density stats
        inv_key = effect_stack.split("+")[0].strip()
        if inv_key not in effects_usage:
            effects_usage[inv_key] = {"name": inv_key, "count": 0, "shots": [], "role": eff_meta["role"]}
        effects_usage[inv_key]["count"] += 1
        effects_usage[inv_key]["shots"].append(int(beat["beat_index"]))
        density_counts[density] += 1

        if RECYCLED_FILLER_RE.search(action):
            recycled_filler_count += 1
        action_token_sets.append((int(beat["beat_index"]), _scene_action_tokens(action)))

        loc_ref_tag = f"@{loc.get('id', loc_id)} " if loc_id in scene_refs else ""
        same_scene_cont = bool(beat.get("same_scene_continuity", False))
        same_scene_beat = beat.get("same_scene_as_beat")
        scene_anchor_clause = (
            f" Match geometry, palette, and medium of Beat {same_scene_beat:03d}."
            if same_scene_cont and same_scene_beat
            else ""
        )
        short_region = str(loc.get("region_era") or script_pkg.get("region_lock") or "").split("(")[0].strip()
        if "historically and geographically authentic" in short_region.lower():
            short_region = ""
        loc_base = str(loc.get("name") or "").split(" in ")[0].strip()
        if loc_base and short_region and loc_base.lower() in short_region.lower():
            loc_desc = short_region
        elif loc_base and short_region and short_region.lower() not in loc_base.lower():
            loc_desc = f"{loc_base}, {short_region}"
        else:
            loc_desc = loc_base or short_region or script_pkg["era_lock"]
        short_props = ", ".join(p.strip() for p in str(loc.get("props") or "").split(",")[:3] if p.strip())
        sig_clause = " SIGNATURE HERO SHOT: high composition contrast." if is_signature else ""
        effect_visual_clause = eff_meta["visual_cue"] if not sb_b.get("effect_stack") else effect_stack

        # FRONT-LOADED DIRECT-TO-FLOW PROMPT: compact metadata, rich concrete staging, zero budget blowup
        if is_video:
            raw_prompt = (
                f"{beat['prompt_tag']} [{mode} video] "
                f"{action}.{sig_clause} "
                f"{char_clause}"
                f"Setting {loc_ref_tag}({loc_desc}). "
                f"Camera & Lens: {camera_behavior}. Motion: {timing_arc}. "
                f"Lighting: {loc['lighting']}; {atmo_cue}; {mood}. "
                f"Effect: {effect_visual_clause}. Transition: {transition_exit}. "
                f"{compact_palette_clause}. {style_lock_compact}, {style_ref_suffix}.{scene_anchor_clause} "
                f"— {style_neg_guards}"
            )
        else:
            img_cam_clause = (
                f"Camera & Lens: {staging['lens']}; {staging['camera_image']}. "
                if is_image_only
                else (
                    f"Camera & Lens: {staging['lens']}; 16:9 camera tracking — {staging['camera_image']}. "
                    if is_16_9
                    else f"Camera & Lens: {staging['lens']}; {staging['camera_image']}. "
                )
            )
            still_lock = "Single frozen cinematic frame, 100% consistent character face, clothing, lighting, and world with @STYLE_REF_01. " if is_image_only else ""
            raw_prompt = (
                f"{beat['prompt_tag']} "
                f"{action}.{sig_clause} "
                f"{still_lock}"
                f"Visual Intent: {vo_visual_bridge}. "
                f"{char_clause}"
                f"Setting {loc_ref_tag}({loc_desc}; props: {short_props}). "
                f"{img_cam_clause}"
                f"Lighting: {loc['lighting']}; {atmo_cue}; {mood}. "
                f"Depth: {staging['layers']}. {compact_palette_clause}. "
                f"{style_lock_compact}, {style_ref_suffix}.{scene_anchor_clause} "
                f"— {style_neg_guards}"
            )
        raw_prompt = re.sub(r"\s{2,}", " ", raw_prompt).strip()
        raw_fallback = raw_prompt.replace(char_clause, safe_char_clause) if char_clause else raw_prompt
        raw_fallback = re.sub(r"\s{2,}", " ", raw_fallback).strip()

        final_prompt, fixes = sanitize_prompt_anti_dummy_error(
            raw_prompt, lip_sync=lip_sync, has_character=has_char, style_key=style_key, custom_style=custom_style
        )
        safe_fallback, _ = sanitize_prompt_anti_dummy_error(
            raw_fallback, lip_sync=lip_sync, has_character=has_char, style_key=style_key, custom_style=custom_style
        )
        total_auto_fixes += len(fixes)
        if "stripped_vague_hype_adjectives" in fixes:
            hype_adjectives_stripped += 1

        # Keyframe prompt (for 100% Keyframe-First Start-Frame Video Lock)
        expected_keyframe = None
        keyframe_prompt = None
        if is_video:
            expected_keyframe = f"{beat['beat_index']:03d}_scene_{beat['beat_index']:03d}_kf.png"
            kf_cam_clause = (
                f"Camera & Lens: {staging['lens']}; 16:9 camera tracking — {staging['camera_image']}. "
                if is_16_9
                else f"Camera & Lens: {staging['lens']}; {staging['camera_image']}. "
            )
            raw_kf = (
                f"#{beat['beat_index']:03d}_keyframe_{beat['beat_index']:03d} "
                f"Opening frame: {action}.{sig_clause} "
                f"{char_clause}"
                f"Setting {loc_ref_tag}({loc_desc}). "
                f"{kf_cam_clause}"
                f"Lighting: {loc['lighting']}; {atmo_cue}. "
                f"Depth: {staging['layers']}. {compact_palette_clause}. "
                f"{style_lock_compact}, {style_ref_suffix}.{scene_anchor_clause} "
                f"— {style_neg_guards}"
            )
            raw_kf = re.sub(r"\s{2,}", " ", raw_kf).strip()
            keyframe_prompt, _ = sanitize_prompt_anti_dummy_error(
                raw_kf, lip_sync=False, has_character=has_char, style_key=style_key, custom_style=custom_style
            )

        prompts.append({
            "beat_index": beat["beat_index"],
            "time_range": f"{_fmt_ts(beat['start_sec'])}-{_fmt_ts(beat['end_sec'])}",
            "start_sec": beat["start_sec"],
            "end_sec": beat["end_sec"],
            "tag": beat["prompt_tag"],
            "prompt_tag": beat["prompt_tag"],
            "duration_sec": beat.get("duration_sec", 3.0),
            "continuity_state": beat.get("continuity_state", ""),
            "vids_mode": beat.get("vids_mode", ""),
            "edit_source_ref": beat.get("edit_source_ref", ""),
            "shot_title": shot_title,
            "narration": beat["narration"],
            "vo_visual_bridge": vo_visual_bridge,
            "visual_action": action,
            "effect_stack": effect_stack,
            "density": density,
            "is_signature_shot": is_signature,
            "camera_behavior": camera_behavior,
            "timing_arc": timing_arc,
            "transition_exit": transition_exit,
            "expected_filename": beat["expected_filename"],
            "expected_keyframe": expected_keyframe,
            "media_role": beat["media_role"],
            "deepx_media_type": beat["deepx_media_type"],
            "deepx_model": beat["deepx_model"],
            "shot_type": shot_type,
            "visual_style": style_key,
            "motion_profile": beat["motion_profile"],
            "lip_sync": lip_sync,
            "character_refs": char_refs,
            "scene_refs": scene_refs,
            "no_references": no_refs,
            "location_id": loc_id,
            "same_scene_continuity": same_scene_cont,
            "same_scene_as_beat": same_scene_beat,
            "storyboard_directed": bool(bespoke_action),
            "lens": staging["lens"],
            "mood": mood,
            "final_prompt": final_prompt,
            "keyframe_prompt": keyframe_prompt,
            "safe_fallback_prompt": safe_fallback,
            "sanitizer_fixes_applied": fixes,
            "prompt_char_length": len(final_prompt),
        })
        if (idx + 1) % 10 == 0:
            time.sleep(0.001)

    gc.collect()

    # Build Section 2: Master Effects Inventory
    effects_inventory = sorted(effects_usage.values(), key=lambda x: (-x["count"], x["shots"][0]))

    # Build Section 3: Effects Density Map (chunked into 3-4 beat windows)
    density_map: List[Dict[str, Any]] = []
    chunk_sz = 3 if total_beats <= 15 else 4
    for start_i in range(0, len(prompts), chunk_sz):
        chunk = prompts[start_i : start_i + chunk_sz]
        if not chunk:
            continue
        c_dens = Counter(p["density"] for p in chunk)
        dom = "HIGH" if c_dens["HIGH"] >= 2 else ("LOW" if c_dens["LOW"] > c_dens["MEDIUM"] and c_dens["HIGH"] == 0 else "MEDIUM")
        eff_names = list(dict.fromkeys(p["effect_stack"].split("+")[0].strip().lower() for p in chunk))
        dur_c = max(1.0, float(chunk[-1]["end_sec"]) - float(chunk[0]["start_sec"]))
        density_map.append({
            "range": f"{_fmt_ts(chunk[0]['start_sec'])}-{_fmt_ts(chunk[-1]['end_sec'])}",
            "density": dom,
            "summary": ", ".join(eff_names[:4]),
            "shot_count": len(chunk),
            "duration_sec": round(dur_c, 1),
        })

    # Build Section 4: Three-Act Energy Arc
    sig_shots = [p["beat_index"] for p in prompts if p["is_signature_shot"]]
    total_dur = float(prompts[-1]["end_sec"]) if prompts else 0.0
    a1_end = _fmt_ts(total_dur * 0.25)
    a2_end = _fmt_ts(total_dur * 0.80)
    a3_end = _fmt_ts(total_dur)
    energy_arc = [
        f"Act 1 (00:00-{a1_end}) — OPENING HOOK: High-velocity deceleration entry and crisp geographic/character grounding that throws the viewer straight into the voiceover's core stakes.",
        f"Act 2 ({a1_end}-{a2_end}) — CONTROLLED ESCALATION & SIGNATURE MOMENTS: Alternates high-density kinetic reveals with clean low-density optical holds; anchors unforgettable Signature Visual Effect(s) at Shot(s) {', '.join(str(s) for s in sig_shots) if sig_shots else 'mid-arc'}.",
        f"Act 3 ({a2_end}-{a3_end}) — RESOLUTION & LANDING: Kinetic effects intentionally withdraw into calm optical breathing holds so the final narrative revelation lands with documentary gravity.",
    ]

    # Detect near-duplicate consecutive or recycled scene prompts
    duplicate_pairs: List[List[int]] = []
    for i in range(len(action_token_sets)):
        bi, ti = action_token_sets[i]
        if len(ti) < 4:
            continue
        for j in range(i + 1, min(len(action_token_sets), i + 8)):
            bj, tj = action_token_sets[j]
            if len(tj) < 4:
                continue
            sim = len(ti & tj) / max(1, len(ti | tj))
            if sim >= 0.85:
                duplicate_pairs.append([bi, bj])

    ref_beats = [p for p in prompts if not p["no_references"] and p["scene_refs"]]
    at_ref_ok = sum(1 for p in ref_beats if any(f"@{r}" in p["final_prompt"] for r in p["scene_refs"]))
    at_ref_coverage = round(at_ref_ok / max(1, len(ref_beats)), 3) if ref_beats else 1.0

    # High-CTR 16:9 Thumbnail Concepts
    lead_char = script_pkg["character_bible"][0] if script_pkg.get("character_bible") else None
    lead_desc = lead_char["safe_physical_descriptor"] if lead_char else "intense documentary protagonist in period attire"
    lead_id = lead_char["id"] if lead_char else "CHAR_01"
    hero_prop = niche_bible["environment_props"].split(",")[0].strip()

    thumb_templates = [
        f"#THUMB_01 [F1_SPLIT_CONTRAST|16:9|HIGH_CTR] {style_lock_compact} {style_ref_suffix}. Rule of Thirds thumbnail: tight 85mm chest-up of @{lead_id} ({lead_desc}) on right third staring forward with guarded tension; left third frames {hero_prop} cut by stark rim light; uncluttered negative space for post-production title. {compact_palette_clause} — {style_neg_guards}",
        f"#THUMB_02 [F2_SMOKING_GUN_INSERT|16:9|HIGH_CTR] {style_lock_compact} {style_ref_suffix}. Foreground macro + background reveal: crisp close-up of {hero_prop} in warm desk pool while @{lead_id} ({lead_desc}) watches from left third against towering period architecture ({script_pkg['region_lock']}, {script_pkg['era_lock']}). Lighting: {niche_bible['lighting_signature']}. {compact_palette_clause} — {style_neg_guards}",
        f"#THUMB_03 [F3_SPOTLIGHT_SILHOUETTE|16:9|HIGH_CTR] {style_lock_compact} {style_ref_suffix}. Projector-cone silhouette thumbnail: sharp profile of @{lead_id} ({lead_desc}) framed inside a warm spotlight beam cutting across dark slate toward distant crisis skyline. {compact_palette_clause} — {style_neg_guards}",
        f"#THUMB_04 [F4_MONUMENT_SCALE|16:9|HIGH_CTR] {style_lock_compact} {style_ref_suffix}. Split-lit dramatic close-up: 85mm portrait of @{lead_id} ({lead_desc}) lit half in warm key light and half in cool slate shadow, faint rain streaks across foreground, clean opposite third. {compact_palette_clause} — {style_neg_guards}",
    ]

    pack: Dict[str, Any] = {
        "schema": "cartoonx-3d-prompt-pack/v3.0",
        "topic": script_pkg["topic"],
        "niche": niche,
        "visual_style": style_key,
        "style_lock": style_lock,
        "color_palette_bible": color_palette_bible,
        "color_palette_id": palette_id,
        "palette_lock_coverage": round(sum(1 for p in prompts if palette_id in p["final_prompt"]) / max(1, len(prompts)), 3),
        "mode": mode,
        "total_prompts": len(prompts),
        "storyboard_directed_beats": storyboard_directed_beats,
        "vo_bridge_authored_beats": vo_bridge_authored_beats,
        "vo_unmatched_fallback_beats": vo_fallback_beats,
        "recycled_filler_count": recycled_filler_count,
        "hype_adjectives_stripped": hype_adjectives_stripped,
        "duplicate_scene_pairs": duplicate_pairs,
        "at_reference_coverage": at_ref_coverage,
        "sanitizer_total_auto_fixes": total_auto_fixes,
        "signature_shots": sig_shots,
        "density_distribution": dict(density_counts),
        "effects_inventory": effects_inventory,
        "density_map": density_map,
        "energy_arc": energy_arc,
        "zero_dummy_errors_verified": all(
            ("STRICTLY NO text" in p["final_prompt"])
            and ("Camera & Lens:" in p["final_prompt"])
            and ("Lighting:" in p["final_prompt"])
            and (not BANNED_HYPE_RE.search(p["final_prompt"]))
            and (200 <= p["prompt_char_length"] <= 2200)
            for p in prompts
        ),
        "prompts": prompts,
        "thumbnail_prompts": thumb_templates,
    }
    pack["director_blueprint_md"] = render_director_prompt_blueprint_md(pack)
    return pack
