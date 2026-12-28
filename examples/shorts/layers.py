"""layers.py scene: voice, demos and small sounds of one scene, without the music (each Short gets its own song)"""
import sys,mix,soundfile as sf,numpy as np
mix.music=lambda n,N: np.zeros((N,2))
n=int(sys.argv[1]); L=mix.scene(n)
for q in('vo','dm','fx'): sf.write(f'out/a_{n:02d}_{q}.wav',L[q].astype('f4'),mix.SR,subtype='FLOAT')
print(n,{q:round(mix.db(L[q]),1) for q in('vo','dm','fx')},[(g['t0'],g['t1']) for g in mix.S[n].gaps])
