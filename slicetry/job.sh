export HYPERFRAMES_BROWSER_PATH=$(which google-chrome); nproc
G='{"block":"jackson-heights","time":"golden","item":"slice","hook":"noticed"}'; D='{"block":"fordham","time":"dusk","item":"bagel","first":"cab","hook":"noticed"}'
CQ_KNOBS=$G python studio/slice_video.py studio/songs/talk 5 a.json --spec; python slicetry/snap.py a.json; export CQ_WORKERS=$(cat /tmp/best); echo using $CQ_WORKERS
time CQ_KNOBS=$D timeout 1500 python studio/slice_video.py studio/songs/fixation 21 out/bronx_dusk_bagel.mp4
[ $SECONDS -lt 1050 ] && time CQ_KNOBS=$G timeout 1140 python studio/slice_video.py studio/songs/talk 5 out/queens_golden_slice.mp4
true
