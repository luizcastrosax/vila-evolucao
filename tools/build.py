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
# avatar humano 2.0 (mesmo gerador do Estúdio de avatar), embutido num escopo próprio
_av = (src / 'avatar2.js').read_text(encoding='utf-8')
html = html.replace('/*__AVATAR2__*/', 'const AV2=(()=>{' + _av + '\nreturn{catalogo,inicial,construir,pesos,esqueleto,braco}})();', 1)
assert '/*__AVATAR2__*/' not in html
html = html.replace('__BUILD__', hashlib.sha256(html.encode()).hexdigest()[:12])
assert '__BAIRROS__' not in html and '__LOCATIONS__' not in html and '__PILAR__' not in html
dist.mkdir(exist_ok=True)
for name in ('index.html', 'vila-offline.html'):
    (dist / name).write_text(html, encoding='utf-8')
# segundo app: Equipe Evolução Gestão (mesmo código e mesmo banco, só o administrativo)
gest = html.replace('<link rel="manifest" href="./app.webmanifest">', '<link rel="manifest" href="./gestao.webmanifest"><script>window.GESTAO=1</script>')
gest = gest.replace('<link rel="apple-touch-icon" href="./vila-192.png">', '<link rel="apple-touch-icon" href="./gestao-192.png">')
gest = gest.replace('<title>Vila Evolução · Equipe de células</title>', '<title>Equipe Evolução Gestão</title>').replace('<meta name="theme-color" content="#113e37">', '<meta name="theme-color" content="#111111">')
assert 'window.GESTAO=1' in gest
# cursos da aba Ensino: só a Gestão carrega (o jogo fica leve)
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cursos as _cursos
_cj = json.dumps(_cursos.build(src), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
gest = gest.replace('<script>window.GESTAO=1</script>', '<script>window.GESTAO=1;window.CURSOS_DATA=' + _cj + '</script>', 1)
# Gestão mora em /gestao/ (escopo próprio): no Android o app do jogo não captura mais o link da Gestão
gdir = dist / 'gestao'
gdir.mkdir(exist_ok=True)
gsub = gest.replace('<head>', '<head><base href="../">', 1)
assert '<base href="../">' in gsub
(gdir / 'index.html').write_text(gsub, encoding='utf-8')
# endereço antigo continua funcionando: redireciona para a pasta nova
(dist / 'gestao.html').write_text('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#111111"><title>Equipe Evolução Gestão</title><link rel="manifest" href="./gestao.webmanifest"><link rel="apple-touch-icon" href="./gestao-192.png"><script>location.replace("./gestao/"+location.search+location.hash)</script></head><body style="font-family:system-ui;padding:24px">Abrindo a Gestão… <a href="./gestao/">toque aqui</a> se não abrir.</body></html>', encoding='utf-8')
import shutil
shutil.copyfile(src / 'supabase.js', dist / 'supabase.js')
for f in ('gestao.webmanifest', 'gestao-192.png', 'gestao-512.png'):
    shutil.copyfile(src / f, dist / f)
shutil.copytree(src / 'biblia', dist / 'biblia', dirs_exist_ok=True)
# motor 3D da prévia (three.js, licença MIT): só é baixado quando o jogador abre o mundo 3D
shutil.copytree(src / 'vendor', dist / 'vendor', dirs_exist_ok=True)
# arte da camisa oficial da Equipe Evolução para o 3D
shutil.copytree(src / 'assets', dist / 'assets', dirs_exist_ok=True)
# base geográfica real (OpenStreetMap, ODbL): gerada por tools/osm_build.py
shutil.copytree(src / 'osm', dist / 'osm', dirs_exist_ok=True)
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
