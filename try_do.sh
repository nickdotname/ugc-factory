bash studio/animkit/setup.sh; export HYPERFRAMES_BROWSER_PATH=$(command -v google-chrome)
for pp in funeral:replay classroom:question14 classroom:program home:haunted; do
  pl=${pp%%:*}; n=${pp##*:}; rm -f out/*
  d=$(CQ_WINDOW=23,46 CQ_KNOBS="{\"place\":\"$pl\",\"plot\":\"$n\",\"acts\":\"one\",\"talk\":\"on\",\"voice\":\"on\",\"entities\":\"place\",\"duo\":\"santa\",\"flavor\":\"realm\"}" timeout 240 python studio/tripintro_video.py studio/songs/talk 5 /tmp/$n.mp4 --frames auto 2>&1 | tee /tmp/$n.log | sed -n 's/^.*snaps in //p' | tail -1)
  if [ -d "$d" ]; then python try_sheet.py "$d" out/trip_$n.jpg; else tail -c 1500 /tmp/$n.log > out/trip_$n.log.txt; fi
  cp out/* ../o/ 2>/dev/null
done
pub "four new last shots"
