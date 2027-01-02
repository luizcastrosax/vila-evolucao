"""Prévia 3D: abre o jogo pelo caminho normal (entrar → partida salva → mapa), registra a vista 2D na câmera normal,
abre o mundo 3D pelo menu (⋯ → aba Jogo → "Abrir o mundo 3D") e fotografa o MESMO ponto em 3D.
Também anda com o teclado em 3D (entrada normal), confere colisão com prédio e água e usa uma interação que já existe.
Uso: python3 tests/vistas_3d.py <pasta_dist> <pasta_saida>"""
import sys, os, json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

DIST, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(H, directory=DIST)); Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d' % srv.server_port
INIT = """window.RES_FIXED=1;window.__now='2026-12-09T10:00:00-03:00';window.WELCOME_TEST=0;
(()=>{let s=12345;Math.random=()=>{s=(s*1103515245+12345)%2147483648;return s/2147483648}})();"""
# áreas tecnicamente diferentes: centro denso (marcos e cruzamento), cais na lagoa (água e píer), orla marítima, cidade de Pilar
AREAS = {'centro': 'PILOT.main[0]', 'cais': 'pierGeo(piers[0]).stand', 'orla': "(()=>{const o=landmarks.find(o=>o.id==='cadeira');return{x:o.ax,y:o.ay+42}})()", 'pilar': "(()=>{const o=landmarks.find(o=>o.id==='aviao');return{x:o.x+20,y:o.y+40}})()"}
# para onde a câmera olha em cada área (o marco do lugar); no 2D o norte fica sempre para cima
OLHA = {'centro': 'PILOT.cat', 'cais': 'pierGeo(piers[0]).boat', 'orla': "landmarks.find(o=>o.id==='cadeira')", 'pilar': "landmarks.find(o=>o.id==='aviao')"}
def limpar(pg):
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.querySelectorAll('#toasts .toast').forEach(e=>e.remove());const n=document.getElementById('notice');if(n)n.style.visibility='hidden'")
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox', '--ignore-gpu-blocklist'])
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True)
    pg.add_init_script(INIT)
    erros = []; pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    pg.goto(url + '/'); pg.wait_for_timeout(800); pg.evaluate('net.signOut()'); pg.goto(url + '/'); pg.wait_for_timeout(1200)
    pg.evaluate("async()=>{await net.signIn('ana@exemplo.com','demo123');location.reload()}"); pg.wait_for_timeout(3500)
    pg.evaluate("(()=>{const p=active();for(const a of areas)if(!p.found.includes(a.name))p.found.push(a.name)})()")  # sem o desafio do bairro abrindo em cada chegada
    pts = {k: pg.evaluate(v) for k, v in AREAS.items()}
    # 2D, câmera normal do jogo
    for k, q in pts.items():
        limpar(pg); pg.evaluate(f"teleport({q['x']},{q['y']});cam.init=false"); pg.wait_for_timeout(1800); limpar(pg); pg.wait_for_timeout(300)
        pg.screenshot(path=f'{OUT}/{k}-2d.png')
    # abre o 3D pelo menu: ⋯ → aba Jogo → botão
    pg.click('#menuBtn'); pg.wait_for_timeout(400); pg.evaluate("showTab('jogo')"); pg.wait_for_timeout(200)
    pg.click('#v3Open'); pg.wait_for_timeout(6000)
    st = pg.evaluate("({on:V3.on,ready:V3.ready,menu:document.body.classList.contains('menu'),gl:!!V3.R})"); print('3D', st)
    assert st['on'] and st['ready'] and not st['menu'], st
    for k, q in pts.items():
        limpar(pg); pg.evaluate(f"(()=>{{teleport({q['x']},{q['y']});const o={OLHA[k]},dx=o.x-pl.x,dy=o.y-pl.y,L=Math.hypot(dx,dy)||1;V3.F={{x:dx/L,y:dy/L}}}})()"); pg.wait_for_timeout(3500); limpar(pg); pg.wait_for_timeout(500)
        pg.screenshot(path=f'{OUT}/{k}-3d.png')
    # entrada normal: teclado (seta para cima = para a frente da câmera) move o protagonista
    q = pts['centro']; pg.evaluate(f"teleport({q['x']},{q['y']});V3.F={{x:0,y:-1}}"); pg.wait_for_timeout(1500)
    pg.evaluate('v3Quality(3)'); pg.wait_for_timeout(600); a = pg.evaluate('[pl.x,pl.y]'); pg.focus('#world'); pg.keyboard.down('ArrowUp'); pg.wait_for_timeout(1500); pg.keyboard.up('ArrowUp'); bb = pg.evaluate('[pl.x,pl.y]')    # daqui em diante qualidade leve: o navegador de teste não tem placa de vídeo (as capturas acima já foram na alta)
    print('andou', round(bb[0]-a[0], 1), round(bb[1]-a[1], 1)); assert bb[1] < a[1] - 2, (a, bb)
    pg.screenshot(path=f'{OUT}/centro-3d-andando.png')
    # colisão: a fachada da Catedral é sólida no 3D; a água continua bloqueando
    assert pg.evaluate("(()=>{const c=lmPlace(PILOT.cat);return V3.solid(c.x,c.y-10)&&!walkable(c.x,c.y-10)&&walkable(c.x,c.y+8)})()")  # o prédio da Catedral pode sair de cima da rua (lmPlace)
    assert pg.evaluate("(()=>{const g=pierGeo(piers[0]);return !walkable(g.boat.x,g.boat.y)})()")
    # interação que já existe: ir até a porta da Catedral e entrar
    pg.evaluate("teleport(PILOT.main[3].x,PILOT.main[3].y)"); pg.wait_for_timeout(1500)
    for q in ['PILOT.main[4]', '{x:PILOT.cat.ax,y:PILOT.cat.ay+4}']:
        pg.evaluate(f"goal={{x:({q}).x,y:({q}).y}}"); pg.wait_for_timeout(4500)
    act = pg.inner_text('#act'); print('botão', act); assert 'Catedral' in act
    pg.screenshot(path=f'{OUT}/centro-3d-porta.png')
    pg.evaluate("document.getElementById('act').click()"); pg.wait_for_timeout(800)
    assert pg.evaluate("[...document.querySelectorAll('dialog[open]')].length>0"), 'a interação não abriu'
    pg.screenshot(path=f'{OUT}/centro-3d-interacao.png')
    limpar(pg)
    # tocar no chão em 3D leva o personagem até lá (o toque vira ponto no mundo 3D)
    w = pg.evaluate("V3.pick(195,560)"); print('toque ->', w)
    # volta ao 2D
    pg.evaluate("document.getElementById('v3Btn').click()"); pg.wait_for_timeout(500); assert not pg.evaluate('V3.on')
    fps = None
    print('erros', erros); assert not erros
    b.close()
print('3D OK')
