# hifi
V="python -W ignore studio/surround_video.py"
one() { export CQ_KNOBS="$1" CQ_WINDOW=$2; time $V studio/songs/$3 $4 $O/$5.mp4 --report; ffmpeg -v error -y -i $O/$5.mp4 -vf "fps=2,scale=216:-1,tile=11x5" -frames:v 1 $O/$5.jpg; python surround_meas.py $O/$5.mp4; }
one '{"game":"count","look":"postcard","duo":"santa"}' 40,60 full-ride 5 count
one '{"game":"circle","look":"roadtrip","duo":"elf"}' 40,60 talk 6 circle
