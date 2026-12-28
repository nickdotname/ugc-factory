#!/usr/bin/env python3
"""One command for everything. VIDEO is a folder in videos/, N a scene number.
  make.py clock  VIDEO [N]                     when every word is said (estimated until the voice is recorded)
  make.py sheet  VIDEO N OUT.png mid 2         two small stills from every shot (also: every .5 0 6, or plain times: 1.2 3.4)
  make.py still  VIDEO N TIME OUT.png [WIDTH]  one full frame, 1920 wide unless you say otherwise (3840 for a thumbnail)
  make.py render VIDEO N [N ...]               draw scenes in full HD, in pieces; run it again to carry on where it stopped
  make.py redo   VIDEO N FROM TO               forget the pieces between two times, so the next render draws them again
  make.py sound  VIDEO N [N ...]               voice, demos, small sounds and songs of a scene
  make.py words  VIDEO N [N ...]               does speech recognition hear every word in the finished sound?
  make.py flash  VIDEO N                       does anything flash too much? keep it under 25 percent
  make.py join   VIDEO [UP_TO]                 build/VIDEO/VIDEO.mp4 and a small copy for phones
  make.py short  VIDEO NAME [sheet OUT.png]    a tall Short cut from finished scenes (videos/VIDEO/shorts.py)
  make.py voice  cost|status|send|fetch VIDEO  Drew. Read guides/voice.md first: send spends credits
  make.py songs  [SONG ...]                    Close Quarters songs with the singing taken out, into songs/
  make.py example echo|four-shapes|synth-keys N TIME OUT.png [WIDTH]   a frame of a finished video"""
import os,sys,subprocess
R=os.path.dirname(os.path.abspath(__file__)); py=os.path.join(R,'.venv','bin','python'); T='still sheet render redo flash join sound words clock short voice songs example'.split()
if len(sys.argv)<2 or sys.argv[1] not in T: sys.exit(__doc__)
env=dict(os.environ,PYTHONPATH=os.pathsep.join([os.path.join(R,'tools'),os.path.join(R,'engine')]),PYTHONDONTWRITEBYTECODE='1'); env.setdefault('MESA_SHADER_CACHE_DISABLE','true')
c=sys.argv[1]; f={'still':'draw','sheet':'draw','render':'draw','redo':'draw','example':'draw','clock':'clock','sound':'mixer'}.get(c,c); a=sys.argv[2:]
sys.exit(subprocess.run([py if os.path.exists(py) else sys.executable,os.path.join(R,'tools',f+'.py')]+([c] if f=='draw' else [])+a,env=env).returncode)
