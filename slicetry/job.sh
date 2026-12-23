export HYPERFRAMES_BROWSER_PATH=$(which google-chrome)
CQ_KNOBS='{"block":"jackson-heights","time":"golden","item":"slice"}' python studio/slice_video.py studio/songs/talk 5 a.json --spec
python slicetry/snap.py a.json out/a.png 0,0.5,1.0,1.6,2.1,3.2,4.1,4.6,5.95,6.4,7.9,8.8,9.9,10.8,11.9,12.4,13.9,14.6,15.9,16.5,17.8,18.6,19.8,20.4,22.2 432
CQ_KNOBS='{"block":"east-village","time":"snow","item":"bagel"}' python studio/slice_video.py studio/songs/talk 6 b.json --spec
python slicetry/snap.py b.json out/b.png 0,1,2.1,4.1,5.95,7.9,10.4,12.4,16,18 432
