"""Private integration renders; produces actual media and evidence outside source."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from swarag.runtime import ROOT, ffmpeg, verify_video, write_json
from swarag.project import render_project
from swarag.browser import ANIMATED_CAPTIONS, animated_captions, render_motion

qa=ROOT.parent/'private-qa/production-house'
qa.mkdir(parents=True,exist_ok=True)
source=qa/'caption-source.mp4'
if not source.exists():ffmpeg(['-y','-f','lavfi','-i','color=c=0x101c30:s=360x640:r=12:d=1.5','-f','lavfi','-i','sine=frequency=440:duration=1.5','-c:v','libx264','-c:a','aac',source])
words=[{'w':'Create','s':.1,'e':.4},{'w':'videos','s':.4,'e':.7},{'w':'locally.','s':.7,'e':1.4}]
results=[]
for style in ANIMATED_CAPTIONS:
    out=qa/f'caption-{style}.mp4'
    print('Caption check:',style,flush=True)
    if not out.exists():animated_captions(source,out,words,style=style)
    results.append(verify_video(out,expected_duration=1.5,expected_audio=True))
story={'version':2,'title':'Studio integration','output_dir':str(qa/'multiformat'),'formats':['vertical','landscape','square','portrait'],
       'resolution':360,'fps':24,'captions':{'enabled':False},'scenes':[
       {'kind':'title','title':'Create with purpose','subtitle':'Swarag Video Director','voiceover':str(qa/'narration-test.wav')},
       {'kind':'steps','title':'Your production','items':['Import','Direct','Review','Export'],'duration':2}]}
if not (qa/'multiformat/production.report.json').exists():results.append(render_project(story))
for shot in ('HitCounter','CrashImpactReal'):
    out=qa/f'shot-{shot}.mp4'
    print('Shot check:',shot,flush=True)
    if not out.exists():render_motion({'kind':'shot','shot':shot,'width':640,'height':360,'fps':24,'duration':2},out)
    results.append(verify_video(out,expected_duration=2,expected_audio=False))
write_json(qa/'integration.report.json',results)
print('PRODUCTION QA COMPLETE',flush=True)
