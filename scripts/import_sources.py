"""Import audited reusable components, retaining licenses and file provenance.

This is a maintainer command, never run by the renderer or installation process.
It reads downloaded source folders; it does not execute their setup/agent scripts.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'captions': ('claude-caption-styles-main', 'Vibha-Ramprakash/claude-caption-styles', 'c1a594de6552f63f5c0f0169a0211276bacd97af', ['LICENSE', 'captions.js', 'render.html']),
    'motion': ('claude-remotion-skill-main', 'haidrrrry/claude-remotion-skill', '1dcbe5e3fc6cf970bd10d3cc05f0a8a5d19d0383', ['LICENSE', 'examples/src/components', 'examples/src/theme.ts', 'examples/scripts', 'remotion-motion-graphics/references']),
    'director': ('vaibhav-video-editor-main', 'V413havai/vaibhav-video-editor', 'a6056dfdb2d86290f2a1b0b6c2dd89627c6771bd', ['LICENSE', 'scripts/apply_keep.py', 'scripts/check_words.py', 'scripts/sound_mix.py', 'scripts/voice_lines.py', 'references']),
    'toolkit': ('claude-code-video-toolkit-main', 'digitalsamba/claude-code-video-toolkit', 'a89a32078bf1bad0107a43c228de38ced2baee89', ['LICENSE', 'tools/highlights.py', 'tools/cutdown.py', 'tools/cutdown_tracking.py', 'tools/media_ops.py', 'tools/transcript.py', 'tools/win_encoding.py', 'tools/sync_check.py', 'tools/contact_sheet.py', 'tools/pacing.py', 'tools/blender_render.py']),
    'fframes': ('fframes-main', 'dmtrKovalenko/fframes', '1cb19402df8d734a0a9511832b37c646f68a9226', ['LICENSE.txt', 'cargo-fframes/templates', 'skills/fframes-video/references']),
    'shotcraft': ('video-shotcraft-main', 'Vincentwei1021/video-shotcraft', '075b548c2405a07b77129eb448b0b504fc60dea3', ['LICENSE', 'demos', 'assets/lib', 'assets/scripts/sfx-source.py', 'references', 'gallery/api/library.json', 'gallery/translations.js', 'workbench', 'template/src', 'jianying-export']),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('downloads', type=Path)
    args = parser.parse_args()
    records = []
    for name, (folder, repo, commit, selected) in SOURCES.items():
        source = args.downloads / folder / folder
        dest = ROOT / 'vendor' / name
        if dest.exists():
            raise FileExistsError(f'Refusing to overwrite an adapted vendor tree: {dest}')
        files = []
        for item in selected:
            p = source / item
            if not p.exists():
                continue
            for f in ([p] if p.is_file() else p.rglob('*')):
                if not f.is_file() or any(x in {'.git', 'node_modules', '__pycache__'} for x in f.parts):
                    continue
                # Marketing recordings, music libraries and unrelated brand assets are not part of the engine.
                if f.suffix.lower() in {'.mp4', '.mov', '.mp3', '.wav', '.m4a', '.webm'}:
                    continue
                rel = f.relative_to(source)
                out = dest / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, out)
                files.append({'path': rel.as_posix(), 'upstream_sha256': hashlib.sha256(f.read_bytes()).hexdigest()})
        records.append({'id': name, 'repository': f'https://github.com/{repo}', 'reference_commit': commit,
                        'license': 'Apache-2.0' if name == 'shotcraft' else 'MIT', 'files': files})
        print(f'{name}: {len(files)} files')
    (ROOT / 'vendor' / 'manifest.json').write_text(json.dumps({'version': 1, 'components': records}, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
