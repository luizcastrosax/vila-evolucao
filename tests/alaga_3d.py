"""Ação 2 — alagamento localizado: água só no trecho, cavaletes nos acessos, desvio na rota, trânsito fora da água,
veículo barrado, pedestre mais lento e reabertura na estiagem. Uso: python3 tests/alaga_3d.py <dist> <saida>"""
import sys, os, json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
DIST, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(H, directory=DIST)); Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d' % srv.server_port
erros = []
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
    pg = ctx.new_page(); pg.add_init_script("window.__now='2026-12-09T10:30:00-03:00';window.WELCOME_TEST=0;"); pg.on('pageerror', lambda e: erros.append(str(e)[:300]))
    pg.goto(url + '/'); pg.wait_for_timeout(1200); pg.click('#startBtn'); pg.fill('#aemail', 'ana@exemplo.com'); pg.fill('#apass', 'demo123'); pg.click('#authGo'); pg.wait_for_timeout(2500)
    pg.wait_for_function('REDE.ok', timeout=30000)
    fechar = lambda: pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    fechar(); pg.click('#menuBtn'); pg.wait_for_timeout(300); fechar(); pg.click('#menu3D'); pg.wait_for_function('V3.on&&V3.ready', timeout=90000); pg.wait_for_timeout(1500)
    r = pg.evaluate("""(async()=>{const M=PILOT.main;teleport(M[0].x,M[0].y);await new Promise(z=>setTimeout(z,600));
      const antes={lvl:ALAGA.lvl};vilaDebug.alagar(M[0].x,M[0].y+40,true);await new Promise(z=>setTimeout(z,1500));const info=vilaDebug.alaga();
      const fora=a=>{const ux=Math.cos(a.ang),uy=Math.sin(a.ang),s=alagaNaAgua(a.x+ux*8,a.y+uy*8)?-1:1;return{x:a.x+ux*s*10,y:a.y+uy*s*10}};
      const A=fora(ALAGA.acc[0]),B=fora(ALAGA.acc[ALAGA.acc.length-1]);MOUNT='walk';
      const molhado=R=>{let n=0;for(let i=1;i<R.wp.length;i++){const p=R.wp[i-1],q=R.wp[i];for(let t=0;t<=1;t+=.25)if(alagaNaAgua(p.x+(q.x-p.x)*t,p.y+(q.y-p.y)*t))n++}return n};
      const R1=navRoute(A,B);/* trânsito: depois de uns segundos nenhum carro circula dentro da água */await new Promise(z=>setTimeout(z,3500));
      const carrosNaAgua=cars.filter(c=>!c.taken&&!c.far&&ALAGA.r.has(c.r)).length;
      const w0=ALAGA.w[Math.floor(ALAGA.w.length/2)],P={x:(w0.a.x+w0.b.x)/2,y:(w0.a.y+w0.b.y)/2};const mem=MOUNT;MOUNT='van';const vanEntra=walkable(P.x,P.y);MOUNT='walk';const apeEntra=walkable(P.x,P.y);
      teleport(P.x,P.y);await new Promise(z=>setTimeout(z,300));const vel=alagaVel();teleport(A.x,A.y);MOUNT=mem;
      const cais=[...ALAGA.r].some(ri=>piers.some(o=>{const d=pierGeo(o).deck;return ROADS[ri].pts.some(p=>Math.hypot(p.x-d.x,p.y-d.y)<45)}));
      vilaDebug.secar(true);await new Promise(z=>setTimeout(z,1200));/* dia de chuva do calendário: o alagamento natural cai nos bairros das famílias ilhadas */const natural={chuva:eventToday().k==='chuva',areasAlaga:vilaDebug.alaga().areas,areasFamilias:[...new Set(floods().map(f=>f.area))]};
      FLOOD_C={k:today()+eventToday().k,v:[]};ALAGA.lvl=0;await new Promise(z=>setTimeout(z,1200));const R2=navRoute(A,B);const depois=vilaDebug.alaga();MOUNT='van';const vanDepois=walkable(P.x,P.y);MOUNT='walk';
      return{natural,antes,info,rotaAlagada:{pts:R1?.wp.length,km:R1?+(R1.len*REDE.escala/1000).toFixed(2):null,molhado:R1?molhado(R1):-1},rotaSeca:{km:R2?+(R2.len*REDE.escala/1000).toFixed(2):null},carrosNaAgua,vanEntra,apeEntra,vel,cais,depois,vanDepois}})()""")
    print(json.dumps(r, ensure_ascii=False, indent=1))
    i = r['info']
    assert i['lvl'] == 1 and len(i['ruas']) >= 1 and i['trechos'] >= 2 and i['acessos'] >= 1, i
    assert r['rotaAlagada']['km'] and r['rotaAlagada']['molhado'] == 0, r['rotaAlagada']
    assert r['rotaSeca']['km'] and r['rotaSeca']['km'] <= r['rotaAlagada']['km'] + .01, (r['rotaSeca'], r['rotaAlagada'])
    assert r['carrosNaAgua'] == 0, r['carrosNaAgua']
    assert r['vanEntra'] is False and r['apeEntra'] is True and r['vel'] < 1, r
    assert r['cais'] is False, 'a via do cais não pode alagar'
    n = r['natural']
    if n['chuva']: assert n['areasAlaga'] and set(n['areasAlaga']) <= set(n['areasFamilias']), n
    assert r['depois']['trechos'] == 0 and r['depois']['lvl'] == 0 and r['vanDepois'] is True, r['depois']
    # imagem: água, cavalete e placa no acesso; mapa grande com o trecho e os cavaletes
    pg.evaluate("vilaDebug.alagar(PILOT.main[0].x,PILOT.main[0].y+40,true)"); pg.wait_for_timeout(1200)
    pg.evaluate("(()=>{const c=ALAGA.acc[0],ux=Math.cos(c.ang),uy=Math.sin(c.ang),s=alagaNaAgua(c.x+ux*8,c.y+uy*8)?1:-1;teleport(c.x-ux*s*6,c.y-uy*s*6);V3.F={x:ux*s,y:uy*s};V3.pitch=.78})()")
    fechar(); pg.wait_for_timeout(3000); fechar(); pg.screenshot(path=OUT + '/alaga-3d.png')
    pg.tap('#radar'); pg.wait_for_timeout(900); pg.screenshot(path=OUT + '/alaga-mapa.png'); pg.click('#wideBack')
    ctx.close(); b.close()
print('erros', erros); assert not erros, erros
print('ALAGA OK')
