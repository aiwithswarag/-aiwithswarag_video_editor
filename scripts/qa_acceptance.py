"""Fresh local acceptance renders. All generated media stays in a private folder.

Run with the installed .venv interpreter. --only repeats selected failed cases
without deleting previous evidence. This does not upload footage or use cloud AI.
"""
from pathlib import Path
import argparse
import functools
import http.server
import json
import math
import sys
import threading
import time
import uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from swarag.runtime import ROOT,ffmpeg,verify_video,probe,write_json
from swarag.project import render_project,private_directory,dimensions
from swarag.pipeline import edit
from swarag.browser import capture,ANIMATED_CAPTIONS
from swarag.narration import synthesize
from swarag.transcribe import transcribe
from swarag.repurpose import repurpose
from swarag.workbench import render_timeline
from swarag.native import render_native
from swarag.blender import render_blender


def main():
    parser=argparse.ArgumentParser();parser.add_argument('directory');parser.add_argument('--only',nargs='*')
    args=parser.parse_args();directory=private_directory(args.directory);directory.mkdir(parents=True,exist_ok=True)
    report_file=directory/'acceptance.report.json'
    results=json.loads(report_file.read_text()) if report_file.exists() else {}
    def case(name,operation):
        if args.only and name not in args.only:return
        work=directory/f'{name}-{uuid.uuid4().hex[:8]}';work.mkdir();start=time.monotonic()
        print('START',name,flush=True)
        try:
            evidence=operation(work)
            results[name]={'passed':True,'seconds':round(time.monotonic()-start,2),'evidence':evidence}
        except Exception as error:
            import traceback
            traceback.print_exc()
            results[name]={'passed':False,'seconds':round(time.monotonic()-start,2),'error':str(error)}
        write_json(report_file,results);print(json.dumps({name:results[name]}),flush=True)

    source=directory/'fixture.mp4';words=directory/'fixture.words.json'
    if not source.exists():ffmpeg(['-y','-f','lavfi','-i','testsrc2=s=360x640:r=24:d=4',
        '-f','lavfi','-i','sine=frequency=440:duration=4','-c:v','libx264','-c:a','aac',source])
    write_json(words,[{'w':'Technical','s':.1,'e':.4},{'w':'fixture.','s':.4,'e':1.2},
                      {'w':'Second','s':2.1,'e':2.4},{'w':'section.','s':2.4,'e':3.3}])

    def captions(work,style):
        output=work/'caption.mp4'
        result=edit({'input':str(source),'output':str(output),'width':360,'fps':12,'grade':'none',
            'captions':{'style':style,'words':str(words),'position':'bottom'},'audio':{'clean':False,'normalize':False}})
        ffmpeg(['-y','-ss','0.6','-i',output,'-frames:v','1',work/'review.png'])
        return result['outputs']
    for style in ('clean','boxed','emphasis',*ANIMATED_CAPTIONS):
        case('caption-'+style,lambda work,s=style:captions(work,s))

    def website(work):
        page=work/'page';page.mkdir()
        (page/'index.html').write_text('<!doctype html><html><head><title>Local production fixture</title></head><body style="background:#101C30;color:#F7F5EF;font:32px sans-serif;padding:60px"><main><h1>Build. Review. Deliver.</h1><p>Controlled local website capture test.</p></main></body></html>')
        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self,*args):pass
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(page)))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            url=f'http://127.0.0.1:{server.server_port}'
            try:capture(url+'/missing',work/'missing')
            except RuntimeError as error:
                if 'HTTP 404' not in str(error):raise
            else:raise AssertionError('HTTP 404 was accepted as a website')
            result=capture(url,work/'captured',width=960,height=600,selector='main')
            assert result['title']=='Local production fixture'
            return result
        finally:server.shutdown();server.server_close();thread.join()
    case('website-and-http-errors',website)

    voice=directory/'voice.wav';voice_words=directory/'voice.words.json'
    def narration(work):
        target=work/'voice.wav';result=synthesize('Create with purpose. Review the words and deliver a clear video.',target)
        recognized=transcribe(target,work/'words.json',model='small',offline=True)
        assert recognized and any('video' in w['w'].lower() for w in recognized)
        return {'audio':result,'words':recognized,'transcript':str(work/'words.json')}
    case('local-narration-and-transcription',narration)

    def project(work):
        speech=results.get('local-narration-and-transcription',{}).get('evidence')
        if not speech:raise RuntimeError('Run narration acceptance first')
        raw={'version':2,'title':'Acceptance production','output_dir':str(work/'exports'),
            'formats':['landscape','vertical','square','portrait'],'resolution':360,'fps':24,
            'captions':{'enabled':True,'style':'emphasis','position':'bottom'},'scenes':[
                {'kind':'video','source':str(source),'trim':{'keep':[[.25,1.25],[2,3]]},'grade':'none',
                 'effects':[{'fx':'lean-in','start':.3,'end':1.2,'zoom':1.06}],'captions':{'words':str(words)}},
                {'kind':'title','title':'Create with purpose','subtitle':'A local production check',
                 'voiceover':speech['audio']['path'],'captions':{'words':speech['transcript']}}]}
        result=render_project(raw)
        for output in result['outputs']:
            assert (output['width'],output['height'])==dimensions(output['format'],360)
            timed=json.loads(Path(output['path']).with_suffix('.words.json').read_text())['words']
            assert timed and max(w['e'] for w in timed)<=output['duration']+.05
            ffmpeg(['-y','-ss','1','-i',output['path'],'-frames:v','1',work/(output['format']+'.png')])
        # Completed-job recovery must return checked outputs without rerendering.
        assert render_project(raw,resume=True)['render_identity']==result['render_identity']
        return result
    case('four-format-production-and-resume',project)

    def shorts(work):
        result=repurpose({'input':str(source),'output_dir':str(work),'words':str(words),'count':2,'seconds':2,
            'formats':['landscape','vertical','square','portrait'],'resolution':256,'fps':24,'mode':'pad','captions':True})
        assert len(result['outputs'])==8
        for row in result['outputs']:
            info=verify_video(row['output'],expected_audio=True)
            assert (info['width'],info['height'])==dimensions(row['format'],256)
        return result
    case('automatic-shorts-all-formats',shorts)

    def timeline(work):
        clip={'id':'video','cardId':'video-clip','start':0,'duration':48,'inOffset':12,'speed':1.5,
              'opacity':1,'scale':1,'x':0,'y':0,'props':{'file':str(source),'muted':False}}
        result=render_timeline({'output_dir':str(work),'project':{'name':'Trim and speed','width':640,'height':360,
            'fps':24,'tracks':[{'id':'v','name':'Footage','clips':[clip]}]}})
        output=result['outputs'][0]['path'];verify_video(output,expected_duration=2,expected_audio=True)
        audio=work/'audio.wav';ffmpeg(['-y','-i',output,'-vn','-ac','1','-c:a','pcm_s16le',audio])
        import numpy as np,wave
        with wave.open(str(audio),'rb') as stream:samples=np.frombuffer(stream.readframes(stream.getnframes()),np.int16)
        assert np.sqrt(np.mean(samples.astype(float)**2))>100, 'Trimmed/speed-adjusted video lost its audio'
        return result
    case('timeline-trim-speed-audio',timeline)
    case('native-title',lambda work:render_native({'output':str(work/'native.mp4'),'title':'Swarag Video Director',
        'subtitle':'Local native renderer','format':'vertical','duration':1,'scale':.25}))

    def blender(work):
        web=results.get('website-and-http-errors',{}).get('evidence',{})
        if not web.get('image'):raise RuntimeError('Run website acceptance first')
        spec={'title':'Local 3D acceptance','fps':12,'resolution':'480x270','look':{'view':'Standard','exposure':-.9},
              'set':{'kind':'studio','palette':{'backdrop':'#101C30'},'props':[{'id':'page','kind':'card','width':.5,'screen':{'image':web['image']}}]},
              'shots':[{'id':'page_reveal','dur':2,'type':'reveal','subject':'page'}]}
        write_json(work/'spec.json',spec)
        return render_blender({'spec':str(work/'spec.json'),'output_dir':str(work/'render'),'sound':False})
    case('blender-3d',blender)
    failed=[name for name,row in results.items() if not row['passed']]
    print(json.dumps({'cases':len(results),'failed':failed,'report':str(report_file)}),flush=True)
    return int(bool(failed))


if __name__=='__main__':raise SystemExit(main())
