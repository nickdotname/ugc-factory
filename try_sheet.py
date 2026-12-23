import sys, glob, cv2, numpy as np
d, out = sys.argv[1:3]; w = 200; cols = 9; fs = sorted(glob.glob(d + '/*.*g')); ims = []
for i, f in enumerate(fs):
    im = cv2.resize(cv2.imread(f), (w, w * 16 // 9), interpolation=cv2.INTER_AREA); cv2.putText(im, str(i), (6, 22), 0, .6, (0, 255, 255), 2); ims.append(im)
while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
cv2.imwrite(out, np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]), [1, 86])
