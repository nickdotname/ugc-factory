set -e
mkdir -p out
pip install -q faster-whisper librosa soundfile numpy pillow
sudo apt-get install -y -qq ffmpeg >/dev/null
python3 tryv/test2.py 2>&1 | tee out/t2.txt
for d in show_ed show_chris; do python3 - $d <<'P'
import sys, json, numpy as np, soundfile as sf
d = 'out/t2/' + sys.argv[1]; J = json.load(open(d + '/read.json')); g = np.zeros(7680); sf.write(d + '.wav', np.concatenate([x for v in J for x in (sf.read(d + '/' + v['wav'])[0], g)]), 48000)
P
done
for d in blox_drew blox_lawrence trip_matthew trip_hollis; do ls out/t2/$d/*.wav | head -40 | sed "s/^/file '/;s/$/'/;s#out/t2/##" > out/t2/$d.txt; (cd out/t2 && ffmpeg -v error -y -f concat -safe 0 -i $d.txt -c copy $d.wav); done
python3 tryv/measure.py out/t2/*.wav out/t2/show_ed/*.ogg | tee out/measure.txt
