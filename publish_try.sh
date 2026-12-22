git config --global user.name cq-bot; git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"
for i in 1 2 3 4 5 6 7 8 9 10; do
  rm -rf "$RUNNER_TEMP/o" && git clone -q --depth 1 --branch anim-try-out "https://x-access-token:$GH_TOKEN@github.com/$GITHUB_REPOSITORY" "$RUNNER_TEMP/o"
  mkdir -p "$RUNNER_TEMP/o/voice" && cp out/* "$RUNNER_TEMP/o/voice/"; (cd "$RUNNER_TEMP/o" && git add -A && git commit -qm "voice samples ($1)" && git push -q origin anim-try-out) && break
  sleep $((RANDOM % 15 + i * 3))
done
