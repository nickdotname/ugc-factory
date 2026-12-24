"""The films of `houses` (studio/houses_video.py): "pick one, each has a catch", a series for @what.if.town.

SHOTS: (shot, length in beats of the song, extra). LINES: (shot, beat inside it, words): the narrator, dry and short. TAGS: (shot, beat, the
small sign beside the letter): it tells the story to somebody with the sound off. BEDS: how the song is heard, from which beat (names: BEDS in
history_video.py). The rules: one idea a house; lovely first; the catch is SEEN before it is said; the letter always on screen; the same
person moves in everywhere; the drop is a whole number of 16-beat phrases in; the last shot is the four from above again, then the empty lot,
whose house the top comment designs (the only ask, and it is the show)."""

STORIES = {
    'houses': dict(film='four_houses', song='talk', title='Four houses. Free rent for a year. Pick one.', voice='bm_george', speed=1.15,
        shots=[('hook', 8, dict(stack=('FOUR HOUSES', 'FREE RENT FOR A YEAR', 'PICK ONE'))),
               ('a1', 5, dict(house='A')), ('a2', 5, dict(house='A')), ('a3', 6, dict(house='A')), ('a4', 4, dict(house='A')),
               ('b1', 5, dict(house='B')), ('b2', 5, dict(house='B')), ('b3', 7, dict(house='B')), ('b4', 3, dict(house='B')),
               ('c1', 5, dict(house='C')), ('c2', 5, dict(house='C')), ('c3', 4, dict(house='C')), ('c4', 6, dict(house='C')),
               ('d1', 5, dict(house='D')), ('d2', 7, dict(house='D')), ('d3', 3, dict(house='D', drop=True)), ('d4', 4, dict(house='D')), ('d5', 5, dict(house='D')),
               ('after', 9, {}), ('lot', 7, dict(stack=('TOP COMMENT', 'DESIGNS', "TOMORROW'S HOUSE")))],
        lines=[('hook', .1, 'Four houses. Free rent for a year. Pick one.'),
               ('a1', .5, 'A. The beach house.'), ('a2', .4, 'Sea view from every room.'), ('a4', .4, 'Twice a day.'),
               ('b1', .5, 'B. The treehouse.'), ('b2', .3, 'Fresh air. No neighbours.'), ('b3', .4, "That's the lift."), ('b4', .1, "He's doing his best."),
               ('c1', .5, 'C. The mansion. Four hundred rooms.'), ('c3', .4, 'One bathroom.'), ('c4', 1.4, 'No map.'),
               ('d1', .5, 'D. The city apartment.'), ('d2', .3, 'Cheap. Cosy. Quiet.'), ('d2', 4.3, 'Mostly.'), ('d5', .4, 'Every single night.'),
               ('after', 2.4, 'Still happy with your pick?'), ('lot', .8, "Top comment designs tomorrow's house.")],
        tags=[('a3', .6, 'HIGH TIDE 1 OF 2'), ('a4', 2.6, 'HIGH TIDE 2 OF 2'), ('b3', 0, 'DAY 1'), ('b3', 2, 'DAY 4'), ('b3', 4, 'DAY 9'), ('b3', 6, 'DAY 17'), ('b4', .8, '1 METRE UP'),
              ('c2', 0, 'ROOM 12'), ('c2', 1, 'ROOM 37'), ('c2', 2, 'ROOM 58'), ('c2', 3, 'ROOM 91'), ('c2', 4, 'ROOM 126'), ('c3', 0, 'ROOM 173'), ('c3', 1, 'ROOM 204'), ('c3', 2, 'ROOM 205'), ('c3', 3, 'ROOM 288'), ('c4', 0, 'ROOM 288'), ('c4', 3.4, 'ROOM 399'),
              ('d4', 0, 'NIGHT 1'), ('d5', 0, 'NIGHT 2'), ('d5', 1, 'NIGHT 3'), ('d5', 2, 'NIGHT 4'), ('d5', 3, 'NIGHT 5'), ('d5', 4, 'NIGHT 365')],
        beds=[(0, 'far'), (73, 'wood'), (76, 'near'), (79, 'stop'), (80, 'drop')],
        sounds=[('hook', 0, 'pop', .5), ('hook', .9, 'pop', .5), ('hook', 1.7, 'pop', .5), ('hook', 2.5, 'pop', .5), ('a1', 0, 'chime', .35), ('a1', .2, 'wave', .5), ('a1', 3.2, 'wave', .45), ('a2', 1.5, 'wave', .35), ('a2', 3.5, 'wave', .6), ('a3', 0, 'boom', .8), ('a3', 0, 'wave', 1.0), ('a3', .1, 'crash', .35), ('a3', 1.6, 'wave', .9), ('a3', 3.4, 'wave', .7), ('a4', 1, 'pop', .35), ('a4', 2.3, 'wave', .8),
                ('b1', 0, 'chime', .35), ('b2', 1, 'ding', .8), ('b2', 2, 'creak', .4), ('b3', 0, 'creak', .3), ('b3', 2, 'tick', .5), ('b3', 4, 'tick', .5), ('b3', 6, 'tick', .5), ('b3', 3.3, 'creak', .3), ('b4', 1.4, 'creak', .25),
                ('c1', 0, 'chime', .35), ('c1', 1, 'whoosh', .3)] + [('c2', i * .5, 'tick', .35) for i in range(10)] + [('c3', i, 'knock', .8) for i in range(4)] + [('c3', i + .1, 'creak', .3) for i in range(4)] + [('c4', .5, 'whoosh', .6), ('c4', 3.4, 'chime', .8),
                ('d1', 0, 'chime', .3), ('d2', 5, 'crack', .5), ('d2', 6, 'crack', .8), ('d2', 6.5, 'creak', .7), ('d3', 0, 'boom', 1.0), ('d3', 0, 'crash', .7), ('d3', 1.3, 'thud', .7), ('d4', 0, 'cheer', .35)] + [('d5', i, 'boing', .28) for i in range(5)] + [('after', 0, 'whoosh', .4), ('lot', 0, 'whoosh', .4), ('lot', 2.2, 'ding', .5)]),
}
