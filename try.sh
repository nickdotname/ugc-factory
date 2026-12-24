set -e; s=$1
if [ $s != cards ]; then python studio/tale/read.py $s; grep -q '"engine": "eleven"' studio/tale/reads/$s.json || { echo "NOT BOUGHT: $s"; exit 1; }; mkdir -p out/reads; cp studio/tale/reads/$s.* out/reads/; fi
export CQ_KNOBS="{\"story\":\"$s\"}"
python studio/tale_video.py studio/songs/$(python3 -c "print(dict(foxes='suspended',aisle='talk',guide='passage-waiting',cards='talk',safety='notta-problem',socks='full-ride',theatre='prologue',bus='recess-rewind',hands='hair-of-the-dog',weather='silver-and-gold',cave='myth-of-sisyphus',xray='fixation')['$s'])") 5 out/$s.mp4
