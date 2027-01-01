"""
Backend Subsystem 8: Documentary Animated Caption & Kinetic Typography Engine.

Generates frame-accurate Advanced SubStation Alpha (.ass), SubRip (.srt), and
Clip Polish MCP caption tracks synced word-for-word to `vo_words.json` or beat narration.
Professional documentary animations (zero tacky tilts or oversized boxes):
  - vox_highlight      : Floating ASS vector frosted pill + upward rise + active word amber focus
  - doc_glass_pill     : Editorial frosted glass pill + top hairline accent + dual-tone power focus
  - karaoke_glow       : Dual-layer blurred halo + centisecond ASS \\kf luminous spotlight sweep
  - typewriter_dossier : Frosted dossier card + crimson file tab + blur-snap typewriter & cursor
  - kinetic_punch      : Clean upright elastic spring overshoot bursts + gold emphasis hits
  - viral_reel_pop     : Crisp upright 1-3 word spring pops with refined editorial accents
  - fade               : Silky soft-focus fade-in and fade-out
  - type               : Word-synced floating typewriter reveal with crisp blur snap and cursor
  - smooth_popup       : Smooth upright scale popup (82% -> 103% -> 100%) with soft ambient glow
  - blur_in            : Optical camera focus-pull (\\blur14 -> \\blur0) + subtle settle
  - bounce_left        : Smooth slide-in from left with gentle damped settle
  - bounce_right       : Smooth slide-in from right with gentle damped settle
  - wipe_right         : Clean progressive left-to-right vector \\clip wipe reveal
  - wipe_left          : Clean progressive right-to-left vector \\clip wipe reveal
  - slide_up           : Editorial upward float with soft blur settle
  - flicker            : Calibrated documentary projector title flicker-in settling rock-solid
  - mixed              : Dynamic editorial mix rotating cohesive animations by beat energy
  - none               : Clean text-free master
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .platform_env import choose_ass_font_for_script, find_font_file, resolve_flat_fonts_dir
from .voice_director import _align_tokens_dp

try:
    from PIL import ImageFont  # type: ignore

    HAS_PIL_FONT = True
except ImportError:
    HAS_PIL_FONT = False

CAPTION_STYLES: Dict[str, Dict[str, str]] = {
    "apple_blur_focus": {
        "display_name": "Apple / Linear Optical Blur-Focus Kinetic (Recommended)",
        "description": "Silky optical Gaussian blur-to-sharp word focus pull + active accent color flash settling smoothly into crisp white + optical blur-out exit (zero boxes)",
    },
    "cinema_clean": {
        "display_name": "Cinema Clean Optical Subtitles (Default)",
        "description": "Broadcast floating upright white subtitles with optical blur-in/out, word-synced warm gold flash-to-white settle, and soft shadow halo (zero boxes)",
    },
    "vox_highlight": {
        "display_name": "Vox Documentary Highlight",
        "description": "Tight borderless frosted obsidian pill + smooth rise + active-word amber spotlight",
    },
    "doc_glass_pill": {
        "display_name": "Editorial Frosted Glass Pill",
        "description": "Sleek tight borderless dark-glass pill with subtle flush bottom hairline & power-word emphasis",
    },
    "karaoke_glow": {
        "display_name": "Karaoke Spotlight Sweep",
        "description": "Dual-layer soft ambient glow + progressive word-by-word ASS \\kf sweep synced to voice",
    },
    "typewriter_dossier": {
        "display_name": "Investigative Dossier Reveal",
        "description": "Dossier pill with red file tab + blur-pull typewriter reveal & pulsing cursor",
    },
    "kinetic_punch": {
        "display_name": "Kinetic Documentary Punch",
        "description": "Clean upright 2-4 word elastic spring overshoot bursts with amber numeral hits",
    },
    "viral_reel_pop": {
        "display_name": "Crisp Reel Spring Pop",
        "description": "Fast upright 1-3 word spring overshoot bursts with clean gold/sky accents",
    },
    "fade": {
        "display_name": "Smooth Dissolve Fade",
        "description": "Clean soft-focus fade-in and fade-out with subtle power-word amber highlights",
    },
    "type": {
        "display_name": "Clean Typewriter Reveal",
        "description": "Word-synced floating typewriter reveal with crisp blur snap and subtle cursor",
    },
    "smooth_popup": {
        "display_name": "Smooth Scale Popup",
        "description": "Zero-tilt smooth scale popup (82% -> 103% -> 100%) with soft ambient glow",
    },
    "blur_in": {
        "display_name": "Optical Blur Focus Pull",
        "description": "Cinematic soft-blur to razor-sharp optical focus pull with gentle scale settle",
    },
    "bounce_left": {
        "display_name": "Bounce From Left",
        "description": "Smooth horizontal slide-in from the left with gentle overshoot settle",
    },
    "bounce_right": {
        "display_name": "Bounce From Right",
        "description": "Smooth horizontal slide-in from the right with gentle overshoot settle",
    },
    "wipe_right": {
        "display_name": "Progressive Wipe Right",
        "description": "Sleek left-to-right progressive editorial wipe reveal",
    },
    "wipe_left": {
        "display_name": "Progressive Wipe Left",
        "description": "Sleek right-to-left progressive editorial wipe reveal",
    },
    "slide_up": {
        "display_name": "Editorial Slide Up",
        "description": "Smooth vertical rise with soft blur settle and gentle fade",
    },
    "flicker": {
        "display_name": "Cinema Title Flicker",
        "description": "Tasteful 3-pulse documentary projector flicker-in settling cleanly",
    },
    "mixed": {
        "display_name": "Mixed Editorial Choreography",
        "description": "Art-directed mix of blur_in, slide_up, wipe_right, fade, bounce & popup matched to story energy",
    },
    "none": {
        "display_name": "No Captions",
        "description": "Keep frame strictly free of burnt-in captions",
    },
}

POWER_WORD_RE = re.compile(
    r"^(?:₹|\$|€|£)?\d[\d,\.%]*$|"
    r"^(?:crore|lakh|billion|million|trillion|scam|fraud|secret|raid|arrest|crash|classified|exposed|law|vault|"
    r"missing|vanished|forever|second|seconds|minutes|truth|loyal|loyalty|betrayal|miracle|saved|destiny|karma|"
    r"subscribe|19\d\d|20\d\d|"
    r"तीस|बीस|दस|सौ|हज़ार|हजार|लाख|करोड़|सेकंड|मिनट|सच|सच्ची|राज|राज़|धोखा|क़िस्मत|किस्मत|वफ़ादार|वफादार|"
    r"ख़ाली|खाली|सूखा|बुख़ार|बुखार|ज़मींदार|जमींदार|ब्रेकिंग|न्यूज़|पटरी|क्रैश|कैंसिल|लेट|बंद|बचाने|रोकती|"
    r"सब्सक्राइब|नेकी|मदद|भरोसा|दवाइयों|दवाइयाँ|सीख|फ़ैसला|फैसला|अचानक|तुरंत|असली|तारीफ़|तारीफ)$",
    re.IGNORECASE,
)


def resolve_caption_style(style: str = "cinema_clean") -> str:
    key = (style or "cinema_clean").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "default": "cinema_clean",
        "apple": "apple_blur_focus",
        "apple_kinetic": "apple_blur_focus",
        "linear": "apple_blur_focus",
        "optical": "apple_blur_focus",
        "focus": "apple_blur_focus",
        "kinetic_blur": "apple_blur_focus",
        "clean": "cinema_clean",
        "cinema": "cinema_clean",
        "netflix": "cinema_clean",
        "broadcast": "cinema_clean",
        "simple": "cinema_clean",
        "vox": "vox_highlight",
        "documentary": "cinema_clean",
        "glass": "doc_glass_pill",
        "pill": "doc_glass_pill",
        "glass_pill": "doc_glass_pill",
        "karaoke": "karaoke_glow",
        "glow": "karaoke_glow",
        "dossier": "typewriter_dossier",
        "typewriter": "typewriter_dossier",
        "noir": "typewriter_dossier",
        "punch": "kinetic_punch",
        "kinetic": "kinetic_punch",
        "viral": "viral_reel_pop",
        "reel": "viral_reel_pop",
        "reels": "viral_reel_pop",
        "shorts": "viral_reel_pop",
        "pop": "viral_reel_pop",
        "smooth_fade": "fade",
        "dissolve": "fade",
        "typing": "type",
        "type_reveal": "type",
        "popup": "smooth_popup",
        "pop_up": "smooth_popup",
        "smooth_pop": "smooth_popup",
        "blur": "blur_in",
        "blur_focus": "blur_in",
        "focus_pull": "blur_in",
        "bounce": "bounce_right",
        "slide_right": "bounce_right",
        "bounce_in_right": "bounce_right",
        "slide_left": "bounce_left",
        "bounce_in_left": "bounce_left",
        "wipe": "wipe_right",
        "wipe_in": "wipe_right",
        "rise": "slide_up",
        "float_up": "slide_up",
        "cinema_flicker": "flicker",
        "mix": "mixed",
        "mixed_editorial": "mixed",
        "auto": "mixed",
        "off": "none",
        "false": "none",
    }
    key = aliases.get(key, key)
    return key if key in CAPTION_STYLES else "cinema_clean"


def _ass_ts(sec: float) -> str:
    s = max(0.0, float(sec))
    h, rem = divmod(s, 3600.0)
    m, sec_rem = divmod(rem, 60.0)
    return f"{int(h)}:{int(m):02d}:{sec_rem:05.2f}"


def _srt_ts(sec: float) -> str:
    s = max(0.0, float(sec))
    h, rem = divmod(s, 3600.0)
    m, sec_rem = divmod(rem, 60.0)
    whole = int(sec_rem)
    ms = int(round((sec_rem - whole) * 1000))
    if ms >= 1000:
        whole += 1
        ms -= 1000
    return f"{int(h):02d}:{int(m):02d}:{whole:02d},{ms:03d}"


def _escape_ass(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def _has_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in text)


def _visual_char_len(text: str) -> float:
    """Count visual advance glyphs accurately (ignoring Devanagari combining matras & virama)."""
    total = 0.0
    for ch in text:
        if unicodedata.combining(ch) or ch in ("\u094d", "\u093e", "\u093f", "\u0940", "\u0941", "\u0942", "\u0947", "\u0948", "\u094b", "\u094c", "\u0902", "\u0901", "\u0903"):
            if ch in ("\u093e", "\u093f", "\u0940", "\u094b", "\u094c"):
                total += 0.35
            continue
        total += 0.45 if ch == " " else 1.0
    return max(1.0, total)


def _measure_text_width(text: str, font_sz: int, font_name: str, style_key: str) -> int:
    """Measure pixel width accurately for both Devanagari and Latin (prevents oversized empty pills)."""
    if HAS_PIL_FONT:
        file_order: List[str] = []
        if "Baloo" in font_name:
            file_order.extend(["Baloo2-Bold.ttf", "NotoSansDevanagari-Bold.ttf"])
        elif "Devanagari" in font_name or "Kohinoor" in font_name:
            file_order.extend(["NotoSansDevanagari-Bold.ttf", "Baloo2-Bold.ttf", "NotoSansDevanagari-VF.ttf"])
        elif "Space Mono" in font_name:
            file_order.append("SpaceMono-Bold.ttf")
        elif "Montserrat" in font_name:
            file_order.extend(["Montserrat-Bold.ttf", "Manrope-Bold.ttf"])
        elif "Playfair" in font_name:
            file_order.extend(["PlayfairDisplay-Bold.ttf", "Lora-Bold.ttf"])
        elif "Lora" in font_name:
            file_order.extend(["Lora-Bold.ttf", "PlayfairDisplay-Bold.ttf"])
        else:
            file_order.extend(["Manrope-Bold.ttf", "Montserrat-Bold.ttf"])
        for fname in file_order:
            fp = find_font_file(fname)
            if not fp:
                continue
            try:
                font = ImageFont.truetype(str(fp), size=font_sz)
                # libass renders Devanagari slightly tighter than PIL unshaped advance
                raw_w = float(font.getlength(text))
                if _has_devanagari(text):
                    raw_w *= 0.84
                return max(40, int(round(raw_w)))
            except Exception:
                continue
    if _has_devanagari(text):
        char_factor = 0.44
    else:
        char_factor = 0.58 if style_key == "typewriter_dossier" else (0.54 if font_name == "Montserrat" else 0.50)
    return max(40, int(round(_visual_char_len(text) * font_sz * char_factor)))


def _choose_font_family(script_text: str, caption_style: str, assets_root: Optional[Path] = None) -> str:
    """Select universal bundled flat static-bold studio fonts so Android Phone, Linux, Windows & macOS render pixel-identically."""
    family, _ = choose_ass_font_for_script(script_text, style_key=caption_style, role="caption", assets_root=assets_root)
    return family


def _ass_rounded_rect(w: int, h: int, r: int = 12) -> str:
    """Return an ASS {\\p1} Bezier rounded-rectangle vector path centered via \\an5."""
    r = max(2, min(r, w // 2 - 1, h // 2 - 1))
    return (
        f"m {r} 0 "
        f"l {w - r} 0 "
        f"b {w} 0 {w} 0 {w} {r} "
        f"l {w} {h - r} "
        f"b {w} {h} {w} {h} {w - r} {h} "
        f"l {r} {h} "
        f"b 0 {h} 0 {h} 0 {h - r} "
        f"l 0 {r} "
        f"b 0 0 0 0 {r} 0"
    )


def _ass_rect(w: int, h: int) -> str:
    return f"m 0 0 l {w} 0 l {w} {h} l 0 {h}"


def _build_word_timeline(script_pkg: Dict[str, Any], vo_words: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """Return exact sequential word timing entries matching all script narration words."""
    beats = script_pkg.get("beats", [])
    raw_tokens: List[Tuple[str, int, str]] = []
    for b in beats:
        ov_place = b.get("overlay", {}).get("placement", "none")
        for tok in re.split(r"\s+", b.get("narration", "").strip()):
            if tok:
                raw_tokens.append((tok, int(b["beat_index"]), ov_place))

    if vo_words and raw_tokens:
        if len(vo_words) >= len(raw_tokens) and len(vo_words) == len(raw_tokens):
            aligned = vo_words
        else:
            asr_tuples = [
                (str(vw.get("word", "")), float(vw.get("start", 0.0)), float(vw.get("end", 0.0)))
                for vw in vo_words
                if str(vw.get("word", "")).strip()
            ]
            total_dur = max(float(script_pkg.get("estimated_runtime_sec") or 0.0), asr_tuples[-1][2] if asr_tuples else 0.0)
            aligned = _align_tokens_dp([tok for tok, _, _ in raw_tokens], asr_tuples, total_dur) if asr_tuples else []
        if len(aligned) == len(raw_tokens):
            out: List[Dict[str, Any]] = []
            for (tok, bi, ov_place), vw in zip(raw_tokens, aligned):
                st = float(vw.get("start", 0.0))
                en = max(st + 0.06, float(vw.get("end", st + 0.25)))
                out.append({"word": tok, "start": round(st, 3), "end": round(en, 3), "beat_index": bi, "overlay_placement": ov_place})
            return out

    out = []
    for b in beats:
        b_words = [t for t in re.split(r"\s+", b.get("narration", "").strip()) if t]
        if not b_words:
            continue
        b_st = float(b["start_sec"])
        b_dur = max(0.3, float(b["duration_sec"]))
        weights = [max(2.0, _visual_char_len(w)) + (3.0 if w.endswith((".", "!", "?", "।", ",")) else 0.0) for w in b_words]
        w_sum = sum(weights) or 1.0
        cur = b_st
        ov_place = b.get("overlay", {}).get("placement", "none")
        for tok, wt in zip(b_words, weights):
            span = (wt / w_sum) * b_dur
            out.append({"word": tok, "start": round(cur, 3), "end": round(cur + span, 3), "beat_index": int(b["beat_index"]), "overlay_placement": ov_place})
            cur += span
    return out


def _group_phrases(
    word_items: List[Dict[str, Any]],
    caption_style: str,
    aspect_ratio: str,
    lock_to_beats: bool = True,
) -> List[List[Dict[str, Any]]]:
    """Group sequential words into crisp single-line phrases strictly locked to scene beat boundaries (zero cut-bleed)."""
    is_vertical = aspect_ratio == "9:16"
    if caption_style == "viral_reel_pop":
        max_words = 2 if is_vertical else 3
        max_chars = 16 if is_vertical else 22
    elif caption_style in ("kinetic_punch", "bounce_left", "bounce_right", "smooth_popup", "flicker", "blur_in", "wipe_right", "wipe_left", "slide_up", "mixed"):
        max_words = 3 if is_vertical else 4
        max_chars = 22 if is_vertical else 30
    else:
        max_words = 4 if is_vertical else 6
        max_chars = 22 if is_vertical else 40

    # Partition strictly by beat_index so captions NEVER bleed across scene cuts (Train/Sparrow cinema standard!)
    buckets: List[List[Dict[str, Any]]] = []
    if lock_to_beats:
        cur_beat: Optional[int] = None
        for item in word_items:
            w = str(item.get("word") or "").strip()
            if not w or w == "—":
                continue
            bi = int(item.get("beat_index", 0))
            if not buckets or bi != cur_beat:
                buckets.append([item])
                cur_beat = bi
            else:
                buckets[-1].append(item)
    else:
        buckets = [[it for it in word_items if str(it.get("word") or "").strip() not in ("", "—")]]

    phrases: List[List[Dict[str, Any]]] = []
    for bucket in buckets:
        b_phrases: List[List[Dict[str, Any]]] = []
        cur: List[Dict[str, Any]] = []
        cur_chars = 0.0
        for item in bucket:
            w = item["word"]
            vlen = _visual_char_len(w)
            next_chars = cur_chars + (1.0 if cur else 0.0) + vlen
            if cur and (len(cur) >= max_words or next_chars > max_chars):
                b_phrases.append(cur)
                cur = [item]
                cur_chars = vlen
            else:
                cur.append(item)
                cur_chars = next_chars
            if w.endswith((".", "!", "?", "।", ";", "—", ",")) and len(cur) >= 2:
                b_phrases.append(cur)
                cur = []
                cur_chars = 0.0
        if cur:
            # Merge single trailing orphan word into previous phrase INSIDE the same beat only
            if len(cur) == 1 and b_phrases and len(b_phrases[-1]) <= max_words:
                prev_len = sum(_visual_char_len(x["word"]) + 1.0 for x in b_phrases[-1])
                if prev_len + _visual_char_len(cur[0]["word"]) <= max_chars + 7:
                    b_phrases[-1].extend(cur)
                    cur = []
            if cur:
                b_phrases.append(cur)
        phrases.extend(b_phrases)
    return phrases


def _choose_mixed_phrase_anim(p_idx: int, beat_meta: Dict[str, Any]) -> str:
    role = beat_meta.get("story_beat_role", "grounded_progression")
    energy = beat_meta.get("pacing_energy", "steady_build")
    if p_idx == 1 or role == "cold_open_hook":
        return "blur_in" if p_idx % 2 == 1 else "cinema_clean"
    if energy == "climax_surge" or role == "climax_surge":
        cycle = ("cinema_clean", "smooth_popup", "wipe_right", "slide_up")
        return cycle[p_idx % len(cycle)]
    if role == "revelation_twist":
        return "blur_in" if p_idx % 2 == 0 else "fade"
    if role == "circular_aftermath" or energy == "breathing_hold":
        return "fade" if p_idx % 2 == 0 else "cinema_clean"
    cycle = ("cinema_clean", "slide_up", "fade", "blur_in", "cinema_clean", "wipe_right")
    return cycle[(p_idx - 1) % len(cycle)]


def generate_documentary_captions(
    script_pkg: Dict[str, Any],
    vo_words: Optional[List[Dict[str, Any]]],
    width: int,
    height: int,
    caption_style: str = "cinema_clean",
    output_dir: Optional[Path] = None,
    assets_root: Optional[Path] = None,
    cta_text: str = "",
    cta_start_sec: Optional[float] = None,
    custom_power_words: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Build multi-layer animated ASS + SRT documentary captions (Train/Sparrow Cinema Clean Gold Standard + Android Font Parity)."""
    style_key = resolve_caption_style(caption_style)
    if style_key == "none":
        return {"style": "none", "enabled": False, "phrase_count": 0, "word_count": 0, "events": [], "ass_path": None, "srt_path": None}

    word_items = _build_word_timeline(script_pkg, vo_words)
    aspect = script_pkg.get("aspect_ratio", "16:9")
    is_vert = aspect == "9:16" or height > width
    phrases = _group_phrases(word_items, style_key, aspect, lock_to_beats=True)
    full_text = " ".join(w["word"] for w in word_items)
    font_name, flat_fonts_dir = choose_ass_font_for_script(full_text, style_key=style_key, role="caption", assets_root=assets_root)
    cta_font, _ = choose_ass_font_for_script(cta_text or "Subscribe", style_key="cinema_clean", role="caption", assets_root=assets_root)
    beat_by_idx = {int(b["beat_index"]): b for b in script_pkg.get("beats", [])}
    total_dur = max(
        float(script_pkg.get("estimated_runtime_sec") or 0.0),
        float(word_items[-1]["end"]) if word_items else 0.0,
    )

    extra_pwr = {str(w).strip().lower() for w in (custom_power_words or []) if str(w).strip()}

    def _is_power_word(raw_w: str) -> bool:
        tok = raw_w.strip(".,!?:;—।\"'()[]")
        if not tok:
            return False
        if tok.lower() in extra_pwr:
            return True
        return bool(POWER_WORD_RE.match(tok))

    # Calibrated per-aspect scaling: 9:16 uses 1080x1920 mobile-first bold baseline (76px crisp font, 325px Reels/Shorts safe zone!)
    # 16:9 uses 1920x1080 baseline (52px crisp font, 70px cinema safe zone)
    if is_vert:
        v_scale = height / 1920.0
        scale = v_scale
        if style_key in ("kinetic_punch", "viral_reel_pop", "bounce_left", "bounce_right", "smooth_popup", "blur_in", "wipe_right", "wipe_left", "slide_up", "flicker", "mixed"):
            font_sz = max(36, int(round(78 * v_scale)))
        elif style_key in ("apple_blur_focus", "cinema_clean"):
            font_sz = max(36, int(round(76 * v_scale)))
        elif style_key in ("typewriter_dossier", "type"):
            font_sz = max(30, int(round(62 * v_scale)))
        else:
            font_sz = max(34, int(round(72 * v_scale)))
        margin_v = int(round(325 * v_scale))
        margin_lr = int(round(56 * v_scale))
    else:
        scale = height / 1080.0
        if style_key in ("kinetic_punch", "viral_reel_pop", "bounce_left", "bounce_right", "smooth_popup", "blur_in", "wipe_right", "wipe_left", "slide_up", "flicker", "mixed"):
            font_sz = max(26, int(round(54 * scale)))
        elif style_key in ("apple_blur_focus", "cinema_clean"):
            font_sz = max(26, int(round(52 * scale)))
        elif style_key in ("typewriter_dossier", "type"):
            font_sz = max(22, int(round(42 * scale)))
        else:
            font_sz = max(24, int(round(48 * scale)))
        margin_v = int(round(70 * scale))
        margin_lr = int(round(48 * scale))

    pos_x = width // 2
    pos_y = height - margin_v

    # ASS BGR color formatting (&HBBGGRR&)
    primary = "&H00FFFFFF"       # crisp pure white
    highlight = "&H0024BFFB"     # warm editorial sunlit gold (#FBBF24)
    cyan = "&H00F8BD38"          # crisp slate sky (#38BDF8)
    accent = "&H004444EF"        # understated crimson (#EF4444)
    secondary = "&H00E2E8F0"     # pre-sweep slate-white
    outline_col = "&H180B100D"   # deep crisp charcoal-olive outline (high contrast on bright sunlit & dark scenes)
    pill_fill = "&H000D0B09"     # deep translucent obsidian glass

    spacing = 0 if (_has_devanagari(full_text) or "Devanagari" in font_name or "Baloo" in font_name or "Khand" in font_name) else 0.3
    cta_sz = max(24, int(round((42 * (height / 1920.0)) if is_vert else (32 * (height / 1080.0)))))

    header = "\n".join([
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Pill,{font_name},{font_sz},{pill_fill},{pill_fill},&HFF000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1",
        f"Style: Glow,{font_name},{font_sz},&H00000000,&H00000000,&H00080D0A,&H00000000,-1,0,0,0,100,100,{spacing},0,1,7.2,0,2,{margin_lr},{margin_lr},{margin_v},1",
        f"Style: DocCap,{font_name},{font_sz},{primary},{secondary},{outline_col},&H58080D0A,-1,0,0,0,100,100,{spacing},0,1,3.6,2.8,2,{margin_lr},{margin_lr},{margin_v},1",
        f"Style: CtaTag,{cta_font},{cta_sz},&H00FFFFFF,&H00FFFFFF,&H22080D0A,&H60080D0A,-1,0,0,0,100,100,0.4,0,1,2.0,1.0,5,32,32,40,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])

    ass_lines: List[str] = [header]
    srt_blocks: List[str] = []
    caption_events: List[Dict[str, Any]] = []

    for p_idx, group in enumerate(phrases, start=1):
        p_start = float(group[0]["start"])
        raw_end = float(group[-1]["end"])
        next_start = float(phrases[p_idx][0]["start"]) if p_idx < len(phrases) else total_dur
        beat_meta = beat_by_idx.get(int(group[0]["beat_index"]), {})
        beat_end_cap = float(beat_meta.get("end_sec") or total_dur)
        next_is_same_beat = (p_idx < len(phrases)) and (int(phrases[p_idx][0]["beat_index"]) == int(group[0]["beat_index"]))
        hard_end = next_start if next_is_same_beat else min(next_start, beat_end_cap)
        p_end = min(hard_end, max(p_start + 0.36, raw_end + 0.14))
        if p_end <= p_start + 0.08:
            p_end = min(hard_end, max(p_start + 0.16, raw_end)) if hard_end >= p_start + 0.05 else max(p_start + 0.08, hard_end)
        plain_text = " ".join(g["word"] for g in group)
        has_intro_collision = any(g.get("overlay_placement") == "intro_center" for g in group)
        y_target = (height - int(round((110 if is_vert else 58) * scale))) if has_intro_collision else pos_y
        text_w_px = _measure_text_width(plain_text, font_sz, font_name, style_key)
        box_h = max(34, int(round(font_sz * 1.38)))
        box_w = min(width - 96, max(96, int(round(text_w_px + font_sz * 0.72))))
        box_cy = y_target - int(round(font_sz * 0.44))
        rise_px = int(round(14 * scale))

        eff_style = _choose_mixed_phrase_anim(p_idx, beat_meta) if style_key == "mixed" else style_key

        srt_blocks.append(f"{p_idx}\n{_srt_ts(p_start)} --> {_srt_ts(p_end)}\n{plain_text}\n")
        caption_events.append({
            "index": p_idx,
            "beat_index": int(group[0]["beat_index"]),
            "start_sec": round(p_start, 3),
            "end_sec": round(p_end, 3),
            "text": plain_text,
            "style": eff_style,
            "words": [{"word": g["word"], "start": g["start"], "end": g["end"]} for g in group],
        })
        # Zero-repeat text rule: suppress bottom ASS subtitle ONLY on full-center blur_type_card,
        # OR when an overlay actually duplicates >=50% of the spoken phrase words (never blank out narration just because a small top location/time pin exists!).
        covered_ecs = [
            (beat_by_idx.get(int(g.get("beat_index", -1)), {}).get("evidence_cutout") or {})
            for g in group
        ]
        covered_designs = {str(ec.get("design") or "") for ec in covered_ecs if ec}
        if "blur_type_card" in covered_designs:
            continue
        if covered_designs & {"speech_bubble", "thought_bubble", "editorial_kpi_transparent", "minimal_type_pin", "creative_callout_transparent", "editorial_frosted_callout"}:
            phrase_toks = {
                t.strip(".,!?;:\"'“”()[]।")
                for t in plain_text.lower().split()
                if len(t.strip(".,!?;:\"'“”()[]।")) >= 2 or "%" in t
            }
            cutout_toks: set = set()
            for ec in covered_ecs:
                if ec.get("design") in ("speech_bubble", "thought_bubble", "editorial_kpi_transparent", "minimal_type_pin", "creative_callout_transparent", "editorial_frosted_callout"):
                    raw_ec = f"{ec.get('headline') or ''} {ec.get('label') or ''}"
                    cutout_toks.update(
                        t.strip(".,!?;:\"'“”()[]।")
                        for t in raw_ec.lower().split()
                        if len(t.strip(".,!?;:\"'“”()[]।")) >= 2 or "%" in t
                    )
            overlap = len(phrase_toks & cutout_toks)
            if phrase_toks and (overlap / float(len(phrase_toks))) >= 0.50:
                continue

        def _styled_words(uppercase: bool = False) -> str:
            parts: List[str] = []
            for wi, g in enumerate(group):
                raw_w = g["word"].upper() if uppercase else g["word"]
                w_esc = _escape_ass(raw_w)
                is_pw = _is_power_word(g["word"])
                if is_pw or (len(group) > 1 and wi == len(group) - 1 and eff_style in ("viral_reel_pop", "kinetic_punch")):
                    parts.append(f"{{\\1c{highlight}}}{w_esc}{{\\1c{primary}}}")
                else:
                    parts.append(w_esc)
            return " ".join(parts)

        if eff_style in ("apple_blur_focus", "cinema_clean"):
            # Train/Sparrow Gold-Standard Lookahead Optical Blur-Focus Captions:
            # Upcoming words in the phrase start softly visible (\alpha&H68&\blur0.8), illuminate crisply to
            # warm editorial gold (#FBBF24) at the EXACT millisecond spoken, then settle cleanly back to pure white
            # (while power words hold golden highlight), followed by a silky optical blur-out exit!
            phrase_dur_ms = max(320, int(round((p_end - p_start) * 1000)))
            out_ms = min(200, max(100, phrase_dur_ms // 5))
            out_st = max(120, phrase_dur_ms - out_ms)
            word_tokens: List[str] = []
            glow_tokens: List[str] = []
            for wi, g in enumerate(group):
                w_esc = _escape_ass(g["word"])
                raw_rel = max(0, int(round((float(g["start"]) - p_start) * 1000)))
                rel_st = min(max(0, out_st - 100), raw_rel)
                rel_in_en = min(out_st, max(rel_st + 55, rel_st + 165))
                is_power = _is_power_word(g["word"])
                next_st = (
                    int(round((float(group[wi + 1]["start"]) - p_start) * 1000))
                    if wi + 1 < len(group)
                    else out_st
                )
                settle_st = min(out_st, max(rel_in_en + 25, next_st))
                settle_en = min(out_st, settle_st + 190)
                final_col = highlight if is_power else primary
                settle_tag = (
                    f"\\t({settle_st},{settle_en},\\1c{final_col})"
                    if settle_en > settle_st and wi + 1 < len(group)
                    else (f"\\t({min(out_st - 10, rel_in_en + 110)},{out_st},\\1c{final_col})" if (not is_power and rel_in_en + 110 < out_st) else "")
                )
                glow_tokens.append(
                    f"{{\\alpha&HAA&\\blur12\\t({rel_st},{rel_in_en},0.45,\\alpha&H68&\\blur9)\\t({out_st},{phrase_dur_ms},\\blur15\\alpha&HFF&)}}{w_esc}"
                )
                tok_tag = (
                    f"{{\\alpha&H68&\\blur0.8\\1c{primary}"
                    f"\\t({rel_st},{rel_in_en},0.45,\\alpha&H00&\\blur0.4\\1c{highlight})"
                    f"{settle_tag}"
                    f"\\t({out_st},{phrase_dur_ms},\\blur11\\alpha&HFF&)}}{w_esc}"
                )
                word_tokens.append(tok_tag)

            motion = (
                f"{{\\an2\\move({pos_x},{y_target + rise_px},{pos_x},{y_target},0,210)"
                f"\\fscx103\\fscy103\\t(0,210,0.45,\\fscx100\\fscy100)"
                f"\\t(210,{out_st},\\fscx101.5\\fscy101.5)}}"
            )
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Glow,,0,0,0,,{motion}{' '.join(glow_tokens)}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(p_end)},DocCap,,0,0,0,,{motion}{' '.join(word_tokens)}")

        elif eff_style == "vox_highlight":
            pill_vec = _ass_rounded_rect(box_w, box_h, r=max(8, int(round(12 * scale))))
            pill_anim = (
                f"{{\\an5\\move({pos_x},{box_cy + rise_px},{pos_x},{box_cy},0,140)"
                f"\\1c{pill_fill}\\1a&H3E&\\bord0\\blur2.2\\fad(70,60)\\p1}}{pill_vec}{{\\p0}}"
            )
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Pill,,0,0,0,,{pill_anim}")

            for wi, active in enumerate(group):
                w_st = float(active["start"])
                w_en = float(active["end"]) if wi == len(group) - 1 else float(group[wi + 1]["start"])
                w_en = max(w_st + 0.05, w_en)
                rendered_words: List[str] = []
                for j, g in enumerate(group):
                    w_esc = _escape_ass(g["word"])
                    is_power = bool(POWER_WORD_RE.match(g["word"].strip(".,!?:;\"'")))
                    if j == wi:
                        col = accent if is_power else highlight
                        rendered_words.append(f"{{\\1c{col}\\b1}}{w_esc}{{\\1c{primary}}}")
                    elif is_power:
                        rendered_words.append(f"{{\\1c{highlight}}}{w_esc}{{\\1c{primary}}}")
                    else:
                        rendered_words.append(w_esc)
                if wi == 0:
                    motion = f"\\move({pos_x},{y_target + rise_px},{pos_x},{y_target},0,140)\\blur2\\t(0,110,\\blur0)\\fad(70,0)"
                elif wi == len(group) - 1:
                    motion = f"\\pos({pos_x},{y_target})\\fad(0,60)"
                else:
                    motion = f"\\pos({pos_x},{y_target})"
                ass_lines.append(f"Dialogue: 1,{_ass_ts(w_st)},{_ass_ts(w_en)},DocCap,,0,0,0,,{{\\an2{motion}}}{' '.join(rendered_words)}")

        elif eff_style == "doc_glass_pill":
            pill_vec = _ass_rounded_rect(box_w, box_h, r=max(10, int(round(14 * scale))))
            rule_w = max(56, box_w - int(round(36 * scale)))
            rule_vec = _ass_rect(rule_w, max(2, int(round(2.5 * scale))))
            pill_anim = (
                f"{{\\an5\\move({pos_x},{box_cy + rise_px},{pos_x},{box_cy},0,150)"
                f"\\1c&H120E0B&\\1a&H3C&\\bord0\\blur2.0\\fad(75,65)\\p1}}{pill_vec}{{\\p0}}"
            )
            bot_y = box_cy + (box_h // 2) - 2
            rule_anim = (
                f"{{\\an5\\move({pos_x},{bot_y + rise_px},{pos_x},{bot_y},0,150)"
                f"\\1c{highlight}\\1a&H28&\\bord0\\fscx12\\t(40,220,\\fscx100)\\fad(75,65)\\p1}}{rule_vec}{{\\p0}}"
            )
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Pill,,0,0,0,,{pill_anim}")
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Pill,,0,0,0,,{rule_anim}")
            body = _styled_words()
            txt_anim = (
                f"{{\\an2\\move({pos_x},{y_target + rise_px},{pos_x},{y_target},0,150)"
                f"\\blur2\\t(0,115,\\blur0)\\fad(75,65)}}"
            )
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(p_end)},DocCap,,0,0,0,,{txt_anim}{body}")

        elif eff_style == "karaoke_glow":
            chunks: List[str] = []
            glow_chunks: List[str] = []
            for g in group:
                cs = max(8, int(round((float(g["end"]) - float(g["start"])) * 100)))
                w_esc = _escape_ass(g["word"])
                col = accent if POWER_WORD_RE.match(g["word"].strip(".,!?:;\"'")) else highlight
                chunks.append(f"{{\\1c{col}\\kf{cs}}}{w_esc}")
                glow_chunks.append(f"{{\\1c{col}\\kf{cs}}}{w_esc}")
            glow_anim = f"{{\\an2\\pos({pos_x},{y_target})\\blur7\\1a&H7A&\\3a&H88&\\fscx96\\fscy96\\t(0,110,\\fscx100\\fscy100)\\fad(60,60)}}"
            main_anim = f"{{\\an2\\pos({pos_x},{y_target})\\fscx96\\fscy96\\t(0,110,\\fscx100\\fscy100)\\fad(60,60)}}"
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Glow,,0,0,0,,{glow_anim}{' '.join(glow_chunks)}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(p_end)},DocCap,,0,0,0,,{main_anim}{' '.join(chunks)}")

        elif eff_style == "typewriter_dossier":
            pill_vec = _ass_rounded_rect(box_w, box_h, r=6)
            tab_w = max(5, int(round(6 * scale)))
            pill_anim = (
                f"{{\\an5\\pos({pos_x},{box_cy})\\1c&H12100E&\\1a&H26&\\3c&H38322C&\\3a&H45&\\fad(50,55)\\p1}}{pill_vec}{{\\p0}}"
            )
            tab_x = pos_x - (box_w // 2) + (tab_w // 2) + 2
            tab_vec = _ass_rect(tab_w, max(20, box_h - 8))
            tab_anim = f"{{\\an5\\pos({tab_x},{box_cy})\\1c{accent}\\1a&H10&\\bord0\\fad(50,55)\\p1}}{tab_vec}{{\\p0}}"
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Pill,,0,0,0,,{pill_anim}")
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Pill,,0,0,0,,{tab_anim}")

            for wi, active in enumerate(group):
                w_st = float(active["start"])
                w_en = float(active["end"]) if wi == len(group) - 1 else float(group[wi + 1]["start"])
                w_en = max(w_st + 0.05, w_en)
                prefix = " ".join(_escape_ass(g["word"]) for g in group[:wi])
                cur_w = _escape_ass(active["word"])
                lead = (prefix + " ") if prefix else ""
                fade = "\\fad(40,0)" if wi == 0 else ("\\fad(0,50)" if wi == len(group) - 1 else "")
                cursor = f"{{\\1c{accent}}}_{{\\1c{primary}}}" if wi < len(group) - 1 else ""
                line = f"{{\\an2\\pos({pos_x},{y_target}){fade}}}{lead}{{\\1c{highlight}\\blur5\\t(0,95,\\blur0)}}{cur_w}{cursor}"
                ass_lines.append(f"Dialogue: 1,{_ass_ts(w_st)},{_ass_ts(w_en)},DocCap,,0,0,0,,{line}")

        elif eff_style in ("kinetic_punch", "viral_reel_pop"):
            text_upper = _styled_words(uppercase=(not _has_devanagari(plain_text)))
            glow_anim = (
                f"{{\\an2\\pos({pos_x},{y_target})\\blur7\\1a&H84&\\3a&H88&"
                f"\\fscx86\\fscy86\\t(0,95,\\fscx104\\fscy104)\\t(95,200,\\fscx100\\fscy100)\\fad(40,55)}}"
            )
            elastic = (
                f"{{\\an2\\pos({pos_x},{y_target})"
                f"\\fscx86\\fscy86\\t(0,95,\\fscx104\\fscy104)\\t(95,200,\\fscx100\\fscy100)\\fad(40,55)}}"
            )
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Glow,,0,0,0,,{glow_anim}{text_upper}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(p_end)},DocCap,,0,0,0,,{elastic}{text_upper}")

        elif eff_style == "fade":
            body = _styled_words()
            fade_glow = f"{{\\an2\\pos({pos_x},{y_target})\\blur7\\1a&H82&\\3a&H8A&\\fad(170,135)}}"
            fade_main = f"{{\\an2\\pos({pos_x},{y_target})\\blur2\\t(0,150,\\blur0)\\fad(170,135)}}"
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Glow,,0,0,0,,{fade_glow}{body}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(p_end)},DocCap,,0,0,0,,{fade_main}{body}")

        elif eff_style == "type":
            for wi, active in enumerate(group):
                w_st = float(active["start"])
                w_en = float(active["end"]) if wi == len(group) - 1 else float(group[wi + 1]["start"])
                w_en = max(w_st + 0.05, w_en)
                prefix = " ".join(_escape_ass(g["word"]) for g in group[:wi])
                cur_w = _escape_ass(active["word"])
                lead = (prefix + " ") if prefix else ""
                fade = "\\fad(35,0)" if wi == 0 else ("\\fad(0,75)" if wi == len(group) - 1 else "")
                cursor = f"{{\\1c{highlight}}}_{{\\1c{primary}}}" if wi < len(group) - 1 else ""
                line = f"{{\\an2\\pos({pos_x},{y_target}){fade}}}{lead}{{\\1c{highlight}\\blur3\\t(0,90,\\blur0)}}{cur_w}{cursor}"
                glow_line = f"{{\\an2\\pos({pos_x},{y_target})\\blur7\\1a&H82&\\3a&H8A&{fade}}}{lead}{cur_w}"
                ass_lines.append(f"Dialogue: 0,{_ass_ts(w_st)},{_ass_ts(w_en)},Glow,,0,0,0,,{glow_line}")
                ass_lines.append(f"Dialogue: 1,{_ass_ts(w_st)},{_ass_ts(w_en)},DocCap,,0,0,0,,{line}")

        elif eff_style in ("bounce_left", "bounce_right"):
            body = _styled_words()
            dur_p = max(0.24, p_end - p_start)
            t_hit = min(p_start + 0.15, p_start + dur_p * 0.45)
            dx_in = int(round(135 * scale))
            dx_over = int(round(18 * scale))
            sign = -1 if eff_style == "bounce_left" else 1
            x_start = pos_x + sign * dx_in
            x_over = pos_x - sign * dx_over
            g1 = f"{{\\an2\\move({x_start},{y_target},{x_over},{y_target})\\blur7\\1a&H7E&\\3a&H88&\\fad(40,0)}}"
            m1 = f"{{\\an2\\move({x_start},{y_target},{x_over},{y_target})\\fad(40,0)}}"
            g2 = f"{{\\an2\\move({x_over},{y_target},{pos_x},{y_target},0,120)\\blur7\\1a&H7E&\\3a&H88&\\fad(0,70)}}"
            m2 = f"{{\\an2\\move({x_over},{y_target},{pos_x},{y_target},0,120)\\fad(0,70)}}"
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(t_hit)},Glow,,0,0,0,,{g1}{body}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(t_hit)},DocCap,,0,0,0,,{m1}{body}")
            ass_lines.append(f"Dialogue: 0,{_ass_ts(t_hit)},{_ass_ts(p_end)},Glow,,0,0,0,,{g2}{body}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(t_hit)},{_ass_ts(p_end)},DocCap,,0,0,0,,{m2}{body}")

        elif eff_style == "blur_in":
            body = _styled_words()
            b_glow = (
                f"{{\\an2\\pos({pos_x},{y_target})\\blur16\\fscx106\\fscy106"
                f"\\t(0,220,\\blur7\\fscx100\\fscy100)\\1a&H82&\\3a&H8A&\\fad(150,110)}}"
            )
            b_main = (
                f"{{\\an2\\pos({pos_x},{y_target})\\blur14\\fscx106\\fscy106"
                f"\\t(0,220,\\blur0\\fscx100\\fscy100)\\fad(150,110)}}"
            )
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Glow,,0,0,0,,{b_glow}{body}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(p_end)},DocCap,,0,0,0,,{b_main}{body}")

        elif eff_style in ("wipe_right", "wipe_left"):
            body = _styled_words()
            half_w = max(80, box_w // 2 + 24)
            cx0 = max(0, pos_x - half_w)
            cx1 = min(width, pos_x + half_w)
            cy0 = max(0, y_target - int(round(font_sz * 1.45)))
            cy1 = min(height, y_target + int(round(font_sz * 0.45)))
            init_clip = f"\\clip({cx0},{cy0},{cx0 + 4},{cy1})" if eff_style == "wipe_right" else f"\\clip({cx1 - 4},{cy0},{cx1},{cy1})"
            full_clip = f"\\clip({cx0},{cy0},{cx1},{cy1})"
            w_glow = f"{{\\an2\\pos({pos_x},{y_target}){init_clip}\\t(0,240,{full_clip})\\blur7\\1a&H82&\\3a&H8A&\\fad(30,85)}}"
            w_main = f"{{\\an2\\pos({pos_x},{y_target}){init_clip}\\t(0,240,{full_clip})\\fad(30,85)}}"
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Glow,,0,0,0,,{w_glow}{body}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(p_end)},DocCap,,0,0,0,,{w_main}{body}")

        elif eff_style == "slide_up":
            body = _styled_words()
            slide_dy = int(round(24 * scale))
            s_glow = (
                f"{{\\an2\\move({pos_x},{y_target + slide_dy},{pos_x},{y_target},0,210)"
                f"\\blur8\\t(0,180,\\blur6)\\1a&H82&\\3a&H8A&\\fad(110,95)}}"
            )
            s_main = (
                f"{{\\an2\\move({pos_x},{y_target + slide_dy},{pos_x},{y_target},0,210)"
                f"\\blur3\\t(0,180,\\blur0)\\fad(110,95)}}"
            )
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Glow,,0,0,0,,{s_glow}{body}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(p_end)},DocCap,,0,0,0,,{s_main}{body}")

        elif eff_style == "flicker":
            body = _styled_words()
            fl_glow = (
                f"{{\\an2\\pos({pos_x},{y_target})\\blur7\\alpha&HFF&"
                f"\\t(0,55,\\alpha&H8A&)\\t(55,105,\\alpha&HD8&)\\t(105,165,\\alpha&H84&)"
                f"\\t(165,220,\\alpha&HC0&)\\t(220,280,\\alpha&H80&)\\fad(0,85)}}"
            )
            fl_main = (
                f"{{\\an2\\pos({pos_x},{y_target})\\alpha&HFF&"
                f"\\t(0,55,\\alpha&H18&)\\t(55,105,\\alpha&HA8&)\\t(105,165,\\alpha&H10&)"
                f"\\t(165,220,\\alpha&H88&)\\t(220,280,\\alpha&H00&)\\fad(0,85)}}"
            )
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Glow,,0,0,0,,{fl_glow}{body}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(p_end)},DocCap,,0,0,0,,{fl_main}{body}")

        else:  # smooth_popup default fallback
            body = _styled_words()
            pop_glow = (
                f"{{\\an2\\pos({pos_x},{y_target})\\blur7\\1a&H7E&\\3a&H86&"
                f"\\fscx82\\fscy82\\t(0,115,\\fscx103\\fscy103)\\t(115,225,\\fscx100\\fscy100)\\fad(85,70)}}"
            )
            pop_main = (
                f"{{\\an2\\pos({pos_x},{y_target})"
                f"\\fscx82\\fscy82\\t(0,115,\\fscx103\\fscy103)\\t(115,225,\\fscx100\\fscy100)\\fad(85,70)}}"
            )
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Glow,,0,0,0,,{pop_glow}{body}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(p_end)},DocCap,,0,0,0,,{pop_main}{body}")

    # Optional clean sky-zone Subscribe / CTA floating pill synced smoothly to closing beat (Sparrow gold standard!)
    cta_clean = str(cta_text or "").strip()
    if cta_clean and total_dur >= 2.0:
        c_st = float(cta_start_sec) if (cta_start_sec is not None and cta_start_sec >= 0.0) else max(0.0, total_dur - 4.2)
        c_en = max(c_st + 0.8, total_dur - 0.05)
        cta_w_px = _measure_text_width(cta_clean, cta_sz, cta_font, "cinema_clean")
        pill_w = min(width - 96, max(320, int(round(cta_w_px + cta_sz * 2.4))))
        pill_h = max(62, int(round(cta_sz * 2.15)))
        pill_r = pill_h // 2
        pill_y = int(round(height * (0.145 if is_vert else 0.135)))
        pill_vec = _ass_rounded_rect(pill_w, pill_h, r=pill_r)
        cta_parts = cta_clean.split(" ")
        cta_styled = " ".join(
            f"{{\\1c{highlight}}}{_escape_ass(tok)}{{\\1c{primary}}}" if tok.startswith("@") else _escape_ass(tok)
            for tok in cta_parts
        )
        ass_lines.append(
            f"Dialogue: 2,{_ass_ts(c_st)},{_ass_ts(c_en)},CtaTag,,0,0,0,,"
            f"{{\\an5\\pos({pos_x},{pill_y})\\1c&H0018201A&\\1a&H18&\\3c&H004CC8FA&\\3a&H10&\\bord2.8\\shad0\\fad(140,140)\\p1}}{pill_vec}{{\\p0}}"
        )
        ass_lines.append(
            f"Dialogue: 3,{_ass_ts(c_st)},{_ass_ts(c_en)},CtaTag,,0,0,0,,"
            f"{{\\an5\\move({pos_x},{pill_y + 10},{pos_x},{pill_y},0,180)\\1c{primary}\\fad(140,140)}}{cta_styled}"
        )

    ass_content = "\n".join(ass_lines) + "\n"
    srt_content = "\n".join(srt_blocks)

    ass_path_str: Optional[str] = None
    srt_path_str: Optional[str] = None
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)
        ass_p = output_dir / "captions.ass"
        srt_p = output_dir / "captions.srt"
        ass_p.write_text(ass_content, encoding="utf-8")
        srt_p.write_text(srt_content, encoding="utf-8")
        ass_path_str = str(ass_p)
        srt_path_str = str(srt_p)

    return {
        "schema": "video-project-captions/v3.0",
        "style": style_key,
        "enabled": True,
        "font_family": font_name,
        "fonts_dir": str(flat_fonts_dir) if flat_fonts_dir else None,
        "cta_text": cta_clean or None,
        "phrase_count": len(caption_events),
        "word_count": len(word_items),
        "ass_path": ass_path_str,
        "srt_path": srt_path_str,
        "events": caption_events,
    }


KINETIC_ASS_DESIGNS = {
    "anidoc_era_title",
    "anidoc_corner_tag",
    "anidoc_floating_name",
    "apple_kinetic_title",
    "apple_typewriter",
}


def generate_kinetic_title_overlays_ass(
    overlay_items: List[Dict[str, Any]],
    width: int,
    height: int,
    output_dir: Path,
    captions_enabled: bool = True,
) -> Dict[str, Any]:
    """
    Generate Apple / Linear Optical Blur-Focus Kinetic Typography overlays as a 30/60fps ASS track
    (`output/kinetic_overlays.ass`) for all text-only titles, era stamps, floating names, and corner tags:
      - anidoc_era_title / apple_kinetic_title : Depth-zoom optical focus pull (134%->100%, blur 15->0.4)
        + continuous subtle scale drift (100%->103.5%) + optical blur-out exit
      - anidoc_floating_name : Word-by-word optical blur-in with subtle accent flash -> crisp bold italic white settle
      - anidoc_corner_tag : Bottom-left bold italic optical blur-wave reveal + optical blur-out
      - apple_typewriter : Live blinking accent cursor typewriter + optical blur-out
    """
    if not overlay_items:
        return {"enabled": False, "count": 0, "ass_path": None}

    all_txt = " ".join(
        f"{it.get('label', '')} {it.get('headline', '')} {it.get('excerpt', '')}"
        for it in overlay_items
    )
    is_dev = _has_devanagari(all_txt)
    if is_dev:
        main_font = "Baloo 2"
        era_font = "Khand"
        italic_flag = 0
    else:
        main_font = "Manrope"
        era_font = "Montserrat"
        italic_flag = -1

    scale = height / 1080.0
    era_sz = max(36, int(round(92 * scale)))
    kicker_sz = max(20, int(round(38 * scale)))
    name_sz = max(26, int(round(52 * scale)))
    tag_sz = max(22, int(round(40 * scale)))
    type_sz = max(26, int(round(50 * scale)))
    caption_lift = int(round(118 * scale)) if captions_enabled else 0

    header = "\n".join([
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: EraMain,{era_font},{era_sz},&H1AFFFFFF,&H00FFFFFF,&H50000000,&H90000000,-1,0,0,0,100,100,2.5,0,1,0.5,3.2,5,40,40,40,1",
        f"Style: EraKicker,{era_font},{kicker_sz},&H20FFFFFF,&H00FFFFFF,&H50000000,&H90000000,-1,0,0,0,100,100,2.0,0,1,0.4,2.4,5,40,40,40,1",
        f"Style: FloatName,{main_font},{name_sz},&H00FFFFFF,&H00FFFFFF,&H45000000,&HA0000000,-1,{italic_flag},0,0,100,100,-0.5,0,1,0.7,3.0,5,40,40,40,1",
        f"Style: CornerTag,{main_font},{tag_sz},&H00FFFFFF,&H00FFFFFF,&H45000000,&HA8000000,-1,{italic_flag},0,0,100,100,-0.4,0,1,0.7,2.8,1,42,42,42,1",
        f"Style: AppleType,{main_font},{type_sz},&H00FFFFFF,&H00FFFFFF,&H40000000,&H98000000,-1,0,0,0,100,100,-0.8,0,1,0.6,2.4,5,40,40,40,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])

    lines: List[str] = [header]
    generic_kickers = {
        "RECORD", "FINANCIAL RECORD", "ARCHIVAL PROFILE", "HISTORICAL ARCHIVE",
        "CASE EXHIBIT", "DECLASSIFIED BRIEF", "TECHNICAL DATA", "CORPORATE FILING", "TIMELINE", "ERA",
    }

    for it in overlay_items:
        design = str(it.get("design") or "apple_kinetic_title")
        st = float(it.get("start_sec", 0.0)) + 0.14
        en = max(st + 1.1, float(it.get("end_sec", st + 3.0)) - 0.14)
        dur_ms = max(900, int(round((en - st) * 1000)))
        out_ms = min(280, max(160, dur_ms // 5))
        out_st = max(380, dur_ms - out_ms)
        label = str(it.get("label") or "").strip()
        headline = str(it.get("headline") or it.get("excerpt") or "").strip()
        excerpt = str(it.get("excerpt") or "").strip()
        pos = str(it.get("position") or "")
        accent_bgr = "&H0024BFFB"  # warm cinema gold (#FBBF24)
        apple_rose = "&H009A38F4"  # Apple magenta-violet accent

        if design in ("anidoc_era_title", "apple_kinetic_title"):
            k_txt = "" if label.upper() in generic_kickers else label.upper()
            m_txt = (headline or k_txt or "TIMELINE").upper() if design == "anidoc_era_title" else (headline or label)
            cx = width // 2
            cy = int(round(height * 0.47))
            if design == "anidoc_era_title":
                # Centered semi-transparent DIN Alternate with Apple optical depth-focus pull + slow drift + blur-out
                if k_txt:
                    ky = cy - int(round(era_sz * 0.68))
                    k_words = [w for w in k_txt.split() if w]
                    k_toks = []
                    for wi, w in enumerate(k_words):
                        ws = wi * 75
                        we = min(out_st, ws + 260)
                        k_toks.append(
                            f"{{\\alpha&HFF&\\blur12\\t({ws},{we},0.45,\\alpha&H22&\\blur0.4)\\t({out_st},{dur_ms},\\blur13\\alpha&HFF&)}}{_escape_ass(w)}"
                        )
                    lines.append(
                        f"Dialogue: 2,{_ass_ts(st)},{_ass_ts(en)},EraKicker,,0,0,0,,"
                        f"{{\\an5\\pos({cx},{ky})\\t(0,{out_st},\\fscx103\\fscy103)}}{' '.join(k_toks)}"
                    )
                my = cy + (int(round(kicker_sz * 0.55)) if k_txt else 0)
                m_anim = (
                    f"{{\\an5\\pos({cx},{my})\\fscx132\\fscy132\\blur16\\alpha&HFF&"
                    f"\\t(60,400,0.42,\\fscx100\\fscy100\\blur0.5\\alpha&H18&)"
                    f"\\t(400,{out_st},\\fscx104\\fscy104)"
                    f"\\t({out_st},{dur_ms},\\blur15\\alpha&HFF&)}}"
                )
                lines.append(f"Dialogue: 2,{_ass_ts(st)},{_ass_ts(en)},EraMain,,0,0,0,,{m_anim}{_escape_ass(m_txt)}")
            else:
                # Apple Kinetic Title: word-by-word optical blur-focus + magenta/gold flash settling cleanly to white
                words = [w for w in m_txt.split() if w]
                step_ms = min(220, max(110, (out_st - 300) // max(1, len(words))))
                toks = []
                for wi, w in enumerate(words):
                    ws = wi * step_ms
                    we = min(out_st, ws + 240)
                    is_last = wi == len(words) - 1
                    col_hi = apple_rose if is_last else accent_bgr
                    settle_s = min(out_st, we + 120)
                    settle_e = min(out_st, settle_s + 240)
                    settle_t = f"\\t({settle_s},{settle_e},\\1c&H00FFFFFF&)" if (not is_last and settle_e > settle_s) else ""
                    toks.append(
                        f"{{\\alpha&HFF&\\blur14\\1c{col_hi}\\t({ws},{we},0.42,\\alpha&H00&\\blur0.4){settle_t}\\t({out_st},{dur_ms},\\blur14\\alpha&HFF&)}}{_escape_ass(w)}"
                    )
                lines.append(
                    f"Dialogue: 2,{_ass_ts(st)},{_ass_ts(en)},AppleType,,0,0,0,,"
                    f"{{\\an5\\pos({cx},{cy})\\fscx118\\fscy118\\t(0,300,0.45,\\fscx100\\fscy100)\\t(300,{out_st},\\fscx104\\fscy104)}}{' '.join(toks)}"
                )

        elif design == "anidoc_floating_name":
            # Floating bold italic character label with per-word optical blur-in + subtle rise + blur-out
            cx = int(round(width * (0.24 if pos == "mid_left" else (0.76 if pos == "mid_right" else 0.50))))
            cy = int(round(height * (0.56 if pos in ("mid_left", "mid_right") else 0.84))) - caption_lift
            words = [w for w in (headline or label).split() if w]
            toks = []
            for wi, w in enumerate(words):
                ws = wi * 110
                we = min(out_st, ws + 240)
                settle_s = min(out_st, we + 80)
                settle_e = min(out_st, settle_s + 220)
                toks.append(
                    f"{{\\alpha&HFF&\\blur12\\1c{accent_bgr}\\t({ws},{we},0.45,\\alpha&H00&\\blur0.4)\\t({settle_s},{settle_e},\\1c&H00FFFFFF&)\\t({out_st},{dur_ms},\\blur12\\alpha&HFF&)}}{_escape_ass(w)}"
                )
            lines.append(
                f"Dialogue: 2,{_ass_ts(st)},{_ass_ts(en)},FloatName,,0,0,0,,"
                f"{{\\an5\\move({cx},{cy + int(round(16 * scale))},{cx},{cy},0,280)\\t(280,{out_st},\\fscx103\\fscy103)}}{' '.join(toks)}"
            )

        elif design == "anidoc_corner_tag":
            # Bottom-left bold italic tag with silky left-to-right per-word optical blur-wave + blur-out
            tx = int(round(46 * scale))
            ty = height - int(round(44 * scale)) - caption_lift
            words = [w for w in (headline or excerpt or label).split() if w]
            toks = []
            for wi, w in enumerate(words):
                ws = wi * 70
                we = min(out_st, ws + 220)
                is_num = bool(POWER_WORD_RE.match(w.strip(".,!?:;+·")))
                init_c = accent_bgr if is_num else "&H00E2E8F0"
                settle_s = min(out_st, we + 90)
                settle_e = min(out_st, settle_s + 200)
                toks.append(
                    f"{{\\alpha&HFF&\\blur10\\1c{init_c}\\t({ws},{we},0.45,\\alpha&H00&\\blur0.4)\\t({settle_s},{settle_e},\\1c&H00FFFFFF&)\\t({out_st},{dur_ms},\\blur11\\alpha&HFF&)}}{_escape_ass(w)}"
                )
            lines.append(
                f"Dialogue: 2,{_ass_ts(st)},{_ass_ts(en)},CornerTag,,0,0,0,,"
                f"{{\\an1\\move({tx},{ty + int(round(12 * scale))},{tx},{ty},0,240)}}{' '.join(toks)}"
            )

        elif design == "apple_typewriter":
            # Live blinking accent cursor typewriter + optical blur-out (matches pinsave-video.mp4 17.5s-19.8s)
            txt = (headline or label or "").strip()
            cx = width // 2
            cy = int(round(height * 0.50))
            chars = list(txt)
            type_span = min(1.2, max(0.35, (en - st) * 0.45))
            dt = type_span / max(1, len(chars))
            for ci in range(len(chars) + 1):
                seg_st = st + ci * dt
                seg_en = (st + (ci + 1) * dt) if ci < len(chars) else en
                sub = _escape_ass("".join(chars[:ci]))
                is_last = ci == len(chars)
                cursor = f"{{\\1c{apple_rose}}}|{{\\1c&H00FFFFFF&}}"
                if is_last:
                    rem_ms = max(240, int(round((seg_en - seg_st) * 1000)))
                    b_out = max(120, rem_ms - 240)
                    lines.append(
                        f"Dialogue: 2,{_ass_ts(seg_st)},{_ass_ts(seg_en)},AppleType,,0,0,0,,"
                        f"{{\\an5\\pos({cx},{cy})\\t({b_out},{rem_ms},\\blur13\\alpha&HFF&)}}{sub}"
                    )
                else:
                    lines.append(
                        f"Dialogue: 2,{_ass_ts(seg_st)},{_ass_ts(seg_en)},AppleType,,0,0,0,,"
                        f"{{\\an5\\pos({cx},{cy})}}{sub}{cursor}"
                    )

    output_dir.mkdir(parents=True, exist_ok=True)
    out_ass = output_dir / "kinetic_overlays.ass"
    out_ass.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "enabled": True,
        "count": len(overlay_items),
        "ass_path": str(out_ass),
    }
