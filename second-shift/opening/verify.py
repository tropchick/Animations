"""Decode the delivery, check cadence, audio and duration, make a contact sheet."""
import json
from pathlib import Path
import subprocess as sp
from PIL import Image
import numpy as np
from edit import SHOTS

root=Path(__file__).resolve().parent
movie=root/'opening.mp4'
meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)]))
video,audio=meta['streams']
assert video['codec_name']=='h264' and video['avg_frame_rate']=='24/1'
assert (video['width'],video['height'])==(432,768)
assert audio['codec_name']=='aac' and int(audio['sample_rate'])==48000 and audio['channels']==2
assert all(abs(float(track['duration'])-15)<.001 for track in (video,audio))

def decode(*args):
    return sp.check_output(['ffmpeg','-loglevel','error','-xerror','-threads','2',
        '-i',str(movie),*args,'pipe:1'])
samples=np.frombuffer(decode('-vn','-f','f32le'),dtype='<f4').reshape(-1,2)
assert 720000<=len(samples)<721024 and np.isfinite(samples).all()
def rms(start,end):
    return np.sqrt(np.mean(samples[round(start*48000):round(end*48000)]**2))
assert rms(0,6.75)>rms(9,11.5)*1.8
assert rms(12.58,12.67)>rms(11.45,11.55)*2
print('Audio peak',np.abs(samples).max(),'impact vs idle',20*np.log10(rms(12.58,12.67)/rms(11.45,11.55)))
frames=np.frombuffer(decode('-an','-vf','scale=216:384','-f','rawvideo','-pix_fmt','rgb24'),dtype=np.uint8).reshape(-1,384,216,3)
assert len(frames)==360
assert frames.mean(axis=(1,2,3)).min()>12
for first,last,name in SHOTS:
    segment=frames[first-1:last].astype('f')
    d=np.abs(np.diff(segment,axis=0)).mean(axis=(1,2,3))
    assert np.abs(segment[0]-segment[-1]).mean()>1
    print(first,last,name,'mean difference',round(float(d.mean()),3),'largest',first+1+int(d.argmax()))
sheet=Image.new('RGB',(4*216+5*4,2*384+3*4),'#141518')
for n,f in enumerate((33,79,151,201,263,289,312,356)):
    sheet.paste(Image.fromarray(frames[f-1]),(4+220*(n%4),4+388*(n//4)))
sheet.save(root/'shots.jpg',quality=94,subsampling=0)
print('PASS | 360 decoded frames, 24 fps, 15 seconds of stereo AAC')
