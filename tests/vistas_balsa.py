"""Vista fixa do Cais da Levada (bairro Ponta Grossa, lado Maceió da balsa) para comparar o visual do jogo antes/depois.
Uso: python3 tests/vistas_piloto.py <pasta_dist> <pasta_saida> [densidade=3]
Sempre o mesmo horário (quarta 10h, sem culto), o mesmo aleatório e o mesmo celular (390x844, 2x)."""
import sys, os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

DIST, OUT = sys.argv[1], sys.argv[2]
DSF = float(sys.argv[3]) if len(sys.argv) > 3 else 3  # iPhone = 3
os.makedirs(OUT, exist_ok=True)
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(H, directory=DIST)); Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d' % srv.server_port
# (nome, x, y, zoom, com_interface)
VISTAS = [
    # o personagem fica na terra, ao lado do começo do trapiche (2 para trás, 12 para o lado livre) (mesmo ponto nas duas versões); câmera no zoom padrão do celular
    ('balsa',        'CAIS', 2.6),
]
INIT = """window.RES_FIXED=1;window.__now='2026-12-09T10:00:00-03:00';window.WELCOME_TEST=0;
(()=>{let s=12345;Math.random=()=>{s=(s*1103515245+12345)%2147483648;return s/2147483648}})();"""
exe = next((p for p in ['/tmp/browser', '/usr/bin/google-chrome'] if Path(p).exists()), None)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox', '--disable-gpu'])
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=DSF, has_touch=True)
    pg.add_init_script(INIT)
    pg.goto(url + '/'); pg.wait_for_timeout(800); pg.evaluate('net.signOut()'); pg.goto(url + '/'); pg.wait_for_timeout(1200)
    pg.evaluate("async()=>{await net.signIn('ana@exemplo.com','demo123');location.reload()}"); pg.wait_for_timeout(3500)
    cais = pg.evaluate("(()=>{const o=piers[0];if(typeof pierGeo==='function')return pierGeo(o).stand;let a=Math.PI,r=99;for(let k=0;k<32;k++){const b=k/32*Math.PI*2;for(let q=2;q<=90;q+=2)if(!isLand(o.x+Math.cos(b)*q,o.y+Math.sin(b)*q)){if(q<r){r=q;a=b}break}}const u={x:Math.cos(a),y:Math.sin(a)},v={x:-u.y,y:u.x};return{x:o.x-u.x*2-v.x*12,y:o.y-u.y*2-v.y*12}})()")
    for nome, _, z in VISTAS:
        x, y = round(cais['x']), round(cais['y'])
        pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
        pg.evaluate(f"(()=>{{teleport({x},{y});cam.x={x};cam.y={y};cam.s={z};parts.length=0}})()")
        pg.wait_for_timeout(1800)
        # sem os avisos que passam por cima (são temporários e mudam a cada execução)
        pg.evaluate("document.querySelectorAll('#toasts .toast').forEach(e=>e.remove());const nt=document.getElementById('notice');if(nt)nt.style.visibility='hidden'")
        pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")  # o desafio do bairro abre ao chegar
        pg.wait_for_timeout(400)  # a câmera fica no enquadramento que o jogo escolhe para o lugar
        pg.screenshot(path=f'{OUT}/{nome}.png')
        print(nome, pg.evaluate("cur?.name"), pg.evaluate("({tela:devicePixelRatio,css:[W,H],canvas:[cv.width,cv.height],DPR,zoom:+cam.s.toFixed(2),pxPorUnidade:+(DPR*cam.s).toFixed(2),boneco:Math.max(1,Math.round(24*VIEW.k/36))*36,teto:RES_CAP,guardado:localStorage.getItem('vila.rescap')})"))
    b.close()
