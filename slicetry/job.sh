export HYPERFRAMES_BROWSER_PATH=$(which google-chrome)
CQ_KNOBS='{"block":"astoria","time":"day","item":"pretzel","first":"cab"}' python studio/slice_video.py studio/songs/talk 11 c.json --spec
python -c "import json;d=json.load(open('c.json'));print(d['gags'])"
sed -i 's/"gags": \[[^]]*\]/"gags": ["steal","stickball","hydrant","cab","dutch","train","tank","laundry","couch","awning"]/' c.json
python slicetry/snap.py c.json out/c.png 0,.7,1.8,1.95,2.3,3.0,3.95,4.5,5.95,6.6,7.0,7.9,8.6,9.9,11.9,12.3,12.8,13.9,15,19.8 432
CQ_KNOBS='{"block":"jackson-heights","time":"golden","item":"slice","hook":"noticed"}' python studio/slice_video.py studio/songs/talk 5 a.json --spec
python slicetry/snap.py a.json out/a.png 0,0.5,2.1,4.4,6,8.4,10.4,12.3,15,17.9 432
time CQ_KNOBS='{"block":"jackson-heights","time":"golden","item":"slice","hook":"noticed"}' python studio/slice_video.py studio/songs/talk 5 out/talk_golden.mp4
