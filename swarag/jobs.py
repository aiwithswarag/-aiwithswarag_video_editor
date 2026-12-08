"""Durable local jobs shared by the CLI, browser UI and MCP. No cloud fallback."""
from pathlib import Path
import ctypes
import json
import os
import secrets
import sqlite3
import subprocess
import sys
import time
import threading
import traceback
from .runtime import ROOT, process_env, write_json

OPERATIONS = ('project','edit','transcribe','capture','narrate','shorts','highlights','timeline','figma','native','blender')


def home():
    folder=Path(os.environ.get('SWARAG_JOB_HOME',ROOT/'.cache/jobs')).resolve()
    folder.mkdir(parents=True,exist_ok=True)
    return folder


def connect():
    db=sqlite3.connect(home()/'jobs.sqlite3',timeout=30)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY,operation TEXT,payload TEXT,status TEXT,created REAL,updated REAL,pid INTEGER,birth TEXT,progress INTEGER,message TEXT,result TEXT,error TEXT)')
    return db


def process_birth(pid):
    if not pid:return None
    if os.name=='nt':
        from ctypes import wintypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];kernel.OpenProcess.restype=wintypes.HANDLE
        kernel.GetProcessTimes.argtypes=[wintypes.HANDLE,*([ctypes.POINTER(wintypes.FILETIME)]*4)]
        kernel.CloseHandle.argtypes=[wintypes.HANDLE]
        handle=kernel.OpenProcess(0x1000,False,int(pid))
        if not handle:return None
        values=[wintypes.FILETIME() for _ in range(4)]
        try:
            if not kernel.GetProcessTimes(handle,*[ctypes.byref(v) for v in values]):return None
            return str((values[0].dwHighDateTime<<32)|values[0].dwLowDateTime)
        finally:kernel.CloseHandle(handle)
    try:return Path(f'/proc/{pid}/stat').read_text().split(') ',1)[1].split()[19]
    except OSError:return None


def update(job,**values):
    values['updated']=time.time()
    with connect() as db:
        db.execute('UPDATE jobs SET '+','.join(f'{k}=?' for k in values)+' WHERE id=?',[*values.values(),job])


def row_json(row):
    value=dict(row)
    for key in ('payload','result'):
        value[key]=json.loads(value[key]) if value.get(key) else None
    return value


def recover(db):
    for row in db.execute("SELECT id,pid,birth,updated FROM jobs WHERE status='running'").fetchall():
        # A sandboxed CLI can be unable to inspect a healthy desktop worker.
        # A recent heartbeat wins over process visibility; don't interrupt it.
        if time.time()-row['updated']>30 and (not row['birth'] or process_birth(row['pid'])!=row['birth']):
            db.execute("UPDATE jobs SET status='interrupted',message='Worker stopped; resume is available',updated=? WHERE id=?",(time.time(),row['id']))


def list_jobs(limit=50):
    with connect() as db:
        recover(db)
        return [row_json(r) for r in db.execute('SELECT * FROM jobs ORDER BY created DESC LIMIT ?',(min(200,int(limit)),))]


def status(job):
    with connect() as db:
        recover(db)
        row=db.execute('SELECT * FROM jobs WHERE id=?',(job,)).fetchone()
        if not row:raise ValueError('Unknown job')
        value=row_json(row)
    log=home()/job/'worker.log'
    value['log_tail']=''
    if log.exists():
        with log.open('rb') as stream:
            stream.seek(max(0,log.stat().st_size-16000));value['log_tail']=stream.read().decode('utf-8',errors='replace')[-8000:]
    return value


def launch():
    env=process_env();env['SWARAG_JOB_HOME']=str(home())
    log=(home()/'launcher.log').open('ab')
    flags=(subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP) if os.name=='nt' else 0
    try:
        subprocess.Popen([sys.executable,'-m','swarag','worker'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                         creationflags=flags,start_new_session=os.name!='nt',close_fds=True)
    finally:log.close()


def submit(operation,payload,start=True):
    if operation not in OPERATIONS:raise ValueError('Unsupported job operation')
    if not isinstance(payload,dict):raise ValueError('Job payload must be an object')
    if len(json.dumps(payload))>2_000_000:raise ValueError('Job is too large')
    job=time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(4)
    folder=home()/job;folder.mkdir()
    with connect() as db:
        db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                   (job,operation,json.dumps(payload),'queued',time.time(),time.time(),None,None,0,'Queued',None,None))
    if start:launch()
    return status(job)


def cancel(job):
    # Read and transition under one write lock. A completion racing this request
    # must not be changed back into a cancelled job or lose its result.
    with connect() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT * FROM jobs WHERE id=?',(job,)).fetchone()
        if not row:raise ValueError('Unknown job')
        item=row_json(row)
        if item['status'] not in ('queued','running'):return item
        db.execute("UPDATE jobs SET status='cancelled',message='Cancelled; cached scenes retained',updated=? WHERE id=?",(time.time(),job))
    if item['status']=='running' and item['birth'] and process_birth(item['pid'])==item['birth']:
        if os.name=='nt':
            subprocess.run(['taskkill','/PID',str(item['pid']),'/T','/F'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            import signal
            os.killpg(item['pid'],signal.SIGTERM)
    launch()
    return status(job)


def resume(job):
    item=status(job)
    if item['status'] not in ('failed','cancelled','interrupted'):raise ValueError('Only a stopped job can be resumed')
    update(job,status='queued',progress=0,error=None,message='Resume queued')
    launch();return status(job)


def execute(operation,payload,progress=None,*,resume=False):
    p=dict(payload)
    if operation=='blender':
        from .blender import render_blender
        return render_blender(p,progress=progress)
    if operation=='native':
        from .native import render_native
        return render_native(p)
    if operation=='figma':
        from .figma import import_frame
        return import_frame(p['url'],p['directory'],scale=p.get('scale',2))
    if operation=='timeline':
        from .workbench import render_timeline
        return render_timeline(p)
    if operation=='project':
        from .project import render_project
        return render_project(p,progress=progress,resume=resume)
    if operation=='edit':
        from .pipeline import edit
        return edit(p)
    if operation=='capture':
        from .browser import capture
        return capture(p['url'],p['directory'],width=int(p.get('width',1440)),height=int(p.get('height',900)),selector=p.get('selector'))
    if operation=='narrate':
        from .narration import synthesize
        return synthesize(p['text'],p['output'],voice=p.get('voice','am_michael'),language=p.get('language','en-us'),speed=p.get('speed',1))
    if operation=='transcribe':
        from .transcribe import transcribe
        words=transcribe(p['input'],p['output'],model=p.get('model','small'),language=p.get('language'),offline=p.get('offline',False))
        return {'path':p['output'],'words':len(words),'review_required':True}
    if operation=='shorts':
        from .repurpose import repurpose
        return repurpose(p)
    if operation=='highlights':
        from .repurpose import rank_highlights
        return rank_highlights(p['input'],p['words'],seconds=float(p.get('seconds',60)),keywords=p.get('keywords',[]))
    raise ValueError('Unsupported operation')


def worker():
    # One expensive render at a time, even when several clients submit simultaneously.
    while True:
        with connect() as db:
            db.execute('BEGIN IMMEDIATE');recover(db)
            if db.execute("SELECT id FROM jobs WHERE status='running'").fetchone():return
            row=db.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY created LIMIT 1").fetchone()
            if not row:return
            job=row['id'];birth=process_birth(os.getpid())
            db.execute("UPDATE jobs SET status='running',pid=?,birth=?,message='Starting',updated=? WHERE id=?",(os.getpid(),birth,time.time(),job))
        folder=home()/job
        stop_heartbeat=threading.Event()
        def heartbeat():
            while not stop_heartbeat.wait(2):
                with connect() as db:
                    db.execute("UPDATE jobs SET updated=? WHERE id=? AND status='running'",(time.time(),job))
        pulse=threading.Thread(target=heartbeat,daemon=True);pulse.start()
        try:
            # Redirect Python and native child output to this job's persistent log.
            with (folder/'worker.log').open('a',encoding='utf-8',buffering=1) as stream:
                from contextlib import redirect_stdout,redirect_stderr
                with redirect_stdout(stream),redirect_stderr(stream):
                    options={'resume':True} if row['message']=='Resume queued' else {}
                    result=execute(row['operation'],json.loads(row['payload']),lambda message,percent:update(job,message=message,progress=int(percent)),**options)
            with connect() as db:
                db.execute("UPDATE jobs SET status='complete',progress=100,message='Verified result ready',result=?,pid=NULL,birth=NULL,updated=? WHERE id=? AND status='running'",(json.dumps(result),time.time(),job))
        except Exception as error:
            with (folder/'worker.log').open('a',encoding='utf-8') as stream:traceback.print_exc(file=stream)
            with connect() as db:
                db.execute("UPDATE jobs SET status='failed',message='Job failed; see details',error=?,pid=NULL,birth=NULL,updated=? WHERE id=? AND status='running'",(str(error),time.time(),job))
        finally:
            stop_heartbeat.set();pulse.join(timeout=3)
        # cancel() may still be terminating this process tree. Never let this
        # PID acquire another job that could be killed by that same request.
        with connect() as db:
            state=db.execute('SELECT status FROM jobs WHERE id=?',(job,)).fetchone()['status']
        if state not in ('complete','failed'):return
