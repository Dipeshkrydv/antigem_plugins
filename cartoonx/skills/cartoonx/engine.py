#!/usr/bin/env python3
"""
CartoonX v4.0.0 — 6-Agent Story Architect & 3D Pixar / Clay / Miniature Storybook Cinema CLI Orchestrator (Google Vids `vids_*` ONLY).

Subcommands:
  doctor           1-second readiness check for Android Phone (Termux/proot), macOS, Linux & Windows
  keys             Manage private local API keys (~/.cartoonx/credentials.json — save once, never re-ask, zero repo leaks!)
  palette-extract  Sample exact hex swatches + palette bible from 1..N user reference images (pure PIL)
  script-audit     Audit script Hook Punch, Zero-Cliché Opening, Open-Loop Re-Hooks, Pacing & SFX Readiness (0-100 score!)
  setup            Initialize project workspace & Google Vids (`vids_*`) setup blueprint (3-Slot Ingredients + Dual-Lane Wave-2)
  voice            Synthesize neural VO (Cartesia / Gemini AI Studio / ElevenLabs / OpenAI / edge-tts) + word-match sync
  script           Run 14-Genre Universal Story Script, Character DNA Bible & Zero-Loss Slicer (supports cinema_story & vo_beat_sync)
  prompts          Run Detailed Cinema Video/Image Prompt Architect + Anti-Dummy-Error Sanitizer
  vids-plan        Build Dual-Lane 2-Wave Google Vids Production Plan (`vids_*` ONLY, 3-Slot Ingredients, create/animate/edit, per-act Lyria)
  deep-scene-pack  Compile 20-section ~3-4 page Director Bible per scene (incl. Lyria 3.5, 3D VFX & Kid-Engagement)
  sound-plan       Generate per-mood Lyria 3.5 score sheet + JSON cue list for `vids_music_master`
  feel-and-build   6-Agent 1-line-idea -> Story/CAST/Twist -> Prompts -> 3-Lane Vids Plan -> Lyria 3.5 -> 20-Sec Bibles -> Turn Audit!
  verify-media     Verify all downloaded media files + run quantitative Consistency Proof Contact Sheet
  timeline         Generate Captions (bold static TTF + optional CTA pill) + Sub-Pixel Motion + Beat-Mapped Cinema SFX/BGM (or pure VO)
  preview          Export interactive HTML storyboard & pacing preview
  qa               Execute strict 21-Gate Quality Assurance Audit (G01–G21)
  render           Hardware-Accelerated Parallel FFmpeg Autopilot (VideoToolbox/MediaCodec/x264 + Mobile Anti-LMK Shield + Windows Path Fix)
  verify-output    Lock-5 Post-Render QA Proof: ffprobe A/V sync + -14 LUFS ebur128 + blackdetect + 6-frame qa_frames_strip.jpg
  finalize         1-shot post-generation autopilot: stage downloads -> prompts -> verify-media -> timeline -> preview -> qa --strict -> render -> verify-output
  self-test        Run automated 8-check Phone + Desktop + Windows + SFX + Script-Audit pre-release regression suite
  autopilot        Run setup -> (optional voice) -> script -> prompts -> vids-plan -> timeline -> preview -> qa -> render
  niches           List all 14 supported universal storytelling/documentary/commercial genres
  styles           List all 10 supported 3D visual style presets (including pixar_3d_cartoon, clay_stop_motion_3d & miniature_storybook_3d)
  caption-styles   List all 20 supported documentary animated caption presets
  voice-providers  Inspect configured TTS providers (Cartesia, Gemini AI Studio, ElevenLabs, OpenAI, Edge, macOS)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

from core.captions import CAPTION_STYLES, resolve_caption_style
from core.consistency_audit import generate_consistency_contact_sheet
from core.credentials import clear_saved_credentials, get_credentials_status, save_api_key
from core.audio_turn_taking import validate_turn_taking
from core.deep_scene_compiler import build_deep_scene_pack
from core.sound_vfx_engine import build_lyria_35_sound_plan
from core.story_architect import run_story_architect
from core.vids_bridge import build_vids_batch_plan, build_vids_setup_checklist, verify_downloaded_media
from core.niches import list_niches, list_visual_styles
from core.platform_env import BUNDLED_ROOT, extract_reference_palette, run_environment_doctor
from core.prompt_architect import build_prompt_pack, build_visual_storyboard_template
from core.render_pipeline import (
    build_master_timeline,
    execute_render,
    export_storyboard_preview_html,
    run_12_gate_qa,
    verify_rendered_output,
)
from core.script_agent import audit_story_script, run_script_agent
from core.trends import get_trending_topics, search_topic_realtime
from core.voice_director import CARTESIA_VOICES, EMOTION_MAP, VOICE_PROVIDERS, format_google_ai_studio_script, generate_voiceover, get_voice_provider_status, probe_audio_duration

DEFAULT_MANIFEST = Path(__file__).resolve().parent / "assets_manifest.json"
STYLE_CHOICES = ["pixar_3d_cartoon", "clay_stop_motion_3d", "miniature_storybook_3d", "cinematic_3d_doc", "painterly_3d_arcane", "anime_3d_cel", "noir_3d_thriller", "diorama_editorial_3d", "minimal_3d_clay_edu", "photoreal_3d_commercial"]
SFX_INTENSITY_CHOICES = ["auto", "cinema", "dynamic", "subtle"]
PIPELINE_CHOICES = ["image_plus_video", "image_only"]
SCENE_GAP_PRESETS = [0.5, 1.2, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5]
EDITORIAL_MODE_CHOICES = ["auto", "cinema_story", "anidoc_cinema", "editorial_25d"]
CAPTION_STYLE_CHOICES = list(CAPTION_STYLES.keys())
EMOTION_CHOICES = list(EMOTION_MAP.keys())
PROVIDER_CHOICES = list(VOICE_PROVIDERS)
ALIGN_CHOICES = ["auto", "match", "acoustic", "whisper"]


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def resolve_assets_root(path_str: str | None) -> Path | None:
    """Resolve the studio audio/fonts library automatically (standalone bundled DeepDoc kit first/fallback for Android)."""
    if path_str:
        return Path(path_str).expanduser().resolve()
    here = Path(__file__).resolve().parent
    candidates = [
        BUNDLED_ROOT,
        here,
    ]
    for c in candidates:
        if (c / "audio").is_dir() and (c / "fonts").is_dir():
            return c
    return BUNDLED_ROOT if BUNDLED_ROOT.is_dir() else None


def cmd_doctor(args: argparse.Namespace) -> int:
    info = run_environment_doctor(assets_root=resolve_assets_root(getattr(args, "assets_root", None)))
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0 if info.get("ready") else 1


def cmd_keys(args: argparse.Namespace) -> int:
    """Save, inspect (masked), or clear private local API keys (~/.cartoonx/credentials.json)."""
    action = str(getattr(args, "keys_action", "status") or "status").strip().lower()
    if action == "set":
        raw_key = str(getattr(args, "key", "") or "").strip()
        if getattr(args, "key_stdin", False) and not raw_key:
            raw_key = sys.stdin.read().strip()
        if not raw_key:
            raise SystemExit("Provide --key <API_KEY> or pipe it via --key-stdin.")
        res = save_api_key(
            provider=args.provider,
            api_key=raw_key,
            default_voice=getattr(args, "default_voice", None),
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if action == "clear":
        res = clear_saved_credentials(provider=getattr(args, "provider", None))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(get_credentials_status(), ensure_ascii=False, indent=2))
    return 0


def cmd_palette_extract(args: argparse.Namespace) -> int:
    imgs = [Path(p) for p in args.images]
    out_p = Path(args.output) if getattr(args, "output", None) else None
    res = extract_reference_palette(imgs, output_json=out_p, palette_id=args.palette_id)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_script_audit(args: argparse.Namespace) -> int:
    script_text = Path(args.script).read_text(encoding="utf-8")
    res = audit_story_script(
        script_text=script_text,
        language=args.language,
        target_sec=float(args.target_sec),
        niche=args.niche,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("passed") else 1


def resolve_manifest(path_str: str | None) -> Dict[str, Any]:
    candidates = [
        Path(path_str) if path_str else None,
        DEFAULT_MANIFEST,
        Path(__file__).resolve().parent / "assets_manifest.json",
        Path("skills/video-project/assets_manifest.json"),
    ]
    for c in candidates:
        if c and c.exists():
            return load_json(c)
    raise FileNotFoundError("assets_manifest.json not found. Pass --manifest explicitly.")


def cmd_setup(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    setup = build_vids_setup_checklist(proj, project_id=args.project_id or proj.name, aspect_ratio=args.aspect)
    print(f"[setup] OK: project={setup['project_id']} dir={setup['project_dir']} backend={setup['backend']}")
    return 0


def cmd_voice(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    script_text = Path(args.script).read_text(encoding="utf-8")
    in_audio = Path(args.input_audio) if getattr(args, "input_audio", None) else None
    res = generate_voiceover(
        script_text=script_text,
        project_dir=proj,
        language=args.language,
        voice=args.voice,
        provider=args.provider,
        emotion=getattr(args, "emotion", "neutral"),
        align_mode=getattr(args, "align", "auto"),
        input_audio=in_audio,
        trim_silence=not getattr(args, "no_trim_silence", False),
        max_pause_sec=getattr(args, "max_pause_sec", 0.32),
        api_key=getattr(args, "api_key", None),
        save_key=not getattr(args, "no_save_key", False),
    )
    m_ratio = res.get("alignment_match_ratio")
    m_cov = res.get("alignment_coverage")
    sync_tag = f"(match={m_ratio:.0%},cov={m_cov:.0%})" if isinstance(m_ratio, (int, float)) and isinstance(m_cov, (int, float)) else ""
    print(
        f"[voice] OK: provider={res['provider']} model={res.get('provider_model', res['provider'])} "
        f"emotion={res.get('emotion', 'neutral')} align={res.get('alignment_method', 'syllable_weighted')}{sync_tag} "
        f"sync_ok={res.get('alignment_sync_passed', False)} "
        f"trim_silence={res.get('trim_silence', True)} pauses_tightened={res.get('pauses_tightened_count', 0)} "
        f"duration={res['duration_sec']}s words={res['word_count']} audio={res['audio_path']}"
    )
    return 0


def cmd_trends(args: argparse.Namespace) -> int:
    if getattr(args, "topic", None):
        res = search_topic_realtime(args.topic, country=args.geo, limit=args.limit)
    else:
        res = get_trending_topics(niche=args.niche, geo=args.geo, limit=args.limit)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_aistudio_script(args: argparse.Namespace) -> int:
    script_text = Path(args.script).read_text(encoding="utf-8")
    res = format_google_ai_studio_script(
        script_text=script_text,
        style_tone=args.tone,
        language=args.language,
    )
    if getattr(args, "output", None):
        out_p = Path(args.output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(res["formatted_script"], encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def _load_optional_storyboard(proj: Path, explicit_path: str | None) -> Dict[str, Any] | None:
    cand = Path(explicit_path) if explicit_path else (proj / "plans" / "visual_storyboard.json")
    if cand and cand.exists():
        return load_json(cand)
    return None


def _load_optional_beat_sync(proj: Path, explicit_path: str | None) -> Any:
    if explicit_path:
        cand = Path(explicit_path)
        return load_json(cand) if cand.exists() else None
    default_bs = proj / "plans" / "vo_beat_sync.json"
    return load_json(default_bs) if default_bs.exists() else None


def cmd_script(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    script_text = Path(args.script).read_text(encoding="utf-8")
    default_vo_words = proj / "plans" / "vo_words.json"
    vo_words_path = Path(args.vo_words) if args.vo_words else (default_vo_words if default_vo_words.exists() else None)
    vo_words = load_json(vo_words_path) if vo_words_path else None
    default_vo_audio = proj / "media" / "audio" / "voiceover.mp3"
    vo_dur_sec = probe_audio_duration(default_vo_audio) if default_vo_audio.exists() else 0.0
    storyboard = _load_optional_storyboard(proj, getattr(args, "storyboard", None))
    beat_sync = _load_optional_beat_sync(proj, getattr(args, "beat_sync", None))
    pres_pal = True if getattr(args, "preserve_palette", False) else None
    pkg = run_script_agent(
        script_text=script_text,
        topic=args.topic or proj.name.replace("_", " ").title(),
        niche=args.niche,
        mode=args.mode,
        language=args.language,
        aspect_ratio=args.aspect,
        video_ratio=max(0.0, min(0.85, args.video_ratio)),
        vo_words=vo_words,  # type: ignore[arg-type]
        visual_style=args.style,
        video_model=args.video_model,
        visual_storyboard=storyboard,
        editorial_mode=getattr(args, "editorial_mode", "auto"),
        scene_gap=getattr(args, "scene_gap", None),
        generation_pipeline=getattr(args, "generation_pipeline", "image_plus_video"),
        custom_style=getattr(args, "custom_style", "") or "",
        custom_palette=getattr(args, "custom_palette", "") or "",
        custom_bg=getattr(args, "custom_bg", "") or "",
        vo_duration_sec=vo_dur_sec,
        beat_sync=beat_sync,
        preserve_palette=pres_pal,
    )
    out = proj / "plans" / "script_package.json"
    save_json(out, pkg)
    print(
        f"[script] OK: niche={pkg['niche']} style={pkg['visual_style']} editorial={pkg.get('editorial_mode')} "
        f"preserve_palette={pkg.get('preserve_palette')} mode={pkg['mode']} beats={pkg['total_beats']} "
        f"words={pkg['total_words']} runtime={pkg['estimated_runtime_sec']}s "
        f"video={pkg['video_beats']} vzoom_img={pkg['vzoom_image_beats']} "
        f"motion_graphics={pkg['cutout_evidence_count']} beat_sync={bool(beat_sync)} storyboard={bool(storyboard)} "
        f"zero_loss={pkg['zero_narration_loss_verified']}"
    )
    return 0 if pkg["zero_narration_loss_verified"] else 2


def cmd_storyboard_template(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    pkg = load_json(proj / "plans" / "script_package.json")
    tpl = build_visual_storyboard_template(pkg)
    out = Path(args.output) if getattr(args, "output", None) else (proj / "plans" / "visual_storyboard.json")
    save_json(out, tpl)
    print(f"[storyboard-template] OK: beats={len(tpl['beats'])} chars={len(tpl['characters'])} locs={len(tpl['locations'])} out={out}")
    return 0


def cmd_prompts(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    pkg = load_json(proj / "plans" / "script_package.json")
    storyboard = _load_optional_storyboard(proj, getattr(args, "storyboard", None))
    pack = build_prompt_pack(pkg, visual_storyboard=storyboard)
    out = proj / "plans" / "prompt_pack.json"
    save_json(out, pack)
    bp_path = proj / "plans" / "director_prompt_blueprint.md"
    if pack.get("director_blueprint_md"):
        bp_path.parent.mkdir(parents=True, exist_ok=True)
        bp_path.write_text(str(pack["director_blueprint_md"]), encoding="utf-8")
    print(
        f"[prompts] OK: niche={pack['niche']} style={pack.get('visual_style', 'pixar_3d_cartoon')} "
        f"prompts={pack['total_prompts']} storyboard_directed={pack.get('storyboard_directed_beats', 0)}/{pack['total_prompts']} "
        f"vo_bridges={pack.get('vo_bridge_authored_beats', 0)}/{pack['total_prompts']} "
        f"sig_shots={pack.get('signature_shots', [])} density={pack.get('density_distribution', {})} "
        f"at_ref_cov={pack.get('at_reference_coverage', 1.0):.0%} recycled={pack.get('recycled_filler_count', 0)} "
        f"auto_fixes={pack['sanitizer_total_auto_fixes']} blueprint={bp_path.name} "
        f"zero_dummy_errors={pack['zero_dummy_errors_verified']}"
    )
    return 0 if pack["zero_dummy_errors_verified"] else 2


def cmd_vids_plan(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    pkg = load_json(proj / "plans" / "script_package.json")
    pack = load_json(proj / "plans" / "prompt_pack.json")
    agent_bs = 5 if getattr(args, "strict_micro_batch", False) else int(getattr(args, "agent_batch_size", 12))
    # Map script_pkg environment_library -> location_bible for vids_bridge seamlessly
    pkg_view = dict(pkg)
    if not pkg_view.get("location_bible") and pkg_view.get("environment_library"):
        pkg_view["location_bible"] = pkg_view["environment_library"]
    plan = build_vids_batch_plan(
        script_pkg=pkg_view,
        prompt_pack=pack,
        project_id=args.project_id or proj.name,
        aspect_ratio=pkg["aspect_ratio"],
        generation_mode=args.generation_mode,
        agent_batch_size=agent_bs,
        strict_micro_batch=bool(getattr(args, "strict_micro_batch", False)),
    )
    out = proj / "plans" / "vids_batch_plan.json"
    save_json(out, plan)
    s = plan["summary"]
    print(
        f"[vids-plan] OK: backend={plan['backend']} mode={plan['generation_mode']} batch_cap={plan['batch_size_cap']} "
        f"masters={s['pass1_masters']} pilot={s['wave1_pilot']} "
        f"lane_a={s['wave2_lane_a_hero']} lane_b={s['wave2_lane_b_world_macro']} "
        f"lyria_stems={s['lyria_music_stems']} thumbs={s['thumbnails']}"
    )
    return 0



def cmd_deep_scene_pack(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    pkg = load_json(proj / "plans" / "script_package.json")
    pp_path = proj / "plans" / "prompt_pack.json"
    pack = load_json(pp_path) if pp_path.exists() else None
    res = build_deep_scene_pack(
        project_dir=proj,
        script_pkg=pkg,
        prompt_pack=pack,
        film_title=args.title or pkg.get("topic", ""),
        char_names_raw=args.char_names,
        audio_mode=getattr(args, "audio_mode", "hybrid"),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_validate_turns(args: argparse.Namespace) -> int:
    raw = load_json(Path(args.manifest))
    segs = raw.get("turns", raw) if isinstance(raw, dict) else raw
    res = validate_turn_taking(list(segs), audio_mode=args.mode)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["passed"] else 1


def cmd_sound_plan(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    pkg = load_json(proj / "plans" / "script_package.json")
    res = build_lyria_35_sound_plan(
        project_dir=proj,
        script_pkg=pkg,
        film_title=args.title or pkg.get("topic", ""),
        audio_mode=getattr(args, "audio_mode", "hybrid"),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_feel_and_build(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    pid = args.project_id or proj.name
    # Step 1: Setup workspace (Google Vids ONLY)
    build_vids_setup_checklist(proj, project_id=pid, aspect_ratio=args.aspect)
    # Step 2: 6-Agent Idea-to-Cinema Story Architect
    arch = run_story_architect(
        project_dir=proj,
        idea=args.idea,
        duration_sec=float(args.duration_sec),
        language=args.language,
        aspect_ratio=args.aspect,
        visual_style=args.style,
        audio_mode=args.audio_mode,
    )
    pkg = load_json(proj / "plans" / "script_package.json")
    sb = load_json(proj / "plans" / "visual_storyboard.json")
    # Step 3: Prompt Pack (100% storyboard_directed & vo_bridges!)
    pack = build_prompt_pack(pkg, visual_storyboard=sb)
    save_json(proj / "plans" / "prompt_pack.json", pack)
    # Step 4: True 3-Lane Google Vids Plan (STYLE_REF_01 + LOC establishing prompts!)
    vplan = build_vids_batch_plan(
        script_pkg=pkg,
        prompt_pack=pack,
        project_id=pid,
        aspect_ratio=args.aspect,
        generation_mode="dual_lane",
        agent_batch_size=12,
    )
    save_json(proj / "plans" / "vids_batch_plan.json", vplan)
    # Step 5: 20-Section Deep Scene Director Bibles (~2,700 words/scene!)
    char_names = ",".join(f"{c['id']}={c['name']}" for c in pkg.get("character_bible") or [])
    dsp = build_deep_scene_pack(
        project_dir=proj,
        script_pkg=pkg,
        prompt_pack=pack,
        film_title=arch["film_title"],
        char_names_raw=char_names,
        audio_mode=args.audio_mode,
    )
    # Step 6: Cohesive Lyria 3.5 Sound Design & 3D VFX Plan
    snd = build_lyria_35_sound_plan(proj, pkg, film_title=arch["film_title"], audio_mode=args.audio_mode)
    # Step 7: Strict Zero-Collision Audio Turn-Taking Audit (full duration!)
    turns = load_json(proj / "plans" / "audio_turns.json").get("turns") or []
    vt = validate_turn_taking(turns, audio_mode=args.audio_mode, total_duration_sec=arch["total_duration_sec"], strict_handoff=True)

    summary = {
        "schema": "cartoonx-feel-and-build/v4.0",
        "film_title": arch["film_title"],
        "critic_score": arch["critic_score"],
        "critic_passed": arch["critic_passed"],
        "characters": arch["characters"],
        "locations": arch["locations"],
        "plant_payoff_count": arch["plant_payoff_count"],
        "prompt_directed": f"{pack['storyboard_directed_beats']}/{pack['total_prompts']}",
        "vo_bridges_authored": f"{pack['vo_bridge_authored_beats']}/{pack['total_prompts']}",
        "zero_dummy_errors": pack["zero_dummy_errors_verified"],
        "vids_plan_summary": vplan["summary"],
        "deep_scene_avg_words": dsp["avg_words_per_scene_bible"],
        "typography_events": dsp["typography_events"],
        "lyria_35_stems": snd["stem_count"],
        "lyria_35_moods": snd["moods_used"],
        "audio_turn_audit_passed": vt["passed"],
        "audio_turn_errors": vt["errors"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if (arch["critic_passed"] and vt["passed"]) else 1

def cmd_verify_media(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    pkg = load_json(proj / "plans" / "script_package.json")
    res = verify_downloaded_media(pkg, proj / "media" / "clips")
    cs = generate_consistency_contact_sheet(proj, pkg)
    print(
        f"[verify-media] expected={res['total_expected']} present={res['present_count']} "
        f"missing={res['missing_count']} corrupt={res['corrupt_count']} duplicates={res.get('duplicate_count', 0)} "
        f"refs_locked={res.get('references_locked_file', False)} "
        f"coherence={cs.get('overall_coherence_score', 'n/a')}% flagged={cs.get('flagged_count', 0)} "
        f"contact_sheet={cs.get('path') if cs.get('created') else 'none'} "
        f"ready={res['ready_for_render']}"
    )
    return 0 if res["ready_for_render"] else 1


def cmd_contact_sheet(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    pkg = load_json(proj / "plans" / "script_package.json")
    out = Path(args.output) if getattr(args, "output", None) else None
    cs = generate_consistency_contact_sheet(proj, pkg, output_path=out, max_beat_samples=getattr(args, "max_beats", 24))
    print(f"[contact-sheet] {json.dumps(cs)}")
    return 0 if cs.get("created") else 1


def cmd_timeline(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    pkg = load_json(proj / "plans" / "script_package.json")
    pack = load_json(proj / "plans" / "prompt_pack.json")
    manifest = resolve_manifest(args.manifest)
    assets_root = resolve_assets_root(args.assets_root)
    default_vo_words = proj / "plans" / "vo_words.json"
    vo_words_arg = getattr(args, "vo_words", None)
    vo_words_path = Path(vo_words_arg) if vo_words_arg else (default_vo_words if default_vo_words.exists() else None)
    vo_words = load_json(vo_words_path) if vo_words_path else None
    default_vo_audio = proj / "media" / "audio" / "voiceover.mp3"
    vo_dur_sec = probe_audio_duration(default_vo_audio) if default_vo_audio.exists() else 0.0
    cap_style = resolve_caption_style(getattr(args, "caption_style", "cinema_clean"))
    raw_pw = str(getattr(args, "power_words", "") or "").strip()
    custom_pw = [x.strip() for x in raw_pw.split(",") if x.strip()] if raw_pw else None
    pres_pal = True if getattr(args, "preserve_palette", False) else None
    timeline = build_master_timeline(
        script_pkg=pkg,
        prompt_pack=pack,
        manifest=manifest,
        project_dir=proj,
        project_id=args.project_id or proj.name,
        preset=args.preset,
        vo_audio_path=args.vo_audio or str(proj / "media" / "audio" / "voiceover.mp3"),
        assets_root=assets_root,
        caption_style=cap_style,
        vo_words=vo_words,  # type: ignore[arg-type]
        text_anim=getattr(args, "text_anim", "auto"),
        cutout_anim=getattr(args, "cutout_anim", "auto"),
        transition_mode=getattr(args, "transition_mode", "mixed"),
        use_bgm=not getattr(args, "no_bgm", False),
        use_sfx=not getattr(args, "no_sfx", False),
        sfx_intensity=getattr(args, "sfx_intensity", "auto"),
        custom_bgm_path=getattr(args, "bgm_audio", None),
        cta_text=str(getattr(args, "cta", "") or ""),
        cta_start_sec=getattr(args, "cta_start", None),
        custom_power_words=custom_pw,
        preserve_palette=pres_pal,
    )
    out = proj / "plans" / "master_timeline.json"
    save_json(out, timeline)
    # Keep plans/script_package.json beat timings in 100% sync with master_timeline.json (so QA & downstream tools never read stale WPM estimates!)
    vt_by_bi = {int(v["beat_index"]): v for v in timeline.get("video_track", [])}
    pkg_changed = False
    for b in pkg.get("beats", []):
        v = vt_by_bi.get(int(b["beat_index"]))
        if v and (
            b.get("start_sec") != v.get("start_sec")
            or b.get("end_sec") != v.get("end_sec")
            or b.get("duration_sec") != v.get("duration_sec")
        ):
            b["start_sec"] = v["start_sec"]
            b["end_sec"] = v["end_sec"]
            b["duration_sec"] = v["duration_sec"]
            pkg_changed = True
    if pkg_changed or pkg.get("estimated_runtime_sec") != timeline.get("total_duration_sec"):
        pkg["estimated_runtime_sec"] = timeline["total_duration_sec"]
        pkg["estimated_runtime_min"] = round(float(timeline["total_duration_sec"]) / 60.0, 2)
        save_json(proj / "plans" / "script_package.json", pkg)
    print(
        f"[timeline] OK: niche={timeline['niche']} style={timeline.get('visual_style', 'pixar_3d_cartoon')} "
        f"captions={timeline.get('caption_style', 'none')}({len(timeline.get('captions', {}).get('events', []))}) "
        f"beats={timeline['beat_count']} xfade={timeline.get('xfade_count', 0)} cutouts={timeline['cutout_count']} low_sfx={timeline['sfx_count']} "
        f"bgm_beds={len(timeline['audio_plan']['bgm_track'])} overlays={timeline['typography_count']}"
    )
    return 0


def cmd_preview(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    pkg = load_json(proj / "plans" / "script_package.json")
    pack = load_json(proj / "plans" / "prompt_pack.json")
    timeline = load_json(proj / "plans" / "master_timeline.json")
    out_html = Path(args.output) if getattr(args, "output", None) and str(args.output).endswith(".html") else (proj / "output" / "storyboard_preview.html")
    path = export_storyboard_preview_html(pkg, pack, timeline, out_html)
    print(f"[preview] OK: storyboard_html={path}")
    return 0


def cmd_qa(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    pkg = load_json(proj / "plans" / "script_package.json")
    pack = load_json(proj / "plans" / "prompt_pack.json")
    timeline = load_json(proj / "plans" / "master_timeline.json")
    manifest = resolve_manifest(args.manifest)
    report = run_12_gate_qa(pkg, pack, timeline, manifest)
    out = proj / "output" / "qa_report.json"
    save_json(out, report)
    print(f"[qa] niche={report['niche']} mode={report['mode']} score={report['passed_gates']}/{report['total_gates']} all_passed={report['all_passed']}")
    for g in report["gates"]:
        tag = "PASS" if g["passed"] else "FAIL"
        print(f"  [{tag}] {g['id']} {g['name']}: {g['detail']}")
    return 0 if (report["all_passed"] or not args.strict) else 1


def cmd_render(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    timeline = load_json(proj / "plans" / "master_timeline.json")
    default_out = proj / "output" / ("clip_polish_job.json" if args.backend == "clip-polish-mcp" else "final_master.mp4")
    out_path = Path(args.output) if args.output else default_out
    assets_root = resolve_assets_root(args.assets_root)
    res = execute_render(
        timeline=timeline,
        output_path=out_path,
        backend=args.backend,
        assets_root=assets_root,
        dry_run=args.dry_run,
        workers=args.workers,
        resume=not args.no_resume,
    )
    print(f"[render] OK: {json.dumps(res)}")
    if args.dry_run and args.backend == "ffmpeg":
        return 0 if res.get("live_ffmpeg_vzoom_and_cutout_smoke", {}).get("passed") else 2
    return 0


def cmd_verify_output(args: argparse.Namespace) -> int:
    proj = Path(args.project)
    vid = Path(args.video) if getattr(args, "video", None) else None
    res = verify_rendered_output(proj, video_path=vid, num_frames=getattr(args, "frames", 6))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("passed") else 1


def cmd_finalize(args: argparse.Namespace) -> int:
    """1-shot post-generation autopilot: stage -> prompts -> verify-media -> timeline -> preview -> qa --strict -> render -> verify-output."""
    import shutil
    from PIL import Image  # type: ignore

    proj = Path(args.project)
    pid = args.project_id or proj.name
    clips_dir = proj / "media" / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    if getattr(args, "downloads_dir", None):
        dl_dir = Path(args.downloads_dir).expanduser().resolve()
        staged = 0
        vid_exts = {".mp4", ".mov", ".webm", ".mkv"}
        skip_exts = {".crdownload", ".tmp", ".part"}
        for f in sorted(dl_dir.glob("*_scene_*")):
            if not f.is_file() or f.name.startswith("."):
                continue
            ext = f.suffix.lower()
            if ext in skip_exts:
                continue
            dst = clips_dir / f.name
            try:
                if ext in vid_exts:
                    if f.stat().st_size < 4096:
                        raise ValueError("video file smaller than 4KB")
                else:
                    with Image.open(f) as im:
                        im.verify()
                    if not ext:
                        dst = clips_dir / f"{f.stem}.jpg"
                shutil.copy2(f, dst)
                staged += 1
            except Exception as exc:
                print(f"[finalize] WARN skipped corrupt {f.name}: {exc}")
        print(f"[finalize] staged={staged} from={dl_dir}")

    sb = proj / "plans" / "visual_storyboard.json"
    if sb.exists() and not getattr(args, "skip_prompts", False):
        rc_p = cmd_prompts(argparse.Namespace(project=str(proj), project_id=pid, storyboard=str(sb)))
        if rc_p != 0:
            return rc_p

    rc = cmd_verify_media(argparse.Namespace(project=str(proj), project_id=pid))
    if rc != 0:
        return rc

    rc_tl = cmd_timeline(argparse.Namespace(
        project=str(proj),
        project_id=pid,
        manifest=args.manifest,
        preset=args.preset,
        vo_audio=args.vo_audio,
        vo_words=args.vo_words,
        caption_style=args.caption_style,
        text_anim=args.text_anim,
        cutout_anim=args.cutout_anim,
        transition_mode=args.transition_mode,
        no_bgm=args.no_bgm,
        no_sfx=args.no_sfx,
        sfx_intensity=args.sfx_intensity,
        bgm_audio=getattr(args, "bgm_audio", None),
        cta=args.cta,
        cta_start=args.cta_start,
        power_words=args.power_words,
        preserve_palette=args.preserve_palette,
        assets_root=args.assets_root,
    ))
    if rc_tl != 0:
        return rc_tl

    rc_pv = cmd_preview(argparse.Namespace(project=str(proj), project_id=pid, output=None))
    if rc_pv != 0:
        return rc_pv

    rc_qa = cmd_qa(argparse.Namespace(project=str(proj), project_id=pid, manifest=args.manifest, strict=True))
    if rc_qa != 0:
        return rc_qa

    rc_ren = cmd_render(argparse.Namespace(
        project=str(proj),
        project_id=pid,
        output=args.output,
        backend="ffmpeg",
        assets_root=args.assets_root,
        workers=args.workers,
        no_resume=args.no_resume,
        dry_run=False,
    ))
    if rc_ren != 0:
        return rc_ren

    return cmd_verify_output(argparse.Namespace(
        project=str(proj),
        project_id=pid,
        video=args.output,
        frames=getattr(args, "frames", 6),
    ))


def cmd_self_test(args: argparse.Namespace) -> int:
    from tests.release_gate import run_release_self_test

    manifest = resolve_manifest(getattr(args, "manifest", None))
    assets_root = resolve_assets_root(getattr(args, "assets_root", None))
    res = run_release_self_test(manifest, assets_root=assets_root)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("all_passed") else 1


def cmd_autopilot(args: argparse.Namespace) -> int:
    steps = [cmd_setup]
    if getattr(args, "with_voice", False):
        steps.append(cmd_voice)
    steps.extend([cmd_script, cmd_prompts, cmd_vids_plan, cmd_timeline, cmd_preview, cmd_qa, cmd_render])
    for fn in steps:
        rc = fn(args)
        if rc != 0:
            return rc
    return 0


def cmd_niches(_args: argparse.Namespace) -> int:
    for n in list_niches():
        print(f"  - {n['id']:13s} | {n['display_name']}")
    return 0


def cmd_styles(_args: argparse.Namespace) -> int:
    for s in list_visual_styles():
        print(f"  - {s['id']:18s} | {s['display_name']}")
    return 0


def cmd_caption_styles(_args: argparse.Namespace) -> int:
    for cid, cinfo in CAPTION_STYLES.items():
        print(f"  - {cid:18s} | {cinfo['display_name']}: {cinfo['description']}")
    return 0


def cmd_voice_providers(_args: argparse.Namespace) -> int:
    for pid, pinfo in get_voice_provider_status().items():
        src = pinfo.get("source", "")
        state = f"READY({src})" if pinfo["configured"] else "NO_KEY/BIN"
        dv = f" | default_voice={pinfo['saved_default_voice']}" if pinfo.get("saved_default_voice") else ""
        print(f"  - {pid:12s} | {state:18s} | models={','.join(pinfo['models'])} | voices={','.join(pinfo['voices'][:6])}{dv}")
    return 0


TEXT_ANIM_CHOICES = [
    "auto", "mixed", "fade", "type", "smooth_popup", "blur_in",
    "bounce_left", "bounce_right", "wipe_right", "wipe_left", "slide_up", "flicker",
]
CUTOUT_ANIM_CHOICES = ["auto", "slide_fade_up", "slide_up_slow", "fade_in"]
TRANSITION_MODE_CHOICES = ["mixed", "cuts"]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="CartoonX v4.0.0 — 6-Agent Story Architect & 3D Cinema Backend CLI (Google Vids vids_* ONLY)")
    sub = p.add_subparsers(dest="command", required=True)

    def add_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--project", required=True, help="Project directory path")
        sp.add_argument("--project-id", default=None, help="Project slug ID")

    sp_setup = sub.add_parser("setup")
    add_common(sp_setup)
    sp_setup.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])
    sp_setup.set_defaults(func=cmd_setup)

    sp_voice = sub.add_parser("voice")
    add_common(sp_voice)
    sp_voice.add_argument("--script", required=True)
    sp_voice.add_argument("--language", default="hinglish", choices=["hindi", "hinglish", "english", "nepali"])
    sp_voice.add_argument("--voice", default="anuj", help=f"Voice alias ({', '.join(CARTESIA_VOICES.keys())}), Gemini voice (Charon/Kore/Puck), or provider UUID")
    sp_voice.add_argument("--provider", default="auto", choices=PROVIDER_CHOICES)
    sp_voice.add_argument("--emotion", default="neutral", choices=EMOTION_CHOICES)
    sp_voice.add_argument("--align", default="auto", choices=ALIGN_CHOICES)
    sp_voice.add_argument("--input-audio", default=None, help="Existing Google AI Studio or custom voiceover MP3/WAV")
    sp_voice.add_argument("--no-trim-silence", action="store_true", help="Keep original silences (default trims dead-air)")
    sp_voice.add_argument("--max-pause-sec", type=float, default=0.32, help="Tighten internal dead-air silences > N sec down to natural breaths (0 disables)")
    sp_voice.add_argument("--api-key", default=None, help="Optional API key (auto-saved privately to ~/.cartoonx/credentials.json unless --no-save-key)")
    sp_voice.add_argument("--no-save-key", action="store_true", help="Do not persist --api-key into ~/.cartoonx/credentials.json")
    sp_voice.set_defaults(func=cmd_voice)

    sp_script = sub.add_parser("script")
    add_common(sp_script)
    sp_script.add_argument("--script", required=True)
    sp_script.add_argument("--topic", default=None)
    sp_script.add_argument("--niche", default="auto")
    sp_script.add_argument("--style", default="pixar_3d_cartoon")
    sp_script.add_argument("--editorial-mode", default="auto", choices=EDITORIAL_MODE_CHOICES)
    sp_script.add_argument("--mode", default="4s", choices=["3s", "4s", "10s", "15s"])
    sp_script.add_argument("--generation-pipeline", default="image_plus_video", choices=PIPELINE_CHOICES)
    sp_script.add_argument("--scene-gap", type=float, default=None, help="Seconds per scene (e.g. 0.5, 1.2, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, or custom)")
    sp_script.add_argument("--custom-style", default="", help="Custom style/medium description or reference analysis")
    sp_script.add_argument("--custom-palette", default="", help="Custom color palette description or hexes")
    sp_script.add_argument("--custom-bg", default="", help="Custom background type/aesthetic direction")
    sp_script.add_argument("--language", default="hinglish", choices=["hindi", "hinglish", "english", "nepali"])
    sp_script.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])
    sp_script.add_argument("--video-ratio", type=float, default=0.75)
    sp_script.add_argument("--video-model", default=None)
    sp_script.add_argument("--vo-words", default=None)
    sp_script.add_argument("--storyboard", default=None)
    sp_script.add_argument("--beat-sync", default=None, help="Optional plans/vo_beat_sync.json with exact cut timestamps & camera_move choreography")
    sp_script.add_argument("--preserve-palette", action="store_true", help="Preserve exact custom/sunlit reference palette without dark vignette or color-grade shift")
    sp_script.set_defaults(func=cmd_script)

    sp_sbt = sub.add_parser("storyboard-template")
    add_common(sp_sbt)
    sp_sbt.add_argument("--output", default=None)
    sp_sbt.set_defaults(func=cmd_storyboard_template)

    sp_prompts = sub.add_parser("prompts")
    add_common(sp_prompts)
    sp_prompts.add_argument("--storyboard", default=None)
    sp_prompts.set_defaults(func=cmd_prompts)

    sp_vp = sub.add_parser("vids-plan", help="Build Dual-Lane 2-Wave Google Vids Production Plan (`vids_*` ONLY)")
    add_common(sp_vp)
    sp_vp.add_argument("--generation-mode", default="dual_lane", choices=["dual_lane", "single_lane"])
    sp_vp.add_argument("--agent-batch-size", type=int, default=12, help="Wave-2 lane batch cap (1..24)")
    sp_vp.add_argument("--strict-micro-batch", action="store_true", help="Cap Wave-2 lane batches to <=5 shots")
    sp_vp.set_defaults(func=cmd_vids_plan)

    sp_dsp = sub.add_parser("deep-scene-pack", help="Compile 20-section ~3-4 page Director Bible per scene + compact Google Vids dispatch JSON")
    add_common(sp_dsp)
    sp_dsp.add_argument("--title", default="", help="Film title for sky-layered intro title card (e.g. 'One Brave Trunk')")
    sp_dsp.add_argument("--char-names", default="", help="First-appearance name callouts (e.g. 'CHAR_01=Polly,CHAR_02=Kulu,CHAR_03=Hunter')")
    sp_dsp.add_argument("--audio-mode", default="hybrid", choices=["hybrid", "ambient", "dialogue"], help="hybrid=VO+Char strict turn-taking | ambient=No VO + env + micro-sounds | dialogue=Full char-spoken")
    sp_dsp.set_defaults(func=cmd_deep_scene_pack)

    sp_vt = sub.add_parser("validate-turns", help="Verify 0%% narrator-vs-character voice collision across timed audio turns")
    sp_vt.add_argument("--manifest", required=True, help="JSON file containing list of {start_sec, end_sec, owner, speaker?} turns")
    sp_vt.add_argument("--mode", default="hybrid", choices=["hybrid", "ambient", "dialogue"])
    sp_vt.set_defaults(func=cmd_validate_turns)

    sp_snd = sub.add_parser("sound-plan", help="Generate per-mood Lyria 3.5 sound-design & 3D VFX sheet for vids_music_master")
    add_common(sp_snd)
    sp_snd.add_argument("--title", default="")
    sp_snd.add_argument("--audio-mode", default="hybrid", choices=["hybrid", "ambient", "dialogue"])
    sp_snd.set_defaults(func=cmd_sound_plan)

    sp_fab = sub.add_parser("feel-and-build", aliases=["story-architect"], help="6-Agent 1-line idea -> Story/CAST/Twist -> Prompts -> 3-Lane Vids -> Lyria 3.5 -> 20-Sec Bibles")
    add_common(sp_fab)
    sp_fab.add_argument("--idea", required=True, help="Short 1-line story idea (CartoonX feels & builds the whole original story!)")
    sp_fab.add_argument("--duration-sec", type=float, default=60.0)
    sp_fab.add_argument("--language", default="english", choices=["hindi", "hinglish", "english", "nepali"])
    sp_fab.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])
    sp_fab.add_argument("--style", default="pixar_3d_cartoon")
    sp_fab.add_argument("--audio-mode", default="hybrid", choices=["hybrid", "ambient", "dialogue"])
    sp_fab.set_defaults(func=cmd_feel_and_build)

    sp_vm = sub.add_parser("verify-media")
    add_common(sp_vm)
    sp_vm.set_defaults(func=cmd_verify_media)

    sp_csheet = sub.add_parser("contact-sheet")
    add_common(sp_csheet)
    sp_csheet.add_argument("--output", default=None)
    sp_csheet.add_argument("--max-beats", type=int, default=24)
    sp_csheet.set_defaults(func=cmd_contact_sheet)

    sp_tl = sub.add_parser("timeline")
    add_common(sp_tl)
    sp_tl.add_argument("--manifest", default=None)
    sp_tl.add_argument("--preset", default="1080p", choices=["turbo", "fast", "1080p", "4k"])
    sp_tl.add_argument("--vo-audio", default=None)
    sp_tl.add_argument("--vo-words", default=None)
    sp_tl.add_argument("--caption-style", default="cinema_clean", choices=CAPTION_STYLE_CHOICES)
    sp_tl.add_argument("--text-anim", default="auto", choices=TEXT_ANIM_CHOICES)
    sp_tl.add_argument("--cutout-anim", default="auto", choices=CUTOUT_ANIM_CHOICES)
    sp_tl.add_argument("--transition-mode", default="mixed", choices=TRANSITION_MODE_CHOICES)
    sp_tl.add_argument("--no-bgm", action="store_true", help="Skip background music track (SFX-only or pure VO)")
    sp_tl.add_argument("--bgm-audio", default=None, help="Path to user's own custom background music MP3/WAV/M4A (sidechain-ducked under VO)")
    sp_tl.add_argument("--no-sfx", action="store_true", help="Skip SFX track")
    sp_tl.add_argument("--sfx-intensity", default="auto", choices=SFX_INTENSITY_CHOICES, help="Beat-mapped SFX design profile (auto|cinema|dynamic|subtle)")
    sp_tl.add_argument("--cta", default="", help="Optional floating sky-zone CTA pill (e.g. 'Subscribe @handle')")
    sp_tl.add_argument("--cta-start", type=float, default=None, help="Start second for optional CTA pill (default: last 5.5s)")
    sp_tl.add_argument("--power-words", default="", help="Comma-separated extra power words to keep highlighted in warm gold")
    sp_tl.add_argument("--preserve-palette", action="store_true", help="Preserve exact reference palette cleanly (no dark vignette)")
    sp_tl.add_argument("--assets-root", default=None)
    sp_tl.set_defaults(func=cmd_timeline)

    sp_prev = sub.add_parser("preview")
    add_common(sp_prev)
    sp_prev.add_argument("--output", default=None)
    sp_prev.set_defaults(func=cmd_preview)

    sp_qa = sub.add_parser("qa")
    add_common(sp_qa)
    sp_qa.add_argument("--manifest", default=None)
    sp_qa.add_argument("--strict", action="store_true")
    sp_qa.set_defaults(func=cmd_qa)

    sp_ren = sub.add_parser("render")
    add_common(sp_ren)
    sp_ren.add_argument("--output", default=None)
    sp_ren.add_argument("--backend", default="ffmpeg", choices=["ffmpeg", "clip-polish-mcp"])
    sp_ren.add_argument("--assets-root", default=None)
    sp_ren.add_argument("--workers", type=int, default=0)
    sp_ren.add_argument("--no-resume", action="store_true")
    sp_ren.add_argument("--dry-run", action="store_true")
    sp_ren.set_defaults(func=cmd_render)

    sp_auto = sub.add_parser("autopilot")
    add_common(sp_auto)
    sp_auto.add_argument("--script", required=True)
    sp_auto.add_argument("--topic", default=None)
    sp_auto.add_argument("--niche", default="auto")
    sp_auto.add_argument("--style", default="pixar_3d_cartoon")
    sp_auto.add_argument("--editorial-mode", default="auto", choices=EDITORIAL_MODE_CHOICES)
    sp_auto.add_argument("--mode", default="4s", choices=["3s", "4s", "10s", "15s"])
    sp_auto.add_argument("--generation-pipeline", default="image_plus_video", choices=PIPELINE_CHOICES)
    sp_auto.add_argument("--scene-gap", type=float, default=None)
    sp_auto.add_argument("--custom-style", default="")
    sp_auto.add_argument("--custom-palette", default="")
    sp_auto.add_argument("--custom-bg", default="")
    sp_auto.add_argument("--language", default="hinglish", choices=["hindi", "hinglish", "english", "nepali"])
    sp_auto.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])
    sp_auto.add_argument("--video-ratio", type=float, default=0.75)
    sp_auto.add_argument("--video-model", default=None)
    sp_auto.add_argument("--vo-words", default=None)
    sp_auto.add_argument("--storyboard", default=None)
    sp_auto.add_argument("--beat-sync", default=None)
    sp_auto.add_argument("--preserve-palette", action="store_true")
    sp_auto.add_argument("--no-bgm", action="store_true")
    sp_auto.add_argument("--bgm-audio", default=None)
    sp_auto.add_argument("--no-sfx", action="store_true")
    sp_auto.add_argument("--sfx-intensity", default="auto", choices=SFX_INTENSITY_CHOICES)
    sp_auto.add_argument("--cta", default="")
    sp_auto.add_argument("--cta-start", type=float, default=None)
    sp_auto.add_argument("--power-words", default="")
    sp_auto.add_argument("--with-voice", action="store_true")
    sp_auto.add_argument("--input-audio", default=None)
    sp_auto.add_argument("--no-trim-silence", action="store_true")
    sp_auto.add_argument("--max-pause-sec", type=float, default=0.32)
    sp_auto.add_argument("--api-key", default=None)
    sp_auto.add_argument("--no-save-key", action="store_true")
    sp_auto.add_argument("--voice", default="anuj")
    sp_auto.add_argument("--provider", default="auto", choices=PROVIDER_CHOICES)
    sp_auto.add_argument("--emotion", default="neutral", choices=EMOTION_CHOICES)
    sp_auto.add_argument("--align", default="auto", choices=ALIGN_CHOICES)
    sp_auto.add_argument("--generation-mode", default="dual_lane", choices=["dual_lane", "single_lane"])
    sp_auto.add_argument("--agent-batch-size", type=int, default=20)
    sp_auto.add_argument("--strict-micro-batch", action="store_true")
    sp_auto.add_argument("--manifest", default=None)
    sp_auto.add_argument("--preset", default="1080p", choices=["turbo", "fast", "1080p", "4k"])
    sp_auto.add_argument("--caption-style", default="cinema_clean", choices=CAPTION_STYLE_CHOICES)
    sp_auto.add_argument("--text-anim", default="auto", choices=TEXT_ANIM_CHOICES)
    sp_auto.add_argument("--cutout-anim", default="auto", choices=CUTOUT_ANIM_CHOICES)
    sp_auto.add_argument("--transition-mode", default="mixed", choices=TRANSITION_MODE_CHOICES)
    sp_auto.add_argument("--vo-audio", default=None)
    sp_auto.add_argument("--assets-root", default=None)
    sp_auto.add_argument("--workers", type=int, default=0)
    sp_auto.add_argument("--no-resume", action="store_true")
    sp_auto.add_argument("--strict", action="store_true")
    sp_auto.add_argument("--output", default=None)
    sp_auto.add_argument("--backend", default="ffmpeg", choices=["ffmpeg", "clip-polish-mcp"])
    sp_auto.add_argument("--dry-run", action="store_true")
    sp_auto.set_defaults(func=cmd_autopilot)

    sp_n = sub.add_parser("niches")
    sp_n.set_defaults(func=cmd_niches)

    sp_s = sub.add_parser("styles")
    sp_s.set_defaults(func=cmd_styles)

    sp_cs = sub.add_parser("caption-styles")
    sp_cs.set_defaults(func=cmd_caption_styles)

    sp_vp = sub.add_parser("voice-providers")
    sp_vp.set_defaults(func=cmd_voice_providers)

    sp_tr = sub.add_parser("trends")
    sp_tr.add_argument("--topic", default=None)
    sp_tr.add_argument("--niche", default="auto")
    sp_tr.add_argument("--geo", default="IN")
    sp_tr.add_argument("--limit", type=int, default=8)
    sp_tr.set_defaults(func=cmd_trends)

    sp_ai = sub.add_parser("aistudio-script")
    sp_ai.add_argument("--script", required=True)
    sp_ai.add_argument("--tone", default="deep")
    sp_ai.add_argument("--language", default="hinglish", choices=["hindi", "hinglish", "english", "nepali"])
    sp_ai.add_argument("--output", default=None)
    sp_ai.set_defaults(func=cmd_aistudio_script)

    sp_doc = sub.add_parser("doctor")
    sp_doc.add_argument("--assets-root", default=None)
    sp_doc.set_defaults(func=cmd_doctor)

    sp_keys = sub.add_parser("keys", help="Manage private local API keys (~/.cartoonx/credentials.json — save once, never re-ask)")
    sp_keys.add_argument("keys_action", nargs="?", default="status", choices=["status", "set", "clear"])
    sp_keys.add_argument("--provider", default=None, choices=["cartesia", "elevenlabs", "gemini", "google", "openai"])
    sp_keys.add_argument("--key", default=None, help="API key to save locally under ~/.cartoonx/credentials.json (0600)")
    sp_keys.add_argument("--key-stdin", action="store_true", help="Read API key securely from stdin (avoids shell history)")
    sp_keys.add_argument("--default-voice", default=None, help="Optional saved default voice alias/name/UUID for this provider")
    sp_keys.set_defaults(func=cmd_keys)

    sp_pal = sub.add_parser("palette-extract")
    sp_pal.add_argument("--images", nargs="+", required=True, help="1..N reference image paths to sample exact hex swatches")
    sp_pal.add_argument("--palette-id", default="PALETTE_USER_REFERENCE")
    sp_pal.add_argument("--output", default=None)
    sp_pal.set_defaults(func=cmd_palette_extract)

    sp_sa = sub.add_parser("script-audit")
    sp_sa.add_argument("--script", required=True, help="Path to draft script.txt to audit for viral hook, pacing, pivots & SFX richness")
    sp_sa.add_argument("--language", default="hindi", choices=["hindi", "hinglish", "english", "nepali"])
    sp_sa.add_argument("--target-sec", type=float, default=45.0, help="Target runtime in seconds (e.g. 30, 45, 60, 180, 600)")
    sp_sa.add_argument("--niche", default="auto")
    sp_sa.set_defaults(func=cmd_script_audit)

    sp_vo = sub.add_parser("verify-output")
    add_common(sp_vo)
    sp_vo.add_argument("--video", default=None, help="Path to rendered MP4 (default: <project>/output/final_master.mp4)")
    sp_vo.add_argument("--frames", type=int, default=6, help="Number of evenly spaced frames in qa_frames_strip.jpg (3..9)")
    sp_vo.set_defaults(func=cmd_verify_output)

    sp_fin = sub.add_parser("finalize", help="1-shot post-generation autopilot: stage -> prompts -> verify-media -> timeline -> preview -> qa --strict -> render -> verify-output")
    add_common(sp_fin)
    sp_fin.add_argument("--downloads-dir", default=None, help="Optional directory containing downloaded *_scene_* media files to verify & stage into media/clips/")
    sp_fin.add_argument("--skip-prompts", action="store_true", help="Skip re-running prompts even if plans/visual_storyboard.json exists")
    sp_fin.add_argument("--manifest", default=None)
    sp_fin.add_argument("--preset", default="1080p", choices=["turbo", "fast", "1080p", "4k"])
    sp_fin.add_argument("--vo-audio", default=None)
    sp_fin.add_argument("--vo-words", default=None)
    sp_fin.add_argument("--caption-style", default="cinema_clean", choices=CAPTION_STYLE_CHOICES)
    sp_fin.add_argument("--text-anim", default="auto", choices=TEXT_ANIM_CHOICES)
    sp_fin.add_argument("--cutout-anim", default="auto", choices=CUTOUT_ANIM_CHOICES)
    sp_fin.add_argument("--transition-mode", default="mixed", choices=TRANSITION_MODE_CHOICES)
    sp_fin.add_argument("--no-bgm", action="store_true", help="Skip background music track (SFX-only or pure VO)")
    sp_fin.add_argument("--bgm-audio", default=None, help="Path to user's own custom background music MP3/WAV/M4A (sidechain-ducked under VO)")
    sp_fin.add_argument("--no-sfx", action="store_true", help="Skip SFX track")
    sp_fin.add_argument("--sfx-intensity", default="auto", choices=SFX_INTENSITY_CHOICES)
    sp_fin.add_argument("--cta", default="")
    sp_fin.add_argument("--cta-start", type=float, default=None)
    sp_fin.add_argument("--power-words", default="")
    sp_fin.add_argument("--preserve-palette", action="store_true")
    sp_fin.add_argument("--assets-root", default=None)
    sp_fin.add_argument("--output", default=None)
    sp_fin.add_argument("--workers", type=int, default=0)
    sp_fin.add_argument("--no-resume", action="store_true")
    sp_fin.add_argument("--frames", type=int, default=6, help="Number of frames in qa_frames_strip.jpg (3..9)")
    sp_fin.set_defaults(func=cmd_finalize)

    sp_st = sub.add_parser("self-test")
    sp_st.add_argument("--manifest", default=None)
    sp_st.add_argument("--assets-root", default=None)
    sp_st.set_defaults(func=cmd_self_test)
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
