export CQ_WINDOW=40,60
python prof/prof.py 2>&1 | grep -E "cpu|rror"
python studio/jump_video.py studio/songs/talk 5 out/j.mp4 --frames 0.05,0.45,1.3,2.1,2.6,3.3,3.95,4.5,5.2,5.95,6.6,7.3,7.95,8.6,9.4,9.95 --sheet out/j1.png
python studio/jump_video.py studio/songs/talk 5 out/j.mp4 --frames 10.4,11.2,11.85,12.4,13.2,13.85,14.4,15.2,16,17,18,18.6,19.2,20,20.6,21.3 --sheet out/j2.png
