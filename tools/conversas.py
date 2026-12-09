"""Junta src/conversas/*.json no app (bloco entre /*CONVERSAS-INICIO*/ e /*CONVERSAS-FIM*/).
Formato de cada conversa: [nivel, fala, melhor, ruim1, ruim2, casca1, casca2, porque_melhor, porque_casca1, porque_casca2, referencia]"""
import json, pathlib, re
root = pathlib.Path(__file__).resolve().parent.parent
app = root / 'src' / 'app.html'
bank = {}
for f in sorted((root / 'src' / 'conversas').glob('*.json')):
    rows = json.loads(f.read_text(encoding='utf-8'))
    for r in rows:
        assert len(r) == 11 and r[0] in (1, 2, 3), (f.name, r[:2])
    bank[f.stem] = rows
js = '/*CONVERSAS-INICIO*/const PERSONA_BANK=' + json.dumps(bank, ensure_ascii=False, separators=(',', ':')) + ';\nqueueMicrotask(()=>{for(const [k,rows] of Object.entries(PERSONA_BANK))if(PERSONAS[k])for(const r of rows)PERSONAS[k].conv.push({lv:r[0],o:r[1],a:[r[2],r[3],r[4],r[5],r[6]],w:r[7],tw:r[8],tw2:r[9],ref:r[10]})});/*CONVERSAS-FIM*/'
s = app.read_text(encoding='utf-8')
if '/*CONVERSAS-INICIO*/' in s:
    s = re.sub(r'/\*CONVERSAS-INICIO\*/.*?/\*CONVERSAS-FIM\*/', lambda m: js, s, flags=re.S)
else:
    anchor = 'for(const [k,list] of Object.entries(PERSONA_MORE))if(PERSONAS[k])PERSONAS[k].conv.push(...list);'
    assert s.count(anchor) == 1
    s = s.replace(anchor, anchor + '\n' + js)
app.write_text(s, encoding='utf-8')
print({k: len(v) for k, v in bank.items()})
