import json, os, subprocess, sys, tempfile; os.environ['CQ_ELEVEN_PAGES']='show,blox,trip'
sys.path[:0]=['studio','studio/show','studio/animkit','studio/mathviz']
import cast, eleven, voice, sfx, eleven_read, soundfile as sf, specs, moment_video as M, blox_video as B
O='out/mix'; os.makedirs(O,exist_ok=True); T=tempfile.mkdtemp()
def song(d,t0,n,af=None):
    f=os.path.join(T,'s%d.wav'%int(t0*1000+n*7)); subprocess.run(['ffmpeg','-v','error','-y','-ss','%.3f'%t0,'-t','%.3f'%n,'-i','studio/songs/%s/master.ogg'%d,'-af',af or 'afade=t=in:d=0.05,afade=t=out:st=%.2f:d=0.6'%(n-.6),f],check=True); return f
def done(a,name):
    m=sfx.master(a,os.path.join(O,name)); print(name,'%.1f s'%float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',m],capture_output=True,text=True).stdout),'LUFS',sfx.loudness(m),flush=True)
D=json.load(open('studio/show/voice/day1/read.json')); D=[x['lines'] for x in D]
def show(v,paras,name):
    json.dump(paras,open(T+'/p.json','w')); K=eleven_read.main(T+'/p.json',T+'/'+name,voice=v); t=0; c=[]
    for k in K[:3]:
        f=os.path.join(T,name,k['wav']); n=sf.info(f).duration; c.append((f,t,n)); t+=n+.16
    d='wont-be-the-same-again'; n=t+.7; out=T+'/%s.m4a'%name; t0=6.855
    r=subprocess.run(voice.mix_cmd(song(d,t0,n),c,out,-15.0,voice.stems_of('studio/songs/'+d),t0,mute=[(0,n)],duck=[(0,n)]),capture_output=True,text=True); assert r.returncode==0,r.stderr[-300:]
    done(out,name)
def blox(v,name):
    cast.PAGES['blox']['roles'].update(n=v,red=v); st=B.STORIES['words']
    assert voice.book('blox',[(w,B.clean(t),B.VOICES[w],B.SPEED[w]) for w,t,_s,_x in st['beats']]); d=T+'/'+name; os.makedirs(d); sp,vs,snd=B.build('words',d,voice.speak)
    c=[x for x in vs if x[1]+x[2]<21]; n=c[-1][1]+c[-1][2]+.7; print(name,'whole story',sp['dur'],'sample lines',len(c),'of',len(vs))
    a=voice.mix(song('fixation',40,n),c,d+'/m.m4a',duck_db=-13.0,stems=voice.stems_of('studio/songs/fixation'),t0=40); a=sfx.lay(a,sfx.track([s for s in snd if s[1]<n-1],n,d+'/x.wav'),d+'/l.wav',db=-11); done(a,name)
def trip(v,name):
    cast.PAGES['trip']['roles'].update(INNER=v,OUTER=v); sp=dict(plot=specs.TRIP_PLOTS['funeral'][0]['beats'],dur=22.5,comedown=17.0); d=T+'/'+name; os.makedirs(d); L,subs=M.plot_voices(sp,d); assert voice.engine()=='eleven'
    n=sp['dur']; print(name,len(subs),'lines',n,[(s['speed'],s['t0'],s['t1']) for s in subs])
    s=song('talk',40,n,"lowpass=f=420:enable='lt(t,1.75)',volume=0.45:enable='lt(t,1.75)',afade=t=in:d=0.3,volume=0:enable='between(t,11.0,12.0)',afade=t=out:st=%.2f:d=0.6"%(n-.6))
    done(voice.mix(s,L,d+'/m.m4a',stems=voice.stems_of('studio/songs/talk'),t0=40),name)
show(cast.ED,D,'the.loose.change_show_1-cast_Ed.m4a'); show(cast.CHRIS,D[:3],'the.loose.change_show_2-runner-up_Chris.m4a')
blox(cast.DREW,'what.if.town_1-cast_Drew.m4a'); blox(cast.LAWRENCE,'what.if.town_2-runner-up_Lawrence.m4a')
trip(cast.MATTHEW,'psychedelic.station_1-cast_MatthewGeorge.m4a'); trip(cast.HOLLIS,'psychedelic.station_2-runner-up_Hollis.m4a')
