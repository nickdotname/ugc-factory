"""Numbers that picture and sound both use."""
MEL=[62,65,67,69,72,69,74]; FASTN=[(i*.14,MEL[i%7],.13) for i in range(14)]; SLOWN=[(i*.95,MEL[i],.90) for i in range(7)]
import math
# the shrinking loop: how long one trip takes, u seconds into the demo
LOOP0,LOOP1,LOOPT=.42,.0052,7.6
def loopd(u): return LOOP0*(LOOP1/LOOP0)**min(1.,max(0.,(u-.9)/(LOOPT-1.6)))
def looptimes(end=9.):
    t=[0.]
    while t[-1]<end: t.append(t[-1]+loopd(t[-1]))
    return t
COMBS=(29.7,37.1,41.1,43.7); ALLP=(5.0,1.7)   # milliseconds, Schroeder's own numbers
