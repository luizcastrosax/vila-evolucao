"""Três ambientes diferentes no mundo 3D, no enquadramento normal de quem joga (câmera de ombro, andando).
Centro (comércio e casario), Ponta Verde (orla e alto padrão) e Vergel do Lago (comunidade da beira da lagoa).
Uso: python3 tests/vistas_ambientes3d.py <pasta_dist> <pasta_saida> [hora]"""
import sys, os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
DIST, OUT = sys.argv[1], sys.argv[2]; HORA = sys.argv[3] if len(sys.argv) > 3 else '10:00'
os.makedirs(OUT, exist_ok=True)
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(H, directory=DIST)); Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d' % srv.server_port
INIT = "window.RES_FIXED=1;window.__now='2026-12-09T%s:00-03:00';window.WELCOME_TEST=0;(()=>{let s=12345;Math.random=()=>{s=(s*1103515245+12345)%%2147483648;return s/2147483648}})();" % HORA
# (nome, ponto inicial, direção da caminhada)
# cada vista começa na calçada de uma rua real do bairro e olha ao longo dela, como quem está andando
RUA = """(nome,viz)=>{const a=byName[nome];const rs=ROADS.filter(r=>areas[r.i]===a||areas[r.j]===a);const r=rs.find(r=>areas[r.i].name===viz||areas[r.j].name===viz)||rs[0];const P=areas[r.i]===a?r.pts:[...r.pts].reverse();const p0=P[1],p1=P[Math.min(3,P.length-1)],L=Math.hypot(p1.x-p0.x,p1.y-p0.y),ux=(p1.x-p0.x)/L,uy=(p1.y-p0.y)/L;return{x:p0.x-uy*7.5,y:p0.y+ux*7.5,fx:ux,fy:uy}}"""
LUGARES = [('centro', 'Centro', 'Jaraguá'), ('orla', 'Ponta Verde', 'Pajuçara'), ('comunidade', 'Vergel do Lago', '')]
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox', '--ignore-gpu-blocklist'])
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True)
    pg.add_init_script(INIT); erros = []; pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    pg.goto(url + '/'); pg.wait_for_timeout(800); pg.evaluate('net.signOut()'); pg.goto(url + '/'); pg.wait_for_timeout(1200)
    pg.evaluate("async()=>{await net.signIn('ana@exemplo.com','demo123');location.reload()}"); pg.wait_for_timeout(3500)
    pg.evaluate("(()=>{const p=active();for(const a of areas)if(!p.found.includes(a.name))p.found.push(a.name)})()")
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    pg.evaluate("window.__t0=performance.now();document.getElementById('v3Btn').click()")
    pg.wait_for_function("V3.on", timeout=60000); print('3D abriu em', round(pg.evaluate('performance.now()-__t0')), 'ms'); pg.wait_for_timeout(1500)
    assert pg.evaluate('V3.on') and pg.inner_text('#v3Btn') == '2D'
    for nome, bairro, idx in LUGARES:
        q = pg.evaluate(f"({RUA})('{bairro}','{idx}')") if nome != 'centro' else pg.evaluate("(()=>{const a=PILOT.main[0],c=PILOT.cat,dx=c.x-a.x,dy=c.y-30-a.y,L=Math.hypot(dx,dy);return{x:a.x,y:a.y,fx:dx/L,fy:dy/L}})()")
        pg.evaluate(f"(()=>{{teleport({q['x']},{q['y']});V3.F={{x:{q['fx']},y:{q['fy']}}}}})()")
        pg.wait_for_timeout(3000); pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
        pg.focus('#world'); pg.keyboard.down('ArrowUp'); pg.wait_for_timeout(1500)
        pg.evaluate("document.querySelectorAll('#toasts .toast').forEach(e=>e.remove());const n=document.getElementById('notice');if(n)n.style.visibility='hidden'")
        pg.screenshot(path=f'{OUT}/{nome}.png'); pg.keyboard.up('ArrowUp'); pg.wait_for_timeout(300)
        print(nome, pg.evaluate("[...V3LOT.values()].flat().length"),'lotes', pg.evaluate("cur?.name"), pg.evaluate("profileOf(cur?.name||'')"), pg.evaluate("V3.inst.reduce((n,m)=>n+m.count,0)"), 'peças')
    print('erros', erros); assert not erros
    b.close()
