import json
from pathlib import Path
import pytest
from swarag.project import normalize_project,dimensions
from swarag.repurpose import candidates
from swarag import jobs
from swarag.runtime import ffmpeg,probe
from swarag.pipeline import edit


def test_figma_import_requires_specific_frame_and_never_sends_anonymous_request(tmp_path,monkeypatch):
    from swarag.figma import parse_url,import_frame
    assert parse_url('https://www.figma.com/design/abc123/My-file?node-id=10-20')==('abc123','10:20')
    with pytest.raises(ValueError):parse_url('https://example.com/design/abc123/Fake?node-id=1-2')
    monkeypatch.delenv('FIGMA_ACCESS_TOKEN',raising=False)
    with pytest.raises(ValueError,match='authorized'):import_frame('https://www.figma.com/design/abc123/My-file?node-id=10-20',tmp_path)


def test_figma_exports_real_image_without_forwarding_token_to_asset_host(tmp_path,monkeypatch):
    import io
    from PIL import Image
    from swarag import figma
    png=io.BytesIO();Image.new('RGB',(120,80),'navy').save(png,format='PNG')
    calls=[]
    def request(req,timeout):
        calls.append(req)
        if len(calls)==1:
            assert req.get_header('X-figma-token')=='test-local-token'
            return io.BytesIO(json.dumps({'images':{'10:20':'https://assets.example.test/frame.png'}}).encode())
        assert req=='https://assets.example.test/frame.png'
        return io.BytesIO(png.getvalue())
    monkeypatch.setenv('FIGMA_ACCESS_TOKEN','test-local-token')
    monkeypatch.setattr(figma.urllib.request,'urlopen',request)
    result=figma.import_frame('https://www.figma.com/design/abc123/File?node-id=10-20',tmp_path)
    assert Path(result['image']).read_bytes()==png.getvalue()
    assert 'test-local-token' not in (tmp_path/'figma-import.json').read_text()


def test_blender_job_is_registered_and_rejects_output_beside_source(tmp_path):
    from swarag.blender import render_blender
    assert 'blender' in jobs.OPERATIONS
    spec=tmp_path/'spec.json';spec.write_text(json.dumps({'shots':[{'id':'one','dur':1}]}))
    with pytest.raises(ValueError,match='separate'):
        render_blender({'spec':str(spec),'output_dir':str(tmp_path)})


def test_projects_reject_unknown_formats_and_source_tree_outputs(tmp_path):
    data={'version':2,'output_dir':str(tmp_path),'scenes':[{'kind':'title','title':'Hello'}]}
    assert normalize_project(data)['formats']==['vertical']
    with pytest.raises(ValueError,match='Formats'):normalize_project({**data,'formats':['unknown']})
    from swarag.runtime import ROOT
    with pytest.raises(ValueError,match='Private projects'):normalize_project({**data,'output_dir':str(ROOT/'assets/private')})
    with pytest.raises(ValueError,match='Unknown scene'):normalize_project({**data,'scenes':[{'kind':'shell','command':'anything'}]})


def test_formats_are_recomposed_dimensions():
    assert dimensions('vertical',1080)==(1080,1920)
    assert dimensions('landscape',1080)==(1920,1080)
    assert dimensions('portrait',1080)==(1080,1350)
    assert dimensions('square',640)==(640,640)


def test_short_candidates_never_split_a_sentence_or_repeat_ranges():
    words=[{'w':'One.','s':0,'e':5},{'w':'Two.','s':6,'e':10},{'w':'Three.','s':11,'e':15},{'w':'Unfinished','s':16,'e':18}]
    result=candidates(words,seconds=10,count=5)
    assert [(c['start'],c['end']) for c in result]==[(0,10),(11,15)]
    assert 'Unfinished' not in ' '.join(c['text'] for c in result)


def test_jobs_survive_store_reopen_and_report_failures(tmp_path,monkeypatch):
    monkeypatch.setenv('SWARAG_JOB_HOME',str(tmp_path/'jobs'))
    first=jobs.submit('narrate',{'text':'test','output':str(tmp_path/'out.wav')},start=False)
    assert jobs.status(first['id'])['status']=='queued'
    monkeypatch.setattr(jobs,'execute',lambda operation,payload,progress: {'path':'verified.wav'})
    jobs.worker()
    done=jobs.status(first['id'])
    assert done['status']=='complete' and done['progress']==100
    second=jobs.submit('narrate',{},start=False)
    def fail(*args):raise RuntimeError('Model unavailable')
    monkeypatch.setattr(jobs,'execute',fail)
    jobs.worker()
    assert jobs.status(second['id'])['status']=='failed'
    assert 'Model unavailable' in jobs.status(second['id'])['error']


def test_job_recovery_does_not_reuse_a_stale_pid(tmp_path,monkeypatch):
    monkeypatch.setenv('SWARAG_JOB_HOME',str(tmp_path/'jobs'))
    job=jobs.submit('edit',{},start=False)
    jobs.update(job['id'],status='running',pid=1,birth='wrong')
    with jobs.connect() as db:db.execute('UPDATE jobs SET updated=0 WHERE id=?',(job['id'],))
    assert jobs.status(job['id'])['status']=='interrupted'


def test_fresh_worker_heartbeat_survives_restricted_process_visibility(tmp_path,monkeypatch):
    monkeypatch.setenv('SWARAG_JOB_HOME',str(tmp_path/'jobs'))
    job=jobs.submit('edit',{},start=False)
    jobs.update(job['id'],status='running',pid=12345,birth='known')
    monkeypatch.setattr(jobs,'process_birth',lambda pid:None)
    assert jobs.status(job['id'])['status']=='running'


def test_canvas_render_matches_target_without_scaling_caption_layer(tmp_path):
    source=tmp_path/'source.mp4'
    ffmpeg(['-y','-f','lavfi','-i','testsrc2=s=240x426:r=12:d=1','-c:v','libx264',source])
    output=tmp_path/'canvas.mp4'
    edit({'input':str(source),'output':str(output),'canvas':[320,180],'width':180,'fps':12,'fit':'cover',
          'captions':{'enabled':False},'audio':{},'grade':'none','effects':[{'fx':'lean-in','start':0,'end':1,'zoom':1.05}]})
    info=probe(output)
    assert (info['width'],info['height'])==(320,180)
    assert info['duration']==pytest.approx(1,abs=.09)


def test_project_joins_footage_and_motion_with_different_packet_clocks(tmp_path,monkeypatch):
    from swarag import project
    source=tmp_path/'camera.mp4'
    ffmpeg(['-y','-f','lavfi','-i','color=c=red:s=456x256:r=24:d=1',
            '-f','lavfi','-i','sine=frequency=440:duration=1','-c:v','libx264',
            '-video_track_timescale','12288','-c:a','aac',source])
    # Exercise the actual project join without a browser dependency on the CI
    # runner. Remotion's MP4 clock is 90000, unlike FFmpeg's default 12288 here.
    def motion(config,destination):
        ffmpeg(['-y','-f','lavfi','-i',f'color=c=blue:s={config["width"]}x{config["height"]}:r=24:d=1',
                '-c:v','libx264','-video_track_timescale','90000',destination])
    monkeypatch.setattr(project,'render_motion',motion)
    result=project.render_project({'version':2,'title':'Mixed clocks','output_dir':str(tmp_path/'result'),
        'formats':['landscape'],'resolution':256,'fps':24,'captions':{'enabled':False},'scenes':[
        {'kind':'video','source':str(source),'grade':'none'},
        {'kind':'title','title':'Final scene','duration':1}]})
    info=probe(result['outputs'][0]['path'])
    video=next(s for s in info['raw']['streams'] if s['codec_type']=='video')
    assert info['duration']==pytest.approx(2,abs=.09)
    assert int(video['nb_frames'])==48
    assert info['audio']
