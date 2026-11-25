"""Idempotent Swarag product adaptations; original Apache notices are retained."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
wb=ROOT/'vendor/shotcraft/workbench'
for rel in ('src/App.tsx','src/i18n.ts','index.html'):
    p=wb/rel;s=p.read_text(encoding='utf-8')
    s=s.replace('ShotCraft Workbench','Swarag Motion Studio').replace('ShotCraft <b>Workbench</b>','Swarag <b>Motion Studio</b>')
    p.write_text(s,encoding='utf-8')
p=wb/'src/App.tsx';s=p.read_text(encoding='utf-8')
if 'studioFetch' not in s:
    s=s.replace('const isEditable', 'const studioFetch = (url: string, init: RequestInit = {}) => fetch(url, {...init, headers: {"X-Studio-Key": (window as unknown as {STUDIO_KEY:string}).STUDIO_KEY, "Content-Type":"application/json", ...init.headers}});\n\nconst isEditable')
    s=s.replace('await fetch(', 'await studioFetch(').replace('=> fetch(`/api/export/', '=> studioFetch(`/api/export/')
    s=s.replace('onClick={() => studioFetch(`/api/export/${job.id}/reveal`, { method: "POST" })}', 'onClick={() => window.open(`/media/${job.id}/0?key=${(window as unknown as {STUDIO_KEY:string}).STUDIO_KEY}`, "_blank")}')
    s=s.replace('<span className="logo">', '<a className="btn" href="/">Studio home</a><span className="logo">')
p.write_text(s,encoding='utf-8')
p=wb/'src/demoProject.ts';s=p.read_text(encoding='utf-8').replace('Every shot, *tuned* in one place.','Swarag Video Director').replace('HIT COUNTER · COMBO','MOTION · TIMING · STORY').replace('Drag a card. *Tweak* it. Export.','Create with purpose. @aiwithSwarag')
p.write_text(s,encoding='utf-8')
p=wb/'src/styles.css';s=p.read_text(encoding='utf-8').replace('--bg: #121215','--bg: #101c30').replace('--accent: #0a84ff','--accent: #3478f6')
p.write_text(s,encoding='utf-8')
p=wb/'src/cards/media-cards.tsx';s=p.read_text(encoding='utf-8').replace('staticFile(file)','(/^(https?:|blob:)/.test(file) ? file : staticFile(file))');p.write_text(s,encoding='utf-8')
p=ROOT/'studio/web/index.html';s=p.read_text(encoding='utf-8')
if 'href="/workbench/"' not in s:s=s.replace('<button data-tab="credits">Credits</button>','<button data-tab="credits">Credits</button><a href="/workbench/">Motion timeline ↗</a>')
s=s.replace("let active='create';","let active='create';let lastJobs='';")
s=s.replace("const list=await api('/api/jobs');$('job-list').innerHTML", "const list=await api('/api/jobs');const snapshot=JSON.stringify(list);if(snapshot===lastJobs)return;lastJobs=snapshot;$('job-list').innerHTML")
p.write_text(s,encoding='utf-8')
