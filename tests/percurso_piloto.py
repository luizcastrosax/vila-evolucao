"""Percurso da área-piloto (Centro): da entrada vinda de Jaraguá até a interação da Catedral (missão 1 do mapa).
Anda de verdade (o mesmo "ir até" do toque no mapa), fotografa cada trecho e confere:
passagem livre (sem água no caminho), protagonista visível (nada da interface por cima dele),
placa da Catedral à vista na entrada, botão "Entrar: Catedral do Centro" no adro, marco da missão no cruzamento,
acesso aos NPCs e a recompensa da rota secundária (rendeira).
Uso: python3 tests/percurso_piloto.py <pasta_dist> <pasta_saida>"""
import sys, os, json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

DIST, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(H, directory=DIST)); Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d' % srv.server_port
INIT = """window.__now='2026-12-09T10:00:00-03:00';window.WELCOME_TEST=0;
(()=>{let s=12345;Math.random=()=>{s=(s*1103515245+12345)%2147483648;return s/2147483648}})();"""
exe = next((p for p in ['/tmp/browser', '/usr/bin/google-chrome'] if Path(p).exists()), None)
VISIVEL = """(()=>{const r=cv.getBoundingClientRect(),x=(pl.x-cam.x)*cam.s+r.width/2,y=(pl.y-cam.y)*cam.s+r.height/2;
const pts=[[x,y-4],[x,y-12*cam.s/2.6*2],[x-6,y-8]];return pts.every(([a,b])=>a>8&&a<r.width-8&&b>8&&b<r.height-8&&document.elementFromPoint(a,b)===cv)})()"""
def limpar(pg):
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.querySelectorAll('#toasts .toast').forEach(e=>e.remove());const nt=document.getElementById('notice');if(nt)nt.style.visibility='hidden'")
def ir(pg, x, y, foto=None, meio=None):
    pg.evaluate(f"goal={{x:{x},y:{y}}}")
    for k in range(80):
        pg.wait_for_timeout(150)
        if meio and k == 3:
            limpar(pg); pg.screenshot(path=f'{OUT}/{meio}.png')
        if pg.evaluate(f"Math.hypot(pl.x-{x},pl.y-{y})") < 2.5: break
    else:
        raise AssertionError(f'não chegou em {x},{y}: ' + json.dumps(pg.evaluate("({pl:[Math.round(pl.x),Math.round(pl.y)],goal,dlg:[...document.querySelectorAll('dialog[open]')].map(d=>d.id),t:$('placeKind').textContent+' | '+$('placeTitle').textContent+' | '+$('placeText').textContent,menu:document.body.className,ride:!!ride})")))
    pg.wait_for_timeout(900)  # a câmera assenta no enquadramento
    limpar(pg)
    assert pg.evaluate(VISIVEL), f'protagonista encoberto em {x},{y}'
    if foto: pg.screenshot(path=f'{OUT}/{foto}.png')
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox', '--disable-gpu'])
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=3, has_touch=True)
    pg.add_init_script(INIT)
    erros = []; pg.on('pageerror', lambda e: erros.append(str(e.stack)[:400]))
    pg.goto(url + '/'); pg.wait_for_timeout(800); pg.evaluate('net.signOut()'); pg.goto(url + '/'); pg.wait_for_timeout(1200)
    pg.evaluate("async()=>{await net.signIn('ana@exemplo.com','demo123');location.reload()}"); pg.wait_for_timeout(3500)
    Q = pg.evaluate("PILOT&&{main:PILOT.main,deo:PILOT.deodoro,r:PILOT.rendeira,hub:PILOT.hub,cat:[PILOT.cat.x,PILOT.cat.y]}")
    assert Q, 'área-piloto não montada'
    # passagens: todo o calçadão e a rota do Teatro em terra firme, e as peças em terra
    livre = pg.evaluate("""(()=>{const bad=[];for(const L of [PILOT.main,PILOT.deodoro])for(let i=1;i<L.length;i++){const a=L[i-1],b=L[i],n=Math.ceil(dist(a,b)/2);for(let k=0;k<=n;k++){const x=a.x+(b.x-a.x)*k/n,y=a.y+(b.y-a.y)*k/n;if(!walkable(x,y))bad.push([Math.round(x),Math.round(y)])}}
      for(const q of PILOT.props)if(!isLand(q.x,q.y))bad.push(['peça',Math.round(q.x),Math.round(q.y)]);return bad})()""")
    assert not livre, livre
    limpar(pg)
    e = Q['main'][0]
    pg.evaluate(f"teleport({e['x']},{e['y']});cam.init=false"); pg.wait_for_timeout(1800); limpar(pg)
    # entrada: a Catedral (com a placa) aparece no quadro
    na_tela = pg.evaluate("""(()=>{const r=cv.getBoundingClientRect(),c=PILOT.cat,f=(x,y)=>[(x-cam.x)*cam.s+r.width/2,(y-cam.y)*cam.s+r.height/2];const [px,py]=f(c.x,c.y-28),[tx,ty]=f(c.x+12,c.y-80);return {placa:px>0&&px<r.width&&py>60&&py<r.height,torre:tx>0&&tx<r.width&&ty>0}})()""")
    pg.screenshot(path=f'{OUT}/1-entrada.png')
    assert na_tela['placa'] and na_tela['torre'], (na_tela, pg.evaluate('[cam.x,cam.y,cam.s,pl.x,pl.y]'))
    assert pg.evaluate(VISIVEL)
    pg.screenshot(path=f'{OUT}/1-entrada.png')
    M = Q['main']
    ir(pg, M[1]['x'], M[1]['y'], '2-bifurcacao')
    ir(pg, M[2]['x'], M[2]['y'])
    ir(pg, M[3]['x'], M[3]['y'], '3-lateral', meio='3-lateral-andando')
    ir(pg, M[4]['x'], M[4]['y'], '4-esquina')
    # na esquina do adro fica o marco da missão 1 do Centro
    assert pg.evaluate("near?.kind==='mark'||(near?.alts||[]).some(o=>o.kind==='mark')"), pg.inner_text('#act')
    ir(pg, M[5]['x'], M[5]['y'], '5-adro')
    act = pg.inner_text('#act'); assert 'Catedral do Centro' in act, act
    assert pg.evaluate("(()=>{const m=marks.find(m=>m.name==='Centro');return areaAt(m.x,m.y)?.name==='Centro'&&areaAt(PILOT.cat.x,PILOT.cat.y)?.name==='Centro'&&areaAt(PILOT.teo.x,PILOT.teo.y)?.name==='Centro'})()")
    # rotas secundárias: bairros vizinhos já conhecidos, para o desafio do bairro não abrir no meio do teste
    pg.evaluate("(()=>{const p=active();for(const n of ['Farol','Levada','Poço','Prado','Bom Parto','Jaraguá'])if(!p.found.includes(n))p.found.push(n)})()")
    # acesso aos NPCs: todos os que estão por perto ficam em terra firme e dá para chegar e conversar com um
    npcs = pg.evaluate("npcs.filter(n=>dist(n,PILOT.hub)<260).map(n=>({x:n.x,y:n.y,w:walkable(n.x,n.y)}))")
    assert all(n['w'] for n in npcs), npcs
    if npcs:
        pg.evaluate("(()=>{const n=npcs.filter(n=>dist(n,PILOT.hub)<260).sort((a,b)=>dist(a,pl)-dist(b,pl))[0];n.still=1;goal={x:n.x+5,y:n.y+3}})()")
        pg.wait_for_timeout(5000)
        assert pg.evaluate("near?.kind==='npc'||(near?.alts||[]).some(o=>o.kind==='npc')"), (pg.inner_text('#act'), erros, pg.evaluate("({dlg:[...document.querySelectorAll('dialog[open]')].map(d=>d.id),cls:document.body.className,pl:[pl.x,pl.y],goal,n:npcs.map(n=>[n.name,Math.round(n.x),Math.round(n.y),Math.round(dist(n,pl))])})"))
    # rota secundária: a rendeira do filé recompensa quem desvia
    r = Q['r']; ir(pg, r['x'] + 6, r['y'] + 4)
    pg.wait_for_timeout(300)
    assert pg.evaluate("active().log.some(e=>e.type==='curio'&&e.id==='file')")
    pg.screenshot(path=f'{OUT}/6-rendeira.png')
    # Praça Deodoro (rota secundária do Teatro)
    d = Q['deo']; ir(pg, d[3]['x'], d[3]['y'], '7-praca-deodoro')
    # Seu Zé, o comerciante, atende na porta da mercearia, no caminho do Teatro
    ir(pg, 4180, 11105, '8-mercearia')
    assert pg.evaluate("near?.kind==='resident'&&near.r.id==='ze'||(near?.alts||[]).some(o=>o.kind==='resident'&&o.r.id==='ze')"), pg.inner_text('#act')
    assert not erros, erros
    print('PERCURSO OK', len(npcs), 'NPCs por perto')
    b.close()
