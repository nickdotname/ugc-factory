export HYPERFRAMES_BROWSER_PATH=$(which google-chrome)
G='{"block":"jackson-heights","time":"golden","item":"slice","hook":"noticed"}'; D='{"block":"fordham","time":"dusk","item":"bagel","first":"cab","hook":"noticed"}'
CQ_KNOBS=$G python studio/slice_video.py studio/songs/talk 5 a.json --spec
python slicetry/snap.py a.json out/a.png 1,5,8,9.4,12.4,15.1,19.2 324
time CQ_KNOBS=$G timeout 1080 python studio/slice_video.py studio/songs/talk 5 out/queens_golden_slice.mp4
time CQ_KNOBS=$D timeout 1080 python studio/slice_video.py studio/songs/fixation 21 out/bronx_dusk_bagel.mp4
