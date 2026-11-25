"""Local adapter for Digital Samba's credited declarative Blender scene compiler."""
from pathlib import Path
import json
import os
import sys
from .runtime import ROOT, executable, process_env, run, ffmpeg, verify_video, write_json
from .project import private_directory


def available():
    try:return Path(executable('blender')).is_file()
    except FileNotFoundError:return False


def render_blender(payload, progress=None):
    allowed={'spec','output_dir','resolution','engine','alpha','prores','sound'}
    if not isinstance(payload,dict) or set(payload)-allowed:raise ValueError('Unknown Blender job fields')
    source=Path(payload['spec']).resolve()
    if not source.is_file() or source.suffix.lower()!='.json':raise ValueError('Blender requires a local JSON shot spec')
    spec=json.loads(source.read_text(encoding='utf-8-sig'))
    if not isinstance(spec,dict) or not isinstance(spec.get('shots'),list) or not spec['shots']:raise ValueError('Blender spec needs shots')
    if payload.get('engine','eevee') not in ('eevee','cycles'):raise ValueError('Engine must be eevee or cycles')
    directory=private_directory(payload['output_dir']);directory.mkdir(parents=True,exist_ok=True)
    if directory==source.parent:raise ValueError('Use a separate Blender output directory')
    if (directory/'blender.report.json').exists():raise FileExistsError('This Blender production already exists; use a new revision')
    env=process_env();env['BLENDER']=executable('blender')
    args=[sys.executable,ROOT/'vendor/toolkit/tools/blender_render.py','render',source,'--out',directory,
          '--engine',payload.get('engine','eevee'),'--clips','--keep-frames']
    if payload.get('resolution'):
        import re
        if not re.fullmatch(r'\d{2,5}x\d{2,5}',str(payload['resolution'])):raise ValueError('Resolution must be WIDTHxHEIGHT')
        w,h=map(int,payload['resolution'].split('x'))
        if not 64<=min(w,h)<=max(w,h)<=7680 or w%2 or h%2:raise ValueError('Use even dimensions between 64 and 7680')
        args+=['--res',payload['resolution']]
    if payload.get('alpha'):args.append('--alpha')
    if payload.get('prores'):args.append('--prores')
    if payload.get('sound',True):args.append('--with-sound')
    else:args.append('--no-sound')
    if progress:progress('Building and checking Blender shots',10)
    # Keep compiler logs and partial frames private for diagnosis. It performs
    # camera, exposure, contact, flicker and motion/sound checks before success.
    completed=run(args,cwd=ROOT,env=env)
    (directory/'worker-output.log').write_text(completed.stdout,encoding='utf-8')
    manifest=json.loads((directory/'clips/clips.json').read_text(encoding='utf-8'))
    outputs=[]
    for clip in manifest['clips']:
        path=directory/'clips'/clip['file']
        if path.suffix=='.mp4':
            converted=path.with_name(path.stem+'.bt709.mp4')
            ffmpeg(['-y','-i',path,'-vf','zscale=matrixin=170m:transferin=iec61966-2-1:primariesin=bt709:rangein=limited:transfer=bt709:matrix=bt709:range=limited',
                    '-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-color_primaries','bt709',
                    '-color_trc','bt709','-colorspace','bt709','-c:a','copy','-movflags','+faststart',converted])
            verify_video(converted,expected_duration=float(clip['seconds']))
            os.replace(converted,path)
        report=verify_video(path,expected_duration=float(clip['seconds']))
        report['shot']=clip['id'];outputs.append(report)
    if not outputs:raise RuntimeError('Blender produced no clips')
    result={'engine':'blender','outputs':outputs,'scene':str(directory/'scene.blend'),
            'checks':str(directory/'checks.json'),'visual_review_required':True}
    write_json(directory/'blender.report.json',result)
    if progress:progress('Blender clips verified',100)
    return result
