"""What is said in the town2 films, by whom (Chatterbox readings in studio/voices/bank, read once on a runner), and the song's place.
    python studio/town2/story.py lines OUT      lines.json for studio/narrator.py (read_pack)"""
import json, os, sys
SAY = {  # who, voice, words. Red is the page's storyteller
    'sun': [('red', 'narrator', "The sun isn't automatic. Somebody has to pull it up."), ('farmer', 'elder', "Whose turn is it?"), ('red', 'narrator', "Blue."),
            ('blue', 'blue', "Can I let go now?"), ('red', 'narrator', "No. You have to hold it."), ('blue', 'blue', "Hold it?")],
    'weather': [('red', 'narrator', "Whoever's loudest picks the weather."), ('mayor', 'suit', "Sunny!"), ('red', 'narrator', "It's been summer for nine years."), ('blue', 'blue', "...snow?"), ('red', 'narrator', "Louder."),
                ('mayor', 'suit', "...encore?"), ('blue', 'blue', "...summer?")]}
SONG = {'sun': ('subway-maintenance', 56.97, 65.93), 'weather': ('fixation', 30.12, 40.10)}
pack = lambda n: 'town2-' + n
if __name__ == '__main__': os.makedirs(sys.argv[2], exist_ok=True); json.dump({pack(n): [[v, t] for _w, v, t in L] for n, L in SAY.items()}, open(os.path.join(sys.argv[2], 'lines.json'), 'w'))
