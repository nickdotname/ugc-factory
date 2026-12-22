# out/* -> branch anim-try-out, folder $1
git config --global user.name cq-bot; git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
  rm -rf "$RUNNER_TEMP/o" && git clone -q --depth 1 --filter=blob:none --sparse --branch anim-try-out "https://x-access-token:$GH_TOKEN@github.com/$GITHUB_REPOSITORY" "$RUNNER_TEMP/o" && (cd "$RUNNER_TEMP/o" && git sparse-checkout set "$1")
  mkdir -p "$RUNNER_TEMP/o/$1" && cp out/* "$RUNNER_TEMP/o/$1/"; (cd "$RUNNER_TEMP/o" && git add "$1" && git commit -qm "$1 samples" && git push -q origin anim-try-out) && exit 0
  sleep $((RANDOM % 20 + i * 4))
done; exit 1
