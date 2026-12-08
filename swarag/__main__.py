import argparse
import json
from pathlib import Path
import sys
from .runtime import probe, executable, verify_video
from .pipeline import edit, load_plan
from .transcribe import transcribe
from .effect_runner import engine


def main():
    parser = argparse.ArgumentParser(prog="swarag", description="Swarag Video Director — local editing and finishing")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor")
    sub.add_parser("effects")
    sub.add_parser('catalog')
    sub.add_parser('worker')
    sub.add_parser('mcp')
    p=sub.add_parser('serve');p.add_argument('--port',type=int,default=7860);p.add_argument('--open',action='store_true')
    p=sub.add_parser('project');p.add_argument('plan');p.add_argument('--overwrite',action='store_true')
    p=sub.add_parser('shorts');p.add_argument('--plan',required=True)
    p=sub.add_parser('narrate');p.add_argument('--text-file',required=True);p.add_argument('--output',required=True)
    p.add_argument('--voice',default='am_michael');p.add_argument('--language',default='en-us');p.add_argument('--speed',type=float,default=1)
    p=sub.add_parser('capture');p.add_argument('url');p.add_argument('directory');p.add_argument('--selector')
    p=sub.add_parser('highlights');p.add_argument('input');p.add_argument('words');p.add_argument('--seconds',type=float,default=60);p.add_argument('--keyword',action='append',default=[])
    p=sub.add_parser('jobs');jp=p.add_subparsers(dest='job_action',required=True)
    jp.add_parser('list')
    for command in ('status','cancel','resume'):
        child=jp.add_parser(command);child.add_argument('id')
    child=jp.add_parser('submit');child.add_argument('operation');child.add_argument('payload')
    for command in ("inspect", "verify"):
        p = sub.add_parser(command); p.add_argument("input")
    p = sub.add_parser("transcribe"); p.add_argument("input"); p.add_argument("output")
    p.add_argument("--model", default="small"); p.add_argument("--language"); p.add_argument("--offline", action="store_true")
    p.add_argument('--overwrite', action='store_true')
    p = sub.add_parser("edit")
    p.add_argument("--plan"); p.add_argument("--input"); p.add_argument("--output"); p.add_argument("--overwrite", action="store_true")
    p.add_argument("--no-captions", action="store_true"); p.add_argument("--words")
    from .browser import ANIMATED_CAPTIONS
    p.add_argument("--caption-style", choices=["clean","boxed","emphasis",*ANIMATED_CAPTIONS], default="clean")
    p.add_argument("--trim-silence", action="store_true"); p.add_argument("--width", type=int, default=1080)
    p.add_argument("--exports", nargs="*", default=[])
    args = parser.parse_args()
    try:
        if args.command in ('serve','worker','mcp','project','catalog','jobs','shorts','narrate','capture','highlights'):
            result=None
            if args.command=='serve':
                from .server import serve
                serve(port=args.port,open_browser=args.open)
            elif args.command=='worker':
                from .jobs import worker
                worker()
            elif args.command=='mcp':
                from .mcp_server import main as mcp_main
                mcp_main()
            elif args.command=='project':
                from .project import load_project,render_project
                result=render_project(load_project(args.plan),overwrite=args.overwrite)
            elif args.command=='catalog':
                from .catalog import catalog
                result=catalog()
            elif args.command=='jobs':
                from . import jobs
                if args.job_action=='list':result=jobs.list_jobs()
                elif args.job_action=='submit':result=jobs.submit(args.operation,json.loads(Path(args.payload).read_text(encoding='utf-8-sig')))
                else:result=getattr(jobs,args.job_action)(args.id)
            elif args.command=='shorts':
                from .repurpose import repurpose
                result=repurpose(json.loads(Path(args.plan).read_text(encoding='utf-8-sig')))
            elif args.command=='narrate':
                from .narration import synthesize
                result=synthesize(Path(args.text_file).read_text(encoding='utf-8-sig'),args.output,voice=args.voice,language=args.language,speed=args.speed)
            elif args.command=='capture':
                from .browser import capture
                result=capture(args.url,args.directory,selector=args.selector)
            elif args.command=='highlights':
                from .repurpose import rank_highlights
                result=rank_highlights(args.input,args.words,seconds=args.seconds,keywords=args.keyword)
            if result is not None:print(json.dumps(result,indent=2,ensure_ascii=False))
            return 0
        if args.command == "doctor":
            import importlib.metadata as metadata
            from .runtime import run
            result = {"python":sys.version.split()[0], "executable":sys.executable}
            for name in ("ffmpeg","ffprobe"):
                result[name] = executable(name)
                result[name+"_version"] = run([result[name],"-version"]).stdout.splitlines()[0]
            result["packages"] = {n:metadata.version(n) for n in ("numpy","Pillow","mediapipe","faster-whisper")}
            result["effects"] = len(engine().EFFECTS)
            from .runtime import ROOT
            from .browser import chrome
            from .narration import available
            from .blender import available as blender_available
            result['studio']={'node':executable('node'),'browser':chrome(),'motion_dependencies':(ROOT/'node_modules/@remotion/renderer').exists(),
                              'timeline_built':(ROOT/'build/workbench/index.html').exists(),'local_narration':available(),
                              'native_renderer':(ROOT/'native/target/release/swarag-native.exe').exists(),'blender_renderer':blender_available()}
            filters = run([executable("ffmpeg"),"-filters"]).stdout
            if not all(n in filters for n in ("subtitles", "loudnorm", "silencedetect", "sidechaincompress")):
                raise RuntimeError("FFmpeg lacks required caption/audio filters")
            print(json.dumps(result,indent=2))
        elif args.command == "effects":
            print(json.dumps({k:v[1] for k,v in engine().EFFECTS.items()},indent=2))
        elif args.command == "inspect":
            print(json.dumps({k:v for k,v in probe(args.input).items() if k!="raw"},indent=2))
        elif args.command == "verify":
            print(json.dumps(verify_video(args.input),indent=2))
        elif args.command == "transcribe":
            transcribe(args.input,args.output,model=args.model,language=args.language,offline=args.offline,overwrite=args.overwrite)
        else:
            if args.plan:
                plan = load_plan(args.plan)
            else:
                if not args.input or not args.output: parser.error("edit needs --plan or --input and --output")
                plan = {"input":args.input,"output":args.output,"width":args.width,"trim":{"silence":args.trim_silence},
                        "captions":{"enabled":not args.no_captions,"style":args.caption_style},"exports":args.exports}
                if args.words: plan["captions"]["words"] = args.words
            edit(plan,overwrite=args.overwrite)
    except (ValueError,RuntimeError,FileNotFoundError,FileExistsError,KeyError) as exc:
        print(f"Swarag: {exc}",file=sys.stderr); return 1
    except KeyboardInterrupt:
        print("Render cancelled. Existing source and output files were preserved.",file=sys.stderr); return 130
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
