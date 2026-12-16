// Trendy 3D Animation — AntiGem Worker (v1.0.0 — Cinema Director & Hand-Inked 2.5D/3D Animated Short Studio)
// Pure-Code Three.js WebGL2 PBR + Screen-Space WorldInkPass + Two-Tone Cel Shading + Hand-Painted HD Textures
// (17 Styles incl. cutaway_3d, 8 Rigs incl. toon2d Hand-Inked Cast, 33 Packed Worlds, 62 Props, 9 In-World Action FX, 15 Boom Cameras + Film-Director Keyframes + Zero-NumPy Broadcast QC)
// + Still-to-Film depthshot.js + Reference Video Watcher (`studio.py watch`) + AI Image/Flow Router + 13-Gate Critique QA.

const PLUGIN_ID = 'trendy-3d-animation';
const PLUGIN_VERSION = '1.4.0';

const SETS = [
  'pirate_ship', 'bridge_town', 'memory_alley',
  'anatomy_tunnel', 'mind_chamber', 'fern_diorama', 'movie_set_3d',
  'anime_hillside', 'anime_meadow', 'anime_forest', 'anime_sunset', 'anime_autumn', 'anime_twilight',
  'mythology_temple', 'cosmic_realm', 'stickman_cliff', 'vox_diorama', 'sticker_mat',
  'puppet_stage', 'sketchbook_3d', 'noir_loft', 'arcade_arena', 'survival_arena',
  'plaza', 'street', 'living_room', 'bedroom', 'classroom',
  'office', 'farm', 'clinic', 'studio', 'city', 'court'
];

const ANIME_PRESETS = ['hillside', 'meadow', 'deep', 'sunset', 'autumn', 'twilight'];

const RIGS = ['toon2d', 'sculpted', 'stickman', 'puppet', 'chibi', 'sticker', 'voxel', 'blocky'];

const WORLD_FX = ['explosion', 'splash', 'fire', 'smoke', 'burst', 'creak', 'stars', 'notes', 'ring'];

const PRESETS = [
  'toon_chef', 'toon_captain', 'toon_pirate', 'toon_sailor', 'toon_soldier',
  'toon_officer', 'toon_hoodie', 'toon_kid', 'toon_doctor', 'toon_detective',
  'toon_hooded', 'toon_king', 'toon_villager', 'toon_scientist', 'toon_sage',
  'anatomical', 'psych_human', 'fern_figure', 'cinema_hero', 'narrator_3d',
  'deity', 'sage', 'warrior', 'devotee',
  'stickman', 'stick_hoodie', 'stick_explorer',
  'puppet_hero', 'puppet_host', 'puppet_professor',
  'sticker_star', 'paper_anchor', 'voxel_hero', 'detective',
  'kid', 'girl', 'boy', 'dad', 'mom', 'grandma', 'grandpa', 'teacher', 'mayor',
  'boss', 'worker', 'chef', 'doctor', 'dentist', 'cop', 'farmer', 'gamer', 'noob',
  'king', 'robot', 'villain'
];

const PROPS = [
  'cannon_3d', 'furnace_3d', 'cauldron_3d', 'giant_wave_3d',
  'heart_3d', 'lungs_3d', 'synapse_3d', 'brain_3d', 'dna_helix', 'pill_capsule_3d',
  'globe_3d', 'clapperboard_3d', 'clock_3d', 'chess_king_3d',
  'sacred_chakra', 'divine_lotus', 'diya_lamp', 'anime_tree', 'glb',
  'giant_numeral', 'color_orb', 'bar_chart_3d', 'glass_card_3d', 'evidence_board_3d',
  'voxel_coin', 'voxel_heart', 'comic_word_3d', 'signpost_3d',
  'bulb', 'phone', 'bigphone', 'book', 'paper', 'cup', 'pizza', 'trophy', 'money',
  'gavel', 'mic', 'balloon', 'cake', 'alarm', 'laptop', 'sign', 'box', 'ball',
  'car', 'chicken', 'rooster', 'dog', 'cat', 'tv', 'table', 'chair', 'podium',
  'bed', 'tree', 'rock', 'sword', 'poster', 'router', 'bus'
];

const EXPRESSIONS = [
  'smile', 'grin', 'happy', 'laugh', 'smirk', 'surprised', 'shock', 'scared',
  'sad', 'cry', 'angry', 'furious', 'sleepy', 'asleep', 'yawn', 'strain',
  'sus', 'love', 'dead', 'wink', 'nervous', 'blank', 'evil', 'cool',
  'disgust', 'proud', 'dizzy', 'cringe', 'talk'
];

const ACTIONS = [
  'idle', 'walk', 'run', 'sit', 'lie', 'float', 'grow', 'clap', 'wave',
  'point', 'cheer', 'jump', 'dance', 'bow', 'slam', 'facepalm', 'shrug',
  'think', 'yawn', 'stretch', 'tremble', 'shake', 'fall'
];

const BOOM_CAMERA_RECIPES = [
  'boom-slam-in', 'boom-crane-swoop', 'boom-orbit-360', 'boom-whip-reveal',
  'boom-dolly-vertigo', 'boom-low-hero', 'boom-god-reveal', 'boom-spiral-dive',
  'boom-snap-zoom', 'boom-parallax-sweep', 'boom-dutch-impact', 'boom-pendulum',
  'boom-rocket-pullback', 'boom-portal-push', 'boom-over-shoulder'
];

const CAMERA_RECIPES = [
  ...BOOM_CAMERA_RECIPES,
  'ref-drone-descend', 'ref-flight-rise', 'ref-pullback', 'ref-creep',
  'ref-topdown', 'ref-push-slow', 'ref-truck', 'ref-flyover', 'ref-push',
  'ref-push-ramp', 'ref-tilt-up', 'ref-elevate', 'ref-insert', 'ref-shake-push',
  'low-push', 'jump-reframe', 'crane-arc', 'drone-rise', 'fast-push',
  'pullback-reveal', 'creep-up', 'orbit-push', 'top-down', 'settle-push', 'truck-through'
];

const ENGINES = {
  code_3d: 'Pure-Code Three.js WebGL2 PBR + WorldInkPass Cel Shader & Cutaway 3D Dual Engine (17 Official Styles incl. cutaway_3d, 8 Rigs incl. Hand-Inked toon2d + Smooth Sculpted/X-Ray, 33 Packed Worlds, 62 Props, 9 In-World Action FX, 15 Boom Cameras + Direct Film-Director Keyframes) ($0 AI cost)',
  ai_image: 'AI Image-Only Animation via deepdoc / image-story-director + Still-to-Film depthshot.js 2.5D Depth-Parallax Renderer',
  ai_video_flow: 'AI Video Animation via extension_deepx-google-flow (4s-6s clips + <=24 Flow Agent batches + 3D boom prompts)',
  hybrid_3d: 'Real Blender (blender-forge / Blender.app) or Sculta .glb 3D assets mounted inside Three.js Boom Camera Stage'
};

const STYLES = {
  toon_short_3d: {
    label: 'Hand-Inked 2.5D/3D Animated Story Short',
    rig: 'toon2d',
    aliases: ['toon_short', 'animated_short', 'cinema_toon', 'hand_inked_3d', 'story_short_3d', 'cel_3d', 'comic_short_3d', 'pirate_short'],
    palette: ['#D8C8AE', '#1B1222', '#D94430', '#F4BC42', '#3B88C8'],
    default_sets: ['pirate_ship', 'bridge_town', 'memory_alley'],
    moods: ['toon_day', 'toon_golden', 'toon_storm'],
    camera_moves: ['boom-low-hero', 'boom-slam-in', 'boom-crane-swoop', 'boom-dutch-impact', 'boom-dolly-vertigo', 'boom-rocket-pullback'],
    sfx_signature: ['impact', 'whoosh_long', 'boing', 'pop', 'riser'],
    beat_s: 1.15
  },
  cutaway_3d: {
    label: '3D One-Take Cross-Section Cutaway (Calm Engineering & If-You Shorts)',
    rig: 'sculpted',
    aliases: ['cutaway', 'if_you_3d', '3d_if_you', 'cross_section_3d', 'bunker_3d', 'one_take_3d', 'build_up_3d'],
    palette: ['#83442B', '#6F802C', '#123F23', '#FCC99C', '#77ABD2'],
    default_sets: ['fern_diorama', 'vox_diorama'],
    moods: ['day'],
    camera_moves: ['boom-parallax-sweep', 'boom-crane-swoop', 'boom-orbit-360', 'boom-low-hero', 'boom-rocket-pullback'],
    sfx_signature: ['thud', 'pop', 'slide', 'reveal', 'whoosh'],
    beat_s: 1.8
  },
  anatomy_3d: {
    label: '3D Body & Medical Anatomy (X-Ray)',
    rig: 'sculpted',
    aliases: ['anatomy', 'medical_3d', 'body_3d', 'clinic_explainer', 'biology_3d', 'xray_3d'],
    palette: ['#4A0919', '#FF2442', '#38BDF8', '#F8FAFC', '#FACC15'],
    default_sets: ['anatomy_tunnel', 'clinic'],
    moods: ['studio_dark', 'day'],
    camera_moves: ['boom-portal-push', 'boom-orbit-360', 'boom-slam-in', 'boom-crane-swoop', 'boom-dolly-vertigo'],
    sfx_signature: ['whoosh_long', 'impact', 'pop', 'ding', 'riser'],
    beat_s: 1.15
  },
  psychology_3d: {
    label: '3D Psychology & Mind Explainer',
    rig: 'sculpted',
    aliases: ['psychology', 'psych_3d', 'mind_3d', 'brain_3d', 'dark_psychology_3d', 'neuroscience_3d'],
    palette: ['#1E1B4B', '#38BDF8', '#C084FC', '#FACC15', '#F8FAFC'],
    default_sets: ['mind_chamber'],
    moods: ['studio_dark'],
    camera_moves: ['boom-dolly-vertigo', 'boom-orbit-360', 'boom-portal-push', 'boom-crane-swoop', 'boom-low-hero'],
    sfx_signature: ['riser', 'whoosh_long', 'sparkle', 'impact', 'pop'],
    beat_s: 1.15
  },
  documentary_3d: {
    label: '3D Documentary, Maps & Engineering',
    rig: 'sculpted',
    aliases: ['documentary', 'doc_3d', 'fern_3d', 'hoog_3d', 'neo_3d', 'maps_3d', 'engineering_3d', 'kinetic_3d'],
    palette: ['#1B4965', '#DFD3BC', '#D96B38', '#FACC15', '#38BDF8'],
    default_sets: ['fern_diorama', 'vox_diorama'],
    moods: ['day'],
    camera_moves: ['boom-crane-swoop', 'boom-parallax-sweep', 'boom-orbit-360', 'boom-low-hero', 'boom-rocket-pullback'],
    sfx_signature: ['whoosh', 'pop', 'swish', 'ding', 'riser'],
    beat_s: 1.2
  },
  movie_explain_3d: {
    label: '3D Movie Explain & Cinematic Recap',
    rig: 'sculpted',
    aliases: ['movie_3d', 'movie_explain', 'recap_3d', 'cinema_3d', 'story_3d', 'film_3d'],
    palette: ['#0F172A', '#FBBF24', '#38BDF8', '#F43F5E', '#F8FAFC'],
    default_sets: ['movie_set_3d', 'noir_loft'],
    moods: ['noir'],
    camera_moves: ['boom-low-hero', 'boom-whip-reveal', 'boom-dolly-vertigo', 'boom-crane-swoop', 'boom-dutch-impact'],
    sfx_signature: ['impact', 'riser', 'whoosh_long', 'night_hit', 'pop'],
    beat_s: 1.15
  },
  mythology_3d: {
    label: '3D Epic Mythology & Sacred Realms',
    rig: 'chibi',
    aliases: ['toon_mythology', 'mythology', 'devotional_3d', 'krishna_3d', 'chibi_3d'],
    palette: ['#FDF3E1', '#D9531E', '#FFD700', '#1B9AAA', '#231915'],
    default_sets: ['mythology_temple', 'cosmic_realm'],
    moods: ['divine', 'sunset'],
    camera_moves: ['boom-god-reveal', 'boom-crane-swoop', 'boom-orbit-360', 'boom-low-hero', 'boom-rocket-pullback'],
    sfx_signature: ['riser', 'day_chime', 'sparkle', 'ding', 'whoosh_long'],
    beat_s: 1.25
  },
  anime_3d: {
    label: '3D Painterly Anime World (CodeFrames)',
    rig: 'stickman',
    aliases: ['anime', 'anime_bg', 'anime_scenes', 'ghibli_3d', 'shinkai_3d', 'painterly_3d'],
    palette: ['#4C98DC', '#69A446', '#FFE066', '#E06D24', '#1B2E3C'],
    default_sets: ['anime_hillside', 'anime_meadow', 'anime_sunset', 'anime_forest', 'anime_autumn', 'anime_twilight'],
    moods: ['day', 'sunset'],
    camera_moves: ['boom-parallax-sweep', 'boom-crane-swoop', 'boom-slam-in', 'boom-low-hero', 'boom-rocket-pullback'],
    sfx_signature: ['whoosh', 'day_chime', 'sparkle', 'pop', 'swish'],
    beat_s: 1.2
  },
  stickman_3d: {
    label: '3D Stickman Storytelling',
    rig: 'stickman',
    aliases: ['stickman', 'stickman_hybrid', 'stick_figure_3d', 'stick_3d'],
    palette: ['#F5F1E6', '#181614', '#D63C28', '#F0AF0F', '#2A6BD1'],
    default_sets: ['stickman_cliff', 'street', 'city', 'classroom'],
    moods: ['day', 'sunset'],
    camera_moves: ['boom-crane-swoop', 'boom-slam-in', 'boom-low-hero', 'boom-whip-reveal', 'boom-orbit-360'],
    sfx_signature: ['whoosh_long', 'impact', 'pop', 'ding', 'sparkle'],
    beat_s: 1.05
  },
  puppet_3d: {
    label: '3D Puppet, Felt & Clay Studio',
    rig: 'puppet',
    aliases: ['puppet', 'poppit', 'clay_3d', 'felt_3d', 'muppet_3d'],
    palette: ['#6EC6FF', '#B5172C', '#FFB703', '#52B788', '#264653'],
    default_sets: ['puppet_stage'],
    moods: ['day', 'sunset'],
    camera_moves: ['boom-crane-swoop', 'boom-slam-in', 'boom-pendulum', 'boom-snap-zoom', 'boom-rocket-pullback'],
    sfx_signature: ['boing', 'pop', 'clap', 'whoosh', 'sparkle'],
    beat_s: 1.05
  },
  sticker_3d: {
    label: '3D Pop-Art Vinyl Sticker',
    rig: 'sticker',
    aliases: ['sticker', 'sticker_hybrid', 'pop_art_3d', 'vinyl_3d'],
    palette: ['#1D6F6A', '#FFFFFF', '#E63946', '#FFB703', '#06D6A0'],
    default_sets: ['sticker_mat'],
    moods: ['editorial'],
    camera_moves: ['boom-slam-in', 'boom-snap-zoom', 'boom-dutch-impact', 'boom-whip-reveal', 'boom-pendulum'],
    sfx_signature: ['pop', 'boing', 'impact', 'whoosh', 'stamp'],
    beat_s: 0.95
  },
  vox_3d: {
    label: 'Vox 3D Pop-Up Paper Diorama',
    rig: 'sticker',
    aliases: ['vox', 'vox_documentary', 'popup_3d', 'paper_3d', 'diorama_3d'],
    palette: ['#F4F0E6', '#181614', '#EC6624', '#F7C424', '#1D4ED8'],
    default_sets: ['vox_diorama'],
    moods: ['editorial'],
    camera_moves: ['boom-parallax-sweep', 'boom-crane-swoop', 'boom-orbit-360', 'boom-slam-in', 'boom-rocket-pullback'],
    sfx_signature: ['whoosh', 'pop', 'swish', 'ding', 'sparkle'],
    beat_s: 1.25
  },
  doodle_3d: {
    label: '3D Hand-Drawn Sketchbook & Crayon',
    rig: 'stickman',
    aliases: ['doodle', 'hand_drawn', 'crayon_3d', 'sketchbook_3d'],
    palette: ['#F8F6EF', '#1F1C18', '#E5482F', '#F6BE1A', '#2B6CB0'],
    default_sets: ['sketchbook_3d'],
    moods: ['editorial'],
    camera_moves: ['boom-crane-swoop', 'boom-parallax-sweep', 'boom-slam-in', 'boom-pendulum', 'boom-rocket-pullback'],
    sfx_signature: ['pop', 'swish', 'ding', 'whoosh', 'sparkle'],
    beat_s: 1.15
  },
  noir_3d: {
    label: '3D Suspense Noir & Crime',
    rig: 'sculpted',
    aliases: ['noir', 'crime_3d', 'suspense_3d', 'thriller_3d'],
    palette: ['#0A0B0E', '#D7263D', '#F2A541', '#5B8FB9', '#ECE8DE'],
    default_sets: ['noir_loft', 'movie_set_3d', 'street', 'office'],
    moods: ['noir', 'night'],
    camera_moves: ['boom-dolly-vertigo', 'boom-low-hero', 'boom-dutch-impact', 'boom-whip-reveal', 'boom-rocket-pullback'],
    sfx_signature: ['night_hit', 'stamp', 'riser', 'impact', 'tick'],
    beat_s: 1.2
  },
  arcade_3d: {
    label: '3D Retro Voxel & Synthwave Arcade',
    rig: 'voxel',
    aliases: ['arcade', 'retro', 'retro_3d', '8bit_3d', 'voxel_3d'],
    palette: ['#10101C', '#FF2E63', '#FFD700', '#00E1FF', '#FFFFFF'],
    default_sets: ['arcade_arena'],
    moods: ['neon'],
    camera_moves: ['boom-parallax-sweep', 'boom-slam-in', 'boom-spiral-dive', 'boom-orbit-360', 'boom-snap-zoom'],
    sfx_signature: ['blip', 'boing', 'boop', 'pop', 'applause'],
    beat_s: 0.9
  },
  survival_3d: {
    label: '3D Survival & Extreme Challenge',
    rig: 'sculpted',
    aliases: ['survival', 'tactical', 'challenge_3d', 'action_3d'],
    palette: ['#1C1E26', '#FF4500', '#FFD60A', '#00B4D8', '#F4F4F6'],
    default_sets: ['survival_arena', 'street', 'city'],
    moods: ['sunset', 'night'],
    camera_moves: ['boom-dutch-impact', 'boom-slam-in', 'boom-spiral-dive', 'boom-whip-reveal', 'boom-dolly-vertigo'],
    sfx_signature: ['impact', 'alert', 'riser', 'night_hit', 'whoosh_long'],
    beat_s: 0.95
  },
  blocky_story: {
    label: '3D Roblox / Blocky Storytime',
    rig: 'blocky',
    aliases: ['blocky', 'storytime', 'roblox', '3d_story'],
    palette: ['#FFF7D6', '#FF3B30', '#FFE01B', '#2980B9', '#111111'],
    default_sets: ['city', 'plaza', 'street', 'classroom', 'living_room'],
    moods: ['day', 'sunset'],
    camera_moves: ['boom-crane-swoop', 'boom-slam-in', 'boom-snap-zoom', 'ref-drone-descend', 'boom-rocket-pullback'],
    sfx_signature: ['pop', 'boing', 'stretch', 'swipe', 'clap', 'whoosh'],
    beat_s: 1.0
  }
};

function resolveStyle(input) {
  const k = String(input || 'toon_short_3d').toLowerCase().trim();
  if (STYLES[k]) return k;
  for (const [id, st] of Object.entries(STYLES)) {
    if (st.aliases.includes(k)) return id;
  }
  return 'toon_short_3d';
}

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

function validateStoryObject(story) {
  const warnings = [];
  const errors = [];
  if (!story || typeof story !== 'object') {
    return { valid: false, errors: ['story.json is not a JSON object'], warnings: [] };
  }
  const shots = Array.isArray(story.shots) ? story.shots : [];
  if (!shots.length) errors.push('story.shots array is missing or empty');

  const castIds = new Set(Object.keys(story.cast || {}));
  let totalWords = 0;
  let stamps = 0;
  let boomShots = 0;
  shots.forEach((sh, i) => {
    const idx = i + 1;
    if (!sh.set) warnings.push(`shot ${idx}: missing "set"`);
    else if (!SETS.includes(sh.set)) warnings.push(`shot ${idx}: unknown set "${sh.set}"`);
    const mv = sh.camera?.move;
    const hasKeys = Array.isArray(sh.camera?.keys) && sh.camera.keys.length >= 2;
    if ((typeof mv === 'string' && mv.startsWith('boom-')) || hasKeys) boomShots += 1;

    const lines = Array.isArray(sh.lines) ? sh.lines : [];
    lines.forEach(l => {
      const txt = typeof l === 'string' ? l : (l && l.text) || '';
      const words = txt.replace(/\*/g, '').trim().split(/\s+/).filter(Boolean);
      totalWords += words.length;
      if (words.length > 9) warnings.push(`shot ${idx}: line has ${words.length} words — split into 3-6 word beats`);
    });

    if (sh.cast && typeof sh.cast === 'object') {
      for (const [cid, spec] of Object.entries(sh.cast)) {
        if (!castIds.has(cid) && (!spec || !spec.preset)) {
          warnings.push(`shot ${idx}: actor "${cid}" not declared in top-level "cast"`);
        }
        if (spec?.face && !EXPRESSIONS.includes(spec.face) && !['front', 'back', 'left', 'right', 'camera', 'away'].includes(spec.face)) {
          warnings.push(`shot ${idx}: actor "${cid}" uses unknown face "${spec.face}"`);
        }
      }
    }
    (Array.isArray(sh.fx) ? sh.fx : []).forEach(f => {
      if (f && f.stamp != null) stamps += 1;
    });
  });

  if (stamps > 2) warnings.push(`creative-variety budget: ${stamps} rubber stamps used (max 2 recommended)`);
  if (shots.length >= 3 && boomShots === 0) warnings.push('camera energy: 0 boom-* or camera.keys moves used — run `python3 studio.py critique --fix`');

  return {
    valid: errors.length === 0,
    errors,
    warnings,
    stats: {
      shots: shots.length,
      boom_shots: boomShots,
      total_words: totalWords,
      estimated_duration_s: +(totalWords / 2.8).toFixed(1),
      width: story.width || 720,
      height: story.height || 1280,
      fps: story.fps || 30,
      stamps
    }
  };
}

async function execute(tool, args = {}) {
  if (tool === 'trendy3d_status') {
    return {
      id: PLUGIN_ID,
      name: 'Trendy 3D Animation',
      version: PLUGIN_VERSION,
      status: 'ready',
      unified_engines: ENGINES,
      official_styles: Object.keys(STYLES),
      rigs: RIGS,
      sets_count: SETS.length,
      sets: SETS,
      presets_count: PRESETS.length,
      props_count: PROPS.length,
      world_fx: WORLD_FX,
      boom_camera_recipes: BOOM_CAMERA_RECIPES,
      anime_bg_presets: ANIME_PRESETS,
      cinema_features: [
        'WorldInkPass screen-space black outline shader',
        'Two-tone hand-painted cel shading',
        'Film-director camera.keys multi-beat glides',
        '7-frame alternating impact flip-kick',
        'Universal Cutaway 3D One-Take Engine (Blender 4.x + Android Web3D)',
        'Sample-Locked Per-Shot TTS & Monotonic DP Voice-to-Asset Sync (`studio.py sync --fix --lock-cues`)',
        'Word-level `cue:<phrase>` & `highlight` trigger resolution in WebGL & Android Software 3D',
        'Still-to-Film depthshot.js',
        'studio.py watch reference reverse-engineering',
        'Zero-NumPy Broadcast QC, SFX Sync-Check, WPM Pace Clamp & Multi-Aspect Publish Kit'
      ],
      mobile_support: {
        termux_android: true,
        eco_friendly_mode: true,
        peak_ram_eco_mb: 55,
        hw_mediacodec_probe: true,
        battery_thermal_pacing: true,
        auto_scratch_cleanup: true,
        clean_command: 'python3 studio.py clean --project <dir>',
        zero_dependency_mode: true,
        zero_numpy_required: true,
        zero_chrome_fallback: true,
        zero_api_key_offline_voice: true,
        anti_lmk_pipe_mode: true,
        software_3d_cinema_engine: true,
        doctor_command: 'python3 studio.py doctor',
        render_presets: ['eco (480p 24fps <55MB RAM cool-SoC Android default)', 'draft (540p phone software 3D)', 'turbo (540p fast)', 'fast (720p HD)', '1080p (full HD master)']
      }
    };
  }

  if (tool === 'trendy3d_list_styles') {
    if (args.style) {
      const id = resolveStyle(args.style);
      return {
        style: id, details: STYLES[id], rigs: RIGS, sets: SETS,
        presets: PRESETS, props: PROPS, world_fx: WORLD_FX, expressions: EXPRESSIONS,
        actions: ACTIONS, boom_cameras: BOOM_CAMERA_RECIPES, camera_recipes: CAMERA_RECIPES
      };
    }
    return { styles: STYLES, engines: ENGINES, rigs: RIGS, world_fx: WORLD_FX, boom_cameras: BOOM_CAMERA_RECIPES };
  }

  if (tool === 'trendy3d_plan_short') {
    const topic = String(args.topic || 'Untitled Trendy 3D Short').trim();
    const styleId = resolveStyle(args.style);
    const st = STYLES[styleId];
    const aspect = args.aspect || '9:16';
    const engine = args.engine || 'code_3d';
    const lines = Array.isArray(args.lines) && args.lines.length
      ? args.lines
      : [
          `In this *3D* world,`,
          `${topic.slice(0, 32)}...`,
          `Watch the *boom* reveal unfold.`,
          `Everything changes in *one* second.`
        ];

    const shots = lines.map((line, i) => ({
      shot: i + 1,
      set: st.default_sets[i % st.default_sets.length],
      rig: st.rig,
      ink: styleId === 'toon_short_3d',
      mood: st.moods[i % st.moods.length],
      camera_recipe: st.camera_moves[i % st.camera_moves.length],
      transition: i === 0 ? 'fade' : (i % 2 === 0 ? 'zoomthrough' : 'cut'),
      suggested_sfx: st.sfx_signature[i % st.sfx_signature.length],
      lines: [line]
    }));

    return {
      project: topic.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '') || 'trendy_3d_short',
      style: styleId,
      rig: st.rig,
      engine,
      aspect,
      dimensions: aspect === '16:9' ? [1920, 1080] : aspect === '1:1' ? [1080, 1080] : [1080, 1920],
      shot_count: shots.length,
      shots,
      next_step: `Run \`python3 studio.py autopilot --style ${styleId} --engine ${engine} --aspect ${aspect}\` (then \`python3 studio.py critique --fix --strict\`).`
    };
  }

  if (tool === 'trendy3d_validate_story') {
    const dir = String(args.project_dir || '').trim().replace(/\/+$/, '');
    if (!dir) throw new Error('project_dir is required');
    if (!chrome?.antigem?.readFile) {
      throw new Error('chrome.antigem.readFile is unavailable in this environment');
    }
    const raw = await chrome.antigem.readFile({ path: `${dir}/story.json` });
    const story = JSON.parse(raw);
    return { project_dir: dir, ...validateStoryObject(story) };
  }

  if (tool === 'trendy3d_route_engine') {
    const projectDir = String(args.project_dir || 'projects/my_trendy_3d_video').trim();
    const styleId = resolveStyle(args.style);
    const engine = args.engine || 'code_3d';
    const aspect = args.aspect || '9:16';
    return {
      project_dir: projectDir,
      style: styleId,
      engine,
      engine_description: ENGINES[engine] || ENGINES.code_3d,
      commands: {
        inspect_backends: 'python3 studio.py route backends',
        code_3d_autopilot: `python3 studio.py autopilot --project "${projectDir}" --style ${styleId} --engine code_3d --aspect ${aspect} --fast`,
        ai_image_export: `python3 studio.py route export "${projectDir}" --engine ai_image --style ${styleId} --aspect ${aspect}`,
        ai_video_flow_export: `python3 studio.py route export "${projectDir}" --engine ai_video_flow --style ${styleId} --aspect ${aspect}`,
        hybrid_glb_export: `python3 studio.py route export "${projectDir}" --engine hybrid_3d --style ${styleId}`,
        critique_and_fix: `python3 studio.py critique --project "${projectDir}" --fix --strict`
      }
    };
  }

  if (tool === 'trendy3d_render_command') {
    const projectDir = String(args.project_dir || 'projects/my_trendy_3d_short').trim();
    const preset = args.preset || (args.mobile ? 'eco' : '1080p');
    const previewOnly = Boolean(args.preview_only);
    const mobileFlags = args.mobile ? ' --workers 1 --renderer auto' : '';

    return {
      project_dir: projectDir,
      preset,
      commands: {
        voice_free_edge: `python3 studio.py voice --project "${projectDir}" --provider edge`,
        voice_cartesia: `CARTESIA_API_KEY=... python3 studio.py voice --project "${projectDir}" --provider cartesia`,
        align_existing_mp3: `python3 studio.py align --project "${projectDir}" --audio audio/vo.mp3`,
        voice_asset_sync: `python3 studio.py sync --project "${projectDir}" --fix --lock-cues --strict`,
        check_and_events: `python3 studio.py check --project "${projectDir}"`,
        preview_sheet: `python3 studio.py preview --project "${projectDir}" --every 1.0 --cols 5`,
        critique_qa: `python3 studio.py critique --project "${projectDir}" --fix --strict`,
        mix_audio: `python3 studio.py mix --project "${projectDir}"${args.mobile || preset === 'eco' ? ' --eco' : ''}`,
        render_eco: `python3 studio.py render --project "${projectDir}" --eco`,
        render_draft: `python3 studio.py render --project "${projectDir}" --draft --renderer software`,
        render_turbo: `python3 studio.py render --project "${projectDir}" --turbo${mobileFlags}`,
        render_fast: `python3 studio.py render --project "${projectDir}" --fast${mobileFlags}`,
        render_1080p: `python3 studio.py render --project "${projectDir}" --1080p`,
        clean_scratch: `python3 studio.py clean --project "${projectDir}"`
      },
      recommended: previewOnly
        ? `python3 studio.py preview --project "${projectDir}" --every 1.0 --cols 5`
        : `python3 studio.py render --project "${projectDir}" --${preset}${mobileFlags}`
    };
  }

  if (tool === 'trendy3d_watch_reference') {
    const src = String(args.source || '').trim();
    if (!src) throw new Error('source (local video path or URL) is required');
    const outDir = String(args.out_dir || 'ref_study').trim();
    const thr = args.threshold != null ? ` --threshold ${Number(args.threshold)}` : '';
    const cap = args.max_dur != null ? ` --max-dur ${Number(args.max_dur)}` : '';
    return {
      source: src,
      out_dir: outDir,
      command: `python3 studio.py watch "${src}" --out "${outDir}"${thr}${cap}`,
      outputs: {
        contact_sheet: `${outDir}/ref_sheet.jpg`,
        blueprint_json: `${outDir}/ref_blueprint.json`,
        frames_dir: `${outDir}/frames/`
      },
      workflow: [
        '1. Run `studio.py watch` to extract scene cuts, pacing metrics, LUFS loudness, and numbered `ref_sheet.jpg`.',
        '2. Visually inspect `ref_sheet.jpg` and read `references/cinema_director/cheat-sheets.md` to map camera grammar.',
        '3. Write a 100% original `story.json` matching the shot cadence with `camera.keys`, `WorldInkPass`, and `worldFx`.',
        '4. Run `studio.py preview` -> inspect `build/preview/sheet.jpg` -> `studio.py critique --fix --strict` -> final render.'
      ]
    };
  }

  if (tool === 'trendy3d_cutaway_command') {
    const bp = String(args.blueprint_path || 'core/cutaway/presets/ocean_submarine.json').trim();
    const out = String(args.out_dir || 'out_cutaway').trim();
    const eng = args.engine || 'auto';
    const mob = args.mobile ? ' --mobile' : '';
    return {
      blueprint_path: bp,
      out_dir: out,
      presets: ['core/cutaway/presets/underground_bunker.json', 'core/cutaway/presets/ocean_submarine.json'],
      commands: {
        doctor: 'python3 studio.py cutaway doctor',
        validate: `python3 studio.py cutaway validate "${bp}"`,
        preview_android_and_blender: `python3 studio.py cutaway preview "${bp}" --out "${out}" --engine ${eng}${mob}`,
        render_full: `python3 studio.py cutaway render "${bp}" --out "${out}" --engine ${eng}${mob} --qc --fix-loudness --publish-kit`,
        android_mobile_render: `CUTAWAY3D_MOBILE=1 python3 studio.py cutaway render "${bp}" --out "${out}" --engine web3d --mobile`
      }
    };
  }

  if (tool === 'trendy3d_qc_sync') {
    const vid = String(args.video_path || 'out/video.mp4').trim();
    const cmds = {
      voice_asset_sync: `python3 studio.py sync --project "${String(args.project_dir || '.').trim()}" --fix --lock-cues --strict`,
      qc_report: `python3 studio.py qc "${vid}"`,
      qc_fix_2pass_lufs: `python3 studio.py qc "${vid}" --fix`,
      contact_sheet: `python3 studio.py sheet "${vid}" -o "${vid.replace(/\.mp4$/i, '')}_sheet.png" --count 10 --cols 5`,
      copy_lint: 'python3 studio.py copy-lint film.json'
    };
    if (args.sfx_path && args.sfx_at_s != null) {
      cmds.sync_check = `python3 studio.py sync-check --video "${vid}" --sfx "${args.sfx_path}" --at ${Number(args.sfx_at_s)} --kind impact`;
    }
    if (args.audio_path) {
      cmds.pace_clamp = `python3 studio.py pace "${args.audio_path}" --text-file script.txt --clamp --max-wpm 155`;
    }
    return { video_path: vid, commands: cmds };
  }

  if (tool === 'trendy3d_repurpose') {
    const bp = String(args.blueprint_path || 'film.json').trim();
    const out = String(args.out_dir || 'out/publish').trim();
    const vid = args.video_path ? ` --video "${args.video_path}"` : '';
    const asp = String(args.aspects || '16:9,1:1');
    return {
      command: `python3 studio.py repurpose "${bp}"${vid} --out "${out}" --aspects "${asp}"`,
      outputs: ['<slug>.srt', '<slug>.vtt', 'DESCRIPTION.md', 'publish_kit.json', '<slug>_thumbs.png', '<slug>_16x9.mp4', '<slug>_1x1.mp4']
    };
  }

  throw new Error(`Unknown Trendy 3D Animation tool: ${tool}`);
}

chrome.runtime.onMessage.addListener(mcpListener(execute));
