"""Etapa 1 do 3D: mapa grande, seta da etapa ativa, escala, trânsito com dano e barra de vida.
Uso: python3 tests/etapa1_3d.py <pasta_dist> <pasta_saida>"""
import sys, os, json, math, time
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
def entrar(pg):
    pg.goto(url + '/'); pg.wait_for_timeout(1200)
    pg.click('#startBtn'); pg.fill('#aemail', 'ana@exemplo.com'); pg.fill('#apass', 'demo123'); pg.click('#authGo'); pg.wait_for_timeout(2500)
    pg.evaluate("(()=>{const p=active();for(const a of areas)if(!p.found.includes(a.name))p.found.push(a.name);p.log.push({type:'church',day:today()});p.hp=100})()")
    pg.wait_for_timeout(800); fechar(pg); pg.click('#menuBtn'); pg.wait_for_timeout(300); fechar(pg); pg.click('#menu3D'); pg.wait_for_function('V3.on&&V3.ready', timeout=90000); pg.wait_for_timeout(1200)
    pg.evaluate("v3Quality(4);(()=>{const a=PILOT.main[0];teleport(a.x,a.y);V3.camP=null;V3.camL=null})()"); fechar(pg); pg.wait_for_timeout(800)
    pg.evaluate("(()=>{window._d=0;window._r=0;const od=draw,orr=v3Render;window.draw=function(t){_d++;return od(t)};window.v3Render=function(a,b){_r++;return orr(a,b)}})()")

with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox', '--ignore-gpu-blocklist'])
    # ---------- celular (emulação de toque) ----------
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = ctx.new_page(); pg.add_init_script(INIT); pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    entrar(pg)
    # 1) mapa grande: abre e fecha 5 vezes (radar/botão), desenha o mapa por cima, 3D parado, câmera e posição preservadas
    ciclos = []
    for i in range(5):
        st0 = pg.evaluate("(()=>{const g=goal;goal=null;return{F:{...V3.F},x:pl.x,y:pl.y,goalAntes:!!g}})()")
        pg.tap('#radar'); pg.wait_for_timeout(700)
        a = pg.evaluate("(()=>{_d=0;_r=0;return new Promise(r=>setTimeout(()=>r({wide,cvs3dOculto:V3.cvs.hidden,desenhosMapa:_d,quadros3d:_r,joystickOculto:getComputedStyle(document.getElementById('joy')).display==='none',fechar:!document.getElementById('wideBack').hidden}),600))})()")
        if i == 0:
            pg.screenshot(path=OUT + '/1-mapa-grande.png')
            # marcar destino: 📍 e toque num ponto de terra longe
            pg.tap('#wideMark'); pg.wait_for_timeout(200)
            alvo = pg.evaluate("(()=>{const d=byName['Poço']||areas.find(a=>a.name!==cur?.name);const s=wzS();return{x:(d.anchor.x-WZ.cx)*s+W/2,y:(d.anchor.y-WZ.cy)*s+H/2,nome:d.name}})()")
            pg.touchscreen.tap(alvo['x'], alvo['y']); pg.wait_for_timeout(500)
            a['destinoMarcado'] = pg.evaluate("active().guidePt?.name||null"); fechar(pg)
            pg.screenshot(path=OUT + '/2-mapa-com-rota.png')
        # o mesmo gesto que fecha o mapa (toque no botão seguido do dedo ainda na tela) não vira ação no mundo
        pg.evaluate("(()=>{document.getElementById('wideBack').click();const ev=(t)=>cv.dispatchEvent(new PointerEvent(t,{pointerId:77,pointerType:'touch',clientX:200,clientY:400,bubbles:true,isPrimary:true}));ev('pointerdown');ev('pointerup')})()"); pg.wait_for_timeout(500)
        st1 = pg.evaluate("({F:{...V3.F},x:pl.x,y:pl.y,wide,dlg:document.querySelectorAll('dialog[open]').length,goal:!!goal,cvs3dVisivel:!V3.cvs.hidden})")
        a['cameraIgual'] = abs(st0['F']['x']-st1['F']['x']) < .02 and abs(st0['F']['y']-st1['F']['y']) < .02
        a['posicaoIgual'] = math.hypot(st0['x']-st1['x'], st0['y']-st1['y']) < 1
        a['fechou'] = not st1['wide'] and st1['cvs3dVisivel']; a['toqueAposFechar'] = {'dialogos': st1['dlg'], 'andando': st1['goal']}
        ciclos.append(a); fechar(pg)
    res['mapa_celular'] = ciclos; print('mapa (celular):', json.dumps(ciclos[0], ensure_ascii=False), '... ciclos ok:', sum(1 for c in ciclos if c['fechou']))
    # 2) seta da etapa: destino marcado; mesmo destino na seta e no alvo do jogo (radar/mapa); girar 180° inverte a seta
    nav = pg.evaluate("""(async()=>{await new Promise(r=>setTimeout(r,900));const el=document.getElementById('navHud');const a0=+el.dataset.ang,t0=el.querySelector('b').textContent,s0=el.querySelector('small').textContent;
      const F=V3.F;V3.F={x:-F.x,y:-F.y};V3.lookT=performance.now();await new Promise(r=>setTimeout(r,700));const a1=+el.dataset.ang,s1=el.querySelector('small').textContent;
      V3.F=F;await new Promise(r=>setTimeout(r,400));return{visivel:!el.hidden,texto:t0,detalhe:s0,anguloAntes:a0,anguloDepois180:a1,detalheDepois180:s1,mesmoDestino:NAV.target?.name===targetOf(active()).name,destino:NAV.target?.name,pontosRota:NAV.wp.length,rotaPelasRuas:NAV.ok}})()""")
    d = abs(((nav['anguloDepois180'] - nav['anguloAntes']) + 540) % 360 - 180); nav['giroDaSeta'] = round(180 - d, 1)
    res['seta'] = nav; print('seta:', json.dumps(nav, ensure_ascii=False)); pg.screenshot(path=OUT + '/3-seta.png')
    # 3) percurso guiado: segue a seta (câmera para onde ela aponta) e atravessa 3 esquinas
    perc = pg.evaluate("""(async()=>{const T=NAV.target,d0=Math.hypot(T.x-pl.x,T.y-pl.y);let esquinas=0,lastN=NAV.next&&(NAV.next.x+','+NAV.next.y),concordam=0,amostras=0;keys.add('w');keys.add('shift');const t0=performance.now();
      const L0=NAV.left,P0=NAV.passed||0;while(performance.now()-t0<150000&&esquinas<3){if(modal())document.querySelectorAll('dialog[open]').forEach(d=>d.close());const N=NAV.next;esquinas=(NAV.passed||0)-P0;if(N){const dx=N.x-pl.x,dy=N.y-pl.y,L=Math.hypot(dx,dy)||1;V3.F={x:dx/L,y:dy/L};V3.lookT=performance.now();
        const ang=+document.getElementById('navHud').dataset.ang;amostras++;if(Math.abs(ang)<25)concordam++}await new Promise(r=>setTimeout(r,250))}
      keys.clear();return{esquinas,rotaInicial:fmtDist(L0),rotaFinal:fmtDist(NAV.left),distInicial:Math.round(L0),distFinal:Math.round(NAV.left),setaParaFrente:Math.round(100*concordam/Math.max(1,amostras))+'%'}})()""")
    res['percurso'] = perc; print('percurso guiado:', perc)
    # 4) carro: freia diante do pedestre; impacto dá um único desconto; contato contínuo não repete
    car = pg.evaluate("""(async()=>{const p=active();p.hp=100;const livre=c=>!c.taken&&(c.fw>0?ROADS[c.r].L-c.d:c.d)>m(30),c=(cars.some(livre)?cars.filter(livre):cars.filter(c=>!c.taken)).sort((a,b)=>{const qa=carPose(a),qb=carPose(b);return Math.hypot(qa.x-pl.x,qa.y-pl.y)-Math.hypot(qb.x-pl.x,qb.y-pl.y)})[0];
      const away=(dx,dy)=>{/* longe do trânsito para medir a recuperação */for(let r=0;r<400;r+=6)for(let k=0;k<12;k++){const x=pl.x+dx+Math.cos(k/12*6.283)*r,y=pl.y+dy+Math.sin(k/12*6.283)*r;if(!walkable(x,y))continue;const b=typeof roadNear==='function'?roadNear(x,y,40):null;if(!b||b.d>24){teleport(x,y);return}}teleport(pl.x+dx,pl.y+dy)};/* só o carro do teste circula: os outros ficam parados fora da cena durante a medição */const outros=cars.filter(o=>o!==c&&!o.taken);outros.forEach(o=>o.taken=true);const place=(f,lat)=>{const q=carPose(c);teleport(q.x+q.hx*f-q.hy*lat,q.y+q.hy*f+q.hx*lat);CARHIT.prev={x:pl.x,y:pl.y}};
      c.v=c.spd;place(m(16),0);const nA=CARHIT.n;let vmin=c.spd;for(let k=0;k<15;k++){await new Promise(r=>setTimeout(r,100));vmin=Math.min(vmin,c.v)}const freou={velInicial:+c.spd.toFixed(1),velDiantePedestre:+vmin.toFixed(1),atropelou:CARHIT.n-nA};await new Promise(r=>setTimeout(r,2300));
      /* impacto: pedestre bem na frente e carro em velocidade */const n0=CARHIT.n,hp0=hpOf(p);c.v=c.spd;place(m(2.4),0);await new Promise(r=>setTimeout(r,500));const hp1=hpOf(p),n1=CARHIT.n;
      /* segue encostado por 1,5 s: nenhum dano novo */for(let k=0;k<10;k++){place(0,m(.3));await new Promise(r=>setTimeout(r,150))}const n2=CARHIT.n,hp2=hpOf(p);
      /* vida baixa e outro impacto depois de separar */away(40,0);await new Promise(r=>setTimeout(r,2300));p.hp=22;c.v=c.spd;place(m(2.4),0);await new Promise(r=>setTimeout(r,500));const n3=CARHIT.n,hp3=hpOf(p),low=document.getElementById('hpHud').className;
      away(50,10);const hpA=hpOf(p);await new Promise(r=>setTimeout(r,3500));const hpB=hpOf(p);
      outros.forEach(o=>o.taken=false);return{freou,impacto:{eventos:n1-n0,vidaAntes:hp0,vidaDepois:hp1,dano:hp0-hp1},contatoContinuo:{eventosExtras:n2-n1,vida:hp2},vidaBaixa:{eventos:n3-n2,vida:hp3,barra:low,texto:document.getElementById('hpHud').textContent},recuperacao:{de:hpA,para:hpB},log:CARHIT.log.slice(-3)}})()""")
    res['transito'] = car; print('trânsito:', json.dumps(car, ensure_ascii=False)); pg.screenshot(path=OUT + '/4-vida-baixa.png')
    res['escala'] = pg.evaluate("({mPorUnidadeCorpo:+ESCALA.mPorUnidadeCorpo.toFixed(3),mPorUnidadeGeo:+ESCALA.mPorUnidadeGeo.toFixed(3),fator:+ESCALA.fator.toFixed(2),cem_metros_de_calcada:fmtDist(100*V3U)})"); print('escala:', res['escala'])
    ctx.close()
    # ---------- computador: M alterna, Esc fecha primeiro o mapa, cursor solto ----------
    pg = b.new_page(viewport={'width': 720, 'height': 450}); pg.add_init_script(INIT); pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    entrar(pg); pg.mouse.click(360, 225); pg.wait_for_timeout(300)
    pc = {'cursorPresoAntes': pg.evaluate("!!document.pointerLockElement")}
    pg.keyboard.press('m'); pg.wait_for_timeout(500); pc['mAbre'] = pg.evaluate("({wide,cursorSolto:!document.pointerLockElement,pausa:document.getElementById('v3Pause').open})")
    pg.keyboard.down('w'); pg.wait_for_timeout(700); pg.keyboard.up('w'); x0 = pg.evaluate("pl.x+','+pl.y")
    pg.keyboard.press('Escape'); pg.wait_for_timeout(400); pc['escFechaMapa'] = pg.evaluate("({wide,pausa:document.getElementById('v3Pause').open})")
    pg.keyboard.press('m'); pg.wait_for_timeout(300); pg.keyboard.press('m'); pg.wait_for_timeout(300); pc['mFecha'] = pg.evaluate("!wide")
    res['computador'] = pc; print('computador:', pc)
    b.close()
c0 = res['mapa_celular']
assert all(c['wide'] and c['cvs3dOculto'] and c['desenhosMapa'] > 0 and c['quadros3d'] == 0 and c['joystickOculto'] and c['fechou'] and c['cameraIgual'] and c['posicaoIgual'] and not c['toqueAposFechar']['dialogos'] and not c['toqueAposFechar']['andando'] for c in c0), c0
assert c0[0]['destinoMarcado'] and 'Destino marcado' in c0[0]['destinoMarcado'], c0[0]
n = res['seta']; assert n['visivel'] and n['mesmoDestino'] and n['giroDaSeta'] < 25 and ('Volte' in n['detalheDepois180'] or 'Volte' in n['detalhe']), n
assert res['percurso']['esquinas'] >= 1 and res['percurso']['distFinal'] < res['percurso']['distInicial'], res['percurso']
t = res['transito']; assert t['freou']['velDiantePedestre'] < t['freou']['velInicial'] * .5, t['freou']
assert t['impacto']['eventos'] == 1 and 3 <= t['impacto']['dano'] <= 10 and t['contatoContinuo']['eventosExtras'] == 0, t
assert t['vidaBaixa']['eventos'] == 1 and 'low' in t['vidaBaixa']['barra'] and t['recuperacao']['para'] > t['recuperacao']['de'], t
assert abs(res['escala']['fator'] - 5.03) < .05 and abs(res['escala']['mPorUnidadeGeo'] - 3.262) < .01, res['escala']
pc = res['computador']; assert pc['mAbre']['wide'] and pc['mAbre']['cursorSolto'] and not pc['mAbre']['pausa'] and not pc['escFechaMapa']['wide'] and not pc['escFechaMapa']['pausa'] and pc['mFecha'], pc
print('erros', erros); assert not erros
json.dump(res, open(OUT + '/etapa1.json', 'w'), ensure_ascii=False, indent=1)
print('ETAPA1 OK')
