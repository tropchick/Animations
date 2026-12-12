import numpy as np
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'assets'
lines=(D/'3dobjs/base.obj').read_text().splitlines()
V=np.array([l.split()[1:4] for l in lines if l.startswith('v ')],float)
for name,w in [('caucasian-male-young',.69),('asian-male-young',.31)]:
 t=np.loadtxt(D/('targets/macrodetails/'+name+'.target'))
 V[t[:,0].astype(int)]+=w*t[:,1:]
V=V[:,[0,2,1]]*[.1,-.1,.1]
F=[tuple(int(i.split('/')[0])-1 for i in l.split()[1:]) for l in '\n'.join(lines).split('g body\n')[1].split('\ng ')[0].splitlines() if l.startswith('f ')]
N=max(map(max,F))+1
V[:,2]-=V[:N,2].min()
# taper the mandibular angle and soften the chin
x,y,z=V.T
mask=np.exp(-((z-1.523)/.047)**2)*np.clip((-y-.025)/.07,0,1)
V[:,0]*=1-.112*mask
V[:,2]+=.004*mask
