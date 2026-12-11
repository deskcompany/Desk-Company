# -*- coding: utf-8 -*-
# O fornecedor cadastrado fica salvo (11/dez/2026, §14.129). O defeito vinha do teste de 04/dez: "Incluir fornecedor", preencher e salvar
# voltava para a lista, mas o fornecedor nao aparecia; editar um existente tambem nao ficava.
#   [1] a chave `deskFornecedoresGravados`: a leitura da lista e a da pagina do fornecedor sao a mesma copia; a auditoria conhece a chave;
#   [2] o fluxo do usuario: incluir um PJ, salvar (volta para a lista) e ele aparece na lista e na busca, com o codigo FOR-0015 gerado sozinho;
#   [3] o segundo fornecedor novo ganha FOR-0016 (o maior entre exemplos e gravados, mais um) e o botao "Gerar" segue a mesma conta;
#   [4] reabrir pelo ?id= mostra tudo: nome fantasia, CEP, observacoes, regime tributario, comprador, condicao de pagamento, categoria e situacao;
#   [5] editar o exemplo (id 2) e um gravado troca o registro, sem duplicar; o que a tela nao edita (cor, "Fornece para") fica;
#   [6] pessoa fisica: nome arrumado e `deskNomesChave` gravado com o mesmo id do registro;
#   [7] codigo repetido e barrado (erro no campo, nada gravado); sem nome ou sem documento continua barrado e nada e gravado;
#   [8] gravacao que falha (armazenamento cheio): nao sai da pagina e mostra o aviso;
#   [9] sem erro de JS;
#   [10] DEFEITO PLANTADO: copias das telas com o defeito reprovam a secao certa (a lista nao le a chave; o codigo ignora os gravados; a pagina nao devolve os `campos`).
# Roda no servidor de preview (porta 3000, `node servidor.js`) e respeita DESK_PASTA.
from playwright.sync_api import sync_playwright
import os, re, glob, sys, shutil, tempfile, json
import localiza
PASTA = os.environ.get('DESK_PASTA') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PASTA)
_ch = glob.glob('/opt/pw-browsers/chromium*/chrome-linux/chrome') + glob.glob('/opt/pw-browsers/chromium*/chrome-linux*/chrome')
CHROME = _ch[0] if _ch else None
SO = (sys.argv[1:] or [''])[0]
# O servidor de preview serve as telas da pasta atual; com DESK_PASTA apontando para uma copia, este teste abre os arquivos dela.
FOR_D, FOR_L = 'pagina-cadastros-fornecedores-detalhe.html', 'pagina-cadastros-fornecedores.html'
CHAVE = 'deskFornecedoresGravados'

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

def leitura(arq):
    """A copia de FOR_CHAVE e forLer: do `const FOR_CHAVE` ate o fecha-chaves da funcao."""
    t = texto(arq)
    i = t.index("const FOR_CHAVE"); j = t.index("\n  }\n", i)
    return t[i:j]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    erros = []

    def nova(w=1280, h=900):
        ctx = b.new_context(viewport={'width': w, 'height': h})
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: erros.append(pg.url.split('/')[-1][:60] + ': ' + str(e)[:140]))
        pg.on('dialog', lambda d: d.dismiss())
        return pg

    def abre(pg, arq, q='', espera=450, base=None):
        url = (base or localiza.http)(arq) + q
        pg.goto(url); pg.wait_for_load_state('load'); pg.wait_for_timeout(espera)

    def gravados(pg):
        return pg.evaluate("JSON.parse(localStorage.getItem('%s') || 'null')" % CHAVE)

    def escolhe(pg, raiz, valor):
        """Escolhe o item do dropdown da casa pelo data-value."""
        pg.evaluate("([r, v]) => { document.querySelector('#' + r + ' .dropdown-select-btn').click(); document.querySelector('#' + r + ' .dropdown-select-item[data-value=\"' + v + '\"]').click(); }", [raiz, valor])
        pg.wait_for_timeout(120)

    def poe(pg, id_, v):
        """Poe o texto num campo que mora numa aba fechada (o fill do Playwright exige o campo visivel)."""
        pg.evaluate("([i, v]) => { const e = document.getElementById(i); e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); }", [id_, v])

    def dd(pg, raiz):
        return pg.evaluate("(r) => document.getElementById(r).getAttribute('data-value')", raiz)

    def val(pg, id_):
        return pg.evaluate("(i) => document.getElementById(i).value", id_)

    def erro_visivel(pg, id_):
        return pg.evaluate("(i) => { const e = document.getElementById(i); return !!e && e.classList.contains('show') && e.getClientRects().length > 0; }", id_)

    def novo_forn(pg, nome, doc, tipo='juridica', extra=True, ficar=True, codigo=None):
        """Abre o cadastro novo, preenche e salva. `ficar`: a pagina fica depois de salvar, para ler o resultado."""
        abre(pg, FOR_D, '?novo=1')
        if ficar: pg.evaluate("PARAM.aoSalvar = 'ficar'")
        pg.click('#tipoPessoaToggle button[data-tipo="%s"]' % tipo)
        pg.fill('#inputNome', nome)
        pg.fill('#inputDocumento', doc)
        if extra:
            pg.fill('#inputNomeFantasia', 'Fantasia Teste')
            pg.fill('#inputCep', '65900-123')
            pg.fill('#inputComplemento', 'Sala 7')
            pg.fill('#inputEmail', 'contato@teste.com.br')
            pg.fill('#inputTelefone', '(99) 3000-1234')
            pg.fill('#inputCidade', 'Imperatriz'); pg.fill('#inputEstado', 'MA')
            poe(pg, 'inputInscricaoEstadual', '12345678-9')
            poe(pg, 'inputPrazoEntrega', '3 a 5 dias úteis')
            poe(pg, 'inputObservacoes', 'Observação do teste: entrega só de manhã.')
            escolhe(pg, 'inputRegimeTributario', 'simples')
            escolhe(pg, 'inputLoja', 'mobiliario')
            escolhe(pg, 'inputPrazoPagamento', '6')
        if codigo: pg.evaluate("(c) => { document.getElementById('inputCodigo').value = c; }", codigo)
        pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(350)

    # ============================================================ [1] a chave e a copia da leitura
    if secao(1, 'A chave e a leitura igual nas duas telas'):
        a, c = leitura(FOR_L), leitura(FOR_D)
        ok(a == c, 'a leitura (FOR_CHAVE e forLer) é a mesma cópia na lista e na página do fornecedor')
        ok("'deskFornecedoresGravados'" in a, 'a chave é deskFornecedoresGravados')
        aud = open(os.path.join(PASTA, '_ferramentas', 'auditoria.py'), encoding='utf-8').read()
        ok("'deskFornecedoresGravados'" in aud, 'a auditoria conhece a chave deskFornecedoresGravados')

    # ============================================================ [2] o fluxo do usuario: incluir, salvar, ver na lista
    if secao(2, 'Incluir um PJ, salvar e ver na lista e na busca'):
        pg = nova()
        abre(pg, FOR_L)
        antes = pg.evaluate("FORNECEDORES.length")
        ok(antes == 14, 'a lista parte dos 14 exemplos (%d)' % antes)
        novo_forn(pg, 'Distribuidora Teste Ltda', '12.345.678/0001-99', ficar=False)
        ok('pagina-cadastros-fornecedores.html' in pg.url, 'Salvar volta para a lista (%s)' % pg.url.split('/')[-1])
        pg.wait_for_timeout(400)
        g = gravados(pg)
        ok(g is not None and len(g['fornecedores']) == 1, 'um fornecedor gravado em %s' % CHAVE)
        r = g['fornecedores'][0] if g else {}
        ok(r.get('codigo') == 'FOR-0015', 'o código saiu sozinho: FOR-0015 (%s)' % r.get('codigo'))
        ok(r.get('nome') == 'Distribuidora Teste Ltda' and r.get('tipo') == 'juridica' and r.get('documento') == '12.345.678/0001-99', 'nome, tipo e documento gravados')
        ok(r.get('categoria') == 'Mobiliário' and r.get('status') == 'ativo' and r.get('cidade') == 'Imperatriz' and r.get('estado') == 'MA', 'categoria (rótulo), situação e cidade gravadas: %s / %s' % (r.get('categoria'), r.get('status')))
        ok(re.match(r'^var\(--chart-[123]\)$', r.get('cor', '')) is not None and re.match(r'^\d{2}/\d{2}/\d{4}$', r.get('fornecedorDesde', '')) is not None, 'cor e "fornecedor desde" (hoje) preenchidos: %s / %s' % (r.get('cor'), r.get('fornecedorDesde')))
        ok(r.get('condicaoId') == 6, 'a condição de pagamento vira condicaoId (%s)' % r.get('condicaoId'))
        ok(pg.evaluate("FORNECEDORES.length") == 15, 'a lista agora tem 15 fornecedores')
        pg.fill('#campoBusca', 'distribuidora teste'); pg.wait_for_timeout(250)
        nomes = pg.evaluate("Array.from(document.querySelectorAll('.fornecedor-nome')).map(e => e.textContent)")
        ok(nomes == ['Distribuidora Teste Ltda'], 'a busca acha o fornecedor novo: %s' % nomes)
        meta = pg.evaluate("document.querySelector('.fornecedor-meta').textContent")
        ok('FOR-0015' in meta and '12.345.678/0001-99' in meta, 'a linha mostra código e CNPJ: %s' % meta)
        pg.fill('#campoBusca', '12.345.678/0001-99'); pg.wait_for_timeout(250)
        ok(pg.evaluate("document.querySelectorAll('.fornecedor-nome').length") == 1, 'a busca também acha pelo CNPJ')
        pg.click('.fornecedor-nome'); pg.wait_for_timeout(300)
        ok('Distribuidora Teste Ltda' in pg.evaluate("document.body.innerText"), 'o painel lateral abre com o fornecedor gravado')
        pg.context.close()

    # ============================================================ [3] o segundo fornecedor, o Gerar
    if secao(3, 'O código sobe com os gravados (salvar vazio e botão Gerar)'):
        pg = nova()
        novo_forn(pg, 'Primeira Empresa Ltda', '11.111.111/0001-11', extra=False)
        novo_forn(pg, 'Segunda Empresa Ltda', '22.222.222/0001-22', extra=False)
        cods = [f['codigo'] for f in gravados(pg)['fornecedores']]
        ok(cods == ['FOR-0015', 'FOR-0016'], 'dois novos: FOR-0015 e FOR-0016 (%s)' % cods)
        ok(val(pg, 'inputCodigo') == 'FOR-0016', 'o código aparece no campo depois de salvar')
        abre(pg, FOR_D, '?novo=1')
        pg.click('#btnGerarCodigo'); pg.wait_for_timeout(150)
        ok(val(pg, 'inputCodigo') == 'FOR-0017', 'Gerar propõe FOR-0017, o maior entre exemplos e gravados mais um (%s)' % val(pg, 'inputCodigo'))
        pg.fill('#inputNome', 'Terceira Empresa'); pg.fill('#inputDocumento', '33.333.333/0001-33'); pg.evaluate("PARAM.aoSalvar = 'ficar'")
        pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(300)
        ok(len(gravados(pg)['fornecedores']) == 3 and gravados(pg)['fornecedores'][2]['codigo'] == 'FOR-0017', 'com o código gerado a mão, o terceiro fica com FOR-0017')
        pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(300)
        ok(len(gravados(pg)['fornecedores']) == 3, 'salvar de novo na mesma página (modo ficar) atualiza o mesmo registro, não cria outro')
        pg.context.close()

    # ============================================================ [4] reabrir mostra tudo
    if secao(4, 'Reabrir pelo ?id= mostra todos os campos'):
        pg = nova()
        novo_forn(pg, 'Distribuidora Teste Ltda', '12.345.678/0001-99')
        rid = gravados(pg)['fornecedores'][0]['id']
        abre(pg, FOR_D, '?id=%d' % rid)
        ok(pg.evaluate("document.getElementById('tituloFornecedor').textContent") == 'Distribuidora Teste Ltda', 'o título é o do fornecedor gravado')
        esperado = {'inputNome': 'Distribuidora Teste Ltda', 'inputCodigo': 'FOR-0015', 'inputDocumento': '12.345.678/0001-99', 'inputNomeFantasia': 'Fantasia Teste',
                    'inputCep': '65900-123', 'inputComplemento': 'Sala 7', 'inputEmail': 'contato@teste.com.br', 'inputTelefone': '(99) 3000-1234', 'inputCidade': 'Imperatriz',
                    'inputEstado': 'MA', 'inputInscricaoEstadual': '12345678-9', 'inputPrazoEntrega': '3 a 5 dias úteis',
                    'inputObservacoes': 'Observação do teste: entrega só de manhã.'}
        lido = {k: val(pg, k) for k in esperado}
        ok(lido == esperado, 'os 13 campos de texto voltam: %s' % {k: v for k, v in lido.items() if v != esperado[k]})
        ok(dd(pg, 'inputRegimeTributario') == 'simples' and pg.evaluate("document.querySelector('#inputRegimeTributario .dropdown-select-label').textContent") == 'Simples Nacional', 'o regime tributário volta (Simples Nacional)')
        ok(dd(pg, 'inputLoja') == 'mobiliario' and dd(pg, 'inputSituacao') == 'ativo', 'a categoria (Mobiliário) e a situação voltam')
        ok(dd(pg, 'inputPrazoPagamento') == '6', 'a condição de pagamento (30 dias) volta')
        # o comprador: escolhe o primeiro usuario da lista, grava e reabre
        abre(pg, FOR_D, '?id=%d&editar=1' % rid)
        comp = pg.evaluate("(() => { const i = Array.from(document.querySelectorAll('#inputVendedor .dropdown-select-item')).filter(x => x.getAttribute('data-value'))[0]; return i ? i.getAttribute('data-value') : ''; })()")
        ok(comp != '', 'o menu do comprador tem usuário para escolher')
        escolhe(pg, 'inputVendedor', comp); escolhe(pg, 'inputStatusCrm', 'bloqueado')
        poe(pg, 'inputWebsite', 'www.teste.com.br')
        pg.click('#checkEnderecoCobranca'); pg.fill('#inputCepCobranca', '01000-000')
        pg.evaluate("PARAM.aoSalvar = 'ficar'"); pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(300)
        abre(pg, FOR_D, '?id=%d' % rid)
        ok(dd(pg, 'inputVendedor') == comp, 'o comprador responsável volta (%s)' % dd(pg, 'inputVendedor'))
        ok(dd(pg, 'inputStatusCrm') == 'bloqueado' and val(pg, 'inputWebsite') == 'www.teste.com.br', 'status de homologação e site voltam')
        ok(pg.evaluate("document.getElementById('checkEnderecoCobranca').checked") and val(pg, 'inputCepCobranca') == '01000-000' and pg.evaluate("getComputedStyle(document.getElementById('blocoEnderecoCobranca')).display") != 'none',
           'o endereço de cobrança volta aberto, com o CEP')
        ok(val(pg, 'inputObservacoes') == 'Observação do teste: entrega só de manhã.' and val(pg, 'inputNomeFantasia') == 'Fantasia Teste', 'o que não foi mexido continua')
        pg.context.close()

    # ============================================================ [5] editar exemplo e gravado
    if secao(5, 'Editar um exemplo e um gravado troca o registro, sem duplicar'):
        pg = nova()
        abre(pg, FOR_D, '?id=2&editar=1')
        obs_ex = val(pg, 'inputObservacoes')
        ok(obs_ex.startswith('Fornecedor atacado'), 'o exemplo (id 2) abre com as observações dele')
        pg.fill('#inputTelefone', '(11) 9999-0000'); pg.fill('#inputNomeFantasia', 'TechParts Editada'); escolhe(pg, 'inputRegimeTributario', 'real')
        pg.evaluate("PARAM.aoSalvar = 'ficar'"); pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(300)
        g = gravados(pg)
        ok(len(g['fornecedores']) == 1 and g['fornecedores'][0]['id'] == 2, 'a edição do exemplo grava um registro, com o id 2')
        ok(g['fornecedores'][0]['codigo'] == 'FOR-0002' and g['fornecedores'][0]['cor'] == 'var(--chart-2)' and g['fornecedores'][0].get('condicaoId') == 9, 'código, cor e condição do exemplo ficam (%s / %s / %s)' % (g['fornecedores'][0]['codigo'], g['fornecedores'][0]['cor'], g['fornecedores'][0].get('condicaoId')))
        abre(pg, FOR_L)
        ok(pg.evaluate("FORNECEDORES.length") == 14 and pg.evaluate("FORNECEDORES.filter(f => f.id === 2).length") == 1, 'a lista continua com 14: o exemplo foi trocado, não duplicado')
        ok(pg.evaluate("FORNECEDORES.filter(f => f.id === 2)[0].telefone") == '(11) 9999-0000', 'a lista mostra o telefone editado')
        abre(pg, FOR_D, '?id=2')
        ok(val(pg, 'inputNomeFantasia') == 'TechParts Editada' and val(pg, 'inputObservacoes') == obs_ex and dd(pg, 'inputRegimeTributario') == 'real', 'reabrir o exemplo mostra a edição e mantém as observações')
        # um gravado
        novo_forn(pg, 'Empresa Para Editar Ltda', '44.444.444/0001-44')
        rid = gravados(pg)['fornecedores'][1]['id']
        abre(pg, FOR_D, '?id=%d&editar=1' % rid)
        pg.fill('#inputNome', 'Empresa Editada Ltda'); poe(pg, 'inputObservacoes', 'Mudei a observação.'); escolhe(pg, 'inputSituacao', 'inativo')
        pg.evaluate("PARAM.aoSalvar = 'ficar'"); pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(300)
        g = gravados(pg)
        ok(len(g['fornecedores']) == 2, 'editar o gravado não cria outro (%d registros)' % len(g['fornecedores']))
        e = [f for f in g['fornecedores'] if f['id'] == rid][0]
        ok(e['nome'] == 'Empresa Editada Ltda' and e['status'] == 'inativo' and e['campos']['inputObservacoes'] == 'Mudei a observação.' and e['codigo'] == 'FOR-0015', 'nome, situação, observação editados; o código ficou FOR-0015')
        abre(pg, FOR_L)
        ok(pg.evaluate("FORNECEDORES.length") == 15, 'a lista tem 15 (14 exemplos + 1 novo)')
        pg.context.close()

    # ============================================================ [6] pessoa fisica e nomeChave
    if secao(6, 'Pessoa física: nome arrumado e nomeChave com o mesmo id'):
        pg = nova()
        novo_forn(pg, '  joão DA  silva ', '123.456.789-09', tipo='fisica', extra=False)
        r = gravados(pg)['fornecedores'][0]
        ok(r['nome'] == 'João da Silva' and r['tipo'] == 'fisica', 'o nome se arruma e o tipo é pessoa física (%s / %s)' % (r['nome'], r['tipo']))
        nc = pg.evaluate("JSON.parse(localStorage.getItem('deskNomesChave'))")
        ok(nc['fornecedores'][str(r['id'])] == {'nome': 'João da Silva', 'nomeChave': 'JOAO DA SILVA'}, 'deskNomesChave gravado com o id do registro: %s' % nc['fornecedores'])
        ok(len(nc['fornecedores']) == 1, 'um nomeChave só (o id do registro, não outro)')
        pg.context.close()

    # ============================================================ [7] barras
    if secao(7, 'Código repetido, sem nome e sem documento são barrados'):
        pg = nova()
        novo_forn(pg, 'Repetida Ltda', '55.555.555/0001-55', extra=False, codigo='FOR-0003')
        ok(erro_visivel(pg, 'erroCodigo'), 'código de outro fornecedor (FOR-0003): o erro aparece no campo')
        ok(pg.evaluate("document.getElementById('campoCodigo').classList.contains('has-error')"), 'o campo do código fica marcado')
        ok(gravados(pg) is None, 'e nada é gravado')
        pg.evaluate("document.getElementById('inputCodigo').value = 'FOR-0099'; document.getElementById('inputCodigo').dispatchEvent(new Event('input', { bubbles: true }))")
        ok(not erro_visivel(pg, 'erroCodigo'), 'mudar o código limpa o erro')
        pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(300)
        ok(gravados(pg) is not None and gravados(pg)['fornecedores'][0]['codigo'] == 'FOR-0099', 'com um código livre grava (FOR-0099)')
        pg.context.close()
        pg = nova()
        abre(pg, FOR_D, '?novo=1'); pg.evaluate("PARAM.aoSalvar = 'ficar'")
        pg.fill('#inputDocumento', '66.666.666/0001-66'); pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(250)
        ok(erro_visivel(pg, 'erroNome') and gravados(pg) is None, 'sem nome: o erro aparece e nada é gravado')
        pg.fill('#inputNome', 'Sem Documento Ltda'); pg.fill('#inputDocumento', ''); pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(250)
        ok(erro_visivel(pg, 'erroDocumento') and gravados(pg) is None, 'sem documento: o erro aparece e nada é gravado')
        pg.context.close()

    # ============================================================ [8] gravacao que falha
    if secao(8, 'Armazenamento cheio: nao sai da pagina e avisa'):
        pg = nova()
        abre(pg, FOR_D, '?novo=1')
        pg.fill('#inputNome', 'Sem Espaço Ltda'); pg.fill('#inputDocumento', '77.777.777/0001-77')
        pg.evaluate("() => { Storage.prototype.setItem = function () { throw new Error('QuotaExceededError'); }; }")
        pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(500)
        ok('pagina-cadastros-fornecedores-detalhe.html' in pg.url, 'continua na página do fornecedor')
        ok(erro_visivel(pg, 'erroGravar'), 'o aviso de que não gravou aparece')
        pg.context.close()

    # ============================================================ [9] sem erro de JS
    if secao(9, 'Sem erro de JS'):
        ok(not erros, 'nenhum erro de JavaScript nas seções anteriores: %s' % erros[:3])

    # ============================================================ [10] defeito plantado
    if secao(10, 'Defeito plantado: copias das telas com o defeito reprovam'):
        tmp = tempfile.mkdtemp(prefix='desk-fornecedor-gravado-')
        try:
            shutil.copytree(os.path.join(PASTA, 'telas'), os.path.join(tmp, 'telas'))
            import pathlib

            def planta(arq, a, bb):
                caminho = localiza.onde(arq).replace(PASTA, tmp)
                t = open(caminho, encoding='utf-8', newline='').read()
                assert t.count(a) == 1, (arq, a)
                open(caminho, 'w', encoding='utf-8', newline='').write(t.replace(a, bb))

            def uri(arq):
                return pathlib.Path(localiza.onde(arq).replace(PASTA, tmp)).as_uri()

            pg = nova()

            def fluxo(q_ficar=True):
                """Inclui dois fornecedores na copia e devolve (codigos, aparece_na_lista, reabre_nome_fantasia)."""
                def novo(nome, doc, fantasia):
                    pg.goto(uri(FOR_D) + '?novo=1'); pg.wait_for_load_state('load'); pg.wait_for_timeout(300)
                    pg.evaluate("PARAM.aoSalvar = 'ficar'")
                    pg.fill('#inputNome', nome); pg.fill('#inputDocumento', doc); pg.fill('#inputNomeFantasia', fantasia)
                    pg.click('#btnSalvarFornecedor'); pg.wait_for_timeout(300)
                pg.goto(uri(FOR_L)); pg.evaluate("localStorage.clear()")
                novo('Empresa A Ltda', '10.000.000/0001-01', 'Fantasia A')
                novo('Empresa B Ltda', '20.000.000/0001-02', 'Fantasia B')
                g = pg.evaluate("JSON.parse(localStorage.getItem('%s'))" % CHAVE)
                codigos = [f['codigo'] for f in g['fornecedores']]
                rid = g['fornecedores'][0]['id']
                pg.goto(uri(FOR_L)); pg.wait_for_load_state('load'); pg.wait_for_timeout(300)
                na_lista = pg.evaluate("FORNECEDORES.some(f => f.nome === 'Empresa A Ltda')")
                pg.goto(uri(FOR_D) + '?id=%d' % rid); pg.wait_for_load_state('load'); pg.wait_for_timeout(300)
                fantasia = pg.evaluate("document.getElementById('inputNomeFantasia').value")
                return codigos, na_lista, fantasia

            cod, lista, fant = fluxo()
            ok(cod == ['FOR-0015', 'FOR-0016'] and lista and fant == 'Fantasia A', 'a cópia sem defeito passa nas seções 2, 3 e 4 (controle)')

            planta(FOR_L, "forLer().fornecedores.forEach(g => { const i = FORNECEDORES.findIndex", "[].forEach(g => { const i = FORNECEDORES.findIndex")
            cod, lista, fant = fluxo()
            ok(not lista, 'DEFEITO 1: a lista que não lê a chave não mostra o fornecedor gravado (a seção 2 reprovaria)')

            planta(FOR_D, "const maior = forTodos().reduce(", "const maior = FOR_EXEMPLOS.reduce(")
            cod, lista, fant = fluxo()
            ok(cod != ['FOR-0015', 'FOR-0016'], 'DEFEITO 2: o código que ignora os gravados repete FOR-0015 (%s; a seção 3 reprovaria)' % cod)

            planta(FOR_D, "Object.keys(r.campos || {}).forEach(id => {", "Object.keys({}).forEach(id => {")
            cod, lista, fant = fluxo()
            ok(fant != 'Fantasia A', 'DEFEITO 3: a página que não devolve os `campos` reabre sem o nome fantasia (a seção 4 reprovaria)')
            pg.context.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    b.close()

print('\n%d asserções · FALHAS: %d' % (total[0], len(falhas)))
for f in falhas:
    print(' - ' + f)
sys.exit(1 if falhas else 0)
