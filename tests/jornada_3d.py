"""Jornada completa no modo gráfico novo (3D), pelo mesmo caminho de quem joga:
tela inicial → entrar → retomar o jogo salvo → abrir o 3D → andar e trocar de bairro → conversar → retomar a missão.
Depois, uma partida nova (cadastro novo). Em cada etapa verifica modelos, texturas, colisões, nomes e itens,
e mede desempenho (quadros, quadro lento, chamadas de desenho, custo das recargas ao trocar de área).
Uso: python3 tests/jornada_3d.py <pasta_dist> <pasta_saida>"""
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
INIT = "window.__now='2026-12-09T16:30:00-03:00';window.WELCOME_TEST=0;"
res = {}; erros = []

CHECK = """(()=>{const out={};const T=V3.T;
  /* modelos: todo personagem perto tem modelo com corpo; nome e itens */
  const near=[...V3CH.pool.values()].filter(c=>c.seen===V3.frame);out.personagens=near.length;
  out.semModelo=near.filter(c=>!c.root||!c.root.children.length||!c.body).length;
  out.comNome=near.filter(c=>c.tag&&c.tag.visible).length;
  /* texturas: toda textura de material tem imagem com tamanho */let tx=0,bad=[];V3.S.traverse(o=>{for(const m of [].concat(o.material||[]))for(const k of ['map','normalMap','roughnessMap','emissiveMap','alphaMap']){const t=m[k];if(!t)continue;tx++;const im=t.image;if(!im||!(im.width>0)||!(im.height>0))bad.push((m.name||m.type)+'.'+k)}});out.texturas=tx;out.texturasQuebradas=bad.slice(0,5);
  /* colisão alinhada ao modelo: centro do prédio é sólido e a calçada da frente é livre */let lots=0,des=[];for(const L of [...V3LOT.values()].flat()){if(Math.hypot(L.x-pl.x,L.y-pl.y)>380)continue;lots++;const fx=Math.sin(L.ry),fy=Math.cos(L.ry);if(!V3.solid(L.x,L.y))des.push('centro livre '+L.x.toFixed(0)+','+L.y.toFixed(0));if(V3.solid(L.x+fx*(L.d/2+m(2.2)),L.y+fy*(L.d/2+m(2.2))))des.push('calçada bloqueada '+L.x.toFixed(0)+','+L.y.toFixed(0))}out.lotes=lots;out.colisaoDeslocada=des.slice(0,5);out.colisaoDeslocadaN=des.length;
  /* pontos de interação (lojas, células, moradores, marcos) nunca dentro de parede */const pts=[];for(const r of residentsOnMap())pts.push(['morador',r.x,r.y]);for(const h of houseList)pts.push(['célula',h.x,h.y+14]);out.pontosBloqueados=pts.filter(([k,x,y])=>Math.hypot(x-pl.x,y-pl.y)<380&&V3.solid(x,y)).map(a=>a[0]+' '+a[1].toFixed(0)+','+a[2].toFixed(0)).slice(0,5);
  const i=V3.R.info;out.desenhos=i.render.calls;out.triangulos=i.render.triangles;out.qualidade=v3Q().n;out.bairro=cur?.name||'';return out})()"""

FPS = """(async(ms)=>{const fr=[];let last=performance.now(),run=true,js=0,nj=0;const o=v3Render;window.v3Render=function(a,b){const t=performance.now();o(a,b);js+=performance.now()-t;nj++};
  const loop=()=>{const n=performance.now();fr.push(n-last);last=n;if(run)requestAnimationFrame(loop)};requestAnimationFrame(loop);await new Promise(r=>setTimeout(r,ms));run=false;window.v3Render=o;
  const s=[...fr].sort((a,b)=>a-b),avg=fr.reduce((a,b)=>a+b,0)/fr.length;return{fps:+(1000/avg).toFixed(1),quadroLento90:+(1000/s[Math.floor(s.length*.9)]).toFixed(1),maiorQuadroMs:+s[s.length-1].toFixed(0),quedasAcima100ms:fr.filter(x=>x>100).length,jsPorQuadroMs:+(js/Math.max(1,nj)).toFixed(1),quadros:fr.length}})"""

def fechar(pg): pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());document.querySelectorAll('#toasts .toast').forEach(e=>e.remove())")

with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox', '--ignore-gpu-blocklist'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = ctx.new_page(); pg.add_init_script(INIT); pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    # 1) menu inicial
    pg.goto(url + '/'); pg.wait_for_timeout(1500)
    assert pg.locator('#startCard').is_visible(); pg.screenshot(path=OUT + '/1-tela-inicial.png')
    # 2) entra e cria um "save": vai até um ponto, ganha XP e salva; sai do jogo
    pg.click('#startBtn'); pg.fill('#aemail', 'ana@exemplo.com'); pg.fill('#apass', 'demo123'); pg.click('#authGo'); pg.wait_for_timeout(2500); fechar(pg)
    pg.evaluate("(()=>{const p=active();for(const a of areas)if(!p.found.includes(a.name))p.found.push(a.name);p.log.push({type:'church',day:today()})})()")
    salvo = pg.evaluate("(()=>{const a=PILOT.main[0];teleport(a.x,a.y);const p=active();p.pos={x:pl.x,y:pl.y};persist();return{x:Math.round(pl.x),y:Math.round(pl.y),xp:xpOf(p),achados:p.found.length}})()")
    pg.wait_for_timeout(1500)
    pg.goto(url + '/'); pg.wait_for_timeout(2500)  # reabre o app: retoma a sessão e o progresso salvo
    if pg.locator('#startCard').is_visible():
        pg.click('#startBtn'); pg.fill('#aemail', 'ana@exemplo.com'); pg.fill('#apass', 'demo123'); pg.click('#authGo'); pg.wait_for_timeout(2500)
    fechar(pg)
    volta = pg.evaluate("({x:Math.round(pl.x),y:Math.round(pl.y),xp:xpOf(active()),achados:active().found.length})")
    res['save'] = {'salvo': salvo, 'carregado': volta}; print('save salvo / carregado:', salvo, volta)
    assert abs(volta['x'] - salvo['x']) < 30 and abs(volta['y'] - salvo['y']) < 30 and volta['xp'] >= salvo['xp'] and volta['achados'] == salvo['achados'], res['save']
    # 3) modo gráfico novo pelo botão fixo
    assert pg.locator('#v3Btn').is_visible(); pg.click('#v3Btn'); pg.wait_for_function('V3.on&&V3.ready', timeout=90000); pg.wait_for_timeout(3000); fechar(pg)
    # itens equipados: o protagonista recebe um conjunto completo (como se tivesse ganhado os itens) e o modelo é refeito
    eq = pg.evaluate("""(()=>{const sem=v3MakeChar(active(),{},0),com=v3MakeChar(active(),{head:'crown',body:'robe',back:'cape',waist:'truthbelt',hand:'staff',off:'shield',feet:'gospelshoes'},0);let a=0,b=0;sem.root.traverse(o=>{if(o.isMesh)a++});com.root.traverse(o=>{if(o.isMesh)b++});
      const real=gearOf(person(ME.id)||ME)||{};window.__gear=real;return{pecasSem:a,pecasCom:b,itensDoJogador:Object.keys(real).filter(k=>real[k])}})()""")
    res['itens'] = eq; print('itens equipados:', eq); assert eq['pecasCom'] >= eq['pecasSem'] + 6, eq
    c = pg.evaluate(CHECK); res['inicio'] = c; print('verificação no início:', c)
    pg.evaluate("(()=>{const a=PILOT.main[0],c=PILOT.cat,dx=c.x-a.x,dy=c.y-a.y,L=Math.hypot(dx,dy);V3.F={x:dx/L,y:dy/L};V3.camP=null;V3.camL=null})()"); pg.wait_for_timeout(2500); fechar(pg)
    pg.screenshot(path=OUT + '/2-dentro-do-jogo.png')
    # 4) exploração + troca de bairro: anda até outro bairro e mede quadros e recargas no caminho
    alvo = pg.evaluate("""(()=>{const a0=cur?.name;let best=null;for(let r=200;r<900&&!best;r+=60)for(let k=0;k<24;k++){const x=pl.x+Math.cos(k/24*6.283)*r,y=pl.y+Math.sin(k/24*6.283)*r,a=areaAt(x,y);if(a&&a.name!==a0&&walkable(x,y)&&!V3.solid(x,y)){best={x,y,de:a0,para:a.name};break}}return best})()""")
    assert alvo, 'sem bairro vizinho'; print('troca de bairro:', alvo)
    pg.evaluate("(()=>{window.__rb=0;const o=v3BuildNear;window.v3BuildNear=function(){window.__rb++;const t=performance.now();o();window.__rbMs=Math.max(window.__rbMs||0,performance.now()-t)}})()")
    pg.evaluate("a=>{goal={x:a.x,y:a.y}}", alvo)
    perf = pg.evaluate(FPS, 9000)
    try: pg.wait_for_function("Math.hypot(pl.x-%f,pl.y-%f)<6||areaAt(pl.x,pl.y)?.name==='%s'" % (alvo['x'], alvo['y'], alvo['para']), timeout=150000)
    except Exception: pass
    fechar(pg)
    chegou = pg.evaluate("({bairro:areaAt(pl.x,pl.y)?.name,recargas:window.__rb,recargaMaiorMs:+(window.__rbMs||0).toFixed(0)})")
    perf.update(chegou); perf['qualidadeFinal'] = pg.evaluate('v3Q().n'); perf['janelas'] = pg.evaluate('V3.perf.log.slice(-8)')
    res['percurso'] = perf; print('percurso com troca de bairro:', perf)
    assert chegou['bairro'] == alvo['para'], chegou
    c = pg.evaluate(CHECK); res['depois_da_troca'] = c; print('verificação no bairro novo:', c)
    pg.screenshot(path=OUT + '/3-bairro-novo.png')
    # 5) conversa com um morador pelo botão de ação
    conv = pg.evaluate("""(async()=>{const rs=residentsOnMap().sort((a,b)=>Math.hypot(a.x-pl.x,a.y-pl.y)-Math.hypot(b.x-pl.x,b.y-pl.y));const r=rs[0];teleport(r.x+4,r.y+2);await new Promise(z=>setTimeout(z,1200));document.querySelectorAll('dialog[open]').forEach(d=>d.close());return{morador:r.r.n,dist:+Math.hypot(r.x-pl.x,r.y-pl.y).toFixed(1)}})()""")
    pg.focus('#world'); pg.keyboard.press('e'); pg.wait_for_timeout(900)
    conv.update(pg.evaluate("({dialogo:[...document.querySelectorAll('dialog[open]')].map(d=>d.id),perto:near?.kind,camConversa:!!v3Talk(),camH:+V3.C.position.y.toFixed(1)})"))
    pg.screenshot(path=OUT + '/4-conversa.png'); res['conversa'] = conv; print('conversa:', conv)
    assert conv['dialogo'] and conv['perto'] == 'resident', conv
    fechar(pg); pg.wait_for_timeout(400)
    # 6) retoma a missão pelo indicador de missão
    pg.click('#missionPill'); pg.wait_for_timeout(600)
    ms = pg.evaluate("({missao:vilaDebug.mission(),alvo:vilaDebug.target(),dialogo:[...document.querySelectorAll('dialog[open]')].map(d=>d.id),botoes:[...document.querySelectorAll('#placeActs button')].map(b=>b.textContent.trim()).slice(0,4)})")
    seta = pg.locator('#placeActs button', has_text='Seta')
    if seta.count(): seta.first.click(); pg.wait_for_timeout(400)
    fechar(pg); ms['setaAtiva'] = pg.evaluate("!!(active().guidePt||vilaDebug.target())")
    alvoM = pg.evaluate("(()=>{const t=targetOf(active());return t?{x:t.x,y:t.y,nome:t.name}:null})()")
    if alvoM:
        d0 = pg.evaluate("t=>Math.hypot(pl.x-t.x,pl.y-t.y)", alvoM); pg.evaluate("t=>{goal={x:t.x,y:t.y}}", alvoM); pg.wait_for_timeout(5000)
        ms['aproximou'] = round(d0 - pg.evaluate("t=>Math.hypot(pl.x-t.x,pl.y-t.y)", alvoM), 1)
    res['missao'] = ms; print('missão retomada:', ms); assert ms['missao'] or ms['alvo'], ms
    assert ms.get('aproximou', 1) > 3, ms
    pg.screenshot(path=OUT + '/5-missao.png')
    res['controles_ok'] = pg.evaluate("V3.on&&!V3.solid(pl.x,pl.y)")
    ctx.close()
    # 7) partida nova: cadastro novo, entra no mapa e abre o 3D
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = ctx.new_page(); pg.add_init_script(INIT); pg.on('pageerror', lambda e: erros.append(str(e.stack)[:300]))
    pg.goto(url + '/'); pg.wait_for_timeout(1500)
    pg.click('#startBtn'); pg.click('#authSwitch'); pg.fill('#aname', 'Jogador Novo'); pg.fill('#aemail', 'jogador.novo@teste.com'); pg.fill('#apass', 'segredo1'); pg.fill('#abirth', '1995-03-02'); pg.click('#authGo'); pg.wait_for_timeout(2500); fechar(pg)
    nova = pg.evaluate("({papel:N.me?.role||ME?.role,xp:active()?xpOf(active()):null,pos:{x:Math.round(pl.x),y:Math.round(pl.y)},jogo:!!active()})")
    pg.click('#v3Btn', force=True); pg.wait_for_function('V3.on&&V3.ready', timeout=90000); pg.wait_for_timeout(3000); fechar(pg)
    p0 = pg.evaluate("({x:pl.x,y:pl.y})"); pg.focus('#world'); pg.keyboard.down('ArrowUp'); pg.wait_for_timeout(1800); pg.keyboard.up('ArrowUp')
    nova['andou'] = round(pg.evaluate("p=>Math.hypot(pl.x-p.x,pl.y-p.y)", p0), 1)
    nova.update(pg.evaluate(CHECK)); pg.screenshot(path=OUT + '/6-partida-nova.png')
    res['partida_nova'] = nova; print('partida nova:', nova); assert nova['jogo'] and nova['andou'] > 2 and nova['semModelo'] == 0, nova
    ctx.close(); b.close()
for k in ('inicio', 'depois_da_troca'):
    c = res[k]; assert c['semModelo'] == 0 and not c['texturasQuebradas'] and c['colisaoDeslocadaN'] == 0 and not c['pontosBloqueados'] and c['comNome'] >= 1, (k, c)
print('erros', erros); assert not erros
json.dump(res, open(OUT + '/jornada.json', 'w'), ensure_ascii=False, indent=1)
print('JORNADA OK')
