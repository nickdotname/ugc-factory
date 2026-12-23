export CQ_NARRATOR_QUICK=1
export HF_HOME=$HOME/.narrator-hf; B=studio/voices/bank; mkdir -p ../o/bank
[ -x ~/.narrator/bin/python ] && ~/.narrator/bin/python -c 'import chatterbox, faster_whisper, soundfile, yaml' 2>/dev/null || ( python -m venv ~/.narrator && ~/.narrator/bin/pip install -q torch torchaudio --index-url https://download.pytorch.org/whl/cpu && ~/.narrator/bin/pip install -q --extra-index-url https://download.pytorch.org/whl/cpu soundfile pyyaml pillow chatterbox-tts librosa faster-whisper ) || echo "narrator pip trouble"
cp ../o/bank/*.json ../o/bank/*.ogg $B/ 2>/dev/null          # what earlier runs read
mkdir -p new; N=$(date +%d%H%M); left=$((31*60 - SECONDS)); echo "reading for $left s"
timeout $((left + 240)) ~/.narrator/bin/python -u studio/narrator.py --read-all new $left > read.log 2>&1; tail -5 read.log
grep -E "heard|left|Error|Trace" read.log | cut -c1-300 > out/read-$N.log.txt
for j in new/*.json; do p=$(basename $j .json); [ -s new/$p.ogg ] && cp new/$p.* ../o/bank/; done
pub "read $N"
timeout 280 ~/.narrator/bin/python -u studio/narrator.py --check new > out/check-$N.txt 2>&1; tail -1 out/check-$N.txt; pub "checked $N"
