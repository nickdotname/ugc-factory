"""Small sounds that belong to what is on screen, hung on the same words as the pictures. (time, sound, gain, pan)"""
from synth import *
from timeline import S
import importlib
def SC(n): return importlib.import_module(f'scene{n}').REEL.shots
wh=lambda k=0,up=True: whoosh(.55,350 if up else 1800,1800 if up else 300,.055,k)
def shotstart(n,name,j=0): return [a for a,f in SC(n) if f.__name__==name][j]
crackle=lambda L,g=1.: (lambda q,d: fade(lp(q.normal(size=len(d)),260,1)*.05+sum((np.roll(np.pad(hp(q.normal(size=260),1800)*np.exp(-np.arange(260)/40),(0,len(d)-260)),int(q.integers(0,len(d)-300)))*q.uniform(.1,.5) for _ in range(int(L*9))),np.zeros(len(d))),.3,.5)*g)(np.random.default_rng(3),T(L))
def rnoise(L,a,b,seed=0): q=np.random.default_rng(seed); return bp(q.normal(size=int(L*SR)),a,b,1)
squeak=lambda: fade(np.sin(2*np.pi*np.cumsum(900+260*np.sin(2*np.pi*3*T(.5))*np.exp(-T(.5)*3))/SR)*np.exp(-T(.5)*4)*.25,.02,.05)
paper=lambda s=0: fade(rnoise(.22,1500,9000,s)*np.exp(-T(.22)*14),.004,.02)
step=lambda s=0: fade(lp(rnoise(.12,80,900,s),700)*np.exp(-T(.12)*40),.002,.02)
bell=lambda f=1244.5: ding(f,1.,4.)
def ev(n):
    s=S[n]; W=s.w; G=s.g; E=[]; a=E.append; tk=lambda t,k=0,g=.10: a((t,tick((1320,1480,1760,1980,2217,2637)[k%6]),g,0.)); 
    if n==2:
        a((W('light')+.0,whoosh(.9,300,2600,.20,1),1.,0)); a((W('light')+.35,crackle(5.5),.55,.1)); [a((W('spreads')+.0+.12*i,wh(i),.5,(-1)**i*.5)) for i in range(3)]; a((W('hits')-.05,thud(150,30,.5),.25,.3)); a((shotstart(2,'one_wall'),wh(5),.7,.3)); a((W('one copy')-.2,rv(lp(clap(3),2200),CAVE),.10,.4))
        a((shotstart(2,'close_in'),wh(6),.6,0)); a((shotstart(2,'fly_big'),whoosh(1.4,200,900,.09,8),.8,0)); [a((shotstart(2,'hum_wall')+.45*i,step(i),.12,.0)) for i in range(11)]
        h=sing([(0,52,1.6),(1.7,55,1.2),(3.0,54,1.9)],'mm',.95,vib=.2,seed=8); a((shotstart(2,'hum_wall')+.2,rv(h,BIG,.55,.5),.085,-.1)); d=T(4.); a((shotstart(2,'testers')+.2,fade(np.sin(2*np.pi*np.cumsum(np.geomspace(180,2600,len(d)))/SR),.1,.4),.018,.3)); a((W('statistically')-.05,bell(987),.05,0))
    if n==3:
        for i in range(4): a((.30+i*1.21,blip(500,320,.07),.10,-.1))
        a((W('AIR')-.12,wh(1),.8,-.3)); a((shotstart(3,'ari2')+.42,thud(170,30,1.),.30,.3)); a((shotstart(3,'ari2')+.45,wh(3,False),.6,.2)); [a((shotstart(3,'ari3')+.25*i,tick(3000),.035,0)) for i in range(13)]; a((shotstart(3,'ari4')+.25,whoosh(.6,500,2500,.10),.8,.2))
        for i,w in enumerate(('Distance','equals','speed','times','time','divided')): tk(W(w,1 if w in('time',) else 0) if w!='time' else W('times time')+.4,i)
        a((W('there AND')-.05,wh(7),.8,-.4)); a((W('back',2)-.2 if s.key.count('back')>2 else W('sound moves')-.6,wh(8,False),.8,.4)); tk(W('eleven'),2); a((W('eleven')+.0,whoosh(1.2,300,1500,.08,9),.8,0)); a((W('eighty')+.05,bell(1175),.10,0)); a((W('eighty')-.8,whoosh(1.1,250,900,.10,4),.8,.5)); a((W('RULER')-.05,thud(120,24,.8),.25,0)); a((W('RULER'),bell(880),.05,0))
        [a((shotstart(3,'pendclose')+.475*i,tick(1100 if i%2 else 900),.05,(-1)**i*.4)) for i in range(11)]; [a((shotstart(3,'newton')+.475*i,tick(1000),.03,(-1)**i*.4)) for i in range(6)]
    if n==4:
        a((shotstart(4,'ext2'),whoosh(2.2,180,700,.07,3),1.,0)); a((0.1,fade(rnoise(5.5,300,1200,4),1.,1.),.010,.0)); 
        a((W('In a modern')+.05,thud(110,22,.8),.20,-.3)); a((W('less than')-1.2,thud(140,24,.8),.20,.3)); a((shotstart(4,'sing1'),rv(sing([(0,64,.5),(.5,67,1.6)],'oo',1.1,vib=.3,seed=12),CH,.8,.3),.18,0)) if False else None
        a((shotstart(4,'museum')+.1,thud(130,26,.8),.18,-.2)); a((W('NO SINGING') if False else W('singing wasn\'t')+.1,thud(180,30,.8),.22,-.2)); a((shotstart(4,'guard')+.6,squeak(),.10,-.2)); a((G(2)-.1,squeak(),.06,-.2)); a((shotstart(4,'bchoir'),wh(2),.8,0)); a((shotstart(4,'bchoir')+.9,rv(choir([([(0,57,2.6),(2.8,60,1.6),(4.5,62,2.8)],8,1.),([(0,45,7.2)],7,.9)],7.4,15,vow='ah'),CH,.6,.35),.10,0))
        for i,w in enumerate(('To see how','we need','few more')): a((W(w)+.1,blip(380+120*i,760+240*i,.12),.14,(-.4,0,.4)[i]))
    if n==5:
        h=lect(5.6,31) if False else room((5.6,5.6,5.2,4.,2.5),seed=31); a((.12,rv(clap(3)*.9,h,1.,.4),.40,-.2)); a((shotstart(5,'ears'),wh(1),.5,0)); a((W('organ pipe'),fade(np.sin(2*np.pi*512*T(.35)),.03,.12)*.5,.10,-.2)); [a((W('a timer')+.25*i,tick(2600),.06,.2)) for i in range(8)]; [a((W('midnight')-.2+.45*i,bell(523),.05,.2)) for i in range(2)]; a((W('streetcar')-.1,fade(rnoise(1.8,60,420,7),.6,.7),.16,-.5)); a((W('streetcar')+.2,bell(1568),.06,-.5)); a((W('streetcar')+.5,bell(1568),.05,-.5))
        [a((W('borrows')+.14*i,thud(90+6*(i%5),30,.8,i),.09,(-1)**i*.4)) for i in range(14)]; [a((W('one on every')-.3+.1*i,thud(100,34,.7,i),.07,(-1)**i*.5)) for i in range(16)]; a((W('five point')-.05,tick(1760),.12,0)); a((W('to two')+.1,tick(1480),.12,0)); a((W('one point')-.05,tick(1318),.12,0))
        t0=W('ONE equation')-.1; [tk(t0+.12*i,i,.08) for i in range(7)]; a((W('T is how'),blip(400,700,.12),.12,-.4)); a((W('V is the size'),blip(450,800,.12),.12,.2)); a((W('A is how'),blip(500,900,.12),.12,.4)); g=s.gaps[1]; a((g['t0']+g['b']-.7,whoosh(.6,250,900,.12,3),.9,0)); [a((g['t0']+g['c']-.7+.08*i,thud(100,32,.7,i),.10,0)) for i in range(6)]
        a((shotstart(5,'recap')+.95,wh(4),.8,-.3)); a((W('and if you double')+1.0,thud(100,30,.8),.18,-.3)); [a((shotstart(5,'blueprint')+.18*i,paper(i),.05,(i%5-2)*.2)) for i in range(16)]; [a((shotstart(5,'void')+.35+.1*i,paper(20+i),.10,(i%3-1)*.4)) for i in range(18)]; a((W('throw out')+.5,thud(140,22,1.),.35,.1))
    if n==6:
        a((W('get rid of it')-.25,whoosh(.55,1500,200,.35,2),1.,0)); a((W('get rid of it')+.20,thud(60,16,1.),.35,0)); [a((W('Every word')+.05+.45*i,blip(600+90*i,820+90*i,.08),.09,-.2+.3*i)) for i in range(3)]; a((shotstart(6,'patent'),paper(3),.15,0)); [a((shotstart(6,'patent')+.4+.5*i,fade(rnoise(.35,2500,6000,30+i),.05,.1),.05,.1)) for i in range(6)]
        a((W('You send')+.2,whoosh(1.2,300,1200,.09,5),.9,.3)); a((W('mix it back')-.2,whoosh(1.0,1200,300,.09,6),.9,-.4)); a((W('volume knob')-.1,tick(1500),.10,0)); a((W('for a ROOM')-.1,blip(260,620,.2),.18,0)); a((shotstart(6,'hall6')+.3,whoosh(1.6,200,900,.07,7),.8,0)); a((shotstart(6,'record'),bell(1046),.09,0)); a((shotstart(6,'record')+.12,bell(1318),.09,.2)); a((shotstart(6,'record')+.24,bell(1568),.09,-.2)); a((G(2,'door')-.12,rnoise(.3,300,900,8)*np.exp(-T(.3)*8),.25,0)); [a((shotstart(6,'queue')+.35+.18*i,rv(thud(240,40,.8,i),SMALL,.3,.8),.18,.3)) for i in range(3)]
        k=W("didn't need a room"); [a((k-.5+.28*i,whoosh(.45,400,1600,.16,i),.9,(-1)**i*.5)) for i in range(5)]
    if n==7:
        a((0.05,fade(rnoise(7.,200,1400,5),.5,.6),.012,0)); [a((t,ding(2400+300*k,.3,14),.06,(-1)**k*.5)) for k,t in enumerate((.9,2.6,4.9,6.1))]
        h=clap(3); 
        from demosound import hello_word,tape
        w=hello_word(); [a((W('shouting hello')+.35+.95*i,lp(rv(w,BIG,.5,.35),4200-900*i),.16*.62**i,(-1)**i*.5)) for i in range(5)]
        a((W('playback head')+.15,fade(rnoise(.9,400,2600,9),.15,.3),.10,.3)); a((shotstart(7,'gone'),whoosh(.5,300,1500,.25,3),.9,0)); [a((shotstart(7,'gone')+.15+.3*i,squeak(),.10,(-1)**i*.3)) for i in range(4)]; a((shotstart(7,'machine'),fade(lp(rnoise(12.5,60,900,3),500),.4,.4),.045,0)); a((shotstart(7,'machine'),tick(700),.2,0))
        [a((W('part that records')-.05 if i==0 else W('that plays it')-.35,thud(200,40,.8),.12,(-.4,.4)[i])) for i in range(2)]; a((W('that moment is')+.5,bell(1318),.08,.3)); a((W('two inches apart')-.1,thud(160,30,.8),.18,0)); [tk(t,i,.08) for i,t in enumerate((W('two inches apart'),W('and the tape moves'),W('fifteen inches'),W('the echo takes'),W('about an eighth')))]
        a((W('a wall seventy')-.4,whoosh(1.2,220,1300,.14,4),1.,0)); a((W('seventy five feet'),bell(988),.10,0)); a((W('in two inches')-.1,whoosh(.6,1300,250,.14,5),1.,0)); g=s.gaps[1]; [a((g['t0']+c-.75,fade(rnoise(.55,250,1100,k),.1,.15),.09,.1)) for k,c in enumerate(g['c'][1:])]; a((W('Slide the')+.2,fade(rnoise(1.4,250,1100,9),.2,.4),.09,.2)); a((W('Then feed')-.1,whoosh(1.0,400,1800,.12,6),.9,0))
        [a((W('back IN')+.2+.62*i,tape(w,3600-250*i),.34*.85**i,(-1)**i*.3)) for i in range(6)]
        a((W('there are your')-.2,whoosh(.9,250,1600,.18,7),1.,0)); [a((W('there are your')+.35+.38*i,rv(tape(w,4200-300*i),BIG,.35,.5),.40*.78**i,(-1)**i*.6)) for i in range(7)]
        a((W('thirty feet')-.1,thud(150,28,.8),.16,-.2)); a((W('slap on his')-.1,whoosh(.5,300,2200,.16,8),1.,.4)); a((W('slap on his')+.55,whoosh(.5,2200,300,.12,9),1.,-.2)); a((shotstart(7,'tubby'),ding(110,1.,3.),.10,0)); 
        [a((W('cuts instruments')+.21*i*2,rv(thud(70,14,1.,i),STUDIO,.2,1.),.16,0)) for i in range(4)]; [a((shotstart(7,'faders')+.1+.12*i,fade(rnoise(.4,500,2600,i),.05,.1),.05,(i-4)*.15)) for i in range(8)]
    if n==8:
        a((0.05,fade(lp(rnoise(5.2,60,900,3),500),.2,.2),.05,0)); a((shotstart(8,'buildroom')+.2,fade(rnoise(4.,1800,7000,2),1.5,.8),.010,0)); a((W('you could BUILD')-.3,whoosh(1.6,250,1900,.13,3),1.,0)); a((W('you could BUILD')+1.2,bell(880),.07,0))
        q=np.random.default_rng(2); [a((shotstart(8,'lab')+.1+.16*i+.05*q.random(),blip(q.choice((700,900,1200,1500,1900)),q.choice((700,1100,1600)),.06),.035,q.uniform(-.6,.6))) for i in range(36)]; a((shotstart(8,'lab'),fade(lp(rnoise(6.,50,300,5),240),.3,.4),.06,0)); a0=W('What comes out'); [tk(t,i,.09) for i,t in enumerate((a0,a0+.7,W("whatever's going"),W('plus a quieter'),W('plus a quieter')+.3,W('plus a quieter')+.5,W('plus a quieter')+.9))]; a((W('a moment ago')-.2,whoosh(.9,1600,400,.12,4),1.,0))
        d=T(2.2); pipe=lambda f=200.: fade(sum(np.sin(2*np.pi*f*k*d)*np.exp(-d*(1.6+.35*k))/k**.55 for k in range(1,13)),.0005,.1)*.22; a((W('you stop hearing')-.4,whoosh(1.4,200,1500,.12,5),1.,0)); [a((t,rv(pipe(),STUDIO,.15,1.),.85*g,0)) for t,g in ((W('hear a note')+.25,.8),(W('so everything rings')+.55,.8),(W('metal pipe')+.1,.7))]
        q=np.random.default_rng(5); t0=shotstart(8,'roofintro'); k=W('a thousand echoes')
        for i in range(260): t=t0+5.4*q.random(); a((t,tick(q.uniform(1200,3800)),.05*(1 if t>k+.6 or i%9==0 else .0),q.uniform(-.8,.8))) if (t>k+.6 or i%9==0) else None
        [a((W('four loops')-.1+.35*i,blip(300+90*i,520+130*i,.12),.14,-.6+.35*i)) for i in range(4)]; [a((W('and then adds')+.3+.45*i,thud(130+30*i,24,.9),.22,.3+.3*i)) for i in range(2)]; a((shotstart(8,'sixroom'),whoosh(1.1,300,2000,.13,6),1.,0)); a((shotstart(8,'price'),thud(90,18,1.),.25,0)); a((W('for twenty')-.05,bell(1568),.08,.3)); a((W('for twenty')+.0,paper(4),.15,.3)); a((W('There was no knob')+1.2,thud(150,24,.9),.2,0)); a((W("and that's why")-.5,squeak(),.07,.5))
        [a((W('There was no knob')+t,tick(1400),.10,p)) for t,p in ((.0,-.5),(.7,-.2),(1.4,.2),(2.1,.5))]
    if n==9:
        a((.35,squeak(),.06,-.3)); kk=W('every pitch'); a((kk-.02,rv(fade(sum(np.sin(2*np.pi*440*2**((m-69)/12)*T(1.9)+m)*np.exp(-T(1.9)*(1.2+.03*(m-36))) for m in range(36,97))/20,.003,.05)*(1-np.clip((T(1.9)-(W('almost instantly')+.25-kk))/.12,0,1)),STUDIO,.2,.9),.34,0)); a((kk,thud(80,18,1.),.3,0)); a((W('almost instantly')+.25,thud(140,40,.6),.12,0))
        a((W('when it arrived'),whoosh(.9,400,1500,.08,2),1.,.3)); a((W('how loud'),blip(500,1100,.2),.10,-.4)); a((shotstart(9,'ribbon')+.2,whoosh(4.2,300,2400,.06,3),1.,0)); [a((W('a row of tiny')+.11*i,click(1900),.10,-.8+.16*i)) for i in range(11)]; a((W('forty eight'),bell(1175),.06,0))
        [a((t,rv(click(),SMALL,.3,1.),g,p)) for t,g,p in ((W('one loud'),.55,-.4),(W('and one half'),.28,-.3))]; r_=W('three echoes')-.1; [a((r_+.28*i,rv(thud(170,30,.9,i),SMALL,.3,1.),.30*(1,.5,.25)[i]+.03,.3)) for i in range(3)]; t1=W('The first click')+.3; t2=W('The second gets')+.2; [a((t1+.35*i,rv(click(),SMALL,.3,1.),.55*(1,.5,.25)[i],-.3+.2*i)) for i in range(3)]; [a((t2+.35*i,rv(click(1500),SMALL,.3,1.),.28*(1,.5,.25)[i],-.1+.2*i)) for i in range(3)]; a((W('one step later')-.2,fade(rnoise(.4,300,1200,6),.08,.1),.10,.2)); a((W('Add up'),whoosh(.6,1400,250,.14,5),1.,0)); a((W('Add up')+.55,thud(100,20,1.),.32,0)); [a((W('Add up')+.75+.22*i,tick(1320*(1,1,.75,.5)[i]),.10,-.4+.25*i)) for i in range(4)]; a((shotstart(9,'onesum'),whoosh(.6,300,1700,.12,7),1.,0))
        a((W("It's called")+.35,bell(1318),.07,0)); q=np.random.default_rng(4); [a((W('California')-.3+.028*i,rv(thud(190+4*i,40,.7,i),SMALL,.2,1.),.05,(i%8-3.5)*.2)) for i in range(48)]; [a((shotstart(9,'trillion')+.05*i,tick(1200+60*i),.05,(-1)**i*.5)) for i in range(48)]; a((W('almost two')+.6,thud(90,16,1.),.32,0)); a((W('almost two')+.6,bell(988),.08,0))
    if n==10:
        a((shotstart(10,'globe'),whoosh(1.6,250,1200,.12,2),1.,.0)); a((W('almost seven'),bell(1175),.06,0)); a((shotstart(10,'answers'),whoosh(1.4,900,250,.12,3),1.,0)); a((shotstart(10,'eyes'),fade(lp(rnoise(14.8,40,240,4),160),1.,1.),.09,0)); [a((shotstart(10,'eyes')+t,rv(blip(f,f*1.6,.12),CAVE,.75,.8),.10,p)) for t,f,p in ((1.2,1250,-.4),(4.1,1500,.5),(6.3,1180,-.2))]
        a((shotstart(10,'draw1'),rv(whoosh(3.,300,1400,.10,5),CAVE,.4,.7),1.,0)); a((shotstart(10,'draw2'),rv(whoosh(3.,400,1200,.09,6),CAVE,.4,.7),1.,0)); a((shotstart(10,'draw1'),fade(lp(rnoise(14.,40,240,9),160),1.,1.2),.07,0)); [a((shotstart(10,'listen')+t,rv(blip(f,f*1.6,.12),CAVE,.75,.8),.08,p)) for t,f,p in ((.9,1400,.4),(3.0,1200,-.3))]
        [a((shotstart(10,'bedroom')+.15+.52*i,step(i),.16,0)) for i in range(5)]; a((shotstart(10,'bedroom'),fade(lp(rnoise(6.4,60,500,3),300),.4,.3),.035,0))
    return E
if __name__=='__main__':
    for n in range(2,11): print(n,len(ev(n)))
