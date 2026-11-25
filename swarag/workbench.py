"""Export the visual timeline through the same persistent local render queue."""
from pathlib import Path
import copy
import math
import urllib.parse
from .runtime import ROOT,verify_video, write_json
from .browser import node_job
from .project import private_directory, slug

def render_timeline(payload):
    project=copy.deepcopy(payload['project']);directory=private_directory(payload['output_dir']);directory.mkdir(parents=True,exist_ok=True)
    w,h,fps=(project[k] for k in ('width','height','fps'))
    if any(not isinstance(v,int) for v in (w,h,fps)) or not 128<=w<=7680 or not 128<=h<=7680 or w%2 or h%2 or not 12<=fps<=60:raise ValueError('Invalid timeline dimensions or frame rate')
    if not isinstance(project['tracks'],list) or len(project['tracks'])>100:raise ValueError('Invalid timeline tracks')
    end=0
    for track in project['tracks']:
        for clip in track['clips']:
            for field in ('start','duration','inOffset','speed','opacity','scale','x','y'):
                if not isinstance(clip.get(field),(float,int)) or not math.isfinite(clip[field]):raise ValueError('Invalid clip timing or transform')
            if clip['start']<0 or clip['duration']<1 or clip['inOffset']<0 or clip['speed']<=0:raise ValueError('Invalid clip range')
            if clip['cardId'] in ('video-clip','image-clip','audio-clip'):
                source=str(clip.get('props',{}).get('file',''));url=urllib.parse.urlsplit(source)
                if url.scheme in ('http','https'):
                    if url.hostname not in ('127.0.0.1','localhost') or not url.path.startswith('/imports/'):raise ValueError('Timeline media must be imported locally')
                    base=(ROOT.parent/'deliverables/studio-imports').resolve();path=(base/urllib.parse.unquote(url.path[len('/imports/'):])).resolve()
                    if base not in path.parents:raise ValueError('Invalid media path')
                else:path=Path(source).resolve()
                if not source or not path.is_file():raise ValueError('Import the media file before exporting')
                clip['props']['file']=str(path)
            end=max(end,clip['start']+clip['duration'])
    if not 1<=end<=fps*36000:raise ValueError('Timeline must contain 1 frame–10 hours')
    target=directory/f'{slug(project.get("name","Swarag timeline"))}.mp4'
    write_json(directory/'timeline.json',project)
    node_job('motion-render.mjs',{'kind':'timeline','project':project,'width':w,'height':h,'fps':fps,'duration':end/fps,'output':str(target)})
    report=verify_video(target,expected_duration=end/fps);report['path']=str(target)
    result={'title':project.get('name'),'outputs':[report],'visual_review_required':True,'local_rendering':True}
    write_json(directory/'production.report.json',result)
    return result
