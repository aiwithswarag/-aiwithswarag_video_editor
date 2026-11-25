"""Generate a static, deterministic registry for all imported current ShotCraft shots."""
from pathlib import Path
import json
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / 'vendor/shotcraft'
cards = json.loads((VENDOR / 'gallery/api/library.json').read_text(encoding='utf-8'))['cards']
meta = {c['name']: c for c in cards}
rows, imports = [], []
for p in sorted((VENDOR / 'demos').rglob('*.tsx')):
    relative = p.relative_to(VENDOR / 'demos')
    if any(part.startswith('_') for part in relative.parts):
        continue
    source = p.read_text(encoding='utf-8')
    stem = p.stem
    if not re.search(rf'export const {re.escape(stem)}\s*:\s*React\.FC\s*=', source):
        continue
    if stem == 'ClipCardLooping':
        continue
    duration = re.search(r'export const (\w+_DURATION|\w+_DUR)\s*=', source)
    index = len(rows)
    extra = f', {duration[1]} as duration{index}' if duration else ''
    imports.append(f'import {{ {stem} as Shot{index}{extra} }} from "../vendor/shotcraft/demos/{relative.with_suffix("").as_posix()}";')
    slug = relative.parts[1]
    info = meta.get(slug, {})
    rows.append({'id': stem, 'slug': slug, 'category': relative.parts[0],
                 'summary': info.get('summary', ''), 'duration_expression': f'duration{index}' if duration else '150',
                 'source': relative.as_posix()})
out = '\n'.join(imports) + '\nexport const SHOTS = {\n'
for i, row in enumerate(rows):
    out += f'  "{row["id"]}": {{ component: Shot{i}, duration: {row["duration_expression"]} }},\n'
out += '} as const;\n'
(ROOT / 'studio').mkdir(exist_ok=True)
(ROOT / 'studio/shot-index.ts').write_text(out, encoding='utf-8')
(ROOT / 'assets/shot-catalog.json').write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding='utf-8')
public = ROOT / 'studio/public'
(public / 'fonts').mkdir(parents=True, exist_ok=True)
for p in (ROOT / 'fonts').glob('*.ttf'):
    shutil.copy2(p, public / 'fonts' / p.name)
for folder, target in [('_textures', 'textures/live'), ('_legacy/_textures', 'legacy-textures'), ('_fixtures', 'fixtures')]:
    source = VENDOR / 'demos' / folder
    if source.exists():
        shutil.copytree(source, public / target, dirs_exist_ok=True)
print(json.dumps({'shots': len(rows), 'output': 'assets/shot-catalog.json'}))

# The upstream workbench uses static registries in both Vite and Remotion.
wb=VENDOR/'workbench/src'
(wb/'cards/demo-index.ts').write_text('import {SHOTS} from "../../../../../studio/shot-index";\nexport const DEMO_MODULES = Object.entries(SHOTS).map(([stem,shot])=>({stem,slug:stem,component:shot.component,duration:shot.duration}));\n',encoding='utf-8')
metadata={r['id']:{'name':r['id'],'nameEn':r['id'],'card':r['slug'],'category':r['category'],'categoryKey':r['category'],'summary':r['summary'],'summaryEn':''} for r in rows}
(wb/'cards/demoMeta.ts').write_text('export const DEMO_META: Record<string,{name:string;nameEn:string;card:string;category:string;categoryKey:string;summary?:string;summaryEn?:string;preview?:string}> = '+json.dumps(metadata,ensure_ascii=False)+';\nexport const DEMO_CATEGORIES: string[] = '+json.dumps(sorted({r['category'] for r in rows}))+';\nexport const DEMO_CATEGORY_EN: Record<string,string> = {};\nexport const DEMO_TEXT_RU: Record<string,string> = {};\n',encoding='utf-8')
legacy=json.loads((VENDOR/'demos/_legacy/manifest.json').read_text(encoding='utf-8'))['cards']
out='import type React from "react";\n'
out+='\n'.join(f'import {{ {r["stem"]} as Legacy{i} }} from "@demos/_legacy/{r["path"]}";' for i,r in enumerate(legacy))
out+='\nexport const LEGACY_DEMO_MODULES: {stem:string;name:string;nameEn?:string;category:string;duration:number;component:React.ComponentType<Record<string,unknown>>}[] = [\n'
out+=',\n'.join('{...'+json.dumps({k:r[k] for k in ('stem','name','category','duration')})+f',component:Legacy{i}'+'}' for i,r in enumerate(legacy))+'\n];\n'
(wb/'cards/legacy-index.ts').write_text(out,encoding='utf-8')
(wb/'mediaManifest.ts').write_text('export type MediaItem = {file:string;dir:string;name:string;kind:"video"|"image"|"audio"};\nexport const MEDIA_ITEMS: MediaItem[] = [];\nexport const BGM_LIB: {file:string;name:string}[] = [];\n',encoding='utf-8')
(wb/'projMeta.ts').write_text('export const PROJ_DIR="";export const PROJ_LINKED=false;export const PROJ_HAS_MANIFEST=false;\n',encoding='utf-8')
