"""Compila src/cursos/*.md (formato @bloco) em lista JSON para a aba Ensino da Gestão."""
import json, re
from pathlib import Path
ORDER = ['tac', 'tal', 'escada', 'clinica', 'parceiro', 'servico', 'perfis', 'persuasao', 'lideranca']
LISTS = {'ul', 'err', 'do', 'q'}
PAIRS = {'how': 'steps', 'check': 'check'}

def parse(text):
    c = None; mod = None; blk = None; quiz = None
    for raw in text.split('\n'):
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith('# '):
            id_, ic, t, full, sub = [x.strip() for x in line[2:].split('|')]
            c = {'id': id_, 'ic': ic, 't': t, 'full': full, 'sub': sub, 'm': []}; continue
        if line.startswith('## '):
            mod = {'t': line[3:].strip(), 'b': []}; c['m'].append(mod); blk = None; continue
        if line.startswith('@'):
            tag, _, rest = line[1:].partition(' '); rest = rest.strip(); blk = None
            if tag in LISTS:
                blk = [tag, []]; mod['b'].append(blk)
            elif tag in PAIRS:
                blk = [PAIRS[tag], rest, []] if tag == 'check' else [PAIRS[tag], []]; mod['b'].append(blk)
            elif tag == 'quiz':
                blk = ['quiz', []]; mod['b'].append(blk)
            elif tag == 'v':
                ref, _, tx = rest.partition('|'); mod['b'].append(['v', ref.strip(), tx.strip()])
            elif tag == 'live':
                mod['b'].append(['live', rest])
            elif tag in ('obj', 'p', 'h', 'tip', 'say', 'ex'):
                mod['b'].append([tag, rest])
            else:
                raise ValueError('bloco desconhecido: ' + line)
            continue
        s = line.strip()
        assert blk is not None, 'linha solta: ' + line
        if blk[0] == 'quiz':
            if s.startswith('? '): quiz = {'q': s[2:], 'o': [], 'ok': -1, 'e': ''}; blk[1].append(quiz)
            elif s.startswith('* '): quiz['ok'] = len(quiz['o']); quiz['o'].append(s[2:])
            elif s.startswith('- '): quiz['o'].append(s[2:])
            elif s.startswith('= '): quiz['e'] = s[2:]
            continue
        assert s.startswith('- '), 'item sem "- ": ' + line
        item = s[2:]
        if blk[0] in ('steps', 'check'):
            t, _, d = item.partition('::'); blk[-1].append([t.strip(), d.strip()])
        else:
            blk[1].append(item)
    for m in c['m']:
        for b in m['b']:
            if b[0] == 'quiz':
                for q in b[1]: assert q['ok'] >= 0 and len(q['o']) >= 2, q
    return c

def build(src):
    out = []
    for n in ORDER:
        out.append(parse((src / 'cursos' / (n + '.md')).read_text(encoding='utf-8')))
    return out

if __name__ == '__main__':
    root = Path(__file__).resolve().parent.parent
    data = build(root / 'src')
    for c in data:
        words = sum(len(json.dumps(m, ensure_ascii=False).split()) for m in c['m'])
        print(c['id'], len(c['m']), 'lições', '~', words, 'palavras')
    print(len(json.dumps(data, ensure_ascii=False)) // 1024, 'KB')
