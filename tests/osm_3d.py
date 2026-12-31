"""Base geográfica real (OpenStreetMap) no Vila Evolução: carga, ruas com nome e sentido, limites, corredor
Maceió–Pilar, trânsito na mão certa, rota A* pelas ruas reais, mapa grande com nomes e créditos, 3D andando.
Uso: python3 tests/osm_3d.py <pasta_dist> <pasta_saida>  (emulação de iPhone 390x844 + PC 1280x720)"""
import sys, os, json, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
DIST, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(H, directory=DIST)); Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d' % srv.server_port
INIT = "window.__now='2026-12-09T10:30:00-03:00';window.WELCOME_TEST=0;"
res = {}; erros = []
def fechar(pg): pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
def entrar(pg, tres=True):
    pg.goto(url + '/'); pg.wait_for_timeout(1200)
    pg.click('#startBtn'); pg.fill('#aemail', 'ana@exemplo.com'); pg.fill('#apass', 'demo123'); pg.click('#authGo'); pg.wait_for_timeout(2500)
    pg.wait_for_function('REDE.ok', timeout=30000)
    pg.evaluate("(()=>{const p=active();for(const a of areas)if(!p.found.includes(a.name))p.found.push(a.name);p.hp=100})()")
    fechar(pg)
    if tres:
        pg.click('#menuBtn'); pg.wait_for_timeout(300); fechar(pg); pg.click('#menu3D'); pg.wait_for_function('V3.on&&V3.ready', timeout=90000); pg.wait_for_timeout(1200)

with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox', '--ignore-gpu-blocklist'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True,
                        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
    pg = ctx.new_page(); pg.add_init_script(INIT); pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    t0 = time.time(); entrar(pg, tres=False); res['carga_s'] = round(time.time() - t0, 1)
    # 1) rede carregada e única: ROADS é a base OSM
    r = pg.evaluate("""(()=>{const nomes=new Set(ROADS.map(r=>r.name).filter(Boolean)),ow=ROADS.filter(r=>r.ow).length,corr=ROADS.filter(r=>r.corr).length;
      const chave=['Avenida Fernandes Lima','Avenida Durval de Góes Monteiro','Avenida Álvaro Otacílio','Rua do Comércio','Avenida Doutor Antônio Gouveia'].map(n=>[n,nomes.has(n)]);
      return{ruas:ROADS.length,nomes:nomes.size,maoUnica:ow,corredor:corr,chave,mun:Object.keys(REDE.mun),lugares:REDE.lugares.length,escala:REDE.escala,
        tiles:REDE.tiles.size,lamps:lamps.length,credito:!document.getElementById('osmCredit').hidden,mPorUnidade:ESCALA.mPorUnidadeGeo}})()""")
    res['rede'] = r
    assert r['ruas'] > 25000 and r['nomes'] > 3000 and r['maoUnica'] > 500 and r['corredor'] > 50, r
    assert set(r['mun']) >= {'Maceió', 'Pilar'} and r['credito'] and abs(r['mPorUnidade'] - 3.26) < .05, r
    assert sum(1 for _, ok in r['chave'] if ok) >= 3, r['chave']
    # 2) trânsito respeita a mão única (sentido do carro = sentido permitido) depois de rodar
    pg.wait_for_timeout(6000)
    t = pg.evaluate("(()=>{let ok=0,bad=0;for(const c of cars){const r=ROADS[c.r];if(!r.ow)continue;if(c.fw===r.ow)ok++;else bad++}return{ok,bad}})()")
    res['transito_mao_unica'] = t
    assert t['bad'] == 0, t
    # 3) bairros e igreja continuam sobre a rua real mais próxima (alinhamento)
    al = pg.evaluate("(()=>{const out=[];for(const a of areas.slice(0,40)){const b=roadNear(a.anchor.x,a.anchor.y,300);out.push(b?b.d:999)}out.sort((x,y)=>x-y);return{mediana:out[out.length>>1],max:out[out.length-1]}})()")
    res['alinhamento_bairros_unidades'] = al
    assert al['mediana'] < 60, al
    # 4) rota A* pelas ruas: Centro de Maceió -> Pilar, a pé e de carro (mão única)
    rota = pg.evaluate("""(()=>{const A=byName['Centro']?.anchor||areas[0].anchor,P=areas.find(a=>/Pilar/i.test(a.city||'')||a.pilar)||areas[areas.length-1];
      const t0=performance.now(),R=navRoute(A,P.anchor),ms=performance.now()-t0;MOUNT='car';const t1=performance.now(),R2=navRoute(A,P.anchor),ms2=performance.now()-t1;MOUNT='walk';
      const linha=Math.hypot(P.anchor.x-A.x,P.anchor.y-A.y);return{destino:P.name,ok:!!R,pts:R?.wp.length,km:R?+(R.len*REDE.escala/1000).toFixed(1):0,kmLinha:+(linha*REDE.escala/1000).toFixed(1),ms:Math.round(ms),carroKm:R2?+(R2.len*REDE.escala/1000).toFixed(1):0,msCarro:Math.round(ms2)}})()""")
    res['rota_maceio_pilar'] = rota
    assert rota['ok'] and rota['km'] >= rota['kmLinha'] and rota['km'] < rota['kmLinha'] * 2.2 and rota['ms'] < 1500 and rota['carroKm'] > 0, rota
    # 5) 2D com as ruas reais
    pg.evaluate("(()=>{const a=byName['Centro']||areas[0];teleport(a.anchor.x,a.anchor.y)})()"); pg.wait_for_timeout(1200)
    pg.screenshot(path=OUT + '/1-2d-centro.png')
    # 6) 3D: chão, calçadas e nome da rua
    pg.click('#menuBtn'); pg.wait_for_timeout(300); fechar(pg); pg.click('#menu3D'); pg.wait_for_function('V3.on&&V3.ready', timeout=90000); pg.wait_for_timeout(1500)
    pg.evaluate("v3Quality(3);(()=>{const r=ROADS.filter(r=>r.name&&r.cls<=3&&areaAt(r.pts[0].x,r.pts[0].y)).sort((a,b)=>Math.hypot(a.pts[0].x-pl.x,a.pts[0].y-pl.y)-Math.hypot(b.pts[0].x-pl.x,b.pts[0].y-pl.y))[0],q=roadAt(r,r.L/2);teleport(q.x,q.y);V3.camP=null;V3.camL=null})()"); fechar(pg); pg.wait_for_timeout(2500)
    hud = pg.evaluate("(()=>{const e=document.getElementById('ruaHud');return{vis:!e.hidden,txt:e.textContent}})()")
    res['hud_rua'] = hud; assert hud['vis'] and hud['txt'], hud
    pg.screenshot(path=OUT + '/2-3d-rua.png')
    # 7) anda 4 s no 3D sem erro e com quadros
    pg.evaluate("window._r=0;(()=>{const o=v3Render;window.v3Render=function(a,b){_r++;return o(a,b)}})()")
    pg.keyboard.down('w'); pg.wait_for_timeout(4000); pg.keyboard.up('w')
    res['quadros_3d_4s'] = pg.evaluate('_r'); assert res['quadros_3d_4s'] > 8
    # 8) mapa grande: limites, nomes e créditos
    pg.tap('#radar'); pg.wait_for_timeout(900); pg.screenshot(path=OUT + '/3-mapa-grande.png')
    assert pg.evaluate('wide'); pg.click('#wideBack'); pg.wait_for_timeout(500)
    # 9) corredor: carro de Maceió até Pilar pelo corredor e terra navegável
    corr = pg.evaluate("(()=>{const r=ROADS.filter(r=>r.corr&&!areaAt(r.pts[0].x,r.pts[0].y));let land=0,n=0;for(const q of r.slice(0,60)){const p=q.pts[q.pts.length>>1];n++;if(isLand(p.x,p.y))land++}return{fora:r.length,emTerra:land,amostras:n}})()")
    res['corredor_terra'] = corr; assert corr['emTerra'] >= corr['amostras'] * .9, corr
    # 10) memória/peso
    res['memoria'] = pg.evaluate("(()=>({heapMB:performance.memory?Math.round(performance.memory.usedJSHeapSize/1e6):null,tiles:REDE.tiles.size,grade:REDE.grid.size}))()")
    ctx.close()
    # PC
    ctx = b.new_context(viewport={'width': 1280, 'height': 720})
    pg = ctx.new_page(); pg.add_init_script(INIT); pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    entrar(pg, tres=False); pg.evaluate("(()=>{const a=areas.find(a=>/Pilar/i.test(a.city||'')||a.pilar)||areas[areas.length-1];teleport(a.anchor.x,a.anchor.y)})()"); pg.wait_for_timeout(1200)
    pg.screenshot(path=OUT + '/4-pc-pilar.png')
    # Gestão não baixa a rede
    pg.goto(url + '/gestao/'); pg.wait_for_timeout(1500)
    res['gestao_sem_rede'] = pg.evaluate("typeof REDE==='undefined'||!REDE.ok")
    ctx.close(); b.close()
res['erros'] = erros
print(json.dumps(res, ensure_ascii=False, indent=1))
assert not erros, erros
print('OSM OK')
