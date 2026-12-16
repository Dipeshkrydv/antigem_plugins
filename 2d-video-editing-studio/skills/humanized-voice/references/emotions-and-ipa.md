# Cartesia Sonic 3.6 — Emotions, Voices, Hinglish & IPA Reference

## 1. All 58 Official Sonic 3.6 Emotions (`generation_config.emotion`)

**Primary (strongest training coverage & clearest delivery):**
`neutral`, `calm`, `angry`, `content`, `sad`, `scared`

**Full Expressive Palette (58 total):**
- **High Energy / Hook / Celebration:** `excited`, `enthusiastic`, `happy`, `elated`, `euphoric`, `triumphant`, `amazed`, `surprised`, `proud`
- **Storytelling / Intrigue / Tension:** `curious`, `anticipation`, `mysterious`, `skeptical`, `contemplative`, `confident`, `determined`
- **Warmth / Connection / Empathy:** `content`, `peaceful`, `serene`, `calm`, `grateful`, `affectionate`, `trust`, `sympathetic`, `nostalgic`, `wistful`, `flirtatious`
- **Conflict / Warning / Urgency:** `angry`, `mad`, `outraged`, `frustrated`, `agitated`, `threatened`, `disgusted`, `contempt`, `envious`, `anxious`, `panicked`, `alarmed`, `scared`
- **Wit / Dry Contrast / Doubt:** `sarcastic`, `ironic`, `hesitant`, `confused`, `insecure`
- **Heavy / Reflective / Downbeat:** `sad`, `dejected`, `melancholic`, `disappointed`, `hurt`, `guilty`, `apologetic`, `resigned`, `distant`, `bored`, `tired`, `rejected`

> **Director's Law:** Never use an emotion that contradicts the words (e.g., `<emotion value="sad"/>` on `"I'm so excited!"`). Match the emotion to the genuine subtext of each beat, and generate separate beats whenever emotion shifts significantly.

## 2. Studio Voice Roster (`me/voice/profile.json`)

### User's Custom Cloned Voices (Hindi / Hinglish / Indian English — `hi-IN`)
- `deepx` (`e9186261-16c2-486e-99cc-f3e0814ec6dc`) — Tech niche flagship voiceover
- `deepesh` (`e42155ea-30ec-47bb-9f39-58f5816571f5`) — Friendly, calm personal host
- `deeptech` (`dbef6247-0ffa-4b7f-a5e8-be81daa07f60`) — Sharp tech explainer voice
- `deepaistatup` (`ea2ee0a1-29ed-46f2-bf27-d1f5b4a9d9c0`) — Sharp AI / startup voice
- `russell` (`d1c1e769-338b-4ad2-8dd7-02dcb5a321ec`) — Sharp voice
- `xerox` (`be53b7f5-6cd2-4d9e-bb4c-bb14fe96fb7a`) — Sharp voice

### Top Cartesia Emotive English Voices (Best emotional response on Sonic 3.6)
- **Male:** `kyle` (warm storyteller), `leo` (highest emotional range), `jace` (dynamic narrator), `gavin` (grounded documentary), `brandon` (confident presenter), `kiefer` (confident multilingual/Hinglish), `finn` (upbeat energetic), `nolan` (conversational), `daniel` (authoritative), `archie` (British)
- **Female:** `maya` (lively expressive), `tessa` (bright engaging), `dana` (crisp expressive), `monica` (rich emotional range), `marian` (calm authority), `ariana` (warm host), `skylar` (stable guide), `gemma` (British)

### Top Hindi Voices (`hi-IN`)
- **Male:** `anuj` (expressive storyteller), `dev` (warm conversationalist), `kabir` (structured), `rohan` (clear measured), `varun` (articulate)
- **Female:** `siya` (gentle expressive), `sana` (friendly precise), `neha` (clear host), `sneha` (empathetic)

## 3. Hinglish & Multilingual Matrix (Sonic 3.6)

| Script Mix | Example | `locale` | `normalization` |
|---|---|---|---|
| Pure English | `Here is why AI changes editing.` | `en-US` / `en-GB` / `en-IN` | `auto` |
| Romanized Hindi + English (Hinglish) | `Aapka order 14/08/2026 ko deliver hoga.` | `hi-IN` | `en-IN` |
| Pure Devanagari + English loanwords | `आपका order confirm हो गया है।` | `hi` | `hi-IN` |
| Hindi with English digits/OTPs | `आपका OTP 4821 है।` | `hi` | `en-IN` |

> **Never mix Devanagari + Romanized Hindi in the same sentence** (`आपका order aa gaya hai` is unsupported). Keep Hindi words consistently either all Romanized or all Devanagari!

## 4. Sonic 3.6 English IPA 41-Symbol Inventory (`<<...|...>>`)

- **24 Consonants:** `p`, `b`, `t`, `d`, `k`, `ɡ` (U+0261!), `tʃ`, `dʒ`, `f`, `v`, `θ`, `ð`, `s`, `z`, `ʃ`, `ʒ`, `h`, `m`, `n`, `ŋ`, `l`, `ɹ` (U+0279!), `j`, `w`
- **15 Vowels:** `i`, `ɪ`, `ɛ`, `æ`, `ɑ`, `ɔ`, `ʊ`, `u`, `ə`, `ɝ`, `eɪ`, `aɪ`, `ɔɪ`, `aʊ`, `oʊ`
- **2 Stress Marks:** `ˈ` (U+02C8 primary, placed BEFORE the onset consonant of the stressed syllable!), `ˌ` (secondary)
- **Critical rules:** Never use `ʌ` (use `ə`), never use `ɚ` or `ə|ɹ` (use `ɝ`), never use `ɾ` (use `t`), never use `ː`, never use ASCII `g`/`r`/`'`.
- Example: *Cartesia* = `<<k|ɑ|ɹ|ˈ|t|i|ʒ|ə>>`, *Supabase* = `<<ˈ|s|u|p|ɝ|ˌ|b|eɪ|s>>`, *Kubernetes* = `<<ˌ|k|u|b|ɝ|ˈ|n|ɛ|t|i|z>>`.
