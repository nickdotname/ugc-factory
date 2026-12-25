"""Our walker as flat shapes, shared by the modelled places and the film (no bpy here)."""
import math


def ell(cx, cz, rx, rz, n=18, rot=0.0):
    c, s = math.cos(rot), math.sin(rot); return [(cx + rx * math.cos(a) * c - rz * math.sin(a) * s, cz + rx * math.cos(a) * s + rz * math.sin(a) * c) for a in (2 * math.pi * k / n for k in range(n))]


def limb(a, b, w0, w1):
    dx, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dz) or 1; nx, nz = -dz / L, dx / L
    return [(a[0] + nx * w0, a[1] + nz * w0), (b[0] + nx * w1, b[1] + nz * w1), (b[0] - nx * w1, b[1] - nz * w1), (a[0] - nx * w0, a[1] - nz * w0)]


def figure(pose='side', phase=0.0, tape=True):
    """Our walker as flat shapes, height 1, facing +x: a long coat, a woolly hat, a video tape under the arm. phase: one
    whole stride (two steps) is 0..1. `side` walks across, `back` walks away, `stand` waits."""
    P = []; tau = 2 * math.pi; walk = 0 if pose == 'stand' else 1; hip = .50 + .008 * walk * math.cos(2 * tau * phase)
    if pose in ('side', 'stand'):
        for k, off in ((0, 0.0), (1, .5)):
            a = tau * (phase + off); th = walk * .42 * math.sin(a); kn = walk * max(0, .75 * math.sin(a + 1.15)) * (.5 + .5 * math.cos(a) > .12) + (.03 if not walk else 0)
            if not walk: th = .05 if k else -.05
            K = (math.sin(th) * .24, hip - math.cos(th) * .24); F = (K[0] + math.sin(th - kn) * .245, K[1] - math.cos(th - kn) * .235); low = min(0, F[1] - .012); F = (F[0], F[1] - low * 0)
            P += [limb((0, hip), K, .046, .036), limb(K, F, .034, .022), [(F[0] - .025, F[1] + .012), (F[0] + .012, F[1] + .022), (F[0] + .075, F[1] - .004), (F[0] + .078, F[1] - .022), (F[0] - .028, F[1] - .022)], ell(*K, .036, .036, 10)]
        sw = walk * .035 * math.sin(tau * phase * 2 + .6)
        P.append([(-.055, .80), (.045, .81), (.075, .72), (.072, .58), (.098, .44), (.118 + sw * .5, .30), (-.105 - sw, .285), (-.088, .44), (-.075, .60), (-.082, .72)])
        ar = walk * .33 * math.sin(tau * (phase + .5)); E = (.0 + math.sin(ar) * .15, .77 - math.cos(ar) * .15); Hn = (E[0] + math.sin(ar + .35) * .14, E[1] - math.cos(ar + .35) * .13)
        P += [limb((0, .775), E, .036, .028), limb(E, Hn, .028, .02)]
        if tape: P.append([(-.01, .60), (.115, .615), (.112, .665), (-.013, .652)])
        P += [[(-.03, .79), (.032, .79), (.03, .86), (-.028, .86)], ell(.012, .905, .049, .058), [(.055, .915), (.074, .895), (.052, .888)], ell(.006, .935, .056, .042, 16, .1), [(-.054, .915), (.066, .925), (.064, .95), (-.055, .943)], ell(-.01, .985, .017, .015, 8), [(-.045, .80), (.045, .80), (.052, .835), (-.052, .835)]]
    else:
        for s, off in ((-1, 0.0), (1, .5)):
            up = .055 * max(0, math.sin(tau * (phase + off))); P += [limb((s * .042, hip), (s * .046, .25 + up * .5), .046, .036), limb((s * .046, .25 + up * .5), (s * .044, .02 + up), .036, .024), [(s * .044 - .03, up), (s * .044 + .03, up), (s * .044 + .026, up + .035), (s * .044 - .026, up + .035)]]
        sw = .012 * math.sin(tau * phase)
        P += [[(-.088, .79), (-.045, .825), (.045, .825), (.088, .79), (.098, .62), (.115 + sw, .30), (-.115 + sw, .30), (-.098, .62)], limb((-.082, .765), (-.122, .52 + sw), .030, .021), ell(-.080, .765, .031, .031, 12), limb((.082, .765), (.118, .60), .030, .023), ell(.080, .765, .031, .031, 12)]
        if tape: P.append([(.085, .565), (.155, .565), (.155, .60), (.085, .60)])
        P += [[(-.03, .80), (.03, .80), (.03, .87), (-.03, .87)], ell(0, .91, .048, .058), ell(0, .937, .054, .042), [(-.057, .905), (.057, .905), (.057, .94), (-.057, .94)], ell(0, .985, .017, .015, 8), [(-.052, .80), (.052, .80), (.055, .84), (-.055, .84)]]
    return P
