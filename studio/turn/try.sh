# what the turn-try run makes (edited per push on that branch; not on main)
export CQ_TURN_SIZE=360x640 CQ_TURN_SUB=1
for s in sun slinky; do
  time CQ_KNOBS="{\"script\":\"$s\"}" timeout 900 python studio/turn_video.py studio/songs/talk 1 out/$s.png --frames auto
  CQ_KNOBS="{\"script\":\"$s\"}" timeout 300 python studio/turn_video.py studio/songs/talk 1 out/$s.wav --sound
done
