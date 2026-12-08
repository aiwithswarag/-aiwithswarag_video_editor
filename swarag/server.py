"""Loopback-only studio. Private media is served only from recorded job results."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import hashlib
import json
import mimetypes
import os
import re
import secrets
import tempfile
import threading
import time
import urllib.parse
import webbrowser
from .runtime import ROOT
from . import jobs
from .project import slug


def result_files(result):
    if not isinstance(result,dict):return []
    candidates=[]
    for item in result.get('outputs',[]):
        if isinstance(item,dict):candidates.append(item.get('path') or item.get('output'))
    for key in ('path','image'):
        if result.get(key):candidates.append(result[key])
    return [str(Path(p).resolve()) for p in dict.fromkeys(candidates) if p and Path(p).is_file()]


def create_from_form(data):
    mode=data.get('mode','video');title=str(data.get('title') or 'Swarag video')
    folder=ROOT.parent/'deliverables'/f'{slug(title)}-{time.strftime("%Y%m%d-%H%M%S")}-{secrets.token_hex(2)}'
    formats=data.get('formats') or ['vertical']
    caption={'enabled':bool(data.get('captions',True)),'style':data.get('caption_style','emphasis'),'model':'small'}
    source=str(data.get('source','')).strip().strip('"')
    if mode=='shorts':
        return jobs.submit('shorts',{'input':source,'output_dir':str(folder),'formats':formats,'captions':caption['enabled'],
                           'count':int(data.get('count',3)),'seconds':float(data.get('seconds',60)),
                           'caption_style':caption['style'],'mode':data.get('reframe','crop')})
    p={'version':2,'title':title,'output_dir':str(folder),'formats':formats,'fps':30,'resolution':1080,
       'captions':caption,'audio':{'lufs':-16},'scenes':[]}
    if mode=='video':
        p['scenes']=[{'kind':'video','source':source,'fit':data.get('fit','contain'),
                      'trim':{'silence':True,'minimum':.8,'padding':.2} if data.get('trim') else {}}]
    elif mode in ('narration','website','image','figma'):
        script=str(data.get('script','')).strip()
        if not script and mode=='narration':raise ValueError('Add your spoken script')
        blocks=[b.strip() for b in re.split(r'\n\s*\n',script) if b.strip()] or ['']
        if len(blocks)>30:raise ValueError('Use up to 30 script sections in this form; longer projects can be prepared through Codex')
        for block in blocks:
            scene={'kind':'title','title':block.split('.')[0][:100] or title,'subtitle':'','eyebrow':title}
            if mode=='website':scene.update(kind='web',url=str(data.get('url','')).strip(),title=title)
            elif mode=='figma':scene.update(kind='figma',url=str(data.get('url','')).strip(),title=title)
            elif mode=='image':scene.update(kind='image',source=source,title=title)
            if block:scene['narration']={'text':block,'voice':data.get('voice','am_michael'),'language':'en-us','speed':1}
            else:scene['duration']=6
            p['scenes'].append(scene)
    else:raise ValueError('Unknown creation mode')
    from .project import normalize_project
    return jobs.submit('project',normalize_project(p))


def serve(host='127.0.0.1',port=7860,open_browser=False):
    if host not in ('127.0.0.1','localhost','::1'):raise ValueError('Studio must bind to loopback')
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def authorized(self):
            supplied=self.headers.get('X-Studio-Key') or urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('key',[''])[0]
            origin=self.headers.get('Origin')
            valid_hosts={f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}
            return self.headers.get('Host') in valid_hosts and secrets.compare_digest(supplied,token) and (not origin or origin in {f'http://{h}' for h in valid_hosts})
        def json(self,value,status=200):
            raw=json.dumps(value,ensure_ascii=False).encode();self.send_response(status)
            self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store');self.end_headers()
            if self.command!='HEAD':self.wfile.write(raw)
        def read_json(self):
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=2_000_000:raise ValueError('Invalid request size')
            return json.loads(self.rfile.read(size))
        def do_GET(self):
            route=urllib.parse.urlsplit(self.path).path
            if route.startswith('/imports/'):
                name=urllib.parse.unquote(route[len('/imports/'):])
                if not re.fullmatch(r'[a-f0-9]{32}-[A-Za-z0-9_-]+\.(mp4|mov|mkv|webm|png|jpg|jpeg|svg|wav|mp3|m4a)',name):self.json({'error':'Not found'},404);return
                target=ROOT.parent/'deliverables/studio-imports'/name
                if target.is_file():self.send_file(target)
                else:self.json({'error':'Not found'},404)
                return
            if route.startswith('/fonts/'):
                base=(ROOT/'fonts').resolve();path=(base/urllib.parse.unquote(route[7:])).resolve()
                if base in path.parents and path.is_file() and path.suffix=='.ttf':self.send_file(path)
                else:self.json({'error':'Not found'},404)
                return
            if route.startswith('/workbench/'):
                base=(ROOT/'build/workbench').resolve();path=(base/urllib.parse.unquote(route[len('/workbench/'):])).resolve()
                if path==base:path=base/'index.html'
                if base not in path.parents or not path.is_file():self.json({'error':'Workbench is not built; run Setup.ps1'},404);return
                if path.name=='index.html':
                    content=path.read_text(encoding='utf-8').replace('<head>','<head><script>window.STUDIO_KEY='+json.dumps(token)+'</script>').encode()
                    self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(content)));self.send_header('Cache-Control','no-store');self.end_headers()
                    if self.command!='HEAD':self.wfile.write(content)
                else:self.send_file(path)
                return
            if route=='/':
                content=(ROOT/'studio/web/index.html').read_text(encoding='utf-8').replace('__STUDIO_TOKEN__',token).encode()
                self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8')
                self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer')
                self.send_header('Content-Length',str(len(content)));self.end_headers()
                if self.command!='HEAD':self.wfile.write(content)
                return
            if not self.authorized():self.json({'error':'Local studio authorization required'},403);return
            try:
                if route=='/api/catalog':
                    from .catalog import catalog
                    value=catalog()
                    for c in value['credits']:c.pop('files',None)
                    self.json(value)
                elif route=='/api/jobs':
                    rows=jobs.list_jobs()
                    for row in rows:row.pop('payload',None);row['files']=result_files(row.get('result'))
                    self.json(rows)
                elif route.startswith('/api/jobs/'):
                    value=jobs.status(route.split('/')[-1]);value['files']=result_files(value.get('result'));self.json(value)
                elif route.startswith('/api/export/'):
                    item=jobs.status(route.split('/')[-1]);state=item['status']
                    self.json({'status':'done' if state=='complete' else 'running' if state in ('queued','running') else 'error','progress':item['progress']/100,'lastLine':item['message'],
                               **({'error':{'code':'renderFailed','details':item['error'] or item['message']}} if state not in ('complete','queued','running') else {})})
                elif route.startswith('/media/'):
                    _,_,job,index=route.split('/');item=jobs.status(job);files=result_files(item.get('result'))
                    target=Path(files[int(index)]);self.send_file(target)
                else:self.json({'error':'Not found'},404)
            except (ValueError,KeyError,IndexError,OSError) as error:self.json({'error':str(error)},400)
        def do_HEAD(self):
            self.do_GET()
        def send_file(self,path):
            size=path.stat().st_size;start=0;end=size-1;partial=False
            if self.headers.get('Range'):
                match=re.fullmatch(r'bytes=(\d*)-(\d*)',self.headers['Range'])
                valid=bool(match and (match[1] or match[2]) and size)
                if valid:
                    if match[1]:
                        start=int(match[1]);end=min(int(match[2]) if match[2] else end,end)
                    else:
                        count=int(match[2]);start=max(0,size-count);valid=count>0
                    valid=valid and start<=end
                if not valid:
                    self.send_response(416);self.send_header('Content-Range',f'bytes */{size}')
                    self.send_header('Content-Length','0');self.end_headers();return
                partial=True
            self.send_response(206 if partial else 200)
            self.send_header('Content-Type',mimetypes.guess_type(str(path))[0] or 'application/octet-stream')
            self.send_header('Accept-Ranges','bytes');self.send_header('Content-Length',str(end-start+1))
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('X-Content-Type-Options','nosniff')
            if path.suffix.lower()=='.svg':
                # Imported SVGs remain images even when opened as a document;
                # embedded scripts must not run with the local studio's origin.
                self.send_header('Content-Security-Policy',"sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:")
            if partial:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
            self.end_headers()
            if self.command=='HEAD':return
            with path.open('rb') as stream:
                stream.seek(start);left=end-start+1
                while left:
                    data=stream.read(min(left,1024*1024))
                    if not data:break
                    try:self.wfile.write(data)
                    except (BrokenPipeError,ConnectionResetError):break
                    left-=len(data)
        def do_POST(self):
            if not self.authorized():self.json({'error':'Local studio authorization required'},403);return
            route=urllib.parse.urlsplit(self.path).path
            try:
                if route=='/api/upload':
                    name=Path(urllib.parse.unquote(self.headers.get('X-Filename','upload.mp4'))).name
                    if Path(name).suffix.lower() not in ('.mp4','.mov','.mkv','.webm','.png','.jpg','.jpeg','.svg','.wav','.mp3','.m4a'):raise ValueError('Unsupported media file')
                    length=int(self.headers.get('Content-Length','0'))
                    if not 0<length<=20*1024**3:raise ValueError('Upload must be 1 byte–20 GB')
                    directory=ROOT.parent/'deliverables'/'studio-imports';directory.mkdir(parents=True,exist_ok=True)
                    target=directory/f'{secrets.token_hex(16)}-{slug(Path(name).stem)}{Path(name).suffix.lower()}'
                    # Publish only after every declared byte arrives. Interrupted
                    # transfers never expose a partially written media URL.
                    with tempfile.TemporaryDirectory(prefix='.upload-',dir=directory) as temp:
                        partial=Path(temp)/'media.part'
                        with partial.open('xb') as stream:
                            left=length
                            while left:
                                block=self.rfile.read(min(left,1024*1024))
                                if not block:raise ValueError('Upload interrupted')
                                stream.write(block);left-=len(block)
                        os.replace(partial,target)
                    self.json({'path':str(target),'name':name,'url':f'http://127.0.0.1:{self.server.server_port}/imports/{target.name}'});return
                data=self.read_json()
                if route=='/api/create':self.json(create_from_form(data),202)
                elif route=='/api/export':
                    directory=ROOT.parent/'deliverables'/f'timeline-{time.strftime("%Y%m%d-%H%M%S")}-{secrets.token_hex(3)}'
                    self.json(jobs.submit('timeline',{'project':data['project'],'output_dir':str(directory)}),202)
                elif route=='/api/jobs':self.json(jobs.submit(data['operation'],data['payload']),202)
                elif route=='/api/cancel':self.json(jobs.cancel(data['id']))
                elif route=='/api/resume':self.json(jobs.resume(data['id']))
                else:self.json({'error':'Not found'},404)
            except Exception as error:self.json({'error':str(error)},400)
    server=ThreadingHTTPServer(('127.0.0.1',int(port)),Handler)
    address=f'http://127.0.0.1:{server.server_port}'
    print(f'Swarag Video Director: {address}',flush=True)
    if open_browser:webbrowser.open(address)
    jobs.launch()
    try:server.serve_forever()
    finally:server.server_close()
