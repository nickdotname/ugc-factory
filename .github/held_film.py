# dev: snap frames of a prepared page straight in Chrome. usage: snap.py skill spec.json outdir f,f,f
import sys,os,json,threading,http.server,functools,time
from pathlib import Path
sys.path.insert(0,'studio/animkit/kit'); import anim
skill,sj,out,fr=sys.argv[1:5]; sp=json.load(open(sj)); w=Path('/tmp/snapw_'+skill)
anim.prepare(f'studio/animkit/skills/{skill}/{skill}.html',sp,sp['dur'],w,three=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=str(w))); threading.Thread(target=s.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
os.makedirs(out,exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROME') or '/usr/bin/google-chrome',args=['--disable-background-networking','--no-first-run','--disable-component-update','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox'])
    pg=b.new_page(viewport={'width':1080,'height':1920}); pg.on('console',lambda m:print('JS','\n'.join([l for l in m.text.split('\n') if 'ERROR' in l or l.strip().startswith('>') or 'Error' in l][:8])[:900] or m.text[:200]) if m.type=='error' else (print('LOG',m.text) if m.type=='log' else None)); pg.on('pageerror',lambda e:print('ERR',str(e)[:1500]))
    t=time.time(); pg.goto(f'http://127.0.0.1:{s.server_address[1]}/index.html'); 
    while not pg.evaluate('!!window.__draw'):
        time.sleep(.3)
        if time.time()-t>280: print('no draw'); b.close(); sys.exit(1)
    print('ready %.1f'%(time.time()-t))
    import subprocess,base64
    a_,b_=map(int,fr.split('-')); ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-c:v','png','-r','30','-i','-','-c:v','libx264','-crf','14','-preset','veryfast','-pix_fmt','yuv420p',f'{out}/tmp.mp4'],stdin=subprocess.PIPE)
    for f in range(a_,b_):
        t=time.time(); pg.evaluate(f'window.__draw({int(f)}/30)'); d=pg.evaluate("(()=>{const a=document.createElement('canvas');a.width=1080;a.height=1920;const g=a.getContext('2d');g.drawImage(document.getElementById('c'),0,0);g.drawImage(document.getElementById('hud'),0,0);return a.toDataURL('image/png')})()"); ff.stdin.write(base64.b64decode(d.split(',')[1]))
    b.close()
    ff.stdin.close(); assert ff.wait()==0; os.rename(f'{out}/tmp.mp4',f'{out}/{a_:04d}.mp4')
