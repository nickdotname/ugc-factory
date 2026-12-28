"""Finds a video's own files: videos/NAME/{lines.json,plan.py,s1.py...,sound.py,shorts.py,voice/}"""
import os,sys,importlib
from paths import ROOT,BUILD,SONGS
def use(name):
    """make this the video everything else works on"""
    d=os.path.join(ROOT,'videos',name)
    if not os.path.isdir(d): sys.exit(f'No folder videos/{name}. Copy videos/starter to start one.')
    os.environ['VIDEO']=name; sys.path.insert(0,d) if d not in sys.path else None; os.makedirs(build(),exist_ok=True); return d
def name(): return os.environ['VIDEO']
def folder(): return os.path.join(ROOT,'videos',name())
def build(*p): return os.path.join(BUILD,name(),*map(str,p))
def scene(n): return importlib.import_module(f's{n}').SCENE
def scenes(): from plan import PLAN; return sorted(PLAN)
