// 2D Video Editing Studio — AntiGem worker (v4.4.0).
// Google Flow asset generation uses the built-in DeepX engine (deepx-core.js): login check,
// Agent Mode / Standard mode choice, Nano Banana 3 dual-path support, bidirectional Agent <-> Standard switching,
// ≤24-per-part Agent queue and automatic Agent fallback ($0 Free-Plan ready).
import { configureDeepX, deepxExecute, deepxGenerate, loginCheck, jobs, snapshot, sleep, mcpListener } from './deepx-core.js';

const PLUGIN_ID = "2d-video-editing-studio";
const PLUGIN_VERSION = "4.4.0";
configureDeepX({ pluginId: PLUGIN_ID, version: PLUGIN_VERSION });

// 6 Official V4.4 Trained Styles (synced 1:1 with styles/*.py & core/engine/styles.py)
const STYLES = {
  finance: {
    name: "High-Detail 2D Cartoon Finance & Mixed Cinema MG",
    visual_modes: ["auto", "cartoon_only", "explain_only"],
    compositing: "cinema_blend (VFX optical light-wrap + grounded floor shadows + blur_focus — zero dummy cutouts)",
    recipes: [
      "wealth_odometer", "compound_curve", "inflation_bars", "cashflow_breakdown",
      "psychology_discipline", "risk_compounding_scale", "kpi_dashboard", "unit_multiplier",
      "time_cost_clock", "decade_timeline", "coin_transfer", "compare_paths",
      "trap_rejected", "wealth_verdict", "historical_ledger", "compare_assets",
      "story_commute_grind", "story_desk_pressure", "story_rack_focus_stakes", "story_confrontation"
    ],
    palette: ["#0B0F17", "#0F172A", "#F7F3EB", "#F5B700", "#22C55E", "#3B82F6", "#EF4444"],
    fonts: {
      display: "Anton-Regular / Khand-Bold",
      headline: "Montserrat-ExtraBold / Khand-Bold",
      body: "Manrope-Bold / NotoSansDevanagari-Bold",
      caption: "Montserrat-Bold / NotoSansDevanagari-Bold"
    }
  },
  vox: {
    name: "Vox 3D Cinema Diorama",
    modes: ["white", "dark", "mix"],
    compositing: "cinema_blend (VFX optical light-wrap + grounded contact shadows — zero white cutout sticker halos)",
    recipes: [
      "diorama_journey_white", "diorama_journey_dark", "diorama_mix_reveal", "monument_parallax",
      "date_milestone_minimal", "color_wipe_archive", "hook_strip_hero", "archive_board",
      "map_assembly", "diorama_pan", "polaroid_stack", "manifesto_finale",
      "bar_chart", "spline_data", "light_cone", "arch_orb",
      "seesaw_compare", "highlight_sweep", "blueprint_breakdown", "framed_portrait"
    ],
    palette: ["#F4ECD8", "#0E1117", "#EAE2D3", "#181614", "#D9483B", "#E8B84B", "#2E6F7E"],
    fonts: {
      headline: "PlayfairDisplay-Bold / NotoSerifDevanagari-VF",
      body: "Manrope-SemiBold / NotoSansDevanagari-Bold",
      caption: "Montserrat-Bold / NotoSansDevanagari-Bold",
      mono: "SpaceMono-Bold / Khand-Bold"
    }
  },
  stickman: {
    name: "Stickman Hybrid Documentary (V4.5 Universal Multi-Character)",
    character_archetypes: [
      "street_cap_creator", "hoodie_genz", "raincoat_storyteller", "hustle_suit_tie",
      "ancient_era_scholar", "professor_scientist", "anime_shinobi_hero", "gym_fitness_hustler",
      "indie_deadpan_storytime", "shadow_silhouette_noir", "cozy_beret_narrator",
      "warm_editorial_round", "teen_casual_shorts", "minimal_sketch_classic"
    ],
    character_rule: "NEVER reuse one hardcoded stickman — supports custom user prompts (--character) + 14 studio archetypes x 12 palettes (10,000+ looks) + automatic CHAR_01..CHAR_04 casts via studio.py character",
    recipes: [
      "scene_living", "scene_sticker", "scene_duo_stickers", "scene_punch_react",
      "scene_tag", "reaction_swap", "beat_card", "beat_card_sticker",
      "collage_hero", "collage_pair", "collage_trio", "collage_timeline",
      "counter_card", "sticker_counter_card", "no_sign_collage", "bar_chart_scene"
    ],
    palette: ["#FCF9EE", "#1C202C", "#E6783C", "#E8B84B", "#4B96C8", "#D8483C"],
    fonts: {
      topic_adaptive_packs: 10,
      headline: "Topic-Adaptive (InterDisplay / Oswald / Anton / Outfit / PatrickHand / Playfair / YatraOne)",
      devanagari: "Crisp Upright HarfBuzz (Baloo2 / NotoSansDevanagari / NotoSerifDevanagari / Khand / YatraOne)",
      caption: "off (zero burnt-in subtitles on stickman)"
    }
  },
  noir: {
    name: "Cinematic & Documentary / Crime",
    recipes: [
      "cold_open", "evidence_board", "crime_dossier", "crime_blueprint",
      "prime_suspect", "witness_quote", "cinematic_scene", "cctv_grid",
      "two_suspects", "case_number", "verdict", "era_opener",
      "dossier_glass", "camcorder_tape", "breaking_intel", "twist_reveal"
    ],
    palette: ["#0A0B0E", "#ECE8DE", "#E63946", "#F2A541", "#78AAD2", "#D62839"],
    fonts: {
      display: "Anton-Regular / Khand-Bold",
      headline: "Montserrat-ExtraBold / Khand-Bold",
      body: "Manrope-Bold / NotoSansDevanagari-Bold",
      caption: "Manrope-Bold / NotoSansDevanagari-Bold",
      mono: "SpaceMono-Bold / Khand-Bold"
    }
  },
  doodle: {
    name: "Hand-Drawn Doodle V5.1 Broadcast Cinema",
    recipes: [
      "hook_metaphor", "cause_effect", "margin_point", "notebook_person",
      "time_sketch", "pie_breakdown", "count_row", "big_number",
      "two_ways", "aha_outro", "steps_timeline"
    ],
    palette: ["#F8F6EF", "#1F1C18", "#C8321B", "#F6BE1A", "#224DC2"],
    fonts: {
      headline: "InterDisplay-ExtraBold / NotoSansDevanagari-Bold",
      body: "Inter-SemiBold / Baloo2-Bold",
      caption: "Montserrat-Bold / NotoSansDevanagari-Bold",
      mono: "SpaceMono-Bold / Khand-Bold"
    }
  },
  arcade: {
    name: "Hybrid Retro (16-Bit Arcade + VHS/CRT)",
    recipes: [
      "title_screen", "stage_card", "boss_reveal", "rpg_dialogue",
      "loot_compare", "score_counter", "level_map", "power_up",
      "game_over", "vhs_cold_open", "boss_hp_drain", "synthwave_stat",
      "vhs_rewind_flashback", "arcade_vs_screen"
    ],
    palette: ["#10101C", "#F5F5FA", "#FFD700", "#00E1FF", "#FF4D73"],
    fonts: {
      headline: "Aquawax-Black / Khand-Bold",
      body: "SpaceMono-Bold / Khand-Bold",
      caption: "SpaceMono-Bold / Khand-Bold",
      mono: "SpaceMono-Bold / Khand-Bold"
    }
  }
};

const STYLE_ALIASES = {
  documentary: "vox",
  vox_documentary: "vox",
  vox_3d: "vox",
  box: "vox",
  box_paper: "vox",
  box_style: "vox",
  paper: "vox",
  collage: "vox",
  diorama: "vox",
  finance_editorial: "finance",
  finance_doc: "finance",
  finance_documentary: "finance",
  money: "finance",
  wealth: "finance",
  investing: "finance",
  fintech: "finance",
  economics: "finance",
  pov_finance: "finance",
  stickman_hybrid: "stickman",
  explainer: "stickman",
  stick_figure: "stickman",
  crime: "noir",
  suspense: "noir",
  truecrime: "noir",
  suspense_crime: "noir",
  thriller: "noir",
  cinematic_doc: "noir",
  investigative: "noir",
  hand_drawn: "doodle",
  hand_drawn_doodle: "doodle",
  crayon: "doodle",
  sketchbook: "doodle",
  whiteboard: "doodle",
  "8bit": "arcade",
  "16bit": "arcade",
  retro: "arcade",
  pixel: "arcade",
  retro_arcade: "arcade",
  retro_hybrid: "arcade",
  vhs: "arcade"
};

const resolveStyle = name => {
  const k = String(name || "vox").trim().toLowerCase();
  return STYLES[k] ? k : (STYLE_ALIASES[k] || "vox");
};


// ============================================================================
// studio_generate_assets: ELEMENTS.tsv -> Google Flow (DeepX engine) -> elements/raw/<name>.<ext>
// ============================================================================
const IMG_EXT = ['png', 'jpg', 'jpeg', 'webp'];
const trimSlash = p => String(p || '').trim().replace(/\/+$/, '');

function parseTsv(text) {
  const lines = String(text || '').replace(/\r/g, '').split('\n').filter(l => l.trim());
  if (!lines.length) return [];
  const head = lines[0].split('\t').map(h => h.trim());
  return lines.slice(1).map(l => { const cells = l.split('\t'); const o = {}; head.forEach((h, i) => { o[h] = (cells[i] ?? '').trim(); }); return o; });
}

async function existsFile(path) {
  try {
    const st = await chrome.antigem.stat({ path });
    return !!(st && st.isFile !== false);
  } catch { return false; }
}

async function bigFile(path) {
  try {
    const st = await chrome.antigem.stat({ path });
    return st && st.isFile !== false && Number(st.size) > 1024 ? (st.path || path) : null;
  } catch { return null; }
}

async function rawPath(dir, name) {
  for (const e of IMG_EXT) {
    const p = await bigFile(`${dir}/elements/raw/${name}.${e}`);
    if (p) return p;
  }
  return null;
}

async function donePath(dir, name) {
  const raw = await rawPath(dir, name);
  if (raw) return raw;
  return await bigFile(`${dir}/elements/cut/${name}.png`);
}

async function deleteOrZero(path) {
  if (!(await existsFile(path))) return;
  try {
    if (typeof chrome.antigem?.deleteFile === 'function') { await chrome.antigem.deleteFile({ path }); return; }
    if (typeof chrome.antigem?.removeFile === 'function') { await chrome.antigem.removeFile({ path }); return; }
    if (typeof chrome.antigem?.unlink === 'function') { await chrome.antigem.unlink({ path }); return; }
    // AntiGem fallback when no delete API exists: truncate to 0 bytes (bigFile checks size > 1024)
    await chrome.antigem.writeFile({ path, data: '' });
  } catch (e) {
    console.warn(`[2d-studio] could not clear stale file ${path}:`, e?.message || e);
  }
}

async function removeRaw(dir, name) {
  // Cleanly delete or zero-guard BOTH elements/raw/<name>.* AND stale elements/cut/<name>.png
  for (const e of IMG_EXT) await deleteOrZero(`${dir}/elements/raw/${name}.${e}`);
  await deleteOrZero(`${dir}/elements/cut/${name}.png`);
}

async function copyRawTwin(dir, leaderName, twinName) {
  const src = await rawPath(dir, leaderName);
  if (!src) throw new Error(`raw leader file missing or <=1024 bytes for ${leaderName}`);
  const rawExt = (src.split('.').pop() || 'jpg').toLowerCase();
  const ext = IMG_EXT.includes(rawExt) ? rawExt : 'jpg';
  const dst = `${dir}/elements/raw/${twinName}.${ext}`;
  for (const other of IMG_EXT) {
    if (other !== ext) await deleteOrZero(`${dir}/elements/raw/${twinName}.${other}`);
  }
  await deleteOrZero(`${dir}/elements/cut/${twinName}.png`);
  await chrome.antigem.copyFile({ from: src, to: dst });
  if (!(await bigFile(dst))) throw new Error(`copied twin file is empty or <=1024 bytes: ${dst}`);
  return dst;
}

function studioAskMode(pendingCount, groups) {
  return {
    action_required: 'ASK_GENERATION_MODE', generated: false, pending_assets: pendingCount,
    question: `Generate the ${pendingCount} visual asset(s) with Google Flow Agent Mode, or Standard mode (without Agent)?`,
    options: [
      { value: 'agent', label: 'With Agent Mode', description: `All prompts pasted into Google Flow Agent in parts of ≤24 back-to-back (${Math.ceil(pendingCount / 24)} part(s)); auto-approved; fastest for big asset lists.` },
      { value: 'standard', label: 'Without Agent Mode', description: 'Exact per-asset generation (model, ratio, references, one file per asset); auto-switches to Agent Mode if Google shows an unusual-activity / extension error.' }
    ],
    groups,
    agent_instruction: 'This is the LAST question of the production. Ask it with your multiple-choice question tool, then call studio_generate_assets again with the same project_dir plus generation_mode. Everything after this runs on autopilot.'
  };
}

async function studioGenerateAssets(args) {
  const dir = trimSlash(args.project_dir);
  if (!dir) throw new Error('project_dir is required (the video project folder containing ELEMENTS.tsv).');
  const tsvPath = `${dir}/${args.elements || 'ELEMENTS.tsv'}`;
  let text;
  try { text = await chrome.antigem.readFile({ path: tsvPath }); }
  catch { throw new Error(`Missing ${tsvPath}. Run \`python3 studio.py prompts\` in the project first.`); }
  let rows = parseTsv(text).filter(r => r.kind !== 'video').map(r => ({
    name: String(r.name || r.id || '').trim(), prompt: String(r.prompt || '').trim(), kind: r.kind || '',
    aspect: r.aspect_ratio || (r.kind === 'bg' ? '16:9' : '1:1'), ref: String(r.ref || '').trim()
  })).filter(r => r.name && r.prompt);
  const regen = new Set(args.regen || []);
  if (args.only?.length) rows = rows.filter(r => args.only.includes(r.name));
  for (const n of regen) await removeRaw(dir, n);

  const pending = [], twins = [], doneAlready = [];
  const leaderByKey = new Map();
  for (const r of rows) {
    const key = `${r.aspect}|${r.prompt}`;
    if (!regen.has(r.name) && await donePath(dir, r.name)) {
      doneAlready.push(r.name);
      // Record already-existing asset with a valid raw file as leader so identical-prompt twins reuse it
      if (!leaderByKey.has(key) && await rawPath(dir, r.name)) {
        leaderByKey.set(key, r.name);
      }
      continue;
    }
    if (leaderByKey.has(key)) { twins.push({ name: r.name, of: leaderByKey.get(key) }); continue; }
    leaderByKey.set(key, r.name); pending.push(r);
  }
  if (!pending.length && !twins.length) {
    return { all_done: true, generated: false, total: rows.length, message: `All ${rows.length} assets already exist in elements/ — zero Google Flow calls. Continue with \`python3 studio.py key\`.` };
  }
  if (!pending.length && twins.length) {
    const saved = [], missing = [], errors = [];
    for (const t of twins) {
      try { await copyRawTwin(dir, t.of, t.name); saved.push(t.name); }
      catch (e) {
        const msg = `twin copy failed for ${t.name} (leader ${t.of}): ${e?.message || e}`;
        console.error(`[2d-studio] ${msg}`);
        errors.push(msg); missing.push(t.name);
      }
    }
    return {
      all_done: missing.length === 0, generated: false, total: rows.length,
      already_done: doneAlready.length, saved, missing, ...(errors.length ? { errors } : {}),
      message: `Copied ${saved.length}/${twins.length} identical-prompt twin(s) from elements/raw/ — zero Google Flow calls. Continue with \`python3 studio.py key\`.`
    };
  }

  const login = await loginCheck();
  if (!login.logged_in) return login;

  const mode = ['agent', 'standard'].includes(String(args.generation_mode || '').toLowerCase()) ? String(args.generation_mode).toLowerCase()
    : /^(with[_ -]?agent|agent[_ -]?mode)$/i.test(args.generation_mode || '') ? 'agent' : /^(without[_ -]?agent|no[_ -]?agent)$/i.test(args.generation_mode || '') ? 'standard' : null;
  const byAspect = {}; pending.forEach(r => { byAspect[r.aspect] = (byAspect[r.aspect] || 0) + 1; });
  if (!mode) return studioAskMode(pending.length, byAspect);

  const extraRefs = Array.isArray(args.references) ? args.references.filter(x => typeof x === 'string' && x.trim()) : [];
  const job = {
    job_id: crypto.randomUUID().slice(0, 8), type: 'workflow', kind: 'studio_assets', mode, status: 'running',
    stage: `generating ${pending.length} asset(s) in ${mode === 'agent' ? 'Agent Mode' : 'Standard mode'}`,
    project_dir: dir, total: pending.length + twins.length, already_done: doneAlready.length,
    saved: [], missing: [], errors: [], child_job_ids: [],
    request: args, abort: new AbortController()
  };
  jobs.set(job.job_id, job);
  job.completion = (async () => {
    const save = async (row, file) => {
      if (!file?.path) throw new Error('missing generated file path');
      const rawExt = (file.path.split('.').pop() || 'jpg').toLowerCase();
      const ext = IMG_EXT.includes(rawExt) ? rawExt : 'jpg';
      const dst = `${dir}/elements/raw/${row.name}.${ext}`;
      for (const other of IMG_EXT) {
        if (other !== ext) await deleteOrZero(`${dir}/elements/raw/${row.name}.${other}`);
      }
      await deleteOrZero(`${dir}/elements/cut/${row.name}.png`);
      await chrome.antigem.copyFile({ from: file.path, to: dst });
      if (!(await bigFile(dst))) throw new Error(`saved file is empty or <=1024 bytes (${dst})`);
      job.saved.push(row.name);
      return dst;
    };
    // Phase 1: assets whose reference(s) are ready (or none); phase 2: assets that reference any phase-1 asset
    // Supports comma/pipe/semicolon-separated multi-refs (e.g. "STYLE_REF,CHAR_01,LOC_01")
    const splitRefs = (s) => String(s || '').split(/[,|;]+/).map(x => x.trim()).filter(Boolean);
    const pendingNames = new Set(pending.map(p => p.name));
    const phase1 = [], phase2 = [];
    for (const r of pending) {
      const rList = splitRefs(r.ref);
      const waitsOnPending = rList.some(rn => pendingNames.has(rn));
      (waitsOnPending ? phase2 : phase1).push(r);
    }
    for (const phase of [phase1, phase2]) {
      if (!phase.length) continue;
      const groups = new Map();
      for (const r of phase) {
        const refPaths = [];
        for (const rn of splitRefs(r.ref)) {
          const rp = await rawPath(dir, rn) || await donePath(dir, rn);
          if (rp && !refPaths.includes(rp)) refPaths.push(rp);
        }
        const key = `${r.aspect}|${refPaths.join('|')}`;
        if (!groups.has(key)) groups.set(key, { aspect: r.aspect, refPaths, rows: [] });
        groups.get(key).rows.push(r);
      }
      for (const g of groups.values()) {
        job.abort.signal.throwIfAborted();
        job.stage = `${mode === 'agent' ? 'Agent Mode' : 'Standard mode'}: ${g.rows.length} asset(s) at ${g.aspect}`;
        const refs = [...new Set([...(g.refPaths || []), ...extraRefs])];
        const res = await deepxGenerate({
          prompts: g.rows.map(r => r.prompt), generation_mode: mode, media_type: 'image', aspect_ratio: g.aspect,
          image_model: args.model || 'Nano Banana 3',
          ...(args.thinking_level ? { thinking_level: args.thinking_level } : {}),
          ...(args.image_resolution ? { image_resolution: args.image_resolution } : {}),
          references: refs, download: true,
          expand_bulk: false, skip_login_check: true, wait_seconds: 0, style_lock: args.style_lock
        });
        const child = jobs.get(res.job_id);
        if (!child) throw new Error(res.error || 'Generation could not start');
        job.child_job_ids.push(child.job_id);
        const onAbort = () => {
          child.abort.abort();
          if (child.fallback_job_id) {
            const fb = jobs.get(child.fallback_job_id);
            if (fb && !['done', 'failed', 'cancelled'].includes(fb.status)) {
              fb.abort.abort();
              fb.status = 'cancelled';
              fb.stage = 'cancelled';
            }
          }
        };
        job.abort.signal.addEventListener('abort', onAbort, { once: true });
        if (job.abort.signal.aborted) onAbort();
        await child.completion;
        job.abort.signal.removeEventListener('abort', onAbort);
        if (child.fallback_job_id && !job.child_job_ids.includes(child.fallback_job_id)) {
          job.child_job_ids.push(child.fallback_job_id);
        }
        const perItem = child.mode === 'agent' ? (child.items || []) : (child.scenes || []);
        for (let i = 0; i < g.rows.length; i++) {
          const ok = await save(g.rows[i], perItem[i]?.files?.[0]).catch(e => {
            const msg = `save failed for ${g.rows[i].name}: ${e?.message || e}`;
            console.error(`[2d-studio] ${msg}`);
            job.errors.push(msg);
            return false;
          });
          if (!ok) job.missing.push(g.rows[i].name);
        }
        if (child.fallback_job_id) job.switched_to_agent = true;
      }
    }
    for (const t of twins) {
      try {
        await copyRawTwin(dir, t.of, t.name);
        job.saved.push(t.name);
      } catch (e) {
        const msg = `twin copy failed for ${t.name} (leader ${t.of}): ${e?.message || e}`;
        console.error(`[2d-studio] ${msg}`);
        job.errors.push(msg);
        job.missing.push(t.name);
      }
    }
    job.status = job.abort.signal.aborted ? 'cancelled' : (job.missing.length && !job.saved.length ? 'failed' : 'done');
    job.stage = `saved ${job.saved.length}/${job.total} asset(s) to elements/raw/${job.switched_to_agent ? ' (standard mode was blocked → switched to Agent Mode automatically)' : ''}${job.missing.length ? `; ${job.missing.length} not matched — run studio_generate_assets again (only missing ones are generated)` : ''}`;
    job.next_step = job.missing.length ? 'Call studio_generate_assets again with the same project_dir and generation_mode to fill the missing assets, then run `python3 studio.py key`.' : 'Run `python3 studio.py key` and continue the autopilot (direct → check → mix → render).';
  })().catch(e => {
    console.error(`[2d-studio] studio_assets job ${job.job_id} error:`, e?.message || e);
    job.status = job.abort.signal.aborted ? 'cancelled' : 'failed';
    job.stage = job.status;
    job.error = e.message;
  });
  await Promise.race([job.completion, sleep(Math.max(0, Math.min(40, args.wait_seconds ?? 20)) * 1000)]);
  return { ...snapshot(job), poll: `deepx_job_status {"job_id":"${job.job_id}","wait_seconds":30}` };
}

async function execute(tool, args = {}) {
  if (tool === 'studio_status') {
    const login = await loginCheck({ force: true }).catch(e => ({ logged_in: false, error: e.message }));
    return {
      id: PLUGIN_ID, name: '2D Video Editing Studio', version: PLUGIN_VERSION, status: 'ready',
      flow_connected: !!login.logged_in, flow_account: login.account || null,
      ...(login.logged_in ? {} : { action_required: 'LOGIN_REQUIRED', message: login.message }),
      supported_styles: Object.keys(STYLES),
      character_archetypes: STYLES.stickman.character_archetypes,
      character_designer: "python3 studio.py character --list | --project <dir> [--prompt '<user character>'] [--archetype <key>] [--count 1-5]",
      style_aliases: { documentary: "vox", box: "vox", box_paper: "vox", money: "finance", wealth: "finance", investing: "finance" },
      free_plan_stack: "100% $0 Free-Plan Ready: Edge Neural TTS + DeepX Google Flow (Nano Banana 3 -> Pro -> 2.1 -> Anti-Gravity Loop cascade) + Smart Hybrid Parallel Workers + Seamless VFX cinema_blend + Fast -14 LUFS Render",
      asset_engine: 'DeepX Google Flow engine (built in, Nano Banana 3 default): Agent Mode or Standard mode, auto Agent fallback on unusual-activity blocks'
    };
  }
  if (tool === 'studio_generate_assets') return studioGenerateAssets(args);
  if (tool === "studio_list_styles") {
    if (args.style) {
      const resolved = resolveStyle(args.style);
      return {
        style: resolved,
        ...(String(args.style).toLowerCase() !== resolved ? { requested: args.style, alias_of: resolved } : {}),
        details: STYLES[resolved]
      };
    }
    return { styles: STYLES, aliases: { documentary: "vox" } };
  }

  if (tool === "studio_plan_project") {
    const topic = args.topic || "Untitled Video";
    const style = resolveStyle(args.style || "vox");
    const aspect = args.aspect || "9:16";
    const lines = args.lines || ["Hook: The untold secret.", "Development: How the system works.", "Climax: The truth revealed."];
    const styleInfo = STYLES[style] || STYLES.vox;

    const beats = lines.map((text, idx) => ({
      index: idx + 1,
      line: text,
      suggested_recipe: styleInfo.recipes[idx % styleInfo.recipes.length] || "hero",
      layout: idx % 2 === 0 ? "hero" : "duo"
    }));

    return {
      project: topic.toLowerCase().replace(/[^a-z0-9]+/g, "_"),
      style,
      aspect,
      line_count: lines.length,
      visual_beats: beats,
      next_step: "Run python3 studio.py voice followed by python3 studio.py direct (or plan) on device."
    };
  }

  if (tool === "studio_render_command") {
    const projectDir = args.project_dir || "projects/my_video";
    const isPreview = Boolean(args.preview_only);

    return {
      project_dir: projectDir,
      character_command: `python3 studio.py character --project "${projectDir}"`,
      sync_command: `python3 studio.py sync --project "${projectDir}"`,
      direct_command: `python3 studio.py direct --project "${projectDir}"`,
      qc_command: `python3 studio.py qc --project "${projectDir}"`,
      pacing_command: `python3 studio.py pacing --project "${projectDir}"`,
      split_command: `python3 studio.py split --project "${projectDir}"`,
      join_command: `python3 studio.py join --project "${projectDir}"`,
      fast_command: `python3 studio.py render --fast --project "${projectDir}"`,
      turbo_command: `python3 studio.py render --turbo --project "${projectDir}"`,
      full_hd_command: `python3 studio.py render --1080p --project "${projectDir}"`,
      preview_command: `python3 studio.py preview --project "${projectDir}"`,
      master_command: `python3 studio.py render --fast --project "${projectDir}"`,
      recommended: isPreview
        ? `python3 studio.py preview --project "${projectDir}"`
        : `python3 studio.py render --fast --project "${projectDir}"`,
      hints: {
        character: `python3 studio.py character --project "${projectDir}"`,
        sync: `python3 studio.py sync --project "${projectDir}"`,
        direct: `python3 studio.py direct --project "${projectDir}"`,
        qc: `python3 studio.py qc --project "${projectDir}"`,
        pacing: `python3 studio.py pacing --project "${projectDir}"`,
        split: `python3 studio.py split --project "${projectDir}"`,
        join: `python3 studio.py join --project "${projectDir}"`
      }
    };
  }


  return deepxExecute(tool, args);
}

chrome.runtime.onMessage.addListener(mcpListener(execute));
