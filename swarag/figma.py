"""Read-only Figma frame import. Authentication is never written into a project."""
from pathlib import Path
import hashlib
import json
import os
import re
import urllib.request
import urllib.parse
import urllib.error
from .runtime import write_json

def parse_url(url):
    parsed=urllib.parse.urlsplit(url)
    match=re.fullmatch(r'/(?:design|file|proto)/([A-Za-z0-9]+)(?:/[^/]*)?/?',parsed.path)
    if parsed.scheme!='https' or parsed.hostname not in ('figma.com','www.figma.com') or parsed.username or parsed.password or not match:raise ValueError('Use a Figma design/file URL')
    node=urllib.parse.parse_qs(parsed.query).get('node-id',[''])[0].replace('-',':')
    if not re.fullmatch(r'\d+:\d+',node):raise ValueError('Select a Figma frame and copy its link including node-id')
    return match[1],node

def import_frame(url,directory,*,scale=2):
    from .project import private_directory
    key,node=parse_url(url)
    token=os.environ.get('FIGMA_ACCESS_TOKEN')
    if not token:raise ValueError('Figma import needs authorized FIGMA_ACCESS_TOKEN access. Alternatively import a PNG/SVG exported from Figma.')
    if not .1<=float(scale)<=4:raise ValueError('Figma export scale must be 0.1–4')
    directory=private_directory(directory);directory.mkdir(parents=True,exist_ok=True)
    endpoint=f'https://api.figma.com/v1/images/{key}?'+urllib.parse.urlencode({'ids':node,'format':'png','scale':scale})
    request=urllib.request.Request(endpoint,headers={'X-Figma-Token':token})
    try:
        with urllib.request.urlopen(request,timeout=90) as response:data=json.load(response)
    except urllib.error.HTTPError as error:raise RuntimeError(f'Figma denied the frame export (HTTP {error.code}); check access, token scope and rate limits') from None
    image_url=data.get('images',{}).get(node)
    if not image_url or urllib.parse.urlsplit(image_url).scheme!='https':raise RuntimeError('Figma returned no image for this frame')
    target=directory/f'figma-{key}-{node.replace(":","-")}.png'
    if target.exists():raise FileExistsError(target)
    partial=target.with_suffix('.download')
    try:
        with urllib.request.urlopen(image_url,timeout=90) as response,partial.open('wb') as out:
            total=0
            while chunk:=response.read(1024*1024):
                total+=len(chunk)
                if total>200*1024*1024:raise ValueError('Figma frame exceeds 200 MB')
                out.write(chunk)
        from PIL import Image
        with Image.open(partial) as image:image.verify()
        os.replace(partial,target)
    finally:partial.unlink(missing_ok=True)
    result={'image':str(target),'source':url,'file_key':key,'node_id':node,'scale':scale,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    write_json(directory/'figma-import.json',result)
    return result
