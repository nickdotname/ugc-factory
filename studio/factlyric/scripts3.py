"""The third pair (2026-12-25): the series leaves the body. An animal and a thing everybody does. Same shape as scripts.py, which takes them in."""

S = {
    # the last spoken sentence is finished by "Walk to the Uber": everything sung is about HER evening, and the last lines are the next man's
    'mantis': dict(
        song='subway-maintenance', sung=54.72, end=64.42, clear=.16, gaps=[.40, .55, .80, .09],
        lines=['On a mantis date, the girl sometimes eats the guy.', 'She starts with his head.', 'The rest of him stays on the date.', "And when she's done, she'll just..."],
        hook='Walk to the Uber, talking about the next date', rows=[['Walk to', 'the Uber,'], ['talking about', 'the next date.'], ['Got a', 'full platter,'], ["yeah I'm eating", 'from the', 'best plate.'], ["I'm the", 'main show,'], ['yeah I show up', 'to the set', 'late.'], ['Take your', 'girl home'], ["while you're just", 'tryna get laid.']],
        fact='In some mantis species the female eats some of the males that come to mate, often head first, and a male without a head can still go on mating.',
        src=[('"in about a quarter of the encounters where a male approaches a female, he gets eaten" (so: sometimes); females use on males the head bite they use on prey; "some males are able to mount a female and initiate mating even after getting their heads completely bitten off"', 'https://www.pbs.org/newshour/science/praying-mantis-hanky-panky-is-way-weirder-than-you-think'),
             ('"She\'ll bite the head off of her mate and eat it--but the mating process continues unabated"; one male moved for about eight hours without a head', 'https://ucanr.edu/blog/bug-squad/article/yes-it-happens-sexual-cannibalism-praying-mantids'),
             ('how often differs a lot between species, up to about 46% of mating attempts in one, never in some; well-fed females hardly do it', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC3338837')]),
    # the toilet sings it: "every night I'm sitting here" is simply true of a toilet
    'flush': dict(
        song='wont-be-the-same-again', sung=92.9, end=99.21, clear=.30, gaps=[.35, .35, .55, .60, .30, .09],
        lines=['When a toilet flushes, a cloud comes out.', "You can't see it.", 'It can climb almost five feet in eight seconds.', 'Then some of it lands on things.', 'So we asked the toilet.', 'It said...'],
        hook="I don't care, I don't give a fuck, I don't care", rows=[["I don't", 'care,'], ["I don't give", 'a fuck,'], ["I don't", "care, it's just"], ['every night', "I'm sitting here"], ['trying not to', 'get another', 'beer']],
        fact='A flush throws tiny drops, too small to see, into the air above the bowl: 1.5 m up within 8 seconds in a laser test of a public toilet without a lid. The largest settle on surfaces within seconds.',
        src=[('"tiny water droplets, invisible to the naked eye"; "4.9 feet (1.5 meters) above the toilet within 8 seconds"; "the largest droplets tend to settle onto surfaces within seconds". A lidless public toilet with a strong valve, so: CAN climb', 'https://www.colorado.edu/today/2022/12/08/cu-scientists-shine-light-what-comes-when-you-flush'),
             ('the same height; toilet aerosol on a toothbrush cannot be ruled out, most of what lives there comes from the mouth, and there is no evidence of harm. So nothing is said about germs or illness, and the toothbrush is only in the picture', 'https://www.popsci.com/health/how-gross-is-it-to-leave-a-toothbrush-exposed-bathroom-toilet/')]),
}
DRAWN = ['mantis', 'flush']
