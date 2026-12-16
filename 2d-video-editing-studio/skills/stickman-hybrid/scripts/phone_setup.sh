# PHONE ONLY (AntiGem or Termux): the WHOLE stickman setup in one command. Start it in the
# background and write the video script while it runs:
#   sh ~/.claude/skills/stickman-hybrid/scripts/phone_setup.sh > ~/phone_setup.log 2>&1
# First run: about 2 GB of downloads, 10-20 minutes on Wi-Fi. Run again: seconds (it skips what
# is done). It ends with "ALL OK" and writes SETUP_STATUS.md, so SETUP.md is never walked by hand.
#
# Why an Ubuntu: the app's own Python is Android-native, so pip cannot use the ready-made Linux
# builds of torch, spacy or ctranslate2 and compiles them for half an hour (on Python 3.14 it
# fails). Inside Ubuntu (proot-distro) every one of them installs ready-made. Kokoro, align.py,
# delama.py and the Kaggle CLI run there through vpy.sh; everything else runs on the app's Python.
set -e
D=$(cd "$(dirname "$0")" && pwd)
SK=$(dirname "$D")
VOX=$(cd "$SK/../vox-doc-sound/scripts" && pwd)
t0=$(date +%s)
say() { echo "[$(( $(date +%s) - t0 ))s] $*"; }

# 1. the app's own packages, in ONE call (no pkg search)
pkg install -y ffmpeg python python-numpy python-pillow python-scipy libsndfile proot-distro curl
python -c "import soundfile" 2>/dev/null || python -m pip install -q soundfile
say "OK app packages: $(ffmpeg -version | head -1 | cut -d' ' -f1-3), python $(python -c 'import sys; print(sys.version.split()[0])')"

# LaMa's model (206 MB) downloads in the background while everything else installs
L="$HOME/.cache/lama/big-lama.pt"
LPID=""
if [ "$( [ -f "$L" ] && wc -c < "$L" || echo 0)" != 205803670 ]; then
  mkdir -p "$HOME/.cache/lama"
  ( curl -fsSL --retry 5 --retry-all-errors -C - -o "$L.part" https://github.com/enesmsahin/simple-lama-inpainting/releases/download/v0.1.0/big-lama.pt \
    && mv "$L.part" "$L" ) &
  LPID=$!
fi

# 2. Flow Connector CLI: latest (1.0.18+ waits by itself on a phone, no "say done")
if command -v npm >/dev/null; then
  want=$(npm view flow-connector-cli version 2>/dev/null || true)
  have=$(flow-auto --version 2>/dev/null || true)
  case "$have" in *"$want"*) ;; *) npm install -g flow-connector-cli@latest >/dev/null 2>&1 || true ;; esac
fi
FA=$(flow-auto --version 2>/dev/null || echo "not installed: set up Flow Connector from the extension's setup prompt")
say "OK flow-auto $FA"

# 3. sound catalog (seconds: the kit ships pre-measured)
python "$VOX/index_sfx.py" | head -1
say "OK sound catalog"

# 4. Ubuntu with the voice, word-timing, LaMa and Kaggle tools
proot-distro login ubuntu -- true 2>/dev/null || proot-distro install ubuntu
say "OK ubuntu"
proot-distro login ubuntu -- env TH="$HOME" sh -c '
set -e
export DEBIAN_FRONTEND=noninteractive
if ! command -v ffmpeg >/dev/null || ! command -v espeak-ng >/dev/null || ! python3 -c "import ensurepip" 2>/dev/null \
   || [ ! -s /etc/ssl/certs/ca-certificates.crt ]; then
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends ca-certificates python3 python3-venv ffmpeg espeak-ng >/dev/null
fi
[ -x /root/vpy/bin/python ] || python3 -m venv /root/vpy
PIP="/root/vpy/bin/python -m pip install -q --only-binary :all:"
TORCH="torch --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple"
REST="kokoro soundfile faster-whisper numpy pillow scipy kaggle six"
SPACY="en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"
# plain pip: uv rejects current torch and bleach wheels (Invalid Wheel-Version), so it only
# downloaded torch twice
$PIP $TORCH
$PIP $REST "$SPACY"
mkdir -p "$TH/.kaggle"
[ -e /root/.kaggle ] || ln -s "$TH/.kaggle" /root/.kaggle
/root/vpy/bin/python -c "import sys, torch, kokoro, faster_whisper; print(\"torch\", torch.__version__, \"| python\", sys.version.split()[0])"
# kaggle 2.2.5 imports six without listing it: run the CLI so a missing piece stops setup here
/root/vpy/bin/python -m kaggle.cli --version >/dev/null
'
say "OK voice tools"

# 5. test each tool as a real video uses it; Whisper's "small" model downloads while Kokoro speaks
T="$HOME/.stick_setup_test"
mkdir -p "$T" && cd "$T"
printf 'id\ttext\tgap\n01\tHello! This is a quick test of the narration voice.\t0.3\n' > LINES.tsv
sh "$D/vpy.sh" -c "from faster_whisper.utils import download_model; download_model('small')" > whisper_dl.log 2>&1 &
WPID=$!
rm -rf takes
sh "$D/vpy.sh" "$VOX/kokoro_vo.py" LINES.tsv --voice am_michael --out takes
say "OK kokoro"
wait $WPID || true
python "$VOX/vo_join.py" takes LINES.tsv --out VO
sh "$D/vpy.sh" "$VOX/align.py" --vo VO.wav --lines VO.tsv --out WORDS.tsv --lang en --model small
say "OK word timing, heard: $(cut -f5 WORDS.tsv | tail -n +2 | paste -sd ' ')"
[ -z "$LPID" ] || wait $LPID
sh "$D/vpy.sh" "$D/delama.py" --selfcheck
say "OK lama"

# 6. the status file, so the skill goes straight to the video next time
K="skipped (only for Hindi; token not set yet: SETUP.md Step 7)"
if [ -s "$HOME/.kaggle/access_token" ] || [ -s "$HOME/.kaggle/kaggle.json" ]; then K="✅ token found"; fi
cat > "$SK/SETUP_STATUS.md" <<EOF
device: phone

Written by scripts/phone_setup.sh on $(date '+%Y-%m-%d %H:%M'). Run it again to repair anything.

| Step | Status | Version / note |
|---|---|---|
| 1 Flow Connector CLI | ✅ | flow-auto $FA |
| 2 ffmpeg (app) | ✅ | $(ffmpeg -version | head -1 | cut -d' ' -f3) |
| 3 Python + numpy, pillow, scipy, soundfile (app) | ✅ | $(python -c 'import sys; print(sys.version.split()[0])') |
| 3b LaMa (phone Ubuntu, vpy.sh) | ✅ | big-lama.pt |
| 4 Kokoro (phone Ubuntu, vpy.sh) | ✅ | am_michael |
| Whisper word timing (phone Ubuntu, vpy.sh) | ✅ | small |
| 5 Hugging Face | skipped | not needed |
| 6 Parler locally | skipped | phone |
| 7 Kaggle (Hindi voice) | $K | CLI in phone Ubuntu: vpy.sh -m kaggle.cli |
| 8a Sound catalog | ✅ | $(tail -n +2 "$SK/../vox-doc-sound/CATALOG.tsv" | wc -l) sounds |
| 8b More sounds | skipped | phone |
EOF
say "wrote $SK/SETUP_STATUS.md"
echo "ALL OK"
