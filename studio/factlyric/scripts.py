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

# the second three (2026-12-25). `gaps`: the silence after each line, where the picture has something to do in it
S.update({
    'brain': dict(
        song='fixation', sung=103.5, end=111.22, clear=1.9, gaps=[.75, 1.0, 1.70, .09],
        lines=['Your brain has never seen daylight.', 'It floats in salt water, in the dark.', 'Poke it. No pain.', 'So you are a wet lump that has never been outside.'],
        hook="Stuck in my own head like it's treason", rows=[['Stuck in my', 'own head'], ["like it's", 'treason,'], ["still thinkin'", 'bout stress'], ["while I'm", 'breathing.'], ["Can't go", 'outside,'], ['it be', 'freezing']],
        fact='The brain sits inside the skull, a hard barrier to the outside, afloat in a clear watery fluid with sodium and chloride in it, and has no pain receptors of its own.',
        src=[('housed inside the skull, "a hard barrier between the brain and the outside world"; "it floats in cerebrospinal fluid"; it "doesn\'t have pain receptors". Read as pain only: that it cannot feel a touch was not found, so it is not said', 'https://www.brainfacts.org/thinking-sensing-and-behaving/pain/2021/why-doesnt-the-brain-have-nociceptors-020321'),
             ('99% water, with sodium and chloride (so: salt water); its net weight in the fluid is that of 25 to 50 g', 'https://en.wikipedia.org/wiki/Cerebrospinal_fluid')]),
    'voice': dict(
        song='subway-maintenance', sung=59.56, end=67.9, clear=.24, gaps=[.55, .60, .65, .09],
        lines=['There are two wet flaps in your throat.', 'They slap together over a hundred times a second.', 'Every word you ever said is chopped air.', 'And you think you do the talking.'],
        hook="I'm the main show, yeah I show up to the set late", rows=[["I'm the", 'main show,'], ['yeah I show up', 'to the set', 'late.'], ['Take your', 'girl home'], ["while you're just", 'tryna get laid.'], ["Yeah I'm", 'talking out', 'of nothing.'], ["I'm down in", 'the dumps'], ["while I'm", 'simply bluffing.']],
        fact='The voice is two vocal folds closing on the breath, about 110 times a second in men and 180 to 220 in women: each closing cuts the column of air and lets out a pulse; tongue and lips make words of the buzz.',
        src=[('"110 cycles per second (men)", "180 to 220 (women)"; "closure of the vocal folds cuts off the air column and releases a pulse of air"; the pulses are "really just a buzzy sound"; the articulators "produce recognizable words"', 'https://voicefoundation.org/health-science/voice-disorders/anatomy-physiology-of-voice-production/understanding-voice-production/')]),
    'thoughts': dict(
        song='wont-be-the-same-again', sung=81.62, end=91.0, clear=.24, gaps=[.45, .45, .50, .50, .09],
        lines=['There is a snail in your ear.', "That's its real name.", 'It is full of water and tiny hairs.', 'And in many ears, it hums.', 'All by itself, for nobody. So now...'],
        hook="I'm stuck awake at night, can't even listen to my thoughts anymore", rows=[["I'm stuck", 'awake', 'at night,'], ["can't even", 'listen to'], ['my thoughts', 'anymore'], ["I'm", 'crying,'], ['cause we', 'could have been'], ['so much', 'more.'], ['Baby girl', 'you threw', 'it away']],
        fact='The part of the ear that hears is the cochlea, Greek for snail: a coil filled with a watery liquid and rows of hair cells. In about a third to a half of people it gives off a faint sound of its own that a sensitive microphone in the ear can pick up.',
        src=[('"cochlea is Greek for snail"; "filled with a watery liquid"; hair cells in four rows; "a healthy cochlea generates and amplifies sound"', 'https://en.wikipedia.org/wiki/Cochlea'),
             ('spontaneous emissions: "without external stimulation", "measurable with sensitive microphones"; "at least one can be detected in approximately 35-50% of the population" (so: many ears, not all). Most people never notice theirs: the sleeplessness is the song\'s, not the fact\'s', 'https://en.wikipedia.org/wiki/Otoacoustic_emission'),
             ('"sound signals from the inner ear that are not evoked by external stimuli"', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10514821/')]),
})
DRAWN += ['brain', 'voice', 'thoughts']
