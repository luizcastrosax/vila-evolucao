"""Converte a Bíblia Livre (BLIVRE, Textus Receptus; github.com/blivre/biblialivre, CC BY 3.0 BR)
para um JSON por livro em src/biblia/<CÓDIGO>.json + índice src/biblia/index.json."""
import json, re, sys
from pathlib import Path
SRC = Path(sys.argv[1]); OUT = Path(__file__).resolve().parent.parent / 'src' / 'biblia'; OUT.mkdir(exist_ok=True)
ORDER = 'GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV'.split()
books = {}
for f in SRC.glob('*.txt'):
    t = f.read_text(encoding='utf-8-sig')
    meta = {k: re.search(r'\\' + k + r'\s*\n(.*?)\n\\\*' + k, t, re.S).group(1).strip() for k in ['name-long', 'name-short', 'abbreviation', 'ubs-code']}
    body = t[t.index('\\v '):]
    body = re.sub(r'\\fn.*?\\\*fn', '', body, flags=re.S)
    titles = {}
    def keep_title(m):
        return '\n\\pt ' + re.sub(r'\s+', ' ', m.group(1)).strip() + '\n'
    body = re.sub(r'\\psalm-title(.*?)\\\*psalm-title', keep_title, body, flags=re.S)
    body = re.sub(r'\\added\s*(.*?)\s*\\\*added', lambda m: ' ' + m.group(1).strip() + ' ', body, flags=re.S)
    body = re.sub(r'\\\*?(key|ref)', '', body)
    chs = {}; pending = ''
    for part in re.split(r'\\v ', body)[1:]:
        head, _, txt = part.partition('\n')
        m = re.match(r'\S+\.(\d+)\.(\d+)', head.strip())
        c, v = int(m.group(1)), int(m.group(2))
        tm = re.search(r'\\pt (.*)', txt)
        if tm: titles[c] = tm.group(1); txt = txt.replace(tm.group(0), '')
        txt = re.sub(r'\s+', ' ', txt).replace(' ,', ',').replace(' .', '.').replace(' ;', ';').replace(' :', ':').replace(' ?', '?').replace(' !', '!').strip()
        chs.setdefault(c, {})[v] = txt
    code = meta['ubs-code'].upper()
    chapters = [[chs[c][v] for v in sorted(chs[c])] for c in sorted(chs)]
    books[code] = {'id': code, 'name': meta['name-short'], 'long': meta['name-long'], 'abbr': meta['abbreviation'], 'ch': chapters, 'titles': {str(k): v for k, v in titles.items()}}
assert sorted(books) == sorted(ORDER), set(ORDER) ^ set(books)
idx = []
for code in ORDER:
    b = books[code]
    (OUT / (code + '.json')).write_text(json.dumps(b, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    idx.append({'id': code, 'name': b['name'], 'abbr': b['abbr'], 'chapters': len(b['ch'])})
(OUT / 'index.json').write_text(json.dumps({'version': 'Bíblia Livre (BLIVRE) · Textus Receptus', 'books': idx}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print(len(idx), 'livros,', sum(sum(len(c) for c in b['ch']) for b in books.values()), 'versículos')
