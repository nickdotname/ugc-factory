S=songs/subway-maintenance; cd studio; nproc
F=0,.3,.7,1.3,1.9,2.4,3.1,3.7,4.4,5.2,5.7,6.2,6.8,7.4,8.0,8.6,9.2,9.7,10.2,10.7,11.4,12.1,13.0,14.8
k() { echo "{\"mat\":\"$1\",\"deck\":\"$2\",\"world\":\"$3\",\"camera\":\"$4\"}"; }
s=$(date +%s); CQ_KNOBS="$(k vinyl 0 street sweeping)" python lyricmat_video.py $S 3 ../out/vinyl.mp4 2>&1 | tail -4; echo "vinyl film $(( $(date +%s) - s )) s"
CQ_KNOBS="$(k chalk 3 sea low)" python lyricmat_video.py $S 11 x --ss .5 --frames $F --sheet ../out/chalk.png 2>&1 | tail -3
CQ_KNOBS="$(k balloon 5 planet crane)" python lyricmat_video.py $S 21 x --ss .5 --frames $F --sheet ../out/balloon.png 2>&1 | tail -3
CQ_KNOBS="$(k stitch 1 planet crane)" python lyricmat_video.py $S 22 x --ss .5 --frames $F --sheet ../out/stitch.png 2>&1 | tail -3
CQ_KNOBS="$(k sushi 2 garden handheld)" python lyricmat_video.py $S 33 x --ss .5 --frames $F --sheet ../out/sushi.png 2>&1 | tail -3
