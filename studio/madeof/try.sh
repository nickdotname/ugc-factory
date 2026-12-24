( timeout 900 python studio/madeof/fetch.py out/scans ) &
pip install -q "bpy>=4.2,<5"; sudo apt-get install -qq -y libegl1 libgl1 libxi6 libxkbcommon0 libsm6 >/dev/null 2>&1
for r in morning evening studio; do python studio/madeof/plate.py out/t_$r.png $r 1.26 room .5 32 >/dev/null; done
for r in morning evening; do python studio/madeof/plate.py out/t_w$r.png $r 0.85 white .5 32 >/dev/null; done
python - <<'P'
import cv2,numpy as np
a=[cv2.imread('out/t_%s.png'%k) for k in('morning','evening','studio','wmorning','wevening')]
cv2.imwrite('out/plates.jpg',np.hstack(a),[1,88])
P
rm -f out/t_*.png
wait
