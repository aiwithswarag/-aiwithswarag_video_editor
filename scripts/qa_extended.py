"""Actual duration, HDR conversion, UHD export and Unicode-caption acceptance renders."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from swarag.runtime import ROOT,ffmpeg,verify_video,write_json
from swarag.pipeline import edit

qa=ROOT.parent/'private-qa/extended';qa.mkdir(parents=True,exist_ok=True)
results=[]
def check(name,source,plan):
    target=qa/f'{name}.mp4'
    if not target.exists():edit({'input':str(source),'output':str(target),'grade':'none',**plan})
    result=verify_video(target,expected_audio=True);result['test']=name;results.append(result)
    write_json(qa/'extended.report.json',results)
    print(json.dumps(result),flush=True)

source=qa/'long-source.mp4'
if not source.exists():ffmpeg(['-y','-f','lavfi','-i','color=c=0x101C30:s=640x360:r=12:d=600','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=600','-c:v','libx264','-preset','ultrafast','-c:a','aac',source])
words=[{'w':'Timing','s':0,'e':.5},{'w':'check.','s':.5,'e':1},{'w':'Ten','s':598,'e':598.5},{'w':'minutes.','s':598.5,'e':599.5}]
write_json(qa/'long.words.json',{'words':words})
check('long-10-minutes',source,{'width':360,'fps':12,'captions':{'enabled':True,'style':'clean','words':str(qa/'long.words.json'),'position':'bottom'},'audio':{'clean':False,'normalize':True}})

hdr=qa/'hdr-source.mkv'
if not hdr.exists():ffmpeg(['-y','-f','lavfi','-i','testsrc2=s=1280x720:r=12:d=2','-f','lavfi','-i','sine=frequency=440:duration=2','-vf','format=yuv420p10le','-c:v','ffv1','-level','3','-color_primaries','bt2020','-color_trc','smpte2084','-colorspace','bt2020nc','-c:a','pcm_s16le',hdr])
check('hdr-to-sdr',hdr,{'width':720,'fps':12,'captions':{'enabled':False},'audio':{'normalize':False}})
check('uhd',source,{'width':2160,'fps':12,'trim':{'keep':[[0,1]]},'captions':{'enabled':False},'audio':{'normalize':False}})

unicode_words=[{'w':'Workflow.','s':0,'e':.7},{'w':'नमस्ते','s':.8,'e':1.5},{'w':'ನಮಸ್ಕಾರ','s':1.6,'e':2.3},{'w':'你好','s':2.4,'e':3.1}]
write_json(qa/'unicode.words.json',{'words':unicode_words})
check('unicode-captions',source,{'width':720,'fps':12,'trim':{'keep':[[0,4]]},'captions':{'enabled':True,'style':'clean','words':str(qa/'unicode.words.json'),'position':'bottom'},'audio':{'normalize':False}})
ffmpeg(['-y','-ss','2','-i',qa/'unicode-captions.mp4','-frames:v','1',qa/'unicode-review.png'])
