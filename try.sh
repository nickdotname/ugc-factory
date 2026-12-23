v(){ a=$(date +%s); CQ_KNOBS="$1" CQ_WINDOW=$3 timeout 1000 python studio/songcity_video.py studio/songs/$2 $5 out/$4.mp4; echo "$4 seconds $(( $(date +%s) - a ))"; }
rm -f out/*.jpg
v '{"sky":"night","lap":"left","ask":"track"}' talk 66,86 songcity_talk_night 3
v '{"sky":"gold","lap":"right","ask":"song"}' hair-of-the-dog 60,80 songcity_hair_gold 3
