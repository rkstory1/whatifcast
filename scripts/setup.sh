#!/bin/bash
# whatifcast setup.
#   setup.sh check       what is installed and what is missing (changes nothing)
#   setup.sh install     installs what is missing: Blender, ffmpeg, a Python environment, the Poppins font
#   setup.sh new NAME    a new project from the starter template
#   setup.sh demo        copies the demo story (voices included, no credits), stills of the first 30 shots (about 2 minutes)
#   setup.sh demo all    every shot of the demo (about 12 minutes on a recent Mac: about 400 Blender plates)
# Shared installs live in ~/.whatifcast. Projects live in $WHATIFCAST_HOME (default ~/whatifcast-videos).
set -e
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
HOME_DIR="${WHATIFCAST_HOME:-$HOME/whatifcast-videos}"
SHARED="$HOME/.whatifcast"; VENV="$SHARED/venv"; FONTS="$SHARED/fonts"
ok() { printf "  OK       %s\n" "$1"; }
no() { printf "  MISSING  %s\n" "$1"; MISSING=1; }
have() { command -v "$1" >/dev/null 2>&1; }
blender_bin() {
  for b in "${BLENDER:-}" /Applications/Blender.app/Contents/MacOS/Blender "$HOME/Applications/Blender.app/Contents/MacOS/Blender" "$(command -v blender 2>/dev/null)"; do
    [ -n "$b" ] && [ -x "$b" ] && { echo "$b"; return; }
  done
}
pybin() {
  for p in python3.12 python3.11 python3.13 python3.10 python3; do
    if have $p && $p -c 'import sys; exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then echo $p; return; fi
  done
}
check() {
  MISSING=0; echo "whatifcast check"
  [ -n "$(blender_bin)" ] && ok "Blender ($(blender_bin))" || no "Blender 4.2 or newer (https://www.blender.org/download/)"
  have ffmpeg && ok "ffmpeg" || no "ffmpeg"
  [ -x "$VENV/bin/python" ] && "$VENV/bin/python" -c "import numpy, PIL, skia, cv2, faster_whisper" 2>/dev/null && ok "Python packages" || no "Python packages in $VENV"
  [ -s "$FONTS/Poppins-ExtraBold.ttf" ] || [ -s "$HOME/Library/Fonts/Poppins-ExtraBold.ttf" ] && ok "Poppins font (OFL)" || no "Poppins font"
  echo "  projects: $HOME_DIR"
  [ "$MISSING" = 0 ] && echo "Everything is ready." || echo "Run: setup.sh install"
}
install() {
  if [ -z "$(pybin)" ] || ! have ffmpeg; then
    have brew || { echo "Install Homebrew (https://brew.sh) first, or install ffmpeg and Python 3.12 yourself."; exit 1; }
    have ffmpeg || brew install ffmpeg
    [ -n "$(pybin)" ] || brew install python@3.12
  fi
  [ -n "$(blender_bin)" ] || { have brew && brew install --cask blender; } || { echo "Install Blender from https://www.blender.org/download/ and run this again."; exit 1; }
  [ -x "$VENV/bin/python" ] || $(pybin) -m venv "$VENV"
  "$VENV/bin/python" -m pip install -q --upgrade pip
  "$VENV/bin/python" -m pip install -q numpy pillow skia-python opencv-python-headless faster-whisper
  mkdir -p "$FONTS"
  for w in SemiBold Bold ExtraBold; do
    [ -s "$FONTS/Poppins-$w.ttf" ] || curl -fsSL -o "$FONTS/Poppins-$w.ttf" "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-$w.ttf"
  done
  check
}
new() {
  [ -n "$1" ] || { echo "usage: setup.sh new short-name"; exit 1; }
  D="$HOME_DIR/$1"; [ -e "$D" ] && { echo "$D already exists"; exit 1; }
  mkdir -p "$D/voice/orig" "$D/voice/raw"
  cp -R "${2:-$SKILL/templates/project}/." "$D/"
  echo "$D"
}
demo() {
  D="$HOME_DIR/demo-extra-hour"; [ -e "$D" ] || new demo-extra-hour "$SKILL/examples/extra-hour" >/dev/null
  cd "$D"
  "$VENV/bin/python" "$SKILL/scripts/voice.py" --prep
  "$VENV/bin/python" "$SKILL/scripts/voice.py" >/dev/null
  if [ "$1" = all ]; then
    echo "Rendering every plate and still: about 12 minutes."
    "$VENV/bin/python" "$SKILL/engine/render.py" . stills
  else
    echo "Rendering the first 30 shots: about 2 minutes. 'setup.sh demo all' does all of them (about 12 minutes)."
    "$VENV/bin/python" "$SKILL/engine/render.py" . stills --shots 0-29
  fi
  echo "open $D/sheets"
}
case "$1" in check) check;; install) install;; new) new "$2";; demo) demo "$2";; *) sed -n '2,8p' "$0";; esac
