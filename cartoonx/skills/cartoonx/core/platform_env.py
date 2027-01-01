"""
Cross-Platform Runtime, Bundled Font/Audio Resolver, Palette Extractor & Android Anti-LMK Shield (v3.0.0).

Guarantees identical broadcast-grade typography, Devanagari shaping, BGM/SFX audio mastering,
measured color-palette extraction, and crash-free high-speed rendering across:
  - Android Phones (AntiGem Mobile / Termux / proot-Ubuntu / ARM64)
  - macOS (Apple Silicon VideoToolbox & Intel)
  - Linux & Windows Desktops
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BUNDLED_ROOT = Path(__file__).resolve().parent.parent
BUNDLED_FONTS_DIR = BUNDLED_ROOT / "fonts"
BUNDLED_AUDIO_DIR = BUNDLED_ROOT / "audio"

ESSENTIAL_STUDIO_FONTS = (
    "Baloo2-Bold.ttf",
    "Baloo2-ExtraBold.ttf",
    "NotoSansDevanagari-Bold.ttf",
    "NotoSansDevanagari-VF.ttf",
    "NotoSerifDevanagari-VF.ttf",
    "Khand-Bold.ttf",
    "Montserrat-Bold.ttf",
    "Montserrat-ExtraBold.ttf",
    "Manrope-Bold.ttf",
    "Manrope-SemiBold.ttf",
    "PlayfairDisplay-Bold.ttf",
    "Lora-Bold.ttf",
    "SpaceMono-Bold.ttf",
    "Kalam-Bold.ttf",
)

BGM_MOOD_FALLBACKS: Dict[str, str] = {
    "acoustic": "audio/music/acoustic.mp3",
    "lifestyle": "audio/music/acoustic.mp3",
    "revolution": "audio/music/acoustic.mp3",
    "bed": "audio/music/acoustic.mp3",
    "documentary": "audio/music/documentary.mp3",
    "history": "audio/music/documentary_and_history/history_serious.mp3",
    "serious": "audio/music/documentary_and_history/history_serious.mp3",
    "desert": "audio/music/documentary_and_history/history_serious.mp3",
    "tension": "audio/music/crime_and_suspense/tension_build.mp3",
    "suspense": "audio/music/crime_and_suspense/tension_build.mp3",
    "action": "audio/music/epic_and_action/action_drums.mp3",
    "drums": "audio/music/epic_and_action/action_drums.mp3",
    "epic": "audio/music/epic_and_action/action_drums.mp3",
    "mystery": "audio/music/crime_and_suspense/mystery_ambient.mp3",
    "horror": "audio/music/crime_and_suspense/mystery_ambient.mp3",
    "dark": "audio/music/tech_and_corporate/dark_synth.mp3",
    "synth": "audio/music/tech_and_corporate/dark_synth.mp3",
    "synthwave": "audio/music/tech_and_corporate/dark_synth.mp3",
    "tech": "audio/music/tech_and_corporate/tech_modern.mp3",
    "corporate": "audio/music/tech_and_corporate/tech_modern.mp3",
}

SFX_CUE_FALLBACKS: Dict[str, str] = {
    "dramatic_hit": "audio/sfx/impact/dramatic_hit_1.mp3",
    "boom": "audio/sfx/impact/boom_impact.mp3",
    "punch": "audio/sfx/impact/punch_hit.mp3",
    "impact": "audio/sfx/impact/dramatic_hit_1.mp3",
    "snap": "audio/sfx/impact/snap_hit.mp3",
    "hit": "audio/sfx/impact/dramatic_hit_2.mp3",
    "whip": "audio/sfx/whoosh/whip_whoosh.mp3",
    "fast_whoosh": "audio/sfx/whoosh/fast_whoosh.mp3",
    "fire": "audio/sfx/whoosh/fire_whoosh.mp3",
    "paper": "audio/sfx/whoosh/paper_whoosh.mp3",
    "whoosh": "audio/sfx/whoosh/cinematic_whoosh.mp3",
    "slow": "audio/sfx/whoosh/low_slow_whoosh.mp3",
    "emotional": "audio/sfx/riser/emotional_swell.mp3",
    "swell": "audio/sfx/riser/emotional_swell.mp3",
    "string": "audio/sfx/riser/emotional_swell.mp3",
    "suspense": "audio/sfx/riser/suspense_riser.mp3",
    "deep": "audio/sfx/riser/riser_deep.mp3",
    "glitch": "audio/sfx/riser/glitch_riser.mp3",
    "riser": "audio/sfx/riser/smooth_riser.mp3",
    "bass": "audio/sfx/riser/bass_riser.mp3",
    "flash": "audio/sfx/camera/camera_flash.mp3",
    "camera": "audio/sfx/camera/camera_shutter.mp3",
    "shutter": "audio/sfx/camera/camera_shutter.mp3",
    "clock": "audio/sfx/ui/clock_tick.mp3",
    "tick": "audio/sfx/ui/clock_tick.mp3",
    "typing": "audio/sfx/ui/typing_ui.mp3",
    "alert": "audio/sfx/ui/alert_ping.mp3",
    "beep": "audio/sfx/ui/alert_ping.mp3",
    "chime": "audio/sfx/ui/chime_reveal.mp3",
    "win": "audio/sfx/ui/chime_reveal.mp3",
    "click": "audio/sfx/click/transition_click.mp3",
    "soft_pop": "audio/sfx/pop/soft_pop.mp3",
    "pop": "audio/sfx/pop/pop_up.mp3",
    "icon": "audio/sfx/pop/icon_pop_up_ui_sfx_05.mp3",
    "ui": "audio/sfx/ui/slide_in_ui_sfx_02.mp3",
    "slide": "audio/sfx/ui/slide_in_ui_sfx_02.mp3",
}


def _safe_file_ok(path: Optional[Path], min_bytes: int = 256) -> bool:
    if path is None:
        return False
    try:
        return path.is_file() and path.stat().st_size >= min_bytes
    except OSError:
        return False


def _linux_total_ram_gb() -> Optional[float]:
    meminfo = Path("/proc/meminfo")
    if not meminfo.exists():
        return None
    try:
        for ln in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
            if ln.startswith("MemTotal:"):
                kb = int(ln.split()[1])
                return round(kb / (1024.0 * 1024.0), 2)
    except Exception:
        return None
    return None


def is_android_mobile() -> bool:
    """Detect Android Phone (Termux, AntiGem Mobile, proot-Ubuntu on Android, or <=6GB low-RAM Linux)."""
    forced = (os.environ.get("CARTOONX_MOBILE") or os.environ.get("DEEPDOC_MOBILE") or "").strip().lower()
    if forced in ("1", "true", "yes"):
        return True
    if forced in ("0", "false", "no"):
        return False
    if any(
        os.environ.get(k)
        for k in ("TERMUX_VERSION", "TERMUX_APP_PID", "ANDROID_ROOT", "ANDROID_DATA", "PROOT_TMP_DIR")
    ):
        return True
    prefix = os.environ.get("PREFIX", "")
    if "com.termux" in prefix or Path("/data/data/com.termux").exists():
        return True
    try:
        pv = Path("/proc/version")
        if pv.exists() and "android" in pv.read_text(encoding="utf-8", errors="ignore").lower():
            return True
    except OSError:
        pass
    if platform.system() == "Linux":
        ram_gb = _linux_total_ram_gb()
        if ram_gb is not None and ram_gb <= 6.2:
            return True
    return False


def get_mobile_render_profile(preset_name: str = "1080p", requested_workers: int = 0) -> Dict[str, Any]:
    """
    Return memory-safe, zero-LMK render profile tuned for Android Phones vs Desktops.
    Android phones report 8 CPU cores; spawning 4-8 concurrent FFmpeg libx264 processes
    triggers Android LMK (SIGKILL / exit 137). Cap workers, x264 threads, supersample
    canvas, and xfade chain length cleanly while preserving identical visual polish!
    """
    mobile = is_android_mobile()
    cpu_cnt = os.cpu_count() or 4
    ram_gb = _linux_total_ram_gb()

    if mobile:
        # 4GB phones: 1 worker / 1.22x / 4-clip xfade; 6GB phones: 1 worker / 1.28x / 5; 8GB+: 2 workers / 1.35x / 5
        if ram_gb is not None and ram_gb <= 4.5:
            safe_workers = 1
            base_oversample = 1.22
            xfade_max = 4
        elif ram_gb is not None and ram_gb <= 6.5:
            safe_workers = 1
            base_oversample = 1.28
            xfade_max = 5
        else:
            safe_workers = 2
            base_oversample = 1.35
            xfade_max = 5
        eff_workers = max(1, min(safe_workers, requested_workers)) if requested_workers > 0 else safe_workers
        oversample = min(base_oversample, 1.25) if preset_name in ("turbo", "4k") else base_oversample
        x264_preset = "ultrafast" if preset_name == "turbo" else "veryfast"
        return {
            "mobile": True,
            "workers": eff_workers,
            "x264_threads": 2,
            "oversample": oversample,
            "x264_preset_override": x264_preset,
            "xfade_chunk_max": xfade_max,
            "whisper_models": ("base", "tiny"),
            "whisper_threads": 2,
            "ram_gb": ram_gb,
        }

    eff_workers = requested_workers if requested_workers > 0 else min(6, max(2, cpu_cnt // 2))
    oversample_map = {"turbo": 1.35, "fast": 1.5, "1080p": 1.6, "4k": 1.4}
    return {
        "mobile": False,
        "workers": eff_workers,
        "x264_threads": 0,
        "oversample": oversample_map.get(preset_name, 1.6),
        "x264_preset_override": None,
        "xfade_chunk_max": 8,
        "whisper_models": ("base", "small", "tiny"),
        "whisper_threads": max(2, min(6, cpu_cnt // 2)),
        "ram_gb": ram_gb,
    }


def resolve_flat_fonts_dir(assets_root: Optional[Path] = None) -> Optional[Path]:
    """
    Return a FLAT directory containing `.ttf`/`.otf` studio fonts directly (zero nested subdirs).
    CRITICAL for Android / Linux `libass`: libass `fontsdir` does NOT recurse into subdirectories
    and fails with `Read failed, 21: Is a directory` if fonts live only in `fonts/english/` or `fonts/hindi/`.
    """
    if BUNDLED_FONTS_DIR.is_dir() and any(BUNDLED_FONTS_DIR.glob("*.ttf")):
        return BUNDLED_FONTS_DIR
    if assets_root:
        cand = assets_root / "fonts"
        if cand.is_dir() and any(cand.glob("*.ttf")):
            return cand
    return None


def find_font_file(filename: str, assets_root: Optional[Path] = None) -> Optional[Path]:
    """Resolve a studio `.ttf`/`.otf` font file portably across Android Termux, Linux, Windows, and macOS."""
    base = Path(filename).name
    rel = filename.lstrip("/")
    search_roots: List[Path] = [BUNDLED_FONTS_DIR]
    if assets_root and (assets_root / "fonts").is_dir():
        search_roots.append(assets_root / "fonts")
    ext_fonts = Path.home() / "extensions" / "2d-video-editing-studio" / "fonts"
    if ext_fonts.is_dir():
        search_roots.append(ext_fonts)
    for extra in (
        Path.home() / ".local" / "share" / "fonts",
        Path.home() / "Library" / "Fonts",
        Path(os.environ.get("PREFIX", "/data/data/com.termux/files/usr")) / "share" / "fonts",
        Path("/system/fonts"),
        Path("/usr/share/fonts/truetype/noto"),
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/usr/share/fonts"),
        Path("C:/Windows/Fonts"),
    ):
        if extra.is_dir():
            search_roots.append(extra)

    for root in search_roots:
        for cand in (root / base, root / rel, root / "hindi" / base, root / "english" / base):
            if _safe_file_ok(cand, min_bytes=4096):
                return cand
    return None


def choose_ass_font_for_script(
    text: str,
    style_key: str = "cinema_clean",
    role: str = "caption",
    assets_root: Optional[Path] = None,
) -> Tuple[str, Optional[Path]]:
    """
    Return `(ass_font_family_name, flat_fonts_dir)` guaranteed to render crisply with bold
    weight and proper Devanagari conjunct shaping on BOTH macOS AND Android Termux/Linux.
    NOTE: On Android/Linux libass, static bold `Baloo 2` (`Baloo2-Bold.ttf`) renders crisp
    and bold whereas `NotoSansDevanagari-VF.ttf` (variable font) can appear thin on older FreeType!
    """
    has_dev = any("\u0900" <= ch <= "\u097f" for ch in (text or ""))
    flat_dir = resolve_flat_fonts_dir(assets_root)

    if has_dev:
        if role == "era" and find_font_file("Khand-Bold.ttf", assets_root):
            return "Khand", flat_dir
        if role == "serif" and find_font_file("NotoSerifDevanagari-VF.ttf", assets_root):
            return "Noto Serif Devanagari", flat_dir
        if role in ("comic", "kinetic") or style_key in ("kinetic_punch", "viral_reel_pop", "smooth_popup", "bounce_left", "bounce_right"):
            if find_font_file("Baloo2-Bold.ttf", assets_root):
                return "Baloo 2", flat_dir
        if find_font_file("NotoSansDevanagari-Bold.ttf", assets_root):
            return "Noto Sans Devanagari", flat_dir
        if find_font_file("Baloo2-Bold.ttf", assets_root):
            return "Baloo 2", flat_dir
        return "Noto Sans Devanagari", flat_dir

    if style_key in ("typewriter_dossier", "type") or role == "mono":
        return ("Space Mono", flat_dir) if find_font_file("SpaceMono-Bold.ttf", assets_root) else ("DejaVu Sans Mono", flat_dir)
    if role == "comic":
        return ("Kalam", flat_dir) if find_font_file("Kalam-Bold.ttf", assets_root) else ("Manrope", flat_dir)
    if role == "serif":
        return ("Playfair Display", flat_dir) if find_font_file("PlayfairDisplay-Bold.ttf", assets_root) else ("Lora", flat_dir)
    if role == "era":
        return ("Montserrat", flat_dir) if find_font_file("Montserrat-Bold.ttf", assets_root) else ("Manrope", flat_dir)
    if style_key in ("kinetic_punch", "viral_reel_pop", "bounce_left", "bounce_right", "smooth_popup"):
        return ("Montserrat", flat_dir) if find_font_file("Montserrat-Bold.ttf", assets_root) else ("Manrope", flat_dir)
    if find_font_file("Manrope-Bold.ttf", assets_root):
        return "Manrope", flat_dir
    if find_font_file("Montserrat-Bold.ttf", assets_root):
        return "Montserrat", flat_dir
    return "DejaVu Sans", flat_dir


def resolve_clip_search_dirs(project_dir: Path) -> List[Path]:
    """Return ordered list of scene/clip directories (supports both media/clips and media/scenes)."""
    dirs = [project_dir / "media" / "clips", project_dir / "media" / "scenes"]
    return [d for d in dirs if d.is_dir()] or [project_dir / "media" / "clips"]


def resolve_master_search_dirs(project_dir: Path) -> List[str]:
    """Return all standard subdirectories where STYLE_REF / CHAR / LOC / PROP master references may live."""
    return [
        "media/masters",
        "media/characters",
        "media/environments",
        "media/anchors",
        "references",
        "media/references",
    ]


def resolve_audio_asset_file(rel_path: str, assets_root: Optional[Path] = None, role: str = "bgm") -> Optional[Path]:
    """
    Resolve BGM or SFX file cleanly across standalone Android installs and full studio installs:
      1. Try explicit `assets_root / rel_path` (with `.mp3` / `.wav` sibling check & symlink corruption guard)
      2. Try bundled `BUNDLED_ROOT / rel_path` (with `.mp3` / `.wav` sibling check)
      3. Smart mood/cue fallback into bundled studio audio so Android standalone installs NEVER render silent!
    """
    min_sz = 512 if role == "bgm" else 256
    # Support user-supplied custom BGM/SFX absolute or relative file paths directly!
    raw_str = str(rel_path or "").strip()
    if raw_str:
        direct_p = Path(raw_str).expanduser()
        if direct_p.is_file() and _safe_file_ok(direct_p, min_bytes=min_sz):
            return direct_p

    rel_clean = raw_str.lstrip("/")
    rel_p = Path(rel_clean)
    alt_mp3 = rel_p.with_suffix(".mp3")
    alt_wav = rel_p.with_suffix(".wav")

    roots: List[Path] = []
    if assets_root:
        roots.append(assets_root)
    if BUNDLED_ROOT not in roots:
        roots.insert(0, BUNDLED_ROOT)
    ext_studio = Path.home() / "extensions" / "2d-video-editing-studio"
    if ext_studio.is_dir() and ext_studio not in roots:
        roots.append(ext_studio)

    for root in roots:
        for cand_rel in (rel_p, alt_mp3, alt_wav):
            cand = root / cand_rel
            if _safe_file_ok(cand, min_bytes=min_sz):
                return cand

    # Smart fallback into bundled audio kit matched by mood/cue keyword
    low = rel_clean.lower()
    table = BGM_MOOD_FALLBACKS if role == "bgm" else SFX_CUE_FALLBACKS
    for kw, fb_rel in table.items():
        if kw in low:
            fb_path = BUNDLED_ROOT / fb_rel
            if _safe_file_ok(fb_path, min_bytes=min_sz):
                return fb_path

    default_fb = BUNDLED_ROOT / ("audio/music/documentary.mp3" if role == "bgm" else "audio/sfx/whoosh/low_slow_whoosh.mp3")
    if _safe_file_ok(default_fb, min_bytes=min_sz):
        return default_fb
    return None


def _rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, int(rgb[0]))),
        max(0, min(255, int(rgb[1]))),
        max(0, min(255, int(rgb[2]))),
    )


def _rgb_luma(rgb: Tuple[int, int, int]) -> float:
    return (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255.0


def _rgb_sat(rgb: Tuple[int, int, int]) -> float:
    mx = max(rgb)
    mn = min(rgb)
    return 0.0 if mx == 0 else (mx - mn) / float(mx)


def extract_reference_palette(
    image_paths: List[Path],
    output_json: Optional[Path] = None,
    palette_id: str = "PALETTE_USER_REFERENCE",
) -> Dict[str, Any]:
    """
    Measure exact perceptual hex swatches directly from 1..N user-supplied reference images
    using PIL quantized palettes (works identically on Android phones without heavy ML deps!).
    Returns a ready-to-use `color_palette_bible` dict + compact `--custom-palette` prompt lock
    so agents NEVER hallucinate mismatched hex codes or leak rural/foreign subjects into new topics.
    """
    try:
        from PIL import Image  # type: ignore
    except ImportError as exc:
        raise RuntimeError("Pillow (PIL) is required for palette-extract.") from exc

    valid_imgs: List[Path] = [Path(p).expanduser().resolve() for p in image_paths if Path(p).expanduser().exists()]
    if not valid_imgs:
        raise FileNotFoundError("No readable reference images supplied to extract_reference_palette().")

    # Combine resized strips of all reference images and quantize cleanly into 12 perceptual swatches
    tiles: List["Image.Image"] = []
    for p in valid_imgs[:8]:
        with Image.open(p) as im:
            tiles.append(im.convert("RGB").resize((120, 120), Image.Resampling.BILINEAR))

    mosaic = Image.new("RGB", (120 * len(tiles), 120))
    for idx, tile in enumerate(tiles):
        mosaic.paste(tile, (idx * 120, 0))

    quant = mosaic.quantize(colors=12, method=Image.Quantize.MEDIANCUT)
    raw_pal = quant.getpalette() or []
    counts = sorted(quant.getcolors(maxcolors=256) or [], reverse=True)
    total_px = float(sum(c for c, _ in counts) or 1)

    swatches: List[Dict[str, Any]] = []
    for cnt, ci in counts:
        r, g, b = raw_pal[ci * 3], raw_pal[ci * 3 + 1], raw_pal[ci * 3 + 2]
        rgb = (int(r), int(g), int(b))
        swatches.append({
            "hex": _rgb_to_hex(rgb),
            "rgb": list(rgb),
            "share_pct": round((cnt / total_px) * 100.0, 1),
            "luma": round(_rgb_luma(rgb), 3),
            "sat": round(_rgb_sat(rgb), 3),
            "warmth": round((r - b) / 255.0, 3),
        })

    by_luma = sorted(swatches, key=lambda s: s["luma"])
    shadow = by_luma[0]
    highlight = by_luma[-1]
    surface = by_luma[max(0, len(by_luma) - 2)]
    mids = [s for s in swatches if 0.25 <= s["luma"] <= 0.78] or swatches
    midtone = max(mids, key=lambda s: s["share_pct"])
    accent_pool = [s for s in swatches if s["hex"] not in (shadow["hex"], highlight["hex"])] or swatches
    accent = max(accent_pool, key=lambda s: s["sat"] * (0.4 + min(1.0, s["share_pct"] / 15.0)))

    avg_warmth = sum(s["warmth"] * s["share_pct"] for s in swatches) / max(1.0, sum(s["share_pct"] for s in swatches))
    avg_luma = sum(s["luma"] * s["share_pct"] for s in swatches) / max(1.0, sum(s["share_pct"] for s in swatches))
    temp_desc = (
        "bright sunlit daylight warmth"
        if (avg_luma >= 0.52 and avg_warmth >= -0.02)
        else ("cool crisp atmospheric daylight" if avg_luma >= 0.50 else ("warm chiaroscuro golden key" if avg_warmth >= 0.04 else "moody cool slate nocturnal contrast"))
    )

    top_hexes = [s["hex"] for s in swatches[:8]]
    custom_palette_cli = (
        f"shadow ink {shadow['hex']}, midtone {midtone['hex']}, surface {surface['hex']}, "
        f"key highlight {highlight['hex']}, accent {accent['hex']} (sampled swatches: {', '.join(top_hexes[:6])}; {temp_desc})"
    )
    palette_lock_prompt = f"Unified Palette [{palette_id}]: {custom_palette_cli}"

    result: Dict[str, Any] = {
        "schema": "cartoonx-reference-palette/v1",
        "palette_id": palette_id,
        "source_images": [str(p) for p in valid_imgs],
        "shadow_hex": shadow["hex"],
        "midtone_hex": midtone["hex"],
        "surface_hex": surface["hex"],
        "key_highlight_hex": highlight["hex"],
        "single_accent_hex": accent["hex"],
        "temperature_lock": temp_desc,
        "custom_palette_cli": custom_palette_cli,
        "palette_lock_prompt": palette_lock_prompt,
        "swatches": swatches[:10],
        "preserve_palette_recommended": True,
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def run_environment_doctor(assets_root: Optional[Path] = None) -> Dict[str, Any]:
    """Fast 1-second readiness audit for Android Phone (Termux/proot), macOS, Linux, and Windows."""
    mobile = is_android_mobile()
    render_prof = get_mobile_render_profile("1080p")
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    has_libass = False
    encoders_found: List[str] = []
    if ffmpeg_bin:
        try:
            rf = subprocess.run([ffmpeg_bin, "-hide_banner", "-filters"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5)
            has_libass = " ass " in rf.stdout
            re_out = subprocess.run([ffmpeg_bin, "-hide_banner", "-encoders"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5)
            for enc in ("h264_videotoolbox", "h264_mediacodec", "h264_nvenc", "libx264"):
                if enc in re_out.stdout:
                    encoders_found.append(enc)
        except Exception:
            pass

    bundled_fonts_present = [f for f in ESSENTIAL_STUDIO_FONTS if _safe_file_ok(BUNDLED_FONTS_DIR / f, min_bytes=4096)]
    bundled_audio_count = len(list(BUNDLED_AUDIO_DIR.rglob("*.mp3"))) if BUNDLED_AUDIO_DIR.is_dir() else 0

    pkgs: Dict[str, bool] = {}
    for mod in ("PIL", "numpy", "faster_whisper", "librosa"):
        try:
            __import__(mod)
            pkgs[mod] = True
        except Exception:
            pkgs[mod] = False

    dev_font_name, dev_font_dir = choose_ass_font_for_script("हिंदी परीक्षण", "cinema_clean", "caption", assets_root)
    lat_font_name, _ = choose_ass_font_for_script("English test", "cinema_clean", "caption", assets_root)

    missing_hints: List[str] = []
    if not ffmpeg_bin:
        missing_hints.append("pkg install ffmpeg  # (Android Termux) OR brew install ffmpeg (macOS)")
    if not pkgs.get("PIL"):
        missing_hints.append("pip install pillow numpy")
    if not has_libass:
        missing_hints.append("Install FFmpeg compiled with libass/HarfBuzz (Termux `pkg install ffmpeg` includes libass by default)")

    try:
        from .credentials import get_credentials_status
        creds_st = get_credentials_status()
        saved_voice_keys = {
            k: {"configured": v["configured"], "source": v["source"], "masked": v["masked"]}
            for k, v in (creds_st.get("providers") or {}).items()
        }
    except Exception:
        saved_voice_keys = {}

    return {
        "schema": "cartoonx-doctor/v3.0",
        "platform": platform.system(),
        "arch": platform.machine(),
        "android_mobile_mode": mobile,
        "cpu_count": os.cpu_count() or 2,
        "ram_gb": _linux_total_ram_gb(),
        "recommended_render_profile": {
            "workers": render_prof["workers"],
            "x264_threads": render_prof["x264_threads"],
            "oversample": render_prof["oversample"],
            "xfade_chunk_max": render_prof["xfade_chunk_max"],
            "whisper_models": list(render_prof["whisper_models"]),
        },
        "ffmpeg_ok": bool(ffmpeg_bin),
        "ffprobe_ok": bool(ffprobe_bin),
        "libass_harfbuzz_ok": has_libass,
        "h264_encoders": encoders_found,
        "bundled_flat_fonts_dir": str(dev_font_dir or BUNDLED_FONTS_DIR),
        "bundled_fonts_ok": f"{len(bundled_fonts_present)}/{len(ESSENTIAL_STUDIO_FONTS)}",
        "resolved_devanagari_caption_font": dev_font_name,
        "resolved_latin_caption_font": lat_font_name,
        "bundled_audio_tracks": bundled_audio_count,
        "assets_root": str(assets_root) if assets_root else str(BUNDLED_ROOT),
        "saved_voice_keys": saved_voice_keys,
        "python_packages": pkgs,
        "ready": bool(ffmpeg_bin and ffprobe_bin and has_libass and len(bundled_fonts_present) >= 8 and pkgs.get("PIL")),
        "install_hints": missing_hints,
    }
