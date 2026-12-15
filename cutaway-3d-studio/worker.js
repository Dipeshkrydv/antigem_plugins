// Cutaway 3D Studio — AntiGem MCP Worker (v1.1.0)
// Universal Desktop Blender 4.x + Android Phone Three.js Web3D One-Take Cutaway Studio
// + Integrated Agent Video Toolkit QC, Contact Sheet, SFX Sync-Check, WPM Pace Guard,
// Audio-Anchored Cue Binding, Copy Lint, SRT/VTT Subtitles, Multi-Aspect Cutdowns & Publish Kit.

const PLUGIN_ID = 'cutaway-3d-studio';
const PLUGIN_VERSION = '1.1.0';

const WORLD_THEMES = {
  forest_clay: {
    section_material: 'red_clay',
    surface_material: 'grass',
    topsoil_material: 'topsoil',
    sky_top: '#355485',
    sky_horizon: '#a4bad2',
    scenery: ['spruce_forest', 'bushes', 'pebbles', 'roots']
  },
  ocean_deep: {
    section_material: 'seafloor_sand',
    surface_material: null,
    topsoil_material: null,
    sky_top: '#24578a',
    sky_horizon: '#a2cde0',
    scenery: ['ocean_surface', 'coral_reef', 'kelp']
  },
  desert_sand: {
    section_material: 'desert_sand',
    surface_material: 'desert_sand',
    topsoil_material: null,
    sky_top: '#2e66a8',
    sky_horizon: '#d8cfb8',
    scenery: ['pebbles']
  },
  arctic_ice: {
    section_material: 'arctic_ice',
    surface_material: 'snow',
    topsoil_material: null,
    sky_top: '#2f537e',
    sky_horizon: '#c5d8e8',
    scenery: ['pebbles']
  },
  mountain_rock: {
    section_material: 'rock',
    surface_material: 'grass',
    topsoil_material: 'topsoil',
    sky_top: '#355485',
    sky_horizon: '#a4bad2',
    scenery: ['spruce_forest', 'pebbles']
  },
  mars_red: {
    section_material: 'mars_regolith',
    surface_material: 'mars_regolith',
    topsoil_material: null,
    sky_top: '#7a4533',
    sky_horizon: '#d19b7b',
    scenery: ['pebbles']
  }
};

const MATERIALS = [
  'red_clay', 'ochre_soil', 'desert_sand', 'arctic_ice', 'ocean_water_section',
  'seafloor_sand', 'rock', 'mars_regolith', 'topsoil', 'grass', 'far_grass',
  'far_hill', 'spruce', 'spruce_var', 'bush', 'trunk', 'pebble', 'root',
  'coral_orange', 'coral_teal', 'kelp', 'snow', 'brick', 'stone_brick',
  'concrete', 'plank', 'timber', 'gravel', 'steel', 'hull_yellow', 'hull_navy',
  'hull_interior', 'brass', 'copper', 'charcoal', 'glass', 'water', 'water_top',
  'bulb_emit', 'console_cyan', 'console_amber', 'fire_core', 'fire_halo',
  'naming_cream', 'naming_gold', 'arrow_water', 'arrow_air', 'arrow_heat',
  'arrow_lift', 'skin', 'skin_dark', 'shirt_cream', 'shirt_navy', 'shirt_orange',
  'trousers_slate', 'boots', 'hair_brown', 'leather', 'hat_ochre', 'tool_wood',
  'olive', 'red_accent', 'yellow_accent', 'blue_accent', 'fox_orange', 'white_soft'
];

const OBJECT_TYPES = [
  'box', 'cylinder', 'sphere', 'plank_row', 'beam_row', 'ladder',
  'water_volume', 'point_light', 'tube_outline', 'arrow_3d',
  'particle_burst', 'composite'
];

const ANIM_KINDS = [
  'drop', 'pop', 'extrude_z', 'extrude_x', 'hide_toggle', 'shrink_down',
  'hinge_rotate', 'draw_outline', 'bob_wave', 'spin', 'wag_z'
];

const POSES = ['idle', 'dig', 'shield', 'hammer', 'work', 'inspect', 'point', 'triumph'];
const TOOLS = ['none', 'shovel', 'mallet', 'wrench'];
const HEADGEAR = ['hat', 'helmet', 'dome_helmet', 'none'];

function mcpListener(handler) {
  return (message, _sender, sendResponse) => {
    if (!message || message.type !== 'mcp_tool_call') return false;
    Promise.resolve()
      .then(() => handler(message.tool, message.args || {}))
      .then(
        res => sendResponse(res),
        err => sendResponse({
          isError: true,
          content: [{ type: 'text', text: JSON.stringify({ success: false, error: String(err?.message || err) }) }]
        })
      );
    return true;
  };
}

async function execute(tool, args = {}) {
  if (tool === 'cutaway3d_status') {
    return {
      id: PLUGIN_ID,
      name: 'Cutaway 3D Studio',
      version: PLUGIN_VERSION,
      status: 'ready',
      pacing_default: 'calm_cinematic (>=45f smootherstep glides, >=12f smoothstep drops, exact Frame-0 loop-back)',
      engines: {
        tier1_desktop: 'Blender 4.x EEVEE Next / Cycles (Metal/CUDA/CPU) + MPFB 163-bone rig + procedural 7-head fallback + 180° shutter motion blur',
        tier2_android_mobile: 'Self-contained Three.js WebGL PBR player (`player.html`, 30-60fps live on Android/AntiGem chat + deterministic `window.renderAt(t)` headless MP4 export)'
      },
      production_suite: [
        'engine/cutaway_carver.py (zero-Boolean 2D interval subdivision)',
        'engine/qc_engine.py (4x3 tile still/black/Frame-0/hook QC + 2-pass -14 LUFS --fix)',
        'engine/contact_sheet.py (tiled visual critique sheet)',
        'engine/sync_check.py (zero-numpy SFX-to-movement +/-120ms verifier)',
        'engine/pacing_sync.py (WPM voice pace guard + audio-anchored `cue:` binding)',
        'engine/copy_lint.py (AI-slop & cliché copy linter)',
        'engine/repurpose.py (SRT/VTT, 16:9 & 1:1 cutdowns, brand profiles, publish_kit.json)'
      ],
      zero_numpy_required: true,
      android_termux_safe: true
    };
  }

  if (tool === 'cutaway3d_list_presets') {
    return {
      presets: [
        { id: 'underground_bunker', path: 'presets/underground_bunker.json', theme: 'forest_clay', duration_s: 18.0, description: 'Calm red-clay forest shelter cutaway with flood, brick/plank build, drainage sump, 3D teaching arrows & wagging fox.' },
        { id: 'ocean_submarine', path: 'presets/ocean_submarine.json', theme: 'ocean_deep', duration_s: 18.0, description: 'Deep-sea research submarine cutaway with glass dome, sonar console, copper battery core, ballast tank, spinning propeller & seafloor crab.' }
      ],
      world_themes: Object.keys(WORLD_THEMES),
      materials_count: MATERIALS.length,
      materials: MATERIALS,
      object_types: OBJECT_TYPES,
      anim_kinds: ANIM_KINDS,
      character_poses: POSES,
      character_tools: TOOLS,
      character_headgear: HEADGEAR
    };
  }

  if (tool === 'cutaway3d_plan_film') {
    const topic = String(args.topic || 'Underground Shelter').trim();
    const themeKey = WORLD_THEMES[args.world_theme] ? args.world_theme : 'forest_clay';
    const variant = args.variant === 'B' ? 'B' : 'A';
    const durationS = Math.max(12, Math.min(90, Number(args.duration_s || 60)));
    const fps = 30;
    const totalFrames = Math.round(durationS * fps);
    const slug = topic.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '') || 'cutaway_3d';
    return {
      topic,
      slug,
      variant,
      world_theme: themeKey,
      theme_defaults: WORLD_THEMES[themeKey],
      pacing_profile: 'calm_cinematic',
      fps,
      total_frames: totalFrames,
      dimensions: [1080, 1920],
      recommended_beats: [
        { beat: 1, phase: 'Opening', share: '0%-15%', camera: 'Wide square-on cutaway (ground y=0.62, horizon y=0.30), calm 2 deg/s drift' },
        { beat: 2, phase: 'Failure 1', share: '15%-30%', camera: '54f smootherstep pull-back (x0.80), one clear physical failure' },
        { beat: 3, phase: 'Fix + Build', share: '30%-52%', camera: '54f smootherstep push-in (x1.18), smoothstep 14f drops & extrusions' },
        { beat: 4, phase: 'Naming + 3D Graphics', share: '52%-72%', camera: '48f calm lean-in, live-drawing 3D cream tube outline + bobbing 3D arrows + yellow stat' },
        { beat: 5, phase: 'Add-List + Payoff + Loop', share: '72%-100%', camera: '54f wide pull-back reveal + 3 staggered props (3rd = gag animal) + 54f silky glide back to exact Frame 0' }
      ],
      workflow: [
        '1. Show clip-by-clip plan in chat and confirm approval.',
        '2. Author film.json (zero hardcoding; use cue:<phrase> if voiceover captions exist).',
        '3. Run `python3 engine/cli.py validate film.json` and `python3 engine/cli.py preview film.json --out out/`.',
        '4. Inspect Android Web3D `out/player.html` & QA stills before rendering.',
        '5. Run `python3 engine/cli.py render film.json --out out/ --qc --fix-loudness --publish-kit`.'
      ]
    };
  }

  if (tool === 'cutaway3d_validate_blueprint') {
    const bp = String(args.blueprint_path || '').trim();
    if (!bp) throw new Error('blueprint_path is required');
    const br = args.brand_path ? ` --brand "${args.brand_path}"` : '';
    return {
      blueprint_path: bp,
      commands: {
        validate_and_copy_lint: `python3 engine/cli.py validate "${bp}"${br}`,
        standalone_copy_lint: `python3 engine/cli.py lint "${bp}"${br}`,
        doctor: 'python3 engine/cli.py doctor',
        self_test: 'python3 engine/cli.py self-test'
      }
    };
  }

  if (tool === 'cutaway3d_render_command') {
    const bp = String(args.blueprint_path || 'film.json').trim();
    const out = String(args.out_dir || 'out').trim();
    const eng = args.engine || 'auto';
    const mob = args.mobile ? ' --mobile' : '';
    const vo = args.vo_path ? ` --vo "${args.vo_path}"` : '';
    const caps = args.captions_json ? ` --captions-json "${args.captions_json}"` : '';
    return {
      blueprint_path: bp,
      out_dir: out,
      commands: {
        preview_first: `python3 engine/cli.py preview "${bp}" --out "${out}" --engine ${eng}${mob}`,
        render_full: `python3 engine/cli.py render "${bp}" --out "${out}" --engine ${eng}${mob}${vo}${caps} --qc --fix-loudness --publish-kit`,
        android_mobile_render: `CUTAWAY3D_MOBILE=1 python3 engine/cli.py render "${bp}" --out "${out}" --engine web3d --mobile`
      }
    };
  }

  if (tool === 'cutaway3d_qc_command') {
    const vid = String(args.video_path || 'out/video.mp4').trim();
    const cmds = {
      visual_and_loudness_qc: `python3 engine/cli.py qc "${vid}"`,
      fix_loudness_2pass: `python3 engine/cli.py qc "${vid}" --fix`,
      contact_sheet: `python3 engine/cli.py contact-sheet "${vid}" -o "${vid.replace(/\.mp4$/i, '')}_sheet.png" --count 10 --cols 5`
    };
    if (args.sfx_path && args.sfx_at_s != null) {
      cmds.sync_check = `python3 engine/cli.py sync-check --video "${vid}" --sfx "${args.sfx_path}" --at ${Number(args.sfx_at_s)} --kind impact`;
    }
    if (args.audio_path) {
      cmds.voice_pace_clamp = `python3 engine/cli.py pace "${args.audio_path}" --text-file script.txt --clamp --max-wpm 155`;
    }
    return { video_path: vid, commands: cmds };
  }

  if (tool === 'cutaway3d_repurpose_command') {
    const bp = String(args.blueprint_path || 'film.json').trim();
    const out = String(args.out_dir || 'out/publish').trim();
    const vid = args.video_path ? ` --video "${args.video_path}"` : '';
    const asp = String(args.aspects || '16:9,1:1');
    return {
      command: `python3 engine/cli.py repurpose "${bp}"${vid} --out "${out}" --aspects "${asp}"`,
      outputs: ['<slug>.srt', '<slug>.vtt', 'DESCRIPTION.md', 'publish_kit.json', '<slug>_thumbs.png', '<slug>_16x9.mp4', '<slug>_1x1.mp4']
    };
  }

  throw new Error(`Unknown Cutaway 3D Studio tool: ${tool}`);
}

chrome.runtime.onMessage.addListener(mcpListener(execute));
