# YouTube Automation (`youtube-automation` v3.2.0)

YouTube Social Media Manager & Studio Automation Engine (`v3.2.0`) for **YouTube Studio (`studio.youtube.com`)** in **AntiGem**: **Fixed 7-step YouTube Upload Rulebook** (`skills/youtube-upload-rules.md`), **plain-language `needs_user_input` / `user_message` prompting** whenever any action/input is needed from the user, **Channel Creation & Full Studio Branding/Setup** (`yt_setup_channel` for Name, `@handle`, About, Email, Avatar/Banner/Watermark, Keywords, Upload Defaults Basic + Advanced Category/Language/Comments; `yt_playlists`; `skills/youtube-channel-setup-seo.md`), **Channel Brain profiles** (`yt_channel_profile`), **A/B Test & Compare Thumbnails (`thumbnail_paths`) + Cards / End Screens / Related Short link**, **live Studio Analytics** (`yt_analytics`), **live Comments moderation** (`yt_comments`), **Community Tab publishing** (`yt_community_post`), **true processing-lifecycle wait** (`Upload -> SD Processing -> Checks`, `wait_for_processing: true` default), **calm paced form entry without over-tagging (`5–10` focused tags)**, **Shorts + Videos inventory & schedule slots** (`yt_list_videos`), **instant sibling `.srt`/script reuse**, **Human Creator Thumbnail Engine**, and synced **DeepX Google Flow v1.2.9**.

## Features

- **Channel Creation, Branding Media, & SEO Setup (`yt_status`, `yt_setup_channel`, `yt_playlists`, `yt_channel_profile`)**
  - Creates new YouTube/Brand channels (`create_channel`), audits/configures `/editing/profile` (Name, `@handle`, About Description 125-char hook, Contact Email, **Profile Picture `avatar_path`**, **Banner `banner_path`**, **Video Watermark `watermark_path`**), reads **Feature Eligibility** (`Standard / Intermediate Phone Verification / Advanced`), configures **Country, concise `8–12` Channel Keywords & Upload Defaults (Basic + Advanced Category, Language, Comments)**, and manages topical Series Playlists (`yt_playlists`).
- **Live Studio Growth Operations (`yt_channels`, `yt_list_videos`, `yt_analytics`, `yt_comments`, `yt_community_post`)**
  - Switches channels cleanly via `switch_to`, lists `all` (Videos + Shorts) with views/comments/restrictions/processing/`suggested_next_slots`, reads Studio Analytics, replies/hearts/moderates comments, and publishes Community posts/polls directly in Studio.
- **Natural Pacing & Processing-Aware Uploads (`yt_publish`, `yt_publish_batch`, `yt_update_video`, `yt_check_processing`)**
  - Removes rushed `0.001s` transition overrides, paces `<ytcp-chip>` tags cleanly one-by-one (zero comma-merged or duplicate chips, `replace_tags` cleanup), verifies full multi-line Descriptions (head/middle/length), waits cleanly through `Uploading 100%` → **SD Processing** → **Checks** before Save/Publish (`wait_for_processing: true`, `wait_for_checks: true`), skips invalid Web Studio Short thumbnails, and verifies proofs on `/videos/short` or `/videos/upload`.
- **Fast Video Inspection & Natural SEO Without Over-Tagging (`yt_inspect_media`, `yt_creative_autopilot`, `yt_seo_from_transcript`, `yt_audit_seo`)**
  - Reuses adjacent `.srt`, `.vtt`, `script.txt`, `aistudio_script.txt`, or `LINES.tsv` (`<1s`) before running Whisper (with Hindi Devanagari `small.pt` retry guard), runs cached `<2s` Suggest packaging, generates **5–10 focused tags (`<= 260` chars)** and natural human descriptions without template boilerplate.
- **Human Art-Direction Thumbnail System & DeepX v1.2.9 (`yt_thumbnail_prompt`, `yt_thumbnail_ab_prompts`, `scripts/render_thumbnail.py`, `deepx_yt_generate_thumbnail`, `deepx_generate`)**
  - 11 story archetypes (`realistic`, `documentary`, `anime`, `illustration`), `text_mode: "clean_artwork"` + fast Pillow compositor (`DIN Condensed`/`Impact`/`Baloo 2`, `<1.85 MB`, upward portrait crop bias), aspect-accurate mobile preview grid (`analyze_thumbnail.py`), and dual-mode DeepX Google Flow (`standard` & `agent` + quota fallback).

## Usage

```sh
# Video inspection + sibling .srt/script reuse (or Whisper fallback) + keyframes
python3 youtube-automation/scripts/analyze_video.py "/path/to/video.mp4" --json

# Check -14 LUFS loudness (local render or public YouTube URL)
python3 youtube-automation/scripts/audio_loudness.py "/path/to/video.mp4"

# OpenCV thumbnail diagnostics (dimensions, <2MB, contrast, faces, aspect-accurate mobile previews)
python3 youtube-automation/scripts/analyze_thumbnail.py "/path/to/thumb.jpg"

# Composite <1.85MB bold thumbnail typography onto a frame or studio gradient
python3 youtube-automation/scripts/render_thumbnail.py --video "/path/to/video.mp4" --text "ONE FIX" --aspect 16:9

# Public YouTube video & channel telemetry (YouTube Data API v3 or yt-dlp fallback)
python3 youtube-automation/scripts/fetch_video.py "https://youtube.com/watch?v=VIDEO_ID" --transcript
python3 youtube-automation/scripts/fetch_channel.py "@handle" --recent 25 --top 25
```
