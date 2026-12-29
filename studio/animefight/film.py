"""One film of films.json on a runner: `film.py draw PART` draws its share of the frames, `film.py join` adds words and song.
try.txt says which: "<film> full", or "<film> 3,40,200" to test frames."""
import json,sys,os,glob,subprocess
H=os.path.dirname(os.path.abspath(__file__)); name,mode=open(H+'/try.txt').read().split(); F=json.load(open(H+'/films.json'))[name]
def run(*a,**k): subprocess.run([sys.executable,*a],check=True,**k)
if sys.argv[1]=='draw':
    what=[f'a={sys.argv[2]}',f'n={F["parts"]}'] if mode=='full' else [f'f={mode}']
    run(H+'/'+F['script'],'w=1080','ss=1.4','spp=4','out=fr',*what,cwd=H)
    for x in glob.glob(H+'/fr/*.exr'): os.remove(x)
    print(len(glob.glob(H+'/fr/*.jpg')),'frames')
elif mode!='full':
    for x in glob.glob('fr/*.jpg'): os.rename(x,f'out/{name}-{os.path.basename(x)}')
else:
    n=len(glob.glob('fr/*.jpg')); assert n==F['frames'],n
    T=H+'/'+F['titles']
    out=[(f'out/{F["name"]}.mp4',{})]+([(f'out/{F["name"]}-nowords.mp4',{'NOWORDS':'1'})] if F.get('nowords') else [])
    for dst,env in out:
        run(T,'fr',dst,env={**os.environ,'FILM':name,**env})
        r=subprocess.run([sys.executable,H+'/flashcheck.py',dst],capture_output=True,text=True,check=True).stdout; print(r); open(dst[:-4]+'.flash.txt','w').write(r)
    run(T,'fr',f'out/{F["name"]}-sheet.jpg',F['sheet'],env={**os.environ,'FILM':name})
