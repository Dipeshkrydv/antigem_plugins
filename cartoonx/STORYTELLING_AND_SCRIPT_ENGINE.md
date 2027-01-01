# STORYTELLING_AND_SCRIPT_ENGINE.md — Soul Thesis, Emotional Arc & Dual-Voice Scripting

> **Why story comes BEFORE prompting:** Gorgeous consistent characters still flop if the story feels shallow. CartoonX scripts follow **measured cinema storytelling** where **silence, physical action, and relationships** carry deep meaning — never lectures or noisy filler.

---

## 1. The 1-Sentence Soul Thesis Law

Write **one human truth** before creating a single character or shot:
- *Bad:* "Two forest guys find a duck and go on an adventure." (Plot summary — zero soul.)
- *Good:* "True love is lifting someone above the rising water — and having the courage to let them swim home." (Emotional truth — viewer tears up!)

Every act, prop, silence pocket, and final frame MUST serve that single sentence.

---

## 2. Five Proven Emotional Story Archetypes

Pick **one** archetype per film (scale cleanly from `60 s` Short to `6 min` CinemaScope film):

| Archetype | Core Conflict | Turning Point (`SILENT_WEIGHT`) | Bittersweet Payoff | Ideal Dual-Voice Contrast |
|---|---|---|---|---|
| **1. Found Family / Journey Home** | Two small misfits adopt a lost giant/innocent companion | Fall / separation in darkness; choosing NOT to give up | Returning the companion to its real home & waving goodbye | Gentle storyteller reflection + playful chirps + tearful golden flute |
| **2. Quiet Sacrifice** | Protector constantly gives up comfort, warmth, or safety for a vulnerable friend | Protector sinks / loses something dear to save the other | The rescued friend *returns the favor* palm-to-wrist | Breath, water drip, effort grunt → soaring brass/strings rescue |
| **3. Misunderstanding → Reconciliation** | Loyal companion/object feels replaced or unloved after an accident/argument and runs away | Realizing the empty space left behind in cold rain/darkness | Unspoken apology through one small repair/gesture & shared stillness | Soft ticking/rain + sad sigh → quiet piano → warm hug/reunion chord |
| **4. Letting Go** | Holding tightly onto someone/something meant to fly, sail, or grow | Quiet moment of seeing their eyes shine toward the distant horizon | Open hands releasing them into warm golden light | Slow narrator whisper + wind/water lap + solo wooden flute |
| **5. Unseen Kindness** | A tired stranger silently fixes small problems for others with zero credit | Caught in a fragile moment when nobody usually looks | One quiet smile / tiny offered gift passed forward | Close-mic calm voice + crisp everyday foley (tea pour, wood creak, footsteps) |

---

## 3. Character Relationship Engine (2–3 Characters Max!)

Never cast 6 shallow characters. Great short films pair **2–3 contrasting hearts**:
- **Role A — The Protector (`CHAR_01`):** Tall/structured silhouette, warm grounded palette, slight worry in brows, carries a caretaking prop (leaf bowl, lantern, umbrella, wrench). *Arc: fear of failure → trusting courage.*
- **Role B — The Innocent Heart (`CHAR_02`):** Shorter/rounder silhouette (`0.70–0.80×`), contrasting cool/bright palette, curious dot eyes, playful gag prop. *Arc: pure innocence → unexpected bravery saving Role A!*
- **Role C — The Silent Catalyst (`CHAR_03`, optional):** Towering gentle creature, beloved vintage object, or quiet stranger whose presence forces Roles A & B to grow. *Zero dialogue needed — head tilts, eye-line turns, and body warmth speak volumes.*

---

## 4. Dual-Voice Script Format (With Built-In Breathing Gaps!)

**Never write a wall of narrator prose.** Script **Voice 1 (You)** and **Voice 2 (Google Vids Native World)** side-by-side so **25–40% of the runtime breathes without narration**:

- **Voice 1 Pace:** `125–145 WPM` (Short: ~`95–130` words for `60 s` leaving `12–18 s` of pure world/reaction breathing! Film 3 min: ~`280–340` words. Film 6 min: ~`560–680` words.)
- **Tag every line with ONE audio mode:**
  - `[STORYTELLER_LEAD]` — Warm reflection over ambient water/wind/footsteps ONLY (no prominent character vocal).
  - `[WORLD_SPEAKS]` — **Leave Voice 1 blank for `1.5–4.0 s`!** Let Google Vids character sound (*"hmm?"*, *"eh!"*, *"peep!"*, *"quack!"*, giggle, sigh) + foley shine!
  - `[SILENT_WEIGHT]` — **Leave Voice 1 blank AND drop music to `-32..-38 dB` for `3.0–6.0 s`!** Raw physical truth only (single water drip, wind, breathing).

### Example 45-Second Mini-Script Blueprint
```text
[00:00–00:08] ACT 1 | WORLD_SPEAKS     | V1: (silence — let sunrise & water breathe)
                                       | V2: shallow brook babbling over pebbles, reeds rustling, soft bird
[00:08–00:14] ACT 1 | STORYTELLER_LEAD | V1: "In a corner of the woods, two tiny friends guarded promises far bigger than themselves."
                                       | V2: soft mossy footsteps, dewdrop leaf rustle
[00:14–00:19] ACT 2 | WORLD_SPEAKS     | V1: (pause 5s — discovery beat)
                                       | V2: tiny curious "hmm?" vocal, crisp hairline eggshell crack
[00:19–00:25] ACT 3 | STORYTELLER_LEAD | V1: "They didn't know the way home. They only knew he shouldn't walk alone."
                                       | V2: gentle lilypad water ripple, soft oar paddle
[00:25–00:31] ACT 4 | SILENT_WEIGHT    | V1: (silence 6s — music drops to single quiet breath)
                                       | V2: echoing cave water drip, faint quiet sniffle, hollow wind
[00:31–00:38] ACT 4 | WORLD_SPEAKS     | V1: (pause — 1.0s stunned hug lag -> soft surrender)
                                       | V2: soft warm relieved exhale, fabric/clay rustle, faint glow swell
[00:38–00:45] ACT 5 | STORYTELLER_LEAD | V1: "And when the sunset finally called him back... they let go with a smile."
                                       | V2: quiet golden lake lapping (let solo flute carry last 2s tail!)
```

---

## 5. Pre-Script Audit Checklist (Before Moving to `PROMPT_ENGINE_AGENT.md`)
1. **No Cliché Openers:** Never start with *"Hey guys"*, *"Today's story"*, *"Once upon a time in a magical..."*, or *"Watch till the end"*. Drop straight into **sensory world + feeling at `00:00`**.
2. **Every Abstract Line Has a Physical Action:** Never write *"They became best friends"* — show *a leaf bowl shared*, *an offered hand waiting `0.5 s`*, or *a finger drawing an escape plan in the dirt*.
3. **Earned Silence Placement:** Place at least **1 `SILENT_WEIGHT` (`>= 3.0 s`)** immediately after the lowest point (Act 4) so the rescue/reunion hits twice as hard.
4. **Loop / Callback Closing:** Echo one prop, place, or visual motif from Act 1 inside Act 5/6 (e.g., dawn reed nest returns with 3 new eggs — instant emotional smile!).
5. **Simple Human Vocabulary:** Short heartfelt clauses an 11-year-old feels immediately and an adult remembers tomorrow.
