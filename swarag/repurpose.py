"""Source-aware long-to-short editing using the credited Digital Samba cutdown engine."""
from pathlib import Path
import json
import sys
import tempfile
import os
from .runtime import ROOT, run, probe, verify_video, write_json
from .timeline import validate_words, validate_keeps, remap_items
from .transcribe import transcribe
from .pipeline import edit

TOOLKIT = ROOT / 'vendor/toolkit/tools'


def transcript_sentences(words):
    pending, sentences = [], []
    for word in words:
        pending.append(word)
        if word['w'].endswith(('.', '!', '?')):
            sentences.append({'start': pending[0]['s'], 'end': pending[-1]['e'], 'text': ' '.join(w['w'] for w in pending)})
            pending = []
    return sentences


def candidates(words, *, seconds=60, count=5):
    """Contiguous complete-sentence candidates. Editorial selection remains explicit."""
    sentences = transcript_sentences(words)
    if not sentences:
        raise ValueError('No complete punctuated sentences. Review the transcript before creating shorts.')
    rows, cursor = [], 0
    while cursor < len(sentences) and len(rows) < count:
        first = sentences[cursor]
        end, texts = first['end'], []
        while cursor < len(sentences):
            s = sentences[cursor]
            if texts and s['end']-first['start'] > seconds:
                break
            if not texts and s['end']-s['start'] > seconds:
                cursor += 1; break
            texts.append(s['text']); end=s['end']; cursor += 1
        if texts:
            rows.append({'title': texts[0][:100], 'start': first['start'], 'end': end,
                         'text': ' '.join(texts), 'review_required': True})
    return rows


def repurpose(spec):
    from .project import private_directory,source_identity,cache_key
    source = Path(spec['input']).resolve()
    directory = private_directory(spec['output_dir'])
    if not 1<=int(spec.get('count',5))<=100:raise ValueError('Short count must be 1–100')
    if not 1<=float(spec.get('seconds',60))<=3600:raise ValueError('Short duration must be 1–3600 seconds')
    directory.mkdir(parents=True, exist_ok=True)
    info = probe(source)
    words_path = Path(spec['words']).resolve() if spec.get('words') else directory/'source.words.json'
    if not words_path.exists():
        transcribe(source, words_path, model=spec.get('model','small'), offline=spec.get('offline',False))
    words = validate_words(json.loads(words_path.read_text(encoding='utf-8-sig')), info['duration'])
    identity=cache_key({'spec':spec,'source':source_identity(source),'words':source_identity(words_path)})
    resume_file=directory/'shorts.project.json'
    if resume_file.exists():
        if json.loads(resume_file.read_text(encoding='utf-8'))['identity']!=identity:raise ValueError('This directory belongs to different shorts settings; choose a new revision')
    else:write_json(resume_file,{'identity':identity,'spec':spec})
    clips = spec.get('clips') or candidates(words, seconds=float(spec.get('seconds',60)), count=int(spec.get('count',5)))
    if not clips: raise ValueError('No complete clips fit the requested duration')
    formats = spec.get('formats',['vertical'])
    modes={'vertical':'9:16','square':'1:1','portrait':'4:5'}
    if not formats or any(f not in modes for f in formats):
        raise ValueError('Shorts formats: vertical, square, portrait')
    mode=spec.get('mode','crop')
    if mode not in ('crop','track','pad'):raise ValueError('Choose crop, track or pad')
    reports=[]
    for index, clip in enumerate(clips):
        keeps=validate_keeps([[clip['start'],clip['end']]], info['duration'])
        targets=[directory/f'clip-{index+1:02d}_{fmt}.mp4' for fmt in formats]
        with tempfile.TemporaryDirectory(prefix='.swarag-short-',dir=directory) as temp:
            work=Path(temp)
            for fmt,target in zip(formats,targets):
                if target.exists():
                    if not target.with_suffix('.report.json').exists():raise FileExistsError('Existing clip has no verified completion report; choose a new revision')
                    report=verify_video(target,expected_duration=keeps[0][1]-keeps[0][0])
                    reports.append({'title':clip.get('title'),'source_range':keeps[0],'format':fmt,'output':str(target),'verification':report,'cached':True})
                    continue
                raw=work/f'{fmt}-reframe.mp4'
                command=[sys.executable, TOOLKIT/'cutdown.py','--input',source,'--output',raw,'--format',modes[fmt],
                         '--mode',mode,'--segment',f'{keeps[0][0]}-{keeps[0][1]}','--json']
                result=run(command,cwd=TOOLKIT)
                tracking=json.loads(result.stdout)
                timed=remap_items(words, keeps, 's','e')
                timed_path=work/f'{fmt}.words.json';write_json(timed_path, timed)
                plan={'input':str(raw),'output':str(target),'width':1080,'fps':30,
                      'captions':{'enabled':bool(timed),'words':str(timed_path),'style':spec.get('caption_style','emphasis')},
                      'audio':{'clean':True,'normalize':True,'lufs':-16},'grade':'natural'}
                report=edit(plan)
                reports.append({'title':clip.get('title'), 'source_range':keeps[0], 'format':fmt,
                                'output':str(target),'verification':report['outputs'][0],'tracking':tracking})
    result={'source':str(source),'clips':clips,'outputs':reports,'editorial_review_required':True}
    write_json(directory/'shorts.report.json', result)
    return result


def rank_highlights(source, words_path, *, seconds=60, keywords=()):
    """Expose Digital Samba's deterministic ranking without sending the transcript anywhere."""
    words=validate_words(json.loads(Path(words_path).read_text(encoding='utf-8-sig')))
    with tempfile.TemporaryDirectory(prefix='swarag-ranking-') as temp:
        transcript=Path(temp)/'transcript.json'
        segments=[{'start':w['s'],'end':w['e'],'text':w['w'],'words':[{'word':w['w'],'start':w['s'],'end':w['e']}]} for w in words]
        write_json(transcript,{'segments':segments})
        args=[sys.executable,TOOLKIT/'highlights.py','--video',source,'--transcript',transcript,'--seconds',str(seconds),
              '--output',Path(temp)/'unused.mp4','--dry-run']
        for keyword in keywords:args += ['--keyword',keyword]
        return json.loads(run(args,cwd=TOOLKIT).stdout)
