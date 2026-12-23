set -e
mkdir -p out/previews
pip install -q faster-whisper librosa soundfile
git clone -q --depth 1 -b eleven-voices-out "https://github.com/$GITHUB_REPOSITORY" prev; cp prev/voices.json out/; cp prev/look.txt out/
git clone -q --depth 1 -b voice-eleven-out "https://github.com/$GITHUB_REPOSITORY" aud
python3 tryv/measure.py aud/*.mp3 prev/previews/*.mp3 > out/measure.txt
