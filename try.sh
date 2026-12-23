(sudo timeout 90 apt-get update -qq && sudo timeout 120 apt-get install -y -qq ffmpeg) >/dev/null 2>&1 || echo "apt is down"
pip install -q -r requirements.txt -r studio/requirements.txt opencv-python-headless || echo pip trouble
bash studio/animkit/setup.sh; export HYPERFRAMES_BROWSER_PATH=$(command -v google-chrome); mkdir -p out
trip() { o=$(CQ_WINDOW=23,46 CQ_KNOBS="{\"place\":\"$1\",\"plot\":\"$2\",\"acts\":\"one\",\"talk\":\"on\",\"voice\":\"on\",\"entities\":\"place\",\"duo\":\"santa\"}" python studio/tripintro_video.py studio/songs/talk 5 x.mp4 --frames 0,0.7,1.4,2.0,2.9,3.9,5.7,7.0,8.6,12.7,14.6,17.5,18.6,20.3,21.8 2>&1); d=$(echo "$o" | sed -n 's/^snaps in \([^ ]*\).*/\1/p'); [ -d "$d" ] && python try_sheet.py $d out/trip-$2.jpg || echo "$o" | tail -20; }
blox() { o=$(CQ_BLOX_SCALE=0.4 CQ_KNOBS="{\"story\":\"$1\",\"light\":\"$2\"}" python studio/blox_video.py studio/songs/talk 5 x.mp4 --frames auto 2>&1); d=$(echo "$o" | sed -n 's/^snaps in \(.*\) dur.*/\1/p'); [ -d "$d" ] && python try_sheet.py $d out/blox-$1.jpg || echo "$o" | tail -20; }
spirit() { CQ_KNOBS="{\"script\":\"$1\",\"being\":\"$2\",\"place\":\"$3\"}" python studio/spirit_video.py studio/songs/talk $4 sp-$1-$2 --snap auto 2>&1 | tail -3; python try_sheet.py sp-$1-$2 out/spirit-$1-$2.jpg; }
date; spirit rabbit frog forest 5; for p in eulogy casket hymn replay gone; do trip funeral $p; done; for p in question14 slides attendance program number; do trip classroom $p; done
for p in gravy grace seconds prediction selfmodel; do trip dinner $p; done; for p in breathing haunted lamp oven second; do trip home $p; done; date
for s in words chalk dream no nine bro hello cloud; do blox $s day; done; for s in mirror dog soup noon hole sound moon eyes small slow echo switch penny storm brake lies; do blox $s gold; done; date
spirit dontask stone cave 5; spirit theatre stone room 8; spirit thumb face room 3; date
bash publish_try.sh storystills
