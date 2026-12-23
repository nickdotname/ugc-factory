set -e
mkdir -p out
pip install -q faster-whisper librosa soundfile numpy
sudo apt-get install -y -qq ffmpeg >/dev/null
python3 tryv/test1.py 2>&1 | tee out/t1.txt
python3 tryv/measure.py out/t1/*.wav | tee out/measure.txt
