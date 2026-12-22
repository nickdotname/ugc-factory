#!/usr/bin/env python3
"""The band's one-take (bandtake.html, style `bandtake`, close__quarters, 2026-12-21). One copy of everything shared: the
STYLE KIT (renderer, rooms, the duo) is trip.html's, the signs, the dance and the camera with its stunts triptake.html's."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))

DEFAULTS = {'scenes': [], 'beats': [], 'phrases': [], 'title': '', 'artist': 'Close Quarters', 'album': 'EDUCATION', 'seed': 7, 'dur': 2.0,
            'scale': 0.75, 'mb': 4, 'duo': 'santa', 'palette': 'edu', 'credit': ''}


def between(s, a, b):
    i = s.index(a); return s[i:s.index(b, i)]


def once(s, a, b):
    if s.count(a) != 1: sys.exit('the shared kit changed: %r is there %d times' % (a[:60], s.count(a)))
    return s.replace(a, b)


def moods(kit):
    """trip.html's kit with five more painted faces for the duo (sing, grin, flat, smug, cross): it has calm, curious and
    panic, and two people who never open their mouths can't carry a song or a joke. trip.html itself stays as it is."""
    kit = once(kit, "for (const m of ['calm', 'curious', 'panic'])", "for (const m of ['calm', 'curious', 'panic', 'sing', 'grin', 'flat', 'smug', 'cross'])")
    kit = once(kit, "eh = panic ? 33 : cur ? 14 : 19;", "eh = panic ? 33 : cur ? 14 : mood === 'flat' ? 9 : mood === 'smug' || mood === 'cross' ? 12 : mood === 'sing' ? 25 : 19;")
    kit = once(kit, "tl = panic ? -16 : 5;", "tl = panic ? -16 : mood === 'cross' ? 30 : mood === 'flat' ? 2 : mood === 'sing' ? -9 : 5;")
    kit = once(kit, "const by = Y(.15) - (panic ? 30 : ", "const by = Y(.15) - (panic ? 30 : mood === 'sing' || mood === 'grin' ? 16 : mood === 'smug' ? (s > 0 ? 24 : -4) : mood === 'cross' ? -9 : ")
    mouth = """else if (mood === 'sing') { g.fillStyle = '#a8483a'; g.beginPath(); g.ellipse(512, my + 8, 68, 47, 0, 0, 7); g.fill(); g.fillStyle = '#3a0d0c'; g.beginPath(); g.ellipse(512, my + 8, 57, 38, 0, 0, 7); g.fill(); g.save(); g.clip(); g.fillStyle = '#fffdf6'; g.fillRect(450, my - 34, 124, 20); g.fillStyle = '#c4574c'; g.beginPath(); g.ellipse(512, my + 46, 40, 20, 0, 0, 7); g.fill(); g.restore(); }
    else if (mood === 'grin') { const m = () => { g.beginPath(); g.moveTo(446, my - 16); g.quadraticCurveTo(512, my - 2, 578, my - 16); g.quadraticCurveTo(512, my + 62, 446, my - 16); }; m(); g.fillStyle = '#fffdf6'; g.fill(); g.strokeStyle = '#6d2a1f'; g.lineWidth = 7; g.stroke(); }
    else if (mood === 'flat' || mood === 'cross') { stroke(g, mood === 'flat' ? [[472, my + 2], [512, my + 2], [552, my + 2]] : [[470, my + 14], [512, my - 4], [554, my + 14]], '#6d2a1f', 9); stroke(g, [[490, my + 26], [512, my + 28], [534, my + 26]], 'rgba(190,96,80,.6)', 9); }
    else if (mood === 'smug') { stroke(g, [[474, my + 6], [520, my + 8], [566, my - 20]], '#6d2a1f', 9); stroke(g, [[490, my + 24], [518, my + 26], [544, my + 16]], 'rgba(190,96,80,.6)', 9); }
    else { stroke(g, cur ? """
    return once(kit, "else { stroke(g, cur ? ", mouth)


def page():
    read = lambda n: (HERE / n).read_text(encoding='utf-8')
    trip, take, html = read('trip.html'), read('triptake.html'), read('bandtake.html')
    i = trip.index('#  SCENE (ugc-factory)'); kit = moods(trip[:trip.rindex('\n// ####', 0, i) + 1])
    signs = between(take, 'const SC = SPEC.scale', '// ------------------------------------------------------------ the places:')
    core = between(take, '// ------------------------------------------------------------ the take:', '// how far gone the trip is')
    # each place says where its way out is (a corridor's far end, a roof's edge), and may bring its own camera
    core = core.replace('GATE[', '(a.gate || GATE)[').replace('chain.push(Object.assign(info, sc, { g, pos, yaw, i, cam }))', 'chain.push(Object.assign(info, sc, { g, pos, yaw, i, cam: info.cam || cam }))').replace('PLACES.home', 'PLACES.hallway')
    core = once(once(core, 'makeSim(DUOS[LEAD]), -.62]', 'makeSim(DUOS[LEAD]), -.52]'), "? 'santa' : 'elf']), .62]]", "? 'santa' : 'elf']), .52]]")
    # nearer, lower and always travelling: across the two of them while it closes in, with a kick in on every bar
    core = once(core, '[[-2.8 * sx, 3.9, 8.0], [-2.1 * sx, 3.3, 6.8], [0, .8, -.5], [0, .85, -.6]]', '[[-1.35 * sx, 1.15, 7.7], [.8 * sx, 1.75, 5.9], [0, 1.86, -.3], [0, 1.95, -.4]]')
    for mark, part in (('/*__TRIP_KIT__*/', kit), ('/*__TAKE_SIGNS__*/', signs), ('/*__TAKE_CORE__*/', core)):
        if html.count(mark) != 1: sys.exit('bandtake.html: %s is missing' % mark)
        html = html.replace(mark, part)
    return html


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_bandtake.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(page(), encoding='utf-8')
    anim.build(built, DEFAULTS, duration=lambda s: float(s.get('dur', 2.0)), three=True)
