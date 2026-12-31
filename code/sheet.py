import glob,cv2,numpy as np,sys
f=sorted(glob.glob(sys.argv[1]+'/[0-9]*.jpg'));im=[cv2.resize(cv2.imread(x),(225,400)) for x in f];n=8;im+=[im[0]*0]*(-len(im)%n);cv2.imwrite(sys.argv[1]+'.jpg',np.vstack([np.hstack(im[i:i+n]) for i in range(0,len(im),n)]))
