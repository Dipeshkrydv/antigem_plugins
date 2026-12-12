---
name: youtube-upload-rules
description: Fixed 7-step YouTube Upload Rulebook & Plain-Language User Prompting Contract (v3.2.0): exact pre-upload verification, calm Studio pacing, anti-over-tagging (5–10 tags), A/B Test & Compare thumbnails, Cards/End Screens/Related Short link, full Upload -> SD Processing -> Checks waiting, and friendly user_message / needs_user_input handling whenever something is needed from the user.
---

# YouTube Upload Rulebook & User Prompting Contract (v3.2.0)

> Follow this exact 7-step rulebook on every YouTube video or Short upload. Never improvise or skip processing checks, never over-tag, and whenever user input or account action is required, stop retrying and tell the user clearly in plain language.

---

## 1. The Fixed 7-Step YouTube Upload Rulebook

1. **Step 1 — Account & Channel Gate (`yt_status`)**
   - Always start with `yt_status` to check `logged_in`, `channel_connected`, `channel_confirmed`, and `channel_profile`.
   - Never assume which channel is signed in. Ask once to confirm the active channel (`confirm_channel: true`), or switch channels via `yt_channels { switch_to }`.
   - If the user has no channel yet (`CHANNEL_NOT_CONNECTED`), offer to create one cleanly with `yt_setup_channel { action: "create_channel", channel_name, handle }`.

2. **Step 2 — Verify Channel Readiness & Feature Limits (`yt_setup_channel { action: "inspect" }`)**
   - Check Feature Eligibility before uploading custom `16:9` thumbnails or videos longer than `15` minutes:
     - **Standard Features**: Basic uploads (`<= 15m`), playlists.
     - **Intermediate Features (Phone Verification required)**: Custom thumbnails on long-form videos, videos `> 15` minutes, live streaming.
     - **Advanced Features**: Pinning external links in descriptions, higher daily upload caps.
   - Keep channel SEO healthy (`8–12` focused Channel Keywords `<= 250` chars, strong `125`-char About hook, safe `PRIVATE` default visibility).

3. **Step 3 — Fast Media & Caption Inspection (`yt_inspect_media`)**
   - Provide `video_path` explicitly (or confirm the resolved local file).
   - `yt_inspect_media` automatically reads sibling `*.srt`, `*.vtt`, `script.txt`, `aistudio_script.txt`, or `LINES.tsv` before falling back to Whisper.
   - Detect `is_short_inferred` (`9:16` vertical `<= 180s`) vs standard landscape (`16:9`) so packaging, chapters, and thumbnail rules match the real format.

4. **Step 4 — Natural SEO Packaging Without Over-Tagging (`yt_creative_autopilot`, `yt_audit_seo`)**
   - **Tags Rule**: Use **`5` to `10` focused, high-signal multi-word phrases + channel/topic tags (`<= 260` chars total)**. Never stuff `20–30` fragmented or single filler words.
   - **Title & Description Rule**:
     - Mobile-safe hook title (`<= 58` chars Shorts / `<= 60` chars videos).
     - Natural human creator prose that matches the real story/topic — never chop mid-sentence narration into mechanical bullets or add chapter timestamps (`00:00`) to Shorts.
   - Run `yt_audit_seo` when preparing custom metadata to verify `clean_score` and tag hygiene.

5. **Step 5 — Thumbnail Format Discipline (`deepx_yt_generate_thumbnail`, `scripts/render_thumbnail.py`)**
   - **Standard Videos (`16:9`)**: Use custom `< 2 MB` (`< 1.85 MB` target) `1280x720` thumbnails verified at mobile sizes (`scripts/analyze_thumbnail.py`). Generate art via DeepX Google Flow (`standard` or `agent` mode), never external MeiGen generators.
   - **YouTube Shorts (`9:16`)**: Web Studio blocks manual Short thumbnail uploads (`unavailable_in_studio`), so skip custom thumbnail prompts by default unless the user explicitly asks (`ask_short_thumbnail: false`).

6. **Step 6 — Single-Round User Confirmation Before `yt_publish`**
   - Present all missing choices in **one** clean `ask_question` card (never multiple back-to-back interrogation messages):
     - Publishing timing / visibility (`PRIVATE` default safe, `UNLISTED`, `PUBLIC`, `SCHEDULE`, or `DRAFT`)
     - Long-form thumbnail choice (if not already set)
     - Audience & disclosure (`made_for_kids`, `altered_content`)
     - Exact Title, Tags (`5–10`), Category, Language, and Description preview (`seo_approved: true`)

7. **Step 7 — Calm Studio Form Entry, Real Processing Wait & Proof (`yt_publish`, `yt_publish_status`)**
   - Studio form entry verifies full multi-line Descriptions (head, middle, length) and clean single `<ytcp-chip>` Tags (`replace_tags` clears noisy tags on updates).
   - **Wait for Processing & Checks (`wait_for_processing: true`, `wait_for_checks: true`, `publish_while_processing: false`)**:
     - Never finish at `Uploading 100%` or blindly force `"Publish anyway"`.
     - Wait calmly until YouTube finishes **Transfer 100% -> SD Processing -> Copyright/Suitability Checks**, polling with `yt_publish_status { job_id, wait_seconds: 50 }` until `finished: true`.
     - Always display the returned Studio proof screenshot (`show_user`) and live `video_url` in the final reply.

---

## 2. When Anything Is Required From the User (`needs_user_input: true`)

Whenever any tool returns `needs_user_input: true` (or an `action_required` state):
1. **STOP retrying automatically.** Do not call the failing tool again in a loop.
2. **Do not dump raw JSON or internal code traces.** Read `user_message` (and `ask_user` if provided) and explain clearly in friendly plain language what the user needs to do or confirm:

| `action_required` | What To Tell the User Simply |
|---|---|
| `LOGIN_REQUIRED` | Ask them to sign in to Google / YouTube Studio in the open AntiGem browser tab, then reply to continue. |
| `CHANNEL_NOT_CONNECTED` | Tell them no YouTube channel exists on that Google account yet; ask whether to create one (`yt_setup_channel`) or switch Google accounts. |
| `CHANNEL_CONFIRMATION_REQUIRED` | Show the detected channel name / `@handle` and ask them to confirm uploading to it (`yt_status { confirm_channel: true }`). |
| `CHANNEL_BLOCKED_BY_USER` / `CHANNEL_DRIFT` | Explain clearly that the open channel is either in their blocked safety list or switched mid-run, and ask them to switch back/confirm. |
| `USER_PAUSED_LOCK` / `USER_UNLOCKED_LOCK` | Tell them they paused or unlocked the YouTube Studio automation controls on screen, and ask if they want to resume. |
| `PHONE_VERIFICATION_REQUIRED` | Explain clearly that YouTube requires one-time phone verification (**Intermediate Features** in Studio `Settings -> Channel -> Feature eligibility`) for custom thumbnails or videos longer than 15 minutes (or ask if they want to proceed without a custom thumbnail). |
| `FILE_NOT_FOUND` / `MEDIA_PATH_MISSING` / `VIDEO_PATH_REQUIRED` | Tell them which file path is missing or could not be found on disk, and ask for the valid path. |
| `THUMBNAIL_TOO_LARGE` | Explain the thumbnail is over YouTube's 2 MB limit, and offer auto-compression or a smaller file. |
| `INVALID_SCHEDULE_TIME` | Ask for a valid future publish date & time at least 5 minutes ahead (or Private/Unlisted/Public). |
| `TITLE_REQUIRED` / `CHANNEL_NAME_REQUIRED` / `PLAYLIST_TITLE_REQUIRED` | Ask simply for the missing video title, new channel name, or playlist title. |
| `VIDEO_ID_REQUIRED` / `UPDATE_FIELDS_REQUIRED` / `STUDIO_EDIT_LOAD_FAILED` | Ask which video URL/ID to edit, or which fields (title, description, tags, thumbnail, subtitles, visibility, schedule, playlists) should be updated. |
| `VIDEO_ALREADY_PUBLIC` | Explain clearly that the video is already Public so scheduling it would unpublish it until the scheduled date. |
| `INVALID_BATCH_TIMING` / `BATCH_ITEMS_REQUIRED` | Ask cleanly for the list of videos and valid publishing mode/timing (`private`, `unlisted`, `draft`, `now`, `exact`, or `gap`). |
| `POST_TEXT_REQUIRED` / `COMMENT_REPLY_REQUIRED` / `COMMENT_NOT_FOUND` | Ask simply for the Community Post text, reply text, or matching comment/viewer name. |
| `DAILY_QUOTA_REACHED` / `YOUTUBE_DAILY_LIMIT_REACHED` | Explain clearly whether their local Safety Governor daily cap or YouTube's own account daily cap was reached, and ask how to proceed. |
| `COOLDOWN_ACTIVE` | Tell them how many seconds remain in the upload gap cooldown and ask whether to wait or skip cooldown. |
| `DUPLICATE_UPLOAD_BLOCKED` | Tell them this video/title matches a previous upload (include link if given) and ask if they want to upload a new copy anyway. |
| `CHECKS_WARNING_HALTED` | Explain clearly what Studio Checks flagged (the draft stays saved) and ask whether to save as Private or publish anyway. |
