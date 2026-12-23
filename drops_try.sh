pip install -q numpy opencv-python-headless rasterio pyogrio shapely
python -u scripts/build_drops.py "$RUNNER_TEMP/dl" out/data alps montana icefield bohemia africa pennsylvania wyoming; du -sh out/data; ls -la out/data
