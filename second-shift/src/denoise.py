import sys, subprocess,tempfile
import numpy as np
from PIL import Image
for file in sys.argv[1:]:
 a=np.asarray(Image.open(file).convert('RGB'),np.float32)/255
 h,w,_=a.shape
 with tempfile.TemporaryDirectory() as d:
  with open(d+'/a.pfm','wb') as f:
   f.write(f'PF\n{w} {h}\n-1.0\n'.encode());a[::-1].tofile(f)
  subprocess.run(['oidnDenoise','--ldr',d+'/a.pfm','--srgb','-o',d+'/b.pfm','--threads','2'],check=True,stdout=subprocess.DEVNULL)
  with open(d+'/b.pfm','rb') as f:
   for _ in range(3): f.readline()
   c=np.fromfile(f,np.float32).reshape(a.shape)[::-1]
  Image.fromarray(np.uint8(np.clip(c*255,0,255))).save(file)
