"""Package reviewed Git-tracked source only; never walk private working folders."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import zipfile
ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('output');args=parser.parse_args()
    target=Path(args.output).resolve()
    if target==ROOT or ROOT in target.parents:raise ValueError('Release package must be outside the source checkout')
    files=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
    forbidden={'.mp4','.mov','.mkv','.webm','.wav','.mp3','.m4a','.srt','.ass','.exe','.dll','.zip'}
    blocked=[f for f in files if f and (Path(f).suffix.lower() in forbidden or any(p in ('.cache','.tools','.venv','node_modules','deliverables','projects') for p in Path(f).parts) or f.endswith(('.words.json','.plan.json','.report.json')))]
    if blocked:raise ValueError('Private/runtime files in release index: '+str(blocked))
    target.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for relative in files:
            if relative:archive.write(ROOT/relative,'swarag-video-director/'+relative)
    digest=hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_suffix('.sha256').write_text(digest+'  '+target.name+'\n',encoding='utf-8')
    print(json.dumps({'path':str(target),'files':len([f for f in files if f]),'bytes':target.stat().st_size,'sha256':digest}))

if __name__=='__main__':main()
