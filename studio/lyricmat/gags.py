"""What a sung word does to the picture: the dictionary of the nightly lyric film (studio/lyricmat_video.py).

An entry: `w` the words that call it (as sung, lower case, no punctuation; a trailing * takes any ending), and then any of
  k      the prop (props.glsl), or two
  m      ways it can come in (stage.py MOVES): the seed takes one, never the one just used
  a      what Dylan and Nick do (stage.py ACTS)
  cam    where the camera goes (stage.py CAMS)
  world  places the words want (worlds.glsl), used when the scene is chosen
  fx     what the word itself does once it has landed (film.py FX)
  x, r   how the prop works (wings, a lid, wheels) and turns        s  its size       p  how much the entry wants to be the one shown (1)
GENERIC is what happens in a bar where nothing sung has a picture. A swear, a drug or anything explicit is not in here: verses.py leaves such
stretches out."""

E = [
 # animals
 dict(w='dog dogs puppy pup', k='DOG', m=['giant', 'lead', 'ride'], x='run', a='look_back', p=3),
 dict(w='horse horsie ride riding ridin steers course', k='HORSE', m=['ride', 'giant'], x='run', a='cheer', p=2),
 dict(w='worm worms bookworm', k='WORM', m=['front', 'giant'], x='wave', a='shock', p=3),
 dict(w='bird birdie birds dove nest feathers fly flying wings soar free', k='BIRD', m=['orbit', 'giant', 'flyby'], x='flap', a='fly', world='sky', cam='low', fx='up', p=2.5),
 dict(w='fish fishing tin raw sushi rice spice wasabi hook sea reelin reeling', k='FISH', m=['flyby', 'giant', 'front'], x='wave', r='swim', world='sea', a='shock', p=2.5),
 dict(w='oyster oysters pearl pearls shell', k='SHELL', m=['front', 'giant'], x='open', world='sea', a='wow', p=3),
 dict(w='demon demons devil hell heathen witchin salem fear evil hellish haunt* scared voices mercy', k='DEMON', m=['giant', 'orbit'], x='wave', a='scared', cam='low', fx='shake', p=2.5),
 # food and drink
 dict(w='pizza pie eighth piece slice extra', k='PIZZA', m=['front', 'giant', 'toss'], x='wave', a='eat', world='table', p=2),
 dict(w='bread knead dough toast bakery kneading', k='BREAD', m=['front', 'giant'], x='squeeze', a='push', world='table', p=3),
 dict(w='cookie cookies', k='COOKIE', m=['roll', 'toss'], x='bite', r='wheel', a='eat', world='table', p=3),
 dict(w='drink drinkin* beer pint cup sip sippin glass barkeep ipa wine juice liquor', k='CUP', m=['cheers', 'giant', 'front'], a='drink', world='table', p=2.5),
 dict(w='food eat eating dinner gravy platter plate feeding full thanksgiving stomach grumbling', k='BURGER', m=['giant', 'front', 'toss'], x='pump', a='eat', world='table', p=2.2),
 dict(w='banana slip slipped trip trippin tripping fumbling', k='BANANA', m=['hurdle'], a='flip', fx='spin', p=2),
 # weather and sky
 dict(w='sun sunlight sunny day days morning warm bright early sunday noon', k='SUN', m=['giant'], x='spin1', a='cheer', cam='low', world='garden', fx='grow', p=1.8),
 dict(w='moon moonlight night nights tonight midnight nightlife nightlight', k='MOON', m=['giant'], a='tiptoe', cam='low', world='street', p=1.6),
 dict(w='star stars famous fame', k='STAR', m=['rain', 'orbit'], r='wheel', a='wow', p=2),
 dict(w='cloud clouds sky heaven above air stewardess', k='CLOUD', m=['ride', 'giant'], world='sky', a='wow', cam='low', fx='up', p=1.8),
 dict(w='rain tears tear cry crying cried weep mourning sad', k='DROP', m=['rain'], a='cry', p=2.5),
 dict(w='thunder thundering lightning electric spark flash neon power static shock wiring', k='BOLT', m=['rain', 'front', 'giant'], a='zap', fx='shake', cam='shake', p=2.5),
 dict(w='cold colder cool freezing freeze ice snow chill degrees winter', k='SNOW', m=['rain'], r='wheel', a='shiver', fx='shake', p=2.5),
 dict(w='fire burn burning flame flames hot heat smoke spicy hottest lit', k='FLAME', m=['giant', 'behind_feet'], x='burn', a='flee', cam='low', fx='shake', p=2.5),
 dict(w='wind blow blowing hurl swirly storm tornado spin spinning dizzy twisted', k='TORNADO', m=['giant'], x='spin3', a='spin', cam='spin', fx='spin', p=2),
 # the body
 dict(w='heart hearts love loved loving lover affection sweetheart kiss kissing romance date dates girl', k='HEART', m=['giant', 'front', 'orbit'], x='crack0', a='hug', fx='beat', p=2.2),
 dict(w='heartbreak broken broke tearing break breaking split', k='HEART', m=['giant'], x='crack', a='shock', fx='shake', p=2.2),
 dict(w='brain mind head thoughts think thinkin thinking smart genius reason dumb foolish wisdom', k='BRAIN', m=['wear', 'giant', 'front'], x='', a='think', fx='grow', p=1.7),
 dict(w='eye eyes see look looking lookin watch seen sight vision stare lens clear', k='EYE', m=['giant', 'orbit'], x='look', a='look_around', cam='close', p=1.8),
 dict(w='mouth teeth talk talkin talking yap yapping speak preach bite mumbling chatter', k='TEETH', m=['giant', 'front'], x='chatter', a='talk', cam='close', fx='shake', p=2.2),
 dict(w='hand hands thumb hold holding arms knuckles touched fingers clappin clapping snaps pocket', k='HAND', m=['giant', 'front'], x='wave', a='hands_up', p=1.6),
 dict(w='dead die death skull bones buried corpse killed severed', k='SKULL', m=['giant', 'orbit'], x='chatter', a='scared', fx='fall', p=2.5),
 # money and prizes
 dict(w='money cash bill gold golden coin coins quarter silver paid rich dollar printing buy stacking', k='COIN', m=['rain', 'toss', 'front'], r='coin', a='cheer', p=3),
 dict(w='crown king queen royal pope throne chosen midas', k='CROWN', m=['wear'], a='strut', cam='low', fx='grow', p=2.5),
 dict(w='win won winner champion heavyweight best success number top prize trophy', k='TROPHY', m=['front', 'giant'], a='cheer', cam='low', fx='grow', p=2),
 dict(w='chest treasure souvenir locked steal stealing pockets bag', k='CHEST', m=['front', 'giant'], x='open', a='wow', p=2.2),
 dict(w='gift give present thanksgiving blessing blessed birthday new brand', k='GIFT', m=['front', 'toss', 'giant'], x='pop', a='wow', p=1.3),
 dict(w='chance chances luck lucky dice dealing deal roll rolling bet gamble options option', k='DIE', m=['roll', 'toss', 'rain'], r='tumble', a='cheer', p=2),
 dict(w='ball pool eight game games gamer play playing player', k='EIGHTBALL', m=['roll', 'front', 'giant'], r='sway', a='flee', p=1.6),
 # places and how to get there
 dict(w='street streets city town nyc bushwick block york esplanade', k='CAR', m=['lead', 'flyby', 'hurdle'], world='street', a='look_back', p=1.8),
 dict(w='uber car taxi cab drive driving racing traffic fast', k='CAR', m=['ride', 'lead', 'hurdle'], world='street', a='run_fast', cam='low', p=2.8),
 dict(w='train station subway track platform', k='TRAIN', m=['giant'], a='flee', cam='low', fx='shake', p=3),
 dict(w='plane flight trip international paris france takeoff taking', k='PLANE', m=['ride', 'flyby'], x='spin3', world='sky', a='surf', cam='low', fx='up', p=2.2),
 dict(w='rocket space high higher highs highest up future launch top', k='ROCKET', m=['orbit', 'giant', 'grow'], x='burn', r='tilt', world='planet', a='hands_up', cam='low', fx='up', p=1.3),
 dict(w='world earth globe planet land everywhere', k='GLOBE', m=['front', 'giant'], x='spin1', world='planet', a='push', cam='wide', p=2.5),
 dict(w='door hallway echoes leaving leave out room outside inside open opening past through', k='DOOR', m=['through'], x='open', world='hall', a='run_fast', p=1.8),
 dict(w='home house bedroom bed sleep sleeping asleep snore dream dreams wake waking awake tired groggy lullabies cuddling cuddle nap', k='BED', m=['ride', 'giant'], world='hall', a='sleep', fx='sway', p=2.4),
 dict(w='way direction right left turn road crossing cross back mission lost stop', k='SIGN', m=['hurdle', 'front'], world='street', a='look_around', cam='spin', fx='spin', p=1.2),
 dict(w='school class education lesson teach syllabus degree professor learned student seminar sophomore learn', k='CAP', m=['wear', 'rain'], x='wave', a='cheer', p=2.5),
 dict(w='alien aliens strange weird unknown void wonder unreal lucid', k='SAUCER', m=['giant', 'flyby'], x='spin1', world='planet', a='scared', cam='low', p=2),
 # things
 dict(w='phone text message messages call called calls calling name number tinder insta instagram zoom hinge send sent', k='PHONE', m=['front', 'giant', 'toss'], x='pages', a='point', p=2.4),
 dict(w='time minute hour hours clock wait waiting when until once again twice repeats always forever old older years early late last', k='CLOCK', m=['front', 'giant', 'roll'], x='tick', a='run_fast', fx='spin', p=1.35),
 dict(w='book books read write wrote story page notes studyin studying words method methods', k='BOOK', m=['ride', 'giant', 'front'], x='bookflap', a='surf', p=1.8),
 dict(w='say said tell told says saying listen voice heard conversation discuss discussion confess lying lie whisper', k='BUBBLE', m=['front', 'giant'], x='dots', a='talk', p=1.2),
 dict(w='sing singing song songs music band mic rap rapping rhyming bars live show stage main lullaby record recording chants', k='MIC', m=['both', 'giant'], world='stage', a='sing', p=2.4),
 dict(w='rock riff guitar solo folk jam jamming strings', k='GUITAR', m=['held', 'giant', 'ride'], world='stage', a='shred', p=2.5),
 dict(w='noise loud louder sound bass hear echo boom fm hit', k='SPEAKER', m=['giant', 'front'], x='pump', world='stage', a='headbang', cam='shake', fx='beat', p=2),
 dict(w='trap caught catch stuck trapped cheese mice mouse', k='TRAP', m=['hurdle', 'front'], x='snap', a='jump', fx='shake', p=2.5),
 dict(w='heavy pushing push boulder hard weight strong stressed stress stressor pressure struggling pain blame guilt problem problems mess', k='ANVIL', m=['hammer', 'front', 'rain'], a='shock', cam='shake', fx='slam', p=1.8),
 dict(w='bomb mad angry pissed blow explode crash hate ego', k='BOMB', m=['toss', 'giant', 'roll'], x='burn', a='flee', cam='shake', fx='shake', p=2),
 dict(w='light lights lamp idea shining shine smile smiling beamin inventing plan know', k='BULB', m=['wear', 'front', 'giant'], x='spin1', a='wow', fx='grow', p=1.25),
 dict(w='fan fans hitting', k='FAN', m=['giant', 'front'], x='spin3', a='flee', p=2.2),
 dict(w='trash garbage dump dumps clean napkin throw threw', k='TRASH', m=['front', 'hammer'], x='lid', a='shock', p=2.2),
 dict(w='dandelion flower flowers sappling grow growing spread green weeds spring fresh', k='FLOWER', m=['grow', 'giant'], world='garden', a='wow', cam='low', fx='grow', p=2.4),
 dict(w='laugh laughing funny joke fun jester smiling cracking', k='TEETH', m=['front', 'giant'], x='chatter', a='laugh', fx='shake', p=2),
 dict(w='umbrella shelter safe protect cover', k='UMBRELLA', m=['ride', 'wear'], x='spin1', a='surf', p=2),
 dict(w='bluffing bluff cards card poker fake faking fakin fooling foolin guise', k='CARD', m=['front', 'giant', 'toss'], x='pump', a='tiptoe', world='table', fx='flip', p=2),
 # what they do
 dict(w='run running sprinted mile walk walking walkin chase chasing goin going go rush keep', a='run_fast', cam='chase', k='BOLT', m=[], fx='lean', p=.7),
 dict(w='fall falling fallin fell down under deep sinking drop dropped low cliffs', a='fall', cam='top', world='sky', k='', m=[], fx='fall', p=1.5),
 dict(w='friend friends together family cousins cousin hug boy guy kid kids meet', a='hug', cam='close', k='HEART', m=['orbit'], x='crack0', fx='beat', p=1.7),
 dict(w='sneak tiptoe sneaking shadows shadow dark darkness secret hide stalkin stay', a='tiptoe', cam='low', k='EYE', m=['giant'], x='look', world='hall', p=1.6),
 dict(w='flip flips heads tails jump', a='flip', k='COIN', m=['toss', 'front'], r='coin', cam='spin', fx='spin', p=2.5),
 dict(w='alone missing miss lonely gone goodbye forget lose losing lost empty', a='cry', k='CLOUD', m=['wear'], x='rain', fx='fall', p=1.6),
 dict(w='concussion knocked sick numb crazy hazy faded', a='dizzy', k='STAR', m=['orbit'], r='wheel', cam='spin', fx='sway', p=2.6),
 dict(w='sorry pray praying prayin please lord god temple prophet bless', a='pray', k='SUN', m=['giant'], x='spin1', cam='low', p=1.3),
 dict(w='party dance dancing set feel feeling feelings mood', a='dance', k='NOTE', m=['orbit', 'rain'], cam='dutch', world='stage', p=.9),
]
# a word that only turns a head: no prop, a gesture
SMALL = {'you': 'point', 'your': 'point', "you're": 'point', "y'all": 'point', 'i': 'me', 'me': 'me', 'my': 'me', "i'm": 'me', 'myself': 'me', 'no': 'shake_head', 'not': 'shake_head', 'never': 'shake_head', "don't": 'shake_head', "won't": 'shake_head', "can't": 'shake_head', "ain't": 'shake_head', 'yeah': 'nod', 'yes': 'nod', 'why': 'shrug', 'what': 'shrug', 'how': 'shrug', 'maybe': 'shrug', 'who': 'shrug', 'where': 'look_around'}

GENERIC = [
 dict(k='SPEAKER', m=['giant'], x='pump', a='headbang', cam='shake'), dict(k='DOG', m=['lead'], x='run', a='run_fast'), dict(k='BALLFACE', m=['giant'], a='look_back'), dict(k='BANANA', m=['hurdle'], a='jump'),
 dict(k='NOTE', m=['rain'], r='sway', a='dance', cam='dutch'), dict(k='PAD', m=['giant'], a='run_fast', r='sway'), dict(k='EIGHTBALL', m=['roll'], r='sway', a='jump'), dict(k='SAUCER', m=['flyby'], x='spin1', a='shock'),
 dict(k='FISH', m=['flyby'], x='wave', r='swim', a='shock'), dict(k='UMBRELLA', m=['ride'], x='spin1', a='surf', cam='low'), dict(k='BOMB', m=['toss'], x='burn', a='shock'), dict(k='GUITAR', m=['held'], a='shred', cam='low'),
 dict(k='GIFT', m=['hurdle'], x='pop', a='jump'), dict(k='CAR', m=['lead'], a='run_fast', cam='low'), dict(k='STAR', m=['orbit'], r='wheel', a='dance'), dict(k='TRASH', m=['hurdle'], x='lid', a='jump')]

INDEX, STEMS = {}, []
for _i, _e in enumerate(E):
    for _w in _e['w'].split():
        if _w.endswith('*'): STEMS.append((_w[:-1], _i))
        else: INDEX.setdefault(_w, _i)


def norm(w):
    w = w.lower().replace('’', "'").strip('.,?!;:"()“”*'); return w[:-1] if w.endswith("'") else w

def find(w):
    """The entry a sung word calls, or None. An 's at the end is let go."""
    n = norm(w)
    for c in (n, n[:-2] if n.endswith("'s") else n):
        if c in INDEX: return E[INDEX[c]]
    return next((E[i] for s, i in STEMS if n.startswith(s)), None)
