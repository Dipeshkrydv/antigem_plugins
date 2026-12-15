// DeepX Knowledge Base for Google Flow (Dec 15, 2026 live UI: Nano Banana 3, Omni 1.2 Flash, Veo 3.1 - Lite)

export const FLOW_OPTIONS = {
  // Active Google Flow Dec 15, 2026 models only.
  videoModels: [
    {
      id: "omni-1.2-flash",
      name: "Omni 1.2 Flash (Default)",
      status: "current",
      description: "Default Flow video model (also accepts alias 'Omni Flash 1.2'). Per-second billing: 3 credits/s at 720p, 1 credit/s at 360p (also 1080p). Clips 3-15s (10s on free plan). Supports Omni Extend (3-10s), Ingredients, Frames, and @Voice.",
      durations: [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
      aspectRatios: ["16:9", "9:16"],
      resolutions: ["360p", "720p", "1080p"],
      canExtend: true
    },
    {
      id: "veo-3.1-lite",
      name: "Veo 3.1 - Lite",
      status: "current",
      description: "Fast, low-cost Veo model: 10 credits per generation (5 on Ultra), 4s/6s/8s clips at 720p/1080p.",
      durations: [4, 6, 8],
      aspectRatios: ["16:9", "9:16"],
      resolutions: ["720p", "1080p"],
      canExtend: false
    }
  ],

  imageModels: [
    {
      id: "🍌 Nano Banana 3",
      internalKey: "BELUGA_THINKING_MED",
      name: "🍌 Nano Banana 3 (Default)",
      status: "current",
      description: "Flagship model (Dec 2026). Native 1k/2k + 2K/4K/8K upscale, Thinking level (Low / Medium / High), 14 aspect ratios, up to 14 reference images, curated @Style, editable SVG/PNG outputs, and hover object/layer Edit/Extract. Auto-falls back in order: Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana 2 Lite.",
      outputsPerPrompt: [1, 2, 3, 4],
      resolutions: ["1k", "2k"],
      thinkingLevels: ["Low", "Medium", "High"],
      upscaleResolutions: ["2K", "4K", "8K"],
      aspectRatios: ["8:1", "4:1", "21:9", "16:9", "3:2", "4:3", "5:4", "1:8", "1:4", "9:16", "2:3", "3:4", "4:5", "1:1"]
    },
    {
      id: "🍌 Nano Banana 2.1",
      internalKey: "BELUGA",
      name: "🍌 Nano Banana 2.1 (Quota Fallback #1)",
      status: "current",
      description: "High-detail model; first automatic fallback when Nano Banana 3 hits daily quota (also maps legacy alias 'Nano Banana Pro').",
      outputsPerPrompt: [1, 2, 3, 4],
      resolutions: ["1k", "2k"],
      aspectRatios: ["8:1", "4:1", "21:9", "16:9", "3:2", "4:3", "5:4", "1:8", "1:4", "9:16", "2:3", "3:4", "4:5", "1:1"]
    },
    {
      id: "🍌 Nano Banana 2 Lite",
      internalKey: "HARBOR_SEAL",
      name: "🍌 Nano Banana 2 Lite (Free / Quota Fallback #2)",
      status: "current",
      description: "Fastest low-cost model and final automatic fallback when Nano Banana 3 & 2.1 quota limits are reached.",
      outputsPerPrompt: [1, 2, 3, 4],
      resolutions: ["1k", "2k"],
      aspectRatios: ["8:1", "4:1", "21:9", "16:9", "3:2", "4:3", "5:4", "1:8", "1:4", "9:16", "2:3", "3:4", "4:5", "1:1"]
    }
  ],

  generationModes: [
    {
      id: "agentMode",
      name: "Google Flow Agent Mode",
      description: "Direct integration with Google Flow's native Agent Mode: allows pasting complete multi-scene storyboards in one shot (<1s) for autonomous scene clustering, continuity, and asset links.",
      inputsRequired: ["storyboardText"]
    },
    {
      id: "textToVideo",
      name: "Text to Video",
      description: "Generates video directly from a descriptive natural language prompt.",
      inputsRequired: ["prompt"]
    },
    {
      id: "imageToVideo",
      name: "Image to Video (Start Frame)",
      description: "Animates a still start image into a coherent video sequence following the prompt instructions.",
      inputsRequired: ["prompt", "startImageId or startImage file"]
    },
    {
      id: "startAndEndVideo",
      name: "Start and End Frame Interpolation (Fl)",
      description: "Generates smooth temporal transitions between two specified keyframes.",
      inputsRequired: ["prompt", "startImageId", "endImageId"]
    },
    {
      id: "referenceImagesToVideo",
      name: "Reference Images to Video",
      description: "Preserves character likeness, clothing, color palette, or object identity using uploaded asset IDs.",
      inputsRequired: ["prompt", "referenceMediaIds"]
    },
    {
      id: "textToImage",
      name: "Text to Image",
      description: "Generates high-resolution images from prompt.",
      inputsRequired: ["prompt"]
    },
    {
      id: "imageToImage",
      name: "Image to Image",
      description: "Stylizes or expands upon reference images with prompt guidance.",
      inputsRequired: ["prompt", "referenceMediaIds"]
    }
  ],

  aspectRatios: {
    "8:1": "Wide Banner (ultra-wide header)",
    "4:1": "Panoramic banner",
    "21:9": "Cinematic widescreen",
    "16:9": "Widescreen / Landscape (YouTube, cinema, desktop displays)",
    "3:2": "Photo horizontal (35mm classic)",
    "4:3": "TV / Standard retro format",
    "5:4": "Print classic horizontal",
    "1:8": "Skyscraper ultra-tall vertical",
    "1:4": "Tall Banner vertical",
    "9:16": "Stories / Portrait (Shorts, Reels, TikTok, mobile feeds)",
    "2:3": "Poster vertical photography",
    "3:4": "Portrait classic vertical",
    "4:5": "Social vertical feed",
    "1:1": "Profile / Square (Instagram, square feeds, avatars)"
  },

  qualityResolutions: {
    "1k": "Image native 1K (default, fastest)",
    "2k": "Image native 2K / QHD export and upscale",
    "4k": "Ultra HD / 4K image & video upscale",
    "8k": "Master 8K image upscale (Nano Banana 3)",
    "360p": "Video draft 360p (Omni 1.2 Flash 1 credit/s)",
    "720p": "Video standard HD 720p (Omni 1.2 Flash 3 credits/s, Veo 3.1 - Lite)",
    "1080p": "Video Full HD 1080p export and upscale"
  },

  thinkingLevels: ["Low", "Medium", "High"],

  characterStudioEntryPoints: [
    "Top-right header 'Add media menu' (+) -> 'Create character'",
    "Top media filter bar 'Characters' -> 'New character'",
    "Direct SPA route '/project/<id>/character' (via deepx_open_character_studio)"
  ],

  promptEngineeringTips: [
    "Specify Camera Motion: 'smooth slow pan left', 'tracking drone shot', 'low-angle push in', 'handheld documentary style'.",
    "Specify Lighting & Atmosphere: 'golden hour rim lighting', 'volumetric fog with cyan neon highlights', 'soft studio illumination'.",
    "Specify Dynamic Action: Clearly describe how subjects and surroundings evolve through time (e.g., 'water splashes outwards as the character leaps').",
    "Use Character Tags: Prefix character names with @ (e.g. '@hero running through the rain') when referencing saved project characters.",
    "Orderly Naming Convention: Include #tags in prompts (e.g. 'Cinematic hero #scene_01') to automatically name downloaded media files.",
    "Concatenation (isConcat): For continuous long-form storytelling, use isConcat=true to automatically feed the ending frame of each clip as the start frame of the next."
  ]
};

export function getDeepXKnowledgeMarkdown() {
  return `# DeepX Knowledge Base: Google Flow (Dec 15, 2026 Live UI — Nano Banana 3, Omni 1.2 Flash & Veo 3.1 - Lite)

## Active Video Models (Dec 15, 2026)
- **Omni 1.2 Flash** (default, alias \`Omni Flash 1.2\`): Multimodal video + audio, 3–15s (10s on free plan), 360p (1 credit/s) / 720p (3 credits/s) / 1080p, \`@Voice\`, Ingredients & Frames. Supports **Omni Extend** (3–10s per extension, paid plans, web).
- **Veo 3.1 - Lite**: Fast, low-cost generation (10 credits, 5 on Ultra), 4/6/8s at 720p/1080p.

## Image Generation, Thinking Level & Quota Fallback Chain (Dec 15, 2026)
- **Nano Banana 3** *(Default)*: Native \`1k\`/\`2k\` + \`2K\`/\`4K\`/\`8K\` upscale, **Thinking level** (\`Low\` / \`Medium\` / \`High\`), **14 aspect ratios** (\`8:1\`, \`4:1\`, \`21:9\`, \`16:9\`, \`3:2\`, \`4:3\`, \`5:4\`, \`1:8\`, \`1:4\`, \`9:16\`, \`2:3\`, \`3:4\`, \`4:5\`, \`1:1\`), up to 14 reference images, curated \`@Style\`, editable SVG/PNG, hover object/layer Edit/Extract.
- **Automatic Quota Fallback (3 Live Tiers)**: \`Nano Banana 3\` -> \`Nano Banana 2.1\` -> \`Nano Banana 2 Lite\` (legacy alias \`Nano Banana Pro\` maps to \`Nano Banana 2.1\`).

## Dec 15, 2026 UI & Mobile WebView Fixes (v1.3.0)
- **Phone Standard Mode Submit Fix**: Verifies trusted native Android taps actually hit \`Start generation\` (\`flow-generate-icon-button button\`), falls back immediately to center-coordinate Pointer+Mouse+click DOM dispatch if WebView zoom/DPI offsets a touch, dynamically captures rotated \`batchexecute\` RPCs & generating tiles, and auto-recovers into Agent Mode if Standard Mode still cannot dispatch.
- **Character Studio (3 Official Entry Paths)**:
  1. Top-right header \`Add media menu\` (\`+\`) -> \`Create character\`
  2. Top media filter bar \`Characters\` -> \`New character\`
  3. Direct route \`/project/<id>/character\` (or call \`deepx_open_character_studio\`)
  Supports model picker (\`Nano Banana 3\` / \`2.1\` / \`2 Lite\`), \`Format prompt\` chip, and \`@character\` discovery across both \`Characters\` and \`Avatars\` tabs (with \`account_circle\` icon-ligature scrubbing).
- **Add Ingredients Popover (\`+\`)**: Live tabs are \`All\`, \`Style\`, \`Images\`, \`Videos\`, \`Voices\`, \`Characters\`, \`Avatars\`, \`Uploads\`. On the \`Characters\` tab \`Upload media\` is hidden, so DeepX automatically switches to \`All\`/\`Uploads\` or uses header \`Add media menu -> Upload\`.
- **Agent Mode (Dec 15, 2026)**: Toggled via \`flow-agent-mode-switch\` (\`Flow Agent\`, \`spark\`/\`spark_off\`), side panel via \`Use side panel\` (\`right_panel_open\`), sessions via \`Open session history\` (\`forum\`) -> \`Create new session\`, instructions via **Agent settings -> Memory -> Add new** (\`Memory title\` / \`Memory description\` / \`Use memory\`), and defaults via \`Image defaults\` (including \`1k\`/\`2k\` & \`Thinking level\`) & \`Video defaults\`.

## Video & Image Modes
1. **textToVideo**: Text prompt -> video.
2. **imageToVideo**: Start frame -> video animation.
3. **startAndEndVideo**: Interpolates between start and end frames.
4. **referenceImagesToVideo**: Enforces character or style consistency from reference assets.
5. **textToImage**: Text prompt -> images.
6. **imageToImage**: Reference image blending -> images.

## Character Generation & Studio (@mentions)
DeepX directly automates Google Flow's native Character Studio (\`/project/<id>/character\`):
- **deepx_generate_character**: Takes \`character_name\` and \`prompt\` to generate character candidate cards in Flow's Character Studio using \`🍌 Nano Banana 3\` or \`🍌 Nano Banana 2.1\`, assign the official character handle (e.g. \`rohan_student\`), and save the character into the project library.
- **deepx_upload_character**: Uploads a local image file and registers it as a named character (supports \`auto_attach\`).
- **Reference in Prompts**: Once saved, reference characters using \`@character_name\` in subsequent image and video prompts (e.g. \`"@rohan_student studying at night with desk lamp"\`). DeepX automatically binds the character asset during generation.
- **Safe Mode Routing**: When generating character images or portraits, always use \`mode: "textToImage"\` and image models (\`🍌 Nano Banana 3\`, \`🍌 Nano Banana 2.1\`, \`🍌 Nano Banana Pro\`, or \`Nano Banana 2 Lite\`). DeepX guards against accidental video generation.

## Storytelling Concatenation (isConcat)
When \`isConcat: true\` is used during \`deepx_batch_generate\`, DeepX captures the ending frame of video \`N\` and supplies it as the \`start_frame\` (or Ingredients frame + preserved user references) for video \`N+1\`, ensuring seamless continuity across scenes.

## Google Flow Agent Mode Policy, Credit Economics & Autopilot Architecture
Google Flow Agent Mode allows users to submit complete multi-scene concepts and storyboards in a single shot. DeepX gives you 100% autonomous autopilot control over the Agent:

### 1. Credit Economics & Model Costs (Google Flow Dec 2026)
- **⚡ Omni Flash 1.2 (default)**: Per-second billing, **3 credits/s at 720p**, **1 credit/s at 360p**. Clips 3–15s (10s on free plan). Supports Omni Extend (3–10s per extension, paid plans only) or \`flow_extract_frame\` + \`flow_generate_video\` with \`start_frame\`.
- **Veo 3.1 Lite**: **10 credits** per generation (**5** on Ultra), 4s/6s/8s clips.
- **🍌 Nano Banana 3**: Default flagship image model (auto quota fallback -> \`🍌 Nano Banana 2.1\` -> \`🍌 Nano Banana Pro\` -> \`🍌 Nano Banana 2 Lite\`).
- Image cost scales with outputs (\`x1\` is cheapest/fastest). Daily free allowance: 50 credits/day. Plus 200/month, Pro 1,000, Ultra 10,000 / 25,000.

### 2. Autopilot Mode & Zero-Approval Policy
By default, Google Flow Agent pauses and presents confirmation cards:
> *"Would you like me to kick off this 1 video generation, costing X credits? [Approve] [Always approve in project] [Reject]"*

DeepX eliminates these pauses with a 2-tier defense:
1. **Settings Auto-Configuration**: DeepX opens Agent **Settings** (bottom of the prompt box, Options icon) and sets **"Confirm before generating: Never"**. This natively authorizes Google Flow Agent to spend credits and render media automatically.
2. **Background Autopilot Watcher**: An event-driven polling watcher scans the canvas for any stray approval cards or dialogs and immediately triggers **"Always approve in project"** or **"Approve"** via trusted Pointer/Mouse events, guaranteeing zero conversational blocking.

### 3. Media Type & Model Selection in Agent Mode
Agent Mode is not limited to a single model. DeepX allows programmatic control over:
- **Video generation** section: default orientation (landscape/portrait), number of outputs, video model (Omni Flash 1.2 or Veo 3.1 Lite).
- **Image generation** section: default aspect ratio, number of outputs, image model (🍌 Nano Banana 3, 🍌 Nano Banana 2.1, 🍌 Nano Banana Pro, 🍌 Nano Banana 2 Lite).
- Configure via \`deepx_flow_agent_configure\`.

### Agent UI locations (Google help "Use the Google Flow Agent", Nov 2026)
| Feature | Where to click |
|---|---|
| Agent on/off | Project prompt box -> **Agent** (select again to turn off) |
| Full chat | Agent prompt box -> **Expand** -> expanded Agent side panel |
| Sessions | Side panel top -> **Menu** -> **Create a new session** / select / More > Rename, Delete |
| Agent Instructions | Bottom of prompt box -> **Agent Instructions** -> **Add instruction** -> **Done** |
| Settings | Bottom of prompt box -> **Settings** (Options icon) |
| References | Bottom of prompt box -> **Add**, or drag assets into the prompt box |
| Extend video | Omni Flash 1.2 only (**Omni Extend**), paid plans, web |

### 4. Persistent Custom Instructions (\`article_spark\`)
Flow Agent supports persistent project guidelines:
- DeepX opens the Agent instructions modal (\`article_spark\` button -> \`.instructions-container\`).
- Injects custom directives (e.g. *"2D Documentary Realism, Chiaroscuro Lighting, Zero AI Morphing, Die-Cut Contours"*).
- Directorial rules persist across all autonomous scene generations within the session.
- Manage via UI or via \`flow_agent_set_instructions\`.

### 5. Character Consistency in Agent Mode
- **@character Tagging**: Characters saved in Flow's Character Studio are automatically referenced using \`@handle\` (e.g. \`@sam_detective\`, \`@maya\`). Flow Agent binds the corresponding reference card across scenes.
- **Terminal Frame Chaining**: For continuous video sequences, DeepX can extract in-memory HTML5 Canvas video terminal frames to anchor sequential visual continuity.

### 6. Selecting & Disconnecting Flow Agent (Nov 2026 UI + v1.2.5 Mode Switch)
- **Spark switch**: Google Flow Agent is now a **spark switch inside the prompt box, next to the generate button**. Flip it on at any time to brainstorm ideas, generate batches of images or videos, or organize the project. DeepX finds it automatically (older canvases with the \`button.agent-mode-chip\` pill still work).
- **Quick answers above the prompt box**: Agent replies and updates appear right above the prompt box. "Read more" or "Use side panel" opens the full chat; DeepX opens the side panel automatically when an approval or question is waiting (\`deepx_flow_agent_open_chat\` does it on demand).
- **Faster model**: Flow upgraded the Agent model for faster responses and better reliability on multi-step creative tasks; the Tool Builder (custom Flow Tools) improved coding quality and precise edits.
- **Bidirectional Agent ↔ Standard Switching (v1.2.5)**: Switching back to Standard Mode closes any expanded Agent side panel (\`flow-agent-side-panel\` / \`.agent-panel-animation-container\`), deactivates the spark switch/Agent pill, invalidates stale settings caches, and waits cleanly for the Standard prompt box and \`Settings trigger\` before configuring or generating. \`deepx_flow_agent_status\` reports \`standard_trigger\`, \`sub_editor\`, and \`in_project\`.
- **Disconnect / Exit Agent Mode**: toggle via \`deepx_flow_agent_toggle {active:false}\` (or automatic \`ensureStandardMode\` on any Standard generation) to restore the standard prompt box, settings trigger, and manual model selectors cleanly without page reloads.

### 6b. Project Asset Search (Nov 2026)
- Search inside a project by name, prompt text, **or by describing what the asset looks like or is about**.
- **Exact matches show first** (name / prompt / metadata). **Similar results show second**: Flow matches on the image or video content itself (color, subject, mood). First pass from Google; quality of similar results is still improving.
- Tool: \`deepx_search_assets\` {query} → \`exact[]\` + \`similar[]\`.
- Toggle programmatically via \`deepx_flow_agent_toggle\`.

### 7. Google Flow Agent 24-Item Hard Ceiling & Smart Auto-Chunking Architecture
- **The Platform Limitation**: Google Flow Agent enforces a strict server-side ceiling:
  > *"I can only generate up to 24 items per request. Please specify a smaller count (up to 24) or let me know which specific numbers you'd like to create first."*
  Any prompt requesting e.g. "1 to 1000 images", "100 images", or a storyboard with >24 scenes is rejected by Flow Agent if sent as a single prompt.
- **DeepX 24-Item Auto-Chunking Solution**:
  1. **Pattern Detection**: DeepX automatically detects numeric ranges (e.g. \`1 to 1000\`, \`100 images from 1 to 100\`), bulk counts (e.g. \`generate 500 cars\`), or multi-scene storyboards (>24 scenes).
  2. **Mathematical Sharding**: The total count $N$ is partitioned into $\lceil N / 24 \rceil$ sequential batches of at most 24 items each:
     - Example (1000 items): 41 batches of 24 items + 1 batch of 16 items = 42 batches.
     - Example (100 items): 4 batches of 24 items + 1 batch of 4 items = 5 batches.
  3. **Sequential Back-to-Back Autopilot Queue**:
     - DeepX feeds Batch 1 (items 1–24) to Google Flow Agent.
     - The Autopilot Watcher automatically authorizes the credit confirmation card.
     - DeepX monitors Flow Agent's state (detects when the \`stop\` button clears and Flow Agent is idle).
     - DeepX automatically dispatches Batch 2 (items 25–48), then Batch 3, etc.
     - Continues seamlessly on 100% Autopilot until all 1000 items are generated!
  4. **Tools & Access**: Available via UI Side Panel, or programmatically via \`deepx_flow_agent_batch_queue\` / \`flow_agent_batch_queue\`.

### 8. Interactive Question Auto-Resolver & The 5 Pillars of Scene Consistency
- **Autonomous Question Handling**: During bulk generation or concept exploration, Google Flow Agent occasionally asks clarifying multiple-choice questions (e.g. *"What subject or topic would you like the 24 images to feature? (o) Numbers 1 to 24 ( ) Stickman Adventures ( ) Abstract Art Styles"* rendered in \`div.choice-container .option-row[role='radio']\`).
  - DeepX automatically evaluates the pending question cards.
  - Matches the options against active context keywords (e.g. topic/range).
  - Automatically clicks the matching option row via trusted MDC pointer and mouse events, or defaults to Option 0 (Flow Agent's primary intended choice).
  - Guarantees 100% Autopilot progress with zero pauses or manual clicking!
- **The 5 Pillars of Multi-Scene Consistency**:
  1. **World & Environment Anchoring**: Every generated scene locks the primary environment (e.g. tactile paper canvas \`#F8F6EF\`, consistent architectural motifs, horizon line).
  2. **Atmospheric Lighting Physics**: Unified key light direction, high-contrast chiaroscuro shadows, and identical color temperature across all sequential shots.
  3. **Protagonist & Entity Stability**: Hero characters and entities are anchored with persistent \`@handle\` tags (e.g. \`@sam_detective\`, \`@boy\`) ensuring fixed facial proportions, signature clothing, and zero AI morphing distortion.
  4. **Die-Cut Contour & Contact Shadow Law**: Visual assets receive continuous white outer die-cut borders (4-8px) and soft 2-tier ambient drop shadows, preventing flat or ungrounded sticker looks.
  5. **In-Memory Terminal Frame Chaining**: For continuous motion, previous clip terminal frames are grabbed in-memory and stacked into the prompt bar to guarantee absolute frame-to-frame continuity.

### 9. Universal Pre-Loaded Master Directives (Zero-Interruption & Anti-Drift Law)
- **Pre-Loaded for Everyone**: Google Flow Agent Mode automatically pre-loads and enforces the Master Autopilot & Consistency Directive on session start without requiring manual configuration.
- **Autopilot Mandate**: Google Flow Agent operates in 100% Autopilot Mode: no clarifying questions, no multiple-choice radio option stops, and no credit approval pauses.
- **Anti-Drift Collection Formula**: Bulk batches (e.g. numbers 1 to 1000, multi-scene storyboards) are locked into a single cohesive artistic collection with identical tactile canvas (\`#F8F6EF\`), matching architectural typography, uniform lighting angles, and zero style drift.

## Master Creative Director & Script Breakdown Protocol
When a user pastes ANY raw input (rough prompt, full story, bullet points, Hindi / multilingual script, or commercial brief):
- **flow_analyze_script**: Automatically decomposes raw text into an advanced cinematic multi-scene storyboard (#scene_01, #scene_02).
- **Universal Entity Isolation**: Detects vehicles (@tesla_roadster), animals (@golden_tiger), characters (@samurai_kaito, @rohan), and hero products (@auraring).
- **Master Reference Ingestion**: Generates master reference prompts for 🍌 Nano Banana 3 / 🍌 Nano Banana 2.1 or uploads local assets from \`assets/\`.
- **Autonomous Production**: Feeds the resulting script to \`deepx_rapid_storyboard_autopilot\` for instant back-to-back video rendering, terminal frame grabbing, reference binding, and auto-download.
`;
}
