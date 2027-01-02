"""Rodada: gênero pelo nome, camisa evo12, semáforos, piloto na moto, espíritos à frente da câmera e selo de libertação.
Uso: python3 tests/vida3d_3d.py <dist>"""
import sys, json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
DIST = sys.argv[1]
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(H, directory=DIST)); Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d' % srv.server_port
erros = []
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 390, 'height': 844}); pg.add_init_script("window.__now='2026-12-09T10:30:00-03:00';window.WELCOME_TEST=0;window.VILA_LIBERTACAO_TESTE=1;"); pg.on('pageerror', lambda e: erros.append(str(e)[:300]))
    pg.goto(url + '/'); pg.wait_for_timeout(1200); pg.click('#startBtn'); pg.fill('#aemail', 'ana@exemplo.com'); pg.fill('#apass', 'demo123'); pg.click('#authGo'); pg.wait_for_timeout(2500)
    fechar = lambda: pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    fechar(); pg.click('#menuBtn'); pg.wait_for_timeout(300); fechar(); pg.click('#menu3D'); pg.wait_for_function('V3.on&&V3.ready', timeout=90000)
    pg.wait_for_function('V3GLB.ok', timeout=60000)
    r = pg.evaluate("""(async()=>{const out={};
      out.nomes=['Luana','Cícero','Dalva','Kauã','Seu Zé','Dona Francisca','Raquel','Tiago'].map(n=>[n,sexoDoNome(n)]);
      const c1=v3MakeChar({skin:1,hair:1,coat:2},null,0,'nTesteF',0,'Luana'),c2=v3MakeChar({skin:1,hair:1,coat:2},null,0,'nTesteM',0,'Cícero');out.modelo=[c1.glb.fem,c2.glb.fem];v3CharFree(c1);v3CharFree(c2);
      const e=v3MakeChar({skin:2,hair:0,coat:1,sex:'m'},{body:'evo12'},0,'lTesteEvo',0);let dec=0;e.root.traverse(o=>{if(o.isMesh&&o.material&&V3CH.evo&&Object.values(V3CH.evo).includes(o.material))dec++});out.decalques=dec;v3CharFree(e);
      out.moto=V3GLB.cars.moto.map(p=>p.mn);
      semBuild();out.semaforos=SEM.list.length;const s=SEM.list[0],ri=[...s.grp.keys()][0];const cores=new Set();for(let t=0;t<SEM.P;t+=.5)cores.add(semCor(s,ri,t));out.ciclo=[...cores].sort();
      /* carro diante do vermelho freia */const c=cars.find(x=>!x.taken);const a=s.ap[0],rr=ROADS[a.ri];c.r=a.ri;c.fw=a.ini?-1:1;c.v=c.spd;const ate=s.stop+m(6);c.d=a.ini?ate:rr.L-ate;let tv=0;while(semCor(s,a.ri,performance.now()/1000+tv)!=='vermelho')tv+=.5;out.freiaNoVermelho=null;
      const w0=(t0=>{const o=s.off;s.off=o+tv;const v=semWant(c);s.off=o;return v})();out.freiaNoVermelho=w0<c.spd;
      const p=active();for(const ar of areas)if(!p.found.includes(ar.name))p.found.push(ar.name);teleport(PILOT.main[0].x,PILOT.main[0].y);await new Promise(z=>setTimeout(z,600));p.opp=[5,9,14].map(i=>({area:areas[i].name,day:today()}));DEM_CACHE.k='';V3.F={x:0,y:-1};SH_NEXT=0;SHADOWS=[];
      for(let k=0;k<60&&!SHADOWS.length;k++){document.querySelectorAll('dialog[open]').forEach(d=>d.close());await new Promise(z=>setTimeout(z,250))}const sh=SHADOWS[0];if(sh){const dx=sh.x-pl.x,dy=sh.y-pl.y,L=Math.hypot(dx,dy);out.sombra={dist:Math.round(L),cos:+((dx*V3.F.x+dy*V3.F.y)/L).toFixed(2)}}
      await new Promise(z=>setTimeout(z,800));document.querySelectorAll('dialog[open]').forEach(d=>d.close());await new Promise(z=>setTimeout(z,400));out.sombra3d=V3.somb?.pool.size||0;const el=$('libHud');out.selo={vis:!el.hidden,txt:el.textContent};el.click();out.seta=active().guidePt?.name||'';SHADOWS=[];return out})()""")
    print(json.dumps(r, ensure_ascii=False, indent=1))
    b.close()
sx = dict(r['nomes'])
assert sx['Luana'] == 'f' and sx['Dalva'] == 'f' and sx['Raquel'] == 'f' and sx['Dona Francisca'] == 'f', sx
assert sx['Cícero'] == 'm' and sx['Kauã'] == 'm' and sx['Seu Zé'] == 'm' and sx['Tiago'] == 'm', sx
assert r['modelo'] == [True, False], r['modelo']
assert r['decalques'] >= 4, r['decalques']
assert 'piloto' in r['moto'] and 'capacete' in r['moto'], r['moto']
assert r['semaforos'] > 50 and r['ciclo'] == ['amarelo', 'verde', 'vermelho'] and r['freiaNoVermelho'], r
assert r['sombra'] and r['sombra']['cos'] > .5 and r['sombra3d'] >= 1, r
assert r['selo']['vis'] and 'Libertar' in r['selo']['txt'] and 'Libertar' in r['seta'], r
assert not erros, erros
print('VIDA3D OK')
