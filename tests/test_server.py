"""Exercise the actual loopback HTTP service, with an isolated job database."""
import ast
import http.client
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import urllib.request
import pytest
from swarag.runtime import ROOT,process_env


@pytest.fixture(scope='module')
def studio(tmp_path_factory):
    folder=tmp_path_factory.mktemp('http-studio')
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    env=process_env();env['SWARAG_JOB_HOME']=str(folder/'jobs')
    with (folder/'server.log').open('w') as log:
        proc=subprocess.Popen([sys.executable,'-m','swarag','serve','--port',str(port)],cwd=ROOT,env=env,
            stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        try:
            for _ in range(100):
                try:
                    page=urllib.request.urlopen(f'http://127.0.0.1:{port}',timeout=1).read().decode()
                    key=ast.literal_eval(re.search(r'const KEY=(.*?);',page).group(1));break
                except OSError:
                    if proc.poll() is not None:raise RuntimeError((folder/'server.log').read_text())
                    time.sleep(.05)
            else:raise RuntimeError('Local test studio did not start')
            yield port,key
        finally:proc.terminate();proc.wait(timeout=10)


def request(studio,method,path,body=None,headers=None):
    port,key=studio;connection=http.client.HTTPConnection('127.0.0.1',port,timeout=10)
    try:
        connection.request(method,path,body,headers={'X-Studio-Key':key,**(headers or {})})
        result=connection.getresponse();return result.status,dict(result.getheaders()),result.read()
    finally:connection.close()


def test_media_head_suffix_seek_and_active_svg_isolation(studio):
    data=b'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10"/></svg>'
    status,_,body=request(studio,'POST','/api/upload',data,{'X-Filename':'audit.svg'})
    assert status==200
    upload=json.loads(body);path='/imports/'+Path(upload['path']).name
    try:
        status,headers,body=request(studio,'HEAD',path)
        assert status==200 and body==b'' and int(headers['Content-Length'])==len(data)
        assert 'sandbox' in headers.get('Content-Security-Policy','')
        status,headers,body=request(studio,'GET',path,headers={'Range':'bytes=-10'})
        assert status==206 and body==data[-10:]
        status,headers,body=request(studio,'GET',path,headers={'Range':'bytes=99999-'})
        assert status==416 and headers['Content-Range']==f'bytes */{len(data)}'
    finally:Path(upload['path']).unlink(missing_ok=True)


def test_interrupted_upload_never_publishes_partial_media(studio):
    port,key=studio;directory=ROOT.parent/'deliverables/studio-imports'
    before=set(directory.glob('*-audit-incomplete.mp4'))
    with socket.create_connection(('127.0.0.1',port),timeout=5) as sock:
        headers=f'POST /api/upload HTTP/1.0\r\nHost: 127.0.0.1:{port}\r\nX-Studio-Key: {key}\r\nX-Filename: audit-incomplete.mp4\r\nContent-Length: 100\r\n\r\n'
        sock.sendall(headers.encode()+b'incomplete');sock.shutdown(socket.SHUT_WR)
        while sock.recv(4096):pass
    after=set(directory.glob('*-audit-incomplete.mp4'))
    new=after-before
    for path in new:path.unlink()
    assert not new


def test_studio_rejects_cross_origin_and_malformed_jobs(studio):
    assert request(studio,'GET','/api/jobs',headers={'Origin':'https://example.invalid'})[0]==403
    assert request(studio,'POST','/api/jobs',b'[]',{'Content-Type':'application/json'})[0]==400
