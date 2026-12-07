"""Monta a pasta dist a partir de src: python tools/build.py"""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
src, dist = root / 'src', root / 'dist'
html = (src / 'app.html').read_text(encoding='utf-8')
html = html.replace('__BAIRROS__', (src / 'bairros.json').read_text(encoding='utf-8').strip())
html = html.replace('__LOCATIONS__', (src / 'locations.json').read_text(encoding='utf-8').strip())
html = html.replace('__PILAR__', (src / 'pilar.json').read_text(encoding='utf-8').strip())
html = html.replace('__BUILD__', hashlib.sha256(html.encode()).hexdigest()[:12])
assert '__BAIRROS__' not in html and '__LOCATIONS__' not in html and '__PILAR__' not in html
dist.mkdir(exist_ok=True)
for name in ('index.html', 'vila-offline.html'):
    (dist / name).write_text(html, encoding='utf-8')
import shutil
shutil.copyfile(src / 'supabase.js', dist / 'supabase.js')
shutil.copytree(src / 'biblia', dist / 'biblia', dirs_exist_ok=True)
cfg = dist / 'config.js'
if not cfg.exists():  # nunca sobrescreve as chaves já preenchidas
    cfg.write_text((src / 'config.example.js').read_text(encoding='utf-8'), encoding='utf-8')
files = ['vila-offline.html', 'vila-192.png', 'vila-512.png', 'app.webmanifest', 'supabase.js']
hashes = {f: hashlib.sha256((dist / f).read_bytes()).hexdigest() for f in files}
version = hashlib.sha256(''.join(hashes.values()).encode()).hexdigest()[:16]
sw = (src / 'vila-sw.template.js').read_text(encoding='utf-8')
sw = sw.replace('__HASHES__', json.dumps(hashes)).replace('__VERSION__', version)
(dist / 'vila-sw.js').write_text(sw, encoding='utf-8')
print('dist pronto · versão', version, '·', len(html) // 1024, 'KB')
