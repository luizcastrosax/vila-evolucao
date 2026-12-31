"""Vídeo de gameplay real no mundo 3D (Centro): parado → arranca correndo → desacelera → vira a esquina pela lateral da
Catedral → vai até o Seu Zé → conversa. Usa a entrada normal do jogo (toque para ir e tecla de ação).
Também mede: câmera aproximando quando um prédio fica atrás do jogador, olhar em volta por toque no lado direito
junto com o joystick, passada sincronizada com o deslocamento e altura da câmera na conversa.
Uso: python3 tests/video_3d.py <pasta_dist> <pasta_saida>"""
import sys, os, json, glob, subprocess, math, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
DIST, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(H, directory=DIST)); Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d' % srv.server_port
INIT = "window.RES_FIXED=1;window.__now='2026-12-09T16:30:00-03:00';window.WELCOME_TEST=0;(()=>{let s=12345;Math.random=()=>{s=(s*1103515245+12345)%2147483648;return s/2147483648}})();"
def limpar(pg): pg.evaluate("document.querySelectorAll('#toasts .toast').forEach(e=>e.remove());const n=document.getElementById('notice');if(n)n.style.visibility='hidden'")
res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox', '--ignore-gpu-blocklist'])
    # 1) testes de câmera e controle (sem gravar)
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=1, has_touch=True); pg.add_init_script(INIT)
    erros = []; pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    def entrar(pg):
        pg.goto(url + '/'); pg.wait_for_timeout(800); pg.evaluate('net.signOut()'); pg.goto(url + '/'); pg.wait_for_timeout(1200)
        pg.evaluate("async()=>{await net.signIn('ana@exemplo.com','demo123');location.reload()}"); pg.wait_for_timeout(3500)
        pg.evaluate("(()=>{const p=active();for(const a of areas)if(!p.found.includes(a.name))p.found.push(a.name);p.log.push({type:'church',day:today()})})()")  # culto de hoje já registrado: a igreja não abre sozinha no caminho
        pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.getElementById('v3Btn').click()"); pg.wait_for_function('V3.on', timeout=60000); pg.wait_for_timeout(1500)
    entrar(pg)
    # câmera x parede: personagem colado na frente de um prédio, câmera do lado do prédio → aproxima
    r = pg.evaluate("""(async()=>{const L=[...V3LOT.values()].flat().find(P=>Math.hypot(P.x-pl.x,P.y-pl.y)<400&&!P.tower);const fx=Math.sin(L.ry),fy=Math.cos(L.ry);teleport(L.x+fx*(L.d/2+1.6),L.y+fy*(L.d/2+1.6));V3.F={x:fx,y:fy};V3.lookT=performance.now();await new Promise(r=>setTimeout(r,2500));const far=V3.curD;V3.F={x:-fx,y:-fy};V3.lookT=performance.now();await new Promise(r=>setTimeout(r,3000));return{comParede:+far.toFixed(1),semParede:+V3.curD.toFixed(1)}})()""")
    res['camera_parede'] = r; print('câmera com prédio atrás / sem prédio:', r); assert r['comParede'] < 6 and r['semParede'] > 10, r
    # toque: joystick (esquerda) e olhar em volta (direita) ao mesmo tempo
    r = pg.evaluate("""(async()=>{teleport(PILOT.main[0].x,PILOT.main[0].y);await new Promise(r=>setTimeout(r,800));document.querySelectorAll('dialog[open]').forEach(d=>d.close());/* avisos do jogo (subir de nível etc.) fecham antes do teste */const F0={...V3.F},p0={x:pl.x,y:pl.y},ev=(t,id,x,y)=>cv.dispatchEvent(new PointerEvent(t,{pointerId:id,pointerType:'touch',clientX:x,clientY:y,bubbles:true,isPrimary:id===1}));
      ev('pointerdown',1,90,650);for(let k=1;k<=6;k++){ev('pointermove',1,90,650-k*10);await new Promise(r=>setTimeout(r,16))}
      ev('pointerdown',2,300,500);for(let k=1;k<=10;k++){ev('pointermove',2,300+k*12,500);await new Promise(r=>setTimeout(r,40))}
      await new Promise(r=>setTimeout(r,900));ev('pointerup',2,420,500);ev('pointerup',1,90,590);return{dlg:[...document.querySelectorAll("dialog[open]")].map(d=>d.id+":"+(d.querySelector("h2,h3,#placeTitle")?.textContent||"").slice(0,40)),solid:V3.solid(pl.x,pl.y),andou:+Math.hypot(pl.x-p0.x,pl.y-p0.y).toFixed(1),girou:+(Math.acos(Math.max(-1,Math.min(1,F0.x*V3.F.x+F0.y*V3.F.y)))*180/Math.PI).toFixed(0)}})()""")
    res['toque_duplo'] = r; print('joystick + olhar ao mesmo tempo:', r); assert r['andou'] > 2 and r['girou'] > 20, r
    # passada sincronizada: comprimento da passada x deslocamento
    r = pg.evaluate("""(async()=>{teleport(PILOT.main[0].x,PILOT.main[0].y);await new Promise(r=>setTimeout(r,600));const c=V3CH.pool.get('me'),ph0=c.ph,p0={x:pl.x,y:pl.y};goal={x:PILOT.main[1].x,y:PILOT.main[1].y};await new Promise(r=>setTimeout(r,2200));const d=Math.hypot(pl.x-p0.x,pl.y-p0.y),cic=(c.ph-ph0)/(2*Math.PI);return{andou:+d.toFixed(1),ciclos:+cic.toFixed(2),passoPorCiclo:+(d/Math.max(.01,cic)).toFixed(2),perna:.84}})()""")
    res['passada'] = r; print('passada:', r)
    pg.close()
    # 2) vídeo (cortado para começar no jogo, depois do login)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1, has_touch=True, record_video_dir=OUT, record_video_size={'width': 390, 'height': 844})
    W0 = time.time(); pg = ctx.new_page(); pg.add_init_script(INIT); pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    entrar(pg)
    pg.evaluate("(()=>{const a=PILOT.main[0],c=PILOT.cat,dx=c.x-a.x,dy=c.y-a.y,L=Math.hypot(dx,dy);teleport(a.x,a.y);V3.F={x:dx/L,y:dy/L};V3.camP=null;V3.camL=null})()"); pg.wait_for_timeout(1500); limpar(pg)
    marks = {}
    def t(): return pg.evaluate('performance.now()')
    T0 = t(); CORTE = time.time() - W0 - .3; pg.wait_for_timeout(2200); marks['repouso'] = 0
    marks['arranca'] = round((t()-T0)/1000, 1); pg.evaluate("goal={x:PILOT.main[3].x,y:PILOT.main[3].y}")
    pg.wait_for_function("Math.hypot(pl.x-PILOT.main[3].x,pl.y-PILOT.main[3].y)<3", timeout=30000)
    marks['esquina'] = round((t()-T0)/1000, 1); pg.evaluate("goal={x:PILOT.main[4].x,y:PILOT.main[4].y}"); pg.wait_for_function("Math.hypot(pl.x-PILOT.main[4].x,pl.y-PILOT.main[4].y)<3", timeout=20000)
    pg.evaluate("goal={x:PILOT.main[5].x,y:PILOT.main[5].y}"); pg.wait_for_function("Math.hypot(pl.x-PILOT.main[5].x,pl.y-PILOT.main[5].y)<3", timeout=20000)
    pg.evaluate("goal={x:4183,y:11107}"); pg.wait_for_function("Math.hypot(pl.x-4183,pl.y-11107)<3", timeout=20000); pg.wait_for_timeout(600)
    marks['conversa'] = round((t()-T0)/1000, 1); pg.focus('#world'); pg.keyboard.press('e'); pg.wait_for_timeout(600)
    if pg.evaluate("document.querySelector('dialog[open]')&&near?.kind!=='resident'"): pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    st = pg.evaluate("({dlg:[...document.querySelectorAll('dialog[open]')].map(d=>d.id),near:near?.kind,talk:!!v3Talk(),camH:+V3.C.position.y.toFixed(2),camD:+V3.curD.toFixed(1)})"); print('conversa:', st); res['conversa'] = st
    pg.wait_for_timeout(3500); marks['fim'] = round((t()-T0)/1000, 1)
    print('trechos (s):', marks); res['trechos'] = marks
    pg.close(); ctx.close(); b.close()
vids = sorted(glob.glob(OUT + '/*.webm'), key=os.path.getmtime)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', '%.2f' % CORTE, '-i', vids[-1], '-vf', 'fps=24', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '24', '-preset', 'veryfast', OUT + '/gameplay-3d.mp4'], check=True)
json.dump(res, open(OUT + '/medidas.json', 'w'), ensure_ascii=False, indent=1)
print('erros', erros); assert not erros
print('VIDEO OK', OUT + '/gameplay-3d.mp4')
