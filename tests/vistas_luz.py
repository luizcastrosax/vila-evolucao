"""Antes/depois da iluminação no 3D, mesma câmera e mesmo ponto: Centro de manhã com o protagonista andando,
Ponta Verde no fim da tarde e Vergel do Lago à noite com chuva.
Uso: python3 tests/vistas_luz.py <pasta_dist> <pasta_saida>"""
import sys, os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
DIST, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(H, directory=DIST)); Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d' % srv.server_port
RUA = """(nome,viz)=>{const a=byName[nome];const rs=ROADS.filter(r=>areas[r.i]===a||areas[r.j]===a);const r=rs.find(r=>areas[r.i].name===viz||areas[r.j].name===viz)||rs[0];const P=areas[r.i]===a?r.pts:[...r.pts].reverse();const p0=P[1],p1=P[Math.min(3,P.length-1)],L=Math.hypot(p1.x-p0.x,p1.y-p0.y),ux=(p1.x-p0.x)/L,uy=(p1.y-p0.y)/L;return{x:p0.x-uy*7.5,y:p0.y+ux*7.5,fx:ux,fy:uy}}"""
CENAS = [('1-centro-manha-andando', '10:00', "(()=>{const a=PILOT.main[0],c=PILOT.cat,dx=c.x-a.x,dy=c.y-30-a.y,L=Math.hypot(dx,dy);return{x:a.x,y:a.y,fx:dx/L,fy:dy/L}})()", True, False),
         ('2-ponta-verde-fim-de-tarde', '16:50', f"({RUA})('Ponta Verde','Pajuçara')", False, False),
         ('3-vergel-noite-chuva', '19:40', f"({RUA})('Vergel do Lago','')", False, True)]
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox', '--ignore-gpu-blocklist'])
    for nome, hora, pt, anda, chuva in CENAS:
        pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True)
        pg.add_init_script("window.RES_FIXED=1;window.__now='2026-12-09T%s:00-03:00';window.WELCOME_TEST=0;(()=>{let s=12345;Math.random=()=>{s=(s*1103515245+12345)%%2147483648;return s/2147483648}})();" % hora)
        pg.goto(url + '/'); pg.wait_for_timeout(800); pg.evaluate('net.signOut()'); pg.goto(url + '/'); pg.wait_for_timeout(1200)
        pg.evaluate("async()=>{await net.signIn('ana@exemplo.com','demo123');location.reload()}"); pg.wait_for_timeout(3500)
        pg.evaluate("(()=>{const p=active();for(const a of areas)if(!p.found.includes(a.name))p.found.push(a.name);p.log.push({type:'church',day:today()})})()")
        pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());v3Open()"); pg.wait_for_function('V3.on', timeout=60000)
        q = pg.evaluate(pt)
        pg.evaluate(f"(()=>{{teleport({q['x']},{q['y']});V3.F={{x:{q['fx']},y:{q['fy']}}};V3.camP=null;V3.camL=null}})()")
        if chuva: pg.evaluate("(()=>{cur=areaAt(pl.x,pl.y);STORM={areas:new Set([cur.name]),until:Date.now()+1e8}})()")
        pg.wait_for_timeout(4000); pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.querySelectorAll('#toasts .toast').forEach(e=>e.remove());const n=document.getElementById('notice');if(n)n.style.visibility='hidden'")
        if anda: pg.focus('#world'); pg.keyboard.down('ArrowUp'); pg.wait_for_timeout(1300)
        pg.screenshot(path=f'{OUT}/{nome}.png')
        if anda: pg.keyboard.up('ArrowUp')
        print(nome, pg.evaluate("cur?.name"))
        pg.close()
    b.close()
