def S(n,a,b,**k): return dict(n=n,a=a,b=b,**k)
Y=(255,214,61,255); W=(255,250,240,255)
def HOOK(a,b,t,s=(84,84)): return (0,t,[a,b],dict(y=330,sizes=list(s),cols=[W,Y]))
def LOW(a,b,x): return (a,b,[x],dict(y=1345,sizes=[84],cols=[W]))
def NOTE(a,b,x='our computer recreation of the church'): return (a,b,[x],dict(y=1450,sizes=[38],cols=[W]))
def TOP(a,b,x,y): return (a,b,[x,y],dict(y=330,sizes=[96,54],cols=[Y,W]))
cut=lambda k:(lambda lt,u:k[0] if u<.42 else k[1])
SHORTS=dict(
 cave=dict(seg=[S(1,17.3,21.75),S(1,21.9,26.75),S(1,40.68,43.55),S(1,50.12,56.8),S(1,56.95,61.1),S(1,61.35,70.75),S(10,26.02,33.25,hold=.4)],
   lab=[HOOK('What did people','think an echo was?',3.6),TOP((3,.4),(3,6.5),'dvergmál','Old Norse: "dwarf talk"'),TOP((4,.5),(4,4.05),'yamabiko','Japan: a mountain spirit'),TOP((5,2.1),(5,5.),'Echo','Greece: a nymph')],
   fr=dict(B1=dict(k=.62,cx=-.13),B2=dict(k=.80,cx=.12),C5=dict(k=.66,cx=-.10),draw1=dict(k=.62,cx=-.12))),
 clap=dict(seg=[S(3,41.02,44.35),S(3,17.6,27.58),S(3,27.62,41.0),S(3,44.48,55.3,hold=.35)],
   lab=[HOOK('Can you measure','a wall with a clap?',3.3),LOW((2,3.85),(2,4.33),'Clap!'),LOW((2,4.36),(2,5.7),'Echo!'),((2,5.9),(2,7.3),['How far is the wall?'],dict(y=1385,sizes=[80],cols=[W]))],say={'eleven hundred':'1,100','two hundred and eighty':'280','two hundred and eight':'208'},
   fr=dict(isruler=dict(k=.66,cx=-.16),eq1=dict(k=.94,cy=-.62),eq2=dict(k=.94,cy=-.62),guess=dict(k=.94,cy=-.62),answer=dict(k=.94,cy=-.62,kw=dict(bgA=(.30,.19,.23),bgB=(.30,.19,.23))),newton=dict(k=.6,cx=.16),pendclose=dict(k=.74,cy=.70)),capy=1375),
 cushions=dict(seg=[S(5,2.02,4.2),S(5,4.35,11.78),S(5,11.86,16.8),S(5,26.1,40.42),S(5,40.47,46.95,quiet=1),S(5,49.95,52.45,quiet=1),S(5,83.02,92.3,hold=.2)],
   lab=[HOOK('Can seat cushions','fix a bad room?',3.0),TOP((4,.05),(4,6.4),'No cushions','how long the sound lasts'),TOP((5,0.),(5,2.45),'Even more cushions','how long the sound lasts')],say={'five point six':'5.6','one point one':'1.1','three thousand':'3,000'},
   fr=dict(loud=dict(k=.54),ears=dict(k=.62,cx=.04),borrow=dict(k=.58,cx=.13),tones=dict(k=.56,cx=.24),coat=dict(k=cut((.56,.37)),cy=cut((-.15,.10))),void=dict(k=.6,cx=-.03,cy=.02),count3=dict(k=.55,cx=.0))),
 bathroom=dict(seg=[S(1,86.27,89.05),S(6,6.5,16.78),S(6,23.2,37.55),S(6,49.83,63.2),S(6,63.27,72.75,quiet=1)],
   lab=[HOOK('Why put a microphone','in a bathroom?',2.8,(78,84)),TOP((1,.25),(1,3.4),'London, 1920s','the first radio studios'),TOP((3,.4),(3,3.6),'Chicago, 1947','Bill Putnam'),LOW((4,.1),(4,4.5),'No bathroom'),LOW((4,4.6),(4,9.4),'With the bathroom')],caps=('BBC',),
   fr=dict(draped=dict(k=.5,cy=-.24),clean=dict(k=.80,cx=.02,cy=-.05),closet=dict(k=.52,cy=-.2),patent=dict(k=.70,cx=-.02),trick=dict(k=.56,cy=-.2),harps=dict(k=.52,cy=-.2),record=dict(k=.62,cx=-.43,cy=.35),harpclose=dict(k=.6,cx=-.06),hall6=dict(k=.56))),
 balloon=dict(seg=[S(1,92.29,95.95,pic=[(0,3.66,1,93.42,95.98)]),S(4,3.92,7.45),S(4,64.52,74.95),S(4,75.0,80.3,quiet=1),S(9,6.65,15.45),S(4,82.98,92.3,hold=1.9,pic=[(0,11.22,4,83.02,92.55)])],
   lab=[HOOK("What's actually",'in a balloon pop?',3.5),TOP((1,.4),(1,3.4),'Hagia Sophia','Istanbul, Türkiye'),NOTE((3,1.05),(3,5.2)),NOTE((5,1.2),(5,11.2),'our computer recreation')],
   fr=dict(museum=dict(k=.70,cx=-.10),guard=dict(k=.66,cx=-.10),everyecho=dict(k=.76,cx=-.16,cy=-.12))),
)
