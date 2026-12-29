#!/usr/bin/env python3
"""what.if.town: "in this town" stories where the song is the point (2026-12-29, Dylan: "more about the music for a section ... a long
enough section to notice it's the point after we hook them in"). Not in the nightly: for review.

    python studio/blox_music.py STORY OUT_DIR --stills          one still for every shot (no voice, no sound)
    python studio/blox_music.py STORY OUT_DIR                   the timed plan as text (--read: by the read voices in studio/voices/bank)
    python studio/blox_music.py STORY[,STORY] OUT_DIR --lines   lines.json: what studio/narrator.py has to read (read_pack)
    python studio/blox_music.py STORY OUT_DIR --film            the finished film

The shape: a hook of 10 to 16 s in which the song is NOT heard (voice and sounds only), then the song at full level with nobody talking, 5 to 11 s,
its words on screen from studio/lyrics.py (confirmed lines only) in the mouth of the one who sings, the town moving on its beat; the rule
pays off inside the song; then one last line that re-reads the first.

A story: song, music (song seconds: from, to), beats (blox_video's: who, text, shots, extra), sing (who has the words, or None), stage:
[(song second, shot)], each held until the next; end: beats after the music; about: one sentence for the comment replies; caption."""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'mathviz')]
import blox_stories as B
S, P, C = B.S, B.P, B.C
ALL = ['red', 'blue', 'kim', 'mayor', 'mail']
ROW = {'red': [-2.15, 2.6, 12], 'kim': [-3.0, -.4, 10], 'blue': [0, 4.4, 0], 'mayor': [2.15, 2.6, -12], 'mail': [3.0, -.4, -10]}
ROW4 = {'red': [-1.25, 4.0, 10], 'mayor': [1.25, 4.0, -10], 'kim': [-3.0, 1.2, 12], 'mail': [3.0, 1.2, -12]}      # the four when Blue is asleep
WIDE = C((0, 2.0, 18.2), (0, 3.0, 1), fov=36); LOW = C((-1.6, .9, 9.5), (0, 2.9, 2)); HIGH = C((1.2, 9.0, 16.5), (0, 1.4, 0), fov=36)


def every(v, who=ALL): return {w: v for w in who}


STORIES = {
    # the secret everybody hears. Pays off in the song: the street already knows it, and wants the rest
    'dreams': dict(song='fixation', music=(96.75, 107.81), sing='blue', caption="in this town, everybody can hear your dreams",
        about="In a town where everyone's dreams play out loud, Blue stays awake for days, falls asleep, and the whole street dances to what he sings in his sleep.",
        beats=[
            ('n', "In this town, everybody can *hear* your dreams.", [S('town', C((2.6, 6.2, 11.5), (0, 1.7, .4)), night=True, who=['mayor'], pos={'mayor': [0, 3.2, 0, 1.55]}, acts={'mayor': 'sleep'}, moods={'mayor': 'closed'}, props=[P('bed', (0, 0, 2.0)), P('speaker', (-3.3, 0, -1), ry=18), P('speaker', (3.3, 0, -1), ry=-18)], extras=8, crowdat=[0, -3.4], line=1.5, crowdmood='shock')], {'sfx': [('siren', .1)]}),
            ('n', "The mayor dreams about *ducks*.", [S('town', 'board', night=True, who=[], card='MAYOR, 3 AM|QUACK')], {}),
            ('n', "So my brother hasn't slept since *Monday*.", [S('kitchen', C((0, 3.2, 7.2), (0, 2.3, -.6)), night=True, who=['blue'], pos={'blue': [0, -1.0, 0]}, moods={'blue': 'shock'}, acts={'blue': 'still'}, props=[P('mug', (x, 1.56, z), s=.7) for x, z in ((-1.5, 1.2), (-.8, 1.45), (0, 1.3), (.8, 1.45), (1.5, 1.2))])], {}),
            ('n', "Last night, I made him warm *milk*.", [S('bedroom', 'bed', night=True, who=['blue', 'red'], pos={'red': [1.4, .6, -100]}, acts={'blue': 'sleep', 'red': 'hold'}, moods={'blue': 'closed', 'red': 'grin'})], {})],
        stage=[(96.75, S('bedroom', 'bed', night=True, who=['blue'], acts={'blue': 'sleep'}, moods={'blue': 'closed'})),
               (98.11, S('town', WIDE, night=True, who=['red', 'kim', 'mayor', 'mail'], pos=ROW4, acts=every('dance'), moods=every('grin'), props=[P('confetti', secs=1.2), P('speaker', (-4.6, 0, -1), ry=18), P('speaker', (4.6, 0, -1), ry=-18)], extras=8, crowdat=[0, -3.6], line=1.7, crowdact='dance', crowdmood='grin')),
               (99.31, S('bedroom', C((3.6, 3.6, 6.4), (-1.6, 2.0, -.6)), night=True, who=['blue'], acts={'blue': 'sleep'}, moods={'blue': 'closed'}, props=[P('eyes', (-2.6, 4.2, -3.2), s=1.2)])),
               (100.53, S('town', LOW, night=True, who=['mayor', 'kim', 'red'], pos={'mayor': [0, 3.2, 0], 'kim': [-1.8, 2.2, 12], 'red': [1.8, 2.2, -12]}, acts=every('jump'), moods=every('grin'), extras=8, crowdat=[0, -3], line=1.6, crowdact='jump', crowdmood='grin')),
               (102.03, S('town', 'board', night=True, who=[], card="WHAT'S THE|REASON")),
               (103.53, S('town', HIGH, night=True, who=['red', 'kim', 'mayor', 'mail'], pos=ROW4, acts=every('dance'), moods=every('grin'), props=[P('speaker', (-4.8, 0, -1), ry=18), P('speaker', (4.8, 0, -1), ry=-18)], extras=8, crowdat=[0, -3.6], line=1.7, crowdact='dance', crowdmood='grin')),
               (105.79, S('town', C((0, 2.7, 7.4), (0, 2.6, 1)), night=True, who=['blue'], pos={'blue': [0, 2.6, 0]}, acts={'blue': 'still'}, moods={'blue': ['closed', 'shock']}, extras=8, crowdat=[0, -2.6], line=1.5, crowdact='still', crowdmood='grin'))],
        end=[('blue', "...how much did you *hear*?", [S('town', 'close', night=True, who=['blue'], focusOn='blue', moods={'blue': 'worried'})], {}),
             ('red', "Go back to *sleep*.", [S('town', C((0, 2.8, 9), (0, 2.4, 1)), night=True, who=['red', 'kim', 'mayor'], pos={'red': [0, 3.4, 0], 'kim': [-1.6, 2.4, 10], 'mayor': [1.6, 2.4, -10]}, moods=every('grin'))], {})]),
    # the sad song is about a pizza, and "baby girl" is the dog
    'badnews': dict(song='wont-be-the-same-again', music=(86.71, 93.57), sing='blue', caption="in this town, bad news has to be sung",
        about="In a town where bad news must be sung, Blue sings his heart out on the street because the dog knocked his pizza into the trash.",
        beats=[
            ('n', "In this town, bad news has to be *sung*.", [S('town', C((0, 2.6, 13), (0, 2.4, 1)), who=['mail', 'red'], pos={'mail': [1.25, 3.6, -14], 'red': [-1.35, 3.2, 40]}, acts={'mail': 'sing'}, moods={'mail': 'sad', 'red': 'shock'}, extras=8, crowdat=[0, -1.6], line=1.4, crowdact='sing', crowdmood='sad')], {}),
            ('n', "My root canal had a *key change*.", [S('kitchen', C((0, 3.3, 7.6), (0, 2.2, -.8)), who=['kim', 'red'], pos={'kim': [1.2, -1.0, -20], 'red': [-1.1, -.9, 20]}, acts={'kim': 'sing', 'red': 'still'}, moods={'kim': 'sad', 'red': 'shock'})], {}),
            ('n', "Then the dog got my brother's *pizza*.", [S('town', C((.2, 2.4, 12.2), (0, 1.8, 2.4)), who=['blue'], pos={'blue': [-1.5, 2.2, 50]}, moods={'blue': 'shock'}, acts={'blue': 'still'}, props=[P('dog', (1.2, 0, 3.0), ry=-150), P('pizza', (.1, .05, 4.6), rx=8)])], {'sfx': [('bark', .4), ('thud', .9)]}),
            ('n', "He didn't say a *word*.", [S('town', 'close', who=['blue'], focusOn='blue', moods={'blue': 'sad'})], {'pause': .2})],
        stage=[(86.71, S('town', C((0, 1.7, 8.2), (0, 2.7, 1.5)), night=True, who=['blue'], pos={'blue': [0, 2.8, 0]}, acts={'blue': 'sing'}, moods={'blue': 'sad'}, props=[P('pizza', (0, .06, 4.4))])),
               (88.21, S('town', WIDE, night=True, who=ALL, pos=ROW, acts=every('sing'), moods=every('sad'), props=[P('pizza', (0, .06, 5.4), s=1.2)], extras=8, crowdat=[0, -2.4], line=1.6, crowdact='sing', crowdmood='sad')),
               (89.55, S('town', C((0, 1.7, 7.6), (0, 1.1, 2.6)), night=True, who=[], props=[P('dog', (0, 0, 3), ry=-90, s=1.2)], extras=8, crowdat=[0, -2.4], line=1.6, crowdact='sing', crowdmood='mad')),
               (90.53, S('town', LOW, night=True, who=['blue', 'kim', 'mayor'], pos={'blue': [0, 3.4, 0], 'kim': [-1.8, 2.2, 14], 'mayor': [1.8, 2.2, -14]}, acts=every('sing'), moods=every('sad'), extras=8, crowdat=[0, -2], line=1.5, crowdact='dance', crowdmood='sad')),
               (92.09, S('town', HIGH, night=True, who=ALL, pos=ROW, acts=every('jump'), moods=every('sad'), props=[P('pizza', (0, .06, 5.4), s=1.2), P('dog', (4.4, 0, 4), ry=-160)], extras=8, crowdat=[0, -2.4], line=1.6, crowdact='jump', crowdmood='sad'))],
        end=[('n', "She said she's *sorry*.", [S('town', C((0, 2.2, 11.5), (0, 1.6, 2.6)), night=True, who=['blue'], pos={'blue': [-1.7, 2.4, 60]}, moods={'blue': 'sad'}, props=[P('dog', (.7, 0, 3), ry=-110)])], {}),
             ('n', "In *B flat*.", [S('town', C((0, 1.9, 11), (.5, 1.3, 3)), night=True, who=[], props=[P('dog', (.4, 0, 3), ry=-90, talk=1, s=1.2)])], {'sfx': [('bark', .7)]})]),
    # the last one up runs the morning, and "up to the set late" is the sunrise
    'late': dict(song='subway-maintenance', music=(54.75, 61.89), sing='blue', caption="in this town, morning can't start until everybody's up",
        about="In a town where the morning cannot start until everyone is awake, everybody stands frozen while Blue strolls in late, and the sun comes up on the drums.",
        beats=[
            ('n', "In this town, morning can't start until *everybody's* up.", [S('town', C((0, 3.2, 14), (0, 2.5, 0)), night=True, who=['mail', 'kim', 'mayor'], pos={'mail': [-2.0, 3.4, 60, .5], 'kim': [0, 2.2, 0], 'mayor': [2.0, 3.0, -40]}, acts={'mail': 'run', 'kim': 'wave', 'mayor': 'still'}, moods=every('worried'), props=[P('clock', (0, 7.0, -2), hour=5.98, s=1.15)], extras=8, crowdat=[0, -3.2], line=1.6, crowdact='still', crowdmood='worried')], {}),
            ('n', "It has been five fifty nine for *nine days*.", [S('town', C((0, 6.4, 8), (0, 7.0, -2)), night=True, who=[], props=[P('clock', (0, 7.0, -2), hour=5.98, s=1.15)])], {'sfx': [('tick', .5), ('tick', 1.2)]}),
            ('n', "The mailman never *landed*.", [S('town', C((1.4, 1.6, 9), (-.2, 2.8, 2.6)), night=True, who=['mail'], pos={'mail': [0, 3, 50, 1.3]}, acts={'mail': 'still'}, moods={'mail': 'worried'}, props=[P('suitcase', (1.5, 1.9, 3.2), rz=30)])], {}),
            ('n', "Everybody's up. Except my *brother*.", [S('bedroom', 'bed', night=True, who=['blue'], acts={'blue': 'sleep'}, moods={'blue': 'smile'})], {}),
            ('n', "And here he *comes*.", [S('town', C((0, 2.0, 8), (0, 2.4, -8)), night=True, who=['blue'], pos={'blue': [0, -12, 0]}, go={'blue': [0, -8]}, acts={'blue': 'walk'}, moods={'blue': 'closed'})], {})],
        stage=[(54.75, S('town', C((0, 2.2, 6), (0, 2.4, -6)), night=True, who=['blue'], pos={'blue': [0, -9, 0]}, go={'blue': [0, -3]}, acts={'blue': 'walk'}, moods={'blue': 'grin'}, extras=8, crowdat=[0, -10], line=2.4, crowdact='still', crowdmood='worried')),
               (57.03, S('town', C((2.2, 2.7, 8.4), (0, 2.0, 2)), night=True, who=['blue', 'kim'], pos={'blue': [.7, 2.9, -30], 'kim': [-1.0, 2.4, 40]}, acts={'blue': 'hold', 'kim': 'carry'}, moods={'blue': 'grin', 'kim': 'worried'}, props=[P('cake', (-.1, 1.55, 3.4), s=.75)])),
               (59.59, S('town', LOW, night=True, who=['blue'], pos={'blue': [0, 3.4, 0]}, acts={'blue': 'sing'}, moods={'blue': 'grin'}, extras=8, crowdat=[0, -2.4], line=1.6, crowdact='still', crowdmood='worried')),
               (61.45, S('town', C((0, 3.0, 16), (0, 4.0, -2), fov=38), who=ALL, pos=ROW, acts=every('jump'), moods=every('grin'), props=[P('sunball', (0, 8.6, -16), s=3)], extras=8, crowdat=[0, -3], line=1.7, crowdact='jump', crowdmood='grin', fx='hit'))],
        end=[('n', "Then he went back for his *hat*.", [S('town', C((0, 2.6, 12), (0, 2.3, 0)), night=True, who=['blue', 'kim', 'mayor'], pos={'blue': [0, 1, 180], 'kim': [-2.0, 3.2, 20], 'mayor': [2.0, 3.2, -20]}, go={'blue': [0, -8]}, acts={'blue': 'walk', 'kim': 'still', 'mayor': 'still'}, moods=every('shock'), extras=6, crowdat=[0, -4], line=2.6, crowdact='still', crowdmood='shock', props=[P('clock', (0, 7.0, -2), hour=5.98, s=1.15)])], {'hold': .5})]),
    # the song itself is the twist: its drums come in when he does. Nothing is taken out or put in: the record does this at 69.28
    'theme': dict(song='prologue', music=(64.91, 74.19), sing=None, caption="in this town, your song plays whenever you walk in",
        about="In a town where everyone has a theme song when they enter a room, Red's always sounded like something was missing, until his brother walks in beside him and is the drums.",
        beats=[
            ('n', "In this town, your *song* plays whenever you walk in.", [S('shop', C((0, 3.4, 10), (0, 2.5, -1)), who=['mayor', 'kim', 'mail'], pos={'mayor': [0, 3.0, 0], 'kim': [-2.2, 1.6, 40], 'mail': [2.2, 1.6, -40]}, acts={'mayor': 'cheer', 'kim': 'cheer', 'mail': 'cheer'}, moods=every('grin'), props=[P('speaker', (-3.9, 0, -.4), ry=22, s=.9), P('speaker', (3.9, 0, -.4), ry=-22, s=.9)])], {'sfx': [('win', .2)]}),
            ('n', "Mine always sounded like something was *missing*.", [S('town', C((0, 2.4, 8), (0, 2.3, -4)), who=['red'], pos={'red': [0, -6, 0]}, go={'red': [0, -2]}, acts={'red': 'walk'}, moods={'red': 'blank'})], {}),
            ('n', "My brother doesn't have *one*.", [S('kitchen', C((0, 3.4, 7.4), (0, 2.1, -.8)), who=['blue', 'mayor'], pos={'blue': [-1.2, -1.0, 0], 'mayor': [1.0, -1.0, -10]}, moods={'blue': 'blank', 'mayor': 'smile'})], {}),
            ('n', "People *sit* on him.", [S('hill', C((1.6, 2.6, 8), (0, 1.6, .6)), who=['mayor', 'blue'], pos={'blue': [0, .8, 0, 0], 'mayor': [0, .5, 0, 1.5]}, sz={'blue': .8}, acts={'mayor': 'sit', 'blue': 'still'}, moods={'mayor': 'smile', 'blue': 'blank'})], {'sfx': [('thud', .3)]}),
            ('n', "Last night, I walked in *first*.", [S('town', C((0, 1.4, 9), (0, 2.4, -6)), night=True, who=['red', 'blue'], pos={'red': [-.9, -9, 0], 'blue': [2.6, -13, 0]}, go={'red': [-.9, -6], 'blue': [2.2, -10]}, acts=every('walk'), moods=every('blank'))], {})],
        # his song has no beat: the street tries to dance to it, gives up, and looks at him. Then Blue
        stage=[(64.91, S('town', C((0, 1.7, 7.4), (0, 2.4, -6)), night=True, who=['red', 'mayor', 'kim'], pos={'red': [0, -7, 0], 'mayor': [2.1, -4.5, -70], 'kim': [-2.1, -4.5, 70]}, go={'red': [0, -3]}, acts={'red': 'walk', 'mayor': ['dance', 'shrug'], 'kim': ['dance', 'shrug']}, moods={'red': 'blank', 'mayor': ['grin', 'worried'], 'kim': ['grin', 'worried']}, extras=8, crowdat=[0, -12], line=2.2, crowdact='idle', crowdmood='blank')),
               (66.55, S('town', C((0, 2.7, 9.6), (0, 2.5, 2)), night=True, who=['mayor', 'kim', 'mail'], pos={'mayor': [0, 3.0, 0], 'kim': [-1.75, 2.0, 12], 'mail': [1.75, 2.0, -12]}, acts={'mayor': ['jump', 'still'], 'kim': 'shrug', 'mail': 'shrug'}, moods={'mayor': ['grin', 'blank'], 'kim': 'blank', 'mail': 'worried'}, extras=8, crowdat=[0, -2], line=1.5, crowdact='still', crowdmood='blank')),
               (67.92, S('town', C((0, 2.6, 11.5), (.2, 2.3, 1)), night=True, who=['red', 'blue'], pos={'red': [-1.0, 2.2, 10], 'blue': [3.4, -3, 0]}, acts={'red': 'down', 'blue': 'walk'}, go={'red': [-1.0, 2.2], 'blue': [1.0, 2.4]}, moods={'red': 'sad', 'blue': 'smile'}, extras=8, crowdat=[0, -4], line=1.7, crowdact='still', crowdmood='blank')),
               (69.28, S('town', WIDE, night=True, who=ALL, pos=ROW, acts=every('jump'), moods=every('grin'), fx='hit', props=[P('confetti'), P('speaker', (-4.7, 0, -1), ry=18), P('speaker', (4.7, 0, -1), ry=-18)], extras=8, crowdat=[0, -3.4], line=1.7, crowdact='jump', crowdmood='shock')),
               (71.46, S('town', C((0, 2.8, 10.6), (0, 2.5, 2)), night=True, who=['red', 'blue'], pos={'red': [-1.0, 2.6, 22], 'blue': [1.0, 2.6, -22]}, acts=every('dance'), moods=every('grin'), extras=8, crowdat=[0, -2.4], line=1.5, crowdact='dance', crowdmood='grin')),
               (73.10, S('town', HIGH, night=True, who=ALL, pos=ROW, acts=every('dance'), moods=every('grin'), props=[P('speaker', (-4.7, 0, -1), ry=18), P('speaker', (4.7, 0, -1), ry=-18)], extras=8, crowdat=[0, -3.4], line=1.7, crowdact='dance', crowdmood='grin'))],
        end=[('blue', "I'm the *drums*?", [S('town', 'close', night=True, who=['blue'], focusOn='blue', moods={'blue': 'shock'})], {}),
             ('red', "You were always the *drums*.", [S('town', 'two', night=True, moods=every('grin'), acts={'red': 'hug', 'blue': 'hug'})], {})]),
    # you cannot sneak out of a song. Talk's bass and drums come in at 15.12: the fridge
    'doors': dict(song='talk', music=(13.15, 22.99), sing=None, caption="in this town, every door plays one note",
        about="In a town where every door plays a note, Blue tries to sneak to the fridge at midnight, and opening it starts the whole song.",
        beats=[
            ('n', "In this town, every door plays one *note*.", [S('town', C((0, 3.0, 13), (0, 2.6, 1)), night=True, who=['blue'], pos={'blue': [0, 4.0, 0]}, acts={'blue': 'still'}, moods={'blue': 'shock'}, props=[P('tinydoor', (x, 0, 1.2), s=1.7) for x in (-3.3, -1.1, 1.1, 3.3)], extras=8, crowdat=[0, -3.4], line=1.6, crowdmood='mad')], {'sfx': [('bell', .5)]}),
            ('n', "So nobody has ever snuck *out*.", [S('bedroom', C((4.8, 3.6, 7.2), (-.8, 2.0, -.4)), night=True, who=['blue', 'red'], pos={'blue': [1.0, 1.4, -40]}, acts={'red': 'sleep', 'blue': 'still'}, moods={'red': 'closed', 'blue': 'worried'})], {}),
            ('n', "My brother has been studying since *March*.", [S('classroom', 'board', who=[], card='BATHROOM: SAFE|FRIDGE: NEVER')], {}),
            ('blue', "I just want *cheese*.", [S('kitchen', 'close', night=True, who=['blue'], focusOn='blue', moods={'blue': 'worried'})], {})],
        stage=[(13.15, S('kitchen', C((-1.2, 3.0, 7.0), (.8, 2.2, -1.6)), night=True, who=['blue'], pos={'blue': [-.6, -.6, 130]}, acts={'blue': 'hold'}, moods={'blue': 'worried'}, props=[P('fridge', (1.4, 0, -2.0), ry=-14)])),
               (15.12, S('town', WIDE, night=True, who=ALL, pos=ROW, acts=every('jump'), moods=every('shock'), fx='hit', props=[P('tinydoor', (x, 0, .6), s=1.7) for x in (-4.4, 4.4)] + [P('fridge', (0, 0, .2))], extras=8, crowdat=[0, -3.4], line=1.7, crowdact='jump', crowdmood='shock')),
               (17.09, S('town', LOW, night=True, who=['kim', 'mayor', 'mail'], pos={'kim': [0, 3.3, 0], 'mayor': [-1.9, 2.2, 14], 'mail': [1.9, 2.2, -14]}, acts=every('dance'), moods=every('grin'), props=[P('tinydoor', (x, 0, .2), s=1.7) for x in (-3.6, 0, 3.6)], extras=8, crowdat=[0, -3], line=1.6, crowdact='dance', crowdmood='grin')),
               (19.06, S('town', C((0, 2.5, 7), (0, 2.5, 2)), night=True, who=['blue'], pos={'blue': [0, 2.6, 0]}, acts={'blue': 'dance'}, moods={'blue': 'grin'}, props=[P('fridge', (2.3, 0, .8), ry=-20), P('tinydoor', (-2.3, 0, .8), s=1.7, ry=14)], extras=8, crowdat=[0, -2.6], line=1.5, crowdact='dance', crowdmood='grin')),
               (21.02, S('town', HIGH, night=True, who=ALL, pos=ROW, acts=every('dance'), moods=every('grin'), props=[P('tinydoor', (x, 0, .6), s=1.7) for x in (-4.4, 4.4)] + [P('fridge', (0, 0, .2))], extras=8, crowdat=[0, -3.4], line=1.7, crowdact='dance', crowdmood='grin'))],
        end=[('kim', "You're *grounded*.", [S('town', 'close', night=True, who=['kim'], focusOn='kim', pos={'kim': [-.95, 4, 10]}, moods={'kim': 'mad'})], {}),
             ('kim', "Again. From the *bathroom*.", [S('town', C((0, 2.7, 9.4), (0, 2.4, 1)), night=True, who=['kim', 'blue'], pos={'kim': [-1.0, 3.2, 20], 'blue': [1.1, 3.2, -30]}, acts={'kim': 'point'}, moods={'kim': 'grin', 'blue': 'shock'}, props=[P('fridge', (2.9, 0, 0), ry=-20)])], {})]),
    # the quiet one gets a speaker. Fixation's drums and bass come in at 32.12, 11 dB up: the snow
    'weather': dict(song='fixation', music=(30.12, 40.10), sing=None, caption="in this town, the loudest person picks the weather",
        about="In a town where the loudest person chooses the weather, Blue only whispers, so his brother brings him a speaker and it snows on the drop.",
        beats=[
            ('n', "In this town, the loudest person picks the *weather*.", [S('town', C((0, 2.8, 12.5), (0, 2.7, 1)), who=['mayor', 'kim', 'mail'], pos={'mayor': [0, 3.6, 0], 'kim': [-2.0, 2.4, 30], 'mail': [2.0, 2.4, -30]}, acts={'mayor': 'cheer', 'kim': 'cheer', 'mail': 'cheer'}, moods=every('mad'), props=[P('sunball', (0, 8.2, -12), s=2.4)], extras=8, crowdat=[0, -2.4], line=1.5, crowdact='cheer', crowdmood='mad')], {'sfx': [('siren', .1)]}),
            ('n', "It's been *sunny* for eleven years.", [S('town', 'board', who=[], card='MAYOR 4,015|EVERYONE 0')], {}),
            ('n', "My brother wants *snow*. He whispers.", [S('town', C((.3, 2.6, 9.4), (0, 2.2, 2)), who=['blue'], pos={'blue': [0, 2.8, 0]}, acts={'blue': 'carry'}, moods={'blue': 'sad'}, props=[P('sign', (0, 1.15, 3.9), text='SNOW?', w=1.5, h=.6)])], {}),
            ('n', "So I got him something *louder*.", [S('town', C((0, 2.4, 16.5), (0, 3.4, 0)), who=['red', 'blue'], pos={'red': [-1.7, 4.4, 40], 'blue': [1.7, 4.4, -40]}, moods={'red': 'grin', 'blue': 'shock'}, acts={'red': 'point'}, props=[P('speaker', (0, 0, .6), s=1.5, on=False)])], {})],
        stage=[(30.12, S('town', C((.6, 2.4, 12.5), (0, 2.8, 1)), who=['blue'], pos={'blue': [-1.3, 3.2, 60]}, acts={'blue': 'hold'}, moods={'blue': 'worried'}, props=[P('speaker', (1.2, 0, .6), s=1.2, ry=-20, on=False)])),
               (32.12, S('town', WIDE, who=ALL, pos=ROW, acts=every('jump'), moods=dict(every('shock'), blue='grin', red='grin'), fx='hit', props=[P('snow', (0, 0, 2)), P('speaker', (-4.7, 0, -1), s=1.2, ry=16), P('speaker', (4.7, 0, -1), s=1.2, ry=-16)], extras=8, crowdat=[0, -3.2], line=1.7, crowdact='jump', crowdmood='shock')),
               (34.12, S('town', LOW, who=['blue', 'red', 'kim'], pos={'blue': [0, 3.4, 0], 'red': [-1.9, 2.2, 14], 'kim': [1.9, 2.2, -14]}, acts=every('dance'), moods=every('grin'), props=[P('snow', (0, 0, 2))], extras=8, crowdat=[0, -2.4], line=1.5, crowdact='dance', crowdmood='grin')),
               (36.11, S('town', C((0, 2.5, 7), (0, 2.6, 2)), who=['mayor'], pos={'mayor': [0, 2.6, 0]}, acts={'mayor': 'dance'}, moods={'mayor': 'grin'}, props=[P('snow', (0, 0, 2))], extras=8, crowdat=[0, -2.6], line=1.5, crowdact='dance', crowdmood='grin')),
               (38.11, S('town', HIGH, who=ALL, pos=ROW, acts=every('dance'), moods=every('grin'), props=[P('snow', (0, 0, 2)), P('speaker', (-4.7, 0, -1), s=1.2, ry=16), P('speaker', (4.7, 0, -1), s=1.2, ry=-16)], extras=8, crowdat=[0, -3.2], line=1.7, crowdact='dance', crowdmood='grin'))],
        end=[('n', "It has been snowing for *six weeks*.", [S('town', C((0, 2.6, 12), (0, 2.2, 1)), who=['mayor', 'kim', 'blue'], pos={'mayor': [-1.8, 3, 15, -.9], 'kim': [1.8, 3, -15, -.9], 'blue': [0, 3.4, 0, -.9]}, moods=every('blank'), acts=every('still'), props=[P('snow', (0, 0, 2)), P('snow', (0, 3, 4))], extras=8, crowdat=[0, -2.4, -.9], line=1.6, crowdact='still', crowdmood='blank')], {}),
             ('blue', "...*sun*?", [S('town', 'close', who=['blue'], focusOn='blue', moods={'blue': 'worried'}, props=[P('snow', (0, 0, 4))])], {})]),
}


def packs(name): return {'blox-%s_%s' % (name, k): [(CAST[w], w, t) for w, t, _s, _x in STORIES[name][part]] for k, part in (('a', 'beats'), ('z', 'end'))}


CAST = {'n': 'narrator', 'red': 'narrator', 'blue': 'blue', 'kim': 'woman', 'mayor': 'elder', 'mail': 'kid'}          # as blox_video's: the page's own storytellers
AIR = .10                                               # after the last joke word the song is there


def spec(name, tmp=None):
    """-> (what story.html draws, the plan as text, [(wav, at, seconds)], [(sound, at)], where the song starts and stops in the film).
    tmp: the read voices are used (studio/voices/bank); without it the spoken parts are timed by estimate. The song's part is exact."""
    import blox_video as V, lyrics
    st = STORIES[name]; song_dir = os.path.join(HERE, 'songs', st['song']); a, b = st['music']; song = json.load(open(os.path.join(song_dir, 'song.json'))); tell = None
    if tmp:
        import voice
        def tell(pack, lines, d): os.makedirs(d, exist_ok=True); return voice.perform(pack, lines, d)
    V.STORIES[name + '_a'] = dict(counter=None, beats=st['beats']); V.STORIES[name + '_z'] = dict(counter=None, beats=st['end'])
    A, va, sa = V.build(name + '_a', tmp and os.path.join(tmp, 'a'), None, tell); Z, vz, sz = V.build(name + '_z', tmp and os.path.join(tmp, 'z'), None, tell)
    A['words'][0]['t0'] = 0.0                            # the cover already says something
    last = max(w['t1'] for w in A['words']); t0 = round((max(o + d for _w, o, d in va) if va else last) - (.05 if va else 0) + AIR, 3)
    for x in A['shots']: x['t1'] = min(x['t1'], t0)
    A['shots'][-1]['t1'] = t0; dt = t0 - a; t9 = b + dt
    mid = [dict(sh, t0=round(s + dt, 3), t1=round((st['stage'][i + 1][0] if i + 1 < len(st['stage']) else b) + dt, 3)) for i, (s, sh) in enumerate(st['stage'])]
    ws = []
    if st['sing']:
        W = [w for w in lyrics.words(song_dir, a, b + .35) if w[1] < b - .1]
        for g, (x, y, hand) in enumerate(lyrics.cards(W, b)):
            for i, w in enumerate(hand): ws.append(dict(t0=round(w[1] + dt, 3), t1=round((hand[i + 1][1] if i + 1 < len(hand) else y) + dt, 3), w=w[0].upper().strip('.,'), k=0, c=st['sing'], g='s%d' % g))
    late = lambda q: dict(q, t0=round(q['t0'] + t9, 3), t1=round(q['t1'] + t9, 3)); beat = min(song['beat_times'], key=lambda x: abs(x - st['stage'][-1][0]))
    out = dict(shots=A['shots'] + mid + [late(x) for x in Z['shots']], words=[dict(w, t1=min(w['t1'], t0)) for w in A['words']] + ws + [dict(late(x), g='z%s' % x['g']) for x in Z['words']], counter=None, dur=round(t9 + Z['dur'] - .5, 2), light='day', seed=7, scale=1,
               credit='%s · @close__quarters' % song['title'], creditsize=46, beat=dict(at=beat + dt, spb=60 / song['tempo']))
    voices = [(w, o, d) for w, o, d in va] + [(w, o + t9, d) for w, o, d in vz]; sounds = [(x[0], x[1]) + tuple(x[2:]) for x in sa] + [(x[0], x[1] + t9) + tuple(x[2:]) for x in sz]
    when = [w['t0'] for w in A['words']]
    text = ['%s | %s %.2f-%.2f | talk %.1f s, song %.1f s, whole %.1f s%s' % (name, st['song'], a, b, t0, b - a, out['dur'], '' if tmp else ' (talk times are estimates)')] + ['         %s: %s' % (w, t) for w, t, _, _ in st['beats']] + ['  %5.1f  SONG %.2f  %s' % (s + dt, s, ', '.join(sorted({str(v) for v in (sh.get('acts') or {}).values()} | ({'crowd ' + sh['crowdact']} if sh.get('crowdact') else set())))) for s, sh in st['stage']] + ['  sung   ' + ' / '.join(' '.join(x['w'] for x in ws if x['g'] == g) for g in dict.fromkeys(x['g'] for x in ws))] * bool(ws) + ['  %5.1f  after  %s: %s' % (t9, w, t) for w, t, _, _ in st['end']]
    return out, '\n'.join(text), voices, sounds, (t0, t9)


def level(w, lufs=-15.0, top=.80, SR=48000):
    """A voice at one loudness, its peaks held under `top` by a gain that moves slowly (nothing is clipped)."""
    import numpy as np
    r = subprocess.run(['ffmpeg', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=w.tobytes(), capture_output=True).stderr.decode(errors='replace')
    now = [float(x.split()[1]) for x in r.split('\n') if x.strip().startswith('I:')][-1]; w = w * 10 ** ((lufs - now) / 20); n = int(.004 * SR); k = len(w) // n + 1
    e = np.array([np.abs(w[i * n:(i + 1) * n]).max() if i * n < len(w) else 0. for i in range(k)]); g = np.minimum(1, top / np.maximum(e, 1e-6)); g = np.array([g[max(0, i - 2):i + 3].min() for i in range(k)])
    for i in range(1, k): g[i] = min(g[i], g[i - 1] + .012)
    return (w * np.interp(np.arange(len(w)), (np.arange(k) + .5) * n, g)[:, None]).astype('float32')


def sound(name, voices, sounds, song, dur, tmp, out):
    """Voices and effects, no music, until the song; then the record as it is, at full level, nothing over it, to the end of its phrase."""
    import numpy as np, sfx, voice
    SR = 48000; y = np.zeros((int(dur * SR) + SR, 2), 'float32'); st = STORIES[name]
    def rd(p, *pre): r = subprocess.run(['ffmpeg', '-v', 'error', *pre, '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout; return np.frombuffer(r, 'float32').reshape(-1, 2)
    def put(w, at, g=1.0): k = int(round(at * SR)); y[k:k + len(w)] += w[:max(0, len(y) - k)] * g
    m = rd(os.path.join(HERE, 'songs', st['song'], 'master.ogg'), '-ss', '%.4f' % st['music'][0], '-t', '%.4f' % (song[1] - song[0])).copy()
    k = int(.004 * SR); m[:k] *= np.linspace(0, 1, k)[:, None]; k = int(.09 * SR); m[-k:] *= np.linspace(1, 0, k)[:, None]; put(m, song[0])
    for w, o, d in voices: put(level(rd(w)), o)
    fx = sfx.track([e for e in sounds if not song[0] - .05 < e[1] < song[1]], dur, os.path.join(tmp, 'fx.wav'))
    if fx: put(rd(fx), 0, 10 ** (-10 / 20))
    y = y[:int(dur * SR)]; talk = np.ones(len(y), bool); talk[int(song[0] * SR):int(song[1] * SR)] = False; print('peaks: talk %.2f, song %.2f' % (np.abs(y[talk]).max(), np.abs(y[~talk]).max()))
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', out], input=np.clip(y, -1, 1).astype('float32').tobytes()); return out


def film(name, out):
    tmp = tempfile.mkdtemp(prefix='bloxmusic-'); sp, text, voices, sounds, song = spec(name, tmp); print(text, flush=True); j = os.path.join(tmp, 'v.json'); vid = os.path.join(tmp, 'v.mp4')
    json.dump(dict(sp, out=vid), open(j, 'w'), ensure_ascii=False); wav = sound(name, voices, sounds, song, sp['dur'], tmp, os.path.join(tmp, 'a.wav'))
    env = dict(os.environ); env.setdefault('HYPERFRAMES_BROWSER_PATH', '/usr/bin/google-chrome'); r = subprocess.run([sys.executable, os.path.join(HERE, 'animkit', 'skills', 'blox', 'build_story.py'), j], env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit(r.stdout[-2000:] + r.stderr[-2000:])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], check=True)
    st = STORIES[name]; json.dump(dict(style='blox_music', story=name, song=st['song'], music=st['music'], song_at=song, caption=st['caption'], about=st['about'], plan=text), open(out.replace('.mp4', '.json'), 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    n, out = sys.argv[1], os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True)
    if '--lines' in sys.argv: json.dump({p: [[w, t] for w, _x, t in L] for q in n.split(',') for p, L in packs(q).items()}, open(os.path.join(out, 'lines.json'), 'w')); sys.exit()
    if '--film' in sys.argv: film(n, os.path.join(out, n + '.mp4')); sys.exit()
    read = '--read' in sys.argv; sp, text, *_ = spec(n, tempfile.mkdtemp(prefix='bloxmusic-') if read else None); print(text)
    if '--stills' in sys.argv:
        j = os.path.join(out, n + '.json'); json.dump(dict(sp, out=os.path.join(out, n + '.mp4')), open(j, 'w'), ensure_ascii=False); i = sys.argv.index('--stills'); q = sys.argv[i + 1] if len(sys.argv) > i + 1 and sys.argv[i + 1][:1].isdigit() else ','.join('%.2f' % (x['t0'] + (x['t1'] - x['t0']) * .6) for x in sp['shots'])
        r = subprocess.run([sys.executable, os.path.join(HERE, 'animkit', 'skills', 'blox', 'build_story.py'), j, '--snap', q], env=dict(os.environ, HYPERFRAMES_BROWSER_PATH=os.environ.get('HYPERFRAMES_BROWSER_PATH', '/usr/bin/google-chrome')), capture_output=True, text=True); print(r.stdout[-300:], r.stderr[-900:])
