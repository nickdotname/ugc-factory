import sys, os, subprocess, concurrent.futures as cf
out = sys.argv[1]; A = 'https://archive.org/download/'
G = A + 'the_general_ipod/the_general.mp4'; H = A + 'OurHospitality_29/OurHospitality.mp4'
S = A + 'safety-last-1923-silent-film-noir-comedy-short/Safety%20Last%20%281923%20Silent%2C%20Film%20noir%2C%20Comedy%2C%20Short%29.mp4'
CUT = {'steamboat': (A + 'steamboat_bill_ipod/steamboat_bill.mp4', 3484, 24), 'general': (G, 5474, 32), 'oneweek': (A + 'one_week_1920/one_week.mp4', 1262, 52), 'safety': (S, 128, 90),
       'p_hosp': (H, 3500, 560), 'p_tie': (G, 1700, 1400)}
def one(k):
    u, a, n = CUT[k]; p = '%s/%s.mp4' % (out, k)
    v = ['-vf', 'fps=1,scale=192:144', '-crf', '28'] if k[:2] == 'p_' else ['-crf', '13', '-preset', 'slow']
    for t in range(3):
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(a), '-i', u, '-t', str(n), '-an'] + v + ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', p], capture_output=True, text=True, timeout=1500)
        if os.path.exists(p) and os.path.getsize(p) > 50000: break
    q = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height,r_frame_rate,nb_frames,sample_aspect_ratio', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout
    return k, u, a, q.strip(), r.stderr[-200:]
with cf.ThreadPoolExecutor(4) as ex, open(out + '/log.txt', 'w') as fh:
    for f in [ex.submit(one, k) for k in CUT]:
        try: s = str(f.result())
        except Exception as e: s = 'ERR ' + str(e)[:300]
        print(s, flush=True); fh.write(s + '\n')
