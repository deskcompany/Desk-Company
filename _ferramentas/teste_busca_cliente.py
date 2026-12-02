# -*- coding: utf-8 -*-
# A busca do cliente cadastrado no Pedido de Venda e no PDV (30/nov/2026, §14.127):
#   [1] o bloco comum "CLIENTES PARA A BUSCA" e igual no Pedido e no PDV, depois do bloco dos clientes gravados (que segue igual nas 3 telas); o espelho dos 14
#       clientes bate com a lista de Cadastros > Clientes, campo a campo; o bloco das setas do Pedido e o do Vale-compra, na mesma posicao; uma regra so no Pedido;
#   [2] as funcoes comuns: busca sem acento e sem caixa por nome, CPF/CNPJ (com e sem pontuacao), e-mail e codigo; ate 8, na ordem do cadastro; os gravados por
#       cima (mesmo id troca, id novo vai para o fim), lidos na hora; registro gravado com campo faltando nao quebra; a mesma pessoa fisica;
#   [3] Pedido, a lista: abre com 1 caractere; a linha (nome, codigo, CPF/CNPJ, nascimento so de pessoa fisica, cidade, inativo); "Cadastrar ... como cliente novo"
#       com 3 caracteres ou mais; "Nenhum cliente encontrado"; texto escapado; temas e 390 px; nada cortado nem coberto;
#   [4] Pedido, o uso: escolher (nome, documento, id, fecha lista, cadastro rapido e selo, erro), teclado (setas, Enter, Esc, Tab), clique fora, blur e Salvar sem
#       reabrir, modo leitura, editar o nome depois de escolher, documento digitado a mao, "Dados do cliente" pelo id, as contas e vendas do exemplo so do dono;
#   [5] Pedido, o cadastro rapido e o Salvar: abre so quando deve (sem abrir e fechar enquanto ha resultados), nome exato vale como escolhido, homonimos,
#       pessoa fisica que ja existe, cliente criado uma vez so;
#   [6] PDV: a busca ve todos os clientes (exemplos e gravados) por nome, CPF/CNPJ, e-mail e codigo; limite so dos exemplos; cliente sem telefone ou documento
#       nao quebra nada; o cadastro rapido recusa a mesma pessoa fisica e o CPF/CNPJ de qualquer cliente; gravacao que falha;
#   [7] cliente criado e editado em Clientes aparece no Pedido e no PDV;
#   [8] sem erro de JS;
#   [9] DEFEITOS PLANTADOS numa copia fora do projeto: cada um reprova a sua secao; a copia sem defeito passa (controle).
# Roda no servidor de preview (porta 3000, `node servidor.js`) e respeita DESK_PASTA. DESK_FOTOS = pasta para as fotos.
from playwright.sync_api import sync_playwright
import os, re, glob, sys, shutil, tempfile, pathlib
import localiza
PASTA = os.environ.get('DESK_PASTA') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PASTA)
_ch = glob.glob('/opt/pw-browsers/chromium*/chrome-linux/chrome') + glob.glob('/opt/pw-browsers/chromium*/chrome-linux*/chrome')
CHROME = _ch[0] if _ch else None
SO = (sys.argv[1:] or [''])[0]
FOTOS = os.environ.get('DESK_FOTOS')
if FOTOS: os.makedirs(FOTOS, exist_ok=True)

CLI_D, CLI_L = 'pagina-cadastros-clientes-detalhe.html', 'pagina-cadastros-clientes.html'
PDV, PED, VALE = 'pagina-vendas-pdv.html', 'pagina-vendas-pedidos-detalhe.html', 'pagina-financas-vale-compra.html'

falhas = []
total = [0]
prova = [None]
COPIA = [None]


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


erros = []
b = None


def nova(w=1280, h=900):
    ctx = b.new_context(viewport={'width': w, 'height': h})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: erros.append(pg.url.split('/')[-1].split('?')[0] + ': ' + str(e)[:150]))
    pg.on('dialog', lambda d: d.dismiss())
    return pg


def abre(pg, arq, q='', espera=450):
    pg.goto(U(arq, q)); pg.wait_for_load_state('load'); pg.wait_for_timeout(espera)


# ---------------------------------------------------------------- os clientes gravados que a suite usa
G_JOAO = {'id': 9001, 'codigo': 'DS-00009', 'tipo': 'fisica', 'nome': 'João da Silva', 'nascimento': '10/05/1990', 'documento': '', 'email': 'joao.silva@exemplo.com', 'telefone': '(99) 99999-0001',
          'cidade': 'Imperatriz', 'status': 'ativo', 'nomeChave': 'JOAO DA SILVA', 'loja': 'Desk Shope', 'origem': 'Desk Shope', 'contato': 'cliente', 'cor': 'var(--chart-1)', 'clienteDesde': '30/11/2026'}
G_JOAO2 = {'id': 9002, 'codigo': 'DS-00010', 'tipo': 'fisica', 'nome': 'João da Silva', 'nascimento': '22/08/1985', 'documento': '111.222.333-44', 'email': '', 'telefone': '', 'cidade': '',
           'status': 'ativo', 'nomeChave': 'JOAO DA SILVA', 'loja': 'Desk Shope', 'origem': 'Desk Shope', 'contato': 'cliente', 'cor': 'var(--chart-1)', 'clienteDesde': '30/11/2026'}
G_ZE = {'id': 9003, 'nome': 'Zé Sem Dados'}                       # quase nada: sem tipo, codigo, documento, e-mail, telefone, cidade, situacao
G_NEGRITO = {'id': 9004, 'codigo': 'DS-00011', 'tipo': 'juridica', 'nome': '<b>Negrito</b> Ltda', 'documento': '', 'email': '', 'telefone': '', 'cidade': '', 'status': 'ativo'}
G_NORDESTE = {'id': 3, 'codigo': 'DS-00002', 'tipo': 'juridica', 'nome': 'Distribuidora Nordeste Norte Ltda', 'documento': '41.223.556/0001-09', 'email': 'contato@distnordeste.com.br',
              'telefone': '(99) 3524-1180', 'cidade': 'Imperatriz', 'status': 'ativo'}   # edita o exemplo 3 (o mesmo id)
TODOS_G = [G_JOAO, G_JOAO2, G_ZE, G_NEGRITO, G_NORDESTE]


def grava(pg, regs):
    pg.evaluate("(r) => localStorage.setItem('deskClientesGravados', JSON.stringify({ clientes: r, contador: { DS: 11 } }))", regs)


def limpa(pg):
    pg.evaluate("localStorage.clear(); sessionStorage.clear()")


def gravados(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('deskClientesGravados') || 'null')")


# ---------------------------------------------------------------- o Pedido
LER_LISTA = """() => { const c = document.getElementById('sugestoesCliente');
  return { aberta: c.classList.contains('open') && c.getClientRects().length > 0,
    itens: Array.from(c.querySelectorAll('.sugestao-item')).map(i => ({ nome: i.querySelector('.sugestao-nome').textContent, meta: (i.querySelector('.sugestao-meta') || {}).textContent || null,
                                                                      ativo: i.classList.contains('ativo'), novo: i.hasAttribute('data-novo') })),
    vazia: (c.querySelector('.sugestao-vazia') || {}).textContent || null, filhosDeTag: c.querySelectorAll('b, i, script').length }; }"""
LER_ESTADO = """() => ({ cli: document.getElementById('inputCliente').value, doc: document.getElementById('inputDoc').value,
  id: clienteEscolhido ? clienteEscolhido.id : null, bloco: document.getElementById('blocoCliente').classList.contains('aberto'),
  selo: document.getElementById('seloIncompleto').style.display !== 'none',
  erro: document.getElementById('erroCliente').classList.contains('show') && document.getElementById('erroCliente').getClientRects().length > 0,
  erroTxt: document.getElementById('erroCliente').textContent, campoErro: document.getElementById('inputCliente').classList.contains('erro'),
  lista: document.getElementById('sugestoesCliente').classList.contains('open'), foco: document.activeElement === document.getElementById('inputCliente'),
  aberto: CLIENTE_FINANCEIRO.aberto.length, vendas: ULTIMAS_VENDAS.length, atraso: contasEmAtraso().length, avisoAtraso: document.getElementById('avisoAtraso').style.display !== 'none' })"""


def lista(pg):
    return pg.evaluate(LER_LISTA)


def est(pg):
    return pg.evaluate(LER_ESTADO)


def ped(pg, q='?novo=1', regs=None, param=True, espera=600, limpar=True):
    abre(pg, PED, q)
    if limpar:
        pg.evaluate("localStorage.clear(); sessionStorage.clear()")
    if regs: grava(pg, regs)
    pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(espera)
    if param:
        pg.evaluate("PARAM.aoSalvar = 'ficar'")


def digita(pg, txt, limpar=True):
    if limpar:
        pg.fill('#inputCliente', '')
    pg.click('#inputCliente')
    pg.keyboard.type(txt)
    pg.wait_for_timeout(60)


def nomes(pg):
    return [i['nome'] for i in lista(pg)['itens'] if not i['novo']]


def salva(pg, senha='1234'):
    """Clica em Salvar e confirma o modal; devolve o texto do aviso final."""
    pg.evaluate("semSaldo = () => []")   # esta suite e sobre o cliente: a trava de saldo sai do caminho
    pg.click('#btnSalvar'); pg.wait_for_timeout(450)
    if pg.evaluate("document.getElementById('confirmModal') && document.getElementById('confirmModal').classList.contains('open')"):
        t = pg.inner_text('#confirmModalTexto')
        if 'Confirma' in t or 'reserva' in t:
            pg.evaluate("(s) => { const c = document.getElementById('campoSenhaModal'); if (c && getComputedStyle(c).display !== 'none') document.getElementById('inputSenhaModal').value = s; document.getElementById('btnConfirmModalConfirmar').click(); }", senha)
            pg.wait_for_timeout(450)
    return pg.inner_text('#confirmModalTexto') if pg.evaluate("document.getElementById('confirmModal') && document.getElementById('confirmModal').classList.contains('open')") else ''


def edita(pg):
    pg.evaluate("document.getElementById('btnEditarRegistro').click()"); pg.wait_for_timeout(200)


# =============================================================== [1] os blocos
def s1_blocos():
    MARCA_I, MARCA_F = '  // ===== CLIENTES PARA A BUSCA (bloco comum, 30/nov/2026; metaDoCliente entrou em 01/dez/2026) =====', '  // ===== FIM DO BLOCO CLIENTES PARA A BUSCA =====\n'
    a, c = texto(PED), texto(PDV)
    ia, ic = a.index(MARCA_I), c.index(MARCA_I)
    ba, bc = a[ia:a.index(MARCA_F, ia) + len(MARCA_F)], c[ic:c.index(MARCA_F, ic) + len(MARCA_F)]
    ok(ba == bc and len(ba) > 2000, 'o bloco CLIENTES PARA A BUSCA é igual no Pedido e no PDV (%d caracteres)' % len(ba))
    GI, GF = '  // ===== CLIENTES GRAVADOS E CODIGO POR LOJA', '  // ===== FIM DO BLOCO CLIENTES GRAVADOS =====\n'
    gr = {}
    for n in (CLI_D, PDV, PED):
        t = texto(n)
        i = t.index(GI); j = t.index(GF, i) + len(GF)
        gr.setdefault(t[i:j], []).append(n)
        if n in (PDV, PED):
            ok(t[j:].startswith(MARCA_I), '%s: o bloco da busca vem logo depois do bloco dos clientes gravados' % n)
    ok(len(gr) == 1, 'o bloco CLIENTES GRAVADOS E CODIGO POR LOJA segue byte a byte igual nas 3 telas: %d versões' % len(gr))
    for n in (PED, PDV):
        t = texto(n)
        ok(t.count('const CLIENTES_BASE_BUSCA') == 1 and t.count('function clientesParaBusca') == 1 and t.count('function buscarClientes') == 1 and t.count('function acharPessoaFisicaIgual') == 1,
           '%s: os nomes novos aparecem uma vez só (sem colidir com os da tela)' % n)
    # o bloco das setas: o do Vale-compra, na mesma posicao (logo antes do Esc do painel lateral)
    SI, SF = '  // ===== SETAS NA BUSCA COM SUGESTOES', '  // ===== ESC FECHA O PAINEL LATERAL'
    v, p = texto(VALE), texto(PED)
    sv, sp = v[v.index(SI):v.index(SF, v.index(SI))], p[p.index(SI):p.index(SF, p.index(SI))]
    ok(sv == sp, 'o bloco SETAS NA BUSCA COM SUGESTOES do Pedido é igual ao das outras telas (§14.70)')
    ok(p.index(SF) == p.index(SI) + len(sp) and p.count(SI) == 1 and p.count(SF) == 1, 'e fica na mesma posição: logo antes do Esc do painel lateral')
    ok('.sugestoes.open' in p[p.index(SF):p.index(SF) + 1200] and 'travarRolagemComListaAberta' in p and "'.dropdown-select-menu.open, .date-pop.open, .sugestoes.open, .pdv-sugestoes'" in p,
       'o Esc e a trava de rolagem do Pedido já conhecem .sugestoes.open')
    ok('CLIENTES_CONHECIDOS' not in p and 'CLIENTES_CONHECIDOS' not in texto(PDV), 'a lista fixa CLIENTES_CONHECIDOS saiu: uma regra só (situacaoDoCliente) decide quem é o cliente')
    ok(p.count('function avaliarCliente') == 1 and p.count('const clienteEhNovo') == 1 and p.count('const novoCliente') == 1 and 'const novoCliente = clienteEhNovo();' in p, 'avaliarCliente, clienteEhNovo e o novoCliente do Salvar leem a mesma regra')
    # o espelho: os 14 clientes, campo a campo
    pg = nova()
    abre(pg, CLI_L); limpa(pg); pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
    lista_cad = pg.evaluate("CLIENTES.map(c => ({ id: c.id, codigo: c.codigo, tipo: c.tipo, nome: c.nome, nascimento: c.nascimento || null, documento: c.documento || null, email: c.email || null, telefone: c.telefone || null, cidade: c.cidade || null, status: c.status || null }))")
    ok(len(lista_cad) == 14, 'a lista de Clientes tem os 14 de exemplo')
    for n in (PED, PDV):
        abre(pg, n)
        esp = pg.evaluate("CLIENTES_BASE_BUSCA.map(c => ({ id: c.id, codigo: c.codigo, tipo: c.tipo, nome: c.nome, nascimento: c.nascimento || null, documento: c.documento || null, email: c.email || null, telefone: c.telefone || null, cidade: c.cidade || null, status: c.status || null }))")
        dif = [(x['id'], k) for x, y in zip(lista_cad, esp) for k in x if x[k] != y[k]]
        ok(len(esp) == 14 and not dif, '%s: o espelho tem os 14 clientes, na ordem, e cada campo (id, codigo, tipo, nome, nascimento, documento, email, telefone, cidade, status) bate com a lista de Clientes: %s' % (n, dif[:3] or 'sem diferença'))
    pg.context.close()


# =============================================================== [2] as funcoes comuns
def s2_funcoes():
    pg = nova()
    for tela in (PED, PDV):
        nome_t = 'Pedido' if tela == PED else 'PDV'
        abre(pg, tela); limpa(pg); grava(pg, TODOS_G); pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
        B = lambda t, *a: pg.evaluate("(t) => buscarClientes(t).map(c => c.id)", t)
        ok(B('marina') == [1] and B('MARINA') == [1] and B('mArInA') == [1], '%s: a busca ignora a caixa' % nome_t)
        ok(B('camila rego') == [7] and B('camila rêgo') == [7] and B('patricia farias') == [13], '%s: e ignora o acento nos dois sentidos ("camila rego" acha "Camila Rêgo")' % nome_t)
        ok(B('joao') == [9001, 9002] and B('joão da silva') == [9001, 9002], '%s: "joao" acha os dois "João da Silva" gravados, na ordem do cadastro' % nome_t)
        ok(B('123.456.789-00') == [1] and B('12345678900') == [1] and B('456.789') == [1, 2, 4, 6], '%s: CPF com e sem pontuação acha o cliente; um pedaço dele acha todos os que o têm (4 cadastros), na ordem' % nome_t)
        ok(B('41.223.556/0001-09') == [3] and B('41223556000109') == [3] and B('41223556') == [3], '%s: CNPJ com e sem pontuação acha o cliente (o 3 é o exemplo editado em Clientes)' % nome_t)
        ok(B('111.222.333-44') == [9002] and B('11122233344') == [9002], '%s: o CPF do gravado também' % nome_t)
        ok(B('techsolutions') == [5] and B('RAFAEL.NOGUEIRA@') == [2], '%s: busca por e-mail' % nome_t)
        ok(B('ds-00003') == [6] and B('DB-0000') == [4, 9, 13] and B('ds-00009') == [9001], '%s: busca por código (com ou sem caixa; pedaço dele)' % nome_t)
        ok(B('marina 12') == [] and B('rafael 2') == [], '%s: termo com letras e números não casa documento solto ("marina 12")' % nome_t)
        ok(B('') == [] and B('   ') == [], '%s: termo vazio não devolve ninguém' % nome_t)
        todos, ordem = pg.evaluate("buscarClientes('a').map(c => c.id)"), pg.evaluate("clientesParaBusca().map(c => c.id)")
        ok(len(todos) == 8 and todos == [i for i in ordem if i in todos], '%s: no máximo 8, na ordem do cadastro: %s' % (nome_t, todos))
        # o registro gravado com quase nada nao quebra a busca (nem a do documento)
        r = pg.evaluate("(() => { try { return [buscarClientes('ze').map(c => c.id), buscarClientes('123').length, buscarClientes('xyz@').length, buscarClientes('ds-').length]; } catch (e) { return String(e); } })()")
        ok(isinstance(r, list) and r[0] == [9003], '%s: o gravado só com id e nome não quebra a busca por nome, documento, e-mail nem código: %s' % (nome_t, r))
        # os gravados por cima: mesmo id troca, id novo vai para o fim
        ids = pg.evaluate("clientesParaBusca().map(c => c.id)")
        ok(ids[:14] == list(range(1, 15)) and ids[14:] == [9001, 9002, 9003, 9004], '%s: 14 de exemplo e os gravados no fim: %s' % (nome_t, ids))
        ok(pg.evaluate("clientesParaBusca().filter(c => c.id === 3)[0].nome") == 'Distribuidora Nordeste Norte Ltda' and pg.evaluate("buscarClientes('nordeste').length") == 1,
           '%s: o gravado com o mesmo id (3) troca o exemplo, sem duplicar' % nome_t)
        # lido na hora: um cadastro feito em outra aba vale na busca seguinte, sem recarregar
        pg2 = pg.context.new_page()
        pg2.on('pageerror', lambda e: erros.append(str(e)[:150]))
        pg2.goto(U(CLI_L)); pg2.wait_for_load_state('load')
        pg2.evaluate("(() => { const g = JSON.parse(localStorage.getItem('deskClientesGravados')); g.clientes.push({ id: 9100, codigo: 'DS-00012', tipo: 'fisica', nome: 'Outra Aba Recente', nascimento: '01/02/1999', documento: '', email: '', telefone: '', cidade: '', status: 'ativo' }); localStorage.setItem('deskClientesGravados', JSON.stringify(g)); })()")
        pg2.close()
        ok(pg.evaluate("buscarClientes('outra aba').map(c => c.id)") == [9100], '%s: o cliente cadastrado em outra aba aparece na busca seguinte, sem recarregar a página' % nome_t)
        # a mesma pessoa fisica
        P_ = lambda n, d: pg.evaluate("([n, d]) => { const r = acharPessoaFisicaIgual(n, d); return r ? r.id : null; }", [n, d])
        ok(P_('João da Silva', '10/05/1990') == 9001 and P_('JOAO DA SILVA', '22/08/1985') == 9002 and P_('joão  da   silva', '10/05/1990') == 9001, '%s: o mesmo nome (nomeChave) e o mesmo nascimento é a mesma pessoa' % nome_t)
        ok(P_('João da Silva', '01/01/2000') is None and P_('João da Silva', '') is None and P_('', '10/05/1990') is None, '%s: nascimento diferente (ou sem nascimento) é outra pessoa' % nome_t)
        ok(P_('Distribuidora Nordeste Norte Ltda', '') is None and P_('Marina Duarte', '12/05/1990') == 1, '%s: empresa não entra; Marina Duarte com o nascimento dela sim' % nome_t)
    pg.context.close()


# =============================================================== [3] a lista do Pedido
def s3_lista():
    pg = nova()
    ped(pg, '?novo=1', TODOS_G)
    ok(pg.evaluate("document.getElementById('inputCliente').closest('.busca-produto-wrap') !== null && document.getElementById('sugestoesCliente').classList.contains('sugestoes')"), 'o campo do cliente está num .busca-produto-wrap com a caixa .sugestoes')
    ok(pg.get_attribute('#inputCliente', 'placeholder') == 'Nome, CPF/CNPJ ou e-mail do cliente' and pg.get_attribute('#inputCliente', 'autocomplete') == 'off', 'o placeholder (agora verdadeiro) e o autocomplete="off" ficam')
    digita(pg, 'a')
    L = lista(pg)
    ok(L['aberta'] and len(L['itens']) == 8 and not any(i['novo'] for i in L['itens']), 'com 1 caractere a lista abre, com até 8 e sem a opção de cadastrar (precisa de 3)')
    ok(L['itens'][0]['ativo'] and sum(1 for i in L['itens'] if i['ativo']) == 1, 'o primeiro item vem ativo, um só')
    digita(pg, 'ma')
    ok(lista(pg)['aberta'] and not any(i['novo'] for i in lista(pg)['itens']), 'com 2 caracteres ainda não oferece cadastrar')
    digita(pg, 'mar')
    L = lista(pg)
    ok(L['aberta'] and L['itens'][-1]['novo'] and L['itens'][-1]['nome'] == 'Cadastrar “mar” como cliente novo' and L['itens'][0]['nome'] == 'Marina Duarte',
       'com 3 caracteres: Marina e, por último, "Cadastrar “mar” como cliente novo" (%s)' % [i['nome'] for i in L['itens']])
    ok(L['itens'][0]['meta'] == 'DT-00001 · 123.456.789-00 · 12/05/1990 · Imperatriz', 'a linha: código · CPF · nascimento · cidade: "%s"' % L['itens'][0]['meta'])
    digita(pg, 'distribuidora')
    L = lista(pg)
    ok(len([i for i in L['itens'] if not i['novo']]) == 1 and L['itens'][0]['nome'] == 'Distribuidora Nordeste Norte Ltda' and L['itens'][0]['meta'] == 'DS-00002 · 41.223.556/0001-09 · Imperatriz',
       'empresa não mostra nascimento, e o gravado que editou o exemplo 3 aparece com o nome novo: "%s"' % L['itens'][0]['meta'])
    digita(pg, 'pedro henrique')
    ok(lista(pg)['itens'][0]['meta'] == 'DS-00003 · 456.789.012-33 · 30/11/1979 · Imperatriz · inativo', 'cliente inativo aparece com "inativo" no texto (e continua na lista): "%s"' % lista(pg)['itens'][0]['meta'])
    digita(pg, 'joão da silva')
    L = lista(pg)
    ok([i['meta'] for i in L['itens'] if not i['novo']] == ['DS-00009 · sem CPF · 10/05/1990 · Imperatriz', 'DS-00010 · 111.222.333-44 · 22/08/1985'],
       'homônimos se distinguem pelo nascimento; sem documento diz "sem CPF"; cidade vazia é omitida: %s' % [i['meta'] for i in L['itens']])
    ok(L['itens'][-1]['novo'] and L['itens'][-1]['nome'] == 'Cadastrar “joão da silva” como cliente novo', 'o item de cadastrar aparece inclusive quando o nome é igual ao de alguém (homônimo de verdade)')
    digita(pg, 'negrito')
    L = lista(pg)
    ok(L['itens'][0]['nome'] == '<b>Negrito</b> Ltda' and L['itens'][0]['meta'] == 'DS-00011 · sem CNPJ' and L['filhosDeTag'] == 0, 'texto com <b> é escapado (aparece como texto, sem virar negrito); empresa sem documento: "sem CNPJ"')
    digita(pg, 'zé sem')
    L = lista(pg)
    ok(L['itens'][0]['nome'] == 'Zé Sem Dados' and L['itens'][0]['meta'] == 'sem CPF', 'registro gravado com quase nada aparece e não quebra: "%s"' % L['itens'][0]['meta'])
    digita(pg, 'zzz')
    L = lista(pg)
    ok(L['aberta'] and L['vazia'] == 'Nenhum cliente encontrado para “zzz”.' and len(L['itens']) == 1 and L['itens'][0]['novo'] and L['itens'][0]['ativo'],
       'sem resultado: "Nenhum cliente encontrado para “zzz”." e o item de cadastrar (ativo): %s' % L['vazia'])
    digita(pg, 'zz')
    L = lista(pg)
    ok(L['aberta'] and L['vazia'] == 'Nenhum cliente encontrado para “zz”.' and not L['itens'], 'com 2 caracteres e sem resultado: só a mensagem, sem cadastrar')
    digita(pg, '<i>x')
    L = lista(pg)
    ok(L['vazia'] == 'Nenhum cliente encontrado para “<i>x”.' and L['filhosDeTag'] == 0, 'o texto digitado também é escapado na mensagem de vazio e no item de cadastrar')
    # sem acento, documento, e-mail e codigo pela lista
    digita(pg, 'camila rego'); ok(nomes(pg) == ['Camila Rêgo'], 'sem acento: "camila rego" acha Camila Rêgo')
    digita(pg, '12345678900'); ok(nomes(pg) == ['Marina Duarte'], 'CPF sem pontuação acha Marina')
    digita(pg, '123.456.789-00'); ok(nomes(pg) == ['Marina Duarte'], 'CPF com pontuação acha Marina')
    digita(pg, 'techsolutions'); ok(nomes(pg) == ['Tech Solutions Imperatriz Ltda'], 'e-mail acha a empresa')
    digita(pg, 'db-0000'); ok(nomes(pg) == ['Juliana Prado', 'Thiago Almeida', 'Patrícia Farias'], 'código acha os três da Desk Brands, na ordem do cadastro')
    # apagar tudo fecha
    digita(pg, 'ma'); pg.fill('#inputCliente', '')
    ok(not lista(pg)['aberta'], 'campo vazio: a lista fecha')
    pg.context.close()

    # ----- aparencia: temas, 390 px, nada cortado nem coberto
    for largura in (1280, 390):
        pg = nova(largura, 900)
        ped(pg, '?novo=1', TODOS_G)
        for escuro in (False, True):
            pg.evaluate("(e) => document.body.classList.toggle('dark', e)", escuro)
            digita(pg, 'mar')
            m = pg.evaluate("""() => {
              const c = document.getElementById('sugestoesCliente'), r = c.getBoundingClientRect();
              let preso = false;
              for (let el = c.parentElement; el && el !== document.body; el = el.parentElement) {
                const o = getComputedStyle(el);
                if (/(auto|scroll|hidden|clip)/.test(o.overflowX + ' ' + o.overflowY)) { const k = el.getBoundingClientRect(); if (r.left < k.left - 0.5 || r.right > k.right + 0.5 || r.bottom > k.bottom + 0.5 || r.top < k.top - 0.5) preso = true; }
              }
              const pts = [[0.5, 0.15], [0.5, 0.5], [0.5, 0.85], [0.1, 0.5], [0.9, 0.5]];
              const coberta = pts.some(q => { const e = document.elementFromPoint(r.x + r.width * q[0], r.y + r.height * q[1]); return !e || !c.contains(e); });
              const cs = getComputedStyle(c);
              return { naTela: r.left >= 0 && r.right <= innerWidth, preso: preso, coberta: coberta, raio: cs.borderRadius, z: cs.zIndex, largura: Math.round(r.width) };
            }""")
            nome_t = ('escuro' if escuro else 'claro') + ', %d px' % largura
            ok(m['naTela'] and not m['preso'] and not m['coberta'], 'lista (%s): dentro da tela, sem ser cortada pelo card nem coberta por outro elemento: %s' % (nome_t, m))
            if FOTOS and largura == 1280:
                pg.screenshot(path=os.path.join(FOTOS, 'pedido_lista_resultados_%s.png' % ('escuro' if escuro else 'claro')))
                digita(pg, 'zzz')
                pg.screenshot(path=os.path.join(FOTOS, 'pedido_lista_vazia_%s.png' % ('escuro' if escuro else 'claro')))
            if FOTOS and largura == 390 and escuro:
                pg.screenshot(path=os.path.join(FOTOS, 'pedido_lista_390.png'))
        pg.context.close()


# =============================================================== [4] o uso no Pedido
def s4_uso():
    pg = nova()
    ped(pg, '?novo=1', TODOS_G)
    pg.evaluate("window.__pq = 0; const o = pintarQuadroVale; pintarQuadroVale = (z) => { window.__pq++; return o(z); };")
    # escolher pelo clique: o erro de "sem cliente" sai
    pg.evaluate("semSaldo = () => []"); pg.click('#btnSalvar'); pg.wait_for_timeout(300)
    e0 = est(pg)
    ok(e0['erro'] and e0['campoErro'], 'antes: o Salvar sem cliente deixa o erro no campo')
    digita(pg, 'mar')
    pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(150)
    e = est(pg)
    ok(e['cli'] == 'Marina Duarte' and e['doc'] == '123.456.789-00' and e['id'] == 1, 'escolher preenche o nome e o CPF/CNPJ e guarda o id: %s / %s / %s' % (e['cli'], e['doc'], e['id']))
    ok(not e['lista'] and not e['bloco'] and not e['selo'] and not e['erro'] and not e['campoErro'], 'e fecha a lista, o cadastro rápido e o selo, e limpa o erro do cliente')
    ok(e['foco'], 'o clique na sugestão não tira o foco do campo (mousedown com preventDefault)')
    ok(pg.evaluate("window.__pq") >= 1 and pg.evaluate("clientePromo() === promoChaveCliente('Marina Duarte')"), 'o vale-compra e a promoção por cliente reavaliam com o cliente escolhido')
    ok(not pg.evaluate("document.getElementById('sugestoesCliente').classList.contains('open')"), 'o evento que o código dispara ao escolher não reabre a lista')
    # as contas e vendas do exemplo sao do dono
    ok(e['aberto'] == 0 and e['vendas'] == 0 and e['atraso'] == 0 and not e['avisoAtraso'], 'outro cliente (Marina) não herda as contas nem as vendas do exemplo, nem o aviso e o bloqueio de atraso: %s/%s/%s' % (e['aberto'], e['vendas'], e['atraso']))
    digita(pg, 'tech solutions'); pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(150)
    e = est(pg)
    ok(e['aberto'] == 3 and e['vendas'] == 6 and e['atraso'] == 1 and e['avisoAtraso'] and e['doc'] == '52.998.104/0001-77', 'voltar ao dono do exemplo (Tech Solutions) traz as 3 contas, as 6 vendas e o aviso de atraso de volta: %s/%s/%s' % (e['aberto'], e['vendas'], e['atraso']))
    ok(pg.evaluate("CLIENTE_FINANCEIRO.limite") == 25000, 'o limite de crédito não muda')
    pg.fill('#inputCliente', 'Tech Solutions Imperatriz Lt')
    e = est(pg)
    ok(e['aberto'] == 0 and e['vendas'] == 0 and not e['avisoAtraso'], 'um nome diferente do dono (mesmo parecido) perde as contas')
    # teclado
    digita(pg, 'a'); pg.keyboard.press('ArrowDown'); pg.keyboard.press('ArrowDown'); pg.keyboard.press('ArrowUp')
    L = lista(pg)
    ok([i['ativo'] for i in L['itens']].index(True) == 1, 'as setas andam pela lista (o bloco comum das setas)')
    pg.keyboard.press('ArrowDown'); n2 = lista(pg)['itens'][2]['nome']
    pg.keyboard.press('Enter'); pg.wait_for_timeout(120)
    ok(est(pg)['cli'] == n2 and not est(pg)['lista'], 'Enter escolhe o item ativo (o terceiro, não o primeiro): %s' % n2)
    digita(pg, 'mar'); pg.keyboard.press('ArrowUp')
    ok(lista(pg)['itens'][-1]['ativo'], 'a seta para cima, no primeiro, dá a volta e chega no "Cadastrar ... como cliente novo"')
    pg.keyboard.press('Enter'); pg.wait_for_timeout(120)
    e = est(pg)
    ok(e['bloco'] and e['selo'] and not e['lista'] and e['cli'] == 'mar' and e['id'] is None, 'Enter no "Cadastrar" abre o cadastro rápido e o selo, fecha a lista e não escolhe ninguém')
    # Esc fecha so a lista; Tab fecha; clique fora fecha
    digita(pg, 'mar'); pg.keyboard.press('Escape')
    e = est(pg)
    ok(not e['lista'] and e['cli'] == 'mar' and e['foco'], 'Esc fecha só a lista (o texto fica e o foco também)')
    pg.keyboard.press('Escape')
    ok(pg.evaluate("document.querySelectorAll('.event-drawer.open, .modal-card.open').length") == 0, 'um segundo Esc, sem lista, não faz nada de estranho')
    digita(pg, 'mar'); pg.keyboard.press('Tab'); pg.wait_for_timeout(80)
    ok(not est(pg)['lista'], 'Tab fecha a lista')
    digita(pg, 'mar'); pg.click('#tituloPedido'); pg.wait_for_timeout(80)
    ok(not est(pg)['lista'], 'clique fora fecha a lista (na captura)')
    digita(pg, 'mar'); pg.click('#inputDoc'); pg.wait_for_timeout(80)
    ok(not est(pg)['lista'], 'ir para o campo vizinho fecha a lista')
    # blur e Salvar nao reabrem
    digita(pg, 'Freguês Novo da Silva')
    ok(lista(pg)['aberta'], 'durante a digitação a lista está aberta (sem resultado: a mensagem e o cadastrar)')
    pg.locator('#inputCliente').blur(); pg.wait_for_timeout(150)
    e = est(pg)
    ok(not e['lista'] and e['cli'] == 'Freguês Novo da Silva' and e['bloco'], 'ao sair do campo o nome se arruma e a lista NÃO reabre (o input do arrumarAoSair não abre a lista), o cadastro rápido fica aberto')
    pg.evaluate("semSaldo = () => []"); pg.click('#btnSalvar'); pg.wait_for_timeout(300)
    ok(not est(pg)['lista'], 'o Salvar (blur falso dentro dele) também não abre a lista')
    pg.context.close()

    # modo leitura
    pg = nova()
    ped(pg, '?id=1', TODOS_G)
    ok(pg.evaluate("document.body.classList.contains('modo-leitura')") and pg.evaluate("document.querySelector('[data-leitura=inputCliente]').textContent.trim()") == 'Marina Duarte',
       'modo leitura: o campo some e o texto do cliente aparece (o wrap não quebrou a leitura)')
    pg.evaluate("document.getElementById('inputCliente').value = 'mar'; renderListaClientes();")
    ok(not est(pg)['lista'] and not pg.evaluate("document.getElementById('inputCliente').getClientRects().length"), 'modo leitura não abre a lista')
    pg.evaluate("document.getElementById('btnEditarRegistro').click()"); pg.wait_for_timeout(150)
    digita(pg, 'mar')
    ok(est(pg)['lista'], 'ao editar, a lista volta a abrir')
    pg.context.close()

    # editar o nome depois de escolher; documento a mao
    pg = nova()
    ped(pg, '?novo=1', TODOS_G)
    digita(pg, 'mar'); pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(120)
    pg.keyboard.type('x'); pg.wait_for_timeout(80)
    e = est(pg)
    ok(e['id'] is None and e['doc'] == '' and e['cli'] == 'Marina Duarte' + 'x', 'editar o nome depois de escolher: o id se perde e o documento que a escolha preencheu é limpo')
    digita(pg, 'mar'); pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(120)
    pg.fill('#inputDoc', '999'); pg.click('#inputCliente'); pg.keyboard.press('End'); pg.keyboard.type('y'); pg.wait_for_timeout(80)
    e = est(pg)
    ok(e['id'] is None and e['doc'] == '999', 'se a pessoa mexeu no documento depois de escolher, editar o nome não o apaga')
    pg.fill('#inputCliente', ''); pg.fill('#inputDoc', '555.666')
    digita(pg, 'Freguês Qualquer Silva')
    ok(est(pg)['doc'] == '555.666', 'documento digitado à mão é preservado enquanto não se escolhe um cliente')
    digita(pg, 'zé sem'); pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(120)
    ok(est(pg)['doc'] == '' and est(pg)['id'] == 9003, 'escolher um cliente sem documento deixa o campo vazio (não fica o que estava)')
    digita(pg, 'mar'); pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(120)
    ok(est(pg)['doc'] == '123.456.789-00', 'escolher outro põe o documento dele')
    pg.context.close()

    # Dados do cliente
    pg = nova()
    ped(pg, '?novo=1', TODOS_G)
    digita(pg, 'joão'); pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(120)
    with pg.expect_navigation():
        pg.evaluate("document.getElementById('linkDadosCliente').click()")
    pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
    ok(pg.url.endswith('pagina-cadastros-clientes-detalhe.html?id=9001') and pg.evaluate("document.querySelector('.main h1').textContent.trim()") == 'João da Silva',
       '"Dados do cliente" com o cliente escolhido abre pelo id, e o detalhe abre o cliente gravado: %s' % pg.url.split('/')[-1])
    ped(pg, '?novo=1', TODOS_G)
    digita(pg, 'Alguém Que Não Existe')
    with pg.expect_navigation():
        pg.evaluate("document.getElementById('linkDadosCliente').click()")
    ok('?nome=' in pg.url, 'sem cliente escolhido, continua pelo nome: %s' % pg.url.split('/')[-1])
    ped(pg, '?id=1', TODOS_G)
    ok(pg.evaluate("clienteEscolhido && clienteEscolhido.id") == 1, 'o pedido aberto de um cliente que é um cadastro só já tem o id escolhido (abre o cadastro pelo número)')
    pg.context.close()

    # ?novo=1 e os outros pedidos: o que acontece com as contas do exemplo
    pg = nova()
    ped(pg, '?novo=1', TODOS_G)
    e = est(pg)
    ok(e['aberto'] == 0 and e['vendas'] == 0 and not e['avisoAtraso'], '?novo=1: o pedido em branco não herda mais as contas e vendas do exemplo (antes herdava, e travava o Salvar por atraso do cliente dos exemplos): %s/%s' % (e['aberto'], e['vendas']))
    ped(pg, '', TODOS_G)
    e = est(pg)
    ok(e['aberto'] == 3 and e['vendas'] == 6 and e['avisoAtraso'], 'o exemplo desenhado na página (Tech Solutions) continua com as 3 contas, as 6 vendas e o aviso')
    ped(pg, '?id=1', TODOS_G)
    e = est(pg)
    ok(e['aberto'] == 0 and e['vendas'] == 0 and not e['avisoAtraso'], 'o pedido nº 1 (Marina) abre sem as contas do exemplo e sem o aviso de atraso (antes o aviso aparecia por engano): %s' % e['avisoAtraso'])
    pg.context.close()


# =============================================================== [5] o cadastro rapido e o Salvar
def s5_rapido():
    pg = nova()
    ped(pg, '?novo=1', TODOS_G)
    pg.click('#inputCliente')
    seq = []
    for ch in 'Marina Duarte':
        pg.keyboard.type(ch); seq.append(est(pg)['bloco'])
    ok(not any(seq), 'digitando "Marina Duarte" (a lista tem resultados) o cadastro rápido não abre e fecha por baixo dela: %s' % seq)
    seq = []
    pg.keyboard.type(' Silva'); seq.append(est(pg)['bloco'])
    ok(est(pg)['bloco'], 'quando nenhum cliente bate com a busca ("Marina Duarte Silva") o cadastro rápido abre, como hoje')
    pg.keyboard.press('Backspace'); pg.keyboard.press('Backspace'); pg.keyboard.press('Backspace'); pg.keyboard.press('Backspace'); pg.keyboard.press('Backspace'); pg.keyboard.press('Backspace')
    ok(not est(pg)['bloco'], 'apagar até voltar a ter resultados fecha de novo')
    digita(pg, 'Mari')
    ok(not est(pg)['bloco'], 'com resultados na lista ("Mari") não abre')
    digita(pg, 'xy')
    ok(not est(pg)['bloco'], 'com 2 caracteres não abre (precisa de mais de 2)')
    pg.click('#btnSalvar'); pg.wait_for_timeout(150)
    ok(pg.evaluate("(() => { const e = document.getElementById('erroCliente'); return e.classList.contains('show') && e.textContent; })()") == 'Informe o nome completo ou escolha o cliente na lista.',
       'nome de 2 letras que não é de ninguém não salva: pede o nome completo ou a escolha na lista (a venda sairia sem cliente cadastrado)')
    digita(pg, 'xyz')
    ok(est(pg)['bloco'] and est(pg)['selo'], 'com 3 caracteres e nenhum resultado abre, com o selo "cadastro incompleto"')
    # ao sair do campo com um nome que nao e de cliente cadastrado (mesmo com resultados na lista)
    digita(pg, 'Marina Du')
    ok(not est(pg)['bloco'], 'digitando "Marina Du" (há resultado) o cadastro rápido está fechado')
    pg.keyboard.press('Tab'); pg.wait_for_timeout(120)
    ok(est(pg)['bloco'] and not est(pg)['lista'], 'ao sair do campo com um nome que não é de cliente cadastrado, o cadastro rápido abre')
    # nome exato de cliente cadastrado, sem homonimo, vale como escolhido
    digita(pg, 'rafael nogueira'); pg.keyboard.press('Tab'); pg.wait_for_timeout(120)
    e = est(pg)
    ok(e['id'] == 2 and e['doc'] == '234.567.890-11' and not e['bloco'] and e['cli'] == 'Rafael Nogueira', 'o nome completo de cliente cadastrado (sem homônimo) vale como escolhido ao sair: id 2, documento preenchido, nome como no cadastro')
    pg.fill('#inputDoc', '777'); digita(pg, 'juliana prado'); pg.keyboard.press('Tab'); pg.wait_for_timeout(120)
    e = est(pg)
    ok(e['id'] == 4 and e['doc'] == '777', 'com o documento já preenchido, a escolha ao sair não o troca')
    digita(pg, 'Marina Duarte Silva'); pg.fill('#inputDoc', '')
    pg.context.close()

    # homonimos: nao escolhe sozinho; erro ao salvar; escolher na lista resolve
    pg = nova()
    ped(pg, '', TODOS_G)
    edita(pg)
    pg.evaluate("PARAM.bloquearPedidoAtrasoDias = 0")
    pg.fill('#inputCliente', 'João da Silva'); pg.locator('#inputCliente').blur(); pg.wait_for_timeout(150)
    e = est(pg)
    ok(e['id'] is None and not e['bloco'], 'com homônimos o nome exato não escolhe sozinho e não abre o cadastro rápido')
    salva(pg)
    e = est(pg)
    ok(e['erro'] and e['campoErro'] and e['erroTxt'] == 'Há mais de um cliente com este nome. Escolha na lista.' and gravados(pg)['clientes'] == TODOS_G, 'no Salvar, sem escolha, dá erro no campo: "%s", e nada é gravado' % e['erroTxt'])
    pg.click('#inputCliente'); pg.keyboard.press('End'); pg.keyboard.type(' ')
    pg.keyboard.press('Backspace')
    ok(lista(pg)['aberta'], 'voltar a digitar reabre a lista com os dois')
    pg.click('#sugestoesCliente .sugestao-item >> nth=1'); pg.wait_for_timeout(120)
    e = est(pg)
    ok(e['id'] == 9002 and e['doc'] == '111.222.333-44' and not e['erro'], 'escolher o segundo João pela lista resolve (id 9002, o CPF dele)')
    salva(pg)
    ok(not est(pg)['erro'], 'e o Salvar já não reclama do cliente')
    pg.context.close()

    # "Cadastrar como novo" de um homonimo de verdade: cria; mesma pessoa fisica: recusa
    pg = nova()
    ped(pg, '', None)
    edita(pg)
    pg.evaluate("PARAM.bloquearPedidoAtrasoDias = 0")
    digita(pg, 'Marina Duarte'); pg.click('#sugestoesCliente .sugestao-item[data-novo]'); pg.wait_for_timeout(120)
    e = est(pg)
    ok(e['bloco'] and e['selo'] and not e['lista'] and e['id'] is None, 'o item "Cadastrar ... como cliente novo" abre o cadastro rápido, mesmo com o nome igual ao de Marina (homônimo de verdade)')
    pg.fill('#inputNascimentoRapido', '12/05/1990')
    salva(pg)
    e = est(pg)
    ok(e['erro'] and e['erroTxt'] == 'Este cliente já existe, com o código DT-00001. Escolha na lista.' and e['campoErro'] and gravados(pg) is None, 'pessoa física que já existe (mesmo nome e nascimento): erro no campo, nada é criado: "%s"' % e['erroTxt'])
    pg.fill('#inputNascimentoRapido', '01/01/1980')
    salva(pg)
    g = gravados(pg)
    ok(g and len(g['clientes']) == 1 and g['clientes'][0]['nome'] == 'Marina Duarte' and g['clientes'][0]['nascimento'] == '01/01/1980' and g['clientes'][0]['codigo'] == 'DT-00004',
       'outra Marina Duarte (nascimento diferente) é criada na loja do pedido (Desk Tech): %s' % (g and [(c['nome'], c['codigo']) for c in g['clientes']]))
    n1 = len(g['clientes']) if g else 0
    salva(pg)
    g2 = gravados(pg)
    ok(g2 and len(g2['clientes']) == n1, 'salvar de novo depois de criar o cliente não cria outro (continua %d)' % n1)
    ok(est(pg)['id'] == (g2['clientes'][0]['id'] if g2 else None), 'e o cliente criado fica como o escolhido')
    pg.context.close()

    # cliente novo comum: cria uma vez so; o aviso do pedido diz o codigo
    pg = nova()
    ped(pg, '', None)
    edita(pg)
    pg.evaluate("PARAM.bloquearPedidoAtrasoDias = 0")
    pg.fill('#inputCliente', 'freguês novo da silva'); pg.locator('#inputCliente').blur(); pg.wait_for_timeout(200)
    pg.fill('#inputNascimentoRapido', '10/05/1990')
    t = salva(pg)
    g = gravados(pg)
    ok(g and len(g['clientes']) == 1 and g['clientes'][0]['nome'] == 'Freguês Novo da Silva', 'cliente novo é criado no Salvar')
    salva(pg); salva(pg)
    ok(len(gravados(pg)['clientes']) == 1, 'salvar mais duas vezes não cria outro cliente')
    ped(pg, '?novo=1', None, limpar=False); digita(pg, 'freguês novo')
    ok(nomes(pg) == ['Freguês Novo da Silva'], 'o cliente criado agora aparece na busca do próprio Pedido')
    pg.context.close()


# =============================================================== [6] o PDV
def pdv_pronto(pg, regs=None, loja=2, tudo=True):
    """Abre o PDV com o caixa aberto. `tudo=False` mantem o que ja ha no armazenamento (os clientes gravados em outras telas)."""
    pg.goto(U(PDV)); pg.wait_for_load_state('load')
    pg.evaluate("([r, tudo]) => { if (tudo) localStorage.clear(); else localStorage.removeItem('deskPdv'); localStorage.setItem('deskParametros', JSON.stringify({ pdvDescontoAVista: false })); if (r) localStorage.setItem('deskClientesGravados', JSON.stringify({ clientes: r, contador: { DS: 11 } })); }", [regs, tudo])
    pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(600)
    pg.evaluate("document.getElementById('btnAbrirCaixa').click()"); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#abrirLoja .dropdown-select-btn').click()"); pg.wait_for_timeout(120)
    pg.evaluate("(l) => document.querySelector('#abrirLoja .dropdown-select-item[data-value=\"' + l + '\"]').click()", str(loja)); pg.wait_for_timeout(120)
    pg.fill('#abrirTroco', '150'); pg.evaluate("document.getElementById('btnConfirmarAbertura').click()"); pg.wait_for_timeout(400)


def pdv_painel(pg):
    pg.evaluate("document.getElementById('btnCliente').click()"); pg.wait_for_timeout(300)


def pdv_lista(pg):
    return pg.evaluate("Array.from(document.querySelectorAll('#listaClientes .pdv-cli')).map(e => [e.querySelector('.pdv-cli-nome').textContent, e.querySelector('.pdv-cli-sub').textContent])")


def pdv_busca(pg, t):
    pg.fill('#buscaCliente', t); pg.wait_for_timeout(120)
    return [x[0] for x in pdv_lista(pg)]


def s6_pdv():
    pg = nova()
    pdv_pronto(pg, TODOS_G, loja=1)
    pdv_painel(pg)
    L = pdv_lista(pg)
    ok(len(L) == 8 and [x[0] for x in L][:3] == ['Marina Duarte', 'Rafael Nogueira', 'Distribuidora Nordeste Norte Ltda'], 'o painel sem texto lista no máximo 8, na ordem do cadastro (e o exemplo editado em Clientes aparece com o nome novo): %s' % [x[0] for x in L][:3])
    ok(pg.inner_text('#clienteDrawer .form-field label') == 'Nome, CPF/CNPJ, e-mail ou código', 'o rótulo da busca acompanha: "%s"' % pg.inner_text('#clienteDrawer .form-field label'))
    ok(pdv_busca(pg, 'rafael.nogueira') == ['Rafael Nogueira'], 'busca por e-mail')
    ok(pdv_busca(pg, 'db-0000') == ['Juliana Prado', 'Thiago Almeida', 'Patrícia Farias'], 'busca por código')
    ok(pdv_busca(pg, 'patricia') == ['Patrícia Farias'] and pdv_busca(pg, 'JOAO') == ['João da Silva', 'João da Silva'], 'sem acento e sem caixa; os dois João gravados aparecem (agora a busca vê os gravados)')
    ok(pdv_busca(pg, '12345678900') == ['Marina Duarte'] and pdv_busca(pg, '123.456.789-00') == ['Marina Duarte'] and pdv_busca(pg, '38114220') == ['Móveis Bom Preço Ltda'], 'CPF/CNPJ com e sem pontuação; o cliente nº 8, que o PDV não tinha, aparece')
    ok(pdv_busca(pg, 'zé sem') == ['Zé Sem Dados'] and 'sem CPF/CNPJ' in pdv_lista(pg)[0][1] and 'sem telefone' in pdv_lista(pg)[0][1], 'cliente quase sem dados: a linha mostra "sem CPF/CNPJ" e "sem telefone": "%s"' % pdv_lista(pg)[0][1])
    ok(pdv_busca(pg, 'joao')[0] == 'João da Silva' and pdv_lista(pg)[0][1] == 'sem CPF/CNPJ · (99) 99999-0001 · 10/05/1990 · DS-00009' and '22/08/1985' in pdv_lista(pg)[1][1], 'a linha mostra o documento (ou "sem CPF/CNPJ"), o telefone, o nascimento (para diferenciar os dois João) e o código: "%s"' % pdv_lista(pg)[0][1])
    ok(pdv_busca(pg, 'negrito') == ['<b>Negrito</b> Ltda'] and pg.evaluate("document.querySelectorAll('#listaClientes b').length") == 0, 'texto com <b> é escapado na lista do PDV')
    ok(pdv_busca(pg, 'zzzz') == [] and 'Nenhum cliente' in pg.inner_text('#listaClientes'), 'sem resultado a mensagem de vazio continua')
    # limite e usado: so os dos exemplos
    lim = pg.evaluate("todosClientes().map(c => [c.id, c.limite, c.usado])")
    d = {x[0]: x[1:] for x in lim}
    ok(d[1] == [2000, 350] and d[3] == [25000, 7130.5] and d[5] == [40000, 12000] and d[7] == [0, 0] and d[9001] == [0, 0] and len(lim) == 18, 'limite e usado: os exemplos do PDV mantêm os deles; os demais ficam com 0 e 0 (%d clientes)' % len(lim))
    # cliente sem telefone e sem documento: escolher e finalizar nao quebra nada
    pdv_busca(pg, 'zé sem'); pg.evaluate("document.querySelector('#listaClientes .pdv-cli').click()"); pg.wait_for_timeout(300)
    ok(pg.inner_text('#rotuloCliente') == 'Zé Sem Dados' and 'sem CPF/CNPJ' in pg.inner_text('#hintCliente') and 'sem telefone' in pg.inner_text('#hintCliente') and 'undefined' not in pg.inner_text('#hintCliente'), 'escolhido, o cliente aparece na venda sem "undefined": "%s"' % pg.inner_text('#hintCliente'))
    pg.fill('#qtdProduto', '1'); pg.fill('#buscaProduto', 'FON-BT-200'); pg.locator('#buscaProduto').press('Enter'); pg.wait_for_timeout(250)
    pg.evaluate("document.querySelector('#selVendedor .dropdown-select-btn').click()"); pg.wait_for_timeout(150)
    pg.evaluate("document.querySelector('#selVendedor .dropdown-select-item[data-value=\"6\"]').click()"); pg.wait_for_timeout(250)
    pg.evaluate("document.getElementById('btnContinuar').click()"); pg.wait_for_timeout(400)
    ok(pg.evaluate('momento') == 'finalizar' and 'undefined' not in pg.inner_text('#docClienteFin') and 'NaN' not in pg.inner_text('#docClienteFin'), 'a finalização mostra o cliente sem "undefined" nem "NaN": "%s"' % pg.inner_text('#docClienteFin')[:90])
    pg.evaluate("document.querySelector('#selAddReceb .dropdown-select-btn').click()"); pg.wait_for_timeout(150)
    pg.evaluate("document.querySelector('#selAddReceb .dropdown-select-item[data-value=\"dinheiro\"]').click()"); pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('btnFinalizar').click()"); pg.wait_for_timeout(500)
    if pg.evaluate("document.getElementById('confirmModal') && document.getElementById('confirmModal').classList.contains('open')"):
        pg.evaluate("(() => { const c = document.getElementById('campoSenhaModal'); if (c && getComputedStyle(c).display !== 'none') document.getElementById('inputSenhaModal').value = '1234'; document.getElementById('btnConfirmModalConfirmar').click(); })()"); pg.wait_for_timeout(400)
    v = pg.evaluate("JSON.parse(localStorage.getItem('deskPdv') || 'null')")
    ok(pg.evaluate('momento') == 'concluida' and 'Zé Sem Dados' in pg.inner_text('#concSub') and 'undefined' not in pg.inner_text('#concSub'), 'a venda conclui com o cliente sem documento e sem telefone: "%s"' % pg.inner_text('#concSub')[:80])
    ok(pg.evaluate("ultimaVenda.clienteDoc") == '' and pg.evaluate("ultimaVenda.clienteNome") == 'Zé Sem Dados', 'a venda grava o documento como texto vazio (não undefined)')
    pg.evaluate("document.getElementById('btnRecibo').click()"); pg.wait_for_timeout(300)
    ok('undefined' not in pg.inner_text('body') and 'Zé Sem Dados' in pg.inner_text('body'), 'o cupom mostra o nome sem "undefined" e sem a ponta solta do documento')
    ok(not [e for e in erros if e.startswith(PDV)], 'sem erro de JS no PDV até aqui: %s' % [e for e in erros if e.startswith(PDV)][:2])
    pg.context.close()

    # cadastro rapido: mesma pessoa fisica e CPF/CNPJ de qualquer cliente
    pg = nova()
    pdv_pronto(pg, TODOS_G)
    pdv_painel(pg)
    pg.evaluate("document.getElementById('btnNovoCliente').click()"); pg.wait_for_timeout(250)

    def cadastra(nome, nasc='', doc=''):
        pg.fill('#novoCliNome', nome); pg.fill('#novoCliNasc', nasc); pg.fill('#novoCliDoc', doc)
        pg.evaluate("document.getElementById('btnSalvarCliente').click()"); pg.wait_for_timeout(300)

    def erro_nome():
        return pg.evaluate("(() => { const e = document.getElementById('erroNovoCli'); return e.classList.contains('show') && e.getClientRects().length ? e.textContent : ''; })()")
    cadastra('Marina Duarte', '12/05/1990')
    ok(erro_nome() == 'Este cliente já existe, com o código DT-00001. Escolha na lista.', 'o cadastro rápido recusa a mesma pessoa física de um exemplo (Marina Duarte, 12/05/1990), no campo do nome: "%s"' % erro_nome())
    cadastra('joão da silva', '10/05/1990')
    ok(erro_nome() == 'Este cliente já existe, com o código DS-00009. Escolha na lista.', 'e a de um cliente gravado (João da Silva, 10/05/1990): "%s"' % erro_nome())
    cadastra('Marina Duarte', '01/01/1980')
    ok(erro_nome() == '' and pg.evaluate("venda.clienteId") not in (None, 1), 'outra Marina Duarte (nascimento diferente) é cadastrada e usada na venda')
    pdv_painel(pg); pg.evaluate("document.getElementById('btnNovoCliente').click()"); pg.wait_for_timeout(250)
    cadastra('Empresa Nova Ltda', '', '38.114.220/0001-15')
    ok('Já existe cliente com este CPF ou CNPJ' in erro_nome(), 'o CNPJ de um exemplo que o PDV não tinha (Móveis Bom Preço, nº 8) agora também é recusado: "%s"' % erro_nome())
    cadastra('Empresa Nova Ltda', '', '111.222.333-44')
    ok('Já existe cliente com este CPF ou CNPJ' in erro_nome() or 'tem 11 números e CNPJ tem 14' in erro_nome(), 'o CPF de um cliente gravado também')
    cadastra('Empresa Nova Ltda', '', '111.222.333-44')
    pg.context.close()

    # a gravacao falha: o cliente cadastrado aparece mesmo assim, sem duplicar quando grava
    pg = nova()
    pdv_pronto(pg, None)
    pg.evaluate("(() => { const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { if (k === 'deskClientesGravados') throw new Error('cheio'); return o.call(this, k, v); }; })()")
    pdv_painel(pg); pg.evaluate("document.getElementById('btnNovoCliente').click()"); pg.wait_for_timeout(250)
    pg.fill('#novoCliNome', 'Cliente Sem Gravacao'); pg.fill('#novoCliNasc', '10/05/1990'); pg.evaluate("document.getElementById('btnSalvarCliente').click()"); pg.wait_for_timeout(300)
    ok(pg.inner_text('#rotuloCliente') == 'Cliente Sem Gravacao' and gravados(pg) is None, 'com a gravação falhando o cliente ainda entra na venda (sem código)')
    pdv_painel(pg)
    ok(pdv_busca(pg, 'sem gravacao') == ['Cliente Sem Gravacao'] and pg.evaluate("todosClientes().filter(c => c.nome === 'Cliente Sem Gravacao').length") == 1, 'e aparece na busca, uma vez só (vem de clientesNovos)')
    pg.context.close()
    pg = nova()
    pdv_pronto(pg, None)
    pdv_painel(pg); pg.evaluate("document.getElementById('btnNovoCliente').click()"); pg.wait_for_timeout(250)
    pg.fill('#novoCliNome', 'Cliente Que Grava'); pg.fill('#novoCliNasc', '10/05/1990'); pg.evaluate("document.getElementById('btnSalvarCliente').click()"); pg.wait_for_timeout(300)
    pdv_painel(pg)
    ok(pg.evaluate("todosClientes().filter(c => c.nome === 'Cliente Que Grava').length") == 1 and pg.evaluate("clientesNovos.length") == 1, 'cliente gravado e também em clientesNovos: aparece uma vez só (sem duplicar por id)')
    pg.context.close()
    # 390 px e temas: a lista do painel
    for escuro in (False, True):
        pg = nova()
        pdv_pronto(pg, TODOS_G)
        pg.evaluate("(e) => document.body.classList.toggle('dark', e)", escuro)
        pdv_painel(pg); pg.fill('#buscaCliente', 'joao'); pg.wait_for_timeout(150)
        if FOTOS: pg.screenshot(path=os.path.join(FOTOS, 'pdv_busca_cliente_%s.png' % ('escuro' if escuro else 'claro')))
        ok(pdv_lista(pg) and pg.evaluate("document.getElementById('listaClientes').getBoundingClientRect().right <= innerWidth"), 'PDV, tema %s: a lista do painel cabe na tela' % ('escuro' if escuro else 'claro'))
        pg.context.close()


# =============================================================== [7] criado e editado em Clientes
def s7_clientes():
    pg = nova()
    abre(pg, CLI_D, '?novo=1'); limpa(pg)
    pg.evaluate("PARAM.aoSalvar = 'ficar'")
    pg.click('#tipoPessoaToggle button[data-tipo="fisica"]')
    pg.fill('#inputNome', 'Clara Nascimento Lima'); pg.fill('#inputDataNascimento', '03/04/1991'); pg.fill('#inputDocumento', '987.654.321-00')
    pg.click('#btnSalvarCliente'); pg.wait_for_timeout(350)
    g = gravados(pg)
    ok(g and len(g['clientes']) == 1, 'o cliente foi criado na página de Clientes: %s' % (g and g['clientes'][0]['codigo']))
    cod = g['clientes'][0]['codigo']
    ped(pg, '?novo=1', None, limpar=False); digita(pg, 'clara nasc')
    L = lista(pg)
    ok(nomes(pg) == ['Clara Nascimento Lima'] and cod in L['itens'][0]['meta'] and '987.654.321-00' in L['itens'][0]['meta'], 'o cliente criado em Clientes aparece na busca do Pedido, com código e CPF: "%s"' % L['itens'][0]['meta'])
    pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(120)
    ok(est(pg)['doc'] == '987.654.321-00', 'e ao escolher traz o CPF')
    pdv_pronto(pg, None, tudo=False)
    pdv_painel(pg)
    ok(pdv_busca(pg, 'clara nasc') == ['Clara Nascimento Lima'] and cod in pdv_lista(pg)[0][1], 'e na busca do PDV')
    # editar o nome em Clientes: o Pedido e o PDV mostram o nome novo
    abre(pg, CLI_D, '?id=%d' % g['clientes'][0]['id'])
    pg.evaluate("PARAM.aoSalvar = 'ficar'")
    pg.evaluate("document.getElementById('btnEditarRegistro') && document.getElementById('btnEditarRegistro').click()"); pg.wait_for_timeout(150)
    pg.fill('#inputNome', 'Clara Nascimento Souza'); pg.click('#btnSalvarCliente'); pg.wait_for_timeout(350)
    abre(pg, PED, '?novo=1'); digita(pg, 'clara nasc')
    ok(nomes(pg) == ['Clara Nascimento Souza'], 'o nome editado em Clientes vale no Pedido (o mesmo id substitui, sem duplicar): %s' % nomes(pg))
    pdv_pronto(pg, None, tudo=False); pdv_painel(pg)
    ok(pdv_busca(pg, 'clara nasc') == ['Clara Nascimento Souza'], 'e no PDV')
    pg.context.close()


# =============================================================== a execucao
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)

    if secao(1, 'Os blocos: igual no Pedido e no PDV, o espelho dos 14 clientes, as setas e uma regra so'):
        s1_blocos()
    if secao(2, 'As funcoes comuns: busca, gravados por cima, registro incompleto, mesma pessoa fisica'):
        s2_funcoes()
    if secao(3, 'Pedido: a lista (linha, cadastrar, vazio, escapado, temas e 390 px)'):
        s3_lista()
    if secao(4, 'Pedido: escolher, teclado, fora, blur, leitura, editar o nome, Dados do cliente, contas do exemplo'):
        s4_uso()
    if secao(5, 'Pedido: cadastro rapido, nome exato, homonimos, pessoa fisica que ja existe, salvar duas vezes'):
        s5_rapido()
    if secao(6, 'PDV: a busca ve todos os clientes; cliente incompleto; cadastro rapido; gravacao que falha'):
        s6_pdv()
    if secao(7, 'Cliente criado e editado em Clientes aparece no Pedido e no PDV'):
        s7_clientes()
    if secao(8, 'Sem erro de JS'):
        ok(not erros, 'nenhum erro de JS nas telas visitadas: %s' % (erros[:3] or 'nenhum'))

    # ============================================================ [9] defeitos plantados
    if secao(9, 'Defeitos plantados: copias das telas com o defeito reprovam a secao'):
        tmp = tempfile.mkdtemp(prefix='desk-busca-cliente-')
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

            def roda(dest, fns):
                COPIA[0] = dest; prova[0] = []
                try:
                    for fn in fns:
                        try:
                            fn()
                        except Exception as e:   # a copia com defeito pode travar a tela (um aviso que cobre o campo): a seção reprova do mesmo jeito
                            prova[0].append('a seção travou: ' + str(e).splitlines()[0][:80])
                    return list(prova[0])
                finally:
                    COPIA[0] = None; prova[0] = None

            def reprova(nome, dest, fn):
                r = roda(dest, [fn])
                ok(len(r) > 0, '%s: a seção reprova na cópia com o defeito (%d falhas; ex.: %s)' % (nome, len(r), r[0][:90] if r else ''))

            # controle: a copia sem defeito passa
            dest = copia_nova()
            r = roda(dest, [s2_funcoes, s3_lista, s4_uso, s5_rapido, s6_pdv, s7_clientes])
            ok(not r, 'controle: a cópia sem defeito passa nas seções 2 a 7 (%d falhas%s)' % (len(r), (': ' + r[0][:80]) if r else ''))

            d = copia_nova()
            planta(d, PED, "esc(c.nome) + '</div><div class=\"sugestao-meta\">'", "c.nome + '</div><div class=\"sugestao-meta\">'")
            reprova('DEFEITO 1 (a lista do Pedido não escapa o nome: <b> vira negrito)', d, s3_lista)

            d = copia_nova()
            planta(d, PED, "    const lista = CLIENTES_BASE_BUSCA.map(c => Object.assign({}, c));\n    cliLer().clientes.forEach(g => {", "    const lista = CLIENTES_BASE_BUSCA.map(c => Object.assign({}, c));\n    [].forEach(g => {")
            reprova('DEFEITO 2 (a busca do Pedido não lê os clientes gravados)', d, s2_funcoes)

            d = copia_nova()
            planta(d, PED, "const abrir = clienteEhNovo() && (fora || proposital || buscarClientes(nome).length === 0);", "const abrir = clienteEhNovo();")
            reprova('DEFEITO 3 (o cadastro rápido abre por baixo da lista enquanto se digita um nome com resultados)', d, s5_rapido)

            d = copia_nova()
            planta(d, PED, "if (s.tipo === 'unico') escolherClienteDaLista(s.reg, true);", "")
            reprova('DEFEITO 4 (o nome completo de cliente cadastrado não vale como escolhido ao sair do campo)', d, s5_rapido)

            d = copia_nova()
            planta(d, PED, "    CLIENTE_FINANCEIRO.aberto = dono ? FINANCEIRO_DO_EXEMPLO.aberto.slice() : [];", "    CLIENTE_FINANCEIRO.aberto = FINANCEIRO_DO_EXEMPLO.aberto.slice();")
            reprova('DEFEITO 5 (outro cliente herda as contas e o bloqueio de atraso do exemplo)', d, s4_uso)

            d = copia_nova()
            planta(d, PED, "const jaExiste = rapidoPessoaFisica() && !umaPalavra ? acharPessoaFisicaIgual(cli.value, document.getElementById('inputNascimentoRapido').value) : null;", "const jaExiste = null;")
            reprova('DEFEITO 6 (o Salvar cria a pessoa física que já existe)', d, s5_rapido)

            d = copia_nova()
            planta(d, PED, "    if (e.isTrusted) renderListaClientes();", "    renderListaClientes();")
            reprova('DEFEITO 7 (o input que o código dispara, do blur e da escolha, reabre a lista)', d, s4_uso)

            d = copia_nova()
            planta(d, PDV, "    clientesNovos.forEach(n => { if (!lista.some(c => c.id === n.id)) lista.push(n); });", "    clientesNovos.forEach(n => lista.push(n));")
            reprova('DEFEITO 8 (o PDV duplica o cliente que gravou e está em clientesNovos)', d, s6_pdv)

            d = copia_nova()
            planta(d, PDV, "    const igual = pf ? acharPessoaFisicaIgual(nome, nasc) : null;", "    const igual = null;")
            reprova('DEFEITO 9 (o cadastro rápido do PDV aceita a mesma pessoa física)', d, s6_pdv)

            d = copia_nova()
            planta(d, PDV, "const lista = termo === '' ? todos.slice(0, 8) : buscarClientes(termo, todos);", "const lista = todos.filter(c => semAcento(c.nome).indexOf(semAcento(termo)) !== -1).slice(0, 8);")
            reprova('DEFEITO 10 (a busca do PDV volta a ser só por nome: sem CPF/CNPJ, e-mail nem código)', d, s6_pdv)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    b.close()

print('\n%d asserções · FALHAS: %d' % (total[0], len(falhas)))
for f in falhas:
    print(' - ' + f)
sys.exit(1 if falhas else 0)
