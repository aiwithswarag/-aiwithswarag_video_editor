"""Failures discovered by the production audit, using private synthetic fixtures."""
import json
from pathlib import Path
from types import SimpleNamespace
import wave
import pytest
from swarag import jobs
from swarag.runtime import ffmpeg, probe, verify_video


@pytest.fixture
def tiny_video(tmp_path):
    path=tmp_path/'camera.mp4'
    ffmpeg(['-y','-f','lavfi','-i','testsrc2=s=320x180:r=24:d=2','-c:v','libx264',path])
    return path


@pytest.mark.parametrize('same_source',[True,False])
def test_transcription_protects_existing_files_before_decoding(tmp_path,monkeypatch,same_source):
    from swarag import transcribe
    source=tmp_path/'camera.mp4';source.write_bytes(b'original recording')
    target=source if same_source else tmp_path/'reviewed.words.json'
    if not same_source:target.write_text('reviewed transcript')
    original=target.read_bytes()
    def unexpected(*args):raise AssertionError('Decoded before checking output protection')
    monkeypatch.setattr(transcribe,'audio_info',unexpected)
    with pytest.raises((ValueError,FileExistsError)):
        transcribe.transcribe(source,target)
    assert target.read_bytes()==original


def test_transcription_creates_parent_and_skips_zero_length_rounded_words(tmp_path,monkeypatch):
    from swarag import transcribe
    import faster_whisper
    source=tmp_path/'speech.wav';source.write_bytes(b'private fixture')
    monkeypatch.setattr(transcribe,'audio_info',lambda p:{'duration':1})
    def decode(args):
        with wave.open(str(args[-1]),'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b'\0\0'*16000)
    monkeypatch.setattr(transcribe,'ffmpeg',decode)
    class Recognizer:
        def __init__(self,*args,**kwargs):pass
        def transcribe(self,*args,**kwargs):
            words=[SimpleNamespace(word='too brief',start=.1001,end=.1002),SimpleNamespace(word='Hello.',start=.2,end=.8)]
            return [SimpleNamespace(words=words)],SimpleNamespace(language='en')
    monkeypatch.setattr(faster_whisper,'WhisperModel',Recognizer)
    target=tmp_path/'new project'/'words.json'
    result=transcribe.transcribe(source,target)
    assert result==[{'w':'Hello.','s':.2,'e':.8}]
    assert json.loads(target.read_text())['words']==result


def test_final_verification_rejects_truncated_audio(tmp_path):
    target=tmp_path/'short-audio.mp4'
    ffmpeg(['-y','-f','lavfi','-i','color=c=navy:s=256x144:r=24:d=2',
            '-f','lavfi','-i','sine=frequency=440:duration=0.2','-c:v','libx264','-c:a','aac',target])
    with pytest.raises(RuntimeError,match='[Aa]udio.*duration'):
        verify_video(target,expected_duration=2,expected_audio=True)


@pytest.mark.parametrize('field,value',[('fps',29.97),('resolution',360.5)])
def test_project_rejects_silently_truncated_settings(tmp_path,field,value):
    from swarag.project import normalize_project
    with pytest.raises(ValueError,match='integer'):
        normalize_project({'version':2,'output_dir':str(tmp_path),'scenes':[{'kind':'title'}],field:value})


def test_shorts_form_keeps_requested_format_and_caption_switch(monkeypatch):
    from swarag.server import create_from_form
    monkeypatch.setattr(jobs,'submit',lambda operation,payload:payload)
    spec=create_from_form({'mode':'shorts','source':'camera.mp4','formats':['landscape'],'captions':False})
    assert spec['formats']==['landscape']
    assert spec['captions'] is False


def test_manual_silent_short_needs_no_transcription(tiny_video,tmp_path,monkeypatch):
    from swarag import repurpose
    def unexpected(*args,**kwargs):raise AssertionError('Manual silent clip requested a transcript')
    monkeypatch.setattr(repurpose,'transcribe',unexpected)
    result=repurpose.repurpose({'input':str(tiny_video),'output_dir':str(tmp_path/'shorts'),
        'clips':[{'start':.25,'end':1.25}],'captions':False,'formats':['landscape'],'mode':'pad','resolution':256,'fps':24})
    output=result['outputs'][0]['output'];info=probe(output)
    assert (info['width'],info['height'])==(456,256)
    assert info['duration']==pytest.approx(1,abs=.09)
    assert not Path(output).with_suffix('.srt').exists()


def test_cancel_does_not_overwrite_a_job_that_just_completed(tmp_path,monkeypatch):
    monkeypatch.setenv('SWARAG_JOB_HOME',str(tmp_path/'jobs'))
    item=jobs.submit('edit',{},start=False)
    jobs.update(item['id'],status='complete',result=json.dumps({'path':'done.mp4'}))
    real_status=jobs.status
    stale=real_status(item['id']);stale['status']='queued'
    calls=0
    def stale_once(job):
        nonlocal calls
        calls+=1
        return stale if calls==1 else real_status(job)
    monkeypatch.setattr(jobs,'status',stale_once)
    monkeypatch.setattr(jobs,'launch',lambda:None)
    jobs.cancel(item['id'])
    assert real_status(item['id'])['status']=='complete'


def test_cancelled_worker_never_reuses_its_pid_for_next_job(tmp_path,monkeypatch):
    monkeypatch.setenv('SWARAG_JOB_HOME',str(tmp_path/'jobs'))
    first=jobs.submit('edit',{},start=False);second=jobs.submit('edit',{},start=False)
    monkeypatch.setattr(jobs,'launch',lambda:None)
    monkeypatch.setattr(jobs,'process_birth',lambda pid:'test-owned-pid')
    monkeypatch.setattr(jobs.subprocess,'run',lambda *a,**kw:SimpleNamespace(returncode=0))
    if hasattr(jobs.os,'killpg'):monkeypatch.setattr(jobs.os,'killpg',lambda *a:None)
    executed=[]
    def execute(*args):
        executed.append(args)
        jobs.cancel(first['id'])
        return {'path':'fixture.mp4'}
    monkeypatch.setattr(jobs,'execute',execute)
    jobs.worker()
    assert len(executed)==1
    assert jobs.status(first['id'])['status']=='cancelled'
    assert jobs.status(second['id'])['status']=='queued'


def test_project_resume_recovers_interruption_during_final_exports(tmp_path,monkeypatch):
    from swarag import project
    def motion(config,destination):
        ffmpeg(['-y','-f','lavfi','-i',f'color=c=navy:s={config["width"]}x{config["height"]}:r=24:d=1',
                '-c:v','libx264',destination])
    monkeypatch.setattr(project,'render_motion',motion)
    raw={'version':2,'title':'Recovery','output_dir':str(tmp_path/'output'),'formats':['square','landscape'],
         'resolution':256,'fps':24,'captions':{'enabled':False},'scenes':[{'kind':'title','title':'Checked','duration':1}]}
    replace=project.os.replace
    def interrupted(source,target):
        if Path(target).name=='Recovery_landscape.mp4':raise OSError('Simulated interruption during publication')
        return replace(source,target)
    monkeypatch.setattr(project.os,'replace',interrupted)
    with pytest.raises(OSError,match='Simulated'):project.render_project(raw)
    assert (tmp_path/'output/Recovery_square.mp4').exists()
    monkeypatch.setattr(project.os,'replace',replace)
    result=project.render_project(raw,resume=True)
    assert len(result['outputs'])==2
    for row in result['outputs']:verify_video(row['path'],expected_duration=1,expected_audio=True)
    # Recovery must never adopt a different script under the same file names.
    raw['scenes'][0]['title']='Different project'
    with pytest.raises((ValueError,FileExistsError)):project.render_project(raw,resume=True)


def test_edit_never_replaces_its_input_words_and_clears_old_sidecars(tiny_video,tmp_path):
    from swarag.pipeline import edit
    words=tmp_path/'reviewed.json';words.write_text(json.dumps([{'w':'Fixture.','s':.1,'e':.8}]))
    out=tmp_path/'finished.mp4'
    plan={'input':str(tiny_video),'output':str(out),'width':256,'fps':24,'grade':'none',
          'captions':{'enabled':True,'words':str(words),'position':'bottom'}}
    edit(plan)
    old_words=out.with_suffix('.words.json').read_bytes()
    with pytest.raises(ValueError,match='[Ii]nput|[Ss]ource'):
        edit({**plan,'captions':{'words':str(out.with_suffix('.words.json'))}},overwrite=True)
    assert out.with_suffix('.words.json').read_bytes()==old_words
    edit({**plan,'captions':{'enabled':False}},overwrite=True)
    assert not out.with_suffix('.words.json').exists()
    assert not out.with_suffix('.srt').exists()


def test_project_preserves_existing_subtitle_even_without_mp4(tmp_path):
    from swarag.project import render_project
    output=tmp_path/'delivery';output.mkdir()
    words=output/'Review_square.words.json';words.write_text('reviewed subtitle')
    with pytest.raises(FileExistsError):
        render_project({'version':2,'title':'Review','output_dir':str(output),'formats':['square'],
            'scenes':[{'kind':'title','title':'Fixture'}]})
    assert words.read_text()=='reviewed subtitle'


def test_project_overwrite_removes_its_old_caption_sidecars(tiny_video,tmp_path):
    from swarag.project import render_project
    words=tmp_path/'approved.json';words.write_text(json.dumps([{'w':'Fixture.','s':.1,'e':.8}]))
    raw={'version':2,'title':'Caption revision','output_dir':str(tmp_path/'delivery'),'formats':['square'],
         'resolution':256,'fps':24,'captions':{'enabled':True,'words':str(words)},
         'scenes':[{'kind':'video','source':str(tiny_video),'grade':'none'}]}
    first=render_project(raw);output=Path(first['outputs'][0]['path'])
    assert output.with_suffix('.srt').exists()
    raw['captions']={'enabled':False}
    revised=render_project(raw,overwrite=True)
    assert not output.with_suffix('.srt').exists()
    assert not output.with_suffix('.words.json').exists()
    assert render_project(raw,resume=True)['render_identity']==revised['render_identity']
