"""People, version 2: one smooth surface per garment, cleaner skin, better faces, period clothes and hair."""
from worlds import *
SKINS=dict(a=hexc('#e8a57c'),b=hexc('#c98258'),c=hexc('#8a5638'),d=hexc('#f0b894'),cave=hexc('#b5714a'))
FLAT=-2
_hc={}
def head2(look=0.,mouth=0.,wide=0.,blink=0.,smile=0.,skin='a',hair='short',haircol='#3a2620',beard=None,glasses=False,paint=False,lids=.25,up=0.):
    k=(round(look,2),round(mouth,2),round(wide,2),round(blink,2),round(smile,2),skin,hair,haircol,beard,glasses,paint,lids,round(up,2))
    if k in _hc: return _hc[k]
    m=Mesh(); S=np.array(SKINS.get(skin,skin) if isinstance(skin,str) else skin); HC=np.array(hexc(haircol)); o=newid()
    def f(P):
        Q=P.copy(); Q[:,0]=np.abs(Q[:,0])
        d=E_(P,(0,.040,-.012),(.086,.100,.100)); d=sm(d,E_(P,(0,-.040-.010*mouth,.018),(.064,.066,.070)),.045); d=sm(d,E_(P,(0,-.092-.014*mouth,.045),(.026,.020,.022)),.030)
        d=sm(d,E_(Q,(.046,-.022,.052),(.030,.030,.030)),.022)                       # cheeks
        d=sm(d,C_(Q,(0,.044,.088),(.044,.046,.072),.010,.009),.016)                  # brow
        d=np.maximum(d,-(E_(Q,(.035,.012,.112),(.026,.020,.022))-.000)+.0) if False else d
        d=sm(d,C_(P,(0,.030,.090),(0,-.014,.122),.0085,.0155),.010); d=sm(d,E_(Q,(.014,-.020,.104),(.011,.009,.011)),.006)   # nose
        d=sm(d,E_(Q,(.090,.004,-.008),(.011,.030,.020)),.006); d=np.maximum(d,-E_(Q,(.101,.006,.000),(.006,.018,.010)))      # ears
        d=sm(d,C_(P,(0,-.06,-.020),(0,-.19,-.038),.045,.050),.022); return d
    m.tm(march(f,(-.12,-.19,-.13),(.12,.16,.15),.0042),col=S,angle=70,oid=o,layer=FLAT)
    for s in (-1,1):
        w=.0150+.0055*wide; e=trimesh.creation.icosphere(3); e.apply_scale((.0215,w*(1-.92*blink),.0130)); e.apply_translation((s*.036,.012,.0790)); m.tm(e,col=(1.,.985,.95),angle=70,oid=newid(),layer=FLAT)
        e=trimesh.creation.icosphere(2); r=.0098-.001*wide; e.apply_scale((r,r*(1-.9*blink),.004)); lx=s*.036+.0080*look; e.apply_translation((lx,.012+.005*up,.0912-.05*abs(.008*look))); m.tm(e,col=hexc('#2a1712'),angle=70,oid=newid(),layer=FLAT)
        e=trimesh.creation.icosphere(1); e.apply_scale(.0028); e.apply_translation((lx+.0035,.0165+.005*up,.0955)); m.tm(e,col=(1,1,1),emis=2)
        a=np.linspace(-.1,np.pi+.1,11); hh=(w+.0015)*(1-.92*blink); p=np.c_[s*.036+.0232*np.cos(a),.012+hh*np.sin(a),.0820+.0080*np.sin(a)]; P,F,N=tube(p,np.interp(np.linspace(0,1,11),[0,.5,1],[.0026,.0046,.0026]),6); m.add(P,F,N,col=S*.70,oid=newid(),layer=FLAT)
        y=.050+.014*wide-.004*smile; P,F=loft(curve([(s*.012,y-.003,.099),(s*.034,y+.008,.093),(s*.062,y-.001,.070)],8),[.0064]*8+[.003],[.0045]*9,(0,1,0),8); m.add(P,F,col=HC*(.9 if haircol!='#e9e4da' else .8),angle=60,layer=FLAT)
        ico(m,(s*.058,-.020,.0735),(.0135,.0095,.006),S*np.array((1.02,.84,.80)),2,oid=o,layer=FLAT) if not paint else None
        if paint:
            for q in range(2): p=curve([(s*.028,-.012-.014*q,.0935-.004*q),(s*.046,-.014-.014*q,.0890-.004*q),(s*.062,-.012-.014*q,.0765-.004*q)],8); P,F=loft(p,[.0040]*len(p),[.0026]*len(p),(0,1,0),6); m.add(P,F,col=RED,angle=60,layer=FLAT)
    mw=.025-.006*mouth+.006*smile; y0=-.056-.006*mouth; e=trimesh.creation.icosphere(2); e.apply_scale((mw,.0026+.0145*mouth,.010)); e.apply_translation((0,y0,.0815)); m.tm(e,col=hexc('#5a1c20'),angle=70,layer=FLAT)
    if mouth>.3: e=trimesh.creation.icosphere(2); e.apply_scale((mw*.72,.0030,.004)); e.apply_translation((0,y0+.0085*mouth,.0895)); m.tm(e,col=(1,.98,.94),layer=FLAT)
    a=np.linspace(0,2*np.pi,21); p=np.c_[mw*1.10*np.cos(a),y0+(.0038+.0150*mouth)*np.sin(a)+.007*smile*np.cos(a)**2,.0880-.013*np.cos(a)**2]; P,F,N=tube(p,.0040,6); m.add(P,F,N,col=S*np.array((.80,.52,.50)),layer=FLAT)
    ho=newid(); r=np.random.default_rng(3)
    def lock(x0,d1,d2,w0,seg=7,c=1.,oid=None): p=curve([x0,x0+d1,x0+d1+d2],10); P,F,N=tube(p,np.linspace(w0,w0*.18,len(p)),seg); m.add(P,F,N,col=HC*c,oid=oid or newid(),layer=FLAT)
    if hair=='short':
        def hr(P):
            d=E_(P,(0,.052,-.024),(.094,.106,.104)); d=np.maximum(d,(P[:,2]-.050)-(P[:,1]-.076)*1.5); d=np.maximum(d,-(P[:,1]+.030+.30*(P[:,2]+.05))); d=np.maximum(d,-E_(P*np.array([1,1,1])*1.-np.array([0,0,0]),(0,-.02,.03),(.2,.055,.07))); return d+.0016*np.sin(P[:,0]*190+P[:,2]*40)
        m.tm(march(hr,(-.12,-.08,-.15),(.12,.18,.12),.0055),col=HC,angle=45,oid=ho,gloss=.5,layer=FLAT)
        for i in range(8): x=-.055+.110*i/7; lock(V(x,.128-.2*x*x*8,.040),V(.018,.012,.022),V(.022,-.016,.012),.016,c=r.uniform(.95,1.3))
    elif hair=='wild': # caveperson: locks and a bun
        def hr(P): d=E_(P,(0,.050,-.022),(.095,.106,.102)); d=np.maximum(d,(P[:,2]-.040)-(P[:,1]-.074)*1.4); d=np.maximum(d,-(P[:,1]+.03+.5*(P[:,2]+.05))) ; return d
        m.tm(march(hr,(-.12,-.08,-.15),(.12,.18,.12),.006),col=HC,angle=50,oid=ho,gloss=.5,layer=FLAT)
        for i in range(26): a=np.pi*(.0+1.0*i/25); x0=V(.086*np.cos(a),.03+.03*r.random(),-.030-.088*np.sin(a)); L=r.uniform(.11,.20); lock(x0,V(.014*np.cos(a),-.45*L,-.012*np.sin(a)),V(r.normal()*.01,-.55*L,.012),.0165*r.uniform(.8,1.15),c=r.uniform(.9,1.5))
        for i in range(11): a=np.pi*(.10+.80*i/10); x0=V(.072*np.cos(a),.120,.03+.032*np.sin(a)); lock(x0,V(.014*np.cos(a),-.012,.030*np.sin(a)),V(.010*np.cos(a),-.036-.012*r.random(),.012*np.sin(a)),.0145,c=r.uniform(1,1.5))
        ico(m,(0,.150,-.055),(.044,.042,.042),HC,3,layer=FLAT); P,F,N=tube([(-.09,.150,-.055),(.09,.162,-.055)],[.004,.0075],7); m.add(P,F,N,col=BONE,layer=FLAT)
    elif hair=='wig': # 17th century: a mass of curls to the shoulders
        def hr(P): d=E_(P,(0,.055,-.030),(.102,.112,.112)); d=np.maximum(d,(P[:,2]-.040)-(P[:,1]-.080)*1.4); d=np.maximum(d,-(P[:,1]+.04)); return d
        m.tm(march(hr,(-.13,-.08,-.17),(.13,.19,.12),.006),col=HC,angle=50,oid=ho,layer=FLAT)
        for i in range(60): # curls over the crown
            y=1-1.0*(i+.5)/60; q=math.sqrt(1-y*y); a=i*2.399; d=V(q*np.cos(a),y,q*np.sin(a))
            if d[2]>.42 and d[1]<.72: continue
            c=V(0,.055,-.030)+d*V(.104,.114,.114); ico(m,c,(.020,.017,.020),HC*r.uniform(.86,1.1),1,layer=FLAT)
        for i in range(13):
            a=np.pi*(-.06+1.12*i/12); 
            for j in range(9): y=.055-.037*j; R=.098+.006*j; c=V(R*np.cos(a),y,-.034-(.086+.004*j)*np.sin(a)); t=np.linspace(0,6.28,9); P,F,N=tube(np.c_[c[0]+.013*np.cos(t)*np.sin(a)+.004,c[1]+.018*np.sin(t),c[2]+.013*np.cos(t)*np.cos(a)],.0115,6,False); m.add(P,F,N,col=HC*r.uniform(.86,1.10),oid=newid(),layer=FLAT)
    elif hair in('long','bun'):
        def hr(P): d=E_(P,(0,.052,-.024),(.096,.106,.106)); d=np.maximum(d,(P[:,2]-.044)-(P[:,1]-.074)*1.5); d=np.maximum(d,-(P[:,1]+.02+.5*(P[:,2]+.05))); return d
        m.tm(march(hr,(-.12,-.08,-.15),(.12,.18,.12),.0055),col=HC,angle=50,oid=ho,gloss=.5,layer=FLAT)
        if hair=='bun': ico(m,(0,.085,-.125),(.046,.046,.040),HC*1.08,3,layer=FLAT); P,F,N=tube(np.c_[.034*np.cos(a),.085+.034*np.sin(a),-.108+0*a],.006,6,False); m.add(P,F,N,col=hexc('#ffc93c'),layer=FLAT)
        else:
            for i in range(19): a=np.pi*(-.04+1.08*i/18); x0=V(.090*np.cos(a),.05,-.030-.092*np.sin(a)); lock(x0,V(.016*np.cos(a),-.12,-.012*np.sin(a)),V(-.004*np.cos(a),-.12,.012),.022,c=r.uniform(.9,1.2))
    elif hair=='afro':
        t=trimesh.creation.icosphere(4); v=t.vertices; t.vertices=v*(1+.045*np.sin(v[:,:1]*23)*np.sin(v[:,1:2]*21)*np.sin(v[:,2:]*22)); t.apply_scale((.128,.122,.122)); t.apply_translation((0,.075,-.034)); k_=t.vertices[t.faces].mean(1); t=trimesh.Trimesh(t.vertices,t.faces[~((k_[:,2]>.030)&(k_[:,1]<.078))]); m.tm(t,col=HC,angle=30,oid=ho,layer=FLAT)
    elif hair=='bald':
        def hr(P): d=E_(P,(0,.030,-.030),(.098,.080,.098)); d=np.maximum(d,P[:,1]-.050); d=np.maximum(d,P[:,2]-.0); d=np.maximum(d,-(P[:,1]+.045)); return d
        m.tm(march(hr,(-.12,-.08,-.15),(.12,.10,.06),.0055),col=HC,angle=45,oid=ho,layer=FLAT)
    elif hair=='cap': # uniform cap over short hair
        def hr(P): d=E_(P,(0,.040,-.024),(.094,.100,.102)); d=np.maximum(d,P[:,1]-.062); d=np.maximum(d,P[:,2]-.02); d=np.maximum(d,-(P[:,1]+.028)); return d
        m.tm(march(hr,(-.12,-.08,-.15),(.12,.10,.06),.0055),col=HC,angle=45,oid=ho,layer=FLAT); navy=hexc('#2b3a66')
        P,F,U=lathe([(.098,.060),(.101,.092),(.132,.118),(.126,.136),(.0,.150)],32); P[:,2]=P[:,2]*1.06-.012; m.add(P,F,col=navy,angle=40,layer=FLAT); P,F,U=lathe([(.1015,.064),(.1035,.082)],32); P[:,2]=P[:,2]*1.06-.012; m.add(P,F,col=hexc('#ffc93c'),layer=FLAT)
        P,F=loft([(-.075,.060,.070),(-.04,.056,.112),(0,.054,.124),(.04,.056,.112),(.075,.060,.070)],[.006]*5,[.028]*5,(0,1,0),10); m.add(P,F,col=(.12,.10,.16),layer=FLAT); ico(m,(0,.104,.112),(.013,.015,.006),hexc('#ffc93c'),2,layer=FLAT)
    if beard:
        B=np.array(hexc(beard)); 
        def bd(P): d=E_(P,(0,-.070,.030),(.070,.058,.066)); d=np.maximum(d,P[:,1]+.026-.9*np.abs(P[:,0])*.6); d=np.maximum(d,-(E_(P,(0,-.052,.10),(.031,.020,.035)))); return d+.0022*np.sin(P[:,0]*160)*np.sin(P[:,1]*90)
        m.tm(march(bd,(-.1,-.16,-.06),(.1,.02,.13),.005),col=B,angle=40,layer=FLAT); P,F=loft(curve([(-.038,-.044,.090),(-.012,-.034,.110),(.012,-.034,.110),(.038,-.044,.090)],10),.007,.006,(0,1,0),8); m.add(P,F,col=B,layer=FLAT)
    if glasses:
        for s in (-1,1): t=np.linspace(0,6.283,21); P,F,N=tube(np.c_[s*.037+.027*np.cos(t),.010+.025*np.sin(t),.1010-.05*abs(.0)-.010*(np.cos(t)*s>.5)],.0030,6,False); m.add(P,F,N,col=(.16,.12,.18),layer=FLAT); P,F,N=tube([(s*.063,.014,.094),(s*.092,.014,.0)],.0028,6); m.add(P,F,N,col=(.16,.12,.18),layer=FLAT)
        P,F,N=tube([(-.011,.014,.102),(.011,.014,.102)],.0028,6); m.add(P,F,N,col=(.16,.12,.18),layer=FLAT)
    _hc[k]=m; return m
def limb(P,pts,rs,k=.03):
    d=None
    for a,b_,ra,rb in zip(pts[:-1],pts[1:],rs[:-1],rs[1:]): q=C_(P,a,b_,ra,rb); d=q if d is None else sm(d,q,k)
    return d
def ik(a,w,L,pole):
    a=np.array(a,float); w=np.array(w,float); d=w-a; D=min(np.linalg.norm(d),2*L-.004); n=d/np.linalg.norm(d); w=a+n*D; pole=np.array(pole,float); pole=pole-n*(pole@n); pole/=np.linalg.norm(pole); return (a+w)/2+pole*math.sqrt(max(L*L-(D/2)**2,1e-6)),w
_bc={}
def human(feet=((-.11,0,0),(.11,0,0)),hip=(0,.92,0),chest=(0,1.30,.01),headp=(0,1.625,.035),hd=(0,0),wr=((-.28,.86,.10),(.28,.86,.10)),elb=None,hands=None,curl=.3,toe=((0,1),(0,1)),
          fit='suit',col='#4a5a86',col2='#2e3550',shirt='#fff4de',tie=None,shoe='#3a2620',res=.0115,sit=None,**hk):
    """faces +z. fits: suit, shirt, tee, robe, toga, coat, dress, uniform"""
    m=Mesh(); X=V(1,0,0); hip,chest,hp=[np.array(v,float) for v in(hip,chest,headp)]; skin=np.array(SKINS.get(hk.get('skin','a'),hk.get('skin','a'))); C1,C2=np.array(hexc(col)),np.array(hexc(col2)); sh=[chest+V(s*.150,.075,-.005) for s in(-1,1)]
    long=fit in('robe','toga','dress'); L=.272; arms=[]
    for i,s in enumerate((-1,1)):
        e,w=ik(sh[i],wr[i],L,elb[i] if elb else (s*.8,-.7,-.35)); arms.append((sh[i],e,w))
    # legs
    kn=[]
    for i,s in enumerate((-1,1)):
        f=np.array(feet[i],float); h=hip+V(s*.082,-.03,0); a=f+V(0,.085,0); k,a2=ik(h,a,.415,(s*.12,0,1) if sit is None else (s*.05,.6,1)); kn.append((h,k,a2))
        d_=norm(V(toe[i][0],0,toe[i][1])); sd=np.cross((0,1,0),d_); P,F=loft(np.array([f+V(0,.048,0)-d_*.080,f+V(0,.060,0)-d_*.035,f+V(0,.052,0)+d_*.05,f+V(0,.038,0)+d_*.125,f+V(0,.032,0)+d_*.165]),[.036,.050,.052,.046,.022],[.044,.058,.050,.034,.022],sd,16); m.add(P,F,col=hexc(shoe),layer=FLAT,gloss=.5)
        bx(m,f+V(0,.010,0)+d_*.04,(.085,.022,.235),np.array(hexc(shoe))*.55,.004,R=np.c_[sd,V(0,1,0),d_],layer=FLAT)
    if not long:
        def leg(P):
            d=None
            for h,k,a in kn: q=limb(P,[h,k,a+V(0,-.045,0)],[.092,.070,.062]); d=q if d is None else sm(d,q,.02)
            return sm(d,E_(P,hip+V(0,-.02,0),(.150,.105,.115)),.03)
        A=np.array([q for t in kn for q in t]); lo,hi=np.minimum(A.min(0),hip)-.17,np.maximum(A.max(0),hip)+.17; m.tm(march(leg,lo,hi,res),col=C2,angle=60,layer=FLAT)
    # top
    slim={'tee':-.008,'shirt':0,'suit':.010,'uniform':.008,'coat':.022,'robe':.012,'toga':.0,'dress':-.012}[fit]; sl={'tee':.052,'shirt':.050,'suit':.056,'uniform':.056,'coat':.064,'robe':.062,'toga':.050,'dress':.046}[fit]
    cut={'tee':.55,'toga':.42,'dress':.45}.get(fit,2.0)   # how far the sleeve goes, 1 = elbow, 2 = wrist
    def sleeves(P):
        d=None
        for a,e,w in arms:
            if cut<=1: q=C_(P,a,a+(e-a)*cut*1.35,sl,sl*1.02)
            else: q=limb(P,[a,e,e+(w-e)*.93],[sl,sl*.86,sl*(.74 if fit!='robe' else 1.55)],.03)
            d=q if d is None else np.minimum(d,q)
        return d
    hem={'suit':-.10,'uniform':-.10,'coat':-.42,'shirt':.01,'tee':-.03}.get(fit,0)
    def top(P):
        d=E_(P,chest+V(0,.0,.0),(.168+slim,.165,.118+slim)); d=sm(d,C_(P,sh[0]+V(.03,0,0),sh[1]-V(.03,0,0),.060+slim*.5,.060+slim*.5),.05); d=sm(d,C_(P,chest+V(0,.10,0),chest+V(0,.150,.0),.062,.052),.03)
        mid=(hip+chest)/2; d=sm(d,E_(P,mid,(.145+slim,.20,.108+slim)),.05)
        if long: 
            y0=.05; t=np.clip((hip[1]+.10-P[:,1])/(hip[1]+.10-y0),0,1); ax=P[:,0]-(hip[0]*(1-t)); az=P[:,2]-hip[2]*(1-t); th=np.arctan2(az,ax); R=np.interp(t,[0,.3,1],[.140,.185,.285] if fit!='dress' else [.130,.19,.30])*(1+.05*t*np.sin(th*11)+.02*np.sin(th*5+1)); q=np.hypot(ax,az*1.15)-R; q=np.maximum(q*.8,np.maximum(P[:,1]-(hip[1]+.14),y0-P[:,1])); d=sm(d,q,.05)
        elif hem<0: 
            t=np.clip((hip[1]+.08-P[:,1])/.5,0,1); q=np.hypot(P[:,0]-hip[0],(P[:,2]-hip[2])*1.22)-(.152+slim+.09*t); q=np.maximum(q,np.maximum(P[:,1]-(hip[1]+.14),hip[1]+hem-P[:,1])); d=sm(d,q,.04)
        else: d=sm(d,E_(P,hip+V(0,.05,0),(.150,.075,.115)),.03)
        return sm(d,sleeves(P),.035)
    A=np.array([q for t in arms for q in t]+[chest,hip,chest+V(0,.2,0)]); lo,hi=A.min(0)-.18,A.max(0)+.12; lo[0]=min(lo[0],hip[0]-.33); hi[0]=max(hi[0],hip[0]+.33); lo[2]=min(lo[2],hip[2]-.33 if long else hip[2]-.2); hi[2]=max(hi[2],hip[2]+.33 if long else hip[2]+.2); lo[1]=.03 if long else min(lo[1],hip[1]+min(hem,0)-.05)
    to=newid(); m.tm(march(top,lo,hi,res),col=C1,angle=60,oid=to,layer=FLAT)
    zf=lambda x,y,ex=.0: chest[2]+(.118+slim)*math.sqrt(max(0,1-(x/(.168+slim))**2-((y-chest[1])/.19)**2 if y>chest[1] else 1-(x/(.168+slim))**2))+ex
    if fit in('suit','coat','uniform'):
        for s in (-1,1): P,F=loft(curve([chest+V(s*.050,.172,.040),V(chest[0]+s*.055,chest[1]+.09,zf(.05,chest[1]+.09,.010)),V(chest[0]+s*.010,chest[1]-.10,zf(.0,chest[1],.010))],12),np.linspace(.012,.022,13),.006,(1,0,0),8); m.add(P,F,col=C1*.80,layer=FLAT)
        P,F=loft([V(chest[0],chest[1]+.150,.062+chest[2]),V(chest[0],chest[1]+.06,zf(0,chest[1]+.06,.006)),V(chest[0],chest[1]-.08,zf(0,chest[1],.004))],[.040,.034,.006],.006,(1,0,0),8); m.add(P,F,col=hexc(shirt),layer=FLAT)
        if tie: P,F=loft([V(chest[0],chest[1]+.140,.070+chest[2]),V(chest[0],chest[1]+.12,zf(0,chest[1]+.12,.016)),V(chest[0],chest[1]-.04,zf(0,chest[1],.014))],[.012,.010,.018],.006,(1,0,0),8); m.add(P,F,col=hexc(tie),layer=FLAT)
        for q in range(2): ico(m,V(chest[0],chest[1]-.13-.09*q,zf(0,chest[1],.004)-.010*q),(.010,.010,.006),C1*.5,1,layer=FLAT)
        P,F,N=tube([chest+V(0,.05,-.122-slim),(chest+hip)/2+V(0,0,-.112-slim),hip+V(0,hem+.02,-.150-slim)],.0035,5); m.add(P,F,N,col=C1*.55,layer=FLAT)
        if fit=='uniform': P,F,N=tube(np.c_[hip[0]+(.166)*np.cos(np.linspace(0,6.283,25)),hip[1]+.10+0*np.linspace(0,1,25),hip[2]+.136*np.sin(np.linspace(0,6.283,25))],.016,8,False); m.add(P,F,N,col=(.13,.10,.16),layer=FLAT); ico(m,V(chest[0]-.07,chest[1]+.03,zf(.07,chest[1]+.03,.006)),(.018,.022,.006),hexc('#ffc93c'),2,layer=FLAT)
    a=np.linspace(0,6.283,25); cc=hexc(shirt) if fit in('suit','coat','uniform','shirt') else C1*.82
    P,F,N=tube(np.c_[chest[0]+.060*np.cos(a),chest[1]+.158+.012*np.sin(a)*-1,chest[2]-.004+.056*np.sin(a)],.013,8,False); m.add(P,F,N,col=cc,layer=FLAT)
    if fit=='shirt':
        for s in (-1,1): P,F,N=tube(curve([hip+V(s*.075,.08,.118),chest+V(s*.080,.02,.124),chest+V(s*.085,.130,.045),chest+V(s*.075,.02,-.120),hip+V(s*.03,.08,-.115)],24),.011,6); m.add(P,F,N,col=C2*.8,layer=FLAT)
    if fit=='toga': 
        P,F=loft(curve([hip+V(.17,-.05,.05),(hip+chest)/2+V(.06,.02,.135),chest+V(-.07,.08,.125),sh[0]+V(.02,.065,.0),chest+V(-.05,.02,-.130),(hip+chest)/2+V(.07,-.02,-.130),hip+V(.17,-.08,-.03)],36),.040,.020,(0,1,0),10); m.add(P,F,col=np.array(hexc(col2)),layer=FLAT)
    if fit=='robe': 
        P,F=loft(curve([hip+V(-.055,-.30,.215),chest+V(-.060,-.06,.135),chest+V(-.062,.130,.045),chest+V(0,.165,-.066),chest+V(.062,.130,.045),chest+V(.060,-.06,.135),hip+V(.055,-.30,.215)],40),.026,.008,(1,0,0),8); m.add(P,F,col=C2,layer=FLAT)
        for i in range(2): e,w=arms[i][1:]; P,F,N=tube([e+(w-e)*.90,e+(w-e)*.96],sl*1.60,14); m.add(P,F,N,col=C2,layer=FLAT)
    # hands and bare forearms as one piece
    for i,s in enumerate((-1,1)):
        a,e,w=arms[i]; fd,pn=(norm(w-e),V(-s,0,.2)) if hands is None or hands[i] is None else [np.array(v,float) for v in hands[i]]
        fd=norm(fd); pn=norm(pn-fd*(pn@fd)); T=np.c_[np.cross(fd,pn),fd,pn]; o=w+fd*.095; cu=curl if np.isscalar(curl) else curl[i]
        k=(round(cu,2),s); 
        def arm(P,a=a,e=e,w=w,T=T,o=o,cu=cu,s=s):
            d=limb(P,[e+(a-e)*.6,e,w],[.042,.040,.027],.02) if cut<=1 else C_(P,w-norm(w-e)*.075,w,.030,.027)
            Q=(P-o)@T; Q=Q*np.array([1 if s<0 else -1,1,1]); nr=np.linalg.norm(Q,axis=1)<.26; g=np.full(len(P),.2); 
            if nr.any(): g[nr]=handsdf(Q[nr],cu,.10)
            return sm(d,g,.012)
        A=np.array([w-norm(w-e)*.075,w,o] + ([e,e+(a-e)*.6] if cut<=1 else [])); lo,hi=A.min(0)-.06,A.max(0)+.06; lo=np.minimum(lo,o-.125); hi=np.maximum(hi,o+.125); m.tm(march(arm,lo,hi,.0052),col=skin,angle=65,layer=FLAT)
        if cut>1 and fit!='robe': d=norm(w-e); P,F,N=tube([w-d*.045,w-d*.018],.041,14); m.add(P,F,N,col=hexc(shirt) if fit!='shirt' else C1*.9,layer=FLAT)
    Rh=rot((0,1,0),hd[0])@rot((1,0,0),hd[1]); m.merge(head2(**hk),mat(hp,Rh)); m.arms=arms; return m
_pc={}
def hum(key=None,**k):
    """cached human for repeated poses"""
    kk=repr(sorted(k.items(),key=lambda q:q[0])); 
    if kk not in _pc:
        if len(_pc)>60: _pc.clear()
        _pc[kk]=human(**k)
    return _pc[kk]
if __name__=='__main__':
    from film import *
    F=Film(1280,720,2); w=World(F.R); m=Mesh(); terrain(m,lambda x,z:0*x,-9,9,-6,6,4,(.86,.84,.6),107); w.add(m); w.kw={**DAY,'bgA':hexc('#cdeefa'),'bgB':hexc('#3a93e6'),'ds':5.}; w.light=dict(L=(-.55,.62,.85),center=(0,1,0),size=14)
    P=[dict(fit='suit',tie='#d8402f',hair='short',glasses=True,smile=.6),dict(fit='uniform',col='#33498a',hair='cap',skin='b',beard='#3a2620',wr=((-.28,.86,.1),(.20,1.35,.25))),dict(fit='tee',col='#ffc93c',col2='#3a4a78',hair='afro',skin='c',mouth=.8,wide=.5,haircol='#241818',wr=((-.16,1.38,.30),(.2,1.42,.28)),shoe='#fff4de'),dict(fit='robe',col='#f4ead8',col2='#b8402f',hair='bun',skin='d',mouth=.6,haircol='#7a3f2c'),dict(fit='toga',col='#fff2dc',col2='#c85a3a',hair='bald',haircol='#e9e4da',beard='#e9e4da',wr=((-.3,.9,.1),(.42,1.62,.1))),dict(fit='coat',col='#7a3f4a',hair='wig',haircol='#a8845a',shoe='#3a2620'),dict(fit='shirt',col='#e8f0f4',col2='#4a3a50',hair='wild',skin='cave',paint=True,haircol='#2c1a22',mouth=.2,wide=1.)]
    import time; t0=time.time(); ex=[]
    for i,p in enumerate(P):
        for b_ in (0,1): h=Mesh(); h.merge(hum(**p),mat((-3.0+1.0*i,0,-1.2*b_),rot((0,1,0),(math.pi+.4)*b_+.15))); ex.append((h,True))
    print(time.time()-t0)
    a=F.go(w,(0,1.7,7.2),(0,1.0,-.5),32,ex); b_=F.go(w,(-1.0,1.65,2.6),(-1.0,1.42,0),34,ex,ds=2.6); c=F.go(w,(1.6,1.65,2.6),(1.6,1.42,0),34,ex,ds=2.6)
    Image.fromarray(np.concatenate([a,b_,c],0)).save('h.png')
