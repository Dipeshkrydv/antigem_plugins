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

try:
    from PIL import ImageFont  # type: ignore

    HAS_PIL_FONT = True
except ImportError:
    HAS_PIL_FONT = False

CAPTION_STYLES: Dict[str, Dict[str, str]] = {
    "vox_highlight": {
        "display_name": "Vox Documentary Highlight",
        "description": "Floating rounded frosted pill + smooth rise + active-word amber spotlight",
    },
    "doc_glass_pill": {
        "display_name": "Editorial Frosted Glass Pill",
        "description": "Sleek rounded dark-glass pill with luminous top hairline rule & power-word emphasis",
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
    r"^(?:₹|\$|€|£)?\d[\d,\.%]*$|^(?:crore|lakh|billion|million|trillion|scam|fraud|secret|raid|arrest|crash|classified|exposed|law|vault|missing|vanished|forever|19\d\d|20\d\d)$",
    re.IGNORECASE,
)


def resolve_caption_style(style: str = "vox_highlight") -> str:
    key = (style or "vox_highlight").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "default": "vox_highlight",
        "vox": "vox_highlight",
        "documentary": "vox_highlight",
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
    return key if key in CAPTION_STYLES else "vox_highlight"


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


def _find_studio_font(*rel_candidates: str) -> Optional[Path]:
    """Locate a bundled font across installed AntiGem plugin/extension locations without hardcoded home paths."""
    home = Path.home()
    roots = [
        Path(__file__).resolve().parent.parent,
        home / "extensions" / "2d-video-editing-studio",
        home / ".gemini" / "config" / "skills" / "2d-video-editing-studio",
        home / ".antigem" / "extensions" / "2d-video-editing-studio",
    ]
    for root in roots:
        for rel in rel_candidates:
            p = root / "fonts" / rel
            if p.exists():
                return p
            p2 = root / rel
            if p2.exists():
                return p2
    return None


def _measure_text_width(text: str, font_sz: int, font_name: str, style_key: str) -> int:
    """Measure pixel width cleanly using Pillow font metrics when available, else visual glyph estimate."""
    if HAS_PIL_FONT:
        candidates: List[Path] = []
        if "Baloo" in font_name:
            found = _find_studio_font("hindi/Baloo2-ExtraBold.ttf", "hindi/Baloo2-Bold.ttf")
            if found:
                candidates.append(found)
        elif "Kohinoor" in font_name:
            candidates.append(Path("/System/Library/Fonts/Kohinoor.ttc"))
        elif "Noto" in font_name:
            found = _find_studio_font("hindi/NotoSansDevanagari-VF.ttf")
            if found:
                candidates.append(found)
        elif "Space Mono" in font_name:
            found = _find_studio_font("english/SpaceMono-Bold.ttf")
            if found:
                candidates.append(found)
        elif "Montserrat" in font_name:
            found = _find_studio_font("english/Montserrat-Bold.ttf")
            if found:
                candidates.append(found)
        else:
            found = _find_studio_font("english/Manrope-Bold.ttf")
            if found:
                candidates.append(found)
        for fp in candidates:
            if fp.exists():
                try:
                    font = ImageFont.truetype(str(fp), size=font_sz)
                    # Devanagari CoreText/HarfBuzz shaping renders slightly fuller than unshaped glyph advance
                    adj = 1.06 if _has_devanagari(text) else 1.02
                    return int(round(font.getlength(text) * adj))
                except Exception:
                    break
    char_factor = 0.60 if style_key == "typewriter_dossier" else (0.58 if ("Baloo" in font_name or font_name == "Montserrat") else 0.52)
    return int(round(_visual_char_len(text) * font_sz * char_factor))


def _choose_font_family(script_text: str, caption_style: str) -> str:
    if _has_devanagari(script_text):
        if caption_style in ("doc_glass_pill", "karaoke_glow", "vox_highlight", "kinetic_punch", "viral_reel_pop", "mixed"):
            if _find_studio_font("hindi/Baloo2-ExtraBold.ttf"):
                return "Baloo 2 ExtraBold"
            if _find_studio_font("hindi/Baloo2-Bold.ttf"):
                return "Baloo 2 Bold"
        if Path("/System/Library/Fonts/Kohinoor.ttc").exists():
            return "Kohinoor Devanagari"
        return "Noto Sans Devanagari"
    if caption_style in ("typewriter_dossier", "type"):
        return "Space Mono"
    if caption_style in ("doc_glass_pill", "karaoke_glow", "kinetic_punch", "viral_reel_pop", "bounce_left", "bounce_right", "smooth_popup"):
        return "Montserrat"
    return "Manrope"


def _ass_rounded_rect(w: int, h: int, r: int = 12) -> str:
    """Return an ASS {\\p1} smooth Bezier rounded-rectangle vector path centered via \\an5."""
    r = max(2, min(r, w // 2 - 1, h // 2 - 1))
    k = int(round(r * 0.55228))
    return (
        f"m {r} 0 "
        f"l {w - r} 0 "
        f"b {w - r + k} 0 {w} {r - k} {w} {r} "
        f"l {w} {h - r} "
        f"b {w} {h - r + k} {w - r + k} {h} {w - r} {h} "
        f"l {r} {h} "
        f"b {r - k} {h} 0 {h - r + k} 0 {h - r} "
        f"l 0 {r} "
        f"b 0 {r - k} {r - k} 0 {r} 0"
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

    if vo_words and len(vo_words) >= len(raw_tokens):
        out: List[Dict[str, Any]] = []
        for idx, (tok, bi, ov_place) in enumerate(raw_tokens):
            vw = vo_words[idx]
            st = float(vw.get("start", 0.0))
            en = max(st + 0.06, float(vw.get("end", st + 0.25)))
            out.append({"word": tok, "start": st, "end": en, "beat_index": bi, "overlay_placement": ov_place})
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


def _group_phrases(word_items: List[Dict[str, Any]], caption_style: str, aspect_ratio: str) -> List[List[Dict[str, Any]]]:
    """Group sequential words into crisp single-line phrases tuned per caption style & frame aspect."""
    is_vertical = aspect_ratio == "9:16"
    if caption_style == "viral_reel_pop":
        max_words = 2 if is_vertical else 3
        max_chars = 16 if is_vertical else 22
    elif caption_style in ("kinetic_punch", "bounce_left", "bounce_right", "smooth_popup", "flicker", "blur_in", "wipe_right", "wipe_left", "slide_up", "mixed"):
        max_words = 3 if is_vertical else 4
        max_chars = 22 if is_vertical else 30
    else:
        max_words = 4 if is_vertical else 6
        max_chars = 26 if is_vertical else 42

    phrases: List[List[Dict[str, Any]]] = []
    cur: List[Dict[str, Any]] = []
    cur_chars = 0.0
    for item in word_items:
        w = item["word"]
        vlen = _visual_char_len(w)
        next_chars = cur_chars + (1.0 if cur else 0.0) + vlen
        if cur and (len(cur) >= max_words or next_chars > max_chars):
            phrases.append(cur)
            cur = [item]
            cur_chars = vlen
        else:
            cur.append(item)
            cur_chars = next_chars
        if w.endswith((".", "!", "?", "।", ";", "—", ",")) and len(cur) >= 2:
            phrases.append(cur)
            cur = []
            cur_chars = 0.0
    if cur:
        phrases.append(cur)
    return phrases


def _choose_mixed_phrase_anim(p_idx: int, beat_meta: Dict[str, Any]) -> str:
    role = beat_meta.get("story_beat_role", "grounded_progression")
    energy = beat_meta.get("pacing_energy", "steady_build")
    if p_idx == 1 or role == "cold_open_hook":
        return "blur_in" if p_idx % 2 == 1 else "flicker"
    if energy == "climax_surge" or role == "climax_surge":
        cycle = ("smooth_popup", "bounce_right", "flicker", "bounce_left")
        return cycle[p_idx % len(cycle)]
    if role == "revelation_twist":
        return "blur_in" if p_idx % 2 == 0 else "fade"
    if role == "circular_aftermath" or energy == "breathing_hold":
        return "fade" if p_idx % 2 == 0 else "slide_up"
    cycle = ("slide_up", "wipe_right", "fade", "smooth_popup", "bounce_left", "blur_in", "wipe_left", "bounce_right")
    return cycle[(p_idx - 1) % len(cycle)]


def generate_documentary_captions(
    script_pkg: Dict[str, Any],
    vo_words: Optional[List[Dict[str, Any]]],
    width: int,
    height: int,
    caption_style: str = "vox_highlight",
    output_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Build multi-layer animated ASS + SRT documentary captions and structured caption_track."""
    style_key = resolve_caption_style(caption_style)
    if style_key == "none":
        return {"style": "none", "enabled": False, "phrase_count": 0, "word_count": 0, "events": [], "ass_path": None, "srt_path": None}

    word_items = _build_word_timeline(script_pkg, vo_words)
    aspect = script_pkg.get("aspect_ratio", "16:9")
    phrases = _group_phrases(word_items, style_key, aspect)
    full_text = " ".join(w["word"] for w in word_items)
    font_name = _choose_font_family(full_text, style_key)
    beat_by_idx = {int(b["beat_index"]): b for b in script_pkg.get("beats", [])}

    scale = height / 1080.0
    if style_key in ("kinetic_punch", "viral_reel_pop", "bounce_left", "bounce_right", "smooth_popup", "blur_in", "wipe_right", "wipe_left", "slide_up", "flicker", "mixed"):
        font_sz = max(24, int(round((50 if aspect == "16:9" else 42) * scale)))
    elif style_key in ("typewriter_dossier", "type"):
        font_sz = max(20, int(round((38 if aspect == "16:9" else 34) * scale)))
    else:
        font_sz = max(22, int(round((44 if aspect == "16:9" else 35) * scale)))

    # Safe bottom clearance: keeps 9:16 clear of CTA cards & bottom social UI, and 16:9 inside title safe zone
    margin_v = int(round((140 if aspect == "9:16" else 68) * scale))
    pos_x = width // 2
    pos_y = height - margin_v

    # ASS BGR color formatting (&HAABBGGRR where 00=opaque, FF=transparent)
    primary = "&H00FFFFFF"       # crisp white
    highlight = "&H0015CCFA"     # Everest / Documentary Gold (#FACC15)
    cyan = "&H00F8BD38"          # crisp slate sky (#38BDF8)
    accent = "&H004444EF"        # understated crimson (#EF4444)
    secondary = "&H00FFFFFF"     # crisp pure-white pre-sweep state for \kf
    outline_col = "&H28080B10"   # clean subtle dark edge
    pill_fill = "&H0012100D"     # obsidian frosted glass backdrop

    # Strictly 0 letter spacing when Devanagari or Baloo is active so conjunct ligatures never split
    spacing = 0 if (_has_devanagari(full_text) or "Devanagari" in font_name or "Baloo" in font_name) else 0.3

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
        f"Style: Pill,{font_name},{font_sz},{pill_fill},{pill_fill},&H002C3648,&H00000000,0,0,0,0,100,100,0,0,1,1.2,0,5,0,0,0,1",
        f"Style: Glow,{font_name},{font_sz},{highlight},{secondary},&H00141820,&H00000000,1,0,0,0,100,100,{spacing},0,1,4.5,0,2,48,48,{margin_v},1",
        f"Style: DocCap,{font_name},{font_sz},{primary},{secondary},{outline_col},&H55080B10,1,0,0,0,100,100,{spacing},0,1,1.4,1.0,2,48,48,{margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])

    ass_lines: List[str] = [header]
    srt_blocks: List[str] = []
    caption_events: List[Dict[str, Any]] = []

    for p_idx, group in enumerate(phrases, start=1):
        p_start = float(group[0]["start"])
        p_end = float(group[-1]["end"])
        plain_text = " ".join(g["word"] for g in group)
        has_intro_collision = any(g.get("overlay_placement") == "intro_center" for g in group)
        y_target = (height - int(round(58 * scale))) if has_intro_collision else pos_y
        text_w_px = _measure_text_width(plain_text, font_sz, font_name, style_key)
        box_h = max(34, int(round(font_sz * 1.48)))
        box_w = min(width - 64, max(130, int(round(text_w_px + font_sz * 1.10))))
        box_cy = y_target - int(round(font_sz * 0.48))
        rise_px = int(round(16 * scale))

        beat_meta = beat_by_idx.get(int(group[0]["beat_index"]), {})
        eff_style = _choose_mixed_phrase_anim(p_idx, beat_meta) if style_key == "mixed" else style_key

        srt_blocks.append(f"{p_idx}\n{_srt_ts(p_start)} --> {_srt_ts(p_end)}\n{plain_text}\n")
        caption_events.append({
            "index": p_idx,
            "start_sec": round(p_start, 3),
            "end_sec": round(p_end, 3),
            "text": plain_text,
            "style": eff_style,
            "words": [{"word": g["word"], "start": g["start"], "end": g["end"]} for g in group],
        })

        def _styled_words(uppercase: bool = False) -> str:
            parts: List[str] = []
            for wi, g in enumerate(group):
                raw_w = g["word"].upper() if uppercase else g["word"]
                w_esc = _escape_ass(raw_w)
                is_pw = bool(POWER_WORD_RE.match(g["word"].strip(".,!?:;\"'")))
                if is_pw or (len(group) > 1 and wi == len(group) - 1 and eff_style in ("viral_reel_pop", "kinetic_punch")):
                    parts.append(f"{{\\1c{highlight}}}{w_esc}{{\\1c{primary}}}")
                else:
                    parts.append(w_esc)
            return " ".join(parts)

        if eff_style == "vox_highlight":
            pill_vec = _ass_rounded_rect(box_w, box_h, r=max(8, int(round(12 * scale))))
            pill_anim = (
                f"{{\\an5\\move({pos_x},{box_cy + rise_px},{pos_x},{box_cy},0,150)"
                f"\\1c{pill_fill}\\1a&H38&\\3c&H48362C&\\3a&H65&\\fad(65,60)\\p1}}{pill_vec}{{\\p0}}"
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
                    motion = f"\\move({pos_x},{y_target + rise_px},{pos_x},{y_target},0,150)\\blur3\\t(0,115,\\blur0)\\fad(65,0)"
                elif wi == len(group) - 1:
                    motion = f"\\pos({pos_x},{y_target})\\fad(0,60)"
                else:
                    motion = f"\\pos({pos_x},{y_target})"
                ass_lines.append(f"Dialogue: 1,{_ass_ts(w_st)},{_ass_ts(w_en)},DocCap,,0,0,0,,{{\\an2{motion}}}{' '.join(rendered_words)}")

        elif eff_style == "doc_glass_pill":
            pill_vec = _ass_rounded_rect(box_w, box_h, r=max(12, int(round(14 * scale))))
            rule_w = min(int(round(140 * scale)), max(64, box_w - int(round(88 * scale))))
            rule_vec = _ass_rounded_rect(rule_w, max(3, int(round(3.5 * scale))), r=2)
            # Frosted midnight-navy glass pill + crisp subtle white glass rim (zero double gold outline)
            pill_anim = (
                f"{{\\an5\\pos({pos_x},{box_cy})\\1c&H200F06&\\1a&H2C&\\3c&HFFFFFF&\\3a&H66&\\bord1.5"
                f"\\fscx98\\fscy98\\t(0,110,\\fscx103\\fscy103)\\t(110,220,\\fscx100\\fscy100)\\fad(75,75)\\p1}}{pill_vec}{{\\p0}}"
            )
            top_y = box_cy - (box_h // 2) + 2
            rule_anim = (
                f"{{\\an5\\pos({pos_x},{top_y})\\1c{highlight}\\1a&H00&\\bord0"
                f"\\fscx103\\fscy100\\t(0,110,\\fscx103\\fscy100)\\t(110,220,\\fscx100\\fscy100)\\fad(75,75)\\p1}}{rule_vec}{{\\p0}}"
            )
            ass_lines.append(f"Dialogue: 0,{_ass_ts(p_start)},{_ass_ts(p_end)},Pill,,0,0,0,,{pill_anim}")
            ass_lines.append(f"Dialogue: 1,{_ass_ts(p_start)},{_ass_ts(p_end)},Pill,,0,0,0,,{rule_anim}")

            # Word-by-word smooth \kf sweep placed strictly at space boundaries (never splitting Devanagari clusters)
            k_parts: List[str] = []
            for wi, g in enumerate(group):
                cs = max(8, int(round((float(g["end"]) - float(g["start"])) * 100)))
                w_esc = _escape_ass(g["word"])
                prefix = " " if wi > 0 else ""
                k_parts.append(f"{prefix}{{\\1c{highlight}\\kf{cs}}}{w_esc}")
            karaoke_body = "".join(k_parts)
            glow_anim = (
                f"{{\\an5\\pos({pos_x},{box_cy + 1})\\blur6\\1a&H88&\\3a&H88&"
                f"\\fscx98\\fscy98\\t(0,110,\\fscx104\\fscy104)\\t(110,220,\\fscx100\\fscy100)\\fad(75,75)}}"
            )
            txt_anim = (
                f"{{\\an5\\pos({pos_x},{box_cy + 1})"
                f"\\fscx98\\fscy98\\t(0,110,\\fscx104\\fscy104)\\t(110,220,\\fscx100\\fscy100)\\fad(75,75)}}"
            )
            ass_lines.append(f"Dialogue: 2,{_ass_ts(p_start)},{_ass_ts(p_end)},Glow,,0,0,0,,{glow_anim}{_escape_ass(plain_text)}")
            ass_lines.append(f"Dialogue: 3,{_ass_ts(p_start)},{_ass_ts(p_end)},DocCap,,0,0,0,,{txt_anim}{karaoke_body}")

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
        "schema": "deepdoc-captions/v2",
        "style": style_key,
        "enabled": True,
        "font_family": font_name,
        "phrase_count": len(caption_events),
        "word_count": len(word_items),
        "ass_path": ass_path_str,
        "srt_path": srt_path_str,
        "events": caption_events,
    }
