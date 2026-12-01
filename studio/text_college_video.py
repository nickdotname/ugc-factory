#!/usr/bin/env python3
"""The text page in a broke college kid's voice (style notes_college, @dining.hall.philosopher): the same still cards as
studio/text_video.py (setup over payoff when the line has both, 7-9 s, no song label on the card), with its own
line bank (studio/notes/college.txt, ids c001...), its own memory of used lines (campaigns/notes_college/recipes.json)
and its own gradients: mint, sky, tangerine and lilac, which no other page uses (the cream paper card was retired
2026-12-01: still gradient cards only).

    python studio/text_college_video.py SONG_DIR SEED OUT.mp4
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import text_video as T

T.BANK = os.path.join(HERE, 'notes', 'college.txt')
T.RECIPES = os.path.join(T.REPO, 'campaigns', 'notes_college', 'recipes.json')
T.PREFIX = 'c'
T.HANDLE = 'dining.hall.philosopher'
T.LOOK_W = {'mint': 2, 'sky': 2, 'tangerine': 2, 'lilac': 2}
T.INK_W = {'white': 3, 'black': 2}
T.FACE_W = {'round': 3, 'strong': 2, 'tall': 1}

if __name__ == '__main__':
    T.run()
