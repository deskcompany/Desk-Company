# -*- coding: utf-8 -*-
# Os campos de data (30/nov/2026, §9.2 e §14.126):
#   [1] o componente e igual nas 24 telas que o carregam (23 + o PDV), com o CSS novo igual; todo campo de data editavel usa o componente
#       (inventario por texto das 97 telas); os campos so de leitura e o campo de hora ficam como estavam;
#   [2] a MASCARA ao digitar: so numeros, ate 8, barras sozinhas (so quando entra o digito seguinte), Backspace nunca preso na barra,
#       barra digitada, formatos colados (ISO, com hifen, com ponto, sem zero), letras ignoradas, cursor no lugar, data impossivel mantida
#       e reprovada pela tela, os ouvintes da tela leem o valor ja formatado (um `input` por tecla), campo travado nao muda;
#   [3] as TRES VISOES do calendario: anos (20, 4x5, crescente, setas de 20), meses (12, 3x4, setas de 1 ano), dias; so o clique num dia grava
#       e dispara `input` e aoMudar; limites min/max nas tres visoes, com o motivo e sem risco; nascimento vazio abre nos anos, preenchido nos dias;
#       data completa digitada leva aos dias; uso so pelo teclado; Esc; o popover nao pula de lugar nem de altura e fica dentro da tela nos dois temas;
#   [4] telas: PDV (cadastro rapido), Pedido de Venda (cadastro rapido), Movimentacao (filtro de periodo), Contas a pagar detalhe,
#       Promocoes detalhe (campo travado) e os dois paineis novos de Comissoes detalhe;
#   [5] a Desk Flash sai da "Loja de cadastro": o FL fica reservado; o cliente ja gravado nela segue abrindo e salvando; Lojas Desk recusa o FL;
#   [6] DATA QUE NAO EXISTE (30/nov/2026): a digitacao e a colagem recusam dia, mes, dia/mes, ano e 29/02 invalidos; o nascimento (travarMax) nao aceita futuro;
#       editar no meio nao trava; o aviso (.date-aviso) e o aviso ao sair do campo; a validacao de cada tela ao salvar nao muda;
#   [7] sem erro de JS;
#   [8] DEFEITOS PLANTADOS numa copia fora do projeto: cada um reprova a sua secao.
# Roda no servidor de preview (porta 3000, `node servidor.js`) e respeita DESK_PASTA.
from playwright.sync_api import sync_playwright
import os, re, glob, sys, shutil, tempfile, pathlib, hashlib
import localiza
PASTA = os.environ.get('DESK_PASTA') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PASTA)
_ch = glob.glob('/opt/pw-browsers/chromium*/chrome-linux/chrome') + glob.glob('/opt/pw-browsers/chromium*/chrome-linux*/chrome')
CHROME = _ch[0] if _ch else None
SO = (sys.argv[1:] or [''])[0]
FOTOS = os.environ.get('DESK_FOTOS')     # pasta para as fotos (so quando pedidas)
if FOTOS: os.makedirs(FOTOS, exist_ok=True)

CLI_D, LOJ_D = 'pagina-cadastros-clientes-detalhe.html', 'pagina-cadastros-lojas-desk-detalhe.html'
PDV, PED = 'pagina-vendas-pdv.html', 'pagina-vendas-pedidos-detalhe.html'
MOV, CPD = 'pagina-estoque-movimentacao.html', 'pagina-financas-contas-pagar-detalhe.html'
PRO, COM = 'pagina-vendas-promocoes-detalhe.html', 'pagina-financas-comissoes-detalhe.html'
AGE = 'pagina-inicio-agenda.html'

falhas = []
total = [0]
prova = [None]          # em modo de prova de defeito: contador de falhas da copia; None no modo normal
COPIA = [None]          # pasta da copia com defeito (file://); None = servidor de preview


def ok(c, m):
    if prova[0] is not None:
        if not c: prova[0].append(m)
        return
    total[0] += 1
    cod = sys.stdout.encoding or 'utf-8'
    print((('  ok   ' if c else '  FALHA ') + m).encode(cod, 'replace').decode(cod))
    if not c: falhas.append(m)


def secao(n, titulo):
    if SO and SO != str(n):
        return False
    print('\n[%d] %s' % (n, titulo))
    return True


def U(arq, q=''):
    if COPIA[0]:
        return pathlib.Path(localiza.onde(arq).replace(PASTA, COPIA[0])).as_uri() + q
    return localiza.http(arq) + q


def texto(arq):
    return open(localiza.onde(arq), encoding='utf-8', newline='').read().replace(chr(13), '')


# ---------------------------------------------------------------- o navegador
erros = []
b = None


def nova(w=1280, h=900):
    ctx = b.new_context(viewport={'width': w, 'height': h})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: erros.append(pg.url.split('/')[-1].split('?')[0] + ': ' + str(e)[:140]))
    pg.on('dialog', lambda d: d.dismiss())
    return pg


def abre(pg, arq, q='', espera=450):
    pg.goto(U(arq, q)); pg.wait_for_load_state('load'); pg.wait_for_timeout(espera)


def tema(pg, escuro):
    pg.evaluate("(e) => document.body.classList.toggle('dark', e)", bool(escuro))


def estado(pg, sel):
    return pg.evaluate("(s) => { const i = document.querySelector(s); return [i.value, i.selectionStart]; }", sel)


def valor(pg, sel):
    return pg.input_value(sel)


def foca_no_fim(pg, sel):
    pg.focus(sel)
    pg.evaluate("(s) => { const i = document.querySelector(s); i.setSelectionRange(i.value.length, i.value.length); }", sel)


def limpa_campo(pg, sel):
    pg.fill(sel, '')
    foca_no_fim(pg, sel)


def poe_cursor(pg, sel, a, b_=None):
    pg.focus(sel)
    pg.evaluate("([s, a, b]) => document.querySelector(s).setSelectionRange(a, b)", [sel, a, a if b_ is None else b_])


def passos(pg, sel, digitos):
    """Digita tecla por tecla (teclado de verdade) e devolve o valor depois de cada uma."""
    r = []
    for ch in digitos:
        pg.keyboard.type(ch)
        r.append(valor(pg, sel))
    return r


def apaga_ate_vazio(pg, sel, max_=14):
    r = []
    for _ in range(max_):
        if valor(pg, sel) == '': break
        pg.keyboard.press('Backspace'); r.append(valor(pg, sel))
    return r


def escuta(pg, sel):
    pg.evaluate("(s) => { const i = document.querySelector(s); window.__n = 0; window.__v = []; i.addEventListener('input', () => { window.__n++; window.__v.push(i.value); }); }", sel)


def leitura_escuta(pg):
    return pg.evaluate("[window.__n, window.__v]")


def erro_visivel(pg, id_):
    return pg.evaluate("(i) => { const e = document.getElementById(i); return !!e && e.classList.contains('show') && e.getClientRects().length > 0; }", id_)


def gravados(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('deskClientesGravados') || 'null')")


def limpa_storage(pg):
    pg.evaluate("localStorage.clear(); sessionStorage.clear()")


# --------------------------------------------------- o calendario, lido pelo DOM
LER_POP = """(raiz) => {
  const p = document.querySelector(raiz + ' .date-pop');
  const anos = p.querySelectorAll('.date-opcoes.anos .date-opcao'), meses = p.querySelectorAll('.date-opcoes.meses .date-opcao');
  const t = (e) => e ? e.textContent.trim() : null;
  const navs = Array.from(p.querySelectorAll('.date-nav')).map(n => n.getAttribute('aria-label'));
  const op = Array.from(p.querySelectorAll('.date-opcao'));
  const r = p.getBoundingClientRect();
  const lista = p.querySelector('.date-opcoes');
  const grade = (e, k) => e ? getComputedStyle(e)[k].split(' ').length : 0;
  return {
    aberto: p.classList.contains('open'),
    visao: anos.length ? 'anos' : (meses.length ? 'meses' : (p.querySelector('.date-grade') ? 'dias' : '')),
    titulo: t(p.querySelector('.date-mes')),
    tituloBotao: !!p.querySelector('button.date-mes'),
    tituloAria: p.querySelector('button.date-mes') ? p.querySelector('button.date-mes').getAttribute('aria-label') : null,
    navs: navs,
    opcoes: op.map(e => t(e)),
    tags: op.map(e => e.tagName + ':' + e.getAttribute('type')),
    sel: op.filter(e => e.classList.contains('sel')).map(e => t(e)),
    hoje: op.filter(e => e.classList.contains('hoje')).map(e => t(e)),
    off: op.filter(e => e.classList.contains('off')).map(e => [t(e), e.getAttribute('title'), e.getAttribute('aria-disabled'), e.hasAttribute('data-ano') || e.hasAttribute('data-mes')]),
    colunas: grade(lista, 'gridTemplateColumns'), linhas: grade(lista, 'gridTemplateRows'),
    diasSel: Array.from(p.querySelectorAll('.date-dia.sel')).map(e => t(e)),
    diasOff: Array.from(p.querySelectorAll('.date-dia.off')).map(e => [t(e), e.getAttribute('title'), e.hasAttribute('data-iso')]),
    diasLivres: p.querySelectorAll('.date-dia[data-iso]').length,
    rodape: t(p.querySelector('.date-rodape')),
    rect: [Math.round(r.x * 10) / 10, Math.round(r.y * 10) / 10, Math.round(r.width * 10) / 10, Math.round(r.height * 10) / 10],
    dentro: r.x >= 0 && r.y >= 0 && r.right <= innerWidth && r.bottom <= innerHeight,
    abaixo: p.classList.contains('abaixo')
  };
}"""


def pop(pg, raiz):
    return pg.evaluate(LER_POP, raiz)


def abre_cal(pg, raiz):
    pg.click(raiz + ' .date-btn'); pg.wait_for_timeout(120)


HARNESS = """(o) => {
  const d = document.createElement('div');
  d.style.cssText = 'position:absolute; left:380px; top:330px; width:320px; z-index:5;';
  d.innerHTML = '<div class="date-field" id="hDf' + o.n + '"><input type="text" id="hIn' + o.n + '" autocomplete="off"><button type="button" class="date-btn" aria-label="Abrir calendário"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="18" rx="2"/></svg></button><div class="date-pop"></div></div>';
  document.body.appendChild(d);
  window.__muda = window.__muda || [];
  if (o.valor) document.getElementById('hIn' + o.n).value = o.valor;
  inicializarDataField(document.getElementById('hDf' + o.n), {
    min: o.min, max: o.max, motivoMin: o.motivoMin, motivoMax: o.motivoMax, comecar: o.comecar,
    rodape: o.rodape ? () => o.rodape : undefined, aoMudar: (v) => window.__muda.push(v)
  });
}"""
_h = [0]


def harness(pg, **o):
    _h[0] += 1
    o['n'] = _h[0]
    pg.evaluate(HARNESS, o)
    return '#hDf%d' % _h[0], '#hIn%d' % _h[0]


def hoje_ano():
    import datetime
    return datetime.date.today().year


def hoje_mes():
    import datetime
    return datetime.date.today().month


MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']

# =============================================================== as secoes


def s1_copias_e_inventario():
    ini = '  const MESES_ABREV'
    fim = "      if (dentro) btn.focus();\n    });\n  }\n"
    nomes = [n for n in localiza.nomes() if ini in texto(n)]
    ok(len(nomes) == 24, '24 telas carregam o componente novo (as 23 que já o tinham, mais o PDV): %d' % len(nomes))
    blocos = {}
    for n in nomes:
        t = texto(n)
        i = t.index(ini); j = t.index(fim, i) + len(fim)
        blocos.setdefault(hashlib.md5(t[i:j].encode()).hexdigest(), []).append(n)
    ok(len(blocos) == 1, 'o código do componente (máscara, três visões, teclado) é igual nas 24 cópias: %d versões distintas' % len(blocos))
    ok(all('function inicializarDataField' not in texto(n) or ini in texto(n) for n in localiza.nomes()), 'nenhuma tela ficou com a versão antiga do componente')
    ini_css = '  /* Escolha por ano e mes (30/nov/2026)'
    fim_css = "outline-offset:1px; }\n"
    css = {}
    for n in nomes:
        t = texto(n)
        i = t.index(ini_css); j = t.index(fim_css, i) + len(fim_css)
        css.setdefault(t[i:j], []).append(n)
    ok(len(css) == 1, 'o CSS novo do calendário (.date-corpo, .date-opcao, .date-mes-btn) é igual nas 24 cópias: %d versões' % len(css))
    ini_av, fim_av = '  /* Aviso da data que nao existe (30/nov/2026)', '  /* fim do aviso da data */\n'
    av = {}
    for n in nomes:
        t = texto(n)
        i = t.index(ini_av); j = t.index(fim_av, i) + len(fim_av)
        av.setdefault(t[i:j], []).append(n)
    ok(len(av) == 1, 'o CSS do aviso da data (.date-aviso) é igual nas 24 cópias: %d versões' % len(av))
    # inventario: todo campo de data (placeholder DD/MM/AAAA) esta dentro de um .date-field; so as 24 telas o tem
    fora, sem_init = [], []
    for n in localiza.nomes():
        t = texto(n)
        for m in re.finditer(r'<input\b[^>]*placeholder="DD/MM/AAAA"[^>]*>', t):
            antes = t[max(0, m.start() - 320):m.start()]
            if 'class="date-field"' not in antes: fora.append('%s: %s' % (n, m.group(0)[:70]))
        for m in re.finditer(r"""class="date-field" id="(\w+)\"""", t):
            if ("getElementById('%s')" % m.group(1)) not in t: sem_init.append('%s: %s' % (n, m.group(1)))
    ok(not fora, 'todo campo com o formato DD/MM/AAAA está dentro do componente: %s' % (fora or 'nenhum de fora'))
    ok(not sem_init, 'todo .date-field escrito no HTML é iniciado pelo código: %s' % (sem_init or 'nenhum sem início'))
    com_data = [n for n in localiza.nomes() if 'placeholder="DD/MM/AAAA"' in texto(n) or 'DD/MM/AAAA" autocomplete' in texto(n)]
    ok(all(n in nomes for n in com_data), 'só as 24 telas têm campo de data: %s' % [n for n in com_data if n not in nomes])
    ok(not any('type="date"' in texto(n) or "type='date'" in texto(n) for n in localiza.nomes()), 'nenhuma tela usa input type="date" nativo')
    ok(all('date-field' in texto(n) or "class=\"date-field\"" in texto(n) or n not in com_data for n in com_data), 'as telas com campo de data trazem o componente')
    # os dois painéis de Comissoes detalhe que estavam sem o componente
    t = texto(COM)
    ok('id="dfPgVenc"' in t and 'id="dfAjData"' in t and "getElementById('dfPgVenc')" in t and "getElementById('dfAjData')" in t, 'Comissões detalhe: "Vencimento" do pagamento e "Prevista para" do ajuste agora usam o componente')
    # PDV: nascimento
    t = texto(PDV)
    ok('id="dfNovoCliNasc"' in t and 'maxlength="10"' not in t[t.index('id="novoCliNasc"') - 80:t.index('id="novoCliNasc"') + 200] and "comecar: 'ano'," in t, 'PDV: o nascimento do cadastro rápido usa o componente, com comecar: \'ano\' e sem maxlength')
    ok("comecar: 'ano'," in texto(CLI_D) and "comecar: 'ano'," in texto(PED), 'Clientes detalhe e o cadastro rápido do Pedido também começam pelo ano')
    ok(sum(1 for n in localiza.nomes() if "comecar: 'ano'," in texto(n)) == 3, "comecar: 'ano' só nos três campos de nascimento (Clientes, PDV, Pedido)")
    # campos so de leitura e hora ficam como estavam
    for n, idc in ((CLI_D, 'inputDataCriacao'), ('pagina-cadastros-fornecedores-detalhe.html', 'inputDataCriacao'), ('pagina-estoque-controle-estoques-detalhe.html', 'campoData')):
        t = texto(n)
        trecho = t[t.index('id="%s"' % idc) - 40:t.index('id="%s"' % idc) + 120]
        ok('readonly' in trecho and 'date-field' not in t[t.index('id="%s"' % idc) - 200:t.index('id="%s"' % idc)], '%s: "%s" segue só de leitura, sem componente (carimbo do sistema)' % (n, idc))
    t = texto(AGE)
    ok('.date-pop.hora-pop { width:128px; }' in t and 'class="date-pop hora-pop"' in t and 'function renderCalendario' in t, 'Agenda: o popover de hora (.hora-pop) e a grade do mês (renderCalendario) continuam como estavam')
    t = texto('pagina-vendas-crm-detalhe.html')
    ok('placeholder="hh:mm" inputmode="numeric" maxlength="5"' in t, 'CRM: o campo de hora (hh:mm) não foi tocado')


def s2_mascara():
    S = '#inputDataNascimento'
    pg = nova()
    abre(pg, CLI_D, '?novo=1'); limpa_storage(pg)
    pg.click('#tipoPessoaToggle button[data-tipo="fisica"]')
    ok(pg.get_attribute(S, 'inputmode') == 'numeric' and pg.get_attribute(S, 'maxlength') is None, 'o campo ganha inputmode="numeric" pelo componente e não tem maxlength (ele cortaria a colagem)')
    escuta(pg, S)
    foca_no_fim(pg, S)
    p = passos(pg, S, '25011996')
    ok(p == ['2', '25', '25/0', '25/01', '25/01/1', '25/01/19', '25/01/199', '25/01/1996'], 'digitar 25011996, tecla por tecla: %s' % p)
    n, v = leitura_escuta(pg)
    ok(n == 8 and v == p, 'os ouvintes da tela leem o valor já formatado, com um evento input só por tecla (%d eventos; %s)' % (n, v))
    pg.keyboard.type('7')
    ok(valor(pg, S) == '25/01/1996', 'depois dos 8 números nada mais entra')
    p = apaga_ate_vazio(pg, S)
    ok(p == ['25/01/199', '25/01/19', '25/01/1', '25/01', '25/0', '25', '2', ''], 'Backspace até esvaziar não prende na barra: %s' % p)
    # a barra so aparece quando entra o digito seguinte
    limpa_campo(pg, S)
    ok(passos(pg, S, '25') == ['2', '25'] and valor(pg, S) == '25', '"25" continua "25" (sem barra à espera)')
    pg.keyboard.type('0'); ok(valor(pg, S) == '25/0', '"250" vira "25/0"')
    # Backspace e Delete em cima de uma barra apagam o digito vizinho
    pg.fill(S, '25/01/1996'); poe_cursor(pg, S, 3)
    pg.keyboard.press('Backspace')
    ok(estado(pg, S) == ['20/11/996', 1], 'Backspace logo depois da barra apaga o dígito antes dela (e o cursor fica ali): %s' % estado(pg, S))
    pg.fill(S, '25/01/1996'); poe_cursor(pg, S, 2)
    pg.keyboard.press('Delete')
    ok(estado(pg, S) == ['25/11/996', 2], 'Delete logo antes da barra apaga o dígito depois dela: %s' % estado(pg, S))
    # editar no meio nao joga o cursor para o fim
    pg.fill(S, '25/01/1996'); poe_cursor(pg, S, 5)
    pg.keyboard.press('Backspace')
    e = estado(pg, S)
    ok(e == ['25/01/996', 4], 'apagar um dígito no meio: o cursor fica onde estava, não vai para o fim: %s' % e)
    pg.keyboard.type('2'); e = estado(pg, S)
    ok(e == ['25/02/1996', 5], 'digitar no meio: o cursor acompanha (depois do dígito novo): %s' % e)
    pg.fill(S, '2501'); poe_cursor(pg, S, 1)
    pg.keyboard.type('9'); e = estado(pg, S)
    ok(e == ['29/50/1', 2], 'inserir no começo: o cursor fica depois do dígito inserido (posição 2, não 7): %s' % e)
    # barra digitada
    limpa_campo(pg, S)
    pg.keyboard.type('5/'); e = estado(pg, S)
    ok(e == ['05/', 3], 'a barra digitada completa o zero: "5/" vira "05/" (cursor no fim): %s' % e)
    limpa_campo(pg, S); pg.keyboard.type('5/1/1996')
    ok(valor(pg, S) == '05/01/1996', '"5/1/1996" digitado vira "05/01/1996": %s' % valor(pg, S))
    limpa_campo(pg, S); pg.keyboard.type('25.01.1996')
    ok(valor(pg, S) == '25/01/1996', 'ponto digitado vale como barra: %s' % valor(pg, S))
    limpa_campo(pg, S); pg.keyboard.type('25-01-1996')
    ok(valor(pg, S) == '25/01/1996', 'hífen digitado vale como barra: %s' % valor(pg, S))
    limpa_campo(pg, S); pg.keyboard.type('25/01/1996/')
    ok(valor(pg, S) == '25/01/1996', 'uma barra a mais depois da data completa não muda nada')
    limpa_campo(pg, S); pg.keyboard.type('a2b5c/d0y1-x19_9z6')
    ok(valor(pg, S) == '25/01/1996', 'letras e símbolos são ignorados: %s' % valor(pg, S))
    limpa_campo(pg, S); pg.keyboard.type('abc')
    ok(valor(pg, S) == '', 'só letras: o campo continua vazio')
    # ano de 2 digitos nao se completa
    limpa_campo(pg, S); pg.keyboard.type('250120')
    ok(valor(pg, S) == '25/01/20', 'ano de 2 dígitos não é completado: %s' % valor(pg, S))
    limpa_campo(pg, S); pg.keyboard.type('250196')
    ok(valor(pg, S) == '25/01', 'um ano que começa por 9 não pode virar 1900 a 2099: o 9 e o 6 são recusados: %s' % valor(pg, S))
    # colar / preencher de uma vez
    for entrada, esperado in (('25011996', '25/01/1996'), ('25/01/1996', '25/01/1996'), ('5/1/1996', '05/01/1996'), ('25-01-1996', '25/01/1996'),
                              ('25.01.1996', '25/01/1996'), ('1996-01-25', '25/01/1996'), ('1996-1-5', '05/01/1996')):
        pg.fill(S, entrada)
        ok(valor(pg, S) == esperado, 'preencher "%s" de uma vez vira "%s": %s' % (entrada, esperado, valor(pg, S)))
    for entrada in ('25011996', '1996-01-25', '25-01-1996'):
        pg.fill(S, ''); poe_cursor(pg, S, 0)
        pg.evaluate("(s) => { const i = document.querySelector(s); i.select(); document.execCommand('insertText', false, '%s'); }" % entrada, S)
        ok(valor(pg, S) == '25/01/1996', 'colar "%s" (inserção de texto real) vira 25/01/1996: %s' % (entrada, valor(pg, S)))
    # data impossivel: digitando, o campo recusa (a seção [6] prova cada regra); posta por codigo, a tela reprova ao salvar, como sempre
    pg.fill(S, ''); foca_no_fim(pg, S); pg.keyboard.type('31022026')
    ok(valor(pg, S) == '31/0', '31/02/2026 digitada não chega ao campo (o 2 do mês é recusado): %s' % valor(pg, S))
    pg.evaluate("(s) => { document.querySelector(s).value = '31/02/2026'; }", S)   # como o código da tela grava: não passa pela máscara
    ok(valor(pg, S) == '31/02/2026', 'valor posto por código fica como foi posto (a máscara só vale na digitação)')
    pg.fill('#inputNome', 'Joao da Silva')
    pg.evaluate("PARAM.aoSalvar = 'ficar'")
    pg.click('#btnSalvarCliente'); pg.wait_for_timeout(300)
    ok(erro_visivel(pg, 'erroNascimento') and gravados(pg) is None, 'a validação da tela reprova a data impossível e não grava: "%s"' % pg.inner_text('#erroNascimento'))
    ok(valor(pg, S) == '31/02/2026', 'depois de reprovada, a data continua como estava')
    # a validacao da tela segue lendo o valor: digitar uma data boa limpa o erro e salva
    pg.fill(S, ''); foca_no_fim(pg, S); pg.keyboard.type('25011996')
    ok(not erro_visivel(pg, 'erroNascimento'), 'digitar a data certa tira o erro (o ouvinte da tela lê o valor já formatado)')
    pg.click('#btnSalvarCliente'); pg.wait_for_timeout(300)
    g = gravados(pg)
    ok(g is not None and g['clientes'][0]['nascimento'] == '25/01/1996', 'o cliente grava a data no mesmo formato de antes (DD/MM/AAAA): %s' % (g and g['clientes'][0].get('nascimento')))
    # valor gravado por codigo nao passa pela mascara
    pg.evaluate("(s) => { document.querySelector(s).value = '1996-01-25'; }", S)
    ok(valor(pg, S) == '1996-01-25', 'valor que a tela grava por código não passa pela máscara')
    # campo travado nao muda
    pg.fill(S, '25/01/1996')
    pg.evaluate("(s) => { document.querySelector(s).readOnly = true; }", S)
    poe_cursor(pg, S, 10); pg.keyboard.type('77'); pg.keyboard.press('Backspace')
    ok(valor(pg, S) == '25/01/1996', 'campo somente leitura não muda ao digitar')
    pg.click('#dfNascimento .date-btn', force=True); pg.wait_for_timeout(100)
    ok(not pop(pg, '#dfNascimento')['aberto'], 'campo somente leitura: o ícone não abre o calendário')
    pg.evaluate("(s) => { const i = document.querySelector(s); i.readOnly = false; i.disabled = true; }", S)
    pg.click('#dfNascimento .date-btn', force=True); pg.wait_for_timeout(100)
    ok(not pop(pg, '#dfNascimento')['aberto'] and valor(pg, S) == '25/01/1996', 'campo desabilitado: não abre e não muda')
    pg.context.close()


def s3_visoes():
    ano = hoje_ano()
    A = ano - 30      # o ano do nascimento nas conferencias (1996 em 2026)
    sA = str(A)
    pg = nova()
    abre(pg, CLI_D, '?novo=1'); limpa_storage(pg)
    pg.click('#tipoPessoaToggle button[data-tipo="fisica"]')
    R, S = '#dfNascimento', '#inputDataNascimento'
    escuta(pg, S)
    # nascimento vazio: abre nos anos, na pagina do ano atual menos 30; nada marcado nem gravado
    abre_cal(pg, R)
    i = pop(pg, R)
    ini_pag = int(i['titulo'].split('–')[0]) if i['visao'] == 'anos' else 0
    ok(i['aberto'] and i['visao'] == 'anos', 'nascimento vazio abre nos ANOS (comecar: ano): %s' % i['visao'])
    ok(ini_pag <= A <= ini_pag + 19, 'a página dos anos contém o ano atual menos 30 (%d): %s' % (A, i['titulo']))
    ok(i['titulo'] == '%d – %d' % (ini_pag, ini_pag + 19), 'o cabeçalho mostra a faixa de 20 anos ("%s")' % i['titulo'])
    nums = [int(x) for x in i['opcoes']]
    ok(len(nums) == 20 and nums == sorted(nums) and nums == list(range(ini_pag, ini_pag + 20)), '20 anos, em ordem crescente: %s…%s' % (nums[:2], nums[-2:]))
    ok(i['colunas'] == 4 and i['linhas'] == 5, 'os anos ficam em 4 colunas por 5 linhas: %dx%d' % (i['colunas'], i['linhas']))
    ok(i['sel'] == [] and valor(pg, S) == '' and leitura_escuta(pg)[0] == 0, 'abrir nos anos só posiciona: nada marcado, nada gravado, nenhum evento input')
    ok(all(t == 'BUTTON:button' for t in i['tags']), 'os anos são <button type="button">')
    ok(i['tituloBotao'] is False, 'na visão dos anos o cabeçalho é só a faixa (não é botão)')
    ok(i['navs'] == ['20 anos anteriores', 'Próximos 20 anos'], 'setas dos anos: %s' % i['navs'])
    # as setas andam 20 anos
    pg.click(R + ' .date-nav[data-passo="1"]'); pg.wait_for_timeout(60)
    i3 = pop(pg, R)
    ok(int(i3['titulo'].split('–')[0]) == ini_pag + 20, 'a seta "Próximos 20 anos" anda 20 anos: %s' % i3['titulo'])
    ok(i3['titulo'] == '%d – %d' % (ano - 19, ano) and i3['hoje'] == [str(ano)], 'a página do ano atual termina nele e o marca com o contorno de hoje ("%s"; hoje=%s)' % (i3['titulo'], i3['hoje']))
    pg.click(R + ' .date-nav[data-passo="-1"]'); pg.wait_for_timeout(60)
    ok(pop(pg, R)['titulo'] == i['titulo'], 'a seta "20 anos anteriores" volta')
    # clicar no ano abre os meses dele
    pg.click(R + ' .date-opcao[data-ano="%d"]' % A); pg.wait_for_timeout(80)
    i = pop(pg, R)
    ok(i['visao'] == 'meses' and i['titulo'] == sA and i['tituloBotao'] and i['tituloAria'] == 'Escolher o ano', 'clicar em %d abre os meses; o cabeçalho é o ano, um botão "Escolher o ano": %s/%s' % (A, i['visao'], i['titulo']))
    ok(i['opcoes'] == ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'], '12 meses abreviados: %s' % i['opcoes'])
    ok(i['colunas'] == 3 and i['linhas'] == 4, 'os meses ficam em 3 colunas por 4 linhas: %dx%d' % (i['colunas'], i['linhas']))
    ok(i['navs'] == ['Ano anterior', 'Próximo ano'] and all(t == 'BUTTON:button' for t in i['tags']), 'setas dos meses: %s; meses são <button type="button">' % i['navs'])
    ok(valor(pg, S) == '' and leitura_escuta(pg)[0] == 0, 'escolher o ano não grava o campo nem dispara input')
    pg.click(R + ' .date-nav[data-passo="1"]'); pg.wait_for_timeout(60)
    ok(pop(pg, R)['titulo'] == str(A + 1), 'a seta "Próximo ano" anda 1 ano')
    pg.click(R + ' .date-nav[data-passo="-1"]'); pg.click(R + ' .date-nav[data-passo="-1"]'); pg.wait_for_timeout(60)
    ok(pop(pg, R)['titulo'] == str(A - 1), 'a seta "Ano anterior" anda 1 ano')
    pg.click(R + ' .date-nav[data-passo="1"]'); pg.wait_for_timeout(60)
    # o ano e um botao que volta para os anos
    pg.click(R + ' button.date-mes'); pg.wait_for_timeout(60)
    i = pop(pg, R)
    ok(i['visao'] == 'anos' and int(i['titulo'].split('–')[0]) <= A <= int(i['titulo'].split('–')[1]), 'o ano do cabeçalho dos meses volta para os anos (na página do %d): %s' % (A, i['titulo']))
    pg.click(R + ' .date-opcao[data-ano="%d"]' % A); pg.wait_for_timeout(60)
    pg.click(R + ' .date-opcao[data-mes="0"]'); pg.wait_for_timeout(80)
    i = pop(pg, R)
    ok(i['visao'] == 'dias' and i['titulo'] == 'janeiro ' + sA and i['tituloBotao'] and i['tituloAria'] == 'Escolher o ano' and i['diasLivres'] == 31, 'clicar no mês abre os dias dele; "janeiro %d" é um botão "Escolher o ano": %s' % (A, i['titulo']))
    ok(i['navs'] == ['Mês anterior', 'Próximo mês'], 'setas dos dias: %s' % i['navs'])
    ok(valor(pg, S) == '' and leitura_escuta(pg)[0] == 0, 'ano e mês escolhidos: o campo continua vazio e nenhum input foi disparado')
    pg.click(R + ' .date-dia[data-iso="%d-01-25"]' % A); pg.wait_for_timeout(100)
    n, v = leitura_escuta(pg)
    ok(valor(pg, S) == '25/01/' + sA and n == 1 and v == ['25/01/' + sA], 'só o clique no dia grava (25/01/%d) e dispara um input só: %d evento(s) %s' % (A, n, v))
    ok(not pop(pg, R)['aberto'], 'o clique no dia fecha o calendário')
    # preenchido com data valida: abre nos dias dessa data
    abre_cal(pg, R)
    i = pop(pg, R)
    ok(i['visao'] == 'dias' and i['titulo'] == 'janeiro ' + sA and i['diasSel'] == ['25'], 'nascimento preenchido abre nos DIAS da data, com o dia marcado: %s %s' % (i['titulo'], i['diasSel']))
    # clicar no cabecalho: anos, com o ano do campo marcado
    pg.click(R + ' button.date-mes'); pg.wait_for_timeout(60)
    i = pop(pg, R)
    ok(i['visao'] == 'anos' and i['sel'] == [sA], 'a visão dos anos marca (sel) o ano do campo: %s' % i['sel'])
    pg.click(R + ' .date-opcao[data-ano="%d"]' % A); pg.wait_for_timeout(60)
    i = pop(pg, R)
    ok(i['visao'] == 'meses' and i['sel'] == ['Jan'], 'a visão dos meses marca o mês do campo (Jan)')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(60)
    ok(not pop(pg, R)['aberto'], 'Esc fecha o calendário')
    # campo preenchido com data impossivel: comecar ano abre nos anos (tratado como vazio)
    pg.evaluate("(s) => { document.querySelector(s).value = '31/02/2026'; }", S); abre_cal(pg, R)
    ok(pop(pg, R)['visao'] == 'anos' and pop(pg, R)['sel'] == [], 'nascimento com data impossível abre nos anos, sem nada marcado')
    pg.keyboard.press('Escape')
    # data completa e valida digitada com o calendario aberto leva aos dias do mes; incompleta nao tira da visao
    pg.fill(S, ''); abre_cal(pg, R)
    pg.click(R + ' .date-opcao[data-ano="%d"]' % A); pg.wait_for_timeout(60)
    foca_no_fim(pg, S); pg.keyboard.type('25/0')
    ok(pop(pg, R)['visao'] == 'meses', 'data incompleta digitada com o calendário aberto não tira a pessoa da visão em que está (meses)')
    pg.keyboard.type('3/2001')
    i = pop(pg, R)
    ok(valor(pg, S) == '25/03/2001' and i['visao'] == 'dias' and i['titulo'] == 'março 2001' and i['diasSel'] == ['25'], 'data completa e válida digitada leva aos dias daquele mês: %s %s' % (i['titulo'], i['visao']))
    pg.keyboard.press('Escape'); pg.context.close()

    # ----- campo de teste com limites, rodape e aoMudar (nao depende de regra de nenhuma tela)
    pg = nova()
    abre(pg, CLI_D, '?novo=1')
    mn, mx = ano - 6, ano     # minimo 15/03 de (ano-6); maximo 10/06 do ano atual
    R, S = harness(pg, valor='10/06/%d' % ano, min='%d-03-15' % mn, max='%d-06-10' % mx, motivoMin='Antes do mínimo.', motivoMax='Depois do máximo.', rodape='Regra do rodapé.')
    escuta(pg, S)
    abre_cal(pg, R)
    i = pop(pg, R)
    ok(i['visao'] == 'dias' and i['titulo'] == 'junho %d' % ano and i['rodape'] == 'Regra do rodapé.', 'abre nos dias do mês do valor, com o rodapé: %s' % i['titulo'])
    off = {d[0]: d for d in i['diasOff']}
    ok(all(not o[2] for o in i['diasOff']) and '11' in off and off['11'][1] == 'Depois do máximo.' and len(off) == 20, 'dias: do 11 ao 30 apagados, sem clique, com o motivo no title: %d apagados' % len(off))
    ok(pg.evaluate("(() => { const e = document.querySelector('%s .date-dia.off'); const c = getComputedStyle(e); return c.textDecorationLine === 'none' && c.opacity === '0.32' && c.cursor === 'not-allowed'; })()" % R), 'dia apagado: opacidade 0.32, cursor de bloqueio e sem risco no meio')
    pg.click(R + ' .date-dia.off', force=True); pg.wait_for_timeout(60)
    ok(valor(pg, S) == '10/06/%d' % ano and leitura_escuta(pg)[0] == 0 and pop(pg, R)['aberto'], 'clicar num dia apagado não faz nada')
    pg.click(R + ' button.date-mes'); pg.wait_for_timeout(60)
    i = pop(pg, R)
    fora_min = [o for o in i['off'] if o[1] == 'Antes do mínimo.']
    fora_max = [o for o in i['off'] if o[1] == 'Depois do máximo.']
    ano_ini = int(i['titulo'].split('–')[0]); ano_fim = int(i['titulo'].split('–')[1])
    esperado_min = [str(a) for a in range(ano_ini, ano_fim + 1) if a < mn]
    esperado_max = [str(a) for a in range(ano_ini, ano_fim + 1) if a > mx]
    ok(len(fora_min) > 0 and [o[0] for o in fora_min] == esperado_min and [o[0] for o in fora_max] == esperado_max, 'anos: os inteiros fora do limite ficam apagados, com o motivo certo (antes de %d: %d; depois de %d: %d)' % (mn, len(fora_min), mx, len(fora_max)))
    ok(all(o[2] == 'true' and o[3] is False for o in i['off']), 'ano apagado: aria-disabled e sem data-ano (sem clique)')
    ok(i['rodape'] == 'Regra do rodapé.', 'o rodapé continua nos anos')
    ok(pg.evaluate("(() => { const c = getComputedStyle(document.querySelector('%s .date-opcao.off')); return c.textDecorationLine === 'none' && c.opacity === '0.32'; })()" % R), 'ano apagado: sem risco no meio')
    pg.click(R + ' .date-opcao.off', force=True); pg.wait_for_timeout(60)
    ok(pop(pg, R)['visao'] == 'anos', 'clicar num ano apagado não abre os meses')
    pg.click(R + ' .date-opcao[data-ano="%d"]' % mn); pg.wait_for_timeout(60)
    i = pop(pg, R)
    off = {o[0]: o for o in i['off']}
    ok(set(off) == {'Jan', 'Fev'} and off['Fev'][1] == 'Antes do mínimo.', 'meses de %d: Jan e Fev (inteiros antes de 15/03) apagados com o motivo; Mar, com só parte dos dias, continua clicável: %s' % (mn, sorted(off)))
    ok(i['rodape'] == 'Regra do rodapé.', 'o rodapé continua nos meses')
    ok(all(not o[3] for o in i['off']), 'mês apagado: sem data-mes (sem clique)')
    pg.click(R + ' .date-opcao[data-mes="2"]'); pg.wait_for_timeout(60)
    i = pop(pg, R)
    off = i['diasOff']
    ok(i['visao'] == 'dias' and i['titulo'] == 'março %d' % mn and [d[0] for d in off] == [str(x) for x in range(1, 15)] and all(d[1] == 'Antes do mínimo.' and not d[2] for d in off), 'mês parcial: os dias 1 a 14 apagados, do 15 em diante livres')
    # as setas seguem livres, mesmo para fora do limite
    pg.click(R + ' button.date-mes'); pg.wait_for_timeout(60)
    for _ in range(3): pg.click(R + ' .date-nav[data-passo="1"]')
    pg.wait_for_timeout(60)
    i = pop(pg, R)
    ok(i['visao'] == 'anos' and all(o[1] == 'Depois do máximo.' for o in i['off']) and len(i['off']) == 20, 'as setas andam para páginas inteiras fora do limite (ficam todas apagadas): %s' % i['titulo'])
    for _ in range(3): pg.click(R + ' .date-nav[data-passo="-1"]')
    pg.click(R + ' .date-opcao[data-ano="%d"]' % mx); pg.wait_for_timeout(60)
    i = pop(pg, R)
    off = sorted(o[0] for o in i['off'])
    ok(off == sorted(['Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']) and i['off'][0][1] == 'Depois do máximo.', 'meses de %d: Jul a Dez apagados (depois de 10/06); Jun continua clicável: %s' % (mx, off))
    pg.click(R + ' .date-nav[data-passo="1"]'); pg.click(R + ' .date-nav[data-passo="1"]'); pg.wait_for_timeout(60)
    i = pop(pg, R)
    ok(i['titulo'] == str(mx + 2) and len(i['off']) == 12, 'as setas dos meses andam livres (%d: os 12 meses apagados)' % (mx + 2))
    # aoMudar e o input so no dia
    pg.click(R + ' button.date-mes'); pg.wait_for_timeout(60)
    pg.click(R + ' .date-nav[data-passo="-1"]'); pg.wait_for_timeout(60)
    pg.click(R + ' .date-opcao[data-ano="%d"]' % (ano - 2)); pg.click(R + ' .date-opcao[data-mes="4"]'); pg.wait_for_timeout(60)
    ok(pg.evaluate("window.__muda") == [] and leitura_escuta(pg)[0] == 0 and valor(pg, S) == '10/06/%d' % ano, 'trocar de ano e de mês não chama aoMudar, não dispara input e não muda o campo')
    pg.click(R + ' .date-dia[data-iso="%d-05-20"]' % (ano - 2)); pg.wait_for_timeout(80)
    n, v = leitura_escuta(pg)
    ok(valor(pg, S) == '20/05/%d' % (ano - 2) and n == 1 and pg.evaluate("window.__muda") == ['%d-05-20' % (ano - 2)], 'o clique no dia grava, dispara um input só e chama aoMudar com a data ISO')
    pg.context.close()

    # ----- sem limites e sem comecar: abre nos dias do mes atual, como antes
    pg = nova()
    abre(pg, CLI_D, '?novo=1')
    R, S = harness(pg)
    abre_cal(pg, R)
    i = pop(pg, R)
    ok(i['visao'] == 'dias' and i['titulo'] == '%s %d' % (MESES[hoje_mes() - 1], ano) and i['off'] == [] and i['diasOff'] == [], 'campo comum e vazio abre nos dias do mês atual, sem nada apagado: %s' % i['titulo'])
    pg.click(R + ' button.date-mes'); pg.wait_for_timeout(60)
    i = pop(pg, R)
    ok(i['visao'] == 'anos' and i['titulo'] == '%d – %d' % (ano - 19, ano) and i['hoje'] == [str(ano)] and i['sel'] == [], 'sem valor, os anos abrem na página do ano atual, que fica com o contorno de hoje')
    pg.click(R + ' .date-opcao[data-ano="%d"]' % ano); pg.wait_for_timeout(60)
    i = pop(pg, R)
    ok(i['hoje'] == [['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'][hoje_mes() - 1]], 'nos meses do ano atual, o mês de hoje tem o contorno')
    pg.context.close()

    # ----- o popover nao pula de lugar nem de altura; fica dentro da tela; nos dois temas
    # (fevereiro/2026 tem 4 semanas e agosto/2026 tem 6; vale enquanto 2026 estiver na pagina dos anos do ano atual)
    for escuro in (False, True):
        pg = nova()
        abre(pg, CLI_D, '?novo=1'); tema(pg, escuro)
        R, S = harness(pg, valor='05/02/2026')
        nome = 'escuro' if escuro else 'claro'
        abre_cal(pg, R)
        a = pop(pg, R)
        pg.click(R + ' button.date-mes'); pg.wait_for_timeout(60)
        b_ = pop(pg, R)
        pg.click(R + ' .date-opcao[data-ano="2026"]'); pg.wait_for_timeout(60)
        c = pop(pg, R)
        pg.click(R + ' .date-opcao[data-mes="7"]'); pg.wait_for_timeout(60)
        d = pop(pg, R)
        ok(a['visao'] == 'dias' and d['visao'] == 'dias' and len(d['diasOff']) == 0, 'tema %s: as quatro visões foram percorridas' % nome)
        ok(a['rect'] == b_['rect'] == c['rect'] == d['rect'], 'tema %s: o popover não pula de lugar nem de altura entre dias (4 e 6 semanas), anos e meses: %s' % (nome, [a['rect'], b_['rect'], c['rect'], d['rect']]))
        ok(a['rect'][2] == 252, 'tema %s: largura de 252 px' % nome)
        ok(a['dentro'] and b_['dentro'] and c['dentro'] and d['dentro'], 'tema %s: o popover fica inteiro dentro da tela nas quatro visões' % nome)
        pg.context.close()
    # janela baixa: o popover continua no mesmo lugar ao trocar de visao e dentro da tela
    pg = nova(1280, 700)
    abre(pg, CLI_D, '?novo=1'); pg.click('#tipoPessoaToggle button[data-tipo="fisica"]')
    pg.evaluate("document.querySelector('#dfNascimento').scrollIntoView({block:'center'})")
    abre_cal(pg, '#dfNascimento')
    a = pop(pg, '#dfNascimento')
    pg.click('#dfNascimento .date-opcao[data-ano="%d"]' % A); pg.wait_for_timeout(60)
    b_ = pop(pg, '#dfNascimento')
    ok(a['rect'] == b_['rect'] and a['dentro'], 'janela baixa (700 px): o popover continua no mesmo lugar ao trocar de visão e dentro da tela: %s' % a['rect'])
    pg.context.close()

    # ----- so pelo teclado
    pg = nova()
    abre(pg, CLI_D, '?novo=1'); pg.click('#tipoPessoaToggle button[data-tipo="fisica"]')
    R, S = '#dfNascimento', '#inputDataNascimento'
    pg.focus(R + ' .date-btn')
    pg.keyboard.press('Enter'); pg.wait_for_timeout(80)
    ok(pop(pg, R)['aberto'] and pop(pg, R)['visao'] == 'anos', 'teclado: Enter no ícone abre o calendário (nos anos, nascimento vazio)')
    foco = lambda: pg.evaluate("(() => { const a = document.activeElement; return [a.tagName, a.className, a.textContent.trim(), !!a.closest('.date-pop')]; })()")
    pg.keyboard.press('Tab'); pg.keyboard.press('Tab'); pg.keyboard.press('Tab')
    f = foco()
    ok(f[0] == 'BUTTON' and 'date-opcao' in f[1] and f[3], 'teclado: três Tab levam ao primeiro ano (seta, seta, ano): %s' % f)
    ano_foco = f[2]
    pg.keyboard.press('Enter'); pg.wait_for_timeout(80)
    f = foco()
    ok(pop(pg, R)['visao'] == 'meses' and pop(pg, R)['titulo'] == ano_foco and f[3] and 'date-opcao' in f[1], 'teclado: Enter no ano abre os meses dele e o foco vai para um mês (não se perde no body): %s' % f)
    pg.keyboard.press('Enter'); pg.wait_for_timeout(80)
    f = foco()
    ok(pop(pg, R)['visao'] == 'dias' and f[3] and 'date-mes-btn' in f[1], 'teclado: Enter no mês abre os dias e o foco vai para o cabeçalho da visão: %s' % f)
    pg.keyboard.press('Enter'); pg.wait_for_timeout(80)
    f = foco()
    ok(pop(pg, R)['visao'] == 'anos' and f[3] and 'date-opcao' in f[1], 'teclado: Enter no cabeçalho volta para os anos, com o foco num ano: %s' % f)
    pg.keyboard.press('Shift+Tab'); pg.wait_for_timeout(40)
    pg.keyboard.press('Enter'); pg.wait_for_timeout(80)
    f = foco()
    ok(pop(pg, R)['visao'] == 'anos' and f[3] and 'date-nav' in f[1], 'teclado: a seta continua com o foco depois de andar (dá para apertar de novo): %s' % f)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(60)
    ok(not pop(pg, R)['aberto'] and pg.evaluate("document.activeElement.classList.contains('date-btn')"), 'teclado: Esc fecha e devolve o foco ao ícone')
    pg.context.close()


def s4_telas():
    # ---------- PDV: cadastro rapido
    pg = nova()
    abre(pg, PDV)
    pg.evaluate("localStorage.removeItem('deskPdv'); localStorage.removeItem('deskClientesGravados'); localStorage.setItem('deskParametros', JSON.stringify({ pdvDescontoAVista: false }))")
    pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(600)
    pg.evaluate("document.getElementById('btnAbrirCaixa').click()"); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#abrirLoja .dropdown-select-btn').click()"); pg.wait_for_timeout(120)
    pg.evaluate("document.querySelector('#abrirLoja .dropdown-select-item[data-value=\"2\"]').click()"); pg.wait_for_timeout(120)
    pg.fill('#abrirTroco', '150'); pg.evaluate("document.getElementById('btnConfirmarAbertura').click()"); pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('btnCliente').click()"); pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('btnNovoCliente').click()"); pg.wait_for_timeout(250)
    R, S = '#dfNovoCliNasc', '#novoCliNasc'
    ok(pg.evaluate("document.querySelector('%s').dataset.dateInit === '1'" % R) and pg.get_attribute(S, 'inputmode') == 'numeric' and pg.get_attribute(S, 'maxlength') is None, 'PDV: o nascimento do cadastro rápido é o componente (iniciado, inputmode numérico, sem maxlength)')
    foca_no_fim(pg, S)
    p = passos(pg, S, '10051990')
    ok(p[-1] == '10/05/1990' and p[2] == '10/0', 'PDV: a máscara vale ao digitar (%s)' % p)
    pg.fill(S, ''); foca_no_fim(pg, S); pg.keyboard.type('5/1/1990')
    ok(valor(pg, S) == '05/01/1990', 'PDV: barra digitada completa o zero')
    pg.fill(S, '1990-05-10'); ok(valor(pg, S) == '10/05/1990', 'PDV: formato ISO colado vira 10/05/1990')
    pg.fill(S, '')
    pg.click(R + ' .date-btn'); pg.wait_for_timeout(150)
    i = pop(pg, R)
    ok(i['aberto'] and i['visao'] == 'anos' and i['sel'] == [], 'PDV: o calendário abre nos anos (comecar: ano), nada marcado')
    cobertura = pg.evaluate("""(raiz) => {
      const p = document.querySelector(raiz + ' .date-pop'), r = p.getBoundingClientRect(), pts = [[0.5, 0.5], [0.08, 0.08], [0.92, 0.08], [0.08, 0.92], [0.92, 0.92]];
      return pts.map(q => { const e = document.elementFromPoint(r.x + r.width * q[0], r.y + r.height * q[1]); return !!e && p.contains(e); });
    }""", R)
    ok(all(cobertura), 'PDV: o calendário aparece por cima de tudo (5 pontos medidos com elementFromPoint): %s' % cobertura)
    dentro_painel = pg.evaluate("""(raiz) => {
      const p = document.querySelector(raiz + ' .date-pop').getBoundingClientRect(), d = document.querySelector('.event-drawer.open').getBoundingClientRect();
      return [p.left >= d.left - 0.5, p.right <= d.right + 0.5, p.top >= 0, p.bottom <= innerHeight, Math.round(p.left - d.left), Math.round(d.right - p.right)];
    }""", R)
    ok(all(dentro_painel[:4]), 'PDV: o calendário fica inteiro dentro do painel lateral e da tela: %s' % dentro_painel)
    for escuro in (False, True):
        tema(pg, escuro)
        i = pop(pg, R)
        ok(i['dentro'], 'PDV, tema %s: dentro da tela' % ('escuro' if escuro else 'claro'))
    pg.click(R + ' .date-opcao[data-ano="1990"]'); pg.wait_for_timeout(60); pg.click(R + ' .date-opcao[data-mes="4"]'); pg.wait_for_timeout(60)
    pg.click(R + ' .date-dia[data-iso="1990-05-10"]'); pg.wait_for_timeout(100)
    ok(valor(pg, S) == '10/05/1990', 'PDV: escolher ano, mês e dia grava 10/05/1990')
    # o futuro fica apagado (max = hoje), com o motivo
    pg.click(R + ' .date-btn'); pg.wait_for_timeout(100)
    pg.click(R + ' button.date-mes'); pg.wait_for_timeout(60)
    while int(pop(pg, R)['titulo'].split('–')[0]) <= hoje_ano():
        pg.click(R + ' .date-nav[data-passo="1"]'); pg.wait_for_timeout(40)
    i = pop(pg, R)
    ok(i['visao'] == 'anos' and len(i['off']) == 20 and all('futuro' in (o[1] or '') for o in i['off']), 'PDV: os anos do futuro ficam apagados com o motivo "Data de nascimento no futuro não existe." (%d anos)' % len(i['off']))
    pg.keyboard.press('Escape')
    pg.fill('#novoCliNome', 'Joao da Silva'); pg.evaluate("(s) => { document.querySelector(s).value = '31/02/1990'; }", S)   # posta por código: digitando, o campo recusa
    pg.evaluate("document.getElementById('btnSalvarCliente').click()"); pg.wait_for_timeout(300)
    ok(erro_visivel(pg, 'erroNovoCliNasc') and gravados(pg) is None, 'PDV: a validação segue barrando a data impossível')
    pg.fill(S, ''); foca_no_fim(pg, S); pg.keyboard.type('10051990')
    pg.evaluate("document.getElementById('btnSalvarCliente').click()"); pg.wait_for_timeout(350)
    g = gravados(pg)
    ok(g is not None and g['clientes'][0]['nascimento'] == '10/05/1990', 'PDV: o cadastro rápido grava o nascimento em DD/MM/AAAA: %s' % (g and g['clientes'][0].get('nascimento')))
    pg.context.close()

    # ---------- Pedido de Venda: cadastro rapido
    pg = nova()
    abre(pg, PED, '?novo=1'); limpa_storage(pg)
    pg.evaluate("PARAM.aoSalvar = 'ficar'; PARAM.bloquearPedidoAtrasoDias = 0;")
    pg.fill('#inputCliente', 'freguês novo'); pg.wait_for_timeout(300)
    R, S = '#dfNascimentoRapido', '#inputNascimentoRapido'
    ok(pg.evaluate("document.getElementById('campoNascimentoRapido').offsetParent !== null"), 'Pedido: o cliente novo abre o bloco do cadastro rápido com o nascimento')
    foca_no_fim(pg, S)
    p = passos(pg, S, '10051990')
    ok(p[-1] == '10/05/1990' and p[3] == '10/05', 'Pedido: a máscara vale no cadastro rápido (%s)' % p)
    pg.fill(S, '')
    pg.click(R + ' .date-btn'); pg.wait_for_timeout(120)
    i = pop(pg, R)
    ok(i['aberto'] and i['visao'] == 'anos' and i['sel'] == [], 'Pedido: nascimento vazio abre nos anos (comecar: ano)')
    pg.click(R + ' .date-opcao[data-ano="1990"]'); pg.click(R + ' .date-opcao[data-mes="4"]'); pg.wait_for_timeout(60)
    pg.click(R + ' .date-dia[data-iso="1990-05-10"]'); pg.wait_for_timeout(100)
    ok(valor(pg, S) == '10/05/1990', 'Pedido: ano, mês e dia gravam 10/05/1990')
    pg.click(R + ' .date-btn'); pg.wait_for_timeout(100)
    ok(pop(pg, R)['visao'] == 'dias' and pop(pg, R)['titulo'] == 'maio 1990', 'Pedido: já preenchido, abre nos dias da data')
    pg.keyboard.press('Escape')
    # as outras datas do pedido: o nome do ano e o campo comum abrem nos dias
    R2 = '#dfDataVenda'
    pg.evaluate("document.querySelector('%s').scrollIntoView({block:'center'})" % R2)
    pg.click(R2 + ' .date-btn'); pg.wait_for_timeout(120)
    ok(pop(pg, R2)['visao'] == 'dias', 'Pedido: a data da venda (campo comum) abre nos dias')
    pg.context.close()

    # ---------- Movimentacao (estoque): filtro de periodo
    pg = nova()
    abre(pg, MOV, '', 700); limpa_storage(pg)
    ok(pg.evaluate("document.querySelector('#dfDataDe').dataset.dateInit === '1'"), 'Movimentação: o filtro de período usa o componente')
    foca_no_fim(pg, '#dataDe'); pg.fill('#dataDe', ''); foca_no_fim(pg, '#dataDe'); pg.keyboard.type('01012026')
    ok(valor(pg, '#dataDe') == '01/01/2026', 'Movimentação: "01012026" vira 01/01/2026 ao digitar')
    pg.fill('#dataAte', ''); foca_no_fim(pg, '#dataAte'); pg.keyboard.type('31022026')
    ok(valor(pg, '#dataAte') == '31/0', 'Movimentação: a data impossível digitada é recusada: %s' % valor(pg, '#dataAte'))
    pg.evaluate("document.getElementById('dataAte').value = '31/02/2026'")   # posta por código: a tela reprova ao salvar
    pg.fill('#buscaProduto', 'KIT-MNT-010'); pg.wait_for_timeout(150)
    pg.evaluate("document.querySelector('#sugestoesProduto .sugestao-item[data-sku=\"KIT-MNT-010\"]').click()")
    pg.evaluate("document.getElementById('btnBuscar').click()"); pg.wait_for_timeout(300)
    t = pg.evaluate("(document.getElementById('erroBusca') || {}).textContent || ''").strip()
    ok(t == 'Use o formato DD/MM/AAAA nas datas.', 'Movimentação: a tela segue reprovando a data impossível com a mensagem dela: "%s"' % t)
    pg.click('#dfDataDe .date-btn'); pg.wait_for_timeout(120)
    i = pop(pg, '#dfDataDe')
    ok(i['aberto'] and i['visao'] == 'dias' and i['titulo'] == 'janeiro 2026' and i['diasSel'] == ['1'], 'Movimentação: o calendário abre nos dias da data do campo')
    pg.click('#dfDataDe button.date-mes'); pg.wait_for_timeout(60)
    i = pop(pg, '#dfDataDe')
    ok(i['visao'] == 'anos', 'Movimentação: o cabeçalho do calendário abre os anos')
    pg.context.close()

    # ---------- Contas a pagar detalhe (financas)
    pg = nova()
    abre(pg, CPD, '?novo=1', 600); limpa_storage(pg)
    ok(pg.evaluate("document.querySelector('#dfVencimento').dataset.dateInit === '1' && document.querySelector('#dfEmissao').dataset.dateInit === '1'"), 'Contas a pagar detalhe: emissão e vencimento usam o componente')
    pg.fill('#inputVencimento', ''); foca_no_fim(pg, '#inputVencimento'); pg.keyboard.type('15122026')
    ok(valor(pg, '#inputVencimento') == '15/12/2026', 'Contas a pagar detalhe: "15122026" vira 15/12/2026')
    pg.click('#dfVencimento .date-btn'); pg.wait_for_timeout(120)
    i = pop(pg, '#dfVencimento')
    ok(i['aberto'] and i['visao'] == 'dias' and i['titulo'] == 'dezembro 2026', 'Contas a pagar detalhe: campo comum abre nos dias do mês da data')
    pg.click('#dfVencimento button.date-mes'); pg.wait_for_timeout(60)
    prox = hoje_ano() + 1
    pg.click('#dfVencimento .date-nav[data-passo="1"]'); pg.wait_for_timeout(60)
    pg.click('#dfVencimento .date-opcao[data-ano="%d"]' % prox); pg.wait_for_timeout(60)
    pg.click('#dfVencimento .date-opcao[data-mes="1"]'); pg.wait_for_timeout(60)
    pg.click('#dfVencimento .date-dia[data-iso="%d-02-10"]' % prox); pg.wait_for_timeout(100)
    ok(valor(pg, '#inputVencimento') == '10/02/%d' % prox, 'Contas a pagar detalhe: ano, mês e dia gravam 10/02/%d' % prox)
    pg.context.close()

    # ---------- Promocoes detalhe (campo travado) e Comissoes detalhe (paineis novos)
    pg = nova()
    abre(pg, PRO, '?id=1', 600)      # a promocao 1 esta ativa: o inicio e o fim ficam travados
    travado = pg.evaluate("(() => { const i = document.getElementById('inputInicio'); return [i.disabled || i.readOnly, i.value]; })()")
    ok(travado[0], 'Promoções detalhe: a promoção ativa abre com o início travado')
    antes = valor(pg, '#inputInicio')
    pg.click('#dfInicio .date-btn', force=True); pg.wait_for_timeout(100)
    ok(not pop(pg, '#dfInicio')['aberto'] and valor(pg, '#inputInicio') == antes, 'Promoções detalhe: campo travado não abre o calendário nem muda (a trava está nas 24 cópias)')
    pg.context.close()
    pg = nova()
    abre(pg, COM, '', 700); limpa_storage(pg)
    ok(pg.evaluate("document.querySelector('#dfPgVenc').dataset.dateInit === '1' && document.querySelector('#dfAjData').dataset.dateInit === '1'"), 'Comissões detalhe: os campos do painel de pagamento e do ajuste foram iniciados')
    pg.evaluate("document.getElementById('pgDrawer').classList.add('open'); document.getElementById('pgBackdrop') && document.getElementById('pgBackdrop').classList.add('open')")
    pg.wait_for_timeout(450)
    pg.fill('#pgVenc', ''); foca_no_fim(pg, '#pgVenc'); pg.keyboard.type('31122026')
    ok(valor(pg, '#pgVenc') == '31/12/2026', 'Comissões detalhe: o vencimento do pagamento aceita a digitação com máscara')
    pg.click('#dfPgVenc .date-btn'); pg.wait_for_timeout(120)
    i = pop(pg, '#dfPgVenc')
    ok(i['aberto'] and i['dentro'], 'Comissões detalhe: o calendário do painel abre inteiro dentro da tela')
    # o Esc dessa tela citava paineis que nao existem nela e lancava erro quando nao havia modal para fechar (corrigido em 30/nov/2026)
    painel = "document.getElementById('pgDrawer').classList.contains('open')"
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    ok(not pop(pg, '#dfPgVenc')['aberto'] and pg.evaluate(painel), 'Comissões detalhe: com o calendário aberto, o Esc fecha só o calendário')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(350)
    ok(not pg.evaluate(painel), 'Comissões detalhe: o Esc seguinte fecha o painel')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    da_tela = [e for e in erros if e.startswith(COM)]
    ok(not da_tela, 'Comissões detalhe: o Esc não dá erro de JS, nem com o calendário aberto nem sem nada aberto: %s' % (da_tela[:2] or 'nenhum'))
    pg.context.close()


def s5_desk_flash():
    pg = nova()
    abre(pg, CLI_D, '?novo=1'); limpa_storage(pg)
    itens = pg.evaluate("Array.from(document.querySelectorAll('#inputLoja .dropdown-select-item')).map(i => i.textContent.trim())")
    ok(itens == ['Desk Shope', 'Desk Brands', 'Desk Tech', 'Desk Flix'], 'cliente novo: a Loja de cadastro tem Shope, Brands, Tech e Flix, sem a Desk Flash: %s' % itens)
    for arq in (CLI_D, PDV, PED):
        abre(pg, arq)
        mapa = pg.evaluate("PREFIXO_DA_LOJA")
        ok(mapa.get('Desk Flash') == 'FL' and mapa.get('Desk Shope') == 'DS', '%s: o prefixo FL segue reservado no PREFIXO_DA_LOJA: %s' % (arq, mapa))
        ok('FL fica reservado para a Desk Flash' in pg.evaluate("document.documentElement.outerHTML") or 'FL fica reservado para a Desk Flash' in texto(arq), '%s: o comentário explica por que o FL ficou' % arq)
    ini, fim = '  // FL fica reservado', "'Desk Flash': 'FL' };\n"
    blocos = set()
    for arq in (CLI_D, PDV, PED):
        t = texto(arq); i = t.index(ini); blocos.add(t[i:t.index(fim, i) + len(fim)])
    ok(len(blocos) == 1, 'o comentário e o mapa PREFIXO_DA_LOJA são iguais nas 3 cópias')
    abre(pg, 'pagina-cadastros-clientes.html')
    ex = pg.evaluate("CLIENTES.filter(c => c.loja === 'Desk Flash' || c.origem === 'Desk Flash').length")
    abre(pg, CLI_D)
    itens = pg.evaluate("Array.from(document.querySelectorAll('#inputLoja .dropdown-select-item')).map(i => i.textContent.trim())")
    ok('Desk Flash' not in itens, 'cliente de exemplo (de outra loja): a opção Desk Flash não aparece')
    # o cliente que o usuario gravou ao testar (FL-00001): cria como antes (loja Desk Flash) e confere
    abre(pg, CLI_D, '?novo=1'); limpa_storage(pg)
    pg.evaluate("PARAM.aoSalvar = 'ficar'")
    pg.click('#tipoPessoaToggle button[data-tipo="juridica"]'); pg.fill('#inputNome', 'Cliente Gravado na Flash Ltda'); pg.click('#btnSalvarCliente'); pg.wait_for_timeout(300)
    g = gravados(pg)
    ok(g is not None and g['clientes'][0]['codigo'] == 'DS-00009', 'ponto de partida: um cliente gravado na Desk Shope (DS-00009)')
    pg.evaluate("""(() => { const g = JSON.parse(localStorage.getItem('deskClientesGravados')); const c = g.clientes[0]; c.loja = 'Desk Flash'; c.origem = 'Manual'; c.codigo = 'FL-00001'; g.contador = { FL: 1 }; localStorage.setItem('deskClientesGravados', JSON.stringify(g)); })()""")
    idc = gravados(pg)['clientes'][0]['id']
    abre(pg, 'pagina-cadastros-clientes.html')
    ok(pg.evaluate("CLIENTES.some(c => c.codigo === 'FL-00001' && c.nome === 'Cliente Gravado na Flash Ltda')"), 'o cliente da Desk Flash continua na lista de Clientes')
    abre(pg, CLI_D, '?id=%d' % idc)
    ok(pg.inner_text('#inputLoja .dropdown-select-label').strip() == 'Desk Flash', 'o cliente da Desk Flash abre mostrando "Desk Flash"')
    itens = pg.evaluate("Array.from(document.querySelectorAll('#inputLoja .dropdown-select-item')).map(i => i.textContent.trim())")
    ok(itens == ['Desk Shope', 'Desk Brands', 'Desk Tech', 'Desk Flix', 'Desk Flash'], 'só para ele a opção aparece, como valor atual: %s' % itens)
    ok(pg.evaluate("document.querySelector('#inputLoja .dropdown-select-item.active').textContent.trim()") == 'Desk Flash' and pg.inner_text('#codigoTexto').strip() == 'FL-00001', 'o valor atual está marcado e o código FL-00001 é mostrado')
    pg.evaluate("PARAM.aoSalvar = 'ficar'")
    pg.click('#btnEditarRegistro') if pg.evaluate("!!document.getElementById('btnEditarRegistro') && getComputedStyle(document.getElementById('btnEditarRegistro')).display !== 'none'") else None
    pg.wait_for_timeout(150)
    pg.click('#btnSalvarCliente'); pg.wait_for_timeout(350)
    c = gravados(pg)['clientes'][0]
    ok(c['loja'] == 'Desk Flash' and c['codigo'] == 'FL-00001', 'salvar sem mexer na loja mantém a Desk Flash e o código FL-00001: %s / %s' % (c['loja'], c['codigo']))
    # trocar a loja dele continua possivel, sem mudar o codigo
    abre(pg, CLI_D, '?id=%d' % idc)
    pg.evaluate("PARAM.aoSalvar = 'ficar'")
    pg.click('#btnEditarRegistro') if pg.evaluate("!!document.getElementById('btnEditarRegistro') && getComputedStyle(document.getElementById('btnEditarRegistro')).display !== 'none'") else None
    pg.wait_for_timeout(150)
    pg.evaluate("document.querySelector('#inputLoja .dropdown-select-btn').click(); Array.from(document.querySelectorAll('#inputLoja .dropdown-select-item')).filter(i => i.textContent.trim() === 'Desk Tech')[0].click();")
    pg.wait_for_timeout(120)
    pg.click('#btnSalvarCliente'); pg.wait_for_timeout(350)
    c = gravados(pg)['clientes'][0]
    ok(c['loja'] == 'Desk Tech' and c['codigo'] == 'FL-00001', 'trocar a loja dele para a Desk Tech continua possível e não muda o código: %s / %s' % (c['loja'], c['codigo']))
    abre(pg, CLI_D, '?id=%d' % idc)
    itens = pg.evaluate("Array.from(document.querySelectorAll('#inputLoja .dropdown-select-item')).map(i => i.textContent.trim())")
    ok('Desk Flash' not in itens and pg.inner_text('#inputLoja .dropdown-select-label').strip() == 'Desk Tech', 'depois de trocar de loja a opção Desk Flash some (cliente de outra loja): %s' % itens)
    pg.context.close()

    # Lojas Desk: nenhuma loja usa o FL
    pg = nova()
    abre(pg, LOJ_D, '?novo=1'); limpa_storage(pg)
    pg.evaluate("PARAM.aoSalvar = 'ficar'")
    pg.fill('#inputNomeLoja', 'Loja Nova')
    for v, quer in (('FL', 'O prefixo FL está reservado para a Desk Flash.'), ('fl', 'O prefixo FL está reservado para a Desk Flash.')):
        pg.fill('#inputPrefixoLoja', v); pg.click('#btnSalvarLoja'); pg.wait_for_timeout(250)
        ok(erro_visivel(pg, 'erroPrefixoLoja') and pg.inner_text('#erroPrefixoLoja').strip() == quer, 'Lojas Desk: o prefixo "%s" é recusado: "%s"' % (v, pg.inner_text('#erroPrefixoLoja').strip()))
    pg.fill('#inputPrefixoLoja', 'XZ'); pg.click('#btnSalvarLoja'); pg.wait_for_timeout(250)
    ok(not erro_visivel(pg, 'erroPrefixoLoja'), 'Lojas Desk: outro prefixo livre (XZ) continua valendo')
    pg.context.close()


def aviso(pg, raiz):
    return pg.evaluate("(r) => { const a = document.querySelector(r + ' .date-aviso'); return a ? a.textContent : null; }", raiz)


MEDE_AVISO = """(r) => {
  const a = document.querySelector(r + ' .date-aviso'), p = document.querySelector(r + ' .date-pop'), b = a.getBoundingClientRect();
  const lum = (c) => { const m = c.match(/[\\d.]+/g).map(Number).slice(0, 3).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]; };
  const cs = getComputedStyle(a);
  const l1 = lum(cs.color), l2 = lum(cs.backgroundColor);
  let preso = false;
  for (let el = a.parentElement; el && el !== document.body; el = el.parentElement) {
    const o = getComputedStyle(el);
    if (/(auto|scroll|hidden|clip)/.test(o.overflowX + ' ' + o.overflowY)) {
      const c = el.getBoundingClientRect();
      if (b.left < c.left - 0.5 || b.right > c.right + 0.5 || b.top < c.top - 0.5 || b.bottom > c.bottom + 0.5) preso = true;
    }
  }
  const campo = document.querySelector(r + ' input').getBoundingClientRect();
  return { visivel: a.textContent !== '' && b.width > 0 && b.height > 0, naTela: b.left >= 0 && b.top >= 0 && b.right <= innerWidth && b.bottom <= innerHeight,
           preso: preso, contraste: (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05), z: Number(cs.zIndex), zPop: Number(getComputedStyle(p).zIndex),
           raio: cs.borderRadius, raioPop: getComputedStyle(p).borderRadius, pos: cs.position, clique: cs.pointerEvents,
           abaixoDoCampo: Math.abs(b.top - campo.bottom - 4) < 3 && b.height < 80, papel: a.getAttribute('role'), vivo: a.getAttribute('aria-live'),
           texto: a.textContent, fundo: cs.backgroundColor, cor: cs.color };
}"""


def mede_aviso(pg, raiz):
    return pg.evaluate(MEDE_AVISO, raiz)


def fmt_br(d):
    return d.strftime('%d/%m/%Y')


def s6_regras():
    import datetime
    hoje = datetime.date.today()
    amanha = hoje + datetime.timedelta(days=1)
    ano = hoje.year
    pg = nova()
    abre(pg, CLI_D, '?novo=1'); limpa_storage(pg)
    pg.click('#tipoPessoaToggle button[data-tipo="fisica"]')
    S, R = '#inputDataNascimento', '#dfNascimento'
    MOT_DIA, MOT_MES, MOT_ANO = 'O dia vai de 01 a 31.', 'O mês vai de 01 a 12.', 'O ano vai de 1900 a 2099.'
    MOT_FUTURO = 'Data de nascimento no futuro não existe.'

    def zera():
        pg.evaluate("(s) => { const i = document.querySelector(s); i.value = ''; document.querySelectorAll('.date-aviso').forEach(a => { a.textContent = ''; }); }", S)   # so a conveniencia do teste: valor posto por codigo e aviso limpo
        foca_no_fim(pg, S)

    def digita(txt):
        zera(); pg.keyboard.type(txt); return valor(pg, S)

    def ate_recusa(txt):
        """Digita tecla por tecla e para na primeira que o campo recusa: devolve (valor, aviso). Sem recusa: (valor, None)."""
        zera()
        for ch in txt:
            antes = valor(pg, S)
            pg.keyboard.type(ch)
            if valor(pg, S) == antes:
                return antes, aviso(pg, R)
        return valor(pg, S), None

    # ----- o componente cria o aviso, no lugar certo e com o papel certo
    ok(pg.evaluate("(r) => { const a = document.querySelector(r + ' > .date-aviso'); return !!a && a.getAttribute('role') === 'status' && a.getAttribute('aria-live') === 'polite' && a.textContent === ''; }", R),
       'o componente cria o .date-aviso dentro do .date-field, vazio, com role="status" e aria-live="polite"')
    # ----- depois da recusa o campo trava: a data digitada inteira, sem olhar a tela, nunca vira OUTRA data
    for txt, quer in (('25/13/1996', '25/1'), ('32/01/1990', '3'), ('45/10/2001', '4'), ('31/02/1997', '31/0'), ('31021997', '31/0'),
                      ('00/05/2001', '0'), ('25/80/2156', '25/8'), ('29/02/2025', '29/02/202'), ('10/10/1899', '10/10/1'), ('25-13-1996', '25/1')):
        achou = digita(txt)
        ok(achou == quer, 'digitar "%s" inteira para na recusa e não vira outra data ("%s"): %r' % (txt, quer, achou))
    digita('25/13')
    ok(aviso(pg, R) == MOT_MES, 'a primeira recusa mostra só o motivo: "%s"' % aviso(pg, R))
    pg.keyboard.type('/')
    ok(valor(pg, S) == '25/1' and aviso(pg, R) == MOT_MES + ' Apague para corrigir.', 'a tecla seguinte não entra e o aviso diz o que fazer: "%s"' % aviso(pg, R))
    pg.keyboard.press('Backspace'); pg.keyboard.type('12/1996')
    ok(valor(pg, S) == '25/12/1996', 'apagar destrava, e a data certa entra: %s' % valor(pg, S))
    digita('25/13')
    pg.keyboard.press('Control+A'); pg.keyboard.type('05/03/1990')
    ok(valor(pg, S) == '05/03/1990', 'selecionar tudo e digitar de novo também destrava: %s' % valor(pg, S))
    digita('25/13')
    pg.evaluate("(s) => document.querySelector(s).blur()", S); pg.focus(S); pg.keyboard.press('End'); pg.keyboard.type('2/1996')
    ok(valor(pg, S) == '25/12/1996', 'sair do campo e voltar também destrava: %s' % valor(pg, S))
    digita('25/13')
    pg.keyboard.press('Home'); pg.keyboard.press('ArrowRight'); pg.keyboard.press('Delete'); pg.keyboard.press('End')
    pg.keyboard.press('Control+A'); pg.keyboard.press('Delete'); pg.keyboard.type('25011996')
    ok(valor(pg, S) == '25/01/1996', 'limpar o campo destrava: %s' % valor(pg, S))
    # ----- a digitacao e o aviso, regra por regra
    zera(); escuta(pg, S)
    foca_no_fim(pg, S)
    p = passos(pg, S, '25802156')
    ok(p[:4] == ['2', '25', '25/8', '25/8'] and p[-1] == '25/8', '"25802156": o 0 do mês 80 é recusado e o que vem depois também (o campo trava): %s' % p)
    ok(aviso(pg, R) == MOT_MES + ' Apague para corrigir.', 'o aviso diz o motivo: "%s"' % aviso(pg, R))
    n, v = leitura_escuta(pg)
    ok(n == 8, 'nenhum evento extra: 8 teclas, 8 eventos input (a recusa não dispara outro): %d' % n)
    pg.evaluate("(s) => { document.querySelector(s).blur(); }", S)
    ok(leitura_escuta(pg)[0] == 8, 'o aviso do blur também não dispara evento input')
    # dia
    for txt, quer in (('32', '3'), ('00', '0'), ('0/', '0'), ('45', '4'), ('99', '9')):
        ok(ate_recusa(txt) == (quer, MOT_DIA), 'dia "%s" é recusado (fica "%s", aviso "%s")' % (txt, quer, MOT_DIA))
    ok(digita('5') == '5', 'um dígito sozinho é livre ("5")')
    ok(digita('5/') == '05/', 'e "5/" ainda vira "05/"')
    ok(digita('5/1/1996') == '05/01/1996', '"5/1/1996" ainda funciona')
    ok(digita('31') == '31' and digita('01') == '01', 'dia 31 e dia 01 passam')
    # mes
    ok(ate_recusa('2513') == ('25/1', MOT_MES), 'mês 13 é recusado ("25/1" fica)')
    ok(ate_recusa('2500') == ('25/0', MOT_MES), 'mês 00 é recusado ("25/0" fica)')
    ok(digita('251') == '25/1' and digita('2512') == '25/12', 'mês 1 e mês 12 passam')
    # dia e mes que nao existem em ano nenhum
    for dm, rest in (('3102', '31/0'), ('3002', '30/0'), ('3104', '31/0'), ('3106', '31/0'), ('3109', '31/0'), ('3111', '31/1')):
        r = ate_recusa(dm)
        ok(r == (rest, '%s/%s não existe.' % (dm[:2], dm[2:])), '%s/%s não existe em ano nenhum: o último dígito é recusado (fica "%s", aviso "%s")' % (dm[:2], dm[2:], rest, r[1]))
    ok(digita('2902') == '29/02', '29/02 espera o ano (passa)')
    ok(digita('3101') == '31/01' and digita('3103') == '31/03' and digita('3012') == '30/12', '31/01, 31/03 e 30/12 passam')
    # ano
    for dig_, rest in (('250130', '25/01'), ('250121', '25/01/2'), ('250118', '25/01/1'), ('25012156', '25/01/2'), ('25011899', '25/01/1'), ('25013000', '25/01'), ('01012100', '01/01/2'), ('25010000', '25/01')):
        r = ate_recusa(dig_)
        ok(r == (rest, MOT_ANO), 'ano: "%s" recusa o que não pode virar 1900 a 2099 (fica "%s")' % (dig_, rest))
    ok(digita('25011900') == '25/01/1900' and digita('25011996') == '25/01/1996', 'os anos 1900 e 1996 passam (o 2099 passa nos campos comuns, abaixo; no nascimento ele é futuro)')
    # bissexto
    ok(digita('29022024') == '29/02/2024', '29/02/2024 (bissexto) é aceito')
    r = ate_recusa('29022025')
    ok(r == ('29/02/202', '29/02/2025 não existe.'), '29/02/2025 é recusado no último dígito (fica "29/02/202"): %s' % (r,))
    r = ate_recusa('29021900')
    ok(r == ('29/02/190', '29/02/1900 não existe.'), '29/02/1900 (século que não é bissexto) é recusado')
    ok(digita('29022000') == '29/02/2000', '29/02/2000 (divisível por 400) é aceito')
    # apagar nunca e bloqueado
    pg.fill(S, '25/12/1996'); poe_cursor(pg, S, 0)
    pg.keyboard.press('Delete')
    ok(valor(pg, S) == '51/21/996' and aviso(pg, R) == '', 'apagar nunca é bloqueado (mesmo deixando um texto sem sentido): "%s"' % valor(pg, S))
    pg.evaluate("(s) => { document.querySelector(s).value = '25/8'; }", S); foca_no_fim(pg, S)
    p = apaga_ate_vazio(pg, S)
    ok(p and p[-1] == '', 'Backspace até esvaziar funciona depois de uma recusa: %s' % p)
    # edicao no meio
    pg.fill(S, '25/12/1996'); poe_cursor(pg, S, 5)
    pg.keyboard.press('Backspace'); pg.keyboard.press('Backspace')
    ok(valor(pg, S) == '25/19/96', 'apagar "12" no meio de 25/12/1996 deixa "25/19/96" (apagar não é recusado): %s' % valor(pg, S))
    pg.keyboard.type('0')
    ok(valor(pg, S) == '25/01/996' and aviso(pg, R) == '', 'digitar "0" no meio: o resultado incompleto e ainda sem sentido não é recusado ("25/01/996"): %s' % valor(pg, S))
    pg.keyboard.type('1')
    ok(valor(pg, S) == '25/01/1996', 'digitar "1" completa 25/01/1996: %s' % valor(pg, S))
    # edicao no meio que completaria uma data impossivel: o valor e o cursor voltam
    pg.evaluate("(s) => { document.querySelector(s).value = '31/01/996'; }", S)
    poe_cursor(pg, S, 4)
    pg.keyboard.type('2')
    ok(estado(pg, S) == ['31/01/996', 4] and aviso(pg, R) == '31/02 não existe.', 'no meio, completando 31/02: o valor e o cursor voltam (31/01/996, posição 4), com o aviso: %s %s' % (estado(pg, S), aviso(pg, R)))
    # um 9o digito num campo cheio nao empurra a data para outra
    pg.fill(S, '25/01/1996'); poe_cursor(pg, S, 5)
    pg.keyboard.type('2')
    ok(estado(pg, S) == ['25/01/1996', 5], 'com 8 dígitos no campo, um 9º digitado no meio não troca a data (continua 25/01/1996, cursor onde estava): %s' % estado(pg, S))
    poe_cursor(pg, S, 2); pg.keyboard.type('1')
    ok(estado(pg, S) == ['25/01/1996', 2], 'nem no começo: %s' % estado(pg, S))
    poe_cursor(pg, S, 7); pg.keyboard.type('9')
    ok(estado(pg, S) == ['25/01/1996', 7], 'nem no ano, onde o dígito a mais daria outra data VÁLIDA (25/01/1999): continua 25/01/1996: %s' % estado(pg, S))
    foca_no_fim(pg, S); pg.keyboard.type('7')
    ok(valor(pg, S) == '25/01/1996', 'nem no fim')
    # selecionar tudo e digitar
    pg.fill(S, '25/01/1996')
    pg.evaluate("(s) => { const i = document.querySelector(s); i.focus(); i.select(); }", S)
    pg.keyboard.type('3')
    ok(valor(pg, S) == '3', 'selecionar tudo e digitar "3" troca o valor por "3": %s' % valor(pg, S))
    pg.evaluate("(s) => { const i = document.querySelector(s); i.value = '25/01/1996'; i.focus(); i.select(); }", S)
    pg.keyboard.type('32')
    ok(valor(pg, S) == '3', 'selecionar tudo e digitar um dia impossível ("32") deixa só o "3"')

    # colar
    def cola(txt, seleciona=True):
        # inserção de texto de verdade (CDP Input.insertText): dispara beforeinput e input, como a colagem; o execCommand so dispara o input (preenchimento automatico)
        pg.evaluate("([s, sel]) => { const i = document.querySelector(s); i.focus(); if (sel) i.select(); else i.setSelectionRange(i.value.length, i.value.length); }", [S, seleciona])
        pg.keyboard.insert_text(txt)
    pg.evaluate("(s) => { document.querySelector(s).value = '25/01/1996'; }", S)
    cola('31/02/2026')
    ok(valor(pg, S) == '25/01/1996' and aviso(pg, R) == '31/02 não existe.', 'colar uma data impossível sobre um valor válido mantém o que havia, com o aviso: %s' % valor(pg, S))
    cola('31022026')
    ok(valor(pg, S) == '25/01/1996', 'colar 31022026 também é recusado')
    cola('10/03/2001')
    ok(valor(pg, S) == '10/03/2001' and aviso(pg, R) == '', 'colar uma data válida troca o valor e some com o aviso: %s' % valor(pg, S))
    cola('1996-01-25')
    ok(valor(pg, S) == '25/01/1996', 'colar o ISO 1996-01-25 vira 25/01/1996')
    zera(); cola('31/02/2026', False)
    ok(valor(pg, S) == '' and aviso(pg, R) == '31/02 não existe.', 'colar uma data impossível num campo vazio deixa o campo vazio')
    pg.keyboard.type('25011996')
    ok(valor(pg, S) == '25/01/1996', 'e não trava o campo vazio (não há o que apagar): a data digitada em seguida entra: %s' % valor(pg, S))
    # Ctrl+V de verdade (insertFromPaste): recusa a data impossivel e nao trava o que vem depois
    pg.context.grant_permissions(['clipboard-read', 'clipboard-write'])
    def copia(txt):   # antes de digitar: copiar tira o foco do campo, e sair do campo destrava
        pg.evaluate("(t) => { const a = document.createElement('textarea'); a.value = t; document.body.appendChild(a); a.select(); document.execCommand('copy'); a.remove(); }", txt)
    copia('3/1996'); zera(); pg.keyboard.type('25/1'); pg.keyboard.press('Control+V')
    ok(valor(pg, S) == '25/1' and aviso(pg, R) == MOT_MES, 'Ctrl+V que faria o mês 13 é recusado: %r / %r' % (valor(pg, S), aviso(pg, R)))
    pg.keyboard.type('2/1996')
    ok(valor(pg, S) == '25/12/1996', 'a colagem recusada não trava: dá para seguir digitando: %s' % valor(pg, S))
    copia('2/1996'); digita('25/13'); pg.keyboard.press('Control+V')
    ok(valor(pg, S) == '25/1', 'no campo travado pela digitação, colar também não entra: %s' % valor(pg, S))
    pg.keyboard.type('/1996')
    ok(valor(pg, S) == '25/1', 'e colar não destrava: %s' % valor(pg, S))
    zera(); cola('3000-01-01', False)
    ok(valor(pg, S) == '' and aviso(pg, R) == MOT_ANO, 'colar um ano fora de 1900-2099 é recusado')
    # sem retrato (preenchimento automatico): o valor impossivel e limpo e aparece o aviso
    pg.evaluate("(s) => { const i = document.querySelector(s); i.value = '31/02/2026'; i.dispatchEvent(new Event('input', { bubbles: true })); }", S)
    ok(valor(pg, S) == '' and aviso(pg, R) == '31/02 não existe.', 'preenchimento automático com data impossível: o campo é limpo e o aviso aparece: "%s"' % valor(pg, S))
    pg.evaluate("(s) => { const i = document.querySelector(s); i.value = '25/80'; i.dispatchEvent(new Event('input', { bubbles: true })); }", S)
    ok(valor(pg, S) == '' and aviso(pg, R) == MOT_MES, 'preenchimento automático com um pedaço impossível ("25/80") também é limpo')
    pg.evaluate("(s) => { const i = document.querySelector(s); i.value = '25/01/1996'; i.dispatchEvent(new Event('input', { bubbles: true })); }", S)
    ok(valor(pg, S) == '25/01/1996' and aviso(pg, R) == '', 'preenchimento automático com data válida passa')
    # o calendario grava datas reais: nao passa pela recusa
    zera(); abre_cal(pg, R); pg.click(R + ' .date-opcao[data-ano="%d"]' % (ano - 30)); pg.wait_for_timeout(60); pg.click(R + ' .date-opcao[data-mes="1"]'); pg.wait_for_timeout(60)
    pg.click(R + ' .date-dia[data-iso="%d-02-10"]' % (ano - 30)); pg.wait_for_timeout(100)
    ok(valor(pg, S) == '10/02/%d' % (ano - 30), 'escolher o dia no calendário grava a data (a recusa não mexe nela): %s' % valor(pg, S))
    # ----- nascimento: nada de futuro (travarMax); a data de hoje passa
    r = digita(fmt_br(hoje).replace('/', ''))
    ok(r == fmt_br(hoje) and aviso(pg, R) == '', 'a data de hoje (%s) é aceita no nascimento' % fmt_br(hoje))
    r = ate_recusa(fmt_br(amanha).replace('/', ''))
    ok(r[1] == MOT_FUTURO and r[0] != fmt_br(amanha), 'a data de amanhã (%s) é recusada no nascimento: ficou "%s", aviso "%s"' % (fmt_br(amanha), r[0], r[1]))
    r = ate_recusa('0101' + str(ano + 1))
    ok(r[1] == MOT_FUTURO and not r[0].endswith(str(ano + 1)), 'o ano que vem é recusado (no último dígito, ou antes se o prefixo já passa): "%s"' % (r,))
    r = ate_recusa('0101' + str(ano + 10))
    ok(r[1] == MOT_FUTURO and not r[0].endswith(str(ano + 10)), 'um ano bem à frente é recusado: "%s"' % (r,))
    ok(digita('01011990') == '01/01/1990' and digita('3112' + str(ano - 1)) == '31/12/%d' % (ano - 1), 'datas passadas passam')
    # ----- campo comum: data futura e fora de min/max passam (a validacao e da tela)
    pg.evaluate("document.querySelectorAll('.date-aviso').forEach(a => { a.textContent = ''; })")
    R2, S2 = harness(pg, min='%d-01-01' % (ano + 5), max='%d-01-01' % (ano - 5), motivoMax='Depois do máximo.')
    foca_no_fim(pg, S2)
    pg.keyboard.type('3112' + str(ano + 1))
    ok(valor(pg, S2) == '31/12/%d' % (ano + 1) and aviso(pg, R2) == '', 'campo comum: uma data futura é aceita, mesmo depois do max (a tela valida ao salvar): %s' % valor(pg, S2))
    pg.fill(S2, ''); foca_no_fim(pg, S2); pg.keyboard.type('01012000')
    ok(valor(pg, S2) == '01/01/2000', 'campo comum: uma data antes do min também passa')
    pg.fill(S2, ''); foca_no_fim(pg, S2); pg.keyboard.type('3102')
    ok(valor(pg, S2) == '31/0', 'campo comum: o que não existe é recusado como em qualquer campo')
    pg.fill(S2, ''); foca_no_fim(pg, S2); pg.keyboard.type('31122099')
    ok(valor(pg, S2) == '31/12/2099', 'campo comum: o ano 2099 passa')
    pg.evaluate("document.querySelectorAll('[id^=hDf]').forEach(e => e.parentElement.remove())")   # o campo de teste sai da página (e das fotos)
    # ----- o aviso: tempo, proxima edicao, posicao, contraste e temas
    zera(); pg.keyboard.type('32')
    m = mede_aviso(pg, R)
    ok(m['visivel'] and m['papel'] == 'status' and m['vivo'] == 'polite' and m['texto'] == MOT_DIA, 'o aviso aparece com o texto, role="status" e aria-live="polite": %s' % m['texto'])
    ok(m['pos'] == 'absolute' and m['abaixoDoCampo'] and m['clique'] == 'none', 'o aviso é absoluto, logo abaixo do campo e não pega clique (nada pula nem fica coberto)')
    ok(m['raio'] == m['raioPop'] and m['z'] > m['zPop'], 'os cantos são os do popover (%s) e ele fica por cima do calendário (z %d > %d)' % (m['raio'], m['z'], m['zPop']))
    for escuro in (False, True):
        tema(pg, escuro); pg.wait_for_timeout(500)    # as cores do tema transitam: espera assentar antes de medir
        zera(); pg.keyboard.type('32')
        m = mede_aviso(pg, R)
        nome_t = 'escuro' if escuro else 'claro'
        ok(m['naTela'] and not m['preso'], 'tema %s: o aviso fica dentro da tela e não é cortado por nenhum painel' % nome_t)
        ok(m['contraste'] >= 4.5, 'tema %s: contraste do texto do aviso %.1f (mínimo 4,5, AA)' % (nome_t, m['contraste']))
        if FOTOS: pg.screenshot(path=os.path.join(FOTOS, 'aviso_nascimento_%s.png' % nome_t))
    tema(pg, False)
    zera(); pg.keyboard.type('32'); pg.keyboard.press('Backspace')
    ok(aviso(pg, R) == '', 'apagar (edição aceita) faz o aviso sumir na hora')
    zera(); pg.keyboard.type('3'); pg.keyboard.type('2')
    ok(aviso(pg, R) == MOT_DIA, 'depois de uma edição aceita ("3"), a recusa ("2") mostra o aviso de novo')
    pg.keyboard.type('9')
    ok(aviso(pg, R) == MOT_DIA + ' Apague para corrigir.', 'outra tecla seguida ("39") mantém o motivo e diz para apagar')
    pg.wait_for_timeout(3400)
    ok(aviso(pg, R) == '', 'o aviso some sozinho depois de uns 3 segundos')
    # calendario aberto: o aviso fica por cima
    zera(); abre_cal(pg, R); pg.click(S); foca_no_fim(pg, S); pg.keyboard.type('32')
    m = mede_aviso(pg, R)
    ok(pop(pg, R)['aberto'] and m['visivel'] and m['z'] > m['zPop'], 'com o calendário aberto, o aviso aparece e fica por cima dele')
    pg.keyboard.press('Escape')
    # ----- ao sair do campo
    zera(); pg.keyboard.type('2501')
    escuta(pg, S)
    pg.evaluate("(s) => { document.querySelector(s).blur(); }", S)
    ok(aviso(pg, R) == 'Complete a data: DD/MM/AAAA.' and valor(pg, S) == '25/01' and leitura_escuta(pg)[0] == 0, 'ao sair do campo com a data incompleta: "Complete a data: DD/MM/AAAA.", sem mudar o valor e sem evento: "%s"' % aviso(pg, R))
    zera(); pg.keyboard.press('Tab'); pg.wait_for_timeout(50)
    ok(aviso(pg, R) == '', 'sair do campo vazio não avisa')
    zera(); pg.keyboard.type('25011996'); pg.evaluate("(s) => { document.querySelector(s).blur(); }", S)
    ok(aviso(pg, R) == '', 'sair do campo com a data completa e válida não avisa')
    pg.evaluate("(s) => { const i = document.querySelector(s); i.value = '31/02/2026'; i.focus(); i.blur(); }", S)
    ok(aviso(pg, R) == '31/02 não existe.' and valor(pg, S) == '31/02/2026', 'sair com uma data impossível posta por código: o aviso diz o motivo e o valor não muda (a tela reprova ao salvar)')
    zera(); pg.keyboard.type('2501'); pg.click(R + ' .date-btn'); pg.wait_for_timeout(120)
    ok(aviso(pg, R) == '' and pop(pg, R)['aberto'], 'ir do campo para o ícone do calendário não avisa (o foco continua dentro do componente)')
    pg.click(R + ' .date-opcao[data-ano="%d"]' % (ano - 30)); pg.wait_for_timeout(50)
    ok(aviso(pg, R) == '', 'escolher o ano no calendário aberto não avisa')
    pg.keyboard.press('Escape')
    # ----- a validacao da tela ao salvar nao foi enfraquecida
    pg.evaluate("(s) => { document.querySelector(s).value = '31/02/1990'; }", S)
    pg.fill('#inputNome', 'Joao da Silva'); pg.evaluate("PARAM.aoSalvar = 'ficar'")
    pg.click('#btnSalvarCliente'); pg.wait_for_timeout(300)
    ok(erro_visivel(pg, 'erroNascimento') and gravados(pg) is None, 'a validação de Clientes ao salvar segue reprovando a data impossível posta por código: "%s"' % pg.inner_text('#erroNascimento'))
    pg.evaluate("([s, v]) => { document.querySelector(s).value = v; }", [S, fmt_br(amanha)])
    pg.click('#btnSalvarCliente'); pg.wait_for_timeout(300)
    ok(erro_visivel(pg, 'erroNascimento') and gravados(pg) is None, 'e o nascimento no futuro posto por código também')
    pg.context.close()

    # ----- o aviso dentro de painel lateral: PDV (cadastro rapido) e Comissoes detalhe
    pg = nova()
    abre(pg, PDV)
    pg.evaluate("localStorage.removeItem('deskPdv'); localStorage.removeItem('deskClientesGravados'); localStorage.setItem('deskParametros', JSON.stringify({ pdvDescontoAVista: false }))")
    pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(600)
    pg.evaluate("document.getElementById('btnAbrirCaixa').click()"); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#abrirLoja .dropdown-select-btn').click()"); pg.wait_for_timeout(120)
    pg.evaluate("document.querySelector('#abrirLoja .dropdown-select-item[data-value=\"2\"]').click()"); pg.wait_for_timeout(120)
    pg.fill('#abrirTroco', '150'); pg.evaluate("document.getElementById('btnConfirmarAbertura').click()"); pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('btnCliente').click()"); pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('btnNovoCliente').click()"); pg.wait_for_timeout(250)
    RP, SP_ = '#dfNovoCliNasc', '#novoCliNasc'
    pg.fill(SP_, ''); foca_no_fim(pg, SP_); pg.keyboard.type('33')
    ok(valor(pg, SP_) == '3' and aviso(pg, RP) == MOT_DIA, 'PDV: a mesma regra vale no cadastro rápido (dia 33 recusado)')
    for escuro in (False, True):
        tema(pg, escuro); pg.wait_for_timeout(500)
        pg.fill(SP_, ''); foca_no_fim(pg, SP_); pg.keyboard.type('33')
        m = mede_aviso(pg, RP)
        ok(m['visivel'] and m['naTela'] and not m['preso'] and m['contraste'] >= 4.5, 'PDV, tema %s: o aviso aparece inteiro dentro do painel lateral (não é cortado), contraste %.1f' % ('escuro' if escuro else 'claro', m['contraste']))
        if FOTOS: pg.screenshot(path=os.path.join(FOTOS, 'aviso_pdv_painel_%s.png' % ('escuro' if escuro else 'claro')))
    pg.context.close()
    pg = nova()
    abre(pg, COM, '', 700); limpa_storage(pg)
    pg.evaluate("document.getElementById('pgDrawer').classList.add('open'); document.getElementById('pgBackdrop') && document.getElementById('pgBackdrop').classList.add('open')")
    pg.wait_for_timeout(450)
    pg.fill('#pgVenc', ''); foca_no_fim(pg, '#pgVenc'); pg.keyboard.type('32')
    m = mede_aviso(pg, '#dfPgVenc')
    ok(m['visivel'] and m['naTela'] and not m['preso'], 'Comissões detalhe: o aviso do vencimento aparece inteiro dentro do painel lateral: %s' % {k: m[k] for k in ('naTela', 'preso', 'texto')})
    pg.context.close()
    # ----- 390 px de largura
    pg = nova(390, 800)
    abre(pg, CLI_D, '?novo=1'); limpa_storage(pg)
    pg.click('#tipoPessoaToggle button[data-tipo="fisica"]')
    pg.evaluate("(s) => document.querySelector(s).scrollIntoView({block: 'center'})", S)
    pg.fill(S, ''); foca_no_fim(pg, S); pg.keyboard.type('32')
    m = mede_aviso(pg, R)
    ok(m['visivel'] and m['naTela'] and not m['preso'], 'em 390 px de largura o aviso cabe na tela: %s' % {k: m[k] for k in ('naTela', 'preso')})
    pg.context.close()


# =============================================================== a execucao
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)

    if secao(1, 'O componente e igual nas 24 telas; todo campo de data editavel o usa'):
        s1_copias_e_inventario()
    if secao(2, 'A mascara ao digitar: so numeros, barras sozinhas, Backspace livre, cursor no lugar'):
        s2_mascara()
    if secao(3, 'As tres visoes do calendario: anos, meses e dias; limites, teclado, popover estavel'):
        s3_visoes()
    if secao(4, 'As telas: PDV, Pedido, Movimentacao, Contas a pagar, Promocoes e Comissoes'):
        s4_telas()
    if secao(5, 'A Desk Flash sai da Loja de cadastro; o FL fica reservado'):
        s5_desk_flash()
    if secao(6, 'Data que nao existe: a digitacao e a colagem recusam, com aviso; nascimento sem futuro; aviso ao sair do campo'):
        s6_regras()
    if secao(7, 'Sem erro de JS'):
        ok(not erros, 'nenhum erro de JS nas telas visitadas: %s' % (erros[:3] or 'nenhum'))

    # ============================================================ [7] defeitos plantados
    if secao(8, 'Defeitos plantados: copias das telas com o defeito reprovam a secao'):
        tmp = tempfile.mkdtemp(prefix='desk-campos-data-')
        try:
            def copia_nova():
                dest = os.path.join(tmp, 'c%d' % len(os.listdir(tmp)))
                shutil.copytree(os.path.join(PASTA, 'telas'), os.path.join(dest, 'telas'))
                return dest

            def planta(dest, arq, a, bb):
                caminho = localiza.onde(arq).replace(PASTA, dest)
                t = open(caminho, encoding='utf-8', newline='').read()
                assert t.count(a) == 1, (arq, a, t.count(a))
                open(caminho, 'w', encoding='utf-8', newline='').write(t.replace(a, bb))

            def reprova(nome, dest, secao_fn):
                COPIA[0] = dest; prova[0] = []
                try:
                    secao_fn()
                    n = len(prova[0]); exemplo = prova[0][0][:90] if n else ''
                finally:
                    COPIA[0] = None; prova[0] = None
                ok(n > 0, '%s: a seção reprova na cópia com o defeito (%d falhas; ex.: %s)' % (nome, n, exemplo))

            # controle: a copia sem defeito passa
            dest = copia_nova()
            COPIA[0] = dest; prova[0] = []
            try:
                s2_mascara(); s3_visoes(); s6_regras()
                n = len(prova[0])
            finally:
                COPIA[0] = None; prova[0] = None
            ok(n == 0, 'controle: a cópia sem defeito passa nas seções 2, 3 e 6 (%d falhas)' % n)

            d = copia_nova()
            planta(d, CLI_D, "if (apagando && r && r.ini === r.fim && dig(bruto) === dig(r.v)) {", "if (false) {")
            reprova('DEFEITO 1 (a barra prende o Backspace)', d, s2_mascara)

            d = copia_nova()
            planta(d, CLI_D, "const c = fimDoTexto ? fmt.length : posDepoisDeDigitos(fmt, n, passaBarra);", "const c = fmt.length;")
            reprova('DEFEITO 2 (o cursor pula para o fim ao editar no meio)', d, s2_mascara)

            d = copia_nova()
            planta(d, CLI_D, "mesVisivel = criarMes(Number(b.getAttribute('data-ano')), mes); visao = 'meses';",
                   "mesVisivel = criarMes(Number(b.getAttribute('data-ano')), mes); visao = 'meses'; input.value = '01/01/' + b.getAttribute('data-ano');")
            reprova('DEFEITO 3 (escolher o ano grava o campo)', d, s3_visoes)

            d = copia_nova()
            planta(d, CLI_D, "motivoFora(ano + '-' + pad(m + 1) + '-01', ano + '-' + pad(m + 1) + '-' + pad(ultimoDia))", "''")
            reprova('DEFEITO 4 (o limite é ignorado na visão dos meses)', d, s3_visoes)

            d = copia_nova()
            planta(d, CLI_D, "const iso = t.match(/^(\\d{4})-(\\d{1,2})-(\\d{1,2})$/);", "const iso = null;")
            reprova('DEFEITO 5 (o formato ISO colado não é convertido)', d, s2_mascara)

            d = copia_nova()
            planta(d, CLI_D, "            <div class=\"dropdown-select-item\" data-value=\"desk_flix\">Desk Flix</div>\n",
                   "            <div class=\"dropdown-select-item\" data-value=\"desk_flix\">Desk Flix</div>\n            <div class=\"dropdown-select-item\" data-value=\"desk_flash\">Desk Flash</div>\n")
            reprova('DEFEITO 6 (a Desk Flash volta para a Loja de cadastro)', d, s5_desk_flash)

            d = copia_nova()
            planta(d, CLI_D, "      if (input.disabled || input.readOnly) return;\n      if (pop.classList.contains('open')) fechar(); else abrir();", "      if (pop.classList.contains('open')) fechar(); else abrir();")
            reprova('DEFEITO 7 (o ícone abre o calendário de um campo travado)', d, s2_mascara)

            # ---- a data que nao existe (30/nov/2026): cada defeito reprova a secao 6
            d = copia_nova()
            planta(d, CLI_D, "if (dd.length === 2 && (Number(dd) < 1 || Number(dd) > 31)) return 'O dia vai de 01 a 31.';", "")
            reprova('DEFEITO 8 (dia 32 deixa de ser recusado)', d, s6_regras)

            d = copia_nova()
            planta(d, CLI_D, "const max = op.travarMax ? limite(op.max) : null;", "const max = null;")
            reprova('DEFEITO 9 (o nascimento volta a aceitar o futuro: travarMax sem efeito)', d, s6_regras)

            d = copia_nova()
            planta(d, CLI_D, "if (motivo && (dig(fmt).length >= 8 || !(r && dig(bruto.slice(pos)).length))) { recusar(r, motivo); return; }", "if (motivo) { recusar(r, motivo); return; }")
            reprova('DEFEITO 10 (a edição no meio é recusada em estado parcial: apagar 12 e digitar 0 trava)', d, s6_regras)

            d = copia_nova()
            planta(d, CLI_D, "!bissexto(Number(aa))", "false")
            reprova('DEFEITO 11 (29/02/2025 volta a passar)', d, s6_regras)

            d = copia_nova()
            planta(d, CLI_D, "aviso.className = 'date-aviso'; aviso.setAttribute('role', 'status'); aviso.setAttribute('aria-live', 'polite');", "aviso.className = 'date-aviso';")
            reprova('DEFEITO 12 (o aviso perde o role="status" e o aria-live)', d, s6_regras)

            d = copia_nova()
            planta(d, CLI_D, "if (t && !isoDoInput()) avisar(motivoImpossivel(t) || 'Complete a data: DD/MM/AAAA.');", "")
            reprova('DEFEITO 13 (ao sair do campo com a data pela metade não avisa)', d, s6_regras)

            d = copia_nova()
            planta(d, CLI_D, "if (r && dig(bruto).length > 8 && dig(r.v).length >= 8 && !dig(r.v.slice(r.ini, r.fim)).length) { recusar(r); return; }", "")
            reprova('DEFEITO 14 (um 9º dígito no meio de um campo cheio troca a data por outra)', d, s6_regras)

            d = copia_nova()
            planta(d, CLI_D, "travado = r && motivo && r.v && !/Paste|Drop/.test(r.tipo) ? { v: r.v, pos: r.ini, motivo: motivo } : null;", "travado = null;")
            reprova('DEFEITO 15 (sem a trava: 25/13/1996 vira 25/01/1996)', d, s6_regras)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    b.close()

print('\n%d asserções · FALHAS: %d' % (total[0], len(falhas)))
for f in falhas:
    print(' - ' + f)
sys.exit(1 if falhas else 0)
