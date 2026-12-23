v(){ a=$(date +%s); CQ_KNOBS="$1" CQ_WINDOW=$3 timeout 1050 python studio/songcity_video.py studio/songs/$2 $5 out/$4.mp4; echo "$4 seconds $(( $(date +%s) - a ))"; }
v '{"sky":"night","lap":"left","ask":"track"}' talk 66,86 songcity_talk_night 3
v '{"sky":"snow","lap":"right","ask":"wait"}' prologue 137,157 songcity_prologue_snow 3
