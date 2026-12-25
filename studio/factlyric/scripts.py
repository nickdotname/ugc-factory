"""The scripts of style `factlyric` (studio/factlyric_video.py): a true, slightly gross fact about your body, told dead straight, whose
last sentence runs into the first sung line of a song, so the lyric finishes the explanation.

A script is: `song`, `sung` (the second of the song the first word starts, measured on the vocal stem), `end` (where the film stops),
`lines` (what is said, a line each), `hook` (the line it lands on: the most quotable one, a sentence somebody would repeat; it is
the big moment, so the fact is chosen for it and not the other way round), `rows` (the sung words as they stand in the picture: a list of handfuls, a handful is a list of
rows; the first one or two are the hook, large and all on screen together; every word of studio/lyrics_confirmed.json for that stretch, once and in order), `fact` and `src` (every spoken claim and where it was read).
The world of the same name is studio/factlyric/worlds/<name>.py. Nothing is said that `src` does not carry."""

S = {
    'mites': dict(
        song='fixation', sung=96.72, end=109.55, clear=.36,
        lines=['Right now, tiny animals are living in your face.', 'They have eight legs.', 'All day they hide, head down, in your eyelashes.', 'Mostly harmless.', 'When the light goes off, they come out.'],
        hook="They only visit me when I'm sleeping", rows=[['They only', 'visit me when', "I'm sleeping,"], ['talking to me', 'on my shoulder'], ['like damn', "it's a demon."], ["Fillin' the void", 'like a heathen,'], ["don't even know", "what's the reason."],
              ['Stuck in my', 'own head'], ["like it's", 'treason,'], ["still thinkin'", 'bout stress'], ["while I'm", 'breathing.'], ["Can't go outside,", 'it be freezing']],
        fact='Demodex mites live in the hair follicles of nearly every adult face, eyelashes included, mostly head down; they have eight legs and come out at night.',
        src=[('carried by almost every human; in the follicles of the face, including the eyelashes; active at night, moving between follicles; 0.3 mm. Also: they DO have an anus, so the old claim is never made here', 'https://reading.ac.uk/news/2022/Research-News/Secret-lives-of-skin-mites-in-our-faces (Smith et al. 2022, Mol. Biol. Evol., PMC9218549)'),
             ('eight legs; found on every person over 18 tested; likely most of their lives head down in one pore; averse to bright light, out in the dark; "not clear that Demodex mites should be considered harmful parasites" (so: mostly harmless)', 'https://www.nationalgeographic.com/premium/article/face-mites-arachnids-human-skin-pores')]),
    'tears': dict(
        song='wont-be-the-same-again', sung=86.72, end=99.05,
        lines=['Your eyes have drains.', 'Two in each eye.', 'They empty into your nose.', 'Then down your throat.', 'All day long.', "And when my nose runs, and I'm not sick, it's because..."],
        hook="I'm crying, cause we could have been so much more", rows=[["I'm", 'crying,'], ['cause we', 'could have been', 'so much more.'], ['Baby girl', 'you threw', 'it away'], ["and you'll be", 'regretting that'], ['for your', 'life,'], ['I don\'t', 'care,'], ["I don't give", 'a fuck,'], ["I don't", "care, it's just"],
              ['every night', "I'm sitting here"], ['trying not to', 'get another', 'beer']],
        fact='Every eyelid has a small drain at its inner corner. Used tears go through it into the nose and on into the throat with every blink; when you cry there are more than that, and the nose runs.',
        src=[('a punctum in each upper and lower eyelid, draining used tears with every blink, into the back of the nose and into the throat', 'https://my.clevelandclinic.org/health/body/24415-lacrimal-apparatus'),
             ('blinking drains the liquid down the back of the nose and throat; excess tears flood the ducts, "hence the runny nose"', 'https://www.popsci.com/article/science/why-does-crying-make-my-nose-run/'),
             ('tears that do not run down your face dribble into your nose', 'https://www.sciencefocus.com/the-human-body/why-do-we-get-a-runny-nose-after-we-cry')]),
}
DRAWN = ['mites', 'tears']

# the third pair: scripts3.py
from . import scripts3 as _3
S.update(_3.S); DRAWN += _3.DRAWN
