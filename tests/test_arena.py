"""The 3D races of algorithm.races, the dominoes, the true-size map and the timing tests (2026-12-21): what is on screen is what ran."""
import json, math, random, re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)
NEW = {"algo_races": ["sinksort", "downhill"], "physics_sims": ["dominoes"], "earth_data": ["fits"], "pixel_tests": ["timing"]}


def mod(name, *needs):
    for m in needs: pytest.importorskip(m)
    for p in ("studio", "studio/mathviz", "scripts"): sys.path.insert(0, str(REPO / p))
    return pytest.importorskip(name)


def test_every_sort_really_sorts_and_the_last_one_does_not_finish():
    S = mod("sinksort_video"); r = random.Random(3); v = list(range(1, 21)); r.shuffle(v)
    for k, f in S.algorithms().items(): assert S.play(list(f(v)), v)[-1] == sorted(v), k
    line = S.LINEUPS[0].split("-"); vals, ops, order, budget = S.draw_lots(line, 20, 4, tries=60); n = {k: len(ops[k]) for k in line}
    assert n[order[0]] <= n[order[1]] <= n[order[2]] <= budget < n[order[3]]
    assert S.play(ops[order[3]][:budget], vals)[-1] != sorted(vals)


def test_the_optimizers_use_the_lands_own_gradient_and_start_level():
    D = mod("downhill_video", "numpy"); L = D.Land(4); r = random.Random(1); e = 1e-5
    for _ in range(60):
        x, z = r.uniform(-8, 8), r.uniform(-10, 12); g = L.grad(x, z)
        assert abs(g[0] - (L.height(x + e, z) - L.height(x - e, z)) / 2 / e) < 1e-4 and abs(g[1] - (L.height(x, z + e) - L.height(x, z - e)) / 2 / e) < 1e-4
    p = D.descend(L, "gd", 0.5, -8.0, 1); g = L.grad(0.5, -8.0); assert p[1] == (0.5 - D.RULES["gd"]["lr"] * g[0], -8.0 - D.RULES["gd"]["lr"] * g[1])
    s, land, who, runs, home, a, ch, stuck = D.draw_lots(2, "adam", tries=60)
    h = [float(land.height(*runs[k][0])) for k in who]; assert max(h) - min(h) < 0.07
    assert len(runs[home[0]]) - 1 == a and all(len(runs[k]) - 1 > a for k in home[1:]) and not set(stuck) & set(home)


def test_the_dominoes_add_up():
    D = mod("dominoes_video", "numpy"); rings, g = D.loops(2000)
    assert sum(r[3] for r in rings) == 2000 and len(rings) == D.LOOPS == len(g) and g == sorted(g, reverse=True)
    hits = [(f, 1.0) for f in range(60, 520, 9)]; got = D.pick_hits(hits, [(200, 215)], 20, 58, 510)
    assert len(got) == 20 and set(got) <= {f for f, _ in hits} and not any(200 <= f < 215 for f in got)
    assert D.pick_hits(hits[:3], [], 20, 58, 510) is None


def test_the_map_moves_rigid_shapes_that_fit():
    doc = json.loads((REPO / "studio" / "data" / "fits.json").read_text(encoding="utf-8"))
    for k, s in doc["subjects"].items():
        assert len(s["pieces"]) >= 6 and sum(p["km2"] for p in s["pieces"]) < s["km2"], k
        for p in s["pieces"]:
            R = p["R"]; assert p["out"] <= 0.03, (k, p["name"])
            for i in range(3):
                for j in range(3): assert abs(sum(R[i][q] * R[j][q] for q in range(3)) - (i == j)) < 1e-4     # a rotation: no stretching
    assert not {"Russia", "Ukraine", "Israel", "Palestine", "Sudan", "Syria", "Yemen"} & {p["key"] for s in doc["subjects"].values() for p in s["pieces"]}


def test_countries_have_their_real_areas():
    P = mod("pack_fits", "numpy", "cv2"); W = P.world()
    for name, km2 in (("France", 540e3), ("India", 3.15e6), ("Japan", 370e3)): assert abs(sum(map(P.ring_area, P.parts(name, W))) / km2 - 1) < 0.05, name


def test_timing_plans():
    T = mod("timing_video"); out, beats = T.blackout_plan()
    assert [b - a for a, b, _l in out] == [4, 8, 12] and all(a % 4 == 0 for a, _b, _l in out) and beats > out[-1][1]
    drops, beats = T.band_plan(lambda k, a, b: {"Drums": 1.0, "Bass": .6, "Vocals": .5, "Other": .1}[k], random.Random(1))
    assert [k for _a, _b, k in drops][0] == "Drums" and "Other" not in {k for _a, _b, k in drops} and len({k for _a, _b, k in drops}) == 3
    assert T.band_plan(lambda k, a, b: 1.0 if k == "Drums" else .1, random.Random(1)) is None


def test_new_formats_wait_for_dylan_and_ask_for_nothing():
    yaml = pytest.importorskip("yaml"); cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8")); src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8")
    for camp, styles in {**NEW, "algo_races": NEW["algo_races"] + ["mazerun"]}.items():
        for st in styles:
            t = [x for x in cfg["targets"] if x["campaign"] == camp and x["style"] == st]; assert len(t) == 1 and (st != "marblerace" or t[0].get("paused") is True), st      # live 2026-12-21 but marblerace
            assert "VISUAL['%s'] = '%s_video.py'" % (st, st) in src
            cap = (REPO / "campaigns" / camp / "captions" / (st + ".txt")).read_text(encoding="utf-8"); assert cap.count("---") >= 3 and not BAIT.search(cap), st
