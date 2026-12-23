curl -sL -o /tmp/rvm.onnx https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx
time python -W ignore studio/bandworlds/mvcut.py /tmp/rvm.onnx
mkdir -p /tmp/m && pip download -q mediapipe==0.10.18 --no-deps -d /tmp/m --only-binary=:all: && (cd /tmp/m && unzip -q -o *.whl 'mediapipe/modules/*')
pip install -q ai-edge-litert
time python -W ignore studio/bandworlds/track.py /tmp/m film 2>&1 | grep -v INFO
tar cf out/bandfilm.tar -C studio/lofi/cache bandfilm; cp studio/bandworlds/film.json out/; mkdir -p out/track; cp studio/bandworlds/track/bf_* out/track/
