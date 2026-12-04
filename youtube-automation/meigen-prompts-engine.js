/**
 * MeiGen Local Prompt Library & 5.18M+ Blueprint Combinatorial Engine (v1.3.0)
 *
 * Loaded via importScripts("meigen-prompts-engine.js") inside worker.js.
 * - Trending Library: lazy-loads 1,309 curated prompts from data/meigen-trending-prompts.json.
 * - Combinatorial Blueprint Engine: deterministic bijective permutation across 5,184,000
 *   MeiGen-style professional design specifications from data/meigen-blueprint-taxonomy.json.
 */
(function (global) {
  "use strict";

  let trendingCache = null;
  let taxonomyCache = null;

  async function loadPackagedJson(relPath) {
    if (typeof chrome !== "undefined" && chrome.runtime && typeof chrome.runtime.getURL === "function") {
      const url = chrome.runtime.getURL(relPath);
      const res = await fetch(url);
      if (res.ok) return await res.json();
    }
    throw new Error(`Unable to load packaged asset: ${relPath}`);
  }

  async function getTrendingPrompts() {
    if (!trendingCache) {
      const data = await loadPackagedJson("data/meigen-trending-prompts.json");
      trendingCache = Array.isArray(data) ? data : [];
    }
    return trendingCache;
  }

  async function getTaxonomy() {
    if (!taxonomyCache) {
      taxonomyCache = await loadPackagedJson("data/meigen-blueprint-taxonomy.json");
    }
    return taxonomyCache;
  }

  function gcd(a, b) {
    let x = Math.abs(a);
    let y = Math.abs(b);
    while (y !== 0) {
      const t = x % y;
      x = y;
      y = t;
    }
    return x;
  }

  function bijectiveStride(spaceSize, seed) {
    if (spaceSize <= 1) return 1;
    let step = (Math.floor(spaceSize * 0.6180339887) ^ (Math.abs(seed | 0) + 1)) % spaceSize;
    if (step < 1) step = 1;
    while (gcd(step, spaceSize) !== 1) {
      step = (step + 1) % spaceSize || 1;
    }
    return step;
  }

  function aspectSafeZone(aspectRatio) {
    const ar = String(aspectRatio || "16:9").trim();
    if (ar === "9:16") {
      return "Keep center 60% vertical band crystal-clear; leave top 14% and bottom-right edge uncluttered for vertical feed overlays.";
    }
    if (ar === "16:9") {
      return "Keep bottom-right corner dark, clean, and free of text or bright detail so YouTube duration timestamp badges never overlap.";
    }
    return "Maintain generous 10% edge safe margins with balanced focal hierarchy and zero visual clutter.";
  }

  async function searchTrendingPrompts(args = {}) {
    const items = await getTrendingPrompts();
    const query = String(args.query || "").trim().toLowerCase();
    const tokens = query ? query.split(/\s+/).filter(Boolean) : [];
    const cat = String(args.category || "").trim().toLowerCase();
    const model = String(args.model || "").trim().toLowerCase();
    const minLikes = Number(args.min_likes) || 0;
    const offset = Math.max(0, Number(args.offset) || 0);
    const limit = Math.max(1, Math.min(100, Number(args.limit) || 20));

    let matchedMode = "all_tokens";
    let filtered = items.filter((item) => {
      if (minLikes > 0 && (item.likes || 0) < minLikes) return false;
      if (model && !String(item.model || "").toLowerCase().includes(model)) return false;
      if (cat && cat !== "all") {
        const cats = (item.categories || []).map((c) => String(c).toLowerCase());
        if (!cats.some((c) => c.includes(cat))) return false;
      }
      if (tokens.length) {
        const hay = `${item.prompt} ${(item.categories || []).join(" ")} ${item.model}`.toLowerCase();
        if (!tokens.every((t) => hay.includes(t))) return false;
      }
      return true;
    });

    if (!filtered.length && tokens.length > 1) {
      matchedMode = "partial_tokens";
      filtered = items
        .map((item) => {
          if (minLikes > 0 && (item.likes || 0) < minLikes) return null;
          if (model && !String(item.model || "").toLowerCase().includes(model)) return null;
          if (cat && cat !== "all") {
            const cats = (item.categories || []).map((c) => String(c).toLowerCase());
            if (!cats.some((c) => c.includes(cat))) return null;
          }
          const hay = `${item.prompt} ${(item.categories || []).join(" ")} ${item.model}`.toLowerCase();
          const hits = tokens.reduce((acc, t) => acc + (hay.includes(t) ? 1 : 0), 0);
          return hits > 0 ? { item, hits } : null;
        })
        .filter(Boolean)
        .sort((a, b) => (b.hits - a.hits) || ((b.item.likes || 0) - (a.item.likes || 0)))
        .map((x) => x.item);
    } else if (String(args.sort || "likes").toLowerCase() === "views") {
      filtered.sort((a, b) => (b.views || 0) - (a.views || 0));
    } else if (String(args.sort || "likes").toLowerCase() !== "rank") {
      filtered.sort((a, b) => (b.likes || 0) - (a.likes || 0));
    }

    const slice = filtered.slice(offset, offset + limit);
    return {
      success: true,
      dataset: "MeiGen Trending Prompts (open-source dataset — PROMPTING ONLY)",
      usage_rule: "PROMPT ENGINEERING ONLY: Use these prompts strictly as text prompts with DeepX Google Flow (deepx_yt_generate_thumbnail / deepx_generate). NEVER call external MeiGen extension generation tools.",
      match_mode: matchedMode,
      total_dataset: items.length,
      matched: filtered.length,
      offset,
      limit,
      has_more: offset + slice.length < filtered.length,
      next_offset: offset + slice.length < filtered.length ? offset + slice.length : null,
      items: slice
    };
  }

  async function generateDesignBatch(args = {}) {
    const tax = await getTaxonomy();
    const catFilter = String(args.category || "all").trim().toLowerCase();
    const rawArchFilter = String(args.archetype || "").trim();
    const archFilter = rawArchFilter === "dark_neon_saas_dashboard" ? "dark_pro_ui_showcase" : rawArchFilter;
    const styleFilter = String(args.style_mode || "").trim();
    const aspectRatio = String(args.aspect_ratio || "16:9").trim();
    const customTopic = String(args.topic || "").trim();
    const customHook = String(args.title_hook || "").trim();
    const seed = (args.seed !== undefined && args.seed !== null && args.seed !== "" && Number.isFinite(Number(args.seed)))
      ? Number(args.seed)
      : 7919;
    const offset = Math.max(0, Number(args.offset) || 0);
    const count = Math.max(1, Math.min(200, Number(args.count || args.limit) || 25));

    const archetypes = tax.archetypes.filter((a) => {
      if (archFilter && a.id !== archFilter) return false;
      if (catFilter && catFilter !== "all" && a.category.toLowerCase() !== catFilter) return false;
      return true;
    });
    const activeArchetypes = archetypes.length ? archetypes : tax.archetypes;
    const activeStyles = styleFilter
      ? tax.style_modes.filter((s) => s.id === styleFilter)
      : tax.style_modes;
    const styles = activeStyles.length ? activeStyles : tax.style_modes;

    const axes = [
      activeArchetypes,
      styles,
      tax.camera_optics,
      tax.lighting_rigs,
      tax.color_palettes,
      tax.material_physics,
      tax.subject_themes
    ];
    const spaceSize = axes.reduce((acc, arr) => acc * arr.length, 1);
    const step = bijectiveStride(spaceSize, seed);
    const startOffset = offset % spaceSize;
    const actualCount = Math.min(count, spaceSize - startOffset);
    const safeZone = aspectSafeZone(aspectRatio);

    const prompts = [];
    for (let i = 0; i < actualCount; i++) {
      const seq = startOffset + i;
      let code = (seq * step + (Math.abs(seed) % spaceSize)) % spaceSize;
      const picks = new Array(axes.length);
      for (let ax = axes.length - 1; ax >= 0; ax--) {
        const len = axes[ax].length;
        picks[ax] = axes[ax][code % len];
        code = Math.floor(code / len);
      }

      const [arch, style, optic, lighting, palette, material, theme] = picks;
      const topicText = customTopic || theme.topic;
      const hookText = (customHook || theme.hook).toUpperCase();
      const id = `mg_bp_${String(seq + 1).padStart(6, "0")}`;
      const cleanPalette = String(palette || "").replace(/#[0-9A-Fa-f]{3,8}\b/g, "").replace(/\s*,\s*/g, ", ").replace(/^,\s*|,\s*$/g, "").replace(/\s{2,}/g, " ").trim();

      const cleanArtwork = Boolean(args.no_text || args.text_mode === "clean_artwork");
      const textClause = cleanArtwork
        ? "Clean artwork ONLY — strictly no text, no letters, no numbers, no watermarks, no screen UI text, leaving quiet breathing space on the left third."
        : `Place ONLY 1 ultra-clean bold matte flat headline reading "${hookText}" in the open left space (${arch.typography}) — zero secondary pills, zero busy screen UI text, zero glowing effects.`;

      const text = [
        `${aspectRatio} documentary editorial still: ${style.render_spec}, ${optic}.`,
        `${theme.visual}, staged with ${arch.foreground} against ${arch.background}.`,
        `${lighting}; ${style.lighting_bias}; restrained ${cleanPalette} tones and ${material}.`,
        `${textClause} Authentic physical textures and subtle 35mm grain — zero glossy CGI skin, zero crystal brains, zero floating holograms, zero sci-fi neon rings. ${safeZone}`
      ].join(" ").replace(/\s{2,}/g, " ").trim();

      prompts.push({
        id,
        index: seq,
        category: arch.category,
        archetype: arch.id,
        style_mode: style.id,
        aspect_ratio: aspectRatio,
        topic: topicText,
        title_hook: hookText,
        prompt: text
      });
    }

    return {
      success: true,
      engine: "MeiGen Blueprint Combinatorial Library (PROMPTING ONLY)",
      usage_rule: "PROMPT ENGINEERING ONLY: Pass generated prompts into DeepX Google Flow Standard Mode (deepx_yt_generate_thumbnail / deepx_generate). NEVER call MeiGen generate_image, generate_video, or render_video_draft.",
      total_combinatorial_space: spaceSize,
      recommended_batch_target: 100000,
      offset: startOffset,
      count: prompts.length,
      next_offset: startOffset + prompts.length < spaceSize ? startOffset + prompts.length : 0,
      prompts,
      deepx_batch_ready: prompts.slice(0, 24).map((p) => p.prompt),
      cli_bulk_export_command: `python3 scripts/generate_meigen_prompts.py --count 100000 --aspect-ratio "${aspectRatio}" --out ~/meigen-prompts-library/meigen_design_100k.jsonl`
    };
  }

  global.MeiGenPrompts = {
    searchTrendingPrompts,
    generateDesignBatch
  };
})(typeof self !== "undefined" ? self : globalThis);
