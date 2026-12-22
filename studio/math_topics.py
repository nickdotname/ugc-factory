"""The math style's menu of explainers, as plain data (no imports): studio/math_video.py draws from it and
studio/nightly.py reads it so the fresh-subject rule sees a new topic the night it is added, not after its first render.

TOPICS: topic -> weight (0 = retired). SIX_BAR: the topics with one 24-beat choreography only (studio/mathviz/lab.py);
they have no 44-beat cut, so the `beats` knob is dropped from their record. OWN: the seeded knob that says which
number / curve / place a topic's video is about (recorded, so the same topic is a different video next time)."""
TOPICS = {
    'integral': 1, 'fourier': 3, 'derivative': 0, 'zeta': 3, 'fold': 2, 'sci8': 1,
    # 2026-12-19, the six-bar bank (Dylan: "different every day"): one weight each to start, the learner takes it from there
    'odds': 2, 'pythag': 2, 'euler': 2, 'darts': 2, 'basel': 2, 'nines': 2, 'birthday': 2, 'mandel': 2,
    'collatz': 2, 'sunflower': 2, 'bezier': 2, 'galton': 2, 'logistic': 2, 'ulam': 2,
    # 2026-12-21, both at 0 until Dylan has seen a sample; set 2 or 3 to switch on:
    'shapes': 0,    # four shapes and their waves drawn at once
    'roll': 0,      # four to six circles rolling in one ring, all on screen from frame 0; a loop with no seam
}
SIX_BAR = ('odds', 'pythag', 'euler', 'darts', 'basel', 'nines', 'birthday', 'mandel', 'collatz', 'sunflower', 'bezier', 'galton', 'logistic', 'ulam', 'shapes', 'roll')
OWN = {'odds': 'side', 'pythag': 'legs', 'euler': 'turn', 'darts': 'darts', 'basel': 'terms', 'nines': 'proof', 'birthday': 'crowd', 'mandel': 'spot',
       'collatz': 'start', 'sunflower': 'rival', 'bezier': 'curve', 'galton': 'rows', 'logistic': 'x0', 'ulam': 'centre', 'shapes': 'sides', 'roll': 'wheels',
       'fold': 'target', 'sci8': 'subject'}
LIVE = [t for t, w in TOPICS.items() if w > 0]
