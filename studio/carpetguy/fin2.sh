# the reference really is 80x144: small, crushed twice, blown up
cd /tmp/bk/rap; ffmpeg -v error -y -ss 54.72 -t 15.29 -i songs/subway-maintenance/master.ogg -af "afade=t=in:d=0.01,afade=t=out:st=15.05:d=0.24" s.wav
ffmpeg -v error -y -framerate 24 -i f2/%04d.png -vf "eq=contrast=1.08:brightness=0.015:saturation=0.92,scale=90:160:flags=area,noise=alls=7:allf=t,format=yuv420p" -c:v libx264 -b:v 85k -maxrate 110k -bufsize 60k -preset veryfast -g 48 lo.mp4
ffmpeg -v error -y -i lo.mp4 -i s.wav -vf "scale=1080:1920:flags=bilinear,fps=30,format=yuv420p" -c:v libx264 -crf 17 -preset medium -c:a aac -b:a 256k -shortest -movflags +faststart "carpet guy 2 sample.mp4"; ls -la *.mp4
ffmpeg -v error -y -i "carpet guy 2 sample.mp4" -vf "fps=2,scale=180:-1,tile=10x4" -frames:v 1 sh2.jpg
