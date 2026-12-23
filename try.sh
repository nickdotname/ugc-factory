S=songs/subway-maintenance; cd studio; nproc
F=0,.7,1.3,2.2,3.1,4.4,5.2,6.2,7.1,8.3,9.2,9.9,10.7,12.1,13.0,14.8
for m in vinyl sushi xray stitch balloon chalk lava circuit felt; do
  s=$(date +%s); CQ_KNOBS="{\"mat\":\"$m\",\"deck\":\"0\",\"world\":\"street\",\"camera\":\"sweeping\"}" python lyricmat_video.py $S 3 x --ss .5 --frames $F --sheet ../out/$m.png 2>&1 | tail -4; echo "$m $(( $(date +%s) - s )) s"
done
