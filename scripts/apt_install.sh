#!/usr/bin/env bash
# Install system packages on a GitHub runner without ever hanging the job.
#
#     bash scripts/apt_install.sh ffmpeg libsndfile1
#
# apt on the hosted runners sometimes stalls for an hour (a dead mirror, or the man-page index being
# rebuilt), and a stalled install step held a nightly studio run and three render jobs on 2026-11-24.
# Each try gets a few minutes; a stalled try is killed and started again, three times in all.
# A mirror that half-answers lets `apt-get update` exit 0 with a partial index, and the install then fails with
# "Unable to locate package" (render jobs on 2026-12-08 and 12-09), so each retry starts from an empty index after
# a longer wait.
# With APT_CACHE_DIR set (.github/actions/apt) the .deb files are kept there: a later job installs from them without
# touching a mirror, and falls back to the mirrors when that does not work.
set -u
[ "$#" -gt 0 ] || { echo "usage: apt_install.sh PACKAGE..."; exit 2; }
OPTS="-o Acquire::Retries=3 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 -o DPkg::Lock::Timeout=60"
installed() { for p in "$@"; do dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q "ok installed" || return 1; done; }
sudo rm -f /var/lib/man-db/auto-update            # no man-page index rebuild after every install
debs="${APT_CACHE_DIR:-}"; debs="${debs/#\~/$HOME}"; keep=""
if [ -n "$debs" ]; then
  if ls "$debs"/*.deb >/dev/null 2>&1; then
    # dpkg, not apt-get: without package lists apt refuses the files ("Unable to fetch some archives"). The set is the
    # one apt chose for this very image (the cache key), so dpkg has everything it needs.
    if sudo DEBIAN_FRONTEND=noninteractive timeout -k 10 180 dpkg -i "$debs"/*.deb >/dev/null \
       && installed "$@"; then
      echo "installed from the cache: $*"; exit 0
    fi
    echo "::warning::the cached packages did not install; asking the mirrors"
    sudo dpkg --configure -a >/dev/null 2>&1
  fi
  mkdir -p "$debs"; keep="-o APT::Keep-Downloaded-Packages=true"
  sudo rm -f /var/cache/apt/archives/*.deb
fi
for try in 1 2 3; do
  if sudo timeout -k 10 150 apt-get $OPTS update -qq \
     && sudo DEBIAN_FRONTEND=noninteractive timeout -k 10 360 apt-get $OPTS $keep install -y -qq "$@"; then
    [ -z "$debs" ] || cp /var/cache/apt/archives/*.deb "$debs"/ 2>/dev/null || true
    exit 0
  fi
  echo "::warning::apt try $try failed or timed out; trying again"
  sudo pkill -9 -x apt-get 2>/dev/null; sudo pkill -9 -x dpkg 2>/dev/null
  sudo dpkg --configure -a >/dev/null 2>&1
  sudo rm -rf /var/lib/apt/lists/* 2>/dev/null   # start the next try from a fresh index
  [ "$try" -lt 3 ] && sleep $((try * 30))   # a mirror blip usually clears within a minute
done
echo "::error::could not install: $*"
exit 1
