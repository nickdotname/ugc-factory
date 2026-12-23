export HYPERFRAMES_BROWSER_PATH=$(which google-chrome)
CQ_KNOBS='{"block":"fordham","time":"dusk","item":"bagel","first":"cab"}' python studio/slice_video.py studio/songs/fixation 21 d.json --spec
python slicetry/snap.py d.json out/d.png $(seq -s, 0 1.13 23) 324
CQ_KNOBS='{"block":"jackson-heights","time":"golden","item":"slice","hook":"noticed"}' python studio/slice_video.py studio/songs/talk 5 a.json --spec
python slicetry/snap.py a.json out/a.png 0,3.6,4.9,5.2,5.5,9.0,9.3,9.6,14.9,15.2,16.2,16.5,18.9,19.1,19.3,19.5,20.5,21.8 324
CQ_KNOBS='{"block":"east-village","time":"snow","item":"bagel"}' python studio/slice_video.py studio/songs/talk 6 b.json --spec
python slicetry/snap.py b.json out/b.png 0,4.9,5.3,9.0,9.4,10,10.4,10.8,11.9,12.8,14,14.9,15.3,18.9,19.3 324
