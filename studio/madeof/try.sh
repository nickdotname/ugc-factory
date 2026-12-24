python studio/madeof/fetch.py out/scans poppies && cp out/scans/poppies.jpg studio/madeof/scans/
pip install -q "bpy>=4.2,<5"; sudo apt-get install -qq -y libegl1 libgl1 libxi6 libxkbcommon0 libsm6 >/dev/null 2>&1
time python studio/madeof/plates.py out/plates $1 4
