set -e
mkdir -p out/mix
pip install -q faster-whisper librosa soundfile numpy pillow
sudo apt-get install -y -qq ffmpeg >/dev/null
env -u ELEVENLABS_API_KEY python3 tryv/mk.py 2>&1 | tee out/mk.txt
python3 tryv/check.py 2>&1 | tee out/check.txt
python3 tryv/measure.py out/mix/*.m4a | tee out/measure.txt
