"""Assemble true 3D renders. Hold on twos, run the falling prop on ones."""
from pathlib import Path
import argparse
import subprocess as sp
import tempfile

root=Path(__file__).resolve().parent
HD_SIZE=(1080,1920)
SHOTS=[
    (1,60,'day'),(61,126,'hero'),(127,162,'lift'),(163,216,'lift'),
    (217,276,'night'),(277,297,'cup'),(298,324,'cup'),(325,360,'lift')]
# Grade after AgX. Keep amber lamps readable in the blue half of the film.
WARM="curves=all='0/0 0.24/0.219 0.69/0.69 1/0.99'"
BLUE=("curves=r='0/0 0.29/0.17 0.68/0.47 1/0.91':"
      "g='0/0.013 0.25/0.218 0.65/0.58 1/0.97':"
      "b='0/0.047 0.29/0.36 0.72/0.81 1/1'")
def filters(first,hd=False):
    chain=['hqdn3d=1.35:1.15:2.9:2.5',WARM if first<163 else BLUE]
    if not hd:
        chain.append('scale=432:768:flags=spline')
    # The last swscale stage changes only the colour matrix and output range.
    chain.extend(['unsharp=5:5:0.46:3:3:0',
                  'scale=out_color_matrix=bt709:out_range=tv','format=yuv420p'])
    return ','.join(chain)

def check_native_png(path):
    from PIL import Image
    with Image.open(path) as image:
        if image.format!='PNG' or image.size!=HD_SIZE:
            raise ValueError(f'{path}: expected PNG {HD_SIZE}, got {image.format} {image.size}')
        image.verify()

def edit(base, movie, ones, hd=False):
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        # Separate processes keep the temporal noise filter from crossing cuts.
        with (tmp/'cuts.txt').open('w') as cuts:
            for start,end,folder in SHOTS:
                step=1 if ones or folder=='cup' else 2
                refs=base/('opening-'+folder)
                sequence=tmp/str(start)
                sequence.mkdir()
                for index,frame in enumerate(range(start,end+1,step)):
                    src=refs/f'{frame:03d}.png'
                    if not src.is_file():
                        raise FileNotFoundError(src)
                    if hd:
                        check_native_png(src)
                    (sequence/f'{index:03d}.png').symlink_to(src.resolve())
                path=tmp/f'{start}.mkv'
                run('-framerate',str(24//step),'-start_number','0',
                    '-i',str(sequence/'%03d.png'),'-frames:v',str(end-start+1),
                    '-vf',filters(start,hd)+',fps=24', '-c:v','ffv1',str(path))
                print(f"file '{path}'",file=cuts)
        run('-f','concat','-safe','0','-i',str(tmp/'cuts.txt'),'-i',str(root/'sound.wav'),
            '-map','0:v','-map','1:a','-c:v','libx264','-preset','medium','-crf','15',
            '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
            '-color_trc','bt709','-r','24','-c:a','aac','-b:a','224k',
            '-movflags','+faststart','-metadata','title=Вторая смена • Конец смены',str(movie))
def run(*args):
    sp.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-threads','2',
            '-filter_threads','2',*args],check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('base',type=Path)
    p.add_argument('--ones',action='store_true',help='Use 360 individual renders')
    p.add_argument('--hd',action='store_true',help='Require native 1080x1920 PNGs and retain their resolution')
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    target=args.out or root/('opening-1080p.mp4' if args.hd else 'opening.mp4')
    edit(args.base,target,args.ones,args.hd)
