python -V; ls studio/lofi/cache studio/lofi/inbox 2>&1 | head -3
V="python -W ignore studio/bandworlds_video.py"; export CQ_DICE='{"words": {"none": 0, "sung": 1}, "take": {"dance": 1, "film": 1}}'
time env CQ_KNOBS='{"take":"film","opens":"oil","pal":"0","walk":"sway"}' CQ_WINDOW=73.7,85.7 $V studio/songs/wont-be-the-same-again 5 out/paris.mp4
time env CQ_KNOBS='{"take":"film","opens":"glass","pal":"2","walk":"orbit"}' CQ_WINDOW=85.7,99 $V studio/songs/wont-be-the-same-again 7 out/plaza.mp4
time env CQ_KNOBS='{"take":"dance","opens":"thread","pal":"0","walk":"push","drop":"middle"}' CQ_WINDOW=98,110 $V studio/songs/fixation 5 out/dance.mp4
echo "== dice only"; for s in 1 2 3 4 5 6; do CQ_WINDOW=70,90 $V studio/songs/wont-be-the-same-again $s /tmp/x.png --frames 0 | head -1 | grep -oE "'take': '[a-z]+'|'words': '[a-z]+'" | tr '\n' ' '; echo; done
