export CQ_LYRICS_DRAFT=1; V="python -W ignore studio/bandworlds_video.py"; ls studio/lofi/cache 2>&1
time env CQ_KNOBS='{"take":"film","words":"sung","opens":"oil","pal":"0","walk":"sway"}' CQ_WINDOW=73.7,85.7 $V studio/songs/wont-be-the-same-again 5 out/paris.mp4
time env CQ_KNOBS='{"take":"film","words":"sung","opens":"glass","pal":"2","walk":"orbit"}' CQ_WINDOW=85.7,99 $V studio/songs/wont-be-the-same-again 7 out/plaza.mp4
time env CQ_KNOBS='{"take":"dance","words":"sung","opens":"thread","pal":"0","walk":"push","drop":"middle"}' CQ_WINDOW=98,110 $V studio/songs/fixation 5 out/dance.mp4
echo "== as the night would, nothing confirmed"; env -u CQ_LYRICS_DRAFT CQ_DICE='{"words": {"none": 1, "sung": 0}, "take": {"dance": 1, "film": 0}}' CQ_KNOBS='{"words":"sung","take":"film"}' CQ_WINDOW=80,95 $V studio/songs/wont-be-the-same-again 3 out/night.png --frames 0
env -u CQ_LYRICS_DRAFT CQ_KNOBS='{"words":"sung","take":"film"}' CQ_WINDOW=73.7,85 $V studio/songs/wont-be-the-same-again 3 out/unconfirmed.png --frames 10
