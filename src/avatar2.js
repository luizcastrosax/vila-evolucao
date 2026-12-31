// Vila Evolução · gerador de avatar 2.0. Metros, eixo Y para cima, frente em +Z, pés em Y=0.
// Mesmo contrato de perfil da versão 1 ({versao:1, opcoes:{...}}): os perfis salvos continuam válidos.
// Novidades da malha 2.0: braço contínuo do ombro ao punho com anéis extras no ombro e no cotovelo (dobra sem afinar),
// mão com palma, quatro dedos de três falanges e polegar; olho com globo, íris, pupila, pálpebras e linha dos cílios;
// lábios superior e inferior separados; orelha com hélix, anti-hélix, concha, trago e lóbulo; esqueleto humanoide e pesos.
const catalogo = {
  corpo:["Masculino","Feminino"], identidade:["Não informar","Afro-brasileira","Indígena","Leste-asiática","Sul-asiática","Europeia","Árabe","Multiétnica","Outra"],
  pele:["#f1ccb2","#dfaa87","#cb926a","#af7553","#965d43","#794832","#603a2d","#452a23"],
  cabelo:["Raspado","Curto lateral","Cacheado","Afro","Tranças","Longo liso","Coque"],
  fios:["#241c1c","#483025","#714432","#a46b45","#d8b36e","#a8a4a2"],
  rosto:["Oval","Angular","Redondo"], nariz:["Estreito","Médio","Largo"],
  camisa:["#267773","#354776","#ad573f","#e0cdb0","#545568"], padrao:["Faixa","Lisa"]
};
const inicial={corpo:0,identidade:0,pele:4,cabelo:2,fios:0,rosto:0,nariz:1,camisa:0,padrao:0};
const VERSAO_MALHA=2;

/* ---------- vetores ---------- */
const V={add:(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub:(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],mul:(a,k)=>[a[0]*k,a[1]*k,a[2]*k],
  dot:(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross:(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],
  len:a=>Math.hypot(a[0],a[1],a[2]),norm:a=>{const l=Math.hypot(a[0],a[1],a[2])||1;return[a[0]/l,a[1]/l,a[2]/l]},
  lerp:(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t],
  rot:(v,k,ang)=>{const c=Math.cos(ang),s=Math.sin(ang),d=V.dot(k,v),x=V.cross(k,v);return[v[0]*c+x[0]*s+k[0]*d*(1-c),v[1]*c+x[1]*s+k[1]*d*(1-c),v[2]*c+x[2]*s+k[2]*d*(1-c)]}};
function misturar(a,b,t){const h=c=>c.slice(1).match(/../g).map(x=>parseInt(x,16));const A=h(a),B=h(b);return'#'+A.map((v,i)=>Math.round(v+(B[i]-v)*t).toString(16).padStart(2,'0')).join('')}

/* ---------- esqueleto (posição de cada osso no corpo em repouso) ---------- */
function esqueleto(o){
  const f=o.corpo===1,sh=f?.192:.222,b=[];
  const add=(nome,pai,p)=>b.push({nome,pai,p});
  add('Quadril',null,[0,.92,0]);add('Coluna','Quadril',[0,1.05,0]);add('Peito','Coluna',[0,1.2,0]);add('Pescoço','Peito',[0,1.36,-.005]);add('Cabeça','Pescoço',[0,1.47,0]);
  for(const s of [-1,1]){const L=s<0?'D':'E';const A=braco(o,s);
    add('Braço.'+L,'Peito',A.S);add('Antebraço.'+L,'Braço.'+L,A.E);add('Mão.'+L,'Antebraço.'+L,A.W);
    add('Coxa.'+L,'Quadril',[s*.105,.86,0]);add('Perna.'+L,'Coxa.'+L,[s*.098,.475,.004]);add('Pé.'+L,'Perna.'+L,[s*.105,.085,-.01]);}
  return b;
}
/* eixo do braço: ombro (S), cotovelo (E) e punho (W) */
function braco(o,s){const f=o.corpo===1,sh=f?.192:.222;return{S:[s*sh*1.07,1.262,-.006],E:[s*sh*1.235,1.003,-.022],W:[s*sh*1.31,.795,.004]}}

function construir(o){
  const partes=[],tau=Math.PI*2,C=o.cores||{},skin=C.pele||catalogo.pele[o.pele],hair=C.fios||catalogo.fios[o.fios],shirt=C.camisa||catalogo.camisa[o.camisa];
  const jeans=C.calca||"#27364a",sole="#dacfc1",shoe=C.tenis||"#463b39",f=o.corpo===1,lod=+o.lod||0,N=n=>lod?Math.max(6,Math.round(n*.5)):n;
  const labio=misturar(misturar(skin,'#a8505a',.42),'#000000',.12),palpebra=misturar(skin,'#000000',.06),cilio=misturar(hair,'#000000',.45);
  // Cada anel contém altura, raios lateral e frontal, e deslocamentos X/Z (mesma regra da versão 1).
  function aneis(nome,cor,linhas,n=20,extra={}){
    n=N(n);const p=[],idx=[];
    for(const [y,rx,rz,x=0,z=0] of linhas)
      for(let j=0;j<n;j++){const a=tau*j/n;p.push(x+rx*Math.sin(a),y,z+rz*Math.cos(a));}
    for(let k=1;k<linhas.length;k++)for(let j=0;j<n;j++){const a=(k-1)*n+j,b=(k-1)*n+(j+1)%n;idx.push(a,b,a+n,b,b+n,a+n);}
    for(let j=1;j<n-1;j++){const last=(linhas.length-1)*n;idx.push(0,j+1,j,last,last+j,last+j+1);}
    partes.push({nome,cor,p,idx,...extra});
  }
  function oval(nome,cor,x,y,z,w,h,d,n=16,extra){const rings=[],K=lod?6:10;for(let k=0;k<=K;k++){const a=-Math.PI/2+k*Math.PI/K,s=Math.max(.012,Math.cos(a));rings.push([y+h*Math.sin(a),w*s,d*s,x,z]);}aneis(nome,cor,rings,n,extra);}
  /* tubo ao longo de um caminho qualquer: cada ponto {c:[x,y,z], rx (lateral), rz (frontal)}; fr = direção de referência da "frente" */
  function tubo(nome,cor,pts,n=16,extra={},fr=[0,0,1],tampas=[1,1]){
    n=N(n);const p=[],idx=[],m=pts.length;
    for(let k=0;k<m;k++){const a=pts[Math.max(0,k-1)].c,b=pts[Math.min(m-1,k+1)].c,T=V.norm(V.sub(b,a));const ref=pts[k].fr||fr;let F=V.sub(ref,V.mul(T,V.dot(ref,T)));if(V.len(F)<1e-6)F=V.cross(T,[1,0,0]);F=V.norm(F);const S=V.cross(T,F);
      for(let j=0;j<n;j++){const t=tau*j/n;const q=V.add(pts[k].c,V.add(V.mul(S,pts[k].rx*Math.sin(t)),V.mul(F,pts[k].rz*Math.cos(t))));p.push(q[0],q[1],q[2]);}}
    for(let k=1;k<m;k++)for(let j=0;j<n;j++){const a=(k-1)*n+j,b=(k-1)*n+(j+1)%n;idx.push(a,b,a+n,b,b+n,a+n);}
    const last=(m-1)*n;for(let j=1;j<n-1;j++){if(tampas[0])idx.push(0,j+1,j);if(tampas[1])idx.push(last,last+j,last+j+1);}
    partes.push({nome,cor,p,idx,...extra});
  }
  /* casca: parte de um elipsoide (pálpebras), ângulo polar a partir do topo e azimute a partir da frente (+Z) */
  function casca(nome,cor,c,r,pol0,pol1,az0,az1,np=8,na=14,extra={}){
    np=lod?3:np;na=lod?6:na;const p=[],idx=[];for(let i=0;i<=np;i++){const ph=pol0+(pol1-pol0)*i/np;for(let j=0;j<=na;j++){const th=az0+(az1-az0)*j/na;p.push(c[0]+r[0]*Math.sin(ph)*Math.sin(th),c[1]+r[1]*Math.cos(ph),c[2]+r[2]*Math.sin(ph)*Math.cos(th));}}
    for(let i=0;i<np;i++)for(let j=0;j<na;j++){const a=i*(na+1)+j,b=a+1,d=a+na+1,e=d+1;idx.push(a,d,b,b,d,e);}
    partes.push({nome,cor,p,idx,duplo:1,...extra});
  }

  /* pernas (mesma forma da 1.0, com anéis extras no joelho para dobrar) */
  for(const s of [-1,1]){
    const x=.105*s;
    aneis("Calça "+s,jeans,[[.085,.056,.065,x],[.18,.061,.067,x],[.39,.078,.080,x],[.44,.076,.079,x,.002],[.475,.074,.081,x,.004],[.51,.076,.081,x,.002],[.64,.096,.097,x],[.84,.108,.11,x*.88]],20,{cat:'perna',lado:s});
    aneis("Tênis "+s,shoe,[[.014,.074,.126,x,.034],[.055,.075,.125,x,.034],[.094,.066,.098,x,.02],[.128,.054,.065,x,-.01]],20,{cat:'perna',lado:s});
    aneis("Solado "+s,sole,[[0,.073,.125,x,.035],[.021,.076,.129,x,.035]],20,{cat:'perna',lado:s});
  }
  const hip=f?.209:.199,shoulder=f?.192:.222;
  aneis("Quadril",jeans,[[.76,hip*.96,.102],[.84,hip,.12],[.92,hip*.87,.109]],20,{cat:'tronco'});
  /* tronco: mais anéis entre o peito e o ombro e caimento do ombro até o pescoço (a dobra do braço puxa essa região) */
  const torso=[[.85,hip,.125],[.91,hip*1.02,.126],[1.00,f?.155:.178,.104],[1.06,f?.162:.176,.109],[1.12,.176,.115],[1.17,shoulder*.93,.121],[1.21,shoulder*.98,.126],[1.25,shoulder,.128],[1.285,shoulder*.97,.118],[1.315,shoulder*.86,.104],[1.34,shoulder*.62,.088],[1.362,.088,.07]];
  aneis("Camiseta",shirt,torso,32,{cat:'tronco'});
  if(o.padrao===0)aneis("Faixa da camiseta","#dec8a5",[[1.191,shoulder*.955+.003,.124],[1.21,shoulder*.98+.002,.127]],32,{cat:'tronco'});
  aneis("Pescoço",skin,[[1.31,.071,.065],[1.39,.068,.066],[1.46,.066,.067]],20,{cat:'pescoco'});
  aneis("Gola","#283f46",[[1.347,.106,.078],[1.362,.086,.071]],24,{cat:'tronco'});

  /* braços: um tubo contínuo do ombro ao punho, anéis perpendiculares ao osso, 3 anéis apertados em volta do cotovelo
     (com a ponta do cotovelo saliente atrás) e deltoide arredondado; a manga acompanha o mesmo eixo */
  const k=f?1.0:1.09;/* braço um pouco mais cheio: lê melhor na distância da câmera do jogo */
  for(const s of [-1,1]){
    const {S,E,W}=braco(o,s),u=V.norm(V.sub(E,S)),l=V.norm(V.sub(W,E)),fr=[0,0,1],L1=V.len(V.sub(E,S)),L2=V.len(V.sub(W,E));
    const at1=(t)=>V.add(S,V.mul(u,L1*t)),at2=(t)=>V.add(E,V.mul(l,L2*t));
    const sup=[[.04,.058,.061],[.1,.062,.066],[.16,.064,.067],[.36,.056,.059],[.58,.05,.052],[.78,.045,.047],[.9,.042,.044]].map(([t,rx,rz])=>({c:at1(t),rx:rx*k,rz:rz*k}));
    const cot=[{c:V.add(E,V.mul(u,-.02)),rx:.0405*k,rz:.0425*k},{c:V.add(E,[0,0,-.003]),rx:.0395*k,rz:.0445*k},{c:V.add(E,V.mul(l,.022)),rx:.040*k,rz:.0435*k}];
    const ant=[[.18,.0435,.041],[.38,.042,.038],[.62,.036,.037],[.84,.028,.032],[.97,.0235,.0305],[1.04,.022,.029]].map(([t,rx,rz])=>({c:at2(t),rx:rx*k,rz:rz*k}));
    tubo("Braço "+s,skin,[...sup,...cot,...ant],18,{cat:'braco',lado:s},fr);
    const manga=[[-.13,.03,.032],[-.09,.054,.057],[-.04,.066,.069],[.03,.072,.075],[.14,.075,.078],[.3,.071,.074],[.43,.066,.069],[.46,.0635,.066]].map(([t,rx,rz])=>({c:at1(t),rx:rx*k,rz:rz*k}));
    tubo("Manga "+s,shirt,manga,24,{cat:'braco',lado:s,duplo:1},fr,[1,0]);
    tubo("Barra da manga "+s,"#dec8a5",[[.425,.0685,.0715],[.455,.0665,.069]].map(([t,rx,rz])=>({c:at1(t),rx:rx*k+.001,rz:rz*k+.001})),24,{cat:'braco',lado:s,duplo:1},fr,[0,0]);
    /* mão: palma achatada virada para a coxa, quatro dedos com três falanges levemente curvados e polegar opositor */
    const D=l,N=[-s,0,0];let A=V.norm(V.cross(D,N));if(A[2]<0)A=V.mul(A,-1);const Nn=V.norm(V.cross(A,D));const palmaN=V.dot(Nn,N)>0?Nn:V.mul(Nn,-1);
    const P0=V.add(W,V.mul(D,.004));
    tubo("Palma "+s,skin,[[-.018,.0215,.03],[0,.0175,.032],[.014,.0158,.036],[.036,.0158,.0405],[.06,.0148,.0415],[.077,.0128,.0395],[.087,.0085,.031]].map(([t,rx,rz])=>({c:V.add(P0,V.mul(D,t*k)),rx:rx*k,rz:rz*k})),16,{cat:'braco',lado:s},A);
    if(lod){tubo("Dedos "+s,skin,[[.066,.012,.036],[.1,.012,.037],[.135,.009,.03],[.15,.004,.016]].map(([t,rx,rz])=>({c:V.add(P0,V.add(V.mul(D,t*k),V.mul(palmaN,.004))),rx:rx*k,rz:rz*k})),8,{cat:'braco',lado:s},A);continue}
    const dedos=[[.027,.074,.0095],[.009,.082,.0098],[-.009,.077,.0093],[-.026,.063,.0083]];
    dedos.forEach(([off,len,r],i)=>{let pos=V.add(P0,V.add(V.mul(D,.071*k),V.add(V.mul(A,off*k),V.mul(palmaN,.002)))),dir=V.norm(V.add(D,V.mul(A,off*.35)));const pts=[{c:pos,rx:r*k*1.05,rz:r*k*1.05}];
      [[.45,.3],[.3,.38],[.25,.28]].forEach(([fr2,ang],seg)=>{const ax=V.norm(V.cross(dir,palmaN));const n=Math.max(2,3-seg);for(let q=1;q<=n;q++){pos=V.add(pos,V.mul(dir,len*k*fr2/n));const rr=r*k*(1-.09*seg-.03*q);pts.push({c:pos,rx:rr*(q===n?1.06:1),rz:rr*(q===n?1.04:1)})}dir=V.norm(V.rot(dir,ax,-ang))});
      const tip=pts[pts.length-1];pts.push({c:V.add(tip.c,V.mul(dir,r*k*.55)),rx:tip.rx*.72,rz:tip.rz*.72},{c:V.add(tip.c,V.mul(dir,r*k*.95)),rx:tip.rx*.28,rz:tip.rz*.28});
      tubo("Dedo "+(i+2)+" "+s,skin,pts,8,{cat:'braco',lado:s},palmaN);});
    {let pos=V.add(P0,V.add(V.mul(D,.02*k),V.add(V.mul(A,.027*k),V.mul(palmaN,.009*k)))),dir=V.norm(V.add(V.mul(D,.82),V.add(V.mul(A,.36),V.mul(palmaN,.33))));const pts=[{c:pos,rx:.0135*k,rz:.0125*k}];
      [[.034,.25,.0118],[.027,.2,.0102]].forEach(([len,ang,r])=>{for(let q=1;q<=2;q++){pos=V.add(pos,V.mul(dir,len*k/2));pts.push({c:pos,rx:r*k*(q===2?1.04:.97),rz:r*k*(q===2?1.04:.97)})}dir=V.norm(V.rot(dir,V.norm(V.cross(dir,palmaN)),-ang))});
      const tip=pts[pts.length-1];pts.push({c:V.add(tip.c,V.mul(dir,.006*k)),rx:tip.rx*.7,rz:tip.rz*.7},{c:V.add(tip.c,V.mul(dir,.0105*k)),rx:tip.rx*.25,rz:tip.rz*.25});
      tubo("Polegar "+s,skin,pts,8,{cat:'braco',lado:s},palmaN);}
  }

  /* cabeça (forma da 1.0) */
  let w=[.118,.124,.132][o.rosto],jaw=[.70,.86,.76][o.rosto];
  aneis("Cabeça",skin,[[1.421,.039,.051,0,.034],[1.45,w*jaw,.085,0,.018],[1.505,w*.93,.103,0,.009],[1.57,w,.116],[1.64,w,.116],[1.695,w*.92,.105],[1.736,w*.67,.078],[1.756,.035,.043]],32,{cat:'cabeca'});
  const zf=(x,y)=>{/* superfície frontal da cabeça na altura y, para apoiar olhos, sobrancelhas e boca */const R=[[1.45,w*jaw,.085,.018],[1.505,w*.93,.103,.009],[1.57,w,.116,0],[1.64,w,.116,0]];let i=0;while(i<R.length-2&&y>R[i+1][0])i++;const t=Math.max(0,Math.min(1,(y-R[i][0])/(R[i+1][0]-R[i][0]))),rx=R[i][1]+(R[i+1][1]-R[i][1])*t,rz=R[i][2]+(R[i+1][2]-R[i][2])*t,oz=R[i][3]+(R[i+1][3]-R[i][3])*t;return oz+rz*Math.sqrt(Math.max(0,1-(x/rx)**2))};
  for(const s of [-1,1]){
    /* orelha: hélix (aro), anti-hélix, concha funda, trago e lóbulo; descola mais atrás do que na frente */
    const ec=[s*(w+.005),1.565,-.004],ry=.031,rz=.0195;
    const earPt=(a,sc,out)=>[ec[0]+s*out,ec[1]+ry*sc*Math.sin(a),ec[2]-rz*sc*Math.cos(a)];
    /* lâmina da orelha: anéis empilhados de baixo para cima, mais afastada da cabeça atrás e no alto */
    const lam=[];for(let i=0;i<=8;i++){const a=-Math.PI/2+Math.PI*i/8,h=Math.cos(a);lam.push({c:[ec[0]+s*(.003+.003*h),ec[1]+ry*.93*Math.sin(a),ec[2]-.002],rx:.0028,rz:Math.max(.003,rz*.95*h)})}
    tubo("Orelha "+s,skin,lam,14,{cat:'cabeca'},V.norm([-s*.8,0,1]));/* inclinada: a borda de trás descola da cabeça */
    const hel=[];for(let i=0;i<=16;i++){const a=(150-235*i/16)*Math.PI/180,out=.006+.013*Math.max(0,Math.cos(a));const r=.0048*(1-.3*Math.max(0,-Math.sin(a)));hel.push({c:earPt(a,.97,out),rx:r*.85,rz:r})}
    tubo("Orelha hélix "+s,skin,hel,8,{cat:'cabeca'},[s,0,0]);if(lod){oval("Olho "+s,"#efe5d8",s*.049,1.593,zf(s*.049,1.593)-.01,.017,.011,.012,8,{cat:'cabeca'});oval("Íris "+s,"#3a2720",s*.049,1.592,zf(s*.049,1.593)+.001,.008,.008,.002,8,{cat:'cabeca'});continue}
    const anti=[];for(let i=0;i<=10;i++){const a=(115-150*i/10)*Math.PI/180;anti.push({c:earPt(a,.55,.0078+.0065*Math.max(0,Math.cos(a))),rx:.0022,rz:.0028})}
    tubo("Orelha anti-hélix "+s,skin,anti,8,{cat:'cabeca'},[s,0,0]);
    oval("Orelha concha "+s,misturar(skin,'#000000',.22),ec[0]+s*.0062,ec[1]-.005,ec[2]+.001,.003,.0145,.0095,12,{cat:'cabeca'});
    oval("Orelha trago "+s,skin,ec[0]+s*.0075,ec[1]-.007,ec[2]+.0145,.0038,.0055,.0038,8,{cat:'cabeca'});
    oval("Orelha lóbulo "+s,skin,ec[0]+s*.0065,ec[1]-.028,ec[2]-.002,.0055,.0095,.0085,10,{cat:'cabeca'});
    /* olho: globo, íris e pupila; pálpebra superior cobre o topo da íris; pálpebra inferior fina; linha dos cílios escura */
    const ex=s*.049,ey=1.593,eR=.0158,ez=zf(ex,ey)-eR+.0058,c=[ex,ey,ez];
    oval("Olho "+s,"#efe5d8",ex,ey,ez,eR*1.06,eR,eR,16,{cat:'cabeca'});
    const iz=ez+Math.sqrt(eR*eR-0)-.0012;
    oval("Íris "+s,"#4a3226",ex,ey-.0004,iz,.0079,.0079,.0021,14,{cat:'cabeca'});
    oval("Pupila "+s,"#120c0a",ex,ey-.0004,iz+.0013,.0034,.0034,.0012,10,{cat:'cabeca'});
    const lr=[eR*1.13,eR*1.12,eR*1.12];
    casca("Pálpebra superior "+s,palpebra,c,lr,.35,1.04,-1.38,1.38,8,16,{cat:'cabeca'});
    casca("Pálpebra inferior "+s,palpebra,c,[lr[0]*.99,lr[1]*.98,lr[2]*.99],2.14,2.6,-1.25,1.25,5,14,{cat:'cabeca'});
    const lash=[];for(let i=0;i<=12;i++){const th=-1.32+2.64*i/12,ph=1.04;lash.push({c:[c[0]+lr[0]*1.01*Math.sin(ph)*Math.sin(th),c[1]+lr[1]*Math.cos(ph)+.0004,c[2]+lr[2]*1.01*Math.sin(ph)*Math.cos(th)],rx:.0011+.0007*Math.sin(Math.PI*i/12)*(s*th>0?1.4:1),rz:.0016})}
    tubo("Cílios "+s,cilio,lash,6,{cat:'cabeca'},[0,1,0]);
    /* sobrancelha: arco que afina para fora */
    const br=[];for(let i=0;i<=8;i++){const t=i/8,x=s*(.029+.045*t),y=1.616+.0045*Math.sin(Math.PI*t*.9)-.003*t;br.push({c:[x,y,zf(x,y)+.002],rx:.0034-.0016*t,rz:.0026})}
    tubo("Sobrancelha "+s,hair,br,8,{cat:'cabeca'},[0,0,1]);
  }
  oval("Nariz",skin,0,1.563,.114,[.019,.023,.029][o.nariz],.034,.027,16,{cat:'cabeca'});
  if(!lod)for(const s of [-1,1])oval("Narina "+s,misturar(skin,'#000000',.35),s*[.009,.011,.014][o.nariz],1.536,.128,.0045,.0022,.003,8,{cat:'cabeca'});
  /* lábios: superior com arco do cupido, inferior mais cheio, linha da boca escura entre os dois; acompanham a curva do rosto */
  const lip=(y0,amp,r0,rz0,fn)=>{const pts=[];for(let i=0;i<=14;i++){const t=i/14*2-1,x=.027*t,y=y0+fn(t),pr=Math.max(.14,1-t*t);pts.push({c:[x,y,zf(x,y)+.0012+.0016*pr],rx:r0*(.32+.68*pr),rz:rz0*(.35+.65*pr)})}return pts};
  tubo("Lábio superior",labio,lip(1.5052,0,.0036,.0052,t=>.0018*Math.abs(t)**1.6*(1-Math.abs(t))*2.2-.0006*Math.exp(-(t*t)/.02)+.0008*(1-t*t)),10,{cat:'cabeca'},[0,0,1]);
  tubo("Lábio inferior",labio,lip(1.4985,0,.0046,.0056,t=>-.0012*(1-t*t)),10,{cat:'cabeca'},[0,0,1]);
  if(!lod)tubo("Boca",'#5a2c2c',lip(1.502,0,.0009,.0013,t=>.0002*(1-t*t)),6,{cat:'cabeca'},[0,0,1]);

  /* cabelo (igual à 1.0) */
  const hy=1.65;
  aneis("Base capilar",hair,[[hy-.027,w*1.02,.117],[hy+.015,w*1.035,.12],[1.716,w*.89,.101],[1.75,w*.56,.07],[1.764,.015,.021]],32,{cat:'cabeca'});
  const cap=partes.at(-1);for(let j=0;j<32;j++)cap.p[j*3+1]+=.025*Math.cos(tau*j/32);
  if(o.cabelo===1)oval("Topete lateral",hair,-.029,1.733,.042,.106,.047,.086,24,{cat:'cabeca'});
  if([2,3].includes(o.cabelo)){
    const afro=o.cabelo===3,r=afro?.053:.031;
    for(let kk=0;kk<4;kk++){const a=(kk+.15)/4*Math.PI/2,n=lod?Math.ceil((18-kk*4)/2):18-kk*4;
      for(let i=0;i<n;i++){const t=tau*(i+kk*.45)/n;
        const rr=lod?r*1.35:r;oval("Cacho "+kk+"-"+i,hair,Math.sin(t)*w*Math.cos(a)*(afro?1.18:1),1.654+Math.sin(a)*(afro?.14:.094)+.018*Math.cos(t),Math.cos(t)*.111*Math.cos(a),rr,rr*.98,rr,10,{cat:'cabeca'});}}
  }
  if(o.cabelo===4){for(let i=0;i<12;i++){const t=(i/11*1.5+.25)*Math.PI;
    for(let kk=0;kk<7;kk+=(lod?2:1))oval("Trança "+i+"-"+kk,hair,Math.sin(t)*w*1.04,1.663-kk*.032,Math.cos(t)*.113,.019-kk*.0008,.025,.018,8,{cat:'cabeca'});}}
  if([5,6].includes(o.cabelo)){oval("Volume posterior",hair,0,1.593,-.077,w*1.06,.149,.083,16,{cat:'cabeca'});
    if(o.cabelo===6)oval("Coque",hair,0,1.716,-.128,.076,.078,.076,16,{cat:'cabeca'});
    else for(const s of [-1,1])oval("Mecha longa "+s,hair,s*w*.89,1.517,-.025,.039,.162,.085,16,{cat:'cabeca'});}
  return partes;
}

/* ---------- pesos de deformação ----------
   Cada vértice recebe até 4 ossos. No braço, a transição entre braço e antebraço é suave numa faixa de 7 cm centrada no
   cotovelo (os 3 anéis apertados ficam dentro dela) e a do ombro vai do peito ao braço numa faixa de 8 cm; o tronco perto
   do ombro também acompanha o braço, para o deltoide não rasgar quando o braço sobe. Funciona também na malha 1.0
   (as categorias saem do nome da peça), o que permite comparar as duas com o mesmo esqueleto. */
function categoria(pt){if(pt.cat)return[pt.cat,pt.lado||0];const n=pt.nome,s=/ -1$/.test(n)?-1:/ 1$/.test(n)?1:0;
  if(/^(Braço|Manga|Mão|Polegar)/.test(n))return['braco',s];if(/^(Calça|Tênis|Solado)/.test(n))return['perna',s];if(/^Pescoço/.test(n))return['pescoco',0];if(/^(Camiseta|Faixa|Gola|Quadril)/.test(n))return['tronco',0];return['cabeca',0]}
function pesos(partes,o){
  const ossos=esqueleto(o),id=Object.fromEntries(ossos.map((b,i)=>[b.nome,i])),ss=(a,b,x)=>{const t=Math.max(0,Math.min(1,(x-a)/(b-a)));return t*t*(3-2*t)};
  const arm={};for(const s of [-1,1]){const A=braco(o,s);arm[s]={...A,u:V.norm(V.sub(A.E,A.S)),l:V.norm(V.sub(A.W,A.E)),bis:V.norm(V.add(V.norm(V.sub(A.E,A.S)),V.norm(V.sub(A.W,A.E))))}}
  const sh=o.corpo===1?.192:.222;
  const tronco=(y)=>{const sp=ss(.9,1.0,y),ch=ss(1.1,1.2,y);return[['Quadril',1-sp],['Coluna',sp*(1-ch)],['Peito',sp*ch]]};
  for(const pt of partes){const [cat,lado]=categoria(pt),n=pt.p.length/3,J=new Uint8Array(n*4),W=new Float32Array(n*4);
    for(let i=0;i<n;i++){const p=[pt.p[i*3],pt.p[i*3+1],pt.p[i*3+2]];let L=[];
      if(cat==='braco'){const s=lado||Math.sign(p[0])||1,a=arm[s],Lt=s<0?'D':'E';const up=ss(-.03,.05,V.dot(V.sub(p,a.S),a.u)),lo=ss(-.035,.035,V.dot(V.sub(p,a.E),a.bis)),ha=ss(-.012,.016,V.dot(V.sub(p,a.W),a.l));
        L=[['Peito',1-up],['Braço.'+Lt,up*(1-lo)],['Antebraço.'+Lt,up*lo*(1-ha)],['Mão.'+Lt,up*lo*ha]];}
      else if(cat==='perna'){const s=lado||Math.sign(p[0])||1,Lt=s<0?'D':'E',hi=ss(.78,.9,p[1]),kn=ss(.44,.51,p[1]),an=ss(.07,.12,p[1]);
        L=[['Quadril',hi],['Coxa.'+Lt,(1-hi)*kn],['Perna.'+Lt,(1-hi)*(1-kn)*an],['Pé.'+Lt,(1-hi)*(1-kn)*(1-an)]];}
      else if(cat==='tronco'){L=tronco(p[1]);const s=Math.sign(p[0]);if(s&&p[1]>.82&&p[1]<.95&&Math.abs(p[0])>.04){const g=ss(.92,.8,p[1])*ss(.03,.12,Math.abs(p[0]))*.7;L=L.map(([b,w])=>[b,w*(1-g)]);L.push(['Coxa.'+(s<0?'D':'E'),g])}
        if(s){const a=arm[s],d=V.dot(V.sub(p,a.S),a.u),g=ss(-.06,.03,d)*ss(sh*.55,sh*.95,Math.abs(p[0]))*ss(1.1,1.24,p[1])*.6;if(g>0){L=L.map(([b,w])=>[b,w*(1-g)]);L.push(['Braço.'+(s<0?'D':'E'),g])}}}
      else if(cat==='pescoco'){const h=ss(1.38,1.47,p[1]),c=ss(1.36,1.31,p[1]);L=[['Peito',c],['Pescoço',(1-c)*(1-h)],['Cabeça',(1-c)*h]]}
      else L=[['Cabeça',1]];
      L=L.filter(x=>x[1]>1e-4).sort((a,b)=>b[1]-a[1]).slice(0,4);const tot=L.reduce((a,b)=>a+b[1],0)||1;L.forEach(([b,w],k)=>{J[i*4+k]=id[b];W[i*4+k]=w/tot})}
    pt.ossos=J;pt.pesos=W}
  return ossos;
}

/* ---------- exportação GLB 2.0 com esqueleto e pesos ---------- */
function glb(partes,op){
  const ossos=pesos(partes,op);
  const doc={asset:{version:"2.0",generator:"Vila Evolução Avatar Studio 2"},scene:0,scenes:[{nodes:[0]}],nodes:[{name:"Avatar",children:[],extras:{versao:1,malha:VERSAO_MALHA,opcoes:op}}],meshes:[],materials:[],buffers:[{}],bufferViews:[],accessors:[],skins:[]};
  const chunks=[],mats=new Map();let size=0;const comps={SCALAR:1,VEC3:3,VEC4:4,MAT4:16};
  function access(arr,type,componentType,target,lim={}){
    const start=size;chunks.push(new Uint8Array(arr.buffer,arr.byteOffset,arr.byteLength));size+=arr.byteLength;
    const pad=(4-size%4)%4;chunks.push(new Uint8Array(pad));size+=pad;
    const bv={buffer:0,byteOffset:start,byteLength:arr.byteLength};if(target)bv.target=target;const v=doc.bufferViews.push(bv)-1;
    return doc.accessors.push({bufferView:v,componentType,count:arr.length/comps[type],type,...lim})-1;
  }
  /* ossos como nós; a posição de cada um é relativa ao pai */
  const base=doc.nodes.length,pos=Object.fromEntries(ossos.map(b=>[b.nome,b.p]));
  ossos.forEach(b=>{const pp=b.pai?pos[b.pai]:[0,0,0];doc.nodes.push({name:b.nome,translation:V.sub(b.p,pp)})});
  ossos.forEach((b,i)=>{if(b.pai){const pi=ossos.findIndex(x=>x.nome===b.pai);(doc.nodes[base+pi].children||(doc.nodes[base+pi].children=[])).push(base+i)}});
  doc.nodes[0].children.push(base);
  const ibm=new Float32Array(ossos.length*16);ossos.forEach((b,i)=>{const m=[1,0,0,0,0,1,0,0,0,0,1,0,-b.p[0],-b.p[1],-b.p[2],1];ibm.set(m,i*16)});
  doc.skins.push({name:"Esqueleto",skeleton:base,joints:ossos.map((b,i)=>base+i),inverseBindMatrices:access(ibm,"MAT4",5126)});
  for(const {nome,cor,p,idx,duplo,ossos:J,pesos:W} of partes){
    const mk=cor+(duplo?'|2':'');let m=mats.get(mk);if(m===undefined){let rgb=cor.slice(1).match(/../g).map(h=>{let v=parseInt(h,16)/255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;});
      const mat={name:cor,pbrMetallicRoughness:{baseColorFactor:[...rgb,1],metallicFactor:0,roughnessFactor:.85}};if(duplo)mat.doubleSided=true;m=doc.materials.push(mat)-1;mats.set(mk,m);}
    const ps=new Float32Array(p),min=[Infinity,Infinity,Infinity],max=min.map(x=>-x),normal=new Float32Array(p.length);
    ps.forEach((v,i)=>{min[i%3]=Math.min(min[i%3],v);max[i%3]=Math.max(max[i%3],v);});
    for(let i=0;i<idx.length;i+=3){const [a,b,c]=idx.slice(i,i+3).map(x=>3*x),u=[0,1,2].map(k=>ps[b+k]-ps[a+k]),v=[0,1,2].map(k=>ps[c+k]-ps[a+k]);
      for(let k=0;k<3;k++){let n=u[(k+1)%3]*v[(k+2)%3]-u[(k+2)%3]*v[(k+1)%3];for(const j of [a,b,c])normal[j+k]+=n;}}
    for(let i=0;i<normal.length;i+=3){const l=Math.hypot(normal[i],normal[i+1],normal[i+2])||1;for(let k=0;k<3;k++)normal[i+k]/=l;}
    const primitive={attributes:{POSITION:access(ps,"VEC3",5126,34962,{min,max}),NORMAL:access(normal,"VEC3",5126,34962),JOINTS_0:access(J,"VEC4",5121,34962),WEIGHTS_0:access(W,"VEC4",5126,34962)},indices:access(new Uint16Array(idx),"SCALAR",5123,34963),material:m};
    const mesh=doc.meshes.push({name:nome,primitives:[primitive]})-1;doc.scenes[0].nodes.push(doc.nodes.push({name:nome,mesh,skin:0})-1);/* malhas com esqueleto ficam na raiz da cena (regra do glTF) */
  }
  doc.buffers[0].byteLength=size;const json=new TextEncoder().encode(JSON.stringify(doc)),jlen=Math.ceil(json.length/4)*4,out=new Uint8Array(28+jlen+size),view=new DataView(out.buffer);
  [[0,0x46546c67],[4,2],[8,out.length],[12,jlen],[16,0x4e4f534a],[20+jlen,size],[24+jlen,0x004e4942]].forEach(([k,v])=>view.setUint32(k,v,true));
  out.fill(32,20,20+jlen);out.set(json,20);let cursor=28+jlen;for(const c of chunks){out.set(c,cursor);cursor+=c.length;}return out;
}
if(typeof module!=="undefined")module.exports={catalogo,inicial,construir,glb,esqueleto,pesos,braco,VERSAO_MALHA};
