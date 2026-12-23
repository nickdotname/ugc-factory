(sudo timeout 90 apt-get update -qq && sudo timeout 120 apt-get install -y -qq ffmpeg) >/dev/null 2>&1 || echo "apt is down"
pip install -q -r requirements.txt -r studio/requirements.txt opencv-python-headless soundfile || echo pip trouble
bash studio/animkit/setup.sh; export HYPERFRAMES_BROWSER_PATH=$(command -v google-chrome); mkdir -p out; export CQ_ELEVEN_PAGES=
pub() { bash publish_try.sh storysamples; date; }
( python -m venv ~/.narrator && ~/.narrator/bin/pip install -q torch torchaudio --index-url https://download.pytorch.org/whl/cpu && ~/.narrator/bin/pip install -q --extra-index-url https://download.pytorch.org/whl/cpu soundfile pyyaml pillow chatterbox-tts librosa faster-whisper ) || echo "narrator pip trouble"
read_() { ~/.narrator/bin/python -u studio/narrator.py --read $1 out 2>&1 | grep -v "it/s\|WARNING" | tail -40 > out/$1.log.txt; cp out/$1.ogg out/$1.json studio/voices/bank/; }
date; read_ trip-eulogy; pub
CQ_WINDOW=23,46 CQ_KNOBS='{"place":"funeral","plot":"eulogy","acts":"one","talk":"on","voice":"on","entities":"place","duo":"santa","flavor":"realm"}' python studio/tripintro_video.py studio/songs/talk 5 out/psy_eulogy.mp4 2>&1 | tail -4; pub
CQ_WINDOW=40,75 CQ_KNOBS='{"story":"complain","light":"day"}' python studio/blox_video.py studio/songs/talk 5 out/whatif_complain.mp4 2>&1 | tail -4; pub
read_ spirit-rabbit; pub
CQ_KNOBS='{"script":"rabbit","being":"frog","place":"forest"}' python studio/spirit_video.py studio/songs/talk 5 out/psy_rabbit.mp4 2>&1 | tail -4; pub
for p in blox-words blox-cloud trip-number trip-prediction trip-gone trip-casket trip-gravy; do read_ $p; done; pub
