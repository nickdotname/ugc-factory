"""When the sun rises and sets in New York, from the date alone (NOAA's solar equations, good to about a minute).

    python studio/sunclock.py 2026-12-22

Used by studio/nyclight_video.py. No network, no table: every number that video shows is computed here, for the date
printed on it. tests/test_nyclight.py checks it against published New York times.
"""
import datetime as dt, math, sys
from zoneinfo import ZoneInfo

NY = ZoneInfo('America/New_York'); LAT, LON = 40.7128, -74.0060


def _event(day, up):
    """Sunrise (up) or sunset of a day, as an aware New York datetime. Sun's centre at -0.833 degrees."""
    t = 0.5 - LON / 360                                              # first guess: solar noon, in days UT
    for _ in range(3):
        jd = day.toordinal() + 1721424.5 + t; c = (jd - 2451545.0) / 36525
        L = (280.46646 + c * (36000.76983 + c * 0.0003032)) % 360; M = math.radians(357.52911 + c * (35999.05029 - 0.0001537 * c))
        e = 0.016708634 - c * 0.000042037
        C = math.sin(M) * (1.914602 - 0.004817 * c) + math.sin(2 * M) * 0.019993 + math.sin(3 * M) * 0.000289
        om = math.radians(125.04 - 1934.136 * c); lam = math.radians(L + C - 0.00569 - 0.00478 * math.sin(om))
        eps = math.radians(23.439291 - 0.0130042 * c + 0.00256 * math.cos(om)); dec = math.asin(math.sin(eps) * math.sin(lam))
        y = math.tan(eps / 2) ** 2; L0 = math.radians(L)
        eq = 4 * math.degrees(y * math.sin(2 * L0) - 2 * e * math.sin(M) + 4 * e * y * math.sin(M) * math.cos(2 * L0) - 0.5 * y * y * math.sin(4 * L0) - 1.25 * e * e * math.sin(2 * M))
        ha = math.degrees(math.acos((math.cos(math.radians(90.833)) - math.sin(math.radians(LAT)) * math.sin(dec)) / (math.cos(math.radians(LAT)) * math.cos(dec))))
        t = (720 - 4 * LON - eq + (-4 if up else 4) * ha) / 1440
    return (dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc) + dt.timedelta(days=t)).astimezone(NY)


def sunrise(day): return _event(day, True)
def sunset(day): return _event(day, False)


def minutes(t):
    """Minutes after midnight on the wall clock, seconds dropped (what the published tables and phone apps print)."""
    return t.hour * 60 + t.minute


def clock(m): return '%d:%02d' % ((m // 60 - 1) % 12 + 1, m % 60)


def light(day):
    """Minutes between sunrise and sunset."""
    return int(round((sunset(day) - sunrise(day)).total_seconds() / 60))


def facts(day):
    """[(id, line)]: true things about this day's light, each computed. Wall-clock comparisons are left out across a
    clock change (the change would be the clock's, not the sun's)."""
    out = []; now, week = sunset(day), sunset(day - dt.timedelta(days=7)); same = now.utcoffset() == week.utcoffset()
    d = minutes(now) - minutes(week)
    if same and abs(d) >= 1:
        out.append(('week', '%d minute%s %s than last week' % (abs(d), '' if abs(d) == 1 else 's', 'later' if d > 0 else 'earlier')))
    L = light(day); out.append(('light', '%d hours and %d minute%s of light' % (L // 60, L % 60, '' if L % 60 == 1 else 's')))
    up = light(day + dt.timedelta(days=1)) + light(day + dt.timedelta(days=2)) >= 2 * L
    if up:                                                            # the next whole hour the sunset gets back to
        h = minutes(now) // 60 + 1
        for k in range(1, 100):
            if minutes(sunset(day + dt.timedelta(days=k))) >= h * 60:
                out.append(('back', '%d day%s until %s %d:00 sunset' % (k, '' if k == 1 else 's', 'an' if h == 20 else 'a', (h - 1) % 12 + 1))); break
    return out


def longer(day): return light(day + dt.timedelta(days=3)) > light(day)


if __name__ == '__main__':
    day = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.datetime.now(NY).date()
    print(day, 'up', sunrise(day).strftime('%H:%M:%S'), 'down', sunset(day).strftime('%H:%M:%S'), facts(day), 'longer' if longer(day) else 'shorter')
