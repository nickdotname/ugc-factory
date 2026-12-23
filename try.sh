pip install -q "torch==2.6.0" --index-url https://download.pytorch.org/whl/cpu; pip install -q "kokoro>=0.9"; pip uninstall -y -q spacy-curated-transformers curated-transformers curated-tokenizers || true
python studio/tale/read.py --free; mkdir -p out/reads && cp studio/tale/reads/* out/reads/
