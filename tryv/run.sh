set -e
mkdir -p out
python3 tryv/look.py | tee out/look.txt
