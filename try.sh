S=songs/subway-maintenance; cd studio; nproc
k() { echo "{\"mat\":\"$1\",\"deck\":\"$2\",\"world\":\"$3\",\"camera\":\"$4\"}"; }
f() { s=$(date +%s); CQ_KNOBS="$(k $1 $2 $3 $4)" python lyricmat_video.py $S $5 ../out/$1.mp4 2>&1 | tail -3; echo "$1 film $(( $(date +%s) - s )) s"; }
F=0,.3,.7,1.3,1.9,2.4,3.1,3.7,4.4,5.2,5.7,6.2,6.8,7.4,8.0,8.6,9.2,9.7,10.2,10.7,11.4,12.1,13.0,14.8
for x in "lava 4 sky low 41" "xray 2 stage sweeping 42" "circuit 1 garden handheld 43" "felt 3 sea crane 44"; do set -- $x; CQ_KNOBS="$(k $1 $2 $3 $4)" python lyricmat_video.py $S $5 x --ss .4 --frames $F --sheet ../out/$1.png 2>&1 | tail -2; done
f stitch 1 planet crane 22
f sushi 2 garden handheld 33
