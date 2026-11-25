#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v ffmpeg >/dev/null || { echo 'Install FFmpeg first.'; exit 1; }
command -v ffprobe >/dev/null || { echo 'Install ffprobe first.'; exit 1; }
command -v node >/dev/null || { echo 'Install Node.js 24 first.'; exit 1; }
command -v npm >/dev/null || { echo 'Install npm with Node.js first.'; exit 1; }
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm exec --yes --package=pnpm@11.25.0 -- pnpm install --frozen-lockfile --ignore-scripts
.venv/bin/python scripts/setup_assets.py --fonts --vendor --narration
.venv/bin/python scripts/build_catalog.py
node node_modules/vite/bin/vite.js build --config studio/workbench.vite.ts
.venv/bin/python -m swarag doctor
