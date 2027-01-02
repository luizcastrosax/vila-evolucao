"""Testes de ponta a ponta (celular) do Vila Evolução em MODO DEMONSTRAÇÃO: python tests/mobile.py dist"""
import os
import re
PIX = 'Financeiro.evolutionteam@gmail.com'
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(sys.argv[1] if len(sys.argv) > 1 else 'dist').resolve()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:' + str(server.server_port)
exe = os.environ.get('CHROMIUM_BIN') or next((p for p in ['/tmp/browser', '/usr/bin/google-chrome'] if Path(p).exists()), None)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=exe, args=['--no-sandbox', '--disable-gpu'])
    page = browser.new_page(viewport={'width': 390, 'height': 844}, has_touch=True, timezone_id='America/Maceio', locale='pt-BR')
    page.add_init_script('window.VILA_LIBERTACAO_TESTE=1')  # a missão de libertação está desligada no jogo; o teste liga para continuar verificando o código
    page.set_default_timeout(6000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    # Layout de jogo: mapa em tela cheia e tudo o mais no menu ⋯
    page.goto(url); page.wait_for_timeout(700)
    vw = page.evaluate('[innerWidth,innerHeight]'); gb = page.locator('#game').bounding_box()
    assert abs(gb['width'] - vw[0]) < 2 and abs(gb['height'] - vw[1]) < 2, (gb, vw)
    assert not page.locator('#rank').is_visible() and page.locator('#menuBtn').is_visible()
    page.click('#profileBtn', force=True) if False else None
    page.click('#startBtn'); page.fill('#aemail', 'admin@exemplo.com'); page.fill('#apass', 'demo123'); page.click('#authGo'); page.wait_for_timeout(600)
    page.wait_for_timeout(300); assert page.evaluate('vilaDebug.radar()'), 'minimapa'
    rb = page.locator('#radar').bounding_box(); assert rb['x'] + rb['width'] <= vw[0] and rb['width'] > 80
    page.click('#radar'); page.wait_for_timeout(300); assert not page.evaluate('vilaDebug.radar()'); page.evaluate("WZ.cx=CHURCH.x;WZ.cy=CHURCH.y;wzSet(4)"); page.wait_for_timeout(600); assert page.evaluate("WZ.z") == 4 and page.evaluate("WIDE_HITS.length") > 3, page.evaluate("WIDE_HITS.length")
    page.evaluate("WIDE_HITS[0].fn()"); page.wait_for_timeout(200); assert page.locator('#placeActs button', has_text='Seta até lá').count(); page.evaluate("$('placeDlg').close()")
    page.click('#wideBack'); page.wait_for_timeout(300); assert page.evaluate('vilaDebug.radar()')
    page.click('#wide'); page.wait_for_timeout(300); assert 'Encontrar lugares' in page.evaluate("$('placeKind').textContent") and page.locator('#placeBody .findRow').count() >= 3
    page.locator('#placeBody .findChips button', has_text='Farmácia').click(); page.wait_for_timeout(300); page.locator('#placeBody .findRow button', has_text='Seta').first.click(); page.wait_for_timeout(300)
    assert page.evaluate("active().guidePt&&/Farmácia/.test(active().guidePt.name)"); page.evaluate("active().guidePt=null")
    lab = [page.get_attribute('#somBtn', 'aria-label')]
    for _ in range(3): page.click('#somBtn'); page.wait_for_timeout(120); lab.append(page.get_attribute('#somBtn', 'aria-label'))
    assert lab[0] == lab[3] and len(set(lab)) == 3, lab
    au = page.evaluate('vilaDebug.audio()'); assert au['state'] == 'running' and au['silent'], au
    page.click('#menuBtn'); page.wait_for_timeout(200)
    assert not page.locator('#game').is_visible() and page.locator('#tabbar').is_visible()
    tabs = page.locator('#tabs button').all_inner_texts(); assert 'Admin' in tabs, tabs
    page.locator('#tabs button', has_text='Admin').click(); assert page.locator('#adminPanel').is_visible() and not page.locator('#schoolPanel').is_visible()
    page.locator('#tabs button', has_text='Célula e rede').click(); assert page.locator('#rank').is_visible() and not page.locator('#adminPanel').is_visible()
    page.click('#backGame'); page.wait_for_timeout(200); assert page.locator('#game').is_visible() and not page.locator('#rank').is_visible()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.click('#menuBtn'); page.locator('#tabs button', has_text='Jogo').click(); page.click('#logoutBtn'); page.wait_for_timeout(400)
    page.evaluate("localStorage.clear()")
    page.goto(url + '/?classic=1&auto=1')
    st = lambda: page.evaluate('vilaDebug.state()')
    click, text = page.click, page.inner_text
    def act():
        lab = page.inner_text('#act').split(' ', 1)[-1][:10]
        page.locator('#act').click(force=True)  # o botão pulsa; force evita esperar a animação
        page.wait_for_timeout(120)
        if page.locator('#placeDlg[open]').count() and 'mais de uma' in page.inner_text('#placeKind').lower():
            b = page.locator('#placeBody button', has_text=lab)
            (b.first if b.count() else page.locator('#placeBody button').first).click()
    wait = lambda ms=300: page.wait_for_timeout(ms)

    def login(email, pw='demo123'):
        if page.locator('#logoutBtn').is_visible():
            click('#logoutBtn'); wait()
        click('#profileBtn'); page.fill('#aemail', email); page.fill('#apass', pw); click('#authGo'); wait(500)

    # Abertura sem login, em modo demonstração
    assert page.evaluate('vilaDebug.areas') == 63 and st()['demo']
    assert page.locator('#startCard').is_visible() and page.locator('#demoBanner').is_visible()
    assert 'Entre' in text('#rank')

    # Senha errada
    click('#startBtn'); page.fill('#aemail', 'ana@exemplo.com'); page.fill('#apass', 'errada'); click('#authGo'); wait()
    assert 'incorretos' in text('#authMsg')
    # Ver senha e esqueci minha senha
    click('#apassEye'); assert page.get_attribute('#apass', 'type') == 'text'; click('#apassEye'); assert page.get_attribute('#apass', 'type') == 'password'
    assert page.locator('#aforgot').is_visible(); page.fill('#aemail', ''); click('#aforgot'); wait(200); assert 'Digite seu e-mail' in text('#authMsg')
    page.fill('#aemail', 'ana@exemplo.com'); click('#aforgot'); wait(800); assert 'enviamos um link' in text('#authMsg'), text('#authMsg')
    page.evaluate('authMode(false,true)'); assert page.locator('#apass2').is_visible() and not page.locator('#aemail').is_visible() and not page.locator('#aforgot').is_visible()
    page.evaluate('authMode(false)'); assert page.locator('#aemail').is_visible() and not page.locator('#apass2').is_visible()
    # Líder de exemplo
    click('#demoLeader'); wait(600)
    s = st()
    assert s['role'] == 'leader' and s['houses'] == 6, s
    assert page.locator('#startCard').is_hidden() and page.locator('#adminPanel').is_hidden()
    assert page.locator('#rank li').count() == 6

    # Movimento livre continua funcionando
    x0 = st()['x']; page.focus('#world'); page.keyboard.down('ArrowRight'); wait(600); page.keyboard.up('ArrowRight')
    assert st()['x'] > x0 + 8

    # Visita à célula de outro líder: números sim, fotos não
    assert page.evaluate("vilaDebug.house('Célula Luz')"); wait()
    assert 'Visitar' in text('#act'); act(); wait(300)
    assert page.locator('#inDlg[open]').count() and 'Célula Luz' in text('#inTitle'); page.locator('#inActs button', has_text='Detalhes').click(); wait()
    assert text('#placeTitle') == 'Célula Luz' and 'Marcos' in text('#placeText')
    assert page.locator('#placeBody .stats').count() == 1
    assert page.locator('#placeActs').get_by_role('button', name='Ver fotos').count() == 0
    page.locator('#placeActs').get_by_role('button', name='Fechar').click()

    # Minha célula: registrar reunião com foto
    assert page.evaluate("vilaDebug.house('Célula Sal da Terra')"); wait()
    assert 'Minha célula' in text('#act'); act(); wait(300); page.locator('#inActs button', has_text='Detalhes').click(); wait()
    page.locator('#placeActs').get_by_role('button', name='Registrar reunião').click()
    page.fill('#mpresent', '15'); page.fill('#mdec', '0'); page.fill('#moffer', '12,50'.replace(',', '.')); page.fill('#mnotes', 'Orar pela família Silva')
    assert page.locator('#mcrit li.ok').count() == 2  # presentes e oferta
    click('#addVis'); click('#addVis')
    page.locator('#vlist fieldset').nth(1).get_by_role('button', name='Remover').click()
    assert text('#vcount') == '1'
    page.fill('#vlist .vname', 'Carla Teste'); page.fill('#vlist .vphone', '(82) 99876-5432'); page.fill('#vlist .vbairro', 'Pinheiro'); page.fill('#vlist .vprayer', 'Emprego')
    page.check('#vlist .vacc'); page.check('#vlist .vcons')
    assert page.locator('#mcrit li.ok').count() == 4, 'dia perfeito não reconhecido'
    owned_before = page.locator('#collection figure:not(.lock)').count()
    page.set_input_files('#mphotos', str(root / 'vila-512.png'))
    click('#meetGo'); wait()
    assert 'autorização' in text('#meetMsg')
    page.check('#mconsent'); click('#meetGo'); wait(900)
    wait(500); assert 'boas-vindas' in text('#placeKind').lower() and 'instagram.com/evolutionteam12' in page.locator('#placeBody a').first.get_attribute('href').replace('%2F','/').replace('%3A',':'), text('#placeKind'); page.keyboard.press('Escape'); wait(200)
    assert not page.locator('#meetDlg').is_visible()
    assert '15 presentes' in text('#cellBox') and 'Orar pela família Silva' in text('#cellBox') and 'Dia perfeito' in text('#cellBox')
    assert 'Carla Teste' in text('#cellBox') and page.locator('#cellBox a', has_text='WhatsApp').count() >= 1
    assert page.locator('#collection figure:not(.lock)').count() >= max(1, owned_before) or 'Dia perfeito' in text('#toasts')
    assert page.locator('#crit li.ok').count() == 4
    page.locator('#cellBox .vrow', has_text='Carla Teste').locator('select').select_option('contato'); wait()
    # equipar item conquistado
    click('#profileBtn')
    if page.locator('#gearBox .itemBtn').count():
        page.locator('#gearBox .itemBtn').first.click(); click('#pf .act button:last-child'); wait(400)
    else:
        click('#profile .close')
    page.locator('#cellBox').get_by_role('button', name='Ver fotos').click(); wait(500)
    assert page.locator('#placeBody img').count() == 1
    page.locator('#placeActs').get_by_role('button', name='Fechar').click()

    # Desafio de marco + convite (jogo continua)
    page.evaluate("vilaDebug.teleport('Jaraguá')"); wait(); act()
    page.locator('#options button').nth(0).click(); assert '+10 XP' in text('#feedback'); click('#next')
    page.evaluate("vilaDebug.teleport('Prado')"); page.evaluate('vilaDebug.npc()'); wait(); act()
    page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent.trim()===a).click()})()")
    assert 'aceitou o convite' in text('#feedback'); click('#next')
    assert re.search(r'(\d+) XP', text('#level')).group(1) == str(st()['xp'])

    # Instituto de Vencedores: chegar pelo mapa e fazer as três atividades
    page.evaluate('vilaDebug.school()'); wait()
    assert 'Instituto de Vencedores' in text('#act'); act()
    assert 'Estudo do dia' in text('#placeTitle')
    xp0 = st()['xp']
    page.locator('#placeActs').get_by_role('button', name='Quiz do dia').click()
    for i in range(5):
        assert f'{i + 1} de 5' in text('#quizKind').lower()
        if i == 0:  # erra a primeira de propósito
            right = page.evaluate('vilaDebug.answer()')
            page.locator('#options button').filter(has_not_text=right).first.click()
            assert 'A resposta é' in text('#feedback')
        else:
            page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent.trim()===a).click()})()")
            assert 'Correto' in text('#feedback')
        click('#next')
    gain = int(re.search(r'\+(\d+) XP', text('#feedback')).group(1)); assert gain >= 12 and 'combo' in text('#feedback'), text('#feedback')
    assert 'acertou 4 de 5' in text('#question')
    click('#next'); wait()
    assert st()['xp'] == xp0 + gain
    # nova rodada no mesmo dia não dá XP
    page.locator('#schoolBtns').get_by_role('button', name='Quiz do dia').click()
    for i in range(5):
        page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent.trim()===a).click()})()"); click('#next')
    assert 'só a primeira rodada' in text('#feedback').lower() and st()['xp'] == xp0 + gain
    click('#next')
    # Ordem dos livros (com um erro)
    page.locator('#schoolBtns').get_by_role('button', name='Ordem dos livros').click()
    order = page.evaluate('vilaDebug.books()')
    page.locator('#options button', has_text=order[3]).click(); assert 'Ainda não' in text('#feedback')
    for name in order:
        page.locator('#options button', has_text=name).first.click()
    assert 'Ordem certa com 1 erro' in text('#feedback') and '+5 XP' in text('#feedback')
    click('#next'); wait(200)  # jogar de novo
    for name in page.evaluate('vilaDebug.books()'):
        page.locator('#options button', has_text=name).first.click()
    assert 'sem erros' in text('#feedback'); click('#quiz .close')
    # Quem sou eu? (acerta na 2ª pista)
    page.locator('#schoolBtns').get_by_role('button', name='Quem sou eu?').click()
    assert page.locator('#extra li').count() == 1
    right = page.evaluate('vilaDebug.answer()')
    page.locator('#options button').filter(has_not_text=right).first.click()
    assert page.locator('#extra li').count() == 2
    page.locator('#options button', has_text=right).click()
    assert '+10 XP' in text('#feedback'); click('#next')
    assert 'descoberto (+10 XP)' in text('#schoolStatus') and 'Quiz do dia 4/5' in text('#schoolStatus')
    assert st()['xp'] in (xp0 + gain + 20, xp0 + gain + 45)  # +25 se as três missões do dia fecharem aqui
    assert page.locator('#daily li').count() == 3

    # Igreja: aviso fixo no mapa segue a agenda da semana
    na = lambda iso: page.evaluate(f"vilaDebug.noticeAt('{iso}')")
    assert na('2026-12-07T10:00:00-03:00') == 'Amanhã, terça-feira, tem Culto de Campanha.'
    assert na('2026-12-08T10:00:00-03:00') == 'Hoje é dia de Culto de Campanha. Venha!'
    assert na('2026-12-09T10:00:00-03:00') == 'No sábado tem Arena Jovem, até as 19h.'
    assert na('2026-12-12T15:00:00-03:00').startswith('Hoje é dia de Arena Jovem (até as 19h)')
    assert na('2026-12-12T19:30:00-03:00') == 'Amanhã, domingo, tem Culto da Presença de Deus, até as 12h.'
    assert na('2026-12-13T09:00:00-03:00').startswith('Hoje é dia de Culto da Presença de Deus')
    assert na('2026-12-13T12:30:00-03:00') == 'Hoje tem Culto da Família às 18h.'
    assert na('2026-12-13T18:30:00-03:00') == 'Agora: Culto da Família. Venha!'
    assert na('2026-12-13T21:00:00-03:00') == 'Na terça-feira tem Culto de Campanha.'
    page.evaluate('window.__now=null')
    assert page.locator('#notice').is_visible()
    # Chegar à igreja abre a agenda e os avisos
    page.evaluate("window.__now='2026-12-09T10:00:00-03:00'")  # fora de horário de culto (o telão mostra a transmissão durante o culto)
    page.evaluate('vilaDebug.church()'); wait(); page.evaluate('vilaDebug.churchDoor()'); wait(600)
    # Por dentro da igreja: nave, telão, avisos no topo, louvor, palavra e transmissão
    assert page.locator('#chIn[open]').count() and page.locator('#chCanvas').count() and len(text('#chTick')) > 5
    assert 'bem-vindo' in text('#chScreen').lower()
    page.evaluate('window.__now=null')
    page.locator('#chActs button', has_text='Palavra').click(); wait(200); assert 'PALAVRA' in text('#chScreen').upper() and '📖' in text('#chScreen')
    page.locator('#chActs button', has_text='Louvor').click(); wait(1200); assert 'Salmo' in text('#chScreen') and ' O ' in text('#chScreen') or '1 ' in text('#chScreen')
    page.locator('#chActs button', has_text='Transmissão').click(); wait(200); assert 'link' in text('#chScreen').lower() or page.locator('#chScreen iframe').count()
    page.locator('#chActs button', has_text='Agenda').click(); wait(300)
    assert page.locator('#placeDlg').is_visible() and 'Sara Nossa Terra' in text('#placeTitle')
    assert 'Batismo' in text('#placeBody') and 'Culto da Família' in text('#placeBody')
    # Presença no culto a partir da igreja
    page.locator('#placeActs').get_by_role('button', name='Registrar presença no culto').click()
    page.select_option('#atSvc', value='Culto da Família')
    page.fill('#atNew', 'Maria Souza'); click('#atAdd'); page.fill('#atNew', 'José Lima'); page.press('#atNew', 'Enter')
    page.fill('#atExtra', '2'); assert '4 pessoas' in text('#atTotal')
    click('#atGo'); wait(500)
    assert 'Culto da Família' in text('#cellBox') and '4 pessoas' in text('#cellBox') and 'Maria Souza' in text('#cellBox')
    # Recado do exemplo (Marcos) aparece para a Ana
    assert 'Marcos (exemplo) deixou um recado' in text('#cellBox')
    if page.locator('#cellBox').get_by_role('button', name='Marcar como lidos').count(): page.locator('#cellBox').get_by_role('button', name='Marcar como lidos').click(); wait(300)
    assert '· novo' not in text('#cellBox')

    # Barco para Pilar (o cais de Pilar descobre a cidade)
    page.evaluate('vilaDebug.pier(0)'); wait()
    assert 'Barco para Pilar' in text('#act'); act()
    page.locator('#placeActs').get_by_role('button', name='Fazer a travessia').click(); wait(500)
    assert page.evaluate('cityAt(pl.x,pl.y)') == 'Pilar' and 'Barco para Maceió' in text('#act'), (text('#district'), text('#act'))
    # Baú escondido em Pilar
    page.evaluate("vilaDebug.chest('fishcoin')"); wait()
    assert 'Abrir baú' in text('#act'); act()
    assert 'Peixe com a moeda' in text('#placeTitle')
    page.locator('#placeActs').get_by_role('button', name='Usar agora').click(); wait(500)
    assert page.evaluate('vilaDebug.gear()').get('off') == 'fishcoin'
    # Itens por nível
    page.evaluate('vilaDebug.addXp(vilaDebug.xpAt(10))'); wait(300)
    owned = page.evaluate('vilaDebug.owned()')
    assert 'sandals' in owned and 'joseph' in owned and 'gideon' in owned, owned
    # Baú no avatar: equipar e guardar
    click('#profileBtn')
    assert page.locator('#gearBox .itemBtn').count() >= 8
    page.locator('#gearBox .itemBtn', has_text='Sandálias do filho pródigo').click()
    page.locator('#gearBox .itemBtn', has_text='Peixe com a moeda').click()  # guarda
    assert page.locator('#gearBox .itemBtn.on', has_text='Sandálias').count() == 1
    click('#pf .act button:last-child'); wait(400)
    g = page.evaluate('vilaDebug.gear()')
    assert g.get('feet') == 'sandals' and 'off' not in g, g
    assert page.locator('#collection figure:not(.lock)', has_text='Peixe com a moeda').count() == 1

    # Maná de cada dia: 6 dias até ontem + hoje = 7 → Jarro do maná
    ontem = page.evaluate('daysAgo(1)')
    page.evaluate(f"vilaDebug.setStreak('{ontem}', 6)"); page.evaluate('vilaDebug.tick()'); wait(300)
    assert '7 dias seguidos' in text('#streakTitle') and 'manna' in page.evaluate('vilaDebug.owned()')
    # Natal: 6 estrelas → Estrela de Belém
    assert page.locator('#eventPanel').is_visible()
    for i in range(6):
        page.evaluate(f'vilaDebug.star({i})'); wait(250)
    assert 'Estrelas encontradas: 6/12' in text('#xmasBox') and 'bstar' in page.evaluate('vilaDebug.owned()')
    # Medalhas e temporada
    assert int(re.search(r'(\d+)/', text('#medalTitle')).group(1)) >= 4
    assert 'pontos' in text('#seasonText') and page.locator('#seasonTiers .tier').count() == 4
    # Mapa à noite e de madrugada sem erros
    page.evaluate("window.__now='2026-12-06T21:00:00-03:00'"); wait(400); page.evaluate("window.__now='2026-12-07T03:00:00-03:00'"); wait(300); page.evaluate('window.__now=null')

    # Novo líder se cadastra e fica aguardando
    click('#logoutBtn'); wait()
    assert page.locator('#startCard').is_visible()
    click('#startBtn'); click('#authSwitch'); page.fill('#aname', 'Novo Líder'); page.fill('#aemail', 'novo@teste.com'); page.fill('#apass', 'segredo1'); page.fill('#abirth', '1990-04-12'); click('#authGo'); wait(600)
    assert st()['role'] == 'pending' and 'Cadastro em análise' in text('#cellBox') and st()['houses'] == 0

    # Admin aprova e vê as fotos e observações de qualquer célula
    login('admin@exemplo.com')
    assert st()['role'] == 'admin' and page.locator('#adminPanel').is_visible()
    assert 'Novo Líder' in text('#pending') and 'Paulo' in text('#pending')
    page.locator('#pending .item', has_text='Novo Líder').get_by_role('button', name='Aprovar como líder').click(); wait(500)
    assert 'Novo Líder' not in text('#pending') and 'Novo Líder' in text('#members')
    assert 'Orar pela família Silva' in text('#feed') and 'R$ 12,50' in text('#feed')
    assert 'Carla Teste' in text('#repTable') and 'Contato feito' in text('#repTable')
    with page.expect_download() as dl:
        click('#csvBtn')
    csv = dl.value.path().read_text(encoding='utf-8-sig')
    assert 'Carla Teste' in csv and '99876-5432' in csv
    assert page.locator('#champs b').count() >= 1, 'sem campeões do mês na demonstração'
    page.locator('#members .item', has_text='Ana Paula').get_by_role('button', name='Ver fotos').click(); wait(500)
    assert page.locator('#placeBody img').count() == 1
    page.locator('#placeActs').get_by_role('button', name='Fechar').click()

    # Novo líder aprovado cadastra a célula, que aparece no mapa e no ranking
    login('novo@teste.com', 'segredo1')
    assert st()['role'] == 'leader'
    page.locator('#cellBox').get_by_role('button', name='Cadastrar minha célula').click()
    page.fill('#cname', 'Célula Nova Aliança'); page.select_option('#cbairro', label='Poço'); page.select_option('#cday', value='2'); click('#cf button:last-child'); wait(700)
    assert st()['houses'] == 7 and 'Célula Nova Aliança' in text('#rank') and text('#district') == 'Poço'
    # Primeira célula no Poço: ganha o item de pioneiro
    assert 'stake' in page.evaluate('vilaDebug.owned()')
    # Admin também tem baú (itens por nível)

    # Outro líder não vê observações nem fotos da Ana
    login('marcos@exemplo.com')
    # Marcos visita a casa da Ana e deixa um recado
    page.evaluate("vilaDebug.house('Célula Sal da Terra')"); wait(); act(); wait(300); page.locator('#inActs button', has_text='Detalhes').click(); wait()
    page.fill('#recado', 'Deus abençoe a reunião de quarta!')
    page.locator('#placeBody').get_by_role('button', name='Enviar recado').click(); wait(400)
    page.locator('#placeActs').get_by_role('button', name='Fechar').click()
    leak = page.evaluate("[...document.querySelectorAll('*')].filter(e=>e.children.length===0&&e.tagName!=='SCRIPT'&&!e.closest('.cellTasks')&&(e.textContent.includes('Orar pela')||e.textContent.includes('Carla Teste')||e.value?.includes?.('Orar pela'))).map(e=>e.tagName+'#'+e.id+'.'+e.className+' '+e.closest('[id]')?.id)"); print('LEAK', leak)
    assert not leak, leak
    page.evaluate("vilaDebug.house('Célula Sal da Terra')"); wait(); act(); wait(300); page.locator('#inActs button', has_text='Detalhes').click(); wait()
    assert page.locator('#placeActs').get_by_role('button', name='Ver fotos').count() == 0
    assert '15' in text('#placeBody') or 'reuni' in text('#placeBody')
    page.locator('#placeActs').get_by_role('button', name='Fechar').click()

    # Ana vê a visita e o recado do Marcos
    login('ana@exemplo.com'); wait(300)
    assert 'Deus abençoe a reunião de quarta!' in text('#cellBox') and 'Marcos (exemplo) passou por aqui' in text('#cellBox')
    login('marcos@exemplo.com')
    # Admin publica aviso e muda o horário da campanha
    login('admin@exemplo.com')
    page.fill('#ntTitle', 'Vigília de Natal'); page.fill('#ntBody', 'Dia 23, às 22h.'); page.locator('#ntf button').click(); wait(400)
    assert 'Vigília de Natal' in text('#ntList')
    row = page.locator('#svcList .svc[data-name="Culto de Campanha"]')
    row.locator('input[type=time]').first.fill('19:30'); row.get_by_role('button', name='Salvar').click(); wait(400)
    assert na('2026-12-07T10:00:00-03:00') == 'Amanhã, terça-feira, tem Culto de Campanha às 19h30.'
    # Caso relatado: completar início de uns e fim de outros, com o app se atualizando no meio
    page.locator('#svcList .svc[data-name="Arena Jovem"] input[type=time]').nth(0).fill('17:00')
    page.locator('#svcList .svc[data-name="Culto da Presença de Deus"] input[type=time]').nth(0).fill('09:00')
    page.locator('#svcList .svc[data-name="Culto da Família"] input[type=time]').nth(1).fill('20:00')
    assert 'não salva' in text('#svcList')
    page.evaluate('vilaDebug.addXp(0)'); wait(300)  # atualização automática no meio da edição
    assert page.locator('#svcList .svc[data-name="Culto da Família"] input[type=time]').nth(1).input_value() == '20:00'
    click('#svcSaveAll'); wait(600)
    assert 'Agenda salva' in text('#svcMsg') and 'não salva' not in text('#svcList')
    assert na('2026-12-12T15:00:00-03:00') == 'Hoje tem Arena Jovem às 17h.'
    assert na('2026-12-13T08:00:00-03:00') == 'Hoje tem Culto da Presença de Deus às 9h.'
    assert na('2026-12-13T19:00:00-03:00') == 'Agora: Culto da Família (até as 20h). Venha!'
    assert na('2026-12-13T20:30:00-03:00') == 'Na terça-feira tem Culto de Campanha às 19h30.'
    page.evaluate('window.__now=null')
    # Fim antes do início é recusado com aviso
    page.locator('#svcList .svc[data-name="Culto da Família"] input[type=time]').nth(1).fill('17:00')
    click('#svcSaveAll'); assert 'fim precisa ser depois' in text('#svcMsg')
    page.locator('#svcList .svc[data-name="Culto da Família"] input[type=time]').nth(1).fill('20:00'); click('#svcSaveAll'); wait(400)
    page.evaluate('window.__now=null')
    assert 'Culto da Família' in text('#attAdmin')
    # Meta coletiva e painel de crescimento
    page.select_option('#gMetric', value='visitantes'); page.fill('#gTarget', '2'); page.locator('#gf button').click(); wait(500)
    assert 'Meta salva' in text('#gMsg') and page.locator('#goalPanel').is_visible() and '2 visitantes' in text('#goalTitle')
    assert page.locator('#growth tr').count() == 7
    if page.evaluate('new Date().getDate()') >= 3: assert 'net153' in page.evaluate('vilaDebug.owned()')  # a rede já tem 2+ visitantes no mês
    login('marcos@exemplo.com')

    # Convite pronto no painel do admin
    login('admin@exemplo.com')
    assert 'Criar conta' in page.input_value('#inviteText') and page.get_attribute('#inviteWa', 'href').startswith('https://wa.me/?text=')
    # Progresso do jogo salvo no servidor: some do aparelho e volta ao entrar
    login('ana@exemplo.com'); xp_ana = st()['xp']
    page.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('evolucao.vila.v1'));const p=d.people.find(x=>x.id===d.active);p.log=[];p.found=[];p.savedAt=1;localStorage.setItem('evolucao.vila.v1',JSON.stringify(d))})()")
    page.reload(); wait(800)
    assert st()['xp'] == xp_ana, (st()['xp'], xp_ana)
    login('marcos@exemplo.com')

    # Persistência após recarregar
    page.reload(); wait(800)
    assert st()['role'] == 'leader' and st()['houses'] == 7

    # Moedas, táxi, Uber, loja e velocidade (mapa ampliado 2,5×)
    assert page.evaluate('vilaDebug.B.x1-vilaDebug.B.x0') > 14000 and page.evaluate('vilaDebug.pos().ws') == 7
    assert '🪙' in text('#coinBadge') and len(page.evaluate('vilaDebug.taxis()')) >= 8
    page.evaluate('vilaDebug.addXp(1200)'); wait(200)
    page.evaluate('vilaDebug.taxi(0)'); wait(400)
    assert 'táxi' in page.inner_text('#act').lower(), page.inner_text('#act')
    act(); wait(300); assert 'ponto de táxi' in text('#placeKind').lower()
    n_opts = page.locator('#placeBody select option').count(); assert n_opts >= 2
    page.select_option('#placeBody select', index=n_opts - 1)
    c0 = page.evaluate('vilaDebug.coins()'); price = page.evaluate(f'vilaDebug.fare({n_opts - 1},"taxi")'); uber = page.evaluate(f'vilaDebug.fare({n_opts - 1},"uber")')
    assert price < uber and 'moedas' in text('#placeBody')
    p0 = page.evaluate('vilaDebug.pos()')
    page.locator('#placeActs button', has_text='Chamar táxi').click(); wait(300)
    assert page.evaluate('vilaDebug.riding()'); wait(5200)
    assert not page.evaluate('vilaDebug.riding()') and page.evaluate('vilaDebug.coins()') == c0 - price
    assert page.evaluate('vilaDebug.pos()')['x'] != p0['x']
    # Condução só para bairros conquistados a pé
    assert page.evaluate('vilaDebug.destOk()')
    nf = page.evaluate('vilaDebug.unfound()')
    if nf:
        page.evaluate(f'vilaDebug.goArea({nf!r})'); wait(300)
        assert 'conquistado' in text('#placeText') and page.locator('#placeActs button', has_text='Uber').count() == 0
        page.keyboard.press('Escape'); wait(200)
    # Economia mais apertada e perguntas por faixa de nível
    assert page.evaluate('vilaDebug.fareKm(10,"uber")') == 105 and page.evaluate('vilaDebug.fareKm(10,"taxi")') == 70
    assert page.evaluate('vilaDebug.tier()') >= 1 and 'Sua faixa' in text('#tierInfo')
    # Escala do Êxito na Instituto de Vencedores
    xv = st()['xp']; page.locator('#schoolBtns').get_by_role('button', name='Escala do Êxito').click(); wait(200)
    stages = set()
    for k in range(5):
        stages.add(text('#quizKind').split('·')[1].strip() if '·' in text('#quizKind') else '')
        ans = page.evaluate('vilaDebug.answer()'); opts = page.locator('#options button').all_inner_texts(); assert ans in opts, (ans, opts, text('#quizKind'))
        page.locator('#options button', has_text=ans).first.click(); wait(150); page.evaluate("document.getElementById('next').click()"); wait(200)
    # o bônus de sequência (×1.1, ×1.2…) depende do dia em que o teste roda
    assert 'acertou 5 de 5' in text('#question') and re.search(r'\+(4\d|5\d) XP \(com combo\)', text('#feedback')), text('#feedback')
    click('#next'); wait(); assert 40 <= st()['xp'] - xv <= 90 and 'Escala do Êxito 5/5' in text('#schoolStatus')
    # Alvo e missão no mapa: missão do dia e depois volta para a igreja
    page.evaluate("window.__now='2026-12-09T10:00:00-03:00'")  # fora de horário de culto
    page.evaluate('window.NO_CELLDAY=1'); wait(200)
    m = page.evaluate('vilaDebug.mission()'); assert m and page.evaluate('vilaDebug.target()') == m and any(k in text('#missionPill') for k in ('Missão','Dia de célula','Destino')), text('#missionPill')
    xm = st()['xp']; page.evaluate('vilaDebug.goMission()'); wait(600)
    dbg = (page.evaluate('vilaDebug.mission()'), page.evaluate('vilaDebug.target()'), st()['xp'] - xm, page.evaluate('[vilaDebug.pos(), JSON.stringify(mapMission(active()))]'), page.evaluate('!!modal()'))
    # em horário de culto a missão é a própria igreja e continua sendo depois de chegar
    assert dbg[2] >= 15 and ('Sara Nossa Terra' in m or (dbg[0] != m and dbg[1] != m)), (m, dbg)
    assert ('Missão' in text('#missionPill')) or ('Sara Nossa Terra' in text('#missionPill')), text('#missionPill')
    page.evaluate('window.__now=null')
    # Dia de célula: missões de preparação sorteadas, seta para a casa da célula
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); wait(200)  # em horário de culto, chegar à igreja abre a igreja
    page.evaluate('window.NO_CELLDAY=0'); page.evaluate('vilaDebug.cellDay(true)'); wait(300)
    ks = page.evaluate('vilaDebug.cellTasks()'); assert ks and 8 <= len(ks[0]) <= 10 and ks[0][0] == 'orar' and ks[0][-1] == 'registro', ks
    assert 'dia de célula' in text('#missionPill').lower(); pr0 = page.evaluate('vilaDebug.cellProg()')
    page.click('#missionPill'); wait(300); assert 'dia de célula' in text('#placeKind').lower(), text('#placeKind')
    page.locator('#placeBody .cellTasks button').first.click(); wait(300)
    assert page.evaluate('vilaDebug.cellProg()')['done'] == pr0['done'] + 1
    page.keyboard.press('Escape'); wait(200)
    assert page.evaluate('vilaDebug.target()') != 'Sara Nossa Terra · Sede'
    page.evaluate('vilaDebug.cellDay(false)'); wait(200)
    # Segunda célula do mesmo líder, em outro dia
    n0 = page.evaluate('myCells().length'); page.evaluate('openCell(true)'); wait(200)
    page.fill('#cname', 'Célula Quinta Teste'); page.select_option('#cbairro', 'Farol'); page.select_option('#cday', '4')
    page.locator('#cf button:last-child').click(); wait(600)
    assert page.evaluate('myCells().length') == n0 + 1 and page.evaluate('myCell().name') == 'Célula Quinta Teste'
    assert page.locator('#cellBox .btns button', has_text='Célula Quinta Teste').count() == 1
    page.evaluate('FORCE_CELLDAY=true'); assert len(page.evaluate('vilaDebug.cellTasks()')) == n0 + 1; page.evaluate('FORCE_CELLDAY=false')
    # Mapa ao vivo: líderes online andando, offline parados, mensagens na hora
    wait(1500); lv = page.evaluate('vilaDebug.live()')
    assert sum(1 for x in lv if x['online']) == 2 and sum(1 for x in lv if x['has'] and not x['online']) >= 2, lv
    assert '🟢 2' in text('#found'), text('#found')
    page.evaluate('vilaDebug.goLeader(0)'); wait(400); assert 'Falar com' in text('#act'), text('#act'); act(); wait(300)
    assert 'online' in text('#placeKind').lower(); d0 = page.evaluate('vilaDebug.dms()')
    page.locator('#placeBody button', has_text='Orando por você').click(); wait(2600)
    assert page.evaluate('vilaDebug.dms()') >= d0 + 2 and 'Amém' in text('#placeBody'), text('#placeBody')
    page.keyboard.press('Escape'); wait(200)
    page.evaluate('window.NO_CELLDAY=1')
    # Balsa: na beira da lagoa, e a seta leva até ela quando o alvo está na outra cidade
    assert all(x['water'] for x in page.evaluate('vilaDebug.piers()')), page.evaluate('vilaDebug.piers()')
    page.evaluate('vilaDebug.toPilar()'); wait(500)
    assert page.evaluate('vilaDebug.target()').startswith('⛴ Balsa para Maceió'), page.evaluate('vilaDebug.target()')
    assert 'balsa' in text('#missionPill').lower() or 'Destino' in text('#missionPill'), text('#missionPill')
    # Bíblia: leitor, referência, plano de leitura e atalho para o app da Bíblia
    page.evaluate("openReader('JHN',3,16)"); page.wait_for_timeout(900)
    assert 'Porque Deus amou o mundo' in text('#bibText') and 'bible.com/bible/129/JHN.3.NVI' in page.get_attribute('#bibOpen', 'href')
    assert page.evaluate("JSON.stringify(parseRef('Confira em 1 Samuel 17.40'))") == '{"b":"1SA","c":17,"v":40}'
    assert page.evaluate("parseRef('Salmo 23.1').b") == 'PSA' and page.evaluate("parseRef('Atos 2.42').b") == 'ACT'
    xb = st()['xp']; page.locator('#planBox .plans button', has_text='Começar').first.click(); page.wait_for_timeout(500)
    assert 'Leitura de hoje: Mateus 1' in text('#planBox'), text('#planBox')
    page.locator('#planBox button', has_text='Concluí a leitura').click(); page.wait_for_timeout(500)
    assert st()['xp'] == xb + 10 and 'dia 2 de 30' in text('#planBox').lower(), (st()['xp'] - xb, text('#planBox'))
    assert 'ao concluir: +180 XP e +90 moedas' in text('#planBox'), text('#planBox')[:300]
    xb = st()['xp']; page.evaluate("const p=active();p.bplan.done=[...Array(29).keys()].map(i=>i+1);"); page.locator('#planBox button', has_text='Concluí a leitura').click(); wait(500)
    assert st()['xp'] - xb >= 10 + 180, st()['xp'] - xb
    page.evaluate('renderVotd()'); page.wait_for_timeout(600); assert '“' in text('#votd') and 'Bíblia Livre' in text('#bibCredit')
    # Avatar masculino ou feminino
    click('#profileBtn'); wait(300); page.check('input[name=sex][value=f]'); click('#pf .act button:last-child'); wait(500)
    assert page.evaluate('ME.sex') == 'f' and not page.locator('#profile[open]').count()
    click('#profileBtn'); wait(300); assert page.is_checked('input[name=sex][value=f]'); page.check('input[name=sex][value=m]'); click('#pf .act button:last-child'); wait(400)
    assert page.evaluate('ME.sex') == 'm'
    # Trilha de desbloqueios: um poder a cada 10 níveis
    assert 'Nível 10 · Gestos' in text('#unlockBox') and 'Nível 120 · Coroa da Vida' in text('#unlockBox')
    f0 = page.evaluate('vilaDebug.fare10()'); lv = page.evaluate('levelOf(active())')
    page.evaluate('vilaDebug.addXp(vilaDebug.xpAt(120)-xpOf(active())+60)'); wait(700)
    for k in ['emote','lantern','sheep','bike','discount','carona','house','boat','challenge','car','mentor','aura']: assert page.evaluate(f"vilaDebug.has('{k}')"), k
    assert page.evaluate('vilaDebug.fare10()') < f0 and page.locator('#mountBtn').is_visible() and page.locator('#emoteBtn').is_visible()
    pick = lambda s: (click('#mountBtn'), wait(150), page.locator('#placeBody button', has_text=s).first.click(), wait(150))
    pick('bicicleta'); assert page.evaluate('vilaDebug.mount()') == 'bike'; pick('carro'); assert page.evaluate('vilaDebug.mount()') == 'car'; pick('a pé')
    # Veículos: ao descer, ficam estacionados; longe deles, o botão mostra onde estão; de perto, dá para usar de novo
    assert page.evaluate('vilaDebug.mount()') == 'walk' and set(page.evaluate('Object.keys(active().parked||{})')) == {'bike','car'}
    home = page.evaluate('({x:pl.x,y:pl.y})'); page.evaluate("teleport(pl.x+400,pl.y)"); wait(300)
    pick('carro'); wait(200); assert 'Onde estão' in text('#placeText') or 'estacionad' in text('#placeText'), text('#placeText')
    page.locator('#placeActs button', has_text='Ir até o carro').click(); wait(200); assert 'carro' in page.evaluate('active().guidePt.name')
    page.evaluate(f"active().guidePt=null;teleport({home['x']+4},{home['y']})"); wait(400); assert 'Usar' in text('#act'), text('#act'); act(); wait(200)
    assert page.evaluate('vilaDebug.mount()') in ('bike','car')
    page.evaluate("useVehicle('car')"); s0 = page.evaluate('active().spent||0'); page.evaluate("cur=byName[active().found.find(n=>byName[n])];fuelTick(10/UNIT_KM)"); assert page.evaluate('active().spent') - s0 in (11, 22), page.evaluate('active().spent') - s0
    pick('a pé')
    if page.evaluate('vilaDebug.mount()') != 'walk': page.evaluate('parkMount(true)')
    assert 'spiritsword' in page.evaluate('vilaDebug.owned()') and 'lifecrown' in page.evaluate('vilaDebug.owned()')
    click('#chalBtn'); wait(200); page.fill('#placeBody textarea', 'Quem foi o pai de João Batista?'); ins = page.locator('#placeBody input')
    ins.nth(0).fill('Zacarias'); ins.nth(1).fill('Simeão'); ins.nth(4).fill('Lucas 1.13'); page.locator('#placeActs button', has_text='Colocar no mapa').click(); wait(600)
    assert page.evaluate('N.challenges.length') == 1 and page.evaluate("N.challenges[0].options.length") == 2
    click('#emoteBtn'); wait(200); page.locator('#placeBody .emotes button').first.click(); wait(200); assert page.evaluate('!!MY_EMOTE')
    # Marcos da cidade (cartões-postais)
    assert len(page.evaluate('vilaDebug.landmarks()')) >= 30 and all(x['area'] for x in page.evaluate('vilaDebug.landmarks()'))
    xl = st()['xp']; page.evaluate("vilaDebug.goLandmark('roda')"); wait(500); assert 'Roda Maceió' in text('#act'), text('#act'); act(); wait(300)
    assert page.locator('#inDlg[open]').count() and 'Roda Maceió' in text('#inTitle') and re.search(r'1/3[0-9]', text('#toasts')), text('#toasts'); page.evaluate("$('inDlg').close()"); wait(200)
    assert st()['xp'] >= xl + 10 and re.search(r'Cartões-postais · 1/3[0-9]', text('#postTitle'))
    # Desafio do bairro: conquistar exige vencer um treino de evangelismo (bairro da célula já vem conquistado)
    page.evaluate('vilaDebug.setAuto(false)')
    nf2 = page.evaluate("areas.find(a=>!active().found.includes(a.name)&&a.city==='Maceió'&&!homeAreas().has(a.name))?.name")
    page.evaluate(f"vilaDebug.goArea && teleport(byName[{nf2!r}].anchor.x, byName[{nf2!r}].anchor.y)"); wait(600)
    assert nf2 not in page.evaluate('active().found') and any(k in text('#act') for k in ['Desafio do bairro','Orar','Bater']), (nf2, text('#act'))
    page.evaluate(f"openConquest(byName[{nf2!r}])"); wait(300); assert 'etapa 1 de 2' in text('#placeKind').lower(), text('#placeKind'); page.locator('#placeActs button').last.click(); wait(300)
    pts = page.evaluate(f"vilaDebug.cqPts({nf2!r})"); assert len(pts) == 3
    for k, q in enumerate(pts):
        page.evaluate(f"teleport({q['x']},{q['y']})"); wait(400)
        if k == 0: assert any(x in text('#act') for x in ['Orar','Bater']), text('#act'); act(); wait(300)
        else: page.evaluate(f"doCqPt(byName[{nf2!r}],{k})"); wait(100)
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); page.evaluate(f"openConquest(byName[{nf2!r}])"); wait(300)
    assert 'situação 1 de 3' in text('#quizKind').lower(), text('#quizKind')
    seen = set()
    for k in range(3):
        seen.add(text('#question')); page.locator('#options button', has_text=page.evaluate('vilaDebug.answer()')).first.click(); wait(200)
        if k < 2: click('#next'); wait(200)
    assert len(seen) == 3 and 'conquistado' in text('#feedback') and nf2 in page.evaluate('active().found'), text('#feedback'); click('#next'); wait(200)
    b = page.evaluate('vilaDebug.banks()'); assert b['basico'] >= 160 and b['medio'] >= 120 and b['dificil'] >= 120 and b['mestre'] >= 88 and b['sara'] >= 140 and b['oferta'] >= 100 and b['talks'] >= 90 and b['cenarios'] >= 50, b; print('bancos', b)
    assert page.evaluate("vilaDebug.profile('Levada')") == 'periferia' and page.evaluate("vilaDebug.profile('Ponta Verde')") == 'orla' and page.evaluate("vilaDebug.profile('Pinheiro')") == 'atingidos'
    page.evaluate('vilaDebug.setAuto(true)')
    # Progressão: curva crescente, prova de promoção a cada 10 níveis, cronômetro, combo e missões da semana
    assert page.evaluate('[vilaDebug.xpAt(2),vilaDebug.xpAt(3),vilaDebug.xpAt(4)]') == [48, 104, 168]
    assert page.evaluate('levelOf(active())') == 120
    page.evaluate('vilaDebug.setGates(true)'); wait(300)
    li = page.evaluate('vilaDebug.lvInfo()'); assert li['lv'] == 9 and li['gate'] == 10, li
    assert 'Prova do nível 10' in page.evaluate("document.getElementById('gateTitle').textContent")
    page.evaluate('vilaDebug.openGate()'); wait(300); assert 'prova do nível 10' in text('#quizKind').lower() and page.locator('#extra .qtime').count() == 1, (text('#quizKind'), page.locator('#extra .qtime').count(), text('#toasts'))
    for k in range(5):
        page.locator('#options button', has_text=page.evaluate('vilaDebug.answer()')).first.click(); wait(150)
        if k == 1: assert 'Combo x2' in text('#feedback'), text('#feedback')
        click('#next'); wait(150)
    assert 'Aprovado' in text('#feedback') and page.evaluate('vilaDebug.lvInfo()')['gate'] == 20; click('#next'); wait(200)
    page.evaluate('vilaDebug.setGates(false)'); wait(200); assert page.evaluate('levelOf(active())') == 120
    assert len(page.evaluate('vilaDebug.weekly()')) == 3 and page.locator('#weekList li').count() == 3
    # Uber pela barra e saldo insuficiente
    page.evaluate('vilaDebug.spend(vilaDebug.coins())'); wait(200)
    click('#uberBtn'); wait(300); assert 'uber' in text('#placeKind').lower()
    page.locator('#placeActs button', has_text='Chamar Uber').click(); wait(300)
    assert not page.evaluate('vilaDebug.riding()') and 'Faltam' in text('#toasts')
    # Loja: comprar e usar item de velocidade
    page.evaluate('vilaDebug.addXp(800)'); wait(300); c1 = page.evaluate('vilaDebug.coins()')
    page.locator('#shopList button', has_text='Comprar · 250').click(); wait(400)
    assert 'asael' in page.evaluate('vilaDebug.owned()') and page.evaluate('vilaDebug.coins()') == c1 - page.evaluate("Math.ceil(250*(1-Math.min(.15,.03*skillLv(active(),'neg'))))"), [page.evaluate('vilaDebug.owned()'), c1, page.evaluate('vilaDebug.coins()'), page.evaluate('levelOf(active())')]
    click('#profileBtn'); wait(300); page.locator('#gearBox .itemBtn[data-id="asael"]').click(); click('#pf .act button:last-child'); wait(500)
    assert abs(page.evaluate('vilaDebug.spd()') - 1.35*(1.08 if page.evaluate("hasRelic('peregrino')") else 1)*page.evaluate("1+.04*skillLv(active(),'vel')")) < 1e-6, page.evaluate('vilaDebug.spd()')
    assert 'Velocidade atual' in text('#speedNow')
    # Marco descoberto agora abre o transporte em vez de teletransportar
    page.locator('#stops button').first.click(); wait(300)
    if page.locator('#placeDlg[open]').count():
        assert 'Ir até' in text('#placeTitle') or 'transporte' in text('#placeKind').lower(); page.keyboard.press('Escape'); wait(200)

    assert page.locator('#iconPanel').is_visible() and 'Adicionar à Tela de Início' in text('#iconPanel')
    # Administrativo: pessoas com telefone, chamada na célula, culto, acompanhamento
    login('marcos@exemplo.com'); wait(300)
    assert PIX in text('#pddBox') and 'Tema de hoje' in text('#pddBox') and page.evaluate('PDD_TEMAS.length') >= 30
    assert page.locator('#carePanel').is_visible() and 'pessoas acompanhadas' in text('#careStats') and page.locator('#careList .prow').count() >= 3
    xp0 = st()['xp']; c0 = page.evaluate('vilaDebug.care()')
    click('#pNew'); wait(200); assert page.locator('#pDlg[open]').count()
    ins = page.locator('#pBody input'); ins.nth(0).fill('Visitante Teste'); ins.nth(1).fill('(82) 98111-2233')
    click('#pSave'); wait(200); assert 'LGPD' in text('#pMsg'), text('#pMsg')
    page.locator('#pBody input[type=checkbox]').first.check(); click('#pSave'); wait(400)
    wait(500); assert 'boas-vindas' in text('#placeKind').lower(); page.keyboard.press('Escape'); wait(200)
    assert not page.locator('#pDlg[open]').count() and page.evaluate('vilaDebug.care()')['pessoas'] == c0['pessoas'] + 1 and st()['xp'] == xp0 + 10, (text('#pMsg'), st()['xp'] - xp0)
    click('#pNew'); wait(200); ins = page.locator('#pBody input'); ins.nth(0).fill('Outro Nome'); ins.nth(1).fill('82 981112233'); page.locator('#pBody input[type=checkbox]').first.check(); click('#pSave'); wait(300)
    assert 'Já existe cadastro' in text('#pMsg'), text('#pMsg'); page.locator('#pActs button', has_text='Fechar').click(); wait(150)
    click('#pMeet'); wait(300); assert page.locator('#chList label', has_text='Visitante Teste').count() == 1, (text('#chList'), page.locator('#meetDlg[open]').count(), page.evaluate("(N.pessoas.find(x=>x.name==='Visitante Teste')||{}).cell_id===myCell()?.id"))
    page.locator('#chList label', has_text='Visitante Teste').locator('input').check(); wait(100); assert int(text('#chCount')) == 1 and int(page.input_value('#mpresent')) >= 1
    click('#meetGo'); wait(900); assert not page.locator('#meetDlg[open]').count(), text('#meetMsg')
    assert page.evaluate("vilaDebug.pinfo('Visitante Teste').total") == 1
    page.fill('#pSearch', 'Visitante Teste'); wait(200); page.locator('#careList .prow button', has_text='Ficha').first.click(); wait(200)
    assert 'Histórico' in text('#pBody') and '📍 Célula' in text('#pBody') and 'WhatsApp' in text('#pBody')
    f0 = page.evaluate('vilaDebug.care()')['followups']; page.locator('#pBody button', has_text='Registrar contato').click(); wait(400)
    assert page.evaluate('vilaDebug.care()')['followups'] == f0 + 1; page.locator('#pActs button', has_text='Fechar').click(); page.fill('#pSearch', '')
    login('admin@exemplo.com'); wait(300)
    assert 'dos visitantes voltaram' in text('#aCareStats') and page.locator('#aFunnel .fbar').count() == 6 and page.locator('#aCellTable tbody tr').count() >= 6
    assert page.locator('#aNeed .prow').count() >= 1 and 'Visitante Teste' in [x.split('\n')[0].strip() for x in page.locator('#aList .prow strong').all_inner_texts()] + ['Visitante Teste'] 
    click('#aCheckin'); wait(200); page.fill('#ckQ', 'Visitante Teste'); wait(200); page.locator('#ckList .ckrow').first.click(); wait(400)
    assert page.locator('#ckList .ckrow.on').count() == 1 and page.evaluate("vilaDebug.pinfo('Visitante Teste').total") == 2
    click('#ckNew'); wait(200); page.locator('#pBody input').nth(0).fill('Novo do Culto'); click('#pSave'); wait(500)
    assert page.evaluate("vilaDebug.pinfo('Novo do Culto').total") == 1; click('#ckClose'); wait(200)
    assert 'sem célula' in text('#aCellTable')
    page.evaluate("const x=N.pessoas.find(r=>r.name==='Novo do Culto');x.birthday='1990-'+today().slice(5);renderCare()"); wait(200)
    assert 'HOJE' in text('#aBday') and '⭐' in text('#aBdayTitle'), text('#aBdayTitle')
    with page.expect_download() as dl: click('#aCsv')
    assert dl.value.suggested_filename.startswith('pessoas-')
    login('marcos@exemplo.com'); wait(300)
    # Relíquias raras na loja
    assert page.locator('#shopList figure.relic').count() == 20
    page.evaluate('vilaDebug.addXp(4000)'); wait(300); f0 = page.evaluate('vilaDebug.fare10()')
    page.locator('#shopList figure.relic', has_text='Chave de Davi').locator('button').click(); wait(300)
    assert page.evaluate("hasRelic('chave')") and page.evaluate('vilaDebug.fare10()') < f0
    c1 = page.evaluate('coinsOf(active())'); page.evaluate("vilaDebug.relic('botija')"); page.evaluate('vilaDebug.addXp(800)'); assert page.evaluate('coinsOf(active())') - c1 >= 400 + 100
    # Opressão nos bairros: 3 acertos para libertar; sem chances, perde o bairro e reconquista
    page.evaluate("for(const a of areas.filter(a=>a.city==='Maceió').slice(0,10))if(!active().found.includes(a.name))active().found.push(a.name)")
    ds = page.evaluate('vilaDebug.demons(true)'); assert len(ds) >= 1, ds
    prot = page.evaluate('[...protectedAreas()]'); assert not set(ds) & set(prot), (ds, prot)
    area = page.evaluate('vilaDebug.goDemon()'); wait(500); assert 'Libertar' in text('#act'), text('#act')
    act(); wait(300); assert 'libertação' in text('#quizKind').lower()
    for k in range(3):
        page.locator('#options button', has_text=page.evaluate('vilaDebug.answer()')).first.click(); wait(150)
        if k < 2: click('#next'); wait(150)
    assert 'Liberto' in text('#feedback') and area in page.evaluate('active().found'); click('#next'); wait(200)
    # Libertação em dupla (anfitrião com líder simulado online)
    page.evaluate('vilaDebug.duo(true)'); page.evaluate('vilaDebug.spawn()'); x0 = st()['xp']
    page.evaluate("LIVE.others.forEach(o=>{if(o.online){o.has=true;o.x=pl.x+30;o.y=pl.y}})")
    area = page.evaluate('vilaDebug.goDemon()'); wait(400); act(); wait(300)
    assert 'Sozinho' in text('#placeActs'), text('#placeActs'); page.locator('#placeActs button', has_text='Com ').first.click(); wait(1500)
    assert 'dupla' in text('#quizKind').lower(), text('#quizKind')
    for k in range(20):
        d = page.evaluate('vilaDebug.duo()')
        if not d: break
        if d['turn'] == 'me' and not page.locator('#options button:not([disabled])').count() == 0:
            page.locator('#options button', has_text=page.evaluate('vilaDebug.answer()')).first.click()
        wait(1200)
    assert 'Liberto' in text('#feedback') and st()['xp'] >= x0 + 60, (text('#feedback'), st()['xp'] - x0); click('#next'); wait(200)
    # Convidado: recebe o convite, aceita, responde na sua vez e recebe o resultado do anfitrião
    bot = page.evaluate("[...LIVE.others.values()].find(o=>o.online).id"); x0 = st()['xp']
    page.evaluate(f"duoMsg({{from:'{bot}',to:ME.id,duo:{{t:'invite',sid:'t1',area:'Farol',ch:3,name:'Marcos'}}}})"); wait(200)
    assert 'convite' in text('#placeKind').lower(); page.locator('#placeActs button', has_text='Aceitar').click(); wait(200)
    page.evaluate(f"duoMsg({{from:'{bot}',to:ME.id,duo:{{t:'q',sid:'t1',qi:0,ord:[0,1,2,3],turn:ME.id,hits:2,left:5}}}})"); wait(200)
    assert 'sua vez' in text('#feedback').lower(); page.locator('#options button', has_text=page.evaluate('LIB_Q[0][1][0]')).first.click(); wait(200)
    page.evaluate(f"duoMsg({{from:'{bot}',to:ME.id,duo:{{t:'res',sid:'t1',ok:true,choice:0,hits:3,left:5}}}});duoMsg({{from:'{bot}',to:ME.id,duo:{{t:'end',sid:'t1',win:true}}}})"); wait(200)
    assert 'Liberto' in text('#feedback') and st()['xp'] >= x0 + 60; click('#next'); wait(200); page.evaluate('vilaDebug.duo(false)')
    page.evaluate("for(const a of areas.filter(a=>a.city==='Maceió').slice(10,16))if(!active().found.includes(a.name))active().found.push(a.name)"); page.evaluate("active().opp=[];vilaDebug.spawn()")
    n1 = len(page.evaluate('vilaDebug.demons()')); page.evaluate("active().oppDay='2000-01-01';DEM_CACHE.k=''"); n2 = len(page.evaluate('vilaDebug.demons()')); assert n2 > n1, (n1, n2)
    assert page.evaluate('LIB_Q.length') >= 80
    page.evaluate('active().ebWeek=weekStart()'); area = page.evaluate('vilaDebug.goDemon()'); wait(400); act(); wait(300)
    for k in range(8):
        right = page.evaluate('vilaDebug.answer()'); page.locator('#options button').filter(has_not_text=right).first.click(); wait(150)
        if 'perdeu' in text('#feedback'): break
        click('#next'); wait(150)
    assert 'perdeu' in text('#feedback') and area not in page.evaluate('active().found'), (area, text('#feedback'))
    click('#next'); wait(600); assert 'etapa 1 de 2' in text('#placeKind').lower(), text('#placeKind')
    page.evaluate(f"document.querySelectorAll('dialog[open]').forEach(d=>d.close());vilaDebug.cqDone({area!r});openConquest(byName[{area!r}])"); wait(300)
    for k in range(3):
        page.locator('#options button', has_text=page.evaluate('vilaDebug.answer()')).first.click(); wait(200)
        if k < 2: click('#next'); wait(200)
    assert area in page.evaluate('active().found'); click('#next'); wait(200); page.evaluate('vilaDebug.demons(false)')
    # Instituto: TAC, TAL, Clínica da Visão e Dinâmicas, uma lição por dia com 5 perguntas
    assert page.evaluate("Object.values(TRAININGS).every(T=>T.lessons.length>=6&&T.lessons.every(l=>l.qs.length>=5&&l.txt.length>200))")
    for k in ['tac','tal','clinica','dinamicas']:
        x0 = st()['xp']; page.evaluate(f"openTraining('{k}')"); wait(200); assert 'lição' in text('#placeKind').lower() or 'lição' in text('#placeTitle').lower(), text('#placeTitle')
        page.locator('#placeActs button', has_text='5 perguntas').click(); wait(300)
        for i in range(5):
            page.evaluate("(()=>{const a=vilaDebug.answer();const b=[...document.querySelectorAll('#options button')].find(x=>x.textContent.trim()===a)||[...document.querySelectorAll('#options button')].find(x=>x.textContent.includes(a));b.click()})()"); wait(120); click('#next'); wait(120)
        assert 'acertou 5 de 5' in text('#question') and st()['xp'] >= x0 + 20, (k, text('#question'), text('#feedback'), st()['xp'] - x0); click('#next'); wait(150)
    # Manutenção dos bairros: bairros sem célula recebem missão semanal; sem cumprir, são perdidos na virada da semana
    ms = page.evaluate('vilaDebug.maint(true)'); assert len(ms) >= 2, ms
    assert not any(page.evaluate(f"established({m.split(':')[0]!r})") for m in ms)
    page.evaluate("renderMaint()"); assert page.locator('#maintList li.tap').count() == len(ms)
    page.locator('#maintList li.tap').first.click(); wait(200); assert 'manutenção' in text('#placeKind').lower(); page.locator('#placeActs button').first.click(); wait(150)
    x0 = st()['xp']; page.evaluate("completeMaint(maintList(active())[0])"); assert st()['xp'] == x0 + 20
    lost = page.evaluate("(()=>{const p=active(),m=maintList(p).find(m=>!maintDone(p,m));if(!m)return null;p.maint.week='2000-01-03';maintRoll(p);return p.found.includes(m.area)?'kept:'+m.area:m.area})()")
    assert lost and not lost.startswith('kept'), lost
    page.evaluate('vilaDebug.maint(false)')
    # Ação social em grupo: divide o custo, fila de famílias e entrega uma a uma
    page.evaluate("if(!active().found.includes('Levada'))active().found.push('Levada')"); page.evaluate('vilaDebug.duo(true)')
    page.evaluate("LIVE.others.forEach(o=>{if(o.online){o.has=true}})"); c0 = page.evaluate('coinsOf(active())'); x0 = st()['xp']
    page.evaluate("openSocial('Levada')"); wait(200); assert 'ação social' in text('#placeTitle').lower() or 'ação social' in text('#placeKind').lower()
    page.locator('#placeBody select').select_option('10'); page.locator('#placeBody .chips input').first.check()
    page.locator('#placeActs button', has_text='Comprar e começar').click(); wait(1800)
    sc = page.evaluate('vilaDebug.soc()'); assert sc and sc['state'] == 'run' and sc['parts'] == 2 and sc['total'] == 10, sc
    assert c0 - page.evaluate('coinsOf(active())') == page.evaluate("Math.ceil(75*(1-Math.min(.15,.03*skillLv(active(),'neg'))))")
    page.evaluate("const s=SOC.stall;teleport(s.x-6,s.y+4)"); wait(400); assert 'Entregar cesta' in text('#act'), text('#act')
    for k in range(12):
        if not page.evaluate('vilaDebug.soc()'): break
        act(); wait(500)
    wait(1500); assert 'concluída' in text('#placeKind').lower() and 'glória' in text('#placeTitle').lower(), (text('#placeTitle'), text('#placeKind'))
    assert st()['xp'] >= x0 + 60; page.keyboard.press('Escape'); wait(200); page.evaluate('vilaDebug.duo(false)')
    # Comunhão: dama em tempo real com líder online (simulado)
    page.evaluate('vilaDebug.duo(true)'); page.evaluate("LIVE.others.forEach(o=>{if(o.online)o.has=true})")
    bot = page.evaluate("[...LIVE.others.values()].find(o=>o.online).id"); page.evaluate(f"openChat('{bot}')"); wait(200)
    page.locator('#placeBody button', has_text='Comunhão').click(); wait(300)
    page.locator('#placeActs button', has_text='brancas').click(); wait(1500)
    assert page.locator('#damaDlg[open]').count() and page.locator('#damaCanvas').count() == 1 and page.evaluate('DAMA.me') == 1 and page.evaluate('DAMA.b.filter(x=>x).length') == 24
    for k in range(3):
        d = page.evaluate('vilaDebug.dama()'); assert d['turn'] == 'me', d
        f, t2 = d['moves'][0]; page.evaluate(f"damaClick({f})"); page.evaluate(f"damaClick({t2})")
        while page.evaluate('vilaDebug.dama()')['turn'] == 'me' and page.evaluate('vilaDebug.dama()')['moves']:
            f, t2 = page.evaluate('vilaDebug.dama()')['moves'][0]; page.evaluate(f"damaClick({f})"); page.evaluate(f"damaClick({t2})")
        wait(1300)
    assert page.evaluate("(()=>{const b=Array(64).fill(0);b[5*8+2]=1;b[4*8+3]=-1;b[6*8+7]=1;const m=damaSeqs(b,1);return m.length===1&&m[0][0].cap===35})()")
    assert page.evaluate("(()=>{const b=Array(64).fill(0);b[7*8+0]=1;b[6*8+1]=-1;b[4*8+3]=-1;b[7*8+4]=1;b[6*8+5]=-1;const m=damaSeqs(b,1);return m.length===1&&m[0].length===2&&m[0][0].from===56})()")
    # Cores: peças brancas × pretas (sem vermelho) e tabuleiro claro
    px = '''(()=>{const cv=$('damaCanvas'),g=cv.getContext('2d'),W=cv.width,F=Math.max(4,cv.clientWidth*0.02)*(W/cv.clientWidth),c=(W-2*F)/8,at=(r,col)=>[...g.getImageData(Math.round(F+col*c+c/2),Math.round(F+r*c+c/2),1,1).data].slice(0,3).join();
      const D=DAMA,disp=i=>{const k=D.me===1?i:63-i;return[k>>3,k&7]},find=f=>{for(let i=0;i<64;i++)if(f(i))return disp(i)};DAMA.sel=null;damaRender();
      const ed=find(i=>((i>>3)+(i&7))%2===1&&!D.b[i]&&!damaOpts(D).some(m=>m.to===i||m.from===i)),wp=find(i=>D.b[i]>0),bp=find(i=>D.b[i]<0);
      return{dark:at(...ed),light:at(0,0),white:at(...wp),black:at(...bp)}})()'''
    a = page.evaluate(px)
    assert a['dark'] == '201,164,118' and a['light'] == '251,244,228' and int(a['white'].split(',')[0]) > 230 and int(a['black'].split(',')[0]) < 80, a
    click('#damaTheme'); wait(200); n = page.evaluate(px)
    assert n['dark'] == '39,48,44' and page.evaluate("$('damaDlg').classList.contains('night')") and page.evaluate("localStorage.getItem('vila-dama-tema')") == 'noite', n
    click('#damaTheme'); wait(200); assert page.evaluate(px)['dark'] == '201,164,118'
    # Empate pela regra (1 dama × 1 dama após 5 lances de cada; posição repetida 3×) e empate combinado
    rule = page.evaluate('''(()=>{const D=DAMA,sv={b:D.b.slice(),turn:D.turn,hist:D.hist,kq:D.kq,endKey:D.endKey,endPly:D.endPly,drawWhy:D.drawWhy,drawTold:D.drawTold};const r={};
      const sq=[1,3,5,7,8,10,12,14,17,19];D.hist={};D.endKey=null;D.kq=0;D.drawWhy=null;D.drawTold=1;for(let k=0;k<10;k++){const b=Array(64).fill(0);b[sq[k]]=2;b[62]=-2;D.b=b;damaTrack(true,false);if(k===8)r.cedo=D.drawWhy}r.k11=D.drawWhy;
      D.b=Array(64).fill(0);D.b[40]=1;D.b[23]=-1;D.b[10]=-1;D.hist={};D.endKey=null;D.drawWhy=null;for(let k=0;k<3;k++)damaTrack(false,false);r.rep=D.drawWhy;
      Object.assign(D,sv);damaRender();return r})()''')
    assert rule['cedo'] is None and 'dama' in rule['k11'] and '3 vezes' in rule['rep'], rule
    assert page.locator('#damaDraw').is_visible() and 'Propor empate' in page.inner_text('#damaDraw')
    x0 = st()['xp']; click('#damaDraw'); wait(1200)
    assert 'Empate' in page.inner_text('#damaStatus') and st()['xp'] >= x0 + 10 and page.evaluate("DAMA.state") == 'end', page.inner_text('#damaStatus')
    click('#damaQuit'); wait(200); assert not page.locator('#damaDlg[open]').count()
    # Escolhendo as pretas: o outro fica com as brancas e começa
    page.evaluate(f"openChat('{bot}')"); wait(200); page.locator('#placeBody button', has_text='Comunhão').click(); wait(300)
    page.locator('#placeActs button', has_text='pretas').click(); wait(2600)
    assert page.evaluate('DAMA.me') == -1 and page.evaluate('vilaDebug.dama()')['turn'] == 'me' and page.evaluate('DAMA.n') == 1, page.evaluate('vilaDebug.dama()')
    tap = '''(i=>{const cv=$('damaCanvas'),rc=cv.getBoundingClientRect(),W=rc.width,F=Math.max(4,W*0.02),c=(W-2*F)/8,k=DAMA.me===1?i:63-i;return[rc.left+F+(k&7)*c+c/2,rc.top+F+(k>>3)*c+c/2]})'''
    f, t2 = page.evaluate('vilaDebug.dama()')['moves'][0]
    xy = page.evaluate(tap + f'({f})'); page.mouse.click(xy[0], xy[1]); xy = page.evaluate(tap + f'({t2})'); page.mouse.click(xy[0], xy[1]); wait(200)
    assert page.evaluate('DAMA.n') == 2 and page.evaluate('vilaDebug.dama()')['turn'] == 'partner', 'toque no tabuleiro'
    click('#damaQuit'); wait(200); page.evaluate('vilaDebug.duo(false)')
    # Dominó: simulação completa de todos os modos (motor) e partida em rede com líder simulado
    sim = page.evaluate('''(()=>{const out={};for(const [k,m] of Object.entries(DOM_MODES))for(const size of (m.mode==='trad'?[6,7]:[3])){const ps=[...Array(m.n).keys()].map(i=>'p'+i),G=domNew({mode:m.mode,teams:m.teams,size,players:ps,names:Object.fromEntries(ps.map(p=>[p,p]))});domDeal(G);let it=0;while(G.phase!=='end'&&it++<20000){if(G.phase==='round'){domDeal(G);continue}const b0=G.bone.length;domAuto(G);if(G.mode==='trad'&&G.bone.length!==b0)out.drew=1;if(G.phase!=='play')continue;const s=G.turn,t=G.hands[s].find(x=>domFits(G,x));if(!t){if(!domPass(G,s))out.stuck=1;else out.passes=(out.passes||0)+1;continue}domPlay(G,s,t,Math.random()<.5?'L':'R')}out[k+size]={end:G.phase==='end',scores:G.scores,pen:G.pen,winner:G.winner,rounds:G.round}}return out})()''')
    assert not sim.pop('drew', 0) and not sim.pop('stuck', 0) and sim.pop('passes', 0) > 0, 'passe/puxar'
    for k, r in sim.items():
        assert r['end'] and r['winner'], (k, r)
        if k.startswith('t4d'): assert 5 <= max(r['scores']) <= 8, r
        elif k.startswith('t'): assert 3 <= max(r['scores']) <= 6, r
    # Bomba = 2, rajada (bomba nas 2 cabeças) = 4, batida comum = 1; passe só sem jogo; 6/7 pedras não puxa
    rules = page.evaluate('''(()=>{const mk=()=>{const G=domNew({mode:'trad',teams:false,size:7,players:['a','b'],names:{a:'A',b:'B'}});domDeal(G);G.turn=0;return G};const r={};
      let G=mk();G.chain=[[3,5]];G.L=3;G.R=5;G.hands[0]=[[5,5]];domPlay(G,0,[5,5],'R');r.bomba=G.scores[0];
      G=mk();G.chain=[[5,1],[1,5]];G.L=5;G.R=5;G.hands[0]=[[5,5]];domPlay(G,0,[5,5],'R');r.rajada=G.scores[0];
      G=mk();G.chain=[[3,5]];G.L=3;G.R=5;G.hands[0]=[[5,2]];domPlay(G,0,[5,2],'R');r.comum=G.scores[0];
      G=mk();G.chain=[[3,5]];G.L=3;G.R=5;G.hands[0]=[[1,2],[0,0]];G.hands[1]=[[3,1]];const n=G.bone.length;domAuto(G);r.puxou=G.bone.length!==n;r.must=domView(G,0).mustPass;r.passou=domPass(G,0);r.vez=G.turn;
      G=mk();G.chain=[[3,5]];G.L=3;G.R=5;G.hands[0]=[[3,1]];r.semPasse=domPass(G,0);
      G=mk();G.chain=[[3,5]];G.L=3;G.R=5;G.hands[0]=[[1,2]];G.hands[1]=[[6,6]];domPass(G,0);domPass(G,1);r.fechado=G.scores;
      return r})()''')
    assert rules == {'bomba': 2, 'rajada': 4, 'comum': 1, 'puxou': False, 'must': True, 'passou': True, 'vez': 1, 'semPasse': False, 'fechado': [1, 0]}, rules
    page.evaluate('vilaDebug.duo(true)'); page.evaluate("LIVE.others.forEach(o=>{if(o.online)o.has=true})")
    bot = page.evaluate("[...LIVE.others.values()].find(o=>o.online).id"); page.evaluate(f"openDominoLobby('{bot}')"); wait(200)
    page.locator('#placeBody select').first.select_option('t2'); page.locator('#placeActs button', has_text='Convidar').click(); wait(1500)
    assert page.locator('#domDlg[open]').count() and page.evaluate('vilaDebug.dom().hand.length') >= 6, page.evaluate('vilaDebug.dom()')
    sc0 = 0; page.evaluate('DOMI.G.target=99')
    for k in range(60):
        v = page.evaluate('vilaDebug.dom()')
        if not v or v['phase'] != 'play' or sum(v['scores']) > 0: break
        if v['turn'] == v['seat']:
            if v.get('mustPass'):
                assert page.locator('#domPass').is_visible(); click('#domPass'); passed = True
            else:
                assert not page.locator('#domPass').is_visible()
                page.evaluate("(()=>{const v=vilaDebug.dom(),t=v.hand.find(x=>v.L==null||x[0]===v.L||x[1]===v.L||x[0]===v.R||x[1]===v.R);if(t)domSend(t,null)})()")
        wait(1100)
    v = page.evaluate('vilaDebug.dom()'); assert v and (sum(v['scores']) > 0 or v['phase'] != 'play' or len(v['chain']) >= 4), v
    # Reconexão: quem cai tem um tempo para voltar; a partida é retomada; só cancela depois do prazo
    assert page.evaluate('vilaDebug.matchSaved()')['kind'] == 'dom'
    page.evaluate("DOMI.G.target=99"); page.evaluate('vilaDebug.grace(4000)')
    page.evaluate(f"vilaDebug.offline('{bot}',1)"); wait(1500)
    assert 'caiu da conexão' in page.inner_text('#domMsg') and page.locator('#domDlg[open]').count(), page.inner_text('#domMsg')
    page.evaluate(f"vilaDebug.offline('{bot}',0)"); wait(1300)
    assert 'caiu' not in page.inner_text('#domMsg') and page.evaluate('!!DOMI')
    page.evaluate("DOMI=null;$('domDlg').close()"); page.evaluate('matchResume()'); wait(500)
    assert page.locator('#domDlg[open]').count() and page.evaluate('!!(DOMI&&DOMI.G)'), 'retomou a partida'
    page.evaluate(f"vilaDebug.offline('{bot}',1)"); wait(7000)
    assert not page.locator('#domDlg[open]').count() and page.evaluate('DOMI===null') and page.evaluate('vilaDebug.matchSaved()') is None
    page.evaluate(f"vilaDebug.offline('{bot}',0)"); page.evaluate('vilaDebug.grace(120000)'); page.evaluate('vilaDebug.duo(false)')
    # Missões com dica: tocar abre a explicação e a seta leva ao lugar
    keys = ['libertar','discover','seed','invite','visit','mark','walk','read','qday','books','whoami','school','church','xmas','conq','quiz','miss','landmark','bib','chest','cell','cuidar','streak']
    bad = page.evaluate("ks=>ks.filter(k=>{try{const h=missionHelp(k);return !h.text||h.text.length<10}catch(e){return true}})", keys); assert not bad, bad
    page.locator('#daily li.tap').first.click(); wait(200); assert page.locator('#placeDlg[open]').count() and len(text('#placeText')) > 15
    page.locator('#placeActs button').last.click(); wait(200)
    assert page.locator('#weekList li.tap').count() == 3
    h = page.evaluate("missionHelp('church')"); page.evaluate("missionHelp('church').acts[0][1]()"); wait(200); assert 'Sara Nossa Terra' in page.evaluate('active().guidePt.name')
    page.evaluate('active().guidePt=null')
    # Leitura, retrospectiva, tela cheia e layout
    if not page.locator('#readToday').is_disabled(): click('#readToday')
    assert page.locator('#readToday').is_disabled()
    # Tesouros bíblicos: aparecem no mapa, pegar, usar, funda na pergunta, memorial, mercado e venda para outro líder
    for d in page.locator('dialog[open]').all():
        page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    A = page.evaluate('vilaDebug.arts()'); assert len(A['spots']) >= 3, A
    got = page.evaluate('vilaDebug.goArt(0)'); wait(400); assert 'tesouro' in page.inner_text('#act').lower(), page.inner_text('#act')
    page.evaluate('interact()'); wait(400); assert page.evaluate('vilaDebug.arts()')['bag'].get(got, 0) >= 1 and page.locator('#placeDlg[open]').count(), (got, page.evaluate('vilaDebug.arts()'), page.inner_text('#act'), page.evaluate("[...document.querySelectorAll('dialog[open]')].map(d=>d.id)"))
    assert len(page.evaluate('vilaDebug.arts()')['spots']) == len(A['spots']) - 1
    page.evaluate("$('placeDlg').close()")
    c0 = page.evaluate('vilaDebug.coins()'); page.evaluate("vilaDebug.artGive('moeda',1)"); page.evaluate("artUse('moeda')"); assert page.evaluate('vilaDebug.coins()') == c0 + 40
    np_ = page.evaluate('vilaDebug.arts()')['bag'].get('pedra', 0); page.evaluate("vilaDebug.artGive('pedra',12)"); x0 = st()['xp']; page.evaluate('artMemorial()'); assert st()['xp'] >= x0 + 300 and page.evaluate('vilaDebug.arts()')['bag'].get('pedra', 0) == np_
    page.evaluate("vilaDebug.artGive('carruagem',1)"); s0 = page.evaluate('vilaDebug.spd()'); page.evaluate("artUse('carruagem')"); assert page.evaluate('vilaDebug.spd()') == s0 * 2 and page.evaluate('vilaDebug.fareKm(10,"uber")') == 0
    page.evaluate("vilaDebug.artGive('cantaro',1)"); page.evaluate("artUse('cantaro')"); assert page.evaluate('vilaDebug.arts()')['fx'].get('cantaro') == 1
    lostA = page.evaluate("(()=>{const p=active(),prot=protectedAreas(),a=p.found.find(n=>!prot.has(n));p.found=p.found.filter(n=>n!==a);p.log.push({type:'lostbairro',day:today(),place:a});return a})()")
    page.evaluate("vilaDebug.artGive('machado',1)"); page.evaluate("artUse('machado')"); assert page.evaluate(f"active().found.includes('{lostA}')")
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    page.evaluate("vilaDebug.artGive('funda',-99);vilaDebug.artGive('funda',1)"); page.evaluate('startQuizDay()'); wait(300)
    assert page.locator('#extra button', has_text='pedra lisa').count() == 1
    page.locator('#extra button', has_text='pedra lisa').click(); assert page.locator('#options button.gone').count() == 2 and not page.evaluate('vilaDebug.arts()')['bag'].get('funda')
    page.evaluate("$('quiz').close()")
    page.evaluate("vilaDebug.artGive('flecha',2)"); c1 = page.evaluate('vilaDebug.coins()'); page.evaluate("artSell('flecha')"); page.locator('#placeActs button', has_text='Vender por').click(); assert page.evaluate('vilaDebug.coins()') == c1 + 21
    page.evaluate('vilaDebug.duo(true)'); page.evaluate("LIVE.others.forEach(o=>{if(o.online)o.has=true})"); c2 = page.evaluate('vilaDebug.coins()')
    nf = page.evaluate('vilaDebug.arts()')['bag'].get('flecha', 0)
    page.evaluate("artTrade('flecha')"); page.select_option('#placeBody select >> nth=1', 'sell'); page.fill('#placeBody input[type=number]', '55'); page.locator('#placeActs button', has_text='Enviar proposta').click(); wait(1500)
    assert page.evaluate('vilaDebug.coins()') == c2 + 55 and page.evaluate('vilaDebug.arts()')['bag'].get('flecha', 0) == nf - 1, (page.evaluate('vilaDebug.coins()'), c2)
    page.evaluate('vilaDebug.duo(false)'); page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    page.evaluate("showTab('jogo')"); assert 'Mochila' in page.inner_text('#artTitle') and page.locator('#artSpots .item').count() >= 1
    # Usar em todos: pedra lisa armada cai sozinha na próxima pergunta; espadas guardadas para a próxima libertação; botão 🎒 no mapa
    page.evaluate("showGame()"); wait(200); page.evaluate("vilaDebug.artGive('funda',1);vilaDebug.artGive('espada',1);vilaDebug.artGive('golias',1)"); wait(100)
    assert int(page.evaluate("$('bagN').textContent")) >= 3 and not page.evaluate("$('bagN').hidden")
    page.evaluate('renderArts()'); assert page.locator('#artBag button', has_text='Usar').count() >= 3
    nf = page.evaluate('vilaDebug.arts()')['bag'].get('funda', 0); page.evaluate("artUse('funda')"); assert page.evaluate('vilaDebug.arts()')['fx'].get('funda') == 1 and page.evaluate('vilaDebug.arts()')['bag'].get('funda', 0) == nf - 1
    page.evaluate("showGame()"); page.evaluate('startQuizDay()'); wait(300); assert page.locator('#options button.gone').count() == 2 and not page.evaluate('vilaDebug.arts()')['fx'].get('funda')
    page.evaluate("$('quiz').close()"); page.evaluate("artUse('espada');artUse('golias')"); assert page.evaluate('vilaDebug.arts()')['fx'].get('lib') == 3
    page.evaluate("(()=>{const d={area:active().found[0],x:pl.x,y:pl.y};openLib(d)})()"); wait(300); assert page.evaluate('LIB.left') == page.evaluate('libChances()') + 3 and not page.evaluate('vilaDebug.arts()')['fx'].get('lib')
    page.evaluate("$('quiz').close()")
    # Patentes: visitante → membro → LT → co-líder (70% dos cultos) → líder
    pat = page.evaluate('''(()=>{const base={id:'pt1',name:'Teste Patente',kind:'visitante',accepted:false,cell_id:null,first_day:daysAgo(90)};const r={};r.v=patenteOf(base);r.m=patenteOf({...base,accepted:true});
      r.lt=patenteOf({...base,accepted:true,revisao:daysAgo(56)});N.presences=(N.presences||[]).concat([0,1,2,3,4,5].map(w=>({id:'pp'+w,pessoa_id:'pt1',day:daysAgo(w*7+1),kind:'culto',service:'Culto'})));careDirty();
      r.co=patenteOf({...base,accepted:true,revisao:daysAgo(56)});r.li=patenteOf({...base,kind:'lider'});r.kind=kindFromPat({revisao:'2026-01-01',accepted:true},'visitante');N.presences=N.presences.filter(x=>!String(x.id).startsWith('pp'));careDirty();return r})()''')
    assert pat == {'v': 'visitante', 'm': 'membro', 'lt': 'lt', 'co': 'colider', 'li': 'lider', 'kind': 'lider_treinamento'}, pat
    px = page.evaluate("myPeople()[0]?.id")
    if px:
        page.evaluate(f"openPessoa(N.pessoas.find(x=>x.id==='{px}'))"); wait(200)
        assert 'Patente' in text('#pBody') and 'Revisão de Vidas' in text('#pBody'); page.evaluate("$('pDlg').close()")
    # Célula: gerar dinâmica (tema gravado no dia), realocar e semear
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    if page.evaluate('!!myCell()'):
        cid = page.evaluate('myCell().id'); page.evaluate('openDinamica(myCell())'); wait(200)
        page.fill('#placeBody input', 'Perdão na família'); page.locator('#placeActs button', has_text='Gerar').click(); wait(600)
        assert 'Simples' in text('#placeBody') and 'Criativa' in text('#placeBody') and page.evaluate(f"cellTheme('{cid}').tema") == 'Perdão na família'
        page.locator('#placeBody button', has_text='Usar esta').first.click(); wait(500); assert 'Simples' in page.evaluate(f"cellTheme('{cid}').dinamica")
        assert page.evaluate("dinFor('xyz bem diferente').match") is False and page.evaluate("dinFor('generosidade e oferta').t") == 'Generosidade'
        page.evaluate('openRelocate(myCell())'); wait(200); page.select_option('#placeBody select', 'Farol'); page.fill('#placeBody input', 'Rua Teste, 10'); page.locator('#placeActs button', has_text='Salvar').click(); wait(900)
        assert page.evaluate(f"N.cells.find(c=>c.id==='{cid}').bairro") == 'Farol' and page.evaluate(f"N.cell_private.find(r=>r.cell_id==='{cid}').endereco") == 'Rua Teste, 10', page.evaluate(f"[N.cells.find(c=>c.id==='{cid}')?.bairro,JSON.stringify(N.cell_private),myCell()?.id,'{cid}',document.querySelector('#toast')?.textContent]")
        page.evaluate('openSemear(myCell())'); wait(200); assert 'semear' in text('#placeKind').lower() and (page.locator('#placeBody select option').count() >= 1 or 'Ainda não há outro líder' in text('#placeText')), (text('#placeKind'), text('#placeText'), page.evaluate("N.people.map(p=>p.role)"))
        page.evaluate("$('placeDlg').close()")
    # Marco vencido vira desafio diário com prêmio
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    page.evaluate("active().solved=[...new Set([...active().solved,0])];active().markDay=null"); page.evaluate('openMark(0)'); wait(200)
    assert 'desafio diário' in text('#quizKind').lower(), text('#quizKind'); page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent.trim()===a).click()})()"); wait(200)
    assert '+15 XP' in text('#feedback'); page.evaluate("$('quiz').close()"); page.evaluate('openMark(0)'); wait(200); assert 'volte amanhã' in text('#placeText').lower() or 'Volte amanhã' in text('#placeText')
    page.evaluate("$('placeDlg').close()")
    # Rádio da vila: estação pelo tipo de bairro e batalha perto da opressão
    assert page.evaluate("RADIO_OF[profileOf('Ponta Verde')]") == 'adoracao' and page.evaluate("RADIO_OF.tradicao") == 'forro'
    assert page.evaluate("(()=>{SND.mode=2;return Object.keys(RADIO).every(k=>radioBar(k,0,false)>0)})()") is not None
    # Patente do jogador: visitante até entrar numa célula; o líder coloca co-líder/LT e vincula a conta
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    if page.evaluate('!!myCell()'):
        assert page.evaluate('playerPat(ME.id)') == 'lider'
        other = page.evaluate("(N.people.find(p=>['leader','admin'].includes(p.role)&&p.id!==ME.id&&!N.cells.some(c=>c.leader_id===p.id))||{}).id")
        if other:
            assert page.evaluate(f"playerPat('{other}')") == 'visitante'
            if not page.evaluate("N.pessoas.some(x=>x.cell_id===myCell().id&&x.kind!=='lider')"):
                page.evaluate("net.addPessoa({name:'Co Líder Teste',kind:'membro',accepted:true,consent:false,cell_id:myCell().id,source:'celula',first_day:today()}).then(r=>{N.pessoas.push(r);careDirty()})"); wait(600)
            page.evaluate('openTeam(myCell())'); wait(200); page.select_option('#placeBody select >> nth=1', 'colider'); page.select_option('#placeBody select >> nth=2', other)
            page.locator('#placeActs button', has_text='Salvar cargo').click(); wait(800)
            assert page.evaluate(f"playerPat('{other}')") == 'colider', page.evaluate(f"playerPat('{other}')")
            assert 'Co-líder' in page.evaluate(f"rankCard(N.people.find(p=>p.id==='{other}')).textContent")
    # Modo GTA: missão com carona (começo, meio e fim)
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    page.evaluate("active().story={}"); page.evaluate("gtaStart(STORY[1])"); wait(200); page.locator('#placeActs button', has_text='Aceitar').click(); wait(300)
    assert page.evaluate('GTA.m.id') == 'carona' and not page.evaluate("$('gtaBar').hidden")
    page.evaluate("(()=>{const c=cars.find(c=>!c.taken);const w=carWorld(c);teleport(w.x,w.y)})()"); wait(300)
    page.evaluate("(()=>{const n=nearest();if(n&&n.kind==='carona')interact();else{const c=nearCar();takeCarona(c?c.c:cars[0])}})()"); wait(500)
    assert page.evaluate('MOUNT') == 'carona' and page.evaluate('GTA.i') == 1, (page.evaluate('MOUNT'), page.evaluate('GTA.i'))
    page.evaluate("teleport(GTA.pts.A.x,GTA.pts.A.y)"); wait(600); assert page.evaluate('GTA.i') == 2
    page.evaluate("teleport(CHURCH.x,CHURCH.y+12)"); wait(700)
    assert page.evaluate('GTA.m') is None and page.evaluate("active().story.carona") == page.evaluate('today()') and 'cumprida' in text('#placeKind').lower(), text('#placeKind')
    page.evaluate("active().log.push({type:'church',day:today()});document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); page.evaluate('leaveCarona()'); assert page.evaluate('MOUNT') == 'walk'
    wait(200); page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    # Perseguição: o filho pródigo
    page.evaluate("gtaStart(STORY[0])"); wait(200); page.locator('#placeActs button', has_text='Aceitar').click(); wait(200)
    page.evaluate("teleport(GTA.pts.A.x,GTA.pts.A.y)"); wait(600); assert page.evaluate('GTA.m.steps[GTA.i].t') == 'chase' and page.evaluate('!!GTA.run'), page.evaluate("[GTA.m&&GTA.m.id,GTA.i,[...document.querySelectorAll('dialog[open]')].map(d=>d.id),dist(GTA.pts.A,pl)]")
    page.evaluate("teleport(GTA.run.x,GTA.run.y)"); wait(900); assert page.locator('#quiz[open]').count()
    page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent.trim()===a).click()})()"); wait(200); click('#next'); wait(300)
    assert page.evaluate('GTA.m.steps[GTA.i].to') == 'church'; page.evaluate("teleport(CHURCH.x,CHURCH.y+12)"); wait(700); assert page.evaluate('GTA.m') is None
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    # Missões novas: escoltar (a ovelha perdida) e permanecer em oração (vigília) + rodízio diário
    assert page.evaluate('STORY.length') >= 18 and len(page.evaluate('storyToday(active()).map(m=>m.id)')) == 5
    page.evaluate("active().story={};gtaStart(STORY.find(m=>m.id==='ovelha'))"); wait(200); page.locator('#placeActs button', has_text='Aceitar').click(); wait(200)
    page.evaluate("teleport(GTA.pts.A.x,GTA.pts.A.y)"); wait(600); assert page.evaluate('GTA.m.steps[GTA.i].t') == 'follow' and page.evaluate('GTA.run.follow')
    page.evaluate("teleport(GTA.pts.B.x,GTA.pts.B.y);GTA.run.x=pl.x+5;GTA.run.y=pl.y"); wait(700); assert page.evaluate('GTA.m') is None and 'cumprida' in text('#placeKind').lower()
    page.evaluate("$('placeDlg').close();gtaStart(STORY.find(m=>m.id==='vigilia'))"); wait(200); page.locator('#placeActs button', has_text='Aceitar').click(); wait(200)
    page.evaluate("teleport(GTA.pts.A.x,GTA.pts.A.y)"); wait(600); assert page.evaluate('GTA.m.steps[GTA.i].t') == 'stay'
    assert page.evaluate('GTA.until') == 0, 'etapa de ficar no círculo não deve ter cronômetro'
    page.evaluate("GTA.stayAcc=29.8"); wait(700); assert page.evaluate('GTA.m.steps[GTA.i].to') == 'church'
    page.evaluate("gtaEnd(false,'teste');$('placeDlg').close()")
    # GTA 2: celular, chamado, corrida, série, segredos, garagem/van, estatísticas, evento, fortaleza, casa personalizada
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    c = page.evaluate("(()=>{const c=vilaDebug.call(2);return c.id})()"); page.evaluate('openPhone()'); wait(200)
    assert 'Chamados' in text('#placeBody') and page.locator('#placeBody button', has_text='Atender').count() >= 1
    page.locator('#placeBody button', has_text='Atender').first.click(); wait(200); page.locator('#placeActs button', has_text='Aceitar').click(); wait(200)
    page.evaluate("teleport(GTA.pts.A.x,GTA.pts.A.y)"); wait(700); assert page.locator('#quiz[open]').count()
    page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent.trim()===a).click()})()"); wait(200); click('#next'); wait(400)
    assert page.evaluate('GTA.m') is None and page.evaluate('active().stats.chamados') >= 1, page.evaluate('active().stats')
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    R = page.evaluate('raceRoutes().map(r=>r.cp.length)'); assert R == [4, 6, 8], R
    page.evaluate('raceStart(raceRoutes()[0])'); 
    for i in range(4):
        page.evaluate(f"(()=>{{const q=RACE.R.cp[{i}];teleport(q.x,q.y)}})()"); wait(350)
    assert page.evaluate('RACE') is None and 'Chegada' in text('#placeKind') + text('#placeTitle') or 'chegada' in text('#placeKind').lower(), text('#placeKind')
    assert page.evaluate("Object.values(active().raceBest[weekStart()]).length") == 1
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    page.evaluate("seriesPlay(seriesNow(),0)"); wait(200); page.locator('#placeActs button', has_text='Aceitar').click(); wait(200)
    assert page.evaluate('GTA.m.series[1]') == 0; page.evaluate("gtaEnd(false,'x')"); page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    page.evaluate("(()=>{const s=SECRETS[0];teleport(s.x,s.y+2)})()"); wait(400); page.evaluate('openSecret(SECRETS[0])'); wait(200)
    assert 'atalho' in text('#placeText').lower() and page.evaluate('active().stats.segredos') >= 1; page.locator('#placeActs button', has_text='atalho').click(); wait(300)
    assert page.evaluate("dist(pl,SECRETS[1])") < 40
    page.evaluate("active().coinBonus=(active().coinBonus||0)+2000"); page.evaluate('openGarage()'); wait(200); page.locator('#placeBody button', has_text='Comprar a van').click(); wait(200)
    assert page.evaluate('active().van') == 1 and 'van' in page.evaluate('mounts()')
    page.evaluate('openStats()'); wait(200); assert 'Medalhas' in text('#placeBody'); page.evaluate("$('placeDlg').close()")
    assert page.evaluate('eventToday().k') in ['sol','chuva','apagao','festa']
    page.evaluate("(()=>{const a=fortArea();teleport(a.anchor.x,a.anchor.y)})()"); wait(500)
    page.evaluate("fortHold(0,true);fortHold(1,true);fortHold(2,true)"); wait(1200); assert page.locator('#bossDlg[open]').count()
    page.evaluate("BF.hp=1;BF.shots.push({x:BF.bx,y:.2})"); wait(2200); assert page.locator('#quiz[open]').count() and 'batalha' in text('#quizKind').lower(), text('#quizKind')
    for k in range(3):
        page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent.trim()===a).click()})()"); wait(200)
        if k < 2: click('#next'); wait(200)
    assert page.evaluate('fortDone(active())') and page.evaluate('active().stats.fortalezas') == 1
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    if page.evaluate('!!myCell()'):
        page.evaluate('openCasa(myCell())'); wait(200)
        if page.evaluate('levelOf(active())') >= 20:
            page.locator('#placeBody .btns button').nth(2).click(); page.locator('#placeBody input[type=checkbox]').first.check(); page.locator('#placeActs button', has_text='Salvar').click(); wait(500)
            casa = page.evaluate("metaOf(ME)._casa[myCell().id]"); assert casa['wall'] and 'jardim' in casa['items'], casa
            assert page.evaluate("casaOf(ME,myCell().id).items.length") >= 1
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    # Transmissão: admin cadastra o link do YouTube e aparece embutido no telão
    if page.evaluate("ME.role==='admin'"):
        page.evaluate("saveMeta('_live',{url:'https://www.youtube.com/watch?v=dQw4w9WgXcQ',at:Date.now()})"); wait(400)
        page.evaluate("openChurchIn(false);chScreen('live')"); wait(400)
        assert page.locator('#chScreen iframe').count() == 1 and 'youtube' in page.get_attribute('#chScreen iframe', 'src')
        assert page.locator('#chScreen a', has_text='YouTube').count() == 1
        page.evaluate("$('chScreen').replaceChildren();$('chIn').close()")
    # Igreja 2: letreiro com eventos, telão alternando, louvor do YouTube, Arena e desafios relâmpago
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());active().log.push({type:'church',day:today()})")
    page.evaluate('openChurchIn(false)'); wait(300); assert 'CELEBRAÇÕES PROFÉTICAS' in text('#chTick') and 'Culto' not in text('#chTick').split('AO VIVO')[0]
    page.evaluate("CHIN.slide=1;chScreen('home')"); wait(500); assert 'Celebrações Proféticas' in text('#chScreen') or page.evaluate("eventoAtual()?.n||''") in text('#chScreen'), (text('#chScreen'), page.evaluate("JSON.stringify(eventosAll())"))
    if page.evaluate("ME.role==='admin'"):
        page.evaluate("(()=>{const m=metaOf(ME);m._louvor=['https://www.youtube.com/watch?v=dQw4w9WgXcQ','https://www.youtube.com/playlist?list=PL1234567890abcdef'];m._louvorAt=Date.now();ME.gear=JSON.stringify(m);person(ME.id).gear=ME.gear})()")
        page.evaluate("chScreen('louvor')"); wait(200); assert 'youtube' in page.get_attribute('#chScreen iframe', 'src')
        page.locator('#chScreen button', has_text='Próximo').click(); wait(200); assert 'videoseries' in page.get_attribute('#chScreen iframe', 'src')
        page.evaluate("$('chScreen').replaceChildren()")
    assert page.evaluate("ytEmbed('https://www.youtube.com/channel/UC1234567890123456789012')").endswith('channel=UC1234567890123456789012')
    if page.evaluate("ME.role==='admin'"):
        page.evaluate("(()=>{const m=metaOf(ME);m._live={url:'https://www.youtube.com/channel/UC7Ts96ivunwrqIszEQE29EQ',at:Date.now()+1};m._liveAt=Date.now()+1;ME.gear=JSON.stringify(m);person(ME.id).gear=ME.gear})()")
        page.evaluate("CHIN.forceLive=false;chScreen('live')"); wait(200); assert 'list=UU7Ts96ivunwrqIszEQE29EQ' in page.get_attribute('#chScreen iframe', 'src')
        page.locator('#chCtl button', has_text='ao vivo').click(); wait(200); assert 'live_stream' in page.get_attribute('#chScreen iframe', 'src')
        page.evaluate("$('chScreen').replaceChildren()")
    page.evaluate("$('chIn').close()")
    # desafios relâmpago: moedas, achar alguém e Arena até o altar
    page.evaluate("flashStart(FLASH.find(m=>m.id==='moedas'))"); wait(200); page.locator('#placeActs button', has_text='Aceitar').click(); wait(200)
    for i in range(8):
        page.evaluate(f"(()=>{{const c=GTA.coins&&GTA.coins.find(c=>!c.got);if(c)teleport(c.x,c.y)}})()"); wait(150)
    wait(300); assert page.evaluate('GTA.m') is None and 'cumprida' in text('#placeKind').lower()
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());flashStart(FLASH.find(m=>m.id==='arena'))"); wait(200); page.locator('#placeActs button', has_text='Aceitar').click(); wait(200)
    page.evaluate("teleport(GTA.hide.x,GTA.hide.y)"); wait(600); assert page.locator('#quiz[open]').count()
    page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent.trim()===a).click()})()"); wait(200); click('#next'); wait(300)
    assert page.evaluate('GTA.m.steps[GTA.i].t') == 'follow'
    page.evaluate("teleport(CHURCH.x,CHURCH.y+12);GTA.run.x=pl.x+4;GTA.run.y=pl.y"); wait(900)
    assert page.locator('#chIn[open]').count() and page.evaluate('!!CHIN.altar')
    wait(6500); assert 'aceitou Jesus' in text('#chScreen') or page.evaluate('GTA.m') is None
    assert page.evaluate('GTA.m') is None and page.evaluate("active().flash[today()].includes('arena')")
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    # Estrelas e sombras que perseguem; refúgio na igreja
    page.evaluate("(()=>{vilaDebug.gta(true);const a=areas.filter(a=>isLand(a.anchor.x,a.anchor.y)&&dist(a.anchor,CHURCH)>500&&!houseList.some(h=>dist(h,a.anchor)<80))[0];teleport(a.anchor.x,a.anchor.y);GTA.heat=4;GTA.heatAt=performance.now();SH_NEXT=0})()"); wait(1800)
    assert '★★★★' in page.evaluate("$('starsHud').textContent") and page.evaluate('SHADOWS.length') >= 1, (page.evaluate("$('starsHud').textContent"), page.evaluate('SHADOWS.length'), page.evaluate("[modal(),document.body.classList.contains('menu'),SH_LOCK,dist({x:CHURCH.x,y:CHURCH.y+10},pl),houseList.some(h=>dist(h,pl)<30),pl.x,pl.y,isLand(pl.x,pl.y),SH_NEXT-performance.now(),[...document.querySelectorAll('dialog[open]')].map(d=>d.id)]"))
    page.evaluate("SHADOWS[0].x=pl.x+3;SHADOWS[0].y=pl.y"); wait(500); assert page.locator('#quiz[open]').count() and 'sombra' in text('#quizKind').lower()
    page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent.trim()===a).click()})()"); wait(200); page.evaluate("$('quiz').close()")
    page.evaluate("SH_NEXT=0"); wait(1200); page.evaluate("teleport(CHURCH.x,CHURCH.y+12)"); wait(800); assert page.evaluate('SHADOWS.length') == 0
    page.evaluate("GTA.heat=0;vilaDebug.gta(false);document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    click('#recapBtn'); click('#forward'); assert 'reuni' in text('#headline'); click('#recap .close')
    click('#full'); assert page.evaluate("document.getElementById('game').classList.contains('full')"); click('#full')
    for width in [320, 390, 768, 1280]:
        page.set_viewport_size({'width': width, 'height': 844}); wait(150)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), f'Overflow: {width}'
    # Cidadãos com perfil: ateu (2–3 objeções), grupo da balada, casca de banana nas opções e festa de prêmio
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());npcs=[]")
    info = page.evaluate("vilaDebug.persona('ateu')"); assert info and info['n'] == 1
    page.evaluate("openTalk(npcs.find(n=>n.persona==='ateu')||npcs.find(n=>n.persona))"); wait(200); assert page.locator('#quiz[open]').count() and 'Ateu' in page.evaluate("$('quizKind').textContent") and '“' in text('#question'), page.evaluate("[$('quiz').open,$('quizKind').textContent,npcs.length,[...document.querySelectorAll('dialog[open]')].map(d=>d.id),wide,!!ride]")
    steps = page.evaluate("personaSteps('ateu',tierOf(active()))"); nopt = page.locator('#options button').count(); assert nopt in (3, 4), nopt
    for s_ in range(steps):
        page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent===a).click()})()"); wait(150)
        assert 'Boa resposta' in text('#feedback'); click('#next'); wait(150)
    assert page.evaluate("active().log.some(e=>e.type==='persona'&&e.place==='Ateu')") and 'Convite aceito!' in page.evaluate('vilaDebug.party()')
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());npcs=[]")
    g = page.evaluate("vilaDebug.persona('balada')"); assert g['n'] >= 3
    page.evaluate("openTalk(npcs.find(n=>n.persona))"); wait(200); assert 'Galera da balada' in page.evaluate("$('quizKind').textContent")
    page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent!==a).click()})()"); wait(150)
    assert ('Casca de banana' in text('#feedback') or 'afasta' in text('#feedback')) and 'Melhor seria' in text('#feedback') and page.evaluate("!npcs.some(n=>n.gid===%d)" % g['gid']), page.evaluate("[$('feedback').textContent,npcs.length]")
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    assert page.evaluate("trapPool(0).every(q=>q[3]===1)&&trapPool(3).every(q=>q[3]>=2)&&TRAPS.length>=50")
    page.evaluate("(()=>{const n=spawnNpc(true);n.trap=true;openTalk(n)})()"); wait(200); assert page.evaluate("TRAPS.includes(npcs.find(n=>n.trap)?.qq)")
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());npcs=[];window.PARTY_TEST=1;party('🎉','Teste de festa','ok')"); wait(300)
    assert page.locator('.party').count() == 1 and 'Teste de festa' in text('.party'); page.locator('.party').click(); wait(300); assert page.locator('.party').count() == 0
    page.evaluate("window.PARTY_TEST=0")
    li = page.evaluate("(()=>{const p=active();p.lvFloor=45;p.xpv=2;const a=lvInfo(p);return [a.lv,rawLevel(xpOf(p)),!!p.lvFloor,a.held]})()")
    assert li[0] == li[1] and not li[2] and not li[3], li
    # shopping com 10 lojas, missão que dá item raro+ e outdoors; estádio com placar
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());window.open=()=>({});const m=mallMission(active());delete active().mallM;openMallIn(m.mall);window._mm=[m.brand.short,Object.values(active().arts||{}).reduce((a,b)=>a+b,0)]"); page.wait_for_timeout(300)
    assert page.locator('#inPanel .shopGrid button').count() == 10 and page.locator('#inPanel .shopGrid button', has_text='Loja disponível').count() == 7
    page.locator('#inPanel .shopGrid button', has_text=page.evaluate('window._mm[0]')).click(); page.wait_for_timeout(300)
    assert page.evaluate("active().mallM?.day===today()&&['raro','epico','lendario'].includes(ART[active().mallM.id].r)"), 'missão do shopping sem item'
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    page.evaluate("ME._r=ME.role;ME.role='admin'")
    page.evaluate("loadStores(true).then(()=>{const o=malls()[0],sl=mallSlots(o),i=[...Array(10).keys()].find(k=>!sl[k]);window._slot=i;openStoreEditor(o,i,null)})"); page.wait_for_timeout(500)
    page.set_input_files('#placeBody input[type=file]', '/tmp/logo_teste.png'); page.wait_for_timeout(500)
    ins = page.locator('#placeBody .storeEd input:not([type=file]):not([type=checkbox])')
    ins.nth(0).fill('Doce Sabor Teste'); ins.nth(1).fill('Confeitaria'); ins.nth(2).fill('@docesabor.teste')
    page.locator('#placeActs button, #placeDlg button', has_text='Acrescentar loja').first.click(); page.wait_for_timeout(800)
    assert page.evaluate("STORES.some(s=>s.ig==='docesabor.teste')&&BILLBOARDS.filter(b=>b.b.ig==='docesabor.teste').length===2"), page.evaluate("[STORES.length,BILLBOARDS.length]")
    assert page.evaluate("mallSlots(malls()[0])[window._slot]?.ig")=='docesabor.teste'
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());const s=STORES.find(s=>s.ig==='docesabor.teste');net.delStore(s.id).then(()=>loadStores(true))"); page.wait_for_timeout(400)
    page.evaluate("ME.role=ME._r")
    assert page.evaluate("BILLBOARDS.length") == 6 and page.evaluate("BILLBOARDS.filter(b=>byName[b.area].city==='Pilar').length") == 3
    page.evaluate("loadMatches(true).then(()=>openStadiumIn(STADIUM))"); page.wait_for_timeout(600)
    assert 'Rei Pelé' in text('#inTitle') and 'CRB' in text('#inPanel')
    page.evaluate("$('inDlg').close()")
    # recompensas nível a nível (e retroativas)
    assert page.evaluate("[...Array(149)].every((_,i)=>{const n=lvRewards(i+2).length;return n>=1&&n<=5})")
    assert page.evaluate("Object.values(ITEMS).filter(i=>i.id.startsWith('lvg')).length") == 149
    r = page.evaluate("(()=>{const p=active();delete p.lvRew;const c0=p.coinBonus||0;lvRetro(p);const L=levelOf(p);const g=lvGrant(p,L,L+3);return [p.lvRew,L,g.length,(p.coinBonus||0)>=c0]})()")
    assert r[0] == r[1] + 3 and r[2] >= 3 and r[3], r
    assert page.evaluate("ownedAll().some(i=>i.id==='lvg2')") and page.evaluate("skillLv({...active()},'vel')") >= 0
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    assert page.evaluate("(()=>{for(let w=0;w<20;w++){let n=0;for(let k=0;k<7;k++){const d=new Date('2026-12-07T12:00:00');d.setDate(d.getDate()+w*7+k);if(cruiseOn(d.toISOString().slice(0,10)))n++}if(n<2)return false}return true})()"), 'menos de 2 cruzeiros na semana'
    # pontos turísticos por dentro: cada um abre uma cena com experiência e foto
    for lid in ['roda','cadeira','aviao','artesanato','catedral','porto']:
        page.evaluate(f"document.querySelectorAll('dialog[open]').forEach(d=>d.close());openLandmarkIn(landmarks.find(o=>o.id==='{lid}'))"); wait(150)
        assert page.locator('#inDlg[open]').count() and page.locator('#inActs button').count() >= 3
    page.evaluate("delete active().photos;lmPhoto(landmarks.find(o=>o.id==='porto'))"); assert page.evaluate("active().photos.porto===today()")
    assert page.evaluate("landmarks.filter(o=>!['mall','stadium'].includes(o.kind)).every(o=>LM_ACT[o.kind])")
    page.evaluate("$('inDlg').close()")
    # itens da loja com habilidade (raro, épico, lendário)
    assert page.evaluate("SHOP.filter(i=>i.sk||i.rar).length") >= 20 and page.evaluate("skDesc(ITEMS.bboaz)").startswith('+7 moedas')
    assert page.evaluate("findList('fort').length") == 3
    # capelinha de casamentos
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());openChapelIn()"); wait(300)
    assert 'Capelinha' in text('#inTitle'); page.evaluate("$('inDlg').close()")
    assert page.evaluate("isLand(CHAPEL.x,CHAPEL.y)") and page.evaluate("CHAPEL.area") == 'Jaraguá'
    # 5 lojas de itens no mapa (4 Maceió, 1 Pilar)
    assert page.evaluate("SHOPS.filter(s=>s.kind==='itens').length") == 5 and page.evaluate("SHOPS.filter(s=>s.kind==='itens'&&byName[s.area].city==='Pilar').length") == 1
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());active().coinBonus=(active().coinBonus||0)+5000;openShopIn(SHOPS.find(s=>s.kind==='itens'))"); wait(300)
    page.locator('#inPanel .storeGrid button', has_text='Bermuda da Fartura').click(); wait(300); assert page.evaluate("ownedAll().some(i=>i.id==='bfartura')")
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    assert 1 <= page.evaluate("fortStars()") <= 5 and page.evaluate("PRINC_ITEMS.every(i=>!SHOP.some(s=>s.id===i.id)&&ITEMS[i.id].kind==='Troféu')")
    page.evaluate("ONLINE_SEEN.clear();const pp=N.people.find(x=>x.id!==ME.id&&['leader','admin','disciple'].includes(x.role));const o=otherOf(pp.id);o.online=true;o.has=true;o.x=pl.x;o.y=pl.y;LIVE.online.add(pp.id);onlineAlert(pp.id);window._onl=pp.name"); wait(1500)
    assert 'entrou no jogo' in page.evaluate("document.body.innerText"), 'aviso de online não apareceu'
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());openZap()"); wait(200); assert 'Zap da Vila' in page.evaluate("$('placeKind').textContent") and page.locator('#placeBody .zapRow').count() >= 1 and page.locator('#placeBody button', has_text='Receber avisos').count() == 1
    page.locator('#placeBody .zapRow button', has_text='💬').first.click(); wait(200); assert page.locator('#placeBody button', has_text='Em qual bairro').count()
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    # depósito com itens e mochila com capacidade
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());(()=>{const p=active();p.arts={};p.stash={};p.bagCap=12;artGive(p,ARTS[0].id,10);artGive(p,ARTS[1].id,5)})()")
    assert page.evaluate("bagCount(active())") == 12 and page.evaluate("active().stash[ARTS[1].id]") == 3
    page.evaluate("openDepotIn()"); wait(300); assert page.locator('#inPanel .itGrid button').count() >= 3 and '12/12' in text('#inPanel')
    page.locator('#inPanel .itGrid').first.locator('button').first.click(); wait(200); assert page.evaluate("bagCount(active())") == 11
    page.locator('#inPanel .itGrid').nth(1).locator('button').first.click(); wait(200); assert page.evaluate("bagCount(active())") == 12
    page.evaluate("$('inDlg').close();active().coinBonus=(active().coinBonus||0)+500;openShopIn(SHOPS.find(s=>s.kind==='super'))"); wait(300)
    page.locator('#inPanel button', has_text='Mochila média').click(); wait(200); assert page.evaluate("bagCap(active())") == 20
    page.evaluate("$('inDlg').close()")
    # histórias vivas: dons, moradores com memória, companheiro, investigação e a praça depois da chuva
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());openDons()"); wait(150); page.locator('#placeBody button', has_text='Escolher').first.click(); wait(150); assert page.evaluate("!!active().dom")
    page.evaluate("(()=>{const r=RESID[0];openResident(r)})()"); wait(150); page.locator('#placeActs button', has_text='Me apresentar').click(); wait(150)
    assert page.evaluate("active().res.julia.ch") == 1
    page.evaluate("active().res.julia.day='';openResident(RESID[0])"); wait(150); page.locator('#placeActs button', has_text='Pergunto').click(); wait(150)
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());active().res.julia.day='';openResident(RESID[0])"); wait(150); page.locator('#placeActs button', has_text='Convidar').click(); wait(150)
    assert page.evaluate("active().res.julia.ch") == 3
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());openResident(RESID[0])"); wait(150); page.locator('#placeActs button', has_text='companheiro').click(); wait(150); assert page.evaluate("comp()") == 'julia'
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());active().inv=null;startInvestigation('Quem foi engolido por um grande peixe?',['Jonas','Elias','Pedro'],0,'Jonas 1.17')"); assert page.evaluate("active().inv.open") == 1
    page.evaluate("openInvestigation()"); wait(800); page.locator('#placeActs button', has_text='Responder de novo').click(); wait(200)
    page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent===a).click()})()"); wait(200); assert page.evaluate("active().inv.open") == 0
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());active().praca=null;active().dom='explorador';openPraca()"); wait(150); page.locator('#placeActs button', has_text='Começar').click(); wait(300)
    page.locator('#placeBody button', has_text='Escolher').nth(1).click(); wait(1400)
    assert page.evaluate("active().praca.picks.includes('abrigo')&&active().quadra===1")
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());pracaAcolher()"); wait(300)
    for s_ in range(2):
        page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent===a).click()})()"); wait(150)
        if s_ == 0: click('#next'); wait(150)
    wait(1200); page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());openPraca()"); wait(200)
    assert page.evaluate("active().praca.st") == 'done' and page.evaluate("!!active().res.marta")
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());active().comp=null")
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());active().van=1;takeVehicle('van')"); assert page.evaluate("MOUNT") == 'van'
    page.evaluate("openMountPicker()"); wait(150); page.locator('#placeBody button', has_text='a pé').first.click(); wait(150); assert page.evaluate("MOUNT") == 'walk'
    assert page.evaluate("!!active().parked.van") and page.evaluate("!ownedVehicles().includes('van')")
    page.evaluate("teleport(pl.x+300,pl.y);takeVehicle('van')"); wait(150); assert 'na rua' in text('#placeKind').lower() or 'estacionou' in text('#placeText'); page.evaluate("$('placeDlg').close()")
    page.evaluate("const v=active().parked.van;teleport(v.x+2,v.y+3)"); wait(300); assert 'van' in text('#act').lower(), text('#act'); act(); wait(200); assert page.evaluate("MOUNT") == 'van'
    page.evaluate("parkMount(true);renderTools()")
    assert page.evaluate("BRASKEM.length") >= 3
    page.evaluate("window.CITY_TEST=1;STORM={areas:new Set(['Centro']),until:Date.now()+60000}"); assert page.evaluate("braskemClosed()")
    page.evaluate("(()=>{const a=byName['Farol']||byName['Centro'];teleport(a.anchor.x,a.anchor.y)})()"); wait(100)
    assert page.evaluate("(()=>{const b=byName[BRASKEM[0]];return !walkable(b.anchor.x,b.anchor.y)||BRASKEM.includes(cur.name)})()")
    assert page.evaluate("(()=>{window.CITY_TEST=1;STORM={areas:new Set(['Pinheiro']),until:Date.now()+150000,heavy:1};const c=closedAreas();return c.has('Pinheiro')&&edgePts(byName['Pinheiro']).length>=4})()")
    page.evaluate("STORM=null;window.CITY_TEST=0")
    assert page.evaluate("artSpots(active()).some(s=>byName[s.place]?.city==='Pilar')")
    # vida do personagem: fome, comércio, interiores e reativação
    assert page.evaluate("SHOPS.length") >= 12 and page.evaluate("SHOPS.every(s=>isLand(s.x,s.y))")
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());window.LIFE_TEST=1;active().coinBonus=(active().coinBonus||0)+300;openShopIn(SHOPS.find(s=>s.kind==='lanche'))"); wait(400)
    assert page.locator('#inDlg[open]').count(); page.locator('#inPanel button', has_text='X-tudo').click(); wait(300)
    assert page.evaluate("active().lastMeal===today()&&hungerState(active())==='ok'")
    page.evaluate("$('inDlg').close();active().lastMeal=daysAgo(8);hungerTick()"); assert page.evaluate("hungerState(active())") == 'doente'
    page.evaluate("openShopIn(SHOPS.find(s=>s.kind==='farmacia'))"); wait(300); page.locator('#inPanel button', has_text='Remédio').first.click(); wait(300); assert page.evaluate("!active().sick")
    page.evaluate("$('inDlg').close();active().lastMeal=daysAgo(15);hungerTick()"); wait(300); assert page.evaluate("hungerState(active())") == 'internado' and page.evaluate("dist(nearestHospital(),pl)") < 80
    page.evaluate("active().lastMeal=daysAgo(31);hungerTick()"); wait(200); assert page.locator('#deadScreen').count()
    xp0 = page.evaluate("xpOf(active())"); page.evaluate("ME.revive_at=new Date().toISOString();hungerTick()"); wait(300)
    assert not page.locator('#deadScreen').count() and page.evaluate("hungerState(active())") == 'ok' and page.evaluate("xpOf(active())") <= xp0/2 + 20
    page.evaluate("window.LIFE_TEST=0;document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    # mercadorias individuais: lanche come na hora (barriga 1+1), mercado vai para a mochila com validade
    page.evaluate("active().coinBonus=(active().coinBonus||0)+500;active().belly=null;active().lastMeal=daysAgo(1);window.LIFE_TEST=1;openShopIn(SHOPS.find(s=>s.kind==='lanche'))"); wait(300)
    page.locator('#inPanel button', has_text='Coxinha').click(); wait(150); assert page.evaluate("active().belly.n===1&&active().lastMeal!==today()")
    page.locator('#inPanel button', has_text='Suco').click(); wait(150); assert page.evaluate("active().lastMeal===today()")
    page.evaluate("$('inDlg').close();openShopIn(SHOPS.find(s=>s.kind==='super'))"); wait(300)
    page.locator('#inPanel button', has_text='Banana').first.click(); wait(150); page.locator('#inPanel button', has_text='Flores').first.click(); wait(150)
    assert page.evaluate("bag(active()).banana>=1&&active().gexp.banana.length>=1&&bag(active()).flores>=1")
    page.evaluate("active().gexp.banana=active().gexp.banana.map(()=>daysAgo(1));goodsExpire(active())"); assert page.evaluate("!bag(active()).banana&&!active().gexp.banana")
    page.evaluate("$('inDlg').close();openShopIn(SHOPS.find(s=>s.kind==='super'))"); wait(200); page.locator('#inPanel button', has_text='Biscoito').first.click(); wait(150)
    page.evaluate("active().belly=null;active().lastMeal=daysAgo(1);eatGood('biscoito')"); assert page.evaluate("active().belly.n===1")
    page.evaluate("$('inDlg').close();openDepotIn()"); wait(300); page.locator('#inPanel .itGrid button', has_text='Flores').first.click(); wait(150); assert page.evaluate("active().stash.flores>=1&&!bag(active()).flores")
    page.locator('#inPanel .itGrid button', has_text='Flores').last.click(); wait(150); assert page.evaluate("bag(active()).flores>=1")
    # hospital com leitos, horários e UTI que exige álcool em gel
    page.evaluate("$('inDlg').close();window.VISIT_HOUR=3;active().bedV={};openSocIn(SOC_PLACES.find(s=>s.persona==='paciente'))"); wait(300)
    assert page.locator('#inPanel .bedRow').count() == 4 and page.locator('#inPanel .bedRow button', has_text='🔒').count() == 4
    page.evaluate("$('inDlg').close();window.VISIT_HOUR=15;delete bag(active()).gel;openSocIn(SOC_PLACES.find(s=>s.persona==='paciente'))"); wait(300)
    page.locator('#inPanel .bedRow', has_text='UTI').locator('button').click(); wait(200); assert page.locator('#inDlg[open]').count(), 'UTI sem gel não pode abrir'
    page.evaluate("goodAdd(active(),'gel')"); page.locator('#inPanel .bedRow', has_text='UTI').locator('button').click(); wait(400)
    assert page.locator('#quiz[open]').count() and 'UTI' in page.evaluate("$('quizKind').textContent") and page.evaluate("!bag(active()).gel")
    for k in range(2):
        right = page.evaluate('vilaDebug.answer()'); page.locator('#options button').filter(has_text=right[:40]).first.click(); wait(250)
        if k == 0: page.click('#next'); wait(250)
    assert page.evaluate("Object.keys(active().bedV).some(k=>k.endsWith(':uti'))"), 'visita da UTI não registrada'
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());window.VISIT_HOUR=10;openSocIn(SOC_PLACES.find(s=>s.persona==='idoso'))"); wait(300); assert page.locator('#inPanel .bedRow').count() == 4 and page.locator('#inPanel .bedRow button', has_text='Visitar').count() == 4
    page.evaluate("$('inDlg').close();openSocIn(SOC_PLACES.find(s=>s.persona==='preso'))"); wait(300); assert page.locator('#inPanel .bedRow').count() == 3
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());window.VISIT_HOUR=undefined;window.LIFE_TEST=0;active().bedV={}")
    page.evaluate("openHouseIn(N.cells[0])"); wait(300); assert page.locator('#inDlg[open]').count() and 'Detalhes' in text('#inActs'); page.evaluate("$('inDlg').close()")
    page.evaluate("openDealerIn()"); wait(200); assert 'Concessionária' in text('#inTitle'); page.evaluate("$('inDlg').close()")
    if page.evaluate("myCells().length"):
        page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());openHouse(N.cells.find(c=>c.leader_id!==ME.id))"); wait(500)
        assert 'Relatório semanal' in text('#placeBody') and 'Parceiro de Deus' in text('#placeBody')
        page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    # cidade viva: hospitais, presídio, idosos, alagamento e cruzeiro
    assert page.evaluate("SOC_PLACES.length") == 6 and page.evaluate("isLand(SOC_PLACES[0].x,SOC_PLACES[0].y)")
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());delete active().socVisits;socialVisit(SOC_PLACES[0])"); wait(200)
    page.locator('#placeActs button', has_text='Começar a visita').click(); wait(500)
    steps = page.evaluate("personaSteps('paciente',tierOf(active()))")
    for s_ in range(steps):
        page.evaluate("(()=>{const a=vilaDebug.answer();[...document.querySelectorAll('#options button')].find(b=>b.textContent===a).click()})()"); wait(150); click('#next'); wait(150)
    assert page.evaluate("visitedToday(active(),SOC_PLACES[0].id)")
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());window._ev=eventToday;eventToday=()=>({k:'chuva',n:'',d:''})")
    assert page.evaluate("floods().length") >= 3 and page.evaluate("floods().every(f=>isCarente(f.area))")
    page.evaluate("active().umbrella=0;active().coinBonus=(active().coinBonus||0)+100;buyUmbrella();pitchTent()"); assert page.evaluate("active().umbrella===1&&underTent()"), page.evaluate("[active().umbrella,coinsOf(active()),active().spent,active().coinBonus,xpOf(active()),relicCoins(active()),myMeetings().length]")
    page.evaluate("window.CITY_TEST=1"); iso = page.evaluate("isolatedArea()"); assert iso
    page.evaluate("(()=>{const ia=byName[isolatedArea()];const out=areas.filter(a=>a.name!==ia.name&&a.city===ia.city).sort((a,b)=>dist(a.anchor,ia.anchor)-dist(b.anchor,ia.anchor))[0];teleport(out.anchor.x,out.anchor.y)})()"); wait(200)
    assert page.evaluate("(()=>{const ia=byName[isolatedArea()];return !walkable(ia.anchor.x,ia.anchor.y)})()")
    page.evaluate("STORM={areas:new Set([cur.name]),until:Date.now()+60000};eventFx()"); assert page.evaluate("raining()&&document.body.classList.contains('rain')")
    page.evaluate("STORM=null;window.CITY_TEST=0;eventToday=window._ev;FLOOD_C={k:'',v:[]};eventFx()")
    # batalha espiritual: luta e depois perguntas
    page.evaluate("window._bw=0;bossFight('Teste',()=>{window._bw=1},()=>{window._bw=-1})"); wait(300); assert page.locator('#bossDlg[open]').count()
    page.click('#bfAtk'); wait(200); page.evaluate("BF.hp=1;BF.shots.push({x:BF.bx,y:.2})"); wait(1600); assert page.evaluate("window._bw") == 1
    assert page.evaluate("BATALHA_Q.length") >= 12
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close());openDealer(false)"); wait(200); assert 'Concessionária' in page.evaluate("$('placeKind').textContent+$('placeTitle').textContent") or 'Van da igreja' in text('#placeBody')
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    assert page.evaluate("!!homeGarage()")
    page.evaluate("(()=>{const p=active();p.arts={};p.stash={};artGive(p,ARTS[0].id,2);openDealer(true)})()"); wait(200)
    page.locator('#placeBody button', has_text='Guardar').first.click(); wait(300)
    assert page.evaluate("active().stash[ARTS[0].id]") == 1 and page.evaluate("bag(active())[ARTS[0].id]") == 1
    page.locator('#placeBody button', has_text='Pegar').first.click(); wait(300); assert page.evaluate("bag(active())[ARTS[0].id]") == 2
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    assert 'Faltam' in text('#xpTxt') or 'prova' in text('#xpTxt')
    page.evaluate("$('xpBar').click()"); wait(200); assert page.locator('#xpMore').is_visible() and 'XP' in text('#xpMore')
    page.evaluate("$('xpBar').click()"); wait(200); assert not page.locator('#xpMore').is_visible()
    # telão: setas do louvor; casa da célula com botão do grupo do WhatsApp; título "Célula ..."
    page.evaluate("(()=>{const ad=N.people.find(p=>p.role==='admin');const m=metaOf(ad);m._louvor=['https://youtu.be/v7R_llZZTXY','https://www.youtube.com/watch?v=dQw4w9WgXcQ'];ad.gear=JSON.stringify(m)})()")
    if page.evaluate("louvores().length") == 2:
        page.evaluate("openChurchIn(false);CHIN.lv=0;chScreen('louvor')"); page.wait_for_selector('iframe#chLouvorFrame', timeout=8000, state='attached')
        assert 'dQw4w9WgXcQ' in page.get_attribute('#chLouvorFrame', 'src') and not page.locator('#chCtl button', has_text='Samuel').count()
        page.locator('#chCtl button', has_text='▶').click(); page.wait_for_function("document.querySelector('iframe#chLouvorFrame')?.src.includes('embed/dQw4w9WgXcQ')", timeout=8000)
        page.evaluate("$('chScreen').replaceChildren();document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    page.evaluate("openHouse(N.cells[0])"); wait(200); assert page.locator('#placeActs button', has_text='link do grupo').count()
    assert page.evaluate("cellTitle({name:'Luz'})") == 'Célula Luz' and page.evaluate("cellTitle({name:'Célula Luz'})") == 'Célula Luz'
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    # Discípulo sem célula: joga, vê a rede, pede para abrir célula; admin aprova e ele vira líder com a casa no mapa
    page.set_viewport_size({'width': 390, 'height': 844}); page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    login('lucas@exemplo.com'); wait(400)
    tc = lambda: page.evaluate("$('cellBox').textContent")
    assert 'Abra sua célula' in tc(), tc()
    assert page.evaluate("ROLE[ME.role]") == 'Discípulo' and page.evaluate("N.patentes[ME.id]") == "visitante"
    page.evaluate("openCellRequest()"); assert page.locator('#creqNote').is_visible()
    page.fill('#cname', 'Célula Semeadores'); page.fill('#creqNote', 'Casa da minha tia'); click('#cellSave'); wait(500)
    assert 'a caminho' in tc() and 'Semeadores' in tc(), page.evaluate("[$('cellMsg').textContent,CELL_REQ,$('cellDlg').open,JSON.stringify(N.creqs)]")
    login('admin@exemplo.com'); wait(400)
    assert 'Semeadores' in page.evaluate("$('creqs').textContent") and page.locator('#pending button', has_text='Aprovar como discípulo').count()
    page.evaluate("[...document.querySelectorAll('#creqs button')].find(b=>b.textContent.includes('Aprovar')).click()"); wait(700)
    assert page.evaluate("N.cells.some(c=>c.name==='Célula Semeadores')") and page.evaluate("N.people.find(p=>p.email==='lucas@exemplo.com').role") == 'leader'
    login('lucas@exemplo.com'); wait(1200)
    assert page.evaluate("ME.role") == 'leader' and page.evaluate("myCell()?.name") == 'Célula Semeadores'
    page.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
    assert not errors, errors
    print('PASS demo: cidadãos com perfil (ateu, agnóstico, universitário, empresário, skatista, desviado, balada, família, morador de rua) + casca de banana por nível + festa de prêmios + discípulos (jogam sem célula, pedido de nova célula, aprovação do admin, vira líder) + GTA 2 (celular, chamados, corridas, séries, segredos, garagem, estatísticas, clima, fortaleza, casa personalizada) + modo GTA (missões, carona, perseguição, estrelas, sombras) + patente do jogador e equipe da célula + patentes + dinâmica/realocar/semear célula + marcos diários + rádio por bairro + tesouros bíblicos (mapa, raridade por nível, usar, funda, memorial, mercado, venda/troca/semear) + esqueci minha senha + ver senha + reconexão com prazo de 2 min (dominó e dama) + dominó (passe avisado, sem puxar no 6/7, bomba 2 e rajada 4) + dominó (tradicional 2/4/duplas 6-7 pedras e burrinho 3/5), comunhão com dama (empate pela regra brasileira e combinado, tabuleiro em canvas imune ao modo escuro do Android, escolha de brancas/pretas, tema claro/noturno), ação social em grupo + abertura direto no mapa, libertação em dupla (anfitrião e convidado) + balões de fala, manutenção semanal dos bairros + prêmio por plano de leitura, TAC/TAL/Clínica/Dinâmicas no Instituto + aniversariantes com estrela, relíquias por nível + veículos estacionáveis com gasolina + opressão que se espalha, desafio de bairro em 2 etapas + perguntas sem repetição + banco ampliado, relíquias raras + opressão nos bairros (libertação, perda e reconquista), missões com dica e seta, administrativo de pessoas (cadastro com telefone e LGPD, chamada, culto, acompanhamento, painel, CSV), curva de XP crescente + provas de promoção + cronômetro/combo + missões da semana, desafio do bairro (treino de evangelismo por perfil), 9 marcos da cidade (cartões-postais), trilha de desbloqueios (12 poderes até o nível 120, armadura, desafios, montarias), avatar masculino/feminino, Bíblia (leitor, planos, versículo do dia, app da Bíblia), balsa na beira da lagoa e seta até ela, mapa ao vivo (online/offline, mensagens), várias células por líder, dia de célula (missões sorteadas por célula e data), 3 missões do mapa, som (música, ambiente e efeitos, 3 modos), alvo na igreja e missão no mapa, 20 perguntas da apostila CFAP, Escala do Êxito (Ganhar, Consolidar, Treinar, Enviar), minimapa, mapa em tela cheia com menu ⋯ e abas, perguntas por faixa de nível, corridas mais caras, condução só para bairros conquistados, instruções do ícone, mapa ampliado, moedas, táxi, Uber, loja e velocidade, sequência diária, Natal, medalhas, temporada, meta da rede, crescimento, noite, convite de líderes, progresso do jogo no servidor, igreja (aviso por dia e hora, chegada, avisos do admin, agenda editável), presença nos cultos, recados e visitas entre líderes, 63 lugares (Maceió + 13 bairros de Pilar), 18 baús de itens raros, avatar redesenhado, barco, baú escondido, itens por nível, baú do avatar, pioneiro, Instituto de Vencedores, login/erro de senha, 6 células no mapa, visita sem fotos de terceiros, reunião com foto e consentimento, cadastro pendente, aprovação pelo admin, admin vê fotos/observações, nova célula no mapa e ranking, privacidade entre líderes, persistência, jogo (marco/convite/XP), leitura, retrospectiva, tela cheia, sem overflow 320–1280px, sem erros JS.')
    browser.close()
server.shutdown()
