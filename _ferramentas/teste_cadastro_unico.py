# -*- coding: utf-8 -*-
# O cadastro unico de clientes (28/nov/2026, §14.125), decidido em docs/plano-integracao-deskflix-erp.md, parte 6:
#   [1] arrumarNomePessoa, limparEspacos e nomeChave (10 casos) e o bloco igual nas cinco telas;
#   [2] ao sair do campo o nome se arruma (cliente, vendedor, fornecedor); empresa so perde os espacos sobrando;
#   [3] a busca das listas ignora acento e maiuscula ("joao" acha "João");
#   [4] cliente: CPF e CNPJ opcionais; pessoa fisica pede nome e sobrenome e nascimento; empresa nao pede nascimento; nomeChave gravado;
#   [5] o codigo sai ao salvar, com o prefixo da loja, em sequencia por loja; trocar a loja nao muda o codigo; apagar nao devolve o numero;
#       os 14 exemplos foram convertidos; a ficha mostra "Codigos nas lojas";
#   [6] Lojas Desk: o Desk Flix e a quarta loja (Assinatura digital), todas tem o prefixo (2 letras, unico, obrigatorio); a Loja de cadastro do cliente: sem Matriz, com Flix e sem a Desk Flash (30/nov/2026; o FL fica reservado);
#   [7] cadastro rapido do PDV: mesmas regras, e a loja e a do PDV;
#   [8] cadastro rapido do Pedido de Venda: mesmas regras, e a loja e a do pedido;
#   [9] sem erro de JS;
#   [10] DEFEITO PLANTADO: uma copia da pagina com o defeito reprova a secao (nomeChave sem maiuscula; busca sem acento; codigo sem o contador).
# Roda no servidor de preview (porta 3000, `node servidor.js`) e respeita DESK_PASTA.
from playwright.sync_api import sync_playwright
import os, re, glob, sys, shutil, tempfile
import localiza
PASTA = os.environ.get('DESK_PASTA') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PASTA)
_ch = glob.glob('/opt/pw-browsers/chromium*/chrome-linux/chrome') + glob.glob('/opt/pw-browsers/chromium*/chrome-linux*/chrome')
CHROME = _ch[0] if _ch else None
SO = (sys.argv[1:] or [''])[0]

CLI_D, CLI_L = 'pagina-cadastros-clientes-detalhe.html', 'pagina-cadastros-clientes.html'
VEN_D, VEN_L = 'pagina-cadastros-vendedores-detalhe.html', 'pagina-cadastros-vendedores.html'
FOR_D, FOR_L = 'pagina-cadastros-fornecedores-detalhe.html', 'pagina-cadastros-fornecedores.html'
LOJ_D, LOJ_L = 'pagina-cadastros-lojas-desk-detalhe.html', 'pagina-cadastros-lojas-desk.html'
PDV, PED = 'pagina-vendas-pdv.html', 'pagina-vendas-pedidos-detalhe.html'

falhas = []
total = [0]
def ok(c, m):
    total[0] += 1
    cod = sys.stdout.encoding or 'utf-8'
    print((('  ok   ' if c else '  FALHA ') + m).encode(cod, 'replace').decode(cod))
    if not c: falhas.append(m)

def secao(n, titulo):
    if SO and SO != str(n):
        return False
    print('\n[%d] %s' % (n, titulo))
    return True

def texto(arq):
    return open(localiza.onde(arq), encoding='utf-8', newline='').read().replace(chr(13), '')

def bloco(arq, ini, fim):
    t = texto(arq)
    i = t.index(ini); j = t.index(fim, i)
    return t[i:j]

CASOS_NOME = [
    ('joão DA conceição', 'João da Conceição'),
    ('MARIA DOS SANTOS', 'Maria dos Santos'),
    ("d'ávila", "D'Ávila"),
    ('  joão   DA  conceição ', 'João da Conceição'),
    ('da silva', 'Da Silva'),
    ('ana-maria souza', 'Ana-Maria Souza'),
    ('josé DE almeida E silva', 'José de Almeida e Silva'),
    ('ÁLVARO NUNES DI PAOLO', 'Álvaro Nunes di Paolo'),
    ("o'connor", "O'Connor"),
    ('   ', ''),
]
CHAVES = [('João da Conceição', 'JOAO DA CONCEICAO'), ("D'Ávila", "D'AVILA"), ('  josé   ÁLVARO  ', 'JOSE ALVARO'), ('Ação Ñandú', 'ACAO NANDU')]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    erros = []

    def nova(w=1280, h=900):
        ctx = b.new_context(viewport={'width': w, 'height': h})
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: erros.append(str(e)[:160]))
        pg.on('dialog', lambda d: d.dismiss())
        return pg

    def abre(pg, arq, q='', espera=450):
        pg.goto(localiza.http(arq) + q); pg.wait_for_load_state('load'); pg.wait_for_timeout(espera)

    def limpa(pg):
        pg.evaluate("localStorage.clear(); sessionStorage.clear()")

    def loja_escolhe(pg, raiz, rotulo):
        pg.evaluate("([r, t]) => { document.querySelector('#' + r + ' .dropdown-select-btn').click(); Array.from(document.querySelectorAll('#' + r + ' .dropdown-select-item')).filter(i => i.textContent.trim() === t)[0].click(); }", [raiz, rotulo])
        pg.wait_for_timeout(150)

    def gravados(pg):
        return pg.evaluate("JSON.parse(localStorage.getItem('deskClientesGravados') || 'null')")

    def erro_visivel(pg, id_):
        return pg.evaluate("(i) => { const e = document.getElementById(i); return !!e && e.classList.contains('show') && e.getClientRects().length > 0; }", id_)

    def cliente_novo(pg, tipo, nome, nasc='', doc='', loja=None, cru=False):
        """Abre o cadastro novo, preenche e salva (o modo 'ficar' mantem a pagina para ler o resultado). `cru`: o nascimento e posto por codigo,
        como a tela grava (digitando, o campo recusa data que nao existe)."""
        abre(pg, CLI_D, '?novo=1')
        pg.evaluate("PARAM.aoSalvar = 'ficar'")
        pg.click('#tipoPessoaToggle button[data-tipo="%s"]' % tipo)
        pg.fill('#inputNome', nome)
        if nasc and cru:
            pg.evaluate("(v) => { document.querySelector('#inputDataNascimento').value = v; }", nasc)
        elif nasc:
            pg.fill('#inputDataNascimento', nasc)   # o campo mora em Dados Gerais, na linha do nome (28/nov/2026)
        if doc: pg.fill('#inputDocumento', doc)
        if loja: loja_escolhe(pg, 'inputLoja', loja)
        pg.click('#btnSalvarCliente'); pg.wait_for_timeout(300)

    # ============================================================ [1] as funcoes
    if secao(1, 'arrumarNomePessoa, limparEspacos e nomeChave'):
        pg = nova()
        for arq in (CLI_D, VEN_D, FOR_D, PDV, PED):
            abre(pg, arq)
            r = pg.evaluate("(c) => c.map(x => arrumarNomePessoa(x[0]))", CASOS_NOME)
            ok(r == [q for _, q in CASOS_NOME], '%s: %d casos de arrumarNomePessoa' % (arq, len(CASOS_NOME)) + ('' if r == [q for _, q in CASOS_NOME] else ': %s' % r))
            r = pg.evaluate("(c) => c.map(x => nomeChave(x[0]))", CHAVES)
            ok(r == [q for _, q in CHAVES], '%s: nomeChave em MAIÚSCULAS, sem acento e com espaço simples: %s' % (arq, r))
            ok(pg.evaluate("limparEspacos('  Distribuidora   Nordeste  LTDA  S/A ')") == 'Distribuidora Nordeste LTDA S/A', '%s: limparEspacos só tira os espaços das pontas e junta os duplos (LTDA e S/A ficam)' % arq)
        ini, fim = '// ===== NOME DE PESSOA (bloco comum', '// ===== FIM DO BLOCO NOME DE PESSOA'
        blocos = [bloco(a, ini, fim) for a in (CLI_D, VEN_D, FOR_D, PDV, PED)]
        ok(len(set(blocos)) == 1, 'o bloco NOME DE PESSOA é igual nas cinco telas (%d cópias distintas)' % len(set(blocos)))
        ini, fim = '// ===== CLIENTES GRAVADOS E CODIGO POR LOJA (bloco comum', '// ===== FIM DO BLOCO CLIENTES GRAVADOS'
        blocos = [bloco(a, ini, fim) for a in (CLI_D, PDV, PED)]
        ok(len(set(blocos)) == 1, 'o bloco CLIENTES GRAVADOS E CODIGO POR LOJA é igual nas três telas que gravam (%d cópias distintas)' % len(set(blocos)))
        abre(pg, CLI_L)
        mx = pg.evaluate("(() => { const m = {}; CLIENTES.forEach(c => { const [p, n] = c.codigo.split('-'); m[p] = Math.max(m[p] || 0, Number(n)); }); return m; })()")
        abre(pg, CLI_D)
        ex = pg.evaluate("EXEMPLOS_ATE")
        ok(all(ex.get(k, 0) == mx.get(k, 0) for k in set(ex) | set(mx)), 'EXEMPLOS_ATE (o contador de partida) bate com o maior código de cada loja nos exemplos: %s / %s' % (ex, mx))
        pg.context.close()

    # ============================================================ [2] ao sair do campo
    if secao(2, 'Ao sair do campo o nome se arruma; empresa so perde os espacos'):
        pg = nova()
        abre(pg, CLI_D, '?novo=1')
        pg.click('#tipoPessoaToggle button[data-tipo="fisica"]')
        pg.fill('#inputNome', '  joão DA  conceição '); pg.locator('#inputNome').blur(); pg.wait_for_timeout(100)
        ok(pg.input_value('#inputNome') == 'João da Conceição', 'cliente pessoa física: "  joão DA  conceição " vira "%s"' % pg.input_value('#inputNome'))
        pg.click('#tipoPessoaToggle button[data-tipo="juridica"]')
        pg.fill('#inputNome', '  distribuidora   NORDESTE  ltda  me '); pg.locator('#inputNome').blur(); pg.wait_for_timeout(100)
        ok(pg.input_value('#inputNome') == 'distribuidora NORDESTE ltda me', 'cliente empresa: a razão social NÃO passa pela função (siglas e minúsculas ficam), só os espaços: "%s"' % pg.input_value('#inputNome'))
        pg.fill('#inputNomeFantasia', ' Dist   Nordeste  '); pg.locator('#inputNomeFantasia').blur(); pg.wait_for_timeout(100)
        ok(pg.input_value('#inputNomeFantasia') == 'Dist Nordeste', 'cliente empresa: o nome fantasia só perde os espaços')
        abre(pg, VEN_D, '?novo=1')
        pg.fill('#inputNomeVendedor', 'maria DE  souza'); pg.locator('#inputNomeVendedor').blur(); pg.wait_for_timeout(100)
        ok(pg.input_value('#inputNomeVendedor') == 'Maria de Souza', 'vendedor pessoa física: "%s"' % pg.input_value('#inputNomeVendedor'))
        pg.click('#tipoPessoaToggle button[data-tipo="juridica"]')
        pg.fill('#inputNomeVendedor', '  M&M  representações  LTDA '); pg.locator('#inputNomeVendedor').blur(); pg.wait_for_timeout(100)
        ok(pg.input_value('#inputNomeVendedor') == 'M&M representações LTDA', 'vendedor pessoa jurídica: só os espaços: "%s"' % pg.input_value('#inputNomeVendedor'))
        abre(pg, FOR_D, '?novo=1')
        pg.click('#tipoPessoaToggle button[data-tipo="fisica"]')
        pg.fill('#inputNome', 'josé   da SILVA'); pg.locator('#inputNome').blur(); pg.wait_for_timeout(100)
        ok(pg.input_value('#inputNome') == 'José da Silva', 'fornecedor pessoa física: "%s"' % pg.input_value('#inputNome'))
        pg.click('#tipoPessoaToggle button[data-tipo="juridica"]')
        pg.fill('#inputNome', ' TechParts   DISTRIBUIDORA  '); pg.locator('#inputNome').blur(); pg.wait_for_timeout(100)
        ok(pg.input_value('#inputNome') == 'TechParts DISTRIBUIDORA', 'fornecedor empresa: só os espaços: "%s"' % pg.input_value('#inputNome'))
        # o fornecedor segue exigindo o CNPJ (a entrada de nota depende dele) e grava o nomeChave ao salvar
        abre(pg, FOR_D, '?novo=1'); pg.evaluate("PARAM.aoSalvar = 'ficar'")
        pg.click('#tipoPessoaToggle button[data-tipo="fisica"]')
        pg.fill('#inputNome', 'joão da  conceição'); pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(250)
        ok(erro_visivel(pg, 'erroDocumento'), 'fornecedor sem documento continua barrado (a entrada de nota depende dele)')
        pg.fill('#inputDocumento', '111.222.333-44'); pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(300)
        g = pg.evaluate("JSON.parse(localStorage.getItem('deskNomesChave') || '{}')")
        ok(list((g.get('fornecedores') or {}).values()) == [{'nome': 'João da Conceição', 'nomeChave': 'JOAO DA CONCEICAO'}], 'fornecedor: o nomeChave foi gravado com o registro: %s' % g)
        abre(pg, VEN_D, '?novo=1'); pg.evaluate("PARAM.aoSalvar = 'ficar'")
        pg.fill('#inputNomeVendedor', 'ana  PAULA lima'); pg.click('#btnSalvarVendedor'); pg.wait_for_timeout(300)
        pg.fill('#inputNovaSenha', 'senha-bem-grande-1'); pg.fill('#inputConfirmaSenha', 'senha-bem-grande-1'); pg.fill('#inputSenhaGerente', '1234')
        pg.click('#btnCriarSenha'); pg.wait_for_timeout(300)
        g = pg.evaluate("JSON.parse(localStorage.getItem('deskNomesChave') || '{}')")
        ok(list((g.get('vendedores') or {}).values()) == [{'nome': 'Ana Paula Lima', 'nomeChave': 'ANA PAULA LIMA'}], 'vendedor: o nomeChave foi gravado com o registro: %s' % g)
        pg.context.close()

    # ============================================================ [3] busca sem acento
    if secao(3, 'A busca das listas ignora acento e maiuscula'):
        pg = nova()
        for arq, const, filtro in ((CLI_L, 'CLIENTES', None), (VEN_L, 'VENDEDORES', 'todos'), (FOR_L, 'FORNECEDORES', None)):
            abre(pg, arq)
            if filtro: pg.click('[data-filtro="%s"]' % filtro); pg.wait_for_timeout(150)
            pg.evaluate("(c) => { const o = JSON.parse(JSON.stringify(%s[0])); o.id = 9001; o.nome = 'João da Conceição'; o.codigo = o.codigo || 'X'; o.documento = o.documento || ''; o.excluido = false; o.situacao = 'ativo'; o.status = 'ativo'; %s.push(o); }" % (const, const), const)
            for q in ('joao', 'JOAO DA', 'conceicao', 'joão'):
                pg.fill('#campoBusca', q); pg.wait_for_timeout(250)
                nomes = pg.evaluate("Array.from(document.querySelectorAll('.main [class$=\"-nome-row\"]')).map(e => e.textContent)")
                ok(any('João da Conceição' in n for n in nomes), '%s: "%s" acha "João da Conceição"' % (arq, q))
            pg.fill('#campoBusca', 'xyzxyz'); pg.wait_for_timeout(200)
            ok(pg.evaluate("document.querySelectorAll('.main [class$=\"-nome-row\"]').length") == 0, '%s: texto que não existe não acha ninguém' % arq)
        abre(pg, CLI_L)
        pg.fill('#campoBusca', 'patricia'); pg.wait_for_timeout(250)
        ok(any('Patrícia Farias' in n for n in pg.evaluate("Array.from(document.querySelectorAll('.cliente-nome')).map(e => e.textContent)")), 'Clientes de exemplo: "patricia" acha "Patrícia Farias"')
        abre(pg, FOR_L)
        pg.fill('#campoBusca', 'moveis'); pg.wait_for_timeout(250)
        ok(pg.evaluate("document.body.innerText.indexOf('Móveis Nordeste') >= 0"), 'Fornecedores de exemplo: "moveis" acha "Móveis Nordeste Ltda"')
        pg.context.close()

    # ============================================================ [4] regras do cliente
    if secao(4, 'Cliente: CPF e CNPJ opcionais; pessoa fisica pede nome completo e nascimento; empresa pede razao social'):
        pg = nova()
        abre(pg, CLI_D, '?novo=1'); limpa(pg)
        cliente_novo(pg, 'fisica', 'joão', '10/05/1990')
        ok(erro_visivel(pg, 'erroNome') and 'nome e o sobrenome' in pg.inner_text('#erroNome') and gravados(pg) is None, 'pessoa física com uma palavra só é barrada: "%s"' % pg.inner_text('#erroNome'))
        cliente_novo(pg, 'fisica', 'joão da silva')
        ok(erro_visivel(pg, 'erroNascimento') and 'nascimento' in pg.inner_text('#erroNascimento') and gravados(pg) is None, 'pessoa física sem nascimento é barrada: "%s"' % pg.inner_text('#erroNascimento'))
        ok(pg.evaluate("document.querySelector('.tab-item.active').getAttribute('data-tab')") == 'gerais', 'o erro do nascimento fica em Dados Gerais, onde o campo mora agora')
        # (30/nov/2026) Digitando, o campo recusa a data que nao existe e o futuro; posta por codigo (como a tela grava), a validacao ao salvar reprova do mesmo jeito.
        pg.click('#inputDataNascimento')
        for ruim in ('31/02/1990', '10/05/2999', '31/04/1990'):
            pg.fill('#inputDataNascimento', ''); pg.keyboard.type(ruim.replace('/', ''))
            ok(pg.input_value('#inputDataNascimento') != ruim, 'digitando, o campo recusa o nascimento "%s": ficou "%s"' % (ruim, pg.input_value('#inputDataNascimento')))
        for ruim in ('31/02/1990', '10/05/2999', '31/04/1990'):
            cliente_novo(pg, 'fisica', 'joão da silva', ruim, cru=True)
            ok(erro_visivel(pg, 'erroNascimento') and gravados(pg) is None, 'nascimento "%s" posto por código é barrado ao salvar' % ruim)
        cliente_novo(pg, 'fisica', 'joão da silva', '10/05/1990')
        g = gravados(pg)
        ok(g and len(g['clientes']) == 1 and g['clientes'][0]['documento'] == '' and g['clientes'][0]['nome'] == 'João da Silva' and g['clientes'][0]['nascimento'] == '10/05/1990',
           'cliente sem CPF salva (documento vazio): %s' % (g['clientes'][0] if g else None))
        ok(g and g['clientes'][0]['nomeChave'] == 'JOAO DA SILVA', 'o nomeChave foi gravado com o registro: %s' % (g and g['clientes'][0].get('nomeChave')))
        ok(not pg.evaluate("document.body.innerText.indexOf('JOAO DA SILVA') >= 0"), 'o nomeChave não aparece na tela')
        cliente_novo(pg, 'juridica', '  Mercado   dos  Sabores LTDA ')
        g = gravados(pg)
        ok(len(g['clientes']) == 2 and g['clientes'][1]['nome'] == 'Mercado dos Sabores LTDA' and g['clientes'][1]['nascimento'] == '' and g['clientes'][1]['tipo'] == 'juridica',
           'empresa sem CNPJ e sem nascimento salva, e a razão social só perde os espaços: %s' % g['clientes'][1]['nome'])
        ok(g['clientes'][1]['nomeChave'] == 'MERCADO DOS SABORES LTDA', 'empresa também leva o nomeChave: %s' % g['clientes'][1]['nomeChave'])
        cliente_novo(pg, 'juridica', '')
        ok(erro_visivel(pg, 'erroNome') and len(gravados(pg)['clientes']) == 2, 'empresa sem razão social é barrada')
        # documento preenchido: o aviso de duplicado continua
        cliente_novo(pg, 'fisica', 'maria souza', '10/05/1990', '123.456.789-00')
        ok(erro_visivel(pg, 'erroDocumento') and 'Marina Duarte' in pg.inner_text('#erroDocumento') and len(gravados(pg)['clientes']) == 2, 'CPF de outro cliente continua acusado: %s' % pg.inner_text('#erroDocumento')[:50])
        # editar um cliente que ja existe recalcula o nomeChave
        abre(pg, CLI_D, '?id=1&editar=1'); pg.evaluate("PARAM.aoSalvar = 'ficar'")
        pg.fill('#inputNome', 'marina  DUARTE  silva'); pg.click('#btnSalvarCliente'); pg.wait_for_timeout(300)
        g = gravados(pg)
        reg = [c for c in g['clientes'] if c['id'] == 1]
        ok(reg and reg[0]['nome'] == 'Marina Duarte Silva' and reg[0]['nomeChave'] == 'MARINA DUARTE SILVA' and reg[0]['codigo'] == 'DT-00001', 'editar a Marina grava o nome arrumado e recalcula o nomeChave, e o código dela não muda: %s' % (reg and reg[0].get('nomeChave')))
        abre(pg, CLI_L)
        ok('Marina Duarte Silva' in pg.inner_text('#listaClientes') and 'João da Silva' in pg.inner_text('#listaClientes'), 'a lista de Clientes mostra o cliente novo e a edição')
        pg.fill('#campoBusca', 'joao'); pg.wait_for_timeout(250)
        ok('João da Silva' in pg.inner_text('#listaClientes') and 'Marina' not in pg.inner_text('#listaClientes'), 'e a busca "joao" acha o João recém-gravado')
        pg.context.close()

    # ============================================================ [5] o codigo
    if secao(5, 'Codigo do cliente: prefixo da loja, sequencia por loja, nunca reaproveitado'):
        pg = nova()
        abre(pg, CLI_L)
        cods = pg.evaluate("CLIENTES.map(c => [c.id, c.codigo, c.origem])")
        esperado = {1: 'DT-00001', 2: 'DS-00001', 3: 'DS-00002', 4: 'DB-00001', 5: 'DT-00002', 6: 'DS-00003', 7: 'DS-00004', 8: 'DS-00005', 9: 'DB-00002', 10: 'DT-00003', 11: 'DS-00006', 12: 'DS-00007', 13: 'DB-00003', 14: 'DS-00008'}
        ok({i: c for i, c, _ in cods} == esperado, 'os 14 exemplos foram convertidos para o prefixo da loja de cadastro, com 5 dígitos, na ordem de antes')
        ok(not re.search(r"CLI-\d", texto(CLI_L)) and not re.search(r"CLI-\d", texto(CLI_D)), 'não sobrou "CLI-" nas duas telas de Clientes')
        abre(pg, CLI_D, '?novo=1'); limpa(pg)
        ok(pg.input_value('#inputCodigo') == '' and pg.evaluate("document.getElementById('inputCodigo').readOnly") and pg.get_attribute('#inputCodigo', 'placeholder') == 'gerado ao salvar', 'cliente novo: o código é só de leitura e diz "gerado ao salvar"')
        ok(pg.evaluate("document.getElementById('btnGerarCodigo')") is None, 'o botão "Gerar" saiu da tela')
        seq = []
        for loja, pre in (('Desk Shope', 'DS'), ('Desk Brands', 'DB'), ('Desk Tech', 'DT'), ('Desk Flix', 'DF'), ('Desk Shope', 'DS'), ('Desk Flix', 'DF')):
            cliente_novo(pg, 'juridica', 'Empresa %s %d Ltda' % (loja, len(seq)), loja=loja)
            seq.append(gravados(pg)['clientes'][-1]['codigo'])
        ok(seq == ['DS-00009', 'DB-00004', 'DT-00004', 'DF-00001', 'DS-00010', 'DF-00002'], 'cada loja tem a sua sequência (o último mais 1): %s' % seq)
        ok(pg.input_value('#inputCodigo') == 'DF-00002' and 'DF-00002' in pg.inner_text('#codigosNasLojas'), 'depois de salvar a página mostra o código gerado')
        # ficha: "Codigos nas lojas"
        abre(pg, CLI_D, '?id=3')
        ok(pg.inner_text('#codigosNasLojas').strip() == 'Códigos nas lojas: DS-00002', 'a ficha mostra a linha "Códigos nas lojas: DS-00002": %s' % pg.inner_text('#codigosNasLojas'))
        # trocar a loja nao muda o codigo
        ids = pg.evaluate("deskIds = JSON.parse(localStorage.getItem('deskClientesGravados')).clientes.map(c => [c.id, c.codigo, c.loja])")
        id_ds10 = [i for i, c, _ in ids if c == 'DS-00010'][0]
        abre(pg, CLI_D, '?id=%d&editar=1' % id_ds10); pg.evaluate("PARAM.aoSalvar = 'ficar'")
        loja_escolhe(pg, 'inputLoja', 'Desk Brands'); pg.click('#btnSalvarCliente'); pg.wait_for_timeout(300)
        reg = [c for c in gravados(pg)['clientes'] if c['id'] == id_ds10][0]
        ok(reg['codigo'] == 'DS-00010' and reg['loja'] == 'Desk Brands', 'trocar a loja de cadastro do DS-00010 para Desk Brands não muda o código: %s / %s' % (reg['codigo'], reg['loja']))
        cliente_novo(pg, 'juridica', 'Outra Empresa Brands Ltda', loja='Desk Brands')
        ok(gravados(pg)['clientes'][-1]['codigo'] == 'DB-00005', 'e o DB seguinte é DB-00005 (o DS-00010 que mudou de loja não entrou na conta do DB): %s' % gravados(pg)['clientes'][-1]['codigo'])
        # a lista mostra o codigo e a loja certos
        abre(pg, CLI_L)
        # apagar nao devolve o numero
        pg.fill('#campoBusca', 'Empresa Desk Shope 4'); pg.wait_for_timeout(250)   # (30/nov/2026: sem a Desk Flash na sequencia, a segunda empresa da Shope e a de numero 4)
        ok('DS-00010' in pg.inner_text('#listaClientes'), 'a lista mostra o DS-00010')
        pg.click('#listaClientes .cliente-card .item-checkbox'); pg.wait_for_timeout(150)
        pg.click('#btnExcluirSelecionados'); pg.wait_for_timeout(300)
        if pg.evaluate("(() => { const c = document.getElementById('campoSenhaModal'); return !!c && getComputedStyle(c).display !== 'none' && c.getClientRects().length > 0; })()"):
            pg.fill('#inputSenhaModal', '1234')
        pg.evaluate("document.getElementById('btnConfirmModalConfirmar').click()"); pg.wait_for_timeout(400)
        g = gravados(pg)
        ok(all(c['codigo'] != 'DS-00010' for c in g['clientes']) and g['contador']['DS'] == 10, 'o DS-00010 foi apagado e o contador da loja continua em 10: %s' % g['contador'])
        cliente_novo(pg, 'juridica', 'Depois do Apagado Ltda', loja='Desk Shope')
        ok(gravados(pg)['clientes'][-1]['codigo'] == 'DS-00011', 'o próximo DS é DS-00011: o número do apagado não volta para a fila: %s' % gravados(pg)['clientes'][-1]['codigo'])
        abre(pg, CLI_L)
        pg.fill('#campoBusca', 'Depois do Apagado'); pg.wait_for_timeout(250)
        ok('DS-00011' in pg.inner_text('#listaClientes'), 'o cliente novo aparece na lista de Clientes com o código')
        pg.context.close()

    # ============================================================ [6] Lojas Desk e Loja de cadastro
    if secao(6, 'Lojas Desk: o Desk Flix e a quarta loja, todas com prefixo; Loja de cadastro do cliente'):
        pg = nova()
        abre(pg, LOJ_L)
        lojas = pg.evaluate("LOJAS.map(l => [l.nome, l.prefixo, l.tipo])")
        ok(lojas == [['Desk Shope', 'DS', 'produto'], ['Desk Brands', 'DB', 'produto'], ['Desk Tech', 'DT', 'servico'], ['Desk Flix', 'DF', 'assinatura']], 'a lista tem as 4 lojas, cada uma com o seu prefixo, e o Desk Flix é "assinatura": %s' % lojas)
        ok('assinatura digital' in pg.inner_text('#listaLojas').lower(), 'o Desk Flix aparece com o tipo "Assinatura digital"')
        pg.click('#filtroTipo [data-filtro="assinatura"]'); pg.wait_for_timeout(200)
        ok(pg.evaluate("document.querySelectorAll('#listaLojas .loja-card').length") == 1 and 'Desk Flix' in pg.inner_text('#listaLojas'), 'o filtro "Assinatura digital" mostra só o Desk Flix')
        pg.evaluate("abrirPreviewLoja(4)"); pg.wait_for_timeout(250)
        ok('DF' in pg.inner_text('#drawerBody') and 'Prefixo do código de cliente' in pg.inner_text('#drawerBody'), 'o painel da loja mostra o prefixo')
        pg.evaluate("document.querySelector('#drawerBody .btn-primary').click()"); pg.wait_for_load_state('load'); pg.wait_for_timeout(400)
        ok(pg.input_value('#inputPrefixoLoja') == 'DF' and pg.input_value('#inputNomeLoja') == 'Desk Flix' and pg.inner_text('#tipoLojaToggle button.active') == 'Assinatura digital', 'o detalhe do Desk Flix abre com o prefixo DF e o tipo Assinatura digital')
        pg.evaluate("PARAM.aoSalvar = 'ficar'"); pg.click('#btnEditarRegistro'); pg.wait_for_timeout(200)
        for valor, quer_erro, msg in (('', True, '2 letras'), ('D', True, '2 letras'), ('DS', True, 'Desk Shope'), ('x1', True, '2 letras'), ('df', False, ''), ('xz', False, '')):
            pg.fill('#inputPrefixoLoja', valor); pg.click('#btnSalvarLoja'); pg.wait_for_timeout(200)
            tem = erro_visivel(pg, 'erroPrefixoLoja')
            ok(tem == quer_erro and (not msg or msg in pg.inner_text('#erroPrefixoLoja')), 'prefixo "%s": %s' % (valor, ('barrado — ' + pg.inner_text('#erroPrefixoLoja')) if tem else 'salva'))
        ok(pg.input_value('#inputPrefixoLoja') == 'XZ', 'o campo vai para maiúsculas sozinho ("xz" vira "XZ")')
        abre(pg, LOJ_D, '?novo=1'); pg.evaluate("PARAM.aoSalvar = 'ficar'")
        pg.fill('#inputNomeLoja', 'Loja Nova'); pg.click('#btnSalvarLoja'); pg.wait_for_timeout(200)
        ok(erro_visivel(pg, 'erroPrefixoLoja'), 'loja nova sem prefixo é barrada: o prefixo é obrigatório')
        # o mapa de prefixos do cadastro de clientes bate com Lojas Desk
        abre(pg, CLI_D)
        mapa = pg.evaluate("PREFIXO_DA_LOJA")
        ok(all(mapa[n] == pref for n, pref, _ in lojas) and mapa.get('Desk Flash') == 'FL', 'o mapa PREFIXO_DA_LOJA do cadastro de clientes bate com Lojas Desk (DS, DB, DT, DF) e mantém o FL reservado para a Desk Flash: %s' % mapa)
        opcoes = pg.evaluate("Array.from(document.querySelectorAll('#inputLoja .dropdown-select-item')).map(i => [i.getAttribute('data-value'), i.textContent.trim()])")
        ok(opcoes == [['desk_shop', 'Desk Shope'], ['desk_brands', 'Desk Brands'], ['desk_tech', 'Desk Tech'], ['desk_flix', 'Desk Flix']], 'a Loja de cadastro do cliente: as 4 lojas que vendem, sem a "Matriz / Administrativo" e sem a Desk Flash (30/nov/2026): %s' % opcoes)
        pg.context.close()

    # ============================================================ [7] cadastro rapido do PDV
    if secao(7, 'Cadastro rapido do PDV: mesmas regras; a loja e a do PDV'):
        pg = nova()
        abre(pg, PDV)
        pg.evaluate("localStorage.removeItem('deskPdv'); localStorage.removeItem('deskClientesGravados'); localStorage.setItem('deskParametros', JSON.stringify({ pdvDescontoAVista: false }))")
        pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(600)
        pg.evaluate("document.getElementById('btnAbrirCaixa').click()"); pg.wait_for_timeout(300)
        loja_escolhe_pdv = lambda v: (pg.evaluate("document.querySelector('#abrirLoja .dropdown-select-btn').click()"), pg.wait_for_timeout(120), pg.evaluate("(v) => document.querySelector('#abrirLoja .dropdown-select-item[data-value=\"' + v + '\"]').click()", v), pg.wait_for_timeout(200))
        loja_escolhe_pdv('2')
        pg.fill('#abrirTroco', '150'); pg.evaluate("document.getElementById('btnConfirmarAbertura').click()"); pg.wait_for_timeout(400)

        def pdv_cadastra(tipo, nome, nasc='', doc='', fone='', cru=False):
            pg.evaluate("document.getElementById('btnCliente').click()"); pg.wait_for_timeout(300)
            pg.evaluate("document.getElementById('btnNovoCliente').click()"); pg.wait_for_timeout(200)
            if tipo != 'fisica':
                pg.evaluate("document.querySelector('#novoCliTipo .dropdown-select-btn').click(); document.querySelector('#novoCliTipo .dropdown-select-item[data-value=\"juridica\"]').click()"); pg.wait_for_timeout(150)
            pg.fill('#novoCliNome', nome)
            if tipo == 'fisica' and cru: pg.evaluate("(v) => { document.querySelector('#novoCliNasc').value = v; }", nasc)   # posto por codigo: digitando, o campo recusa data que nao existe
            elif tipo == 'fisica': pg.fill('#novoCliNasc', nasc)
            pg.fill('#novoCliDoc', doc); pg.fill('#novoCliFone', fone)
            pg.evaluate("document.getElementById('btnSalvarCliente').click()"); pg.wait_for_timeout(350)

        pdv_cadastra('fisica', 'joão', '10/05/1990')
        ok(erro_visivel(pg, 'erroNovoCli') and 'sobrenome' in pg.inner_text('#erroNovoCli') and gravados(pg) is None, 'PDV: pessoa física com uma palavra só é barrada: "%s"' % pg.inner_text('#erroNovoCli'))
        pdv_cadastra('fisica', 'joão da silva')
        ok(erro_visivel(pg, 'erroNovoCliNasc') and gravados(pg) is None, 'PDV: pessoa física sem nascimento é barrada: "%s"' % pg.inner_text('#erroNovoCliNasc'))
        pdv_cadastra('fisica', 'joão da silva', '31/02/1990', cru=True)
        ok(erro_visivel(pg, 'erroNovoCliNasc') and gravados(pg) is None, 'PDV: nascimento que não existe é barrado')
        pdv_cadastra('fisica', 'joão  DA silva', '10/05/1990')
        g = gravados(pg)
        ok(g and len(g['clientes']) == 1 and g['clientes'][0]['nome'] == 'João da Silva' and g['clientes'][0]['documento'] == '' and g['clientes'][0]['nomeChave'] == 'JOAO DA SILVA',
           'PDV: pessoa física sem CPF salva, com o nome arrumado e o nomeChave: %s' % (g and g['clientes'][0]['nome']))
        ok(g['clientes'][0]['loja'] == 'Desk Brands' and g['clientes'][0]['codigo'] == 'DB-00004' and g['clientes'][0]['origem'] == 'Desk Brands', 'PDV (caixa da Desk Brands): a loja de cadastro é a do PDV, sem ninguém escolher, e o código sai com o prefixo dela: %s / %s' % (g['clientes'][0]['loja'], g['clientes'][0]['codigo']))
        ok(pg.evaluate("venda.clienteId") == g['clientes'][0]['id'], 'o cliente novo ficou na venda')
        pdv_cadastra('juridica', '  Padaria   do Bairro LTDA ')
        g = gravados(pg)
        ok(len(g['clientes']) == 2 and g['clientes'][1]['nome'] == 'Padaria do Bairro LTDA' and g['clientes'][1]['nascimento'] == '' and g['clientes'][1]['codigo'] == 'DB-00005',
           'PDV: empresa sem CNPJ e sem nascimento salva (DB-00005): %s' % g['clientes'][1]['codigo'])
        pdv_cadastra('fisica', 'maria souza', '10/05/1990', '123')
        ok('11' in pg.inner_text('#erroNovoCli') and len(gravados(pg)['clientes']) == 2, 'PDV: CPF preenchido com número errado de dígitos continua barrado')
        pg.evaluate("fecharPaineis()")
        abre(pg, CLI_L)
        ok(pg.evaluate("CLIENTES.some(c => c.codigo === 'DB-00004' && c.origem === 'Desk Brands' && c.nome === 'João da Silva')"), 'o cliente do PDV aparece na lista de Clientes, já com a loja e o código certos')
        pg.context.close()

    # ============================================================ [8] cadastro rapido do Pedido
    if secao(8, 'Cadastro rapido do Pedido de Venda: mesmas regras; a loja e a do pedido'):
        pg = nova()
        abre(pg, PED, '?novo=1'); limpa(pg)
        pg.evaluate("PARAM.aoSalvar = 'ficar'; PARAM.bloquearPedidoAtrasoDias = 0;")
        pg.fill('#inputCliente', 'freguês novo'); pg.wait_for_timeout(300)
        ok(pg.evaluate("document.getElementById('blocoCliente').classList.contains('aberto')") and pg.evaluate("document.getElementById('campoNascimentoRapido').offsetParent !== null"), 'cliente novo pessoa física abre o bloco com o campo "Data de nascimento"')
        pg.locator('#inputCliente').blur(); pg.wait_for_timeout(100)
        ok(pg.input_value('#inputCliente') == 'Freguês Novo', 'ao sair do campo o nome do cliente novo se arruma: "%s"' % pg.input_value('#inputCliente'))
        pg.click('#btnSalvar'); pg.wait_for_timeout(400)
        ok(erro_visivel(pg, 'erroNascimentoRapido') and gravados(pg) is None, 'Pedido: pessoa física sem nascimento é barrada: "%s"' % pg.inner_text('#erroNascimentoRapido'))
        pg.fill('#inputCliente', 'joão'); pg.locator('#inputCliente').blur(); pg.wait_for_timeout(200)
        pg.click('#btnSalvar'); pg.wait_for_timeout(400)
        ok(erro_visivel(pg, 'erroCliente') and 'sobrenome' in pg.inner_text('#erroCliente') and gravados(pg) is None, 'Pedido: uma palavra só é barrada: "%s"' % pg.inner_text('#erroCliente'))
        pg.fill('#inputCliente', 'Distribuidora Nordeste Ltda'); pg.wait_for_timeout(200)
        ok(not pg.evaluate("document.getElementById('blocoCliente').classList.contains('aberto')"), 'cliente que já existe não abre o cadastro rápido')
        pg.context.close()
        # o pedido salvo grava o cliente novo, na loja do pedido
        pg = nova()
        abre(pg, PED); limpa(pg)
        pg.evaluate("PARAM.aoSalvar = 'ficar'; PARAM.bloquearPedidoAtrasoDias = 0;")
        pg.click('#btnEditarRegistro'); pg.wait_for_timeout(200)
        loja_escolhe(pg, 'inputLoja', 'Desk Brands')
        pg.fill('#inputCliente', 'freguês  novo da silva'); pg.locator('#inputCliente').blur(); pg.wait_for_timeout(300)
        pg.fill('#inputNascimentoRapido', '10/05/1990')
        pg.evaluate("semSaldo = () => []")   # esta secao e sobre o cadastro do cliente: a trava de saldo (o deposito da loja nova) sai do caminho
        pg.click('#btnSalvar'); pg.wait_for_timeout(500)
        texto_modal = pg.inner_text('#confirmModalTexto')
        if 'Confirma' in texto_modal or 'reserva' in texto_modal:
            pg.evaluate("(() => { const c = document.getElementById('campoSenhaModal'); if (c && getComputedStyle(c).display !== 'none') document.getElementById('inputSenhaModal').value = '1234'; document.getElementById('btnConfirmModalConfirmar').click(); })()"); pg.wait_for_timeout(500)
        g = gravados(pg)
        ok(g is not None and len(g['clientes']) == 1, 'Pedido: o pedido salvo grava o cliente novo (%s)' % (pg.inner_text('#confirmModalTexto')[:140] if g is None else 'gravado'))
        if g:
            r = g['clientes'][0]
            ok(r['nome'] == 'Freguês Novo da Silva' and r['nomeChave'] == 'FREGUES NOVO DA SILVA' and r['documento'] == '' and r['nascimento'] == '10/05/1990', 'Pedido: nome arrumado, nomeChave e CPF opcional: %s' % r['nome'])
            ok(r['loja'] == 'Desk Brands' and r['codigo'] == 'DB-00004', 'Pedido (loja do pedido: Desk Brands): a loja de cadastro é a do pedido e o código sai com o prefixo dela: %s / %s' % (r['loja'], r['codigo']))
            ok(r['codigo'] in pg.inner_text('#confirmModalTexto'), 'o aviso do pedido diz o código do cliente criado')
        pg.context.close()

    # ============================================================ [9] sem erro de JS
    if secao(9, 'Sem erro de JS'):
        ok(not erros, 'nenhum erro de JavaScript nas seções anteriores: %s' % erros[:3])

    # ============================================================ [10] defeito plantado
    if secao(10, 'Defeito plantado: copias da tela com o defeito reprovam'):
        tmp = tempfile.mkdtemp(prefix='desk-cadastro-unico-')
        try:
            shutil.copytree(os.path.join(PASTA, 'telas'), os.path.join(tmp, 'telas'))
            pg = nova()

            def planta(arq, a, bb):
                caminho = localiza.onde(arq).replace(PASTA, tmp)
                t = open(caminho, encoding='utf-8', newline='').read()
                assert t.count(a) == 1, (arq, a)
                open(caminho, 'w', encoding='utf-8', newline='').write(t.replace(a, bb))
                return caminho

            def uri(arq):
                import pathlib
                return pathlib.Path(localiza.onde(arq).replace(PASTA, tmp)).as_uri()

            def confere_nome(url):
                pg.goto(url); pg.wait_for_load_state('load'); pg.wait_for_timeout(300)
                return (pg.evaluate("(c) => c.every(x => nomeChave(x[0]) === x[1])", CHAVES)
                        and pg.evaluate("(c) => c.every(x => arrumarNomePessoa(x[0]) === x[1])", CASOS_NOME))

            ok(confere_nome(uri(CLI_D)), 'a cópia sem defeito passa na conferência do nome (controle)')
            planta(CLI_D, ".normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toUpperCase(); }", ".normalize('NFD').replace(/[\\u0300-\\u036f]/g, ''); }")
            ok(not confere_nome(uri(CLI_D)), 'DEFEITO 1: nomeChave sem MAIÚSCULAS reprova a seção do nome')
            planta(VEN_D, "i > 0 && NOME_PARTICULAS.indexOf(w.toLowerCase()) >= 0", "i > 99 && NOME_PARTICULAS.indexOf(w.toLowerCase()) >= 0")
            ok(not confere_nome(uri(VEN_D)), 'DEFEITO 2: partículas (da, de, dos) com maiúscula reprovam a seção do nome')

            planta(CLI_L, "semAcento(c.nome).includes(termo)", "c.nome.toLowerCase().includes(termo)")   # a busca volta a comparar o texto cru
            pg.goto(uri(CLI_L)); pg.wait_for_load_state('load'); pg.wait_for_timeout(300)
            pg.fill('#campoBusca', 'patricia'); pg.wait_for_timeout(250)
            ok(not any('Patrícia' in n for n in pg.evaluate("Array.from(document.querySelectorAll('.cliente-nome')).map(e => e.textContent)")), 'DEFEITO 3: a busca sem tirar o acento deixa de achar "Patrícia" com "patricia" (a seção 3 reprovaria)')

            planta(CLI_D, "const n = Math.max(g.contador[p] || 0, EXEMPLOS_ATE[p] || 0) + 1;", "const n = Math.max(g.clientes.filter(c => (c.codigo || '').indexOf(p + '-') === 0).length, 0) + 1;")
            pg.goto(uri(CLI_D) + '?novo=1'); pg.wait_for_load_state('load'); pg.wait_for_timeout(300)
            pg.evaluate("PARAM.aoSalvar = 'ficar'")
            pg.click('#tipoPessoaToggle button[data-tipo="juridica"]'); pg.fill('#inputNome', 'Empresa Defeito Ltda'); pg.click('#btnSalvarCliente'); pg.wait_for_timeout(300)
            cod = pg.evaluate("JSON.parse(localStorage.getItem('deskClientesGravados')).clientes[0].codigo")
            ok(cod != 'DS-00009', 'DEFEITO 4: código que ignora os exemplos e o contador nasce errado (%s em vez de DS-00009), e a seção 5 reprovaria' % cod)
            pg.context.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    b.close()

print('\n%d asserções · FALHAS: %d' % (total[0], len(falhas)))
for f in falhas:
    print(' - ' + f)
sys.exit(1 if falhas else 0)
