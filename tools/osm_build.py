"""Importador OpenStreetMap → Vila Evolução (base geográfica única do jogo).

Entrada: osm/vila-osm-ruas.json.gz (Overpass: vias de Maceió, Pilar e arredores + lugares + limites municipais).
Saída:   src/osm/rede.json (compacto) usado por 3D, GPS, minimapa, mapa grande, navegação e trânsito.

Coordenadas: a mesma georreferência que o jogo já usava para Maceió e Pilar (pilar.json: X/Y afins em lon/lat, depois
×S=7). Assim ruas reais, bairros, igreja-sede e todos os pontos do jogo ficam no mesmo sistema, sem deslocar saves.

Regras:
- vias de carro e de pedestre (motorway…residential, service sem ser estacionamento/garagem, pedestrian);
- o grafo quebra as vias nos cruzamentos de verdade (nó usado por duas vias ou mais); ponte e túnel só se ligam
  onde a OSM liga (nada de ligar por cruzamento visual);
- recorte: entra o que está em terra do jogo (bairros de Maceió e Pilar); fora dela entram só as rodovias do corredor
  Maceió–Pilar (caminho mais curto por vias principais), que ganham uma faixa de terra no jogo;
- mão única preservada (oneway=yes/-1, rotatórias); nomes das ruas numa tabela;
- geometria simplificada (Douglas-Peucker 0,6 unidade ≈ 2 m) e arredondada a 0,1 unidade.
Créditos: © OpenStreetMap contributors — ODbL (https://www.openstreetmap.org/copyright)."""
import gzip, json, math, re, sys, heapq
from pathlib import Path
from shapely.geometry import Polygon, Point, LineString, MultiPolygon
from shapely.ops import unary_union
from shapely.prepared import prep

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
ENT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'osm' / 'vila-osm-ruas.json.gz'
OUT = SRC / 'osm' / 'rede.json'
S = 7
PIL = json.loads((SRC / 'pilar.json').read_text(encoding='utf-8'))
X, Y = PIL['X'], PIL['Y']

def game(lon, lat):
    return ((X[0] * lon + X[1] * lat + X[2]) * S, (Y[0] * lon + Y[1] * lat + Y[2]) * S)

# ---------- terra do jogo (bairros de Maceió + Pilar), igual ao isLand do jogo ----------
def poly_of(d, k=S):
    pts = [(float(a) * k, float(b) * k) for a, b in re.findall(r'(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)', d)]
    p = Polygon(pts)
    return p if p.is_valid else p.buffer(0)
bairros = json.loads((SRC / 'bairros.json').read_text(encoding='utf-8'))
pb = PIL['bairros'] if isinstance(PIL['bairros'], list) else json.loads(PIL['bairros'].replace("'", '"'))
polys = [poly_of(d) for _, d in bairros] + [poly_of(d) for _, d in pb]  # o jogo aplica ×7 (scD) aos dois
LAND = unary_union(polys).buffer(2.5)
LANDp = prep(LAND)

# ---------- OSM ----------
d = json.load(gzip.open(ENT))
el = d['ruas']['elements']
nodes = {e['id']: game(e['lon'], e['lat']) for e in el if e['type'] == 'node'}
CLS = {'motorway': 0, 'trunk': 0, 'motorway_link': 0, 'trunk_link': 0, 'primary': 1, 'primary_link': 1, 'secondary': 2, 'secondary_link': 2,
       'tertiary': 3, 'tertiary_link': 3, 'unclassified': 4, 'residential': 4, 'living_street': 4, 'road': 4, 'service': 5, 'pedestrian': 6}
ways = []
for w in el:
    if w['type'] != 'way':
        continue
    t = w.get('tags', {}); h = t.get('highway')
    if h not in CLS:
        continue
    if h == 'service' and t.get('service') in ('parking_aisle', 'driveway', 'drive-through', 'emergency_access'):
        continue
    if t.get('access') in ('private', 'no') and h in ('service', 'residential'):
        continue
    ow = 0
    if t.get('oneway') in ('yes', 'true', '1') or t.get('junction') in ('roundabout', 'circular') or h in ('motorway', 'motorway_link'):
        ow = 1
    if t.get('oneway') == '-1':
        ow = -1
    if t.get('oneway') == 'no':
        ow = 0
    ways.append({'id': w['id'], 'nd': [n for n in w['nodes'] if n in nodes], 'cls': CLS[h], 'ow': ow, 'name': t.get('name') or t.get('ref') or '',
                 'ponte': 1 if t.get('bridge') else 0, 'tunel': 1 if t.get('tunnel') else 0, 'faixas': t.get('lanes', '')})
use = {}
for w in ways:
    for n in w['nd']:
        use[n] = use.get(n, 0) + 1
# ---------- arestas: quebra nos cruzamentos ----------
edges = []
for w in ways:
    nd = w['nd']
    if len(nd) < 2:
        continue
    cur = [nd[0]]
    for i, n in enumerate(nd[1:], 1):
        cur.append(n)
        if use[n] > 1 or i == len(nd) - 1:
            if len(cur) >= 2 and not (len(cur) == 2 and cur[0] == cur[1]):
                edges.append({**{k: w[k] for k in ('cls', 'ow', 'name', 'ponte', 'tunel', 'faixas')}, 'u': cur[0], 'v': cur[-1], 'nd': cur})
            cur = [n]
print('arestas brutas', len(edges))

def length(pts):
    return sum(math.dist(pts[i - 1], pts[i]) for i in range(1, len(pts)))

# ---------- corredor Maceió–Pilar (caminho mais curto pelas vias principais fora da terra do jogo) ----------
def inland(p):
    return LANDp.contains(Point(p))
for e in edges:
    pts = [nodes[n] for n in e['nd']]
    e['pts'] = pts; e['L'] = length(pts)
    mid = pts[len(pts) // 2]
    e['terra'] = inland(pts[0]) or inland(pts[-1]) or inland(mid)
adj = {}
for i, e in enumerate(edges):
    if e['cls'] > 3:
        continue
    for a, b in ((e['u'], e['v']), (e['v'], e['u'])):
        adj.setdefault(a, []).append((b, i))
CENTRO_MCZ = game(-35.7353, -9.6658); CENTRO_PIL = game(-35.957, -9.598)
def nearest_node(p, cond):
    best = None
    for n, q in nodes.items():
        if n in adj and cond(q):
            dd = math.dist(p, q)
            if best is None or dd < best[0]:
                best = (dd, n)
    return best[1]
src = nearest_node(CENTRO_MCZ, lambda q: True); dst = nearest_node(CENTRO_PIL, lambda q: True)
def caminho(s0, t0, mao):
    # mao=True: respeita a mão única (ida e volta de carro, pista dupla entra inteira)
    dist = {s0: 0}; prev = {}; pq = [(0, s0)]
    while pq:
        du, u = heapq.heappop(pq)
        if u == t0:
            break
        if du > dist.get(u, 1e18):
            continue
        for v, ei in adj.get(u, []):
            e = edges[ei]
            if mao and ((e['ow'] == 1 and e['u'] != u) or (e['ow'] == -1 and e['v'] != u)):
                continue
            c = du + e['L']
            if c < dist.get(v, 1e18):
                dist[v] = c; prev[v] = (u, ei); heapq.heappush(pq, (c, v))
    out = set(); n = t0
    while n in prev:
        u, ei = prev[n]; out.add(ei); n = u
    return out
corr = caminho(src, dst, True) | caminho(dst, src, True) | caminho(src, dst, False)
print('corredor: arestas', len(corr), 'comprimento', round(sum(edges[i]['L'] for i in corr)), 'unidades')
for i in corr:
    edges[i]['corredor'] = 1
# ---------- recorte ----------
keep = [e for i, e in enumerate(edges) if e['terra'] or i in corr]
print('arestas mantidas', len(keep))
# ---------- simplificação ----------
def dp(pts, tol):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]; ax, ay = a; bx, by = b; L = math.dist(a, b) or 1e-9
    best, bi = -1, -1
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        dd = abs((bx - ax) * (ay - py) - (ax - px) * (by - ay)) / L
        if dd > best:
            best, bi = dd, i
    if best > tol:
        return dp(pts[:bi + 1], tol)[:-1] + dp(pts[bi:], tol)
    return [a, b]
# ---------- nós do grafo (só extremos de aresta) e componente principal ----------
ids = {}
for e in keep:
    for k in ('u', 'v'):
        if e[k] not in ids:
            ids[e[k]] = len(ids)
par = list(range(len(ids)))
def f(x):
    while par[x] != x:
        par[x] = par[par[x]]; x = par[x]
    return x
for e in keep:
    a, b = f(ids[e['u']]), f(ids[e['v']])
    if a != b:
        par[a] = b
comp = {}
for e in keep:
    r = f(ids[e['u']]); comp[r] = comp.get(r, 0) + e['L']
main = max(comp, key=comp.get)
keep = [e for e in keep if f(ids[e['u']]) == main or e['L'] > 60]
print('arestas no grafo conectado', len(keep), 'de', len(comp), 'componentes')
ids = {}
for e in keep:
    for k in ('u', 'v'):
        if e[k] not in ids:
            ids[e[k]] = len(ids)
N = [None] * len(ids)
for nid, i in ids.items():
    x, y = nodes[nid]; N[i] = (round(x, 1), round(y, 1))
names = ['']; nidx = {'': 0}
E = []; P = []
for e in keep:
    pts = dp(e['pts'], .6)
    inner = pts[1:-1]
    nm = e['name']
    if nm not in nidx:
        nidx[nm] = len(names); names.append(nm)
    fl = (1 if e['ow'] == 1 else 2 if e['ow'] == -1 else 0) | (4 if e['ponte'] else 0) | (8 if e['tunel'] else 0) | (16 if e.get('corredor') else 0)
    E.append([ids[e['u']], ids[e['v']], e['cls'], fl, nidx[nm], len(P) // 2, len(inner)])
    for x, y in inner:
        P += [round(x, 1), round(y, 1)]
# ---------- limites municipais ----------
mun = {}
for r in d['municipios']['elements']:
    nm = r['tags'].get('name'); geo = r['tags'].get('IBGE:GEOCODIGO') or r['tags'].get('ibge:geocodigo') or ''
    if nm not in ('Maceió', 'Pilar') or not str(r['id']) in ('303815', '303806'):
        continue
    segs = []
    for m in r.get('members', []):
        if m.get('role') == 'outer' and m.get('geometry'):
            segs.append([game(p['lon'], p['lat']) for p in m['geometry']])
    # junta os trechos externos num anel
    from shapely.ops import linemerge, polygonize
    lines = [LineString(s) for s in segs if len(s) > 1]
    pg = list(polygonize(unary_union(lines)))
    if not pg:
        continue
    big = max(pg, key=lambda p: p.area).simplify(4)
    mun[nm] = [[round(x, 1), round(y, 1)] for x, y in big.exterior.coords]
print('limites', {k: len(v) for k, v in mun.items()})
# ---------- faixa de terra do corredor ----------
corr_pts = []
for e in keep:
    pass
corredor = [[[round(x, 1), round(y, 1)] for x, y in dp(e['pts'], 1.5)] for e in keep if e.get('corredor') and not e['terra']]
lugares = []
for p in d['lugares']['elements']:
    t = p.get('tags', {})
    if t.get('place') in ('suburb', 'neighbourhood', 'quarter', 'city', 'town', 'village') and t.get('name'):
        x, y = game(p['lon'], p['lat']); lugares.append([t['name'], round(x, 1), round(y, 1), t['place']])
ts = d['ruas'].get('osm3s', {}).get('timestamp_osm_base', '')
out = {'v': 1, 'credito': '© OpenStreetMap contributors — ODbL', 'licenca': 'https://www.openstreetmap.org/copyright', 'base': ts,
       'escala_m_por_unidade': round(math.dist(game(-35.75, -9.65), game(-35.74, -9.65)) and (1000 * 6371 * math.radians(.01) * math.cos(math.radians(9.65))) / math.dist(game(-35.75, -9.65), game(-35.74, -9.65)), 4),
       'nomes': names, 'N': [c for xy in N for c in xy], 'E': [c for e in E for c in e], 'P': P, 'mun': mun, 'corredor': corredor, 'lugares': lugares}
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
gz = len(gzip.compress(OUT.read_bytes()))
print('rede.json', OUT.stat().st_size // 1024, 'KB (gzip', gz // 1024, 'KB)', 'nós', len(N), 'arestas', len(E), 'nomes', len(names), 'm/unidade', out['escala_m_por_unidade'])
