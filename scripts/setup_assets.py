"""Download public font/model assets once. Never sends user media or text."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
MODELS = {
    'kokoro-v1.0.onnx': 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx',
    'voices-v1.0.bin': 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin',
}
FONTS = {
    'InterTight.ttf': ('intertight', 'InterTight[wght].ttf'),
    'Newsreader.ttf': ('newsreader', 'Newsreader[opsz,wght].ttf'),
    'Newsreader-Italic.ttf': ('newsreader', 'Newsreader-Italic[opsz,wght].ttf'),
    'JetBrainsMono.ttf': ('jetbrainsmono', 'JetBrainsMono[wght].ttf'),
    'SpecialElite.ttf': ('specialelite', 'SpecialElite-Regular.ttf'),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--narration', action='store_true')
    parser.add_argument('--fonts', action='store_true')
    parser.add_argument('--vendor', action='store_true', help='Install pinned public motion textures and template fonts')
    parser.add_argument('--record-hashes', action='store_true', help='Maintainer-only initial lock generation')
    args = parser.parse_args()
    lock_path = ROOT / 'assets/downloads.lock.json'
    lock = json.loads(lock_path.read_text()) if lock_path.exists() else {}
    items = []
    if args.vendor:
        vendor=json.loads((ROOT/'assets/vendor-downloads.lock.json').read_text(encoding='utf-8'))
        for asset in vendor:
            target=(ROOT/asset['path']).resolve()
            if not asset['path'].startswith('vendor/') or ROOT.resolve() not in target.parents:raise ValueError('Invalid vendor asset path')
            if not asset['url'].startswith('https://raw.githubusercontent.com/'):raise ValueError('Invalid vendor asset URL')
            lock[asset['path']]=asset
            items.append((asset['path'],target,asset['url']))
    if args.narration:
        for name, url in MODELS.items():
            items.append((f'kokoro/{name}', ROOT / '.cache/kokoro' / name, url))
    if args.fonts:
        for name, (family, filename) in FONTS.items():
            section = 'apache' if family == 'specialelite' else 'ofl'
            notice = 'LICENSE.txt' if section == 'apache' else 'OFL.txt'
            local_notice = f'LICENSE-{family}.txt' if section == 'apache' else f'OFL-{family}.txt'
            items.append((f'fonts/{name}', ROOT / 'fonts' / name, f'https://raw.githubusercontent.com/google/fonts/main/{section}/{family}/{urllib.parse.quote(filename)}'))
            items.append((f'fonts/{local_notice}', ROOT / 'fonts' / local_notice, f'https://raw.githubusercontent.com/google/fonts/main/{section}/{family}/{notice}'))
    for key, destination, url in items:
        url=lock.get(key,{}).get('url',url)
        expected = lock.get(key, {}).get('sha256')
        if not expected and not args.record_hashes:
            raise RuntimeError(f'No checksum recorded for {key}')
        if not destination.exists():
            print(f'Downloading public asset: {key}', flush=True)
            destination.parent.mkdir(parents=True, exist_ok=True)
            partial = destination.with_suffix(destination.suffix + '.download')
            try:
                request = urllib.request.Request(url, headers={'User-Agent': 'Swarag-Video-Director/2.0'})
                with urllib.request.urlopen(request, timeout=120) as response, partial.open('wb') as stream:
                    while block := response.read(1024 * 1024):
                        stream.write(block)
                with partial.open('rb') as downloaded:
                    digest = hashlib.file_digest(downloaded, 'sha256').hexdigest()
                if expected and digest != expected:
                    raise RuntimeError(f'Checksum mismatch: {key}')
                os.replace(partial, destination)
            finally:
                partial.unlink(missing_ok=True)
        with destination.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if expected and digest != expected:
            raise RuntimeError(f'Installed asset checksum mismatch: {key}')
        lock[key] = {'url': url, 'sha256': digest, 'bytes': destination.stat().st_size,
                     'license': 'Apache-2.0' if key.startswith('kokoro/') or 'specialelite' in key.lower() else 'OFL-1.1'}
        print(f'Verified {key}', flush=True)
    if args.record_hashes:
        lock_path.write_text(json.dumps(lock, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    import urllib.parse
    main()
