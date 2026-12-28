"""half b of roommates: the same film, cut at the drop"""
import importlib.util as U, os
_s = U.spec_from_file_location("rm", os.path.join(os.path.dirname(os.path.abspath(__file__)), "roommates.py")); _m = U.module_from_spec(_s); _s.loader.exec_module(_m)
FILM = dict(_m.FILM, **{"from": 719/30, "to": 43.0})
FILM["shots"] = [s for s in FILM["shots"] if s["at"] > 23.9]
