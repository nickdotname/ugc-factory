"""The order of lines and demos. scene: (silence before, [(line or demo, seconds)], silence after)
For a line the number is the gap before it. A name that isn't in lines.json is a demo, and the number is how long it lasts."""
PLAN = {
    1: (.60, [('st-1a', 0), ('open', 1.9), ('st-1b', 0), ('st-1c', .65), ('octave', 1.9)], 1.0),
}
ROOM = {}          # extra silence inside a line: {('st-1b', 'middle,'): .4}
