pip install -q "bpy>=4.2,<5"; sudo apt-get install -qq -y libegl1 libgl1 libxi6 libxkbcommon0 libsm6 >/dev/null 2>&1
for r in morning evening studio; do time python studio/madeof/plate.py out/t_$r.png $r 1.26 room .5 48 | tail -2; done
time python studio/madeof/plate.py out/t_white.png morning 0.85 white .5 48 | tail -2
( timeout 1200 python studio/madeof/fetch.py out/scans ) &
python - <<'P'
import cv2,numpy as np
a=[cv2.imread('out/t_%s.png'%k) for k in('morning','evening','studio','white')]
cv2.imwrite('out/plates.jpg',np.hstack(a),[1,88])
P
rm -f out/t_*.png
wait
