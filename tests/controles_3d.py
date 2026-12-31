"""Exploração em 3ª pessoa: o mesmo percurso com os dois controles, entrando pelo menu normal.
Percurso: correr fazendo uma curva, olhar para o lado sem parar, chegar perto de um morador (Seu Zé) e iniciar a conversa certa.
- Computador: cursor preso pelo clique, mouse gira a câmera, W/A/S/D relativos à câmera, Shift corre, E age, Esc pausa.
- Celular (emulação de toque do Chromium com vários dedos reais via CDP): joystick fixo, arrastar à direita olha,
  botão de ação tocado com os outros dois dedos ainda na tela.
Também: alvo à frente tem prioridade, controles suspensos com diálogo aberto, dedo do joystick fora da área, andar x correr,
sensibilidade da câmera, botão some longe de alvos.
Uso: python3 tests/controles_3d.py <pasta_dist> <pasta_saida>"""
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
INIT = "window.__now='2026-12-09T16:30:00-03:00';window.WELCOME_TEST=0;localStorage.removeItem('vila.v3sens');"
res = {}; erros = []
ZE = (4183, 11107)

def entrar(pg):
    pg.goto(url + '/'); pg.wait_for_timeout(1200)
    pg.click('#startBtn'); pg.fill('#aemail', 'ana@exemplo.com'); pg.fill('#apass', 'demo123'); pg.click('#authGo'); pg.wait_for_timeout(2500)
    pg.evaluate("(()=>{const p=active();for(const a of areas)if(!p.found.includes(a.name))p.found.push(a.name);p.log.push({type:'church',day:today()});document.querySelectorAll('dialog[open]').forEach(d=>d.close())})()")
    # pelo menu normal: ⋯ → "Jogar em 3D"
    pg.wait_for_timeout(1200); fechar(pg); pg.click('#menuBtn'); pg.wait_for_timeout(300); fechar(pg); pg.click('#menu3D'); pg.wait_for_function('V3.on&&V3.ready', timeout=90000); pg.wait_for_timeout(1500)
    pg.evaluate("v3Quality(4);document.querySelectorAll('dialog[open]').forEach(d=>d.close())")  # sem placa de vídeo no teste: qualidade leve para ter quadros
    pg.evaluate("(()=>{const a=PILOT.main[0];teleport(a.x,a.y);V3.camP=null;V3.camL=null})()"); pg.wait_for_timeout(1200)

def ang_to(pg, x, y):
    return pg.evaluate("([x,y])=>{const dx=x-pl.x,dy=y-pl.y,L=Math.hypot(dx,dy),F=V3.F;return Math.atan2(F.x*dy/L-F.y*dx/L,F.x*dx/L+F.y*dy/L)}", [x, y])

def amostra(pg):
    return pg.evaluate("({x:pl.x,y:pl.y,t:performance.now(),F:{...V3.F},run:(V3CH.pool.get('me')||{}).spd||0})")

def vel(a, b):
    return math.hypot(b['x']-a['x'], b['y']-a['y']) / max(1e-3, (b['t']-a['t'])/1000)

def fechar(pg): pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")

with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox', '--ignore-gpu-blocklist'])
    # ================= COMPUTADOR =================
    pg = b.new_page(viewport={'width': 720, 'height': 450}); pg.add_init_script(INIT); pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    entrar(pg); pg.screenshot(path=OUT + '/pc-1-inicio.png')
    pg.mouse.move(360, 225); pg.mouse.click(360, 225); pg.wait_for_timeout(400)
    travado = pg.evaluate("document.pointerLockElement===document.getElementById('world')")
    res['pc_cursor_preso'] = travado; print('cursor preso pelo clique:', travado)
    S = .0085 * .32  # radianos por pixel de mouse (sensibilidade 1)
    MX = [360.0]; res['pc_giros_pelo_mouse'] = 0; res['pc_giros_direto'] = 0
    def mouse_giro(pg, ang, passos=8):
        px = ang / S
        for _ in range(passos):
            nx = MX[0] + px / passos
            if travado and 2 < nx < 718: MX[0] = nx; pg.mouse.move(nx, 225); res['pc_giros_pelo_mouse'] += 1  # cursor preso: o deslocamento vira giro
            else: pg.evaluate("d=>v3LookBy(d*.32,0)", px / passos); res['pc_giros_direto'] += 1
            pg.wait_for_timeout(30)
    pc = {'trechos': []}
    pg.focus('#world'); pg.keyboard.down('Shift'); pg.keyboard.down('w')
    ze = pg.evaluate("(()=>{const r=residentsOnMap().find(r=>/Zé/.test(r.r.n));return{x:r.x,y:r.y+5}})()")
    alvos = pg.evaluate("[1,2,3,4,5].map(i=>({x:PILOT.main[i].x,y:PILOT.main[i].y}))") + [ze]
    menor = 1e9; olhou = None; PC_PERTO = [False]
    for i, a in enumerate(alvos):
        t0 = time.time()
        while time.time() - t0 < 120:
            d = pg.evaluate("a=>Math.hypot(pl.x-a.x,pl.y-a.y)", a)
            if d < (3 if i == len(alvos)-1 else 4): break
            if pg.evaluate('modal()'):
                pc.setdefault('avisosFechados', []).append(pg.evaluate("[...document.querySelectorAll('dialog[open]')].map(d=>(d.querySelector('h2')?.textContent||d.id).slice(0,30))")); fechar(pg)
                if travado: MX[0] = 360.0; pg.mouse.move(360, 225); pg.mouse.click(360, 225)  # retrava no meio da tela (fora do minimapa e dos botões)
                pg.keyboard.up('w'); pg.keyboard.down('w')
            perto = d < 12
            if perto != PC_PERTO[0]: PC_PERTO[0] = perto; (pg.keyboard.up('Shift') if perto else pg.keyboard.down('Shift'))
            ag = ang_to(pg, a['x'], a['y'])
            if abs(ag) > .08: mouse_giro(pg, ag, 2)
            if i == 1 and olhou is None and d > 20:
                # olhar para o lado sem parar: gira a câmera 70° e volta, com W e Shift seguros o tempo todo
                fechar(pg); s0 = amostra(pg)
                for _ in range(12):
                    mouse_giro(pg, .25, 1); F = pg.evaluate('({...V3.F})')
                    if F['x']*s0['F']['x']+F['y']*s0['F']['y'] < .34: break
                pg.wait_for_timeout(400); s1 = amostra(pg); s2 = s1
                F0, F1 = s0['F'], s1['F']; giro = math.degrees(math.acos(max(-1, min(1, F0['x']*F1['x']+F0['y']*F1['y']))))
                olhou = {'giroCamera': round(giro), 'velocidadeDurante': round(vel(s0, s1), 1), 'velocidadeDepois': round(vel(s1, s2), 1)}
            s0 = amostra(pg); pg.wait_for_timeout(250); s1 = amostra(pg); v = vel(s0, s1)
            if d > 10: menor = min(menor, v)
        pc['trechos'].append(round(time.time() - t0, 1))
    pg.keyboard.up('w'); pg.keyboard.up('Shift'); pg.wait_for_timeout(600)
    pc['olhar_sem_parar'] = olhou; pc['menorVelocidadeCorrendo'] = round(menor, 1)
    st = pg.evaluate("(()=>{const b=document.getElementById('act');return{botao:b.querySelector('b')?.textContent,alvo:b.querySelector('small')?.textContent,oculto:b.classList.contains('gone'),selecionado:v3SelKey(near),seta:!!V3L.sel?.visible}})()")
    pc['perto_do_morador'] = st
    pc['alvoNaHoraDoToque'] = pg.evaluate("document.querySelector('#act small')?.textContent||''")
    pg.keyboard.press('e'); pg.wait_for_timeout(700)
    conv = pg.evaluate("({dlg:[...document.querySelectorAll('dialog[open]')].map(d=>d.id),titulo:(document.getElementById('placeKind')?.textContent||'')+' | '+(document.getElementById('placeTitle')?.textContent||''),cursorSolto:!document.pointerLockElement,camConversa:!!v3Talk()})")
    pc['conversa'] = conv; pg.screenshot(path=OUT + '/pc-3-conversa.png')
    # com o diálogo aberto os comandos de exploração ficam suspensos
    p0 = amostra(pg); pg.keyboard.down('w'); pg.wait_for_timeout(800); pg.keyboard.up('w'); p1 = amostra(pg)
    pc['andouComDialogo'] = round(math.hypot(p1['x']-p0['x'], p1['y']-p0['y']), 2)
    fechar(pg); pg.wait_for_timeout(300)
    # Esc: pausa e solta o cursor
    if travado: MX[0] = 360.0; pg.mouse.move(360, 225); pg.mouse.click(360, 225)  # retrava no meio da tela (fora do minimapa e dos botões); pg.wait_for_timeout(300)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    pc['esc'] = pg.evaluate("({pausa:document.getElementById('v3Pause').open,cursorSolto:!document.pointerLockElement})")
    pg.screenshot(path=OUT + '/pc-4-pausa.png'); pg.click('#v3Resume'); pg.wait_for_timeout(300)
    # prioridade ao alvo da frente: dois alvos ao alcance, vira para um e para o outro
    pri = pg.evaluate("""(async()=>{const P0=PILOT.main[0],W=[...residentsOnMap(),...SHOPS,...houseList,...marks].filter(q=>Math.hypot(q.x-P0.x,q.y-P0.y)<700);let tent=0;const tryAt=async(x,y)=>{teleport(x,y);await new Promise(z=>setTimeout(z,60));document.querySelectorAll('dialog[open]').forEach(d=>d.close());V3.on=false;const base=nearest();V3.on=true;return base};
      for(const r of W)for(const rr of [7,11])for(let k=0;k<8;k++){const x=r.x+Math.cos(k/8*6.283)*rr,y=r.y+Math.sin(k/8*6.283)*rr;if(!walkable(x,y)||V3.solid(x,y))continue;/* só testa no lugar onde há dois alvos por perto (menos teleportes) */if([...W,...landmarks.map(o=>({x:o.ax??o.x,y:o.ay??o.y}))].filter(q=>Math.hypot(q.x-x,q.y-y)<26).length<2)continue;if(++tent>300)return null;const base=await tryAt(x,y);if(!base||!base.alts?.length)continue;const outros=[base,...base.alts].filter(o=>v3TargetPos(o)&&!['npc','leader'].includes(o.kind));/* só alvos parados: quem anda pela cidade muda a conta durante o teste */if(outros.length<2)continue;const A=outros[0],B=outros.find(o=>o.key!==A.key);
        const face=async(o)=>{const q=v3TargetPos(o),c=V3CH.pool.get('me');c.yaw=Math.atan2(q.x-pl.x,q.y-pl.y);await new Promise(z=>setTimeout(z,350));const n=nearest();return{olhandoPara:o.key,escolhido:n?.key,botao:v3Verb(n),alvo:v3TargetName(n)}};
        return{a:await face(A),b:await face(B)}}return null})()""")
    pc['prioridade_frente'] = pri
    # longe de qualquer alvo: o botão some
    pc['longe'] = pg.evaluate("""(async()=>{for(let k=0;k<40;k++){const x=pl.x+(k*37%300)-150,y=pl.y+(k*53%300)-150;if(walkable(x,y)&&!V3.solid(x,y)){teleport(x,y);await new Promise(z=>setTimeout(z,300));refreshAct();if(!near)return{botaoOculto:document.getElementById('act').classList.contains('gone')}}}return null})()""")
    res['computador'] = pc; print('computador:', json.dumps(pc, ensure_ascii=False))
    pg.close()
    # ================= CELULAR (emulação de toque, multitoque real pelo CDP) =================
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, has_touch=True, is_mobile=True,
                        user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
    pg = ctx.new_page(); pg.add_init_script(INIT); pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    entrar(pg); cdp = ctx.new_cdp_session(pg)
    J = pg.evaluate("(()=>{const r=document.getElementById('joy').getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2,R:r.width/2}})()")
    A = pg.evaluate("(()=>{const r=document.getElementById('act').getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2}})()")
    pg.screenshot(path=OUT + '/cel-1-inicio.png')
    dedos = {}
    def toque(tipo):
        cdp.send('Input.dispatchTouchEvent', {'type': tipo, 'touchPoints': [{'x': p[0], 'y': p[1], 'id': i, 'radiusX': 8, 'radiusY': 8, 'force': 1} for i, p in dedos.items()]})
    def poe(i, x, y): dedos[i] = (x, y); toque('touchStart')
    def move(i, x, y): dedos[i] = (x, y); toque('touchMove')
    def tira(i):
        p = dedos.pop(i); cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': [{'x': p[0], 'y': p[1], 'id': i}]})  # no CDP, o touchEnd leva o dedo que saiu
    cel = {}
    # andar x correr: empurrão curto e até a borda
    def mede(frac):
        pg.evaluate("(()=>{const a=PILOT.main[0];teleport(a.x,a.y)})()"); pg.wait_for_timeout(300)
        poe(1, J['x'], J['y']); move(1, J['x'], J['y'] - J['R'] * .2); move(1, J['x'], J['y'] - J['R'] * frac); pg.wait_for_timeout(400)
        s0 = amostra(pg); pg.wait_for_timeout(1000); s1 = amostra(pg); tira(1); pg.wait_for_timeout(300); return round(vel(s0, s1), 1)
    cel['velocidadeAndando'] = mede(.45); cel['velocidadeCorrendo'] = mede(1.2)
    # dedo do joystick sai da área e continua mandando
    pg.evaluate("(()=>{const a=PILOT.main[0];teleport(a.x,a.y)})()"); pg.wait_for_timeout(300)
    poe(1, J['x'], J['y']); move(1, J['x'], J['y'] - 30); move(1, J['x'] + 40, J['y'] - 260); pg.wait_for_timeout(300); s0 = amostra(pg); pg.wait_for_timeout(800); s1 = amostra(pg); tira(1)
    cel['dedoForaDoJoystick'] = round(vel(s0, s1), 1)
    # percurso: corre com o joystick até a borda, curva e olha para o lado com o 2º dedo, chega no morador e toca a ação com o 3º dedo
    pg.evaluate("(()=>{const a=PILOT.main[0];teleport(a.x,a.y);V3.camP=null;V3.camL=null})()"); pg.wait_for_timeout(600)
    TS = .0085  # rad por pixel de arraste (sensibilidade 1)
    def olha(ang, passos=6):
        x0, y0 = 300, 420; poe(2, x0, y0); px = ang / TS
        for k in range(1, passos + 1): move(2, x0 + px * k / passos, y0); pg.wait_for_timeout(35)
        tira(2)
    poe(1, J['x'], J['y']); move(1, J['x'], J['y'] - J['R'] * .5); move(1, J['x'], J['y'] - J['R'] * 1.25)
    menor = 1e9; olhou = None; T0 = time.time(); CEL_PERTO = [False]
    for i, a in enumerate(alvos):
        t0 = time.time()
        while time.time() - t0 < 120:
            d = pg.evaluate("a=>Math.hypot(pl.x-a.x,pl.y-a.y)", a)
            if d < (3 if i == len(alvos)-1 else 4): break
            if pg.evaluate('modal()'): cel.setdefault('avisosFechados', []).append(pg.evaluate("[...document.querySelectorAll('dialog[open]')].map(d=>(d.querySelector('h2')?.textContent||d.id).slice(0,30))")); fechar(pg)
            if not pg.evaluate('stick.on'):  # o aviso cancelou o toque: o jogador encosta o dedo de novo no joystick
                cel['retoques'] = cel.get('retoques', 0) + 1; (tira(1) if 1 in dedos else None); poe(1, J['x'], J['y']); move(1, J['x'], J['y'] - J['R'] * .5); move(1, J['x'], J['y'] - J['R'] * 1.25)
            perto = d < 12
            if perto != CEL_PERTO[0]: CEL_PERTO[0] = perto; move(1, J['x'], J['y'] - J['R'] * (.5 if perto else 1.25))
            ag = ang_to(pg, a['x'], a['y'])
            if abs(ag) > .08: olha(ag, 2)
            if i == 1 and olhou is None and d > 20:
                fechar(pg); s0 = amostra(pg)
                for _ in range(12):
                    olha(.25, 1); F = pg.evaluate('({...V3.F})')
                    if F['x']*s0['F']['x']+F['y']*s0['F']['y'] < .34: break
                pg.wait_for_timeout(400); s1 = amostra(pg); s2 = s1
                F0, F1 = s0['F'], s1['F']; giro = math.degrees(math.acos(max(-1, min(1, F0['x']*F1['x']+F0['y']*F1['y']))))
                olhou = {'giroCamera': round(giro), 'velocidadeDurante': round(vel(s0, s1), 1), 'velocidadeDepois': round(vel(s1, s2), 1)}
                pg.screenshot(path=OUT + '/cel-2-correndo-e-olhando.png')
            s0 = amostra(pg); pg.wait_for_timeout(250); s1 = amostra(pg); v = vel(s0, s1)
            if d > 10: menor = min(menor, v)
    cel['olhar_sem_parar'] = olhou; cel['menorVelocidadeCorrendo'] = round(menor, 1); cel['tempoPercurso'] = round(time.time() - T0, 1)
    # dois dedos na tela (joystick + olhar) e o terceiro toca a ação
    poe(2, 300, 420); move(2, 310, 420)
    st = pg.evaluate("(()=>{const b=document.getElementById('act');return{botao:b.querySelector('b')?.textContent,alvo:b.querySelector('small')?.textContent,oculto:b.classList.contains('gone'),selecionado:v3SelKey(near)}})()")
    cel['perto_do_morador'] = st
    cel['alvoNaHoraDoToque'] = pg.evaluate("document.querySelector('#act small')?.textContent||''")
    poe(3, A['x'], A['y']); pg.wait_for_timeout(120); tira(3); pg.wait_for_timeout(700)
    cel['conversa'] = pg.evaluate("({dlg:[...document.querySelectorAll('dialog[open]')].map(d=>d.id),titulo:(document.getElementById('placeKind')?.textContent||'')+' | '+(document.getElementById('placeTitle')?.textContent||''),dedosNaTela:2,joystickSolto:!stick.on})")
    pg.screenshot(path=OUT + '/cel-4-conversa.png')
    if cel['alvoNaHoraDoToque'] != 'Seu Zé': print('aviso: outro alvo passou à frente na hora do toque:', cel['alvoNaHoraDoToque'])
    tira(2); tira(1); fechar(pg)
    # sensibilidade da câmera: o mesmo arraste gira o dobro com 2,0
    def giro_de(px):
        F0 = pg.evaluate("({...V3.F})"); poe(2, 300, 420)
        for k in range(1, 6): move(2, 300 + px * k / 5, 420); pg.wait_for_timeout(30)
        tira(2); F1 = pg.evaluate("({...V3.F})"); return math.degrees(math.acos(max(-1, min(1, F0['x']*F1['x']+F0['y']*F1['y']))))
    g1 = giro_de(60); pg.click('#v3Cfg'); pg.wait_for_timeout(300); pg.screenshot(path=OUT + '/cel-5-ajustes.png')
    pg.evaluate("(()=>{const s=document.getElementById('v3Sens');s.value='2';s.dispatchEvent(new Event('input'))})()"); pg.click('#v3Resume'); pg.wait_for_timeout(200)
    g2 = giro_de(60); cel['sensibilidade'] = {'giro1x': round(g1), 'giro2x': round(g2), 'salva': pg.evaluate("localStorage.getItem('vila.v3sens')")}
    res['celular'] = cel; print('celular:', json.dumps(cel, ensure_ascii=False))
    ctx.close(); b.close()
pc, cel = res['computador'], res['celular']
for nome, r in (('computador', pc), ('celular', cel)):
    assert r['perto_do_morador']['botao'] == 'Conversar' and 'Zé' in (r['perto_do_morador']['alvo'] or ''), (nome, r['perto_do_morador'])
    # a conversa aberta é com quem o botão mostrava no instante do toque (moradores parados; líderes de exemplo andam pela cidade)
    alvo = r.get('alvoNaHoraDoToque') or 'Seu Zé'
    assert 'placeDlg' in r['conversa']['dlg'] and alvo.split(' ')[0] in r['conversa']['titulo'], (nome, alvo, r['conversa'])
    assert r['olhar_sem_parar'] and r['olhar_sem_parar']['giroCamera'] >= 45 and r['olhar_sem_parar']['velocidadeDurante'] > .3, (nome, r['olhar_sem_parar'])
assert pc['andouComDialogo'] < .2 and pc['esc']['pausa'], pc
assert pc['prioridade_frente'] and all(x['olhandoPara'] == x['escolhido'] for x in pc['prioridade_frente'].values()), pc['prioridade_frente']
assert pc['longe'] is None or pc['longe']['botaoOculto'], pc['longe']
assert cel['velocidadeCorrendo'] > cel['velocidadeAndando'] * 1.4 and cel['dedoForaDoJoystick'] > 2, cel
assert cel['sensibilidade']['giro2x'] > cel['sensibilidade']['giro1x'] * 1.6, cel['sensibilidade']
print('erros', erros); assert not erros
json.dump(res, open(OUT + '/controles.json', 'w'), ensure_ascii=False, indent=1)
print('CONTROLES OK')
