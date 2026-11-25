"""Pinned FFrames native backend. No automatic cloud or renderer fallback."""
from pathlib import Path
import os
import tempfile
from .runtime import ROOT,run,process_env,verify_video,ffmpeg

def binary():return ROOT/'native/target/release'/('swarag-native.exe' if os.name=='nt' else 'swarag-native')

def render_native(payload):
    from .project import private_directory
    target=Path(payload['output']).resolve();private_directory(target.parent)
    if target.suffix.lower()!='.mp4':raise ValueError('Native output must be MP4')
    if target.exists():raise FileExistsError(target)
    if not binary().is_file():raise RuntimeError('Build the local native backend with Setup.ps1 -Native')
    fmt=payload.get('format','landscape');seconds=float(payload.get('duration',5));scale=float(payload.get('scale',1))
    if fmt not in ('landscape','vertical','square','portrait') or not .2<=seconds<=3600 or not .1<=scale<=2:raise ValueError('Invalid native render settings')
    env=process_env();native=ROOT/'.tools/native'
    env['PATH']=str(native/'ffmpeg-n9.0-latest-win64-gpl-shared-9.0/bin')+os.pathsep+env['PATH']
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.native-',dir=target.parent) as temp:
        partial=Path(temp)/'render.mp4'
        run([binary(),'render','--title',str(payload.get('title','Swarag Video Director')),'--subtitle',str(payload.get('subtitle','@aiwithSwarag')),
             '--format',fmt,'--seconds',str(seconds),'--scale',str(scale),'--json','--output',partial],env=env)
        tagged=Path(temp)/'tagged.mp4'
        ffmpeg(['-y','-i',partial,'-c','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',tagged])
        report=verify_video(tagged,expected_duration=seconds);os.replace(tagged,target)
    report['path']=str(target)
    return {'title':payload.get('title'),'outputs':[report],'renderer':'fframes-local','visual_review_required':True}
