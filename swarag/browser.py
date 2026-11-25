"""Local Chromium workers for captured sources, motion graphics and captions."""
from pathlib import Path
import json
import os
import tempfile
from .runtime import ROOT, executable, run, write_json, verify_video

ANIMATED_CAPTIONS = ('editorial-highlight', 'pop-sticker', 'paper-plane', 'smoke-exit',
                     'explosive-breakup', 'rolodex-flip', 'retro-typer')


def chrome():
    candidates = [os.environ.get('SWARAG_CHROME', '')]
    if os.name == 'nt':
        for base in (os.environ.get('PROGRAMFILES'), os.environ.get('PROGRAMFILES(X86)'), os.environ.get('LOCALAPPDATA')):
            if base:
                candidates += [str(Path(base) / p) for p in ('Google/Chrome/Application/chrome.exe', 'Microsoft/Edge/Application/msedge.exe')]
    else:
        candidates += ['/usr/bin/google-chrome', '/usr/bin/chromium', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise FileNotFoundError('A local Chrome or Edge installation is required; set SWARAG_CHROME if needed.')


def node_job(script, config, *, work=None):
    if not (ROOT / 'node_modules/puppeteer-core').exists():
        raise RuntimeError('Studio dependencies are missing. Run Setup.ps1 -Studio.')
    with tempfile.TemporaryDirectory(prefix='swarag-node-', dir=work) as temp:
        payload = Path(temp) / 'request.json'
        write_json(payload, {**config, 'chrome': chrome(), 'ffmpeg': executable('ffmpeg')})
        result = run([executable('node'), ROOT / 'scripts' / script, payload], cwd=ROOT)
        lines = result.stdout.strip().splitlines()
        for line in reversed(lines):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
        raise RuntimeError(f'Browser worker returned no result: {result.stdout[-1000:]}')


def animated_captions(source, destination, words, *, style, position='bottom', highlight='#D4AF62'):
    if style not in ANIMATED_CAPTIONS:
        raise ValueError(f'Unknown animated caption style: {style}')
    from .runtime import probe
    info = probe(source)
    y = 24 if position == 'top' else 76
    result = node_job('caption-render.mjs', {'input': str(Path(source).resolve()), 'output': str(Path(destination).resolve()),
                      'words': words, 'style': style, 'highlight': highlight, 'y': y,
                      'width': info['width'], 'height': info['height'], 'fps': info['fps'], 'duration': info['duration']})
    verify_video(destination, expected_duration=info['duration'], expected_audio=info['audio'])
    return result


def render_motion(config, destination):
    # Imported shots use native 30fps motion curves. Resample the finished shot
    # when a project requests another rate, so spring timing remains consistent.
    if config.get('kind') == 'shot':
        from .runtime import ffmpeg,probe
        destination = Path(destination).resolve()
        if destination.exists():raise FileExistsError(destination)
        destination.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='swarag-shot-',dir=destination.parent) as temp:
            native=Path(temp)/'native.mp4';converted=Path(temp)/'converted.mp4'
            result=node_job('motion-render.mjs',{**config,'fps':30,'output':str(native)})
            native_duration=probe(native)['duration']
            if config['fps']==30 and abs(native_duration-config['duration'])<1/30:
                verify_video(native,expected_duration=config['duration'],expected_audio=False)
                os.replace(native,destination)
            else:
                # Hold the encoded final frame after the shot's native timeline;
                # let motion-blur components own their internal subframe sampling.
                pad=max(0,float(config['duration'])-native_duration)
                ffmpeg(['-y','-i',native,'-vf',f'tpad=stop_mode=clone:stop_duration={pad},fps={config["fps"]}',
                        '-t',str(config['duration']),'-c:v','libx264','-crf','17','-pix_fmt','yuv420p',
                        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-an',converted])
                verify_video(converted,expected_duration=config['duration'],expected_audio=False)
                os.replace(converted,destination)
        result['output']=str(destination)
    else:
        result = node_job('motion-render.mjs', {**config, 'output': str(Path(destination).resolve())})
    verify_video(destination, expected_duration=config['duration'], expected_audio=False)
    return result


def capture(url, directory, *, width=1440, height=900, selector=None):
    from urllib.parse import urlparse
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('Capture requires an HTTP(S) URL without embedded credentials.')
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    return node_job('capture.mjs', {'url': url, 'directory': str(directory), 'width': width, 'height': height, 'selector': selector})
