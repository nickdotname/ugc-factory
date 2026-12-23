export CQ_WINDOW=40,60 CQ_INSIDE=lunch,space,book,tank
S=studio/songs/talk; F=36,66,84,130,150,200,218,270,300
for c in '{}' '{"mb":false}' '{"spp":3}' '{"bounces":0}' '{"spp":10,"bounces":2}'; do n=$((n+1)); echo "CASE $n $c"; CQ_IN_SET="$c" timeout 500 python studio/inside_video.py $S 5 out/c$n.png --frames $F; done
