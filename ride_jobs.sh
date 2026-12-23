mkdir -p out
r(){ echo "== $1 $2"; time CQ_KNOBS="{\"script\":\"$2\",\"look\":\"$3\"}" CQ_WINDOW=$5 CQ_PRESET=medium python studio/ride_$1_video.py studio/songs/$4 $6 out/$2.mp4; }
r him him1 gold talk 54,70 5
r date date1 violet fixation 87,103 5
r her her1 peach silver-and-gold 76,92 5
r college college3 dusk hair-of-the-dog 80,96 5
for p in him date her college; do python ride_sheets.py $p; done
