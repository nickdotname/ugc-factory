"""Where things live. Everything is found from this file, so the kit works from any folder."""
import os,numpy as np
ENGINE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(ENGINE); ASSETS=os.path.join(ENGINE,'assets'); BUILD=os.environ.get('KIT_BUILD') or os.path.join(ROOT,'build'); SONGS=os.environ.get('KIT_SONGS') or os.path.join(ROOT,'songs'); EXAMPLES=os.path.join(ROOT,'examples')
def asset(name): return os.path.join(ASSETS,name)
def _mesh(name): return asset(os.path.splitext(os.path.basename(name))[0]+'.npz')
def has_mesh(name): return os.path.exists(_mesh(name))
def load_mesh(name): z=np.load(_mesh(name)); return z['p'].astype(float),z['f'].astype(int)
def save_mesh(name,p,f): np.savez_compressed(_mesh(name),p=np.asarray(p,'f4'),f=np.asarray(f,'i4'))
