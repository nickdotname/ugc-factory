s=$1
if [ ! -f studio/tale/reads/$s.json ] && [ $s != cards ]; then
  pip install -q "torch==2.6.0" --index-url https://download.pytorch.org/whl/cpu; pip install -q "kokoro>=0.9"; pip uninstall -y -q spacy-curated-transformers curated-transformers curated-tokenizers || true
  python studio/tale/read.py $s --free; mkdir -p out/reads; cp studio/tale/reads/$s.* out/reads/
fi
export CQ_KNOBS="{\"story\":\"$s\"}"
python studio/tale_video.py studio/songs/$(python3 -c "print(dict(foxes='suspended',aisle='talk',guide='passage-waiting',cards='talk',safety='notta-problem',socks='full-ride')['$s'])") 5 out/$s.mp4
