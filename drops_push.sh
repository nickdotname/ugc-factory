git config --global user.name cq-bot; git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"
U=$(git config remote.origin.url); H=$(git config --get http.https://github.com/.extraheader); D="$RUNNER_TEMP/push"
rm -rf "$D"; git -c http.extraheader="$H" clone -q --depth 1 --branch drops-out "$U" "$D" 2>/dev/null || { mkdir -p "$D"; (cd "$D" && git init -q -b drops-out && git remote add origin "$U"); }
cp -r out/* "$D/" && cd "$D" && git add -A && git commit -qm "drops progress" && git -c http.extraheader="$H" push -q origin drops-out
