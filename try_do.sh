bash studio/animkit/setup.sh; export HYPERFRAMES_BROWSER_PATH=$(command -v google-chrome)
CQ_BLOX_SCALE=0.6 CQ_WINDOW=40,75 CQ_KNOBS='{"story":"complain","light":"day"}' python studio/blox_video.py studio/songs/talk 5 out/whatif_complain.mp4 2>&1 | tail -4; pub "complain, counting gravity"
# every plotted trip, a still for each shot, one sheet a plot
i=0
for pp in funeral:casket funeral:hymn funeral:replay funeral:gone classroom:question14 classroom:slides classroom:attendance classroom:program classroom:number dinner:gravy dinner:grace dinner:seconds dinner:prediction dinner:selfmodel home:breathing home:haunted home:lamp home:oven home:second; do
  pl=${pp%%:*}; n=${pp##*:}; rm -f out/*
  d=$(CQ_WINDOW=23,46 CQ_KNOBS="{\"place\":\"$pl\",\"plot\":\"$n\",\"acts\":\"one\",\"talk\":\"on\",\"voice\":\"on\",\"entities\":\"place\",\"duo\":\"santa\",\"flavor\":\"realm\"}" timeout 240 python studio/tripintro_video.py studio/songs/talk 5 /tmp/$n.mp4 --frames auto 2>&1 | tee /tmp/$n.log | sed -n 's/^.*snaps in //p' | tail -1)
  if [ -d "$d" ]; then python try_sheet.py "$d" out/trip_$n.jpg; else tail -c 1500 /tmp/$n.log > out/trip_$n.log.txt; fi
  i=$((i+1)); cp out/* ../o/ 2>/dev/null; [ $((i % 5)) = 0 ] && pub "trip stills $i"
done
pub "trip stills, all"
# the one story whose words changed
( python -m venv ~/.narrator && ~/.narrator/bin/pip install -q torch torchaudio --index-url https://download.pytorch.org/whl/cpu && ~/.narrator/bin/pip install -q --extra-index-url https://download.pytorch.org/whl/cpu soundfile pyyaml pillow chatterbox-tts librosa faster-whisper ) || echo "narrator pip trouble"
~/.narrator/bin/python -u studio/narrator.py --read blox-small out 2>&1 | grep -v "it/s\|WARNING" | tail -30 > out/blox-small.log.txt; pub "small read"
