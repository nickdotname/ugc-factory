(sudo timeout 90 apt-get update -qq && sudo timeout 120 apt-get install -y -qq ffmpeg) >/dev/null 2>&1 || echo "apt is down"
pip install -q -r requirements.txt -r studio/requirements.txt opencv-python-headless soundfile || echo pip trouble
git config --global user.name cq-bot; git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"; mkdir -p out
if git fetch -q --depth 1 origin story-voice-out; then git worktree add -q --detach ../o FETCH_HEAD; else git worktree add -q --detach ../o && (cd ../o && git checkout -q --orphan first && git rm -rfq . ); fi
pub() { cp out/* ../o/ && (cd ../o && git add -A && git commit -qm "$1" && git push -q origin HEAD:refs/heads/story-voice-out); date; }
export CQ_ELEVEN_PAGES=
. ./try_do.sh
