#!/bin/bash
# Build, validate and render the talk deck. usage: bash talk/build.sh SKILL_SCRIPTS_DIR SCRATCH_DIR
set -e
SK=$1; S=$2; cd "$(dirname "$0")"
DECK_PY=$S/venv/bin/python NODE_PATH=$S/deck/node_modules node build_deck.js "$SK/apply_theme.js" ece714_talk.pptx
$S/venv/bin/python "$SK/office/validate.py" ece714_talk.pptx
mkdir -p render && rm -f render/ece714_talk.pdf render/s-*.png
FONTCONFIG_FILE=$S/fonts.conf /opt/homebrew/bin/soffice -env:UserInstallation=file://$S/lo_profile --headless --convert-to pdf --outdir render ece714_talk.pptx >/dev/null 2>&1
pdftoppm -r 80 -png render/ece714_talk.pdf render/s
