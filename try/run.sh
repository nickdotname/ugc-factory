export CQ_PRESET=medium
s() { SHEET=out/$1.png COLS=6 Q=.36 CQ_KNOBS="$4" timeout 400 python try/sheet.py $2 full-ride $3 > out/$1.log 2>&1 || tail -5 out/$1.log; }
r() { CQ_KNOBS="$2" CQ_WINDOW=0.5,60 timeout 1500 python studio/doubling_video.py studio/songs/full-ride 3 out/$1.mp4 > out/$1.log 2>&1 || tail -5 out/$1.log; }
r doubling_pond '{"question":"pond","sky":"rose","lily":"pink"}'
s look_jade pond.Pond 0,110,270,352,415,470 '{"sky":"jade","lily":"white"}'
s look_violet pond.Pond 0,470 '{"sky":"jade","lily":"violet"}'
s look_gold dominoes.Dominoes 0,130,319,384,470,512 '{"look":"gold","side":"right"}'
s look_rose dominoes.Dominoes 0,130,319,384,470,512 '{"look":"rose","side":"left"}'
pip install -q pytest pyyaml; python -W ignore -m pytest -q -p no:warnings tests/test_doubling.py tests/test_opener.py tests/test_caption_keywords.py tests/test_caption_lines.py tests/test_cli_style_captions.py tests/test_dash_data.py tests/test_knobs.py tests/test_nightly.py > out/tests.log 2>&1; tail -15 out/tests.log
