# PHONE ONLY: run a Python script in the phone's Ubuntu (made by phone_setup.sh), where Kokoro,
# faster-whisper, LaMa and the Kaggle CLI are installed. Same folder, same file paths as outside.
#   sh ~/.claude/skills/stickman-hybrid/scripts/vpy.sh ~/.claude/skills/vox-doc-sound/scripts/kokoro_vo.py LINES.tsv --voice am_michael
#   sh ~/.claude/skills/stickman-hybrid/scripts/vpy.sh -m kaggle.cli kernels list --mine
exec proot-distro login ubuntu --shared-tmp --work-dir "$PWD" -- \
  env LAMA_MODEL="$HOME/.cache/lama/big-lama.pt" /root/vpy/bin/python "$@"
