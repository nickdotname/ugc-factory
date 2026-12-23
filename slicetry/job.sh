export HYPERFRAMES_BROWSER_PATH=$(which google-chrome)
CQ_KNOBS='{"block":"fordham","time":"dusk","item":"bagel","first":"cab"}' python studio/slice_video.py studio/songs/fixation 21 d.json --spec
python slicetry/snap.py d.json out/d.png 4.9,5.3,9.2,15.2,18.9,19.2,19.5 324
rm -f out/a.png out/b.png out/c.png
CQ_KNOBS='{"block":"fordham","time":"dusk","item":"bagel","first":"cab","hook":"noticed"}' timeout 1080 python studio/slice_video.py studio/songs/fixation 21 out/bronx_dusk_bagel.mp4
CQ_KNOBS='{"block":"jackson-heights","time":"golden","item":"slice","hook":"noticed"}' timeout 1000 python studio/slice_video.py studio/songs/talk 5 out/queens_golden_slice.mp4
