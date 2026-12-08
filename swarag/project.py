"""Versioned multi-scene production projects, composed independently for each format."""
from __future__ import annotations
from pathlib import Path
import copy
import hashlib
import json
import math
import os
import re
import shutil
import tempfile
from .runtime import ROOT, probe, audio_info, ffmpeg, verify_video, write_json
from .pipeline import edit, PROFILES
from .timeline import number, integer, validate_words
from .browser import render_motion, capture
from .audio import finish_audio
from .transcribe import transcribe
from .narration import synthesize
from .captions import write_srt

KINDS = ('video','title','quote','steps','image','web','figma','shot')


def slug(text):
    return re.sub(r'[^a-zA-Z0-9_-]+','-',str(text)).strip('-')[:70] or 'Swarag-video'


def private_directory(path):
    path=Path(path).resolve()
    if path == ROOT or (ROOT in path.parents and path.relative_to(ROOT).parts[0] not in {'projects','outputs','renders','deliverables','.cache'}):
        raise ValueError('Private projects must be outside tracked source directories')
    return path


def normalize_project(raw, base=None):
    p=copy.deepcopy(raw);base=Path(base or Path.cwd()).resolve()
    allowed={'version','title','output_dir','formats','resolution','fps','brand','scenes','audio','captions','offline'}
    if not isinstance(p,dict) or set(p)-allowed:raise ValueError('Invalid or unknown project fields')
    if p.get('version')!=2:raise ValueError('Production projects require version 2')
    p['title']=str(p.get('title','Swarag video'))
    p['output_dir']=str(private_directory(base/str(p['output_dir'])))
    p['formats']=p.get('formats',['vertical'])
    if not isinstance(p['formats'],list) or not p['formats'] or len(set(p['formats']))!=len(p['formats']) or any(f not in PROFILES for f in p['formats']):
        raise ValueError('Formats must be unique vertical, landscape, square or portrait names')
    p['resolution']=integer(p.get('resolution',1080),'resolution',256,2160)
    if p['resolution']%2:raise ValueError('Resolution must be even')
    p['fps']=integer(p.get('fps',30),'fps',12,60)
    scenes=p.get('scenes')
    if not isinstance(scenes,list) or not 1<=len(scenes)<=500:raise ValueError('A project needs 1–500 scenes')
    scene_keys={'kind','source','url','title','subtitle','eyebrow','footer','items','duration','start','end','effects','captions','trim','grade','fit','focus','narration','voiceover','shot','replacements','selector'}
    for scene in scenes:
        if not isinstance(scene,dict) or set(scene)-scene_keys:raise ValueError('Unknown scene fields')
        if scene.get('kind') not in KINDS:raise ValueError(f'Unknown scene kind: {scene.get("kind")}')
        for field in ('source','voiceover'):
            if scene.get(field):
                scene[field]=str((base/scene[field]).resolve())
                if not Path(scene[field]).is_file():raise FileNotFoundError(scene[field])
        if scene['kind'] in ('video','image') and not scene.get('source'):raise ValueError('Media scene needs a source file')
        if scene['kind'] in ('web','figma') and not scene.get('url'):raise ValueError('Web/design scene needs a URL')
        if scene['kind']=='figma':
            from .figma import parse_url
            parse_url(scene['url'])
        if scene['kind']=='steps' and (not isinstance(scene.get('items'),list) or not 1<=len(scene['items'])<=6):raise ValueError('Steps scene needs 1–6 rows')
        if scene.get('duration') is not None:number(scene['duration'],'scene duration',.2,36000)
        if scene.get('narration') and scene.get('voiceover'):raise ValueError('Choose generated narration or a recorded voiceover')
        if scene.get('narration') and (not isinstance(scene['narration'],dict) or not scene['narration'].get('text')):raise ValueError('Narration requires text')
        for caption in (scene.get('captions',{}),):
            if caption.get('words'):caption['words']=str((base/caption['words']).resolve())
    for opts in (p.get('captions',{}),):
        if opts.get('words'):opts['words']=str((base/opts['words']).resolve())
    audio=p.get('audio',{})
    if audio.get('music'):audio['music']=str((base/audio['music']).resolve())
    for cue in audio.get('sfx',[]):
        if cue.get('file'):cue['file']=str((base/cue['file']).resolve())
    return p


def load_project(path):
    path=Path(path).resolve()
    return normalize_project(json.loads(path.read_text(encoding='utf-8-sig')),path.parent)


def dimensions(fmt,resolution):
    w,h=PROFILES[fmt];factor=resolution/min(w,h)
    return round(w*factor/2)*2,round(h*factor/2)*2


def cache_key(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:24]


def engine_identity():
    digest=hashlib.sha256()
    for folder in ('swarag','scripts','studio','vendor/captions','vendor/motion','vendor/shotcraft/demos'):
        for path in sorted((ROOT/folder).rglob('*')):
            if path.is_file() and path.suffix in ('.py','.mjs','.ts','.tsx','.css','.html'):
                digest.update(str(path.relative_to(ROOT)).encode());digest.update(path.read_bytes())
    return digest.hexdigest()


def source_identity(path):
    p=Path(path);s=p.stat()
    return {'path':str(p.resolve()),'bytes':s.st_size,'mtime_ns':s.st_mtime_ns}


def file_digest(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def transcribe_cached(source, work, options, offline):
    if options.get('words'):return str(Path(options['words']).resolve())
    key=cache_key({'source':source_identity(source),'model':options.get('model','small'),'language':options.get('language')})
    target=work/f'transcript-{key}.words.json'
    if not target.exists():transcribe(source,target,model=options.get('model','small'),language=options.get('language'),offline=offline)
    return str(target)


def ensure_audio(source,destination,duration):
    info=probe(source)
    args=['-y','-i',source]
    if not info['audio']:args+=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
    # FFmpeg and Remotion use different MP4 video time bases. The concat demuxer
    # copies packet timestamps, so every staged scene must use the same clock.
    # Remuxing preserves the encoded picture quality and avoids a second encode.
    args+=['-map','0:v:0','-map','0:a:0' if info['audio'] else '1:a:0','-c:v','copy','-video_track_timescale','90000','-c:a','aac','-ar','48000','-ac','2',
           '-af',f'apad,atrim=duration={duration}','-t',str(duration),'-movflags','+faststart',destination]
    ffmpeg(args)


def render_project(raw, *, overwrite=False, progress=None, resume=False):
    p=normalize_project(raw);directory=Path(p['output_dir']);directory.mkdir(parents=True,exist_ok=True)
    work=directory/'.work';work.mkdir(exist_ok=True)
    targets=[directory/f'{slug(p["title"])}_{fmt}.mp4' for fmt in p['formats']]
    inputs={Path(s[k]).resolve() for s in p['scenes'] for k in ('source','voiceover') if s.get(k)}
    inputs.update(Path(c['words']).resolve() for c in [p.get('captions',{}),*[s.get('captions',{}) for s in p['scenes']]] if c.get('words'))
    inputs.update(Path(v).resolve() for v in [p.get('audio',{}).get('music'),*[c.get('file') for c in p.get('audio',{}).get('sfx',[])]] if v)
    published=[*targets,*[t.with_suffix(ext) for t in targets for ext in ('.srt','.words.json')],directory/'project.json',directory/'production.report.json',directory/'production.pending.json']
    if any(t.resolve() in inputs for t in published):raise ValueError('Output would replace an input source or transcript')
    engine_hash=engine_identity()
    identity=cache_key({'project':p,'engine':engine_hash,'inputs':[source_identity(v) for v in sorted(inputs)]})
    pending=directory/'production.pending.json';completed=directory/'production.report.json'
    companions=[t.with_suffix(ext) for t in targets for ext in ('.srt','.words.json')]
    def retire_sidecars(record):
        for item in record.get('retired_files',[]):
            path=Path(item['path'])
            if path not in companions:raise ValueError('Unexpected retired subtitle file')
            if path.exists():
                if file_digest(path)!=item['sha256']:raise ValueError('A subtitle file changed; use a new revision')
                path.unlink()
    if not overwrite and any(t.exists() for t in [*targets,*companions]):
        record_file=pending if pending.exists() else completed
        if not resume or not record_file.exists():raise FileExistsError('Output exists; use a new revision or explicit overwrite')
        record=json.loads(record_file.read_text(encoding='utf-8'))
        if record.get('render_identity')!=identity:raise ValueError('Cannot resume exports from different inputs, settings or rendering code')
        files=record.get('publication_files',[])
        if not files or {r['path'] for r in record['outputs']}!={str(t) for t in targets}:raise ValueError('Incomplete recovery manifest')
        for item in files:
            path=Path(item['path'])
            if path not in published:raise ValueError('Unexpected recovery file')
            if path.exists() and file_digest(path)!=item['sha256']:raise ValueError('A published file changed; use a new revision')
        if all(Path(item['path']).exists() for item in files):
            for row in record['outputs']:verify_video(row['path'],expected_duration=row['duration'],expected_audio=True)
            retire_sidecars(record)
            write_json(completed,record);pending.unlink(missing_ok=True)
            return record
        # All surviving files belong to this verified publication. Reassemble
        # the missing exports from checked scene caches and finish publication.
        overwrite=True
    write_json(directory/'project.json',p)
    prepared=[]
    def event(message,percent):
        print(message,flush=True)
        if progress:progress(message,percent)
    for i,scene in enumerate(p['scenes']):
        s=copy.deepcopy(scene);caption={**p.get('captions',{}),**s.get('captions',{})}
        s['captions']=caption
        event(f'Preparing scene {i+1}/{len(p["scenes"])}',int(i/len(p['scenes'])*15))
        if s['kind']=='web':
            captured=work/f'capture-{cache_key({"url":s["url"],"selector":s.get("selector")})}'
            manifest=captured/'capture.json'
            if not manifest.exists():
                if p.get('offline'):raise ValueError('Website asset is not cached; capture it before offline rendering')
                capture(s['url'],captured,selector=s.get('selector'))
            data=json.loads(manifest.read_text(encoding='utf-8'));s['source']=data['image']
            s.setdefault('title',data['title']);s['capture']=data
        if s['kind']=='figma':
            from .figma import import_frame
            captured=work/f'figma-{cache_key(s["url"])}'
            manifest=captured/'figma-import.json'
            if not manifest.exists():
                if p.get('offline'):raise ValueError('Figma frame is not cached; import it before offline rendering')
                import_frame(s['url'],captured)
            data=json.loads(manifest.read_text(encoding='utf-8'));s['source']=data['image'];s['capture']=data
        voice=s.get('voiceover')
        if s.get('narration'):
            config=s['narration'];voice=work/f'narration-{cache_key(config)}.wav'
            if not voice.exists():synthesize(config['text'],voice,voice=config.get('voice','am_michael'),language=config.get('language','en-us'),speed=config.get('speed',1))
        if voice:
            s['voiceover']=str(voice);s['voice_duration']=audio_info(voice)['duration']
            s.setdefault('duration',s['voice_duration']+.35)
            if float(s['duration'])<s['voice_duration']:
                raise ValueError('Scene duration would cut off the voiceover; extend or omit duration')
            if s['kind']=='video':raise ValueError('A video scene uses its recorded voice; use a separate image/title scene for generated narration')
            if caption.get('enabled',True):caption['words']=transcribe_cached(voice,work,caption,p.get('offline',False))
        elif s['kind']=='video':
            info=probe(s['source']);start=number(s.get('start',0),'scene start',0,info['duration']);end=number(s.get('end',info['duration']),'scene end',start,info['duration'])
            if end<=start:raise ValueError('Video scene has no duration')
            s['start'],s['end']=start,end
            if info['audio'] and caption.get('enabled',True):caption['words']=transcribe_cached(s['source'],work,caption,p.get('offline',False))
        else:s.setdefault('duration',5)
        prepared.append(s)
    staged=[];reports=[]
    with tempfile.TemporaryDirectory(prefix='.swarag-final-',dir=directory) as final_temp:
        stage=Path(final_temp)
        for fidx,(fmt,target) in enumerate(zip(p['formats'],targets)):
            w,h=dimensions(fmt,p['resolution']);clips=[];cues=[];offset=0;caption_words=[]
            for idx,s in enumerate(prepared):
                event(f'Rendering {fmt}: scene {idx+1}/{len(prepared)}',15+int((fidx*len(prepared)+idx)/(len(prepared)*len(targets))*70))
                identities={k:source_identity(s[k]) for k in ('source','voiceover') if s.get(k)}
                if s['captions'].get('words'):identities['words']=source_identity(s['captions']['words'])
                token=cache_key({'scene':s,'sources':identities,'format':fmt,'size':[w,h],'fps':p['fps'],'brand':p.get('brand'),'engine':engine_hash})
                clip=work/f'{token}.mp4'
                if clip.exists():verify_video(clip)
                else:
                    with tempfile.TemporaryDirectory(prefix='scene-',dir=work) as scene_temp:
                        sw=Path(scene_temp);visual=sw/'visual.mp4'
                        if s['kind']=='video':
                            trim=s.get('trim') or {'keep':[[s['start'],s['end']]]}
                            plan={'input':s['source'],'output':str(visual),'width':p['resolution'],'fps':p['fps'],'canvas':[w,h],
                                  'fit':s.get('fit','contain'),'focus':s.get('focus',.5),'grade':s.get('grade','natural'),
                                  'trim':trim,'effects':s.get('effects',[]),'captions':s['captions'],'audio':{'clean':True,'normalize':False}}
                            edit(plan)
                        else:
                            cfg={k:s[k] for k in ('kind','title','subtitle','eyebrow','footer','items','shot','replacements') if k in s}
                            cfg.update(width=w,height=h,fps=p['fps'],duration=float(s['duration']),brand=p.get('brand',{}))
                            if s['kind'] in ('web','image','figma'):cfg['image']=s['source']
                            if s['kind']=='figma':cfg['kind']='image'
                            render_motion(cfg,visual)
                            if s.get('voiceover'):
                                voiced=sw/'voiced.mp4';ffmpeg(['-y','-i',visual,'-i',s['voiceover'],'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-af','apad','-t',str(s['duration']),voiced])
                                if s['captions'].get('enabled',True):
                                    final=sw/'captioned.mp4';edit({'input':str(voiced),'output':str(final),'width':p['resolution'],'fps':p['fps'],
                                      'captions':s['captions'],'grade':'none','audio':{'clean':False,'normalize':False}});visual=final
                                else:visual=voiced
                        duration=probe(visual)['duration'];ensure_audio(visual,sw/'ready.mp4',duration)
                        verify_video(sw/'ready.mp4',expected_duration=duration,expected_audio=True)
                        words_file=visual.with_suffix('.words.json')
                        if words_file.exists():shutil.copy2(words_file,clip.with_suffix('.words.json'))
                        os.replace(sw/'ready.mp4',clip)
                duration=probe(clip)['duration'];clips.append(clip)
                words_file=clip.with_suffix('.words.json')
                if words_file.exists():
                    for word in validate_words(json.loads(words_file.read_text(encoding='utf-8-sig'))):
                        caption_words.append({**word,'s':word['s']+offset,'e':word['e']+offset})
                cues.append({'scene':idx,'start':round(offset,6),'end':round(offset+duration,6),'kind':s['kind']});offset+=duration
            concat=stage/f'{fmt}.concat.txt'
            concat.write_text(''.join("file '"+str(c.resolve()).replace('\\','/').replace("'","'\\''")+"'\n" for c in clips),encoding='utf-8')
            joined=stage/f'{fmt}-joined.mp4';ffmpeg(['-y','-f','concat','-safe','0','-i',concat,'-c','copy','-movflags','+faststart',joined])
            audio_dir=stage/f'audio-{fmt}';audio_dir.mkdir()
            mix=audio_dir/'finished.wav'
            ar=finish_audio(joined,mix,offset,{'clean':False,'normalize':True,'lufs':-16,**p.get('audio',{})},audio_dir,True)
            final=stage/f'{fmt}.mp4';ffmpeg(['-y','-i',joined,'-i',mix,'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(offset),'-movflags','+faststart',final])
            report=verify_video(final,expected_duration=offset,expected_audio=True)
            report.update(path=str(target),format=fmt,scenes=cues,audio_processing=ar);reports.append(report);staged.append(final)
            if caption_words:
                write_srt(stage/f'{fmt}.srt',caption_words,width=w,height=h)
                write_json(stage/f'{fmt}.words.json',{'words':caption_words,'review_required':True})
        publication=[]
        for fmt,source,target in zip(p['formats'],staged,targets):
            publication.append({'path':str(target),'sha256':file_digest(source)})
            for ext in ('.srt','.words.json'):
                sidecar=stage/f'{fmt}{ext}'
                if sidecar.exists():publication.append({'path':str(target.with_suffix(ext)),'sha256':file_digest(sidecar)})
        previous=json.loads(completed.read_text(encoding='utf-8')) if completed.exists() else {}
        retained={item['path'] for item in publication}
        retired=[item for item in previous.get('publication_files',[]) if Path(item['path']) in companions and item['path'] not in retained]
        result={'version':2,'title':p['title'],'project':str(directory/'project.json'),'outputs':reports,
                'visual_review_required':True,'transcript_review_required':True,'local_rendering':True,
                'render_identity':identity,'publication_files':publication,'retired_files':retired}
        # The manifest survives process termination between individual exports.
        manifest_temp=stage/'pending.json';write_json(manifest_temp,result);os.replace(manifest_temp,pending)
        event('Publishing verified local exports',98)
        for fmt,source,target in zip(p['formats'],staged,targets):
            os.replace(source,target)
            for ext in ('.srt','.words.json'):
                sidecar=stage/f'{fmt}{ext}'
                if sidecar.exists():os.replace(sidecar,target.with_suffix(ext))
        retire_sidecars(result)
    write_json(completed,result);pending.unlink(missing_ok=True);event('All exports verified',100)
    return result
