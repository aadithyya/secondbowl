#!/usr/bin/env bash
# Build the distributable SecondBowl ZIP.
#
# Usage:  ./tools/package.sh            (run from anywhere; paths are resolved from this script)
# Output: dist/secondbowl-complete-project.zip
#
# Includes the full application source: Django API (apps, migrations, tests), Next.js web
# (routes, components, styles, public assets, e2e scripts + screenshots), design/prototype
# package, documentation and configuration. Excludes build artefacts, dependencies, caches,
# local databases/media, real secrets and OS junk.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${ROOT}/dist"
ZIP="${OUT_DIR}/secondbowl-complete-project.zip"
NAME="secondbowl-complete-project"

command -v zip >/dev/null || { echo "zip is required (install it first)" >&2; exit 1; }
command -v unzip >/dev/null || { echo "unzip is required (install it first)" >&2; exit 1; }

mkdir -p "${OUT_DIR}"
rm -f "${ZIP}"

# Stage a clean copy so the archive names are stable and nothing excluded is ever written.
STAGE="$(mktemp -d)"; trap 'rm -rf "${STAGE}"' EXIT
rsync -a "${ROOT}/" "${STAGE}/${NAME}/" \
  --exclude 'dist/' \
  --exclude 'node_modules/' \
  --exclude '.next/' \
  --exclude 'out/' \
  --exclude '__pycache__/' \
  --exclude '*.py[cod]' \
  --exclude '.pytest_cache/' \
  --exclude '.mypy_cache/' \
  --exclude '.ruff_cache/' \
  --exclude '.venv/' \
  --exclude 'venv/' \
  --exclude 'env/' \
  --exclude '.env' \
  --exclude '*.sqlite3' \
  --exclude '*.db' \
  --exclude '*.log' \
  --exclude '.DS_Store' \
  --exclude 'htmlcov/' \
  --exclude 'coverage/' \
  --exclude '.coverage' \
  --exclude 'staticfiles/' \
  --exclude 'media/' \
  --exclude '*.tsbuildinfo'

( cd "${STAGE}" && zip -r -q "${ZIP}" "${NAME}" )

echo "Wrote ${ZIP}"
echo "Files: $(unzip -Z1 "${ZIP}" | wc -l | tr -d ' ')"
echo "Size:  $(du -h "${ZIP}" | cut -f1)"
unzip -t "${ZIP}" | tail -1
