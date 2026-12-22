"""Runs one job's items one after the other: {name, knobs, win, cmd}. Publishes after each (publish_try.sh), so a stop loses one."""
import json, os, re, shutil, subprocess, sys, time
for it in json.loads(os.environ['ITEMS']):
    n = it['name']; os.makedirs('out', exist_ok=True); shutil.rmtree('snaps', ignore_errors=True); os.makedirs('snaps')
    env = dict(os.environ, CQ_KNOBS=it['knobs'], CQ_WINDOW=it['win'], O='out/' + n); t = time.time()
    r = subprocess.run(['bash', '-c', 'timeout 5400 ' + it['cmd']], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); log = r.stdout[-3500:]
    d = re.findall(r'/tmp/\S*snaps', r.stdout)
    if d and os.path.isdir(d[-1]): shutil.rmtree('snaps'); shutil.copytree(d[-1], 'snaps')
    if os.listdir('snaps'): subprocess.run([sys.executable, 'sheet_try.py', 'snaps', 'out/%s.jpg' % n])
    f = 'out/%s.mp4' % n
    if os.path.exists(f): log += subprocess.run("ffprobe -v error -show_entries format=duration,bit_rate -of csv=p=0 %s; ffmpeg -hide_banner -nostats -i %s -af ebur128=peak=true -f null - 2>&1 | grep -E 'I:|Peak:'" % (f, f), shell=True, capture_output=True, text=True).stdout
    open('out/%s.log.txt' % n, 'w').write(log + '\nexit %d, %d s\n' % (r.returncode, time.time() - t)); print(log[-1500:])
    subprocess.run(['bash', 'publish_try.sh', n]); shutil.rmtree('out')
