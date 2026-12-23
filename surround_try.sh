# hifi
V="python -W ignore studio/surround_video.py"
python -m pip install -q pytest; python -W ignore -m pytest -q -p no:warnings tests/test_surround.py
one() { export CQ_KNOBS="$1" CQ_WINDOW=$2; time $V studio/songs/$3 $4 $O/$5.mp4 --report; ffmpeg -v error -y -i $O/$5.mp4 -vf "fps=2,scale=216:-1,tile=11x6" -frames:v 1 $O/$5.jpg; python surround_meas.py $O/$5.mp4; }
one '{"game":"circle","look":"roadtrip","duo":"elf"}' 40,60 talk 6 circle
CQ_KNOBS='{"game":"count","look":"sleepless","duo":"elf"}' CQ_WINDOW=40,60 $V studio/songs/evil-close-quarters 8 $O/sleepless.png --report --frames auto
