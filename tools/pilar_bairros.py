"""Divide o polígono de Pilar em bairros (Voronoi recortado) e grava em src/pilar.json.
As posições dos bairros são aproximadas; ajuste SEEDS se a equipe corrigir."""
import json, re
from pathlib import Path
from shapely.geometry import Polygon, Point, MultiPoint
from shapely.ops import voronoi_diagram
src = Path(__file__).resolve().parent.parent / 'src' / 'pilar.json'
P = json.loads(src.read_text(encoding='utf-8'))
pts = [tuple(map(float, m)) for m in re.findall(r'(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)', P['path'])]
poly = Polygon(pts).buffer(0)
tx, ty = P['town']
SEEDS = [('Centro (Pilar)', 0, 0), ('Chã do Pilar', -60, -55), ('São José (Pilar)', 5, -80), ('Fazenda Bento Moreira', -115, 5),
         ('Cohab (Pilar)', -55, 55), ('Mangabeiras (Pilar)', -125, -95), ('Padre Ernesto', 25, 75), ('Edite França', -100, 100),
         ('Cabo Benedito', -160, 55), ('Macedônia (Pilar)', -175, -35),
         ('Zona rural norte (Pilar)', -330, -230), ('Zona rural oeste (Pilar)', -800, 80), ('Zona rural sul (Pilar)', -330, 330)]
seeds = []
for n, dx, dy in SEEDS:
    p = Point(tx + dx, ty + dy)
    if not poly.contains(p):
        p = poly.exterior.interpolate(poly.exterior.project(p)); p = Point(p.x + (tx - p.x) * .05, p.y + (ty - p.y) * .05)
    seeds.append((n, p))
vor = voronoi_diagram(MultiPoint([p for _, p in seeds]), envelope=poly.envelope.buffer(200))
out = []
for n, p in seeds:
    cell = next(c for c in vor.geoms if c.contains(p))
    g = cell.intersection(poly)
    if g.geom_type == 'MultiPolygon': g = max(g.geoms, key=lambda q: q.area)
    g = g.simplify(1.5)
    d = 'M' + 'L'.join(f'{round(x)},{round(y)}' for x, y in list(g.exterior.coords)[:-1]) + 'Z'
    out.append([n, d]); print(n, round(g.area))
P['bairros'] = out
src.write_text(json.dumps(P, ensure_ascii=False), encoding='utf-8')
