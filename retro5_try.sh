export CQ_WINDOW=40,60
S=studio/songs/talk
CQ_INSIDE=globe,weather,lunch,tank python studio/inside_video.py $S 5 out/a.png --small --frames 0,16,36,50,66,84,100,118,134,150,168,186,204,220,238
CQ_INSIDE=book,space,play,globe python studio/inside_video.py $S 6 out/b.png --small --frames 0,30,50,66,84,100,118,134,150,168,186,204,320,340,358
