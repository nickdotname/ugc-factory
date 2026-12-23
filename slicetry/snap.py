# snap.py spec.json out_sheet.png t1,t2,... [scale_w] : quick frames of the page
import sys,json,time,shutil,os,http.server,threading,functools
from pathlib import Path
R=Path(__file__).resolve().parents[1]/'studio/animkit'; sys.path.insert(0,str(R/'kit'))
import anim
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
sp=json.load(open(sys.argv[1])); ts=[float(x) for x in sys.argv[3].split(',')]; w=int(sys.argv[4]) if len(sys.argv)>4 else 360
wk=Path('/tmp/work_%d'%os.getpid()); anim.prepare(R/'skills/slice/slice.html',dict(spec=sp,files={}),sp['dur'],wk,True)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(wk))); threading.Thread(target=srv.serve_forever,daemon=True).start()
ims=[]
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox','--no-proxy-server'])
    pg=b.new_page(viewport=dict(width=1080,height=1920)); pg.on('console',lambda m:print('C',m.text[:600])); pg.on('pageerror',lambda e:print('E',str(e)[:900]))
    a=time.time(); pg.goto('http://127.0.0.1:%d/index.html'%srv.server_port); 
    try: pg.wait_for_function('window.__seek',timeout=120000)
    except Exception as e: print('no seek'); sys.exit(1)
    print('load %.1f'%(time.time()-a))
    print(pg.evaluate('()=>window.__cam()'))
    for t in ts:
        a=time.time(); pg.evaluate('''async t=>{await window.__seek(t);const c=document.getElementById('c'),g=c.getContext('webgl2');const b=new Uint8Array(4);g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,b)}''',t); d=time.time()-a; f='/tmp/f_%d.png'%os.getpid(); pg.screenshot(path=f); im=Image.open(f).convert('RGB'); 
        if w!=1080: im=im.resize((w,w*16//9),Image.LANCZOS)
        ImageDraw.Draw(im).text((6,6),'%.2f'%t,fill=(255,0,0)); ims.append(im); print('%.2f draw %.2fs shot %.2fs'%(t,d,time.time()-a),flush=True)
    print(pg.evaluate('()=>window.__info()'))
    b.close()
c=min(5,len(ims)); r=-(-len(ims)//c); s=Image.new('RGB',(c*ims[0].width,r*ims[0].height))
for i,im in enumerate(ims): s.paste(im,(i%c*im.width,i//c*im.height))
s.save(sys.argv[2])
