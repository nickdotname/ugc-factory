#!/usr/bin/env python3
"""Vacuum League, one race (@algorithm.races, style `league`): the same four vacuums, today's room, then the table.

    CQ_LEAGUE='{...}' python studio/league_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,200,-10        (CQ_WINDOW="t0,t1")

CQ_LEAGUE is vacuumleague.coming(state), from nightly.py; without it, season 1 day 1. The race is vacuum_video.py's, really run. The race ends
when the first floor is clean; the others are placed by how much they had cleaned by then. Nothing here chooses a result."""
from vacuum_video import *
from vacuum_video import Video as Vacuum
import vacuumleague as L


class Video(Vacuum):
    STYLE, SECS, AFTER, HOLD = 'league', (15.2, 17.7), 4.2, 34; LOOKS, FOOT = 'vacuum', 1590

    def plan(self, r):
        x = self.x = json.loads(os.environ.get('CQ_LEAGUE') or 'null') or L.coming(dict(races=[])); self.room = K.pick('room', [x['room']], r); self.pal = [L.TEAM[p][1] for p in L.TEAM]; self.plans = list(L.TEAM)
        ok, self.floor, self.solid = free_map(self.room); dock = dock_at(ok, x['dock']); solo = {p: rows(self.room, dock, 1500, stop=True) if p == 'rows' else run(p, self.room, dock, 1500, random.Random(x['dice'] + j), stop=True) for j, p in enumerate(self.plans)}
        self.runs = [solo[p] for p in self.plans]; ends = [len(S) - 1 if S[-1] >= 1 else 10 ** 6 for _, S in self.runs]; E = min(ends); assert E < 10 ** 6; self.speed = E / float(self.land)
        self.over = [missed(self.floor, P, E) for P, _ in self.runs]; total = int(self.floor.sum()); cells = {p: total - int(o[0].sum()) for p, o in zip(self.plans, self.over)}; pts = L.points(cells, x['day'])
        rank = sorted(range(4), key=lambda j: -cells[self.plans[j]]); self.win, self.second = rank[:2]; self.pts = pts
        self.table = L.table(x['before'] + [dict(day=x['day'], points=pts, cells=cells)]); self.facts = dict(steps=E, winner=self.plans[self.win], league=dict(season=x['season'], day=x['day'], room=x['room'], dock=x['dock'], cells=cells, points=pts))
        self.place(random.Random(x['dice']))

    def label(self, j): return L.TEAM[self.plans[j]][0]

    def headline(self, end):
        x = self.x; last = x['day'] == L.DAYS
        if not end: return self.HOOK + '\n' + self.WHICH
        n = len(self.over[self.second][1]); a, b = self.label(self.win), self.label(self.second)
        return '%s wins %s.\n%s missed %s.' % (a, 'the final' if last else 'day %d' % x['day'], b, 'one spot' if n == 1 else '%d spots' % n) if n else '%s and %s\nfinish together.' % (a, b)

    def extra(self, im, d, i):
        x = self.x; day = 'THE FINAL: DOUBLE POINTS' if x['day'] == L.DAYS else 'DAY %d OF %d' % (x['day'], L.DAYS)
        k = i - self.land - self.HOLD; t = 'VACUUM LEAGUE%s  \u00b7  %s' % (' %d' % x['season'] if x['season'] > 1 else '', day)
        if k >= 0 and x['day'] == L.DAYS: t = '%s WINS THE LEAGUE' % L.TEAM[self.table[0][0]][0].upper()
        for j, (ax, ay) in enumerate(self.at): d.text((ax + font(HEAD, 35).getlength(self.label(j)) + 14, ay + 31), L.IDEA[self.plans[j]], font=font(BODY, 26), fill=(150, 156, 172), anchor='lm')          # its one idea, small
        d.text((W / 2, 214), t, font=fit(t, HEAD, 32, 900), fill=(255, 214, 64), anchor='mm')
        if k < 0: return
        for q, (p, tot, wins) in enumerate(self.table):                                 # the table, best on the left, one after another
            u = ease((k - q * 4) / 8.0)
            if u <= 0: continue
            c = L.TEAM[p][1]; w = 238; x0 = 48 + q * (w + 10.6); y0 = 1456 + (1 - u) * 26; champ = q == 0 and x['day'] == L.DAYS; ink = (14, 16, 22) if champ else (255, 255, 255)
            d.rounded_rectangle((x0, y0, x0 + w, y0 + 96), 16, fill=c if champ else mix(c, self.BG, .78), outline=c, width=4)
            d.text((x0 + 16, y0 + 30), '%d  %s' % (q + 1, L.TEAM[p][0]), font=font(HEAD, 30), fill=ink if champ else c, anchor='lm'); d.text((x0 + 16, y0 + 68), '%d pt%s' % (tot, '' if tot == 1 else 's'), font=font(HEAD, 32), fill=ink, anchor='lm')
            d.text((x0 + w - 16, y0 + 68), '+%d' % self.pts[p], font=font(HEAD, 28), fill=ink if champ else (190, 194, 206), anchor='rm')


if __name__ == '__main__': main(Video)
