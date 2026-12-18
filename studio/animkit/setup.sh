#!/usr/bin/env bash
# One-time setup for the vendored animation templates: three.js + fonts into kit/node_modules, GSAP into kit/vendor.
# HyperFrames (the renderer) is fetched by npx on first use; it drives the system Chrome (HYPERFRAMES_BROWSER_PATH).
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/kit"
cd "$KIT"
[ -d node_modules/three ] || PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm install --silent --no-audit --no-fund
if [ ! -s vendor/gsap.min.js ]; then
  mkdir -p vendor && T=$(mktemp -d) && (cd "$T" && npm pack gsap@3.12.5 --silent >/dev/null && tar xzf gsap-3.12.5.tgz) && cp "$T/package/dist/gsap.min.js" vendor/ && rm -rf "$T"
fi
npx --yes hyperframes@0.8.34 --version >/dev/null 2>&1 || true
