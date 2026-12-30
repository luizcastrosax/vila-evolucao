"""Vistas fixas da área-piloto (Centro de Maceió) para comparar o visual do jogo antes/depois.
Uso: python3 tests/vistas_piloto.py <pasta_dist> <pasta_saida> [densidade=3]
Também grava, para cada vista, uma foto durante a caminhada (sufixo -andando).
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
    ('1-entrada',     4335, 11118, 2.6),   # chegando ao Centro pela via que vem de Jaraguá
    ('2-exploracao',  4262, 11058, 2.6),   # trecho de rua entre o Teatro Deodoro e a Catedral
    ('3-aproximacao', 4136, 10978, 4.2),   # personagem diante da Catedral (missão 1 e "Entrar")
]
INIT = """window.__now='2026-12-09T10:00:00-03:00';window.WELCOME_TEST=0;
(()=>{let s=12345;Math.random=()=>{s=(s*1103515245+12345)%2147483648;return s/2147483648}})();"""
exe = next((p for p in ['/tmp/browser', '/usr/bin/google-chrome'] if Path(p).exists()), None)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox', '--disable-gpu'])
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=DSF, has_touch=True)
    pg.add_init_script(INIT)
    pg.goto(url + '/'); pg.wait_for_timeout(800); pg.evaluate('net.signOut()'); pg.goto(url + '/'); pg.wait_for_timeout(1200)
    pg.evaluate("async()=>{await net.signIn('ana@exemplo.com','demo123');location.reload()}"); pg.wait_for_timeout(3500)
    for nome, x, y, z in VISTAS:
        pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
        pg.evaluate(f"(()=>{{teleport({x},{y});cam.x={x};cam.y={y};cam.s={z};parts.length=0}})()")
        pg.wait_for_timeout(1800)
        # sem os avisos que passam por cima (são temporários e mudam a cada execução)
        pg.evaluate("document.querySelectorAll('#toasts .toast,#notice').forEach(e=>e.remove())")
        pg.evaluate(f"(()=>{{cam.x={x};cam.y={y};cam.s={z}}})()"); pg.wait_for_timeout(400)
        pg.screenshot(path=f'{OUT}/{nome}.png')
        # caminhada: segura a seta para a esquerda e fotografa no meio do passo
        pg.keyboard.down('ArrowLeft'); pg.wait_for_timeout(650)
        pg.screenshot(path=f'{OUT}/{nome}-andando.png')
        pg.keyboard.up('ArrowLeft'); pg.wait_for_timeout(200)
        print(nome, pg.evaluate("cur?.name"), pg.evaluate("near?.name||near?.id||''"))
    b.close()
