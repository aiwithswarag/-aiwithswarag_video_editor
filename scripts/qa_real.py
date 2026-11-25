import json
from pathlib import Path
import sys
import argparse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from swarag.runtime import ROOT,verify_video,ffmpeg,write_json
from swarag.repurpose import repurpose
from swarag.browser import ANIMATED_CAPTIONS
from PIL import Image,ImageDraw
parser=argparse.ArgumentParser();parser.add_argument('input');parser.add_argument('words');parser.add_argument('output');parser.add_argument('--end',type=float,default=6.9);parser.add_argument('--master')
args=parser.parse_args();qa=Path(args.output).resolve();qa.mkdir(parents=True,exist_ok=True)
source=Path(args.input).resolve();words=Path(args.words).resolve()
shorts=qa/'real-shorts'
if not (shorts/'shorts.report.json').exists():
    repurpose({'input':str(source),'output_dir':str(shorts),'words':str(words),'clips':[{'title':'Technical excerpt','start':0,'end':args.end}],
               'formats':['vertical','square'],'mode':'track','caption_style':'emphasis'})
montage=Image.new('RGB',(4*360,2*680),'#101c30');draw=ImageDraw.Draw(montage)
for i,style in enumerate(ANIMATED_CAPTIONS):
    frame=qa/f'{style}.png'
    ffmpeg(['-y','-ss','0.8','-i',qa/f'caption-{style}.mp4','-frames:v','1',frame])
    with Image.open(frame) as image:montage.paste(image,(i%4*360,i//4*680+40))
    draw.text((i%4*360+12,i//4*680+10),style,fill='white')
montage.save(qa/'caption-review.jpg')
if args.master:write_json(qa/'existing-master.verification.json',verify_video(args.master))
print('REAL FOOTAGE QA COMPLETE',flush=True)
