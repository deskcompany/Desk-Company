# -*- coding: utf-8 -*-
# Os clientes cadastrados em todas as telas (01/dez/2026, §14.128). Pedido de venda e PDV ja buscavam os clientes de Cadastros > Clientes (os gravados em `deskClientesGravados`
# inclusive); as outras sete telas que ESCOLHEM ou IDENTIFICAM um cliente usavam listas fixas. Agora usam os blocos comuns LEITURA DOS CLIENTES GRAVADOS, CLIENTES PARA A BUSCA e
# CAMPO DE CLIENTE. E o vale-compra do Pedido passou a ser do cliente ESCOLHIDO (pelo id), e nunca de quem tem o mesmo nome (defeito confirmado de dinheiro: o vale de um
# homonimo gastava o do outro).
#   [1] os blocos: CLIENTES PARA A BUSCA (9 copias), LEITURA DOS CLIENTES GRAVADOS (7), CAMPO DE CLIENTE (6), MESMA PESSOA (2) e SETAS (7) identicos; CLIENTES_VALE saiu;
#       os `cad` de Contas a Receber batem com o cadastro;
#   [2] em cada uma das 6 telas do campo: o gravado aparece por nome, CPF, e-mail e codigo (inclusive o gravado depois de a tela abrir); o exemplo editado mostra o nome novo e nao
#       duplica; setas, Enter e clique escolhem; Esc fecha so a lista; digitar de novo desfaz a escolha; nome com HTML aparece como texto; cliente quase sem campos nao da erro;
#       homonimos sem escolha nao salvam e, com escolha, gravam o id certo;
#   [3] vale de cliente gravado SEM CPF: a lista, a pagina do vale, o saldo no Pedido e no PDV desse cliente, e o uso sai do vale dele;
#   [4] o vale do Pedido e do cliente escolhido (2g): homonimo com vale nos dois sentidos, nome inteiro antes de escolher, trocar de um para o outro, homonimos sem escolha,
#       cliente novo com o nome de quem tem vale, pedido aberto que ja usa vale salvo depois de surgir um homonimo;
#       trocar o cliente ou a loja de um pedido que ja usa vale (o vale nao acompanha: volta para o dono ao salvar);
#   [5] Contas a Receber: Consumidor Final, busca por fantasia, link ?id=, abrir/clonar/editar sem alteracao pendente, titulo do vale de um homonimo com o cliente certo;
#   [6] CRM: assunto de cliente gravado na lista, no quadro e na pagina; mudar o contato; buscar; cliente apagado vira "Cliente removido"; inativo so no assunto dele;
#   [7] Comissoes: afiliado gravado sem CPF, com Pix e lojas livres; a linha, a pagina dele e o pagamento em vale;
#   [8] Devolucao: PV-4821 antes e depois do cadastro, e o vale no id certo; exemplo com o CPF corrigido no cadastro continua sendo achado;
#   [9] sem erro de JS;
#   [10] DEFEITOS PLANTADOS numa copia fora do projeto: cada um reprova pela asserção certa; a copia sem defeito passa (controle).
# Roda no servidor de preview (porta 3000, `node servidor.js`) e respeita DESK_PASTA. DESK_FOTOS = pasta para as fotos.
from playwright.sync_api import sync_playwright
import os, re, glob, sys, json, shutil, tempfile, pathlib
import localiza
PASTA = os.environ.get('DESK_PASTA') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PASTA)
_ch = glob.glob('/opt/pw-browsers/chromium*/chrome-linux/chrome') + glob.glob('/opt/pw-browsers/chromium*/chrome-linux*/chrome')
CHROME = _ch[0] if _ch else None
SO = (sys.argv[1:] or [''])[0]
FOTOS = os.environ.get('DESK_FOTOS')
if FOTOS: os.makedirs(FOTOS, exist_ok=True)

PED, PDV, VALE, VALE_D = 'pagina-vendas-pedidos-detalhe.html', 'pagina-vendas-pdv.html', 'pagina-financas-vale-compra.html', 'pagina-financas-vale-compra-detalhe.html'
RECL, RECD, CAIXA = 'pagina-financas-contas-receber.html', 'pagina-financas-contas-receber-detalhe.html', 'pagina-financas-caixa-lancamento.html'
CRM, CRMD, COM, COMD = 'pagina-vendas-crm.html', 'pagina-vendas-crm-detalhe.html', 'pagina-financas-comissoes.html', 'pagina-financas-comissoes-detalhe.html'
DEV, CLI_D, CLI_L = 'pagina-logistica-devolucao-detalhe.html', 'pagina-cadastros-clientes-detalhe.html', 'pagina-cadastros-clientes.html'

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
    caminho = localiza.onde(arq)
    if COPIA[0]: caminho = caminho.replace(PASTA, COPIA[0])   # na prova dos defeitos, a copia (e nao o original)
    return open(caminho, encoding='utf-8', newline='').read().replace(chr(13), '')


erros = []
b = None


def nova(w=1280, h=800, tema=None):
    ctx = b.new_context(viewport={'width': w, 'height': h})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: erros.append(pg.url.split('/')[-1].split('?')[0] + ': ' + str(e)[:150]))
    pg.on('console', lambda m: erros.append('console: ' + m.text[:150]) if m.type == 'error' and 'favicon' not in m.text else None)
    pg.on('dialog', lambda d: d.dismiss())
    return pg


def abre(pg, arq, q='', espera=450):
    pg.goto(U(arq, q)); pg.wait_for_load_state('load'); pg.wait_for_timeout(espera)


# ---------------------------------------------------------------- os clientes gravados que a suite usa (ids de 13 digitos, como os do sistema)
BASE = 1764600000000


def reg(n, **c):
    r = dict(id=BASE + n, tipo='fisica', cidade='Imperatriz', status='ativo', loja='Desk Shope', origem='Desk Shope', contato='cliente', cor='var(--chart-1)', clienteDesde='01/12/2026', telefone='', email='', documento='', endereco='')
    r.update(c)
    if 'nome' in r: r['nomeChave'] = r['nome'].upper()
    return r


G_HOMO = reg(1, codigo='DS-00093', tipo='juridica', nome='Auto Peças Imperatriz Ltda', nomeChave='AUTO PECAS IMPERATRIZ LTDA')          # homonimo do exemplo 11, sem CNPJ
G_ROBERTA = reg(2, codigo='DS-00091', nome='Roberta Sem Cpf', nascimento='04/03/1992', email='roberta.semcpf@exemplo.com', telefone='(99) 90000-0002')   # sem CPF
G_NEGRITO = reg(3, codigo='DS-00094', nome='<b>x</b> "y"')
G_MINIMO = {'id': BASE + 4, 'tipo': 'fisica', 'nome': 'Zé Sem Dados', 'codigo': 'DS-00092'}                                             # so id, nome, tipo e codigo
G_INATIVA = reg(5, codigo='DS-00095', nome='Inativa Gravada', status='inativo', email='inativa@exemplo.com')
G_HELENA = reg(6, codigo='DS-00090', nome='Helena Afiliada', nascimento='02/02/1990', documento='999.888.777-66', email='helena.afiliada@exemplo.com', telefone='(99) 90000-0006')
G_MARINA = reg(0, codigo='DT-00001', nome='Marina Duarte Souza', nascimento='12/05/1990', documento='123.456.789-00', email='marina.duarte@gmail.com', telefone='(99) 98234-5501')
G_MARINA['id'] = 1                                                                                                                   # o exemplo 1, editado: o mesmo id
TODOS_G = [G_HOMO, G_ROBERTA, G_NEGRITO, G_MINIMO, G_INATIVA, G_HELENA, G_MARINA]


def grava(pg, regs, contador=None):
    pg.evaluate("([r, c]) => localStorage.setItem('deskClientesGravados', JSON.stringify({ clientes: r, contador: c }))", [regs, contador or {'DS': 95}])


def limpa(pg):
    pg.evaluate("localStorage.clear(); sessionStorage.clear()")


LER_LISTA = """(caixa) => { const c = document.querySelector(caixa);
  return { aberta: c.classList.contains('open') && c.getClientRects().length > 0,
    itens: Array.from(c.querySelectorAll('.sugestao-item')).map(i => ({ nome: i.querySelector('.sugestao-nome').textContent, meta: (i.querySelector('.sugestao-meta') || {}).textContent || '',
                                                                      ativo: i.classList.contains('ativo'), id: i.getAttribute('data-id') })),
    vazia: (c.querySelector('.sugestao-vazia') || {}).textContent || null, tags: c.querySelectorAll('b, i, script, img').length }; }"""


def lista(pg, caixa):
    return pg.evaluate(LER_LISTA, caixa)


def digita(pg, campo, txt):
    pg.fill(campo, '')
    pg.click(campo)
    pg.keyboard.type(txt)
    pg.wait_for_timeout(80)


def nomes(pg, caixa):
    return [i['nome'] for i in lista(pg, caixa)['itens']]


# ---------------------------------------------------------------- as 6 telas que tem o campo de cliente
# abrir = o que deixa o campo a mostra; campo/caixa; atual = JS que devolve o id do cliente escolhido (ou null); painel = seletor do painel lateral que NAO pode fechar com o Esc da lista
TELAS = [
    dict(nome='Vale-compra', arq=VALE, q='', abrir="document.getElementById('btnIncluirVale').click()", campo='#buscaClienteVale', caixa='#sugestoesCliente', painel='#incDrawer.open',
         atual="(() => { const r = campoCliente.atual(); return r ? r.id : null; })()", marina=[]),
    dict(nome='Contas a Receber', arq=RECD, q='', abrir=None, campo='#inputCliente', caixa='#sugestoesCliente', painel=None,
         atual="(() => { const r = campoCli.atual(); return r ? r.id : null; })()", marina=[]),
    dict(nome='Caixa', arq=CAIXA, q='', abrir=None, campo='#inputPessoa', caixa='#sugestoesPessoa', painel=None,
         atual="(() => { const r = buscaPessoa.atual(); return r ? r.id : null; })()", marina=['Marina Alves']),
    dict(nome='CRM', arq=CRM, q='', abrir="abrirAssunto(null)", campo='#novoClienteBusca', caixa='#sugestoesNovoCliente', painel='#assuntoDrawer.open',
         atual="(() => { const r = campoNovoCliente.atual(); return r ? r.id : null; })()", marina=[]),
    dict(nome='CRM detalhe', arq=CRMD, q='?id=1', abrir="abrirEditarAssunto()", campo='#edClienteBusca', caixa='#sugestoesEdCliente', painel='#assuntoDrawer.open',
         atual="(() => { const r = campoEdCliente.atual(); return r ? r.id : null; })()", marina=[]),
    dict(nome='Comissões', arq=COM, q='', abrir="abrirIncluir()", campo='#incClienteBusca', caixa='#sugestoesIncCliente', painel='#incDrawer.open',
         atual="(() => { const r = campoIncCliente.atual(); return r ? r.id : null; })()", marina=[]),
]


def prepara(pg, d, regs=None):
    """Abre a tela com o armazenamento limpo, deixa o campo a mostra e SO ENTAO grava os clientes (o gravado depois de a tela abrir tem de aparecer)."""
    abre(pg, d['arq'], d['q'])
    limpa(pg)
    pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(450)
    if d['abrir']:
        pg.evaluate(d['abrir']); pg.wait_for_timeout(400)
    if regs is not None:
        grava(pg, regs)


def trecho(t, ini, fim):
    i = t.index(ini)
    return t[i:t.index(fim, i) + len(fim)]


# =============================================================== [1] os blocos
def s1_blocos():
    NOVE = [PED, PDV, VALE, RECD, CAIXA, CRM, CRMD, COM, DEV]
    SETE = [VALE, RECD, CAIXA, CRM, CRMD, COM, DEV]
    SEIS = [VALE, RECD, CAIXA, CRM, CRMD, COM]
    A_I, A_F = '  // ===== CLIENTES PARA A BUSCA (bloco comum, 30/nov/2026; metaDoCliente entrou em 01/dez/2026) =====', '  // ===== FIM DO BLOCO CLIENTES PARA A BUSCA =====\n'
    B_I, B_F = '  // ===== LEITURA DOS CLIENTES GRAVADOS (bloco comum, 01/dez/2026) =====', '  // ===== FIM DO BLOCO LEITURA DOS CLIENTES GRAVADOS =====\n'
    C_I, C_F = '  // ===== CAMPO DE CLIENTE (bloco comum, 01/dez/2026) =====', '  // ===== FIM DO BLOCO CAMPO DE CLIENTE =====\n'
    P_I, P_F = '  // ===== MESMA PESSOA (bloco comum, 01/dez/2026) =====', '  // ===== FIM DO BLOCO MESMA PESSOA =====\n'
    S_I, S_F = '  // ===== SETAS NA BUSCA COM SUGESTOES', '  // ===== ESC FECHA O PAINEL LATERAL'
    G_I, G_F = '  // ===== CLIENTES GRAVADOS E CODIGO POR LOJA', '  // ===== FIM DO BLOCO CLIENTES GRAVADOS =====\n'
    T = {n: texto(n) for n in NOVE}
    a = {n: trecho(T[n], A_I, A_F) for n in NOVE}
    ok(len(set(a.values())) == 1 and len(a[PED]) > 2000, 'o bloco CLIENTES PARA A BUSCA é igual nas 9 telas (%d versões, %d caracteres)' % (len(set(a.values())), len(a[PED])))
    ok(all(a[n].count('function metaDoCliente') == 1 and a[n].count('function buscarClientes') == 1 and a[n].count('function clientesParaBusca') == 1 and 'acharPessoaFisicaIgual' not in a[n] for n in NOVE),
       'nele moram clientesParaBusca, buscarClientes e metaDoCliente; acharPessoaFisicaIgual saiu dele')
    ok(all(T[n].count('function metaDoCliente') == 1 and T[n].count('const CLIENTES_BASE_BUSCA') == 1 and T[n].count('const buscaTexto') == 1 for n in NOVE), 'cada nome aparece uma vez só em cada tela (sem colidir com os da tela)')
    bb = {n: trecho(T[n], B_I, B_F) for n in SETE}
    ok(len(set(bb.values())) == 1, 'o bloco LEITURA DOS CLIENTES GRAVADOS é igual nas 7 telas que só leem (%d versões)' % len(set(bb.values())))
    ok(all(T[n].index(B_F) + len(B_F) <= T[n].index(A_I) and T[n][T[n].index(B_F) + len(B_F):].startswith(A_I) for n in SETE), 'e vem logo antes do bloco CLIENTES PARA A BUSCA')
    g = trecho(T[PED], G_I, G_F)
    ler_g = g[g.index('  function cliLer() {'):g.index('  function cliGravar')]
    ok(ler_g in bb[VALE] and "const CLI_CHAVE = 'deskClientesGravados';" in bb[VALE] and 'cliGravar' not in bb[VALE] and 'cliCriar' not in bb[VALE] and 'PREFIXO' not in bb[VALE],
       'cliLer é byte a byte a do bloco CLIENTES GRAVADOS, e o bloco novo só lê (sem cliGravar, cliCriar nem prefixos)')
    ok(all(T[n].count('const CLI_CHAVE') == 1 and T[n].count('function cliLer') == 1 for n in NOVE), 'CLI_CHAVE e cliLer aparecem uma vez em cada tela')
    c = {n: trecho(T[n], C_I, C_F) for n in SEIS}
    ok(len(set(c.values())) == 1 and len(c[VALE]) > 3000, 'o bloco CAMPO DE CLIENTE é igual nas 6 telas do campo (%d versões, %d caracteres)' % (len(set(c.values())), len(c[VALE])))
    ok(all(T[n].count('function inicializarCampoCliente') == 1 for n in SEIS) and all('inicializarCampoCliente' not in T[n] for n in (PED, PDV, DEV)),
       'a função existe uma vez nas 6 telas; o Pedido, o PDV e a Devolução não a têm (o Pedido e o PDV seguem com o campo deles)')
    ok(all(T[n][T[n].index(A_F) + len(A_F):].startswith(C_I) for n in SEIS), 'e o bloco do campo vem logo depois do CLIENTES PARA A BUSCA')
    p = {n: trecho(T[n], P_I, P_F) for n in (PED, PDV)}
    ok(p[PED] == p[PDV] and 'function acharPessoaFisicaIgual' in p[PED] and T[PED][T[PED].index(A_F) + len(A_F):].startswith(P_I) and T[PDV][T[PDV].index(A_F) + len(A_F):].startswith(P_I),
       'o bloco MESMA PESSOA (acharPessoaFisicaIgual, que usa nomeChave) é igual no Pedido e no PDV e vem logo depois do CLIENTES PARA A BUSCA')
    ok(all('acharPessoaFisicaIgual' not in T[n] for n in NOVE if n not in (PED, PDV)), 'as outras 7 telas não têm acharPessoaFisicaIgual')
    # as setas: o mesmo bloco, na mesma posicao, em toda tela que tem a caixa de sugestoes dos clientes
    TELAS_S = [PED] + SEIS
    s = {}
    for n in TELAS_S:
        t = T[n] if n in T else texto(n)
        s[n] = t[t.index(S_I):t.index(S_F, t.index(S_I))]
    ok(len(set(s.values())) == 1 and all(texto(n).count(S_I) == 1 for n in TELAS_S), 'o bloco SETAS NA BUSCA COM SUGESTOES é igual nas 7 telas com a caixa de clientes (%d versões)' % len(set(s.values())))
    ok(all(T[n].index(S_F) == T[n].index(S_I) + len(s[n]) for n in SEIS), 'e fica na mesma posição: logo antes do Esc do painel lateral')
    # a lista fixa saiu
    todas = [n for n in localiza.nomes()]
    ok(not [n for n in todas if 'CLIENTES_VALE' in texto(n)], 'CLIENTES_VALE não existe em nenhuma tela')
    ok('const CLIENTES_C' in texto(COM) and not re.search(r"CLIENTES_C\.(filter|map|forEach)", texto(COM)[texto(COM).index('// ===== INCLUIR AFILIADO'):]), 'Comissões: CLIENTES_C fica no bloco que as 5 telas compartilham, mas o Incluir afiliado não o usa mais')
    # os `cad` de Contas a Receber batem com o cadastro, pelo nome (a lista e a pagina)
    pg = nova()
    abre(pg, RECD)
    base = {r['id']: r['nome'] for r in pg.evaluate("CLIENTES_BASE_BUSCA.map(c => ({ id: c.id, nome: c.nome }))")}
    d = pg.evaluate("CLIENTES.filter(c => c.id < 100).map(c => [c.id, c.cad || null, c.nome])")
    abre(pg, RECL)
    l = pg.evaluate("CLIENTES.filter(c => c.id < 100).map(c => [c.id, c.cad || null, c.nome])")
    ok(d == l and len(d) == 7, 'a lista e a página de Contas a Receber têm os mesmos 7 clientes de exemplo, com o mesmo `cad`')
    ok(all(x[1] is None or base.get(x[1]) == x[2] for x in d) and [x[2] for x in d if x[1] is None] == ['Consumidor Final'] and sorted(x[1] for x in d if x[1]) == [1, 3, 5, 11, 12, 14],
       'cada `cad` é o id do cadastro com o mesmo nome (1, 3, 5, 11, 12, 14) e o Consumidor Final fica sem `cad`: %s' % d)
    pg.context.close()


# =============================================================== [2] o campo, em cada tela
def modal_aberto(pg):
    return pg.evaluate("!!document.getElementById('confirmModal') && document.getElementById('confirmModal').classList.contains('open')")


def confirma(pg, senha='1234'):
    """Confirma o modal aberto (com a senha, se ele pedir) e devolve o texto dele antes de confirmar."""
    t = pg.inner_text('#confirmModalTexto')
    pg.evaluate("(s) => { const c = document.getElementById('campoSenhaModal'); if (c && getComputedStyle(c).display !== 'none') document.getElementById('inputSenhaModal').value = s; document.getElementById('btnConfirmModalConfirmar').click(); }", senha)
    pg.wait_for_timeout(450)
    return t


def fecha_aviso(pg):
    if modal_aberto(pg):
        pg.evaluate("fecharModalConfirmacao()"); pg.wait_for_timeout(200)


def atual(pg, d):
    return pg.evaluate(d['atual'])


def campo_basico(pg, d):
    n = d['nome']
    # --- o gravado depois de a tela abrir, por nome, CPF, e-mail e codigo
    prepara(pg, d, [G_ROBERTA, G_HELENA, G_HOMO])
    digita(pg, d['campo'], 'roberta sem')
    ok(nomes(pg, d['caixa']) == ['Roberta Sem Cpf'], '%s: o cliente gravado DEPOIS de a tela abrir aparece pelo nome, sem recarregar: %s' % (n, nomes(pg, d['caixa'])))
    L = lista(pg, d['caixa'])
    ok(L['aberta'] and L['itens'][0]['ativo'] and 'DS-00091' in L['itens'][0]['meta'] and 'sem CPF' in L['itens'][0]['meta'], '%s: a linha traz o código e "sem CPF" (a meta do cliente): %s' % (n, L['itens'][0]['meta']))
    digita(pg, d['campo'], '99988877766')
    ok(nomes(pg, d['caixa']) == ['Helena Afiliada'], '%s: acha pelo CPF, só com números: %s' % (n, nomes(pg, d['caixa'])))
    digita(pg, d['campo'], '999.888.777')
    ok(nomes(pg, d['caixa']) == ['Helena Afiliada'], '%s: e pelo CPF com pontuação, pela metade' % n)
    digita(pg, d['campo'], 'HELENA.afiliada@')
    ok(nomes(pg, d['caixa']) == ['Helena Afiliada'], '%s: pelo e-mail, sem importar a caixa' % n)
    digita(pg, d['campo'], 'ds-00090')
    ok(nomes(pg, d['caixa']) == ['Helena Afiliada'], '%s: pelo código' % n)
    digita(pg, d['campo'], 'ds-0009')
    ok(len(nomes(pg, d['caixa'])) >= 3, '%s: e um pedaço do código acha vários: %d' % (n, len(nomes(pg, d['caixa']))))
    # --- o exemplo editado em Clientes mostra o nome novo, e uma vez so
    grava(pg, [G_MARINA])
    digita(pg, d['campo'], 'marina')
    ok(nomes(pg, d['caixa']) == ['Marina Duarte Souza'] + d['marina'], '%s: o exemplo editado no cadastro mostra o nome novo e não aparece duas vezes: %s' % (n, nomes(pg, d['caixa'])))
    digita(pg, d['campo'], 'marina duarte')
    ok(nomes(pg, d['caixa']) == ['Marina Duarte Souza'], '%s: e o nome antigo já não é achado como se fosse outro cliente' % n)
    # --- sem resultado
    digita(pg, d['campo'], 'zzzzqq')
    L = lista(pg, d['caixa'])
    ok(L['aberta'] and not L['itens'] and L['vazia'] and 'zzzzqq' in L['vazia'] and L['vazia'].endswith('”.'), '%s: sem resultado a lista diz o que não achou: "%s"' % (n, L['vazia']))


def campo_teclado(pg, d):
    n = d['nome']
    prepara(pg, d, [G_HOMO])
    digita(pg, d['campo'], 'auto peças imperatriz')
    L = lista(pg, d['caixa'])
    ok([i['nome'] for i in L['itens']] == ['Auto Peças Imperatriz Ltda'] * 2 and L['itens'][0]['id'] == '11' and L['itens'][1]['id'] == str(G_HOMO['id']) and L['itens'][0]['ativo'] and not L['itens'][1]['ativo'],
       '%s: os dois "Auto Peças Imperatriz Ltda" aparecem, o do cadastro de exemplo primeiro, com o primeiro ativo: %s' % (n, [(i['id'], i['meta']) for i in L['itens']]))
    ok(L['itens'][0]['meta'] != L['itens'][1]['meta'], '%s: e a linha de cada um os diferencia (código): %s' % (n, [i['meta'] for i in L['itens']]))
    pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(60)
    ok([i['ativo'] for i in lista(pg, d['caixa'])['itens']] == [False, True], '%s: a seta para baixo passa o ativo para o segundo' % n)
    pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
    ok(atual(pg, d) == G_HOMO['id'] and not lista(pg, d['caixa'])['aberta'], '%s: seta e Enter escolhem o segundo (o gravado, id %s) e fecham a lista: %s' % (n, G_HOMO['id'], atual(pg, d)))
    ok(pg.input_value(d['campo']) == 'Auto Peças Imperatriz Ltda', '%s: o campo mostra o nome do escolhido' % n)
    digita(pg, d['campo'], 'auto peças imperatriz')
    pg.click(d['caixa'] + ' .sugestao-item >> nth=0'); pg.wait_for_timeout(200)
    ok(atual(pg, d) == 11 and not lista(pg, d['caixa'])['aberta'], '%s: o clique no primeiro escolhe o do exemplo (id 11): %s' % (n, atual(pg, d)))
    # digitar de novo desfaz a escolha
    pg.keyboard.type('x'); pg.wait_for_timeout(80)
    ok(atual(pg, d) is None, '%s: digitar depois de escolher desfaz a escolha' % n)
    # Esc fecha so a lista
    digita(pg, d['campo'], 'marina')
    ok(lista(pg, d['caixa'])['aberta'], '%s: a lista abre' % n)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
    painel_ok = True if not d['painel'] else pg.evaluate("(s) => !!document.querySelector(s)", d['painel'])
    ok(not lista(pg, d['caixa'])['aberta'] and painel_ok and pg.input_value(d['campo']) == 'marina', '%s: o Esc fecha só a lista: o painel continua aberto e o texto fica' % n)
    if d['painel']:
        pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
        ok(not pg.evaluate("(s) => !!document.querySelector(s)", d['painel']), '%s: o Esc seguinte, sem lista, fecha o painel (como sempre)' % n)
        pg.evaluate(d['abrir']); pg.wait_for_timeout(350)
    # Tab e clicar fora tambem fecham
    digita(pg, d['campo'], 'marina')
    pg.keyboard.press('Tab'); pg.wait_for_timeout(120)
    ok(not lista(pg, d['caixa'])['aberta'], '%s: Tab fecha a lista' % n)
    digita(pg, d['campo'], 'marina')
    pg.mouse.click(5, 5); pg.wait_for_timeout(120)
    ok(not lista(pg, d['caixa'])['aberta'], '%s: clicar fora fecha a lista' % n)
    # o evento que o codigo dispara nao abre a lista
    pg.evaluate("(c) => { const e = document.querySelector(c); e.value = 'marina'; e.dispatchEvent(new Event('input', { bubbles: true })); }", d['campo']); pg.wait_for_timeout(100)
    ok(not lista(pg, d['caixa'])['aberta'], '%s: o `input` disparado pelo código não abre a lista (só a digitação abre)' % n)


def campo_estranhos(pg, d):
    n = d['nome']
    prepara(pg, d, [G_NEGRITO, G_MINIMO, G_INATIVA])
    n_erros = len(erros)
    digita(pg, d['campo'], '<b>x')
    L = lista(pg, d['caixa'])
    ok([i['nome'] for i in L['itens']] == ['<b>x</b> "y"'] and L['tags'] == 0, '%s: o nome <b>x</b> "y" aparece como texto, sem virar negrito: %s' % (n, [i['nome'] for i in L['itens']]))
    pg.click(d['caixa'] + ' .sugestao-item >> nth=0'); pg.wait_for_timeout(150)
    ok(atual(pg, d) == G_NEGRITO['id'] and pg.input_value(d['campo']) == '<b>x</b> "y"', '%s: e pode ser escolhido pelo id (id com 13 dígitos)' % n)
    digita(pg, d['campo'], 'zé sem')
    L = lista(pg, d['caixa'])
    ok([i['nome'] for i in L['itens']] == ['Zé Sem Dados'] and 'DS-00092' in L['itens'][0]['meta'] and 'sem CPF' in L['itens'][0]['meta'], '%s: o cliente só com id, nome, tipo e código aparece: %s' % (n, L['itens'][0]['meta'] if L['itens'] else None))
    pg.keyboard.press('Enter'); pg.wait_for_timeout(150)
    ok(atual(pg, d) == G_MINIMO['id'], '%s: e se escolhe' % n)
    for t in ('123', 'ds-', '@', 'xyz', 'ze'):
        digita(pg, d['campo'], t)
    pg.evaluate("(c) => { const e = document.querySelector(c); e.blur(); }", d['campo']); pg.wait_for_timeout(100)
    ok(len(erros) == n_erros, '%s: nenhum erro de JS com o cliente quase sem campos: %s' % (n, erros[n_erros:][:2]))


def s2_campos(so=None):
    pg = nova()
    for d in TELAS:
        if so and d['nome'] not in so: continue
        campo_basico(pg, d)
        campo_teclado(pg, d)
        campo_estranhos(pg, d)
    pg.context.close()


# ---------------------------------------------------------------- homonimos: sem escolha nao salvam; com escolha gravam o id certo
HOMO = 'Auto Peças Imperatriz Ltda'


def poe(pg, sel, v):
    pg.evaluate("([s, v]) => { const e = document.querySelector(s); e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); }", [sel, v])


def escolhe_segundo(pg, d):
    digita(pg, d['campo'], HOMO)
    pg.keyboard.press('ArrowDown'); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)


def hom_vale(pg, d):
    n = d['nome']
    prepara(pg, d, [G_HOMO])
    digita(pg, d['campo'], HOMO)
    pg.evaluate("document.querySelector('#incLoja .dropdown-select-item[data-value=\"1\"]').click()"); poe(pg, '#incValor', '10,00'); poe(pg, '#incMotivo', 'Teste do homônimo')
    antes = pg.evaluate("valeLer().length")
    pg.evaluate("document.getElementById('btnIncluir').click()"); pg.wait_for_timeout(300)
    ok(pg.evaluate("document.getElementById('erroIncCliente').classList.contains('show')") and not modal_aberto(pg) and pg.evaluate("valeLer().length") == antes,
       '%s: dois clientes com o mesmo nome e nenhum escolhido: o erro aparece e nada é emitido' % n)
    escolhe_segundo(pg, d)
    ok(atual(pg, d) == G_HOMO['id'] and not pg.evaluate("document.getElementById('erroIncCliente').classList.contains('show')"), '%s: escolher na lista tira o erro' % n)
    pg.evaluate("document.getElementById('btnIncluir').click()"); pg.wait_for_timeout(300)
    ok(modal_aberto(pg), '%s: com a escolha, vai para a confirmação' % n)
    confirma(pg); fecha_aviso(pg)
    v = pg.evaluate("JSON.parse(localStorage.getItem('deskValesCompra')).vales.slice(-1)[0]")
    ok(v['clienteId'] == G_HOMO['id'] and v['cliente'] == HOMO and v['doc'] == '' and v['loja'] == 1 and v['valor'] == 10, '%s: o vale sai no id do gravado (%s), com documento vazio: %s' % (n, G_HOMO['id'], (v['clienteId'], v['doc'])))


def hom_receber(pg, d):
    n = d['nome']
    prepara(pg, d, [G_HOMO])
    pg.evaluate("PARAM.aoSalvar = 'ficar'")
    digita(pg, d['campo'], HOMO)
    pg.evaluate("rotuloDropdown('ddCategoria', 'Venda de mercadorias', 1)")
    pg.fill('#inputVencimento', '15/12/2026'); pg.fill('#inputEmissao', '01/12/2026'); pg.fill('#inputValor', '100,00'); pg.fill('#inputHistorico', 'Teste do homônimo')
    antes = pg.evaluate("TITULOS.length")
    pg.click('#btnSalvarConta'); pg.wait_for_timeout(450)
    ok(pg.evaluate("document.getElementById('erroCliente').classList.contains('show')") and pg.evaluate("TITULOS.length") == antes, '%s: dois clientes com o mesmo nome e nenhum escolhido: não salva e marca o campo' % n)
    escolhe_segundo(pg, d)
    ok(pg.evaluate("[fornEscolhido, cliDe(fornEscolhido).cad]") == [G_HOMO['id'] + 9000, G_HOMO['id']], '%s: escolher o gravado dá o cliente 9000 + o id dele, com `cad` = o id dele: %s' % (n, pg.evaluate("[fornEscolhido, cliDe(fornEscolhido).cad]")))
    pg.click('#btnSalvarConta'); pg.wait_for_timeout(450)
    if modal_aberto(pg): confirma(pg)
    t = pg.evaluate("(() => { const t = TITULOS[TITULOS.length - 1]; return { n: TITULOS.length, cad: cliDe(t.cliId).cad, nome: cliDe(t.cliId).nome }; })()")
    ok(t['n'] == antes + 1 and t['cad'] == G_HOMO['id'], '%s: com a escolha grava, no cliente de id %s (e não no exemplo 11): %s' % (n, G_HOMO['id'], t))


def hom_crm(pg, d):
    n = d['nome']
    prepara(pg, d, [G_HOMO])
    digita(pg, d['campo'], HOMO)
    pg.fill('#novoTitulo', 'Assunto do homônimo')
    pg.click('#btnSalvarAssunto'); pg.wait_for_timeout(350)
    ok(pg.evaluate("document.getElementById('novoErroCliente').classList.contains('show')") and not modal_aberto(pg) and 'crm-detalhe' not in pg.url, '%s: dois clientes com o mesmo nome e nenhum escolhido: não salva e mostra o erro "Escolha o cliente do assunto."' % n)
    ok(pg.inner_text('#novoErroCliente') == 'Escolha o cliente do assunto.', '%s: com o texto de sempre' % n)
    escolhe_segundo(pg, d)
    ok(not pg.evaluate("document.getElementById('novoErroCliente').classList.contains('show')"), '%s: escolher tira o erro' % n)
    pg.click('#btnSalvarAssunto'); pg.wait_for_timeout(600); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
    a = pg.evaluate("JSON.parse(localStorage.getItem('deskCrm')).assuntos.slice(-1)[0]")
    ok('crm-detalhe' in pg.url and a['clienteId'] == G_HOMO['id'] and a['titulo'] == 'Assunto do homônimo', '%s: com a escolha cria o assunto do id %s e abre a página dele: %s' % (n, G_HOMO['id'], (a['clienteId'], pg.url[-30:])))


def hom_crmd(pg, d):
    n = d['nome']
    prepara(pg, d, [G_HOMO])
    antes = pg.evaluate("assunto.clienteId")
    digita(pg, d['campo'], HOMO)
    pg.click('#btnSalvarAssunto'); pg.wait_for_timeout(350)
    ok(pg.evaluate("document.getElementById('edErroCliente').classList.contains('show')") and not modal_aberto(pg) and pg.evaluate("assunto.clienteId") == antes, '%s: dois clientes com o mesmo nome e nenhum escolhido: não salva e mostra o erro (o assunto continua do cliente %s)' % (n, antes))
    ok(pg.inner_text('#edErroCliente') == 'Escolha o cliente do assunto.', '%s: com o texto pedido' % n)
    escolhe_segundo(pg, d)
    pg.click('#btnSalvarAssunto'); pg.wait_for_timeout(500)
    if modal_aberto(pg): confirma(pg)
    ok(pg.evaluate("assunto.clienteId") == G_HOMO['id'] and pg.inner_text('#cabNome') == HOMO, '%s: com a escolha o assunto passa para o id %s e o cabeçalho mostra o nome' % (n, G_HOMO['id']))


def hom_comissoes(pg, d):
    n = d['nome']
    prepara(pg, d, [G_HOMO])
    pg.evaluate("document.querySelector('#incLoja .dropdown-select-item[data-value=\"1\"]').click()")
    digita(pg, d['campo'], HOMO)
    poe(pg, '#incPix', 'pix-digitado@exemplo.com')
    pg.evaluate("document.getElementById('btnIncluir').click()"); pg.wait_for_timeout(300)
    ok(pg.evaluate("document.getElementById('erroIncCliente').classList.contains('show')") and not modal_aberto(pg), '%s: dois clientes com o mesmo nome e nenhum escolhido: não inclui e mostra o erro' % n)
    escolhe_segundo(pg, d)
    ok(pg.input_value('#incPix') == '', '%s: ao escolher o Pix recebe o e-mail do cadastro (vazio para este cliente), como sempre' % n)
    poe(pg, '#incPix', 'pix-digitado@exemplo.com')
    pg.evaluate("document.querySelector('#incLoja .dropdown-select-item[data-value=\"1\"]').click()")
    pg.evaluate("document.getElementById('btnIncluir').click()"); pg.wait_for_timeout(300)
    ok(modal_aberto(pg), '%s: com a escolha vai para a confirmação' % n)
    confirma(pg); fecha_aviso(pg)
    a = pg.evaluate("JSON.parse(localStorage.getItem('deskAfiliados')).novos.slice(-1)[0]")
    ok(a['clienteId'] == G_HOMO['id'] and a['cliente'] == HOMO and a['doc'] == '' and a['loja'] == 1 and a['pix'] == 'pix-digitado@exemplo.com',
       '%s: grava o afiliado no id %s, com documento vazio e o Pix que se digitou: %s' % (n, G_HOMO['id'], (a['clienteId'], a['doc'], a['pix'])))


HOMONIMOS = {'Vale-compra': hom_vale, 'Contas a Receber': hom_receber, 'CRM': hom_crm, 'CRM detalhe': hom_crmd, 'Comissões': hom_comissoes}


def s2_homonimos(so=None):
    pg = nova()
    for d in TELAS:
        if d['nome'] in HOMONIMOS and (not so or d['nome'] in so):
            HOMONIMOS[d['nome']](pg, d)
    if so:
        pg.context.close()
        return
    # Caixa: o lancamento guarda so o nome (texto livre); cliente do cadastro e pessoa de PESSOAS com o mesmo nome aparecem os dois
    d = [x for x in TELAS if x['nome'] == 'Caixa'][0]
    prepara(pg, d, [reg(7, codigo='DS-00096', nome='Prime Distribuidora', tipo='juridica')])
    digita(pg, d['campo'], 'prime')
    L = lista(pg, d['caixa'])
    ok([i['nome'] for i in L['itens']] == ['Prime Distribuidora', 'Prime Distribuidora'] and L['itens'][0]['meta'].startswith('DS-00096') and L['itens'][1]['meta'] == 'fornecedor',
       'Caixa: o cliente do cadastro e o fornecedor com o mesmo nome aparecem os dois, cada um com a sua linha: %s' % [i['meta'] for i in L['itens']])
    pg.click(d['caixa'] + ' .sugestao-item >> nth=1'); pg.wait_for_timeout(150)
    ok(pg.input_value('#inputPessoa') == 'Prime Distribuidora' and pg.inner_text('#roPessoa') == 'Prime Distribuidora' and not lista(pg, d['caixa'])['aberta'], 'Caixa: escolher preenche o campo e o texto de leitura (#roPessoa)')
    digita(pg, d['campo'], 'ninguem assim')
    ok((lista(pg, d['caixa'])['vazia'] or '').startswith('Ninguém encontrado para “ninguem assim”'), 'Caixa: sem resultado diz "Ninguém encontrado para “…”."')
    ok(pg.get_attribute('#inputPessoa', 'placeholder') == 'Nome, CPF/CNPJ ou código do cliente, ou nome do fornecedor', 'Caixa: o placeholder diz o que se acha')
    pg.context.close()


# ---------------------------------------------------------------- vales e Pedido (as secoes 3 e 4)
from datetime import date, timedelta
HOJE = date.today()
dia = lambda n: HOJE + timedelta(days=n)
iso = lambda d_: d_.isoformat()


def vale(n, cid, nome, doc, loja, valor, usos=None):
    return dict(n=n, clienteId=cid, cliente=nome, doc=doc, loja=loja, origem='cortesia', motivo='Motivo de teste', valor=valor, emitido=iso(dia(-5)), venc=iso(dia(170)),
                usos=usos or [], reativacoes=[], cancelado=None)


def uso(valor, tipo='pedido', id_=1, rotulo=None):
    return dict(data=iso(dia(-2)), valor=valor, doc=dict(tipo=tipo, id=id_, rotulo=rotulo or ('Pedido nº %d' % id_)))


def semeia(pg, regs=None, vales=None, pdv=None):
    """Poe no armazenamento (sem recarregar) os clientes gravados, os vales e as vendas do PDV."""
    pg.evaluate("""([r, v, p]) => {
      localStorage.setItem('deskParametros', JSON.stringify({ pdvDescontoAVista: false }));
      if (r) localStorage.setItem('deskClientesGravados', JSON.stringify({ clientes: r, contador: { DS: 95 } }));
      if (v !== null) { localStorage.setItem('deskValesCompra', JSON.stringify({ vales: v })); localStorage.setItem('deskValesCompraExemplo', '1'); }
      if (p) localStorage.setItem('deskPdv', JSON.stringify(p)); }""", [regs, vales, pdv])


def vales_gravados(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('deskValesCompra') || '{\"vales\":[]}').vales")


def ped_abre(pg, q='?novo=1', regs=None, vales=None, pdv=None, loja=1):
    abre(pg, PED, q)
    limpa(pg)
    semeia(pg, regs, vales if vales is not None else [], pdv)
    pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(600)
    pg.evaluate("PARAM.bloquearPedidoAtrasoDias = 0; PARAM.aoSalvar = 'ficar'; semSaldo = () => []")
    if q.startswith('?novo'):
        pg.evaluate("document.querySelector('#inputLoja .dropdown-select-item[data-value=\"%d\"]').click()" % loja); pg.wait_for_timeout(250)
        pg.evaluate("ITENS[0] = { nome: 'Fone de Ouvido Bluetooth X200', sku: 'FON-BT-200', qtd: 1, un: 'UN', precoLista: 249.9, desconto: 0, obs: '' }; renderItens(); recalcularTotais()")


def quadro(pg):
    return pg.inner_text('#quadroValePedido') if pg.evaluate("document.getElementById('linhaVale').style.display !== 'none'") else ''


def dono(pg):
    return pg.evaluate("valeContexto().cid")


def salva_ped(pg, senha='1234'):
    """Clica em Salvar e confirma; devolve o texto do aviso final (ou do bloqueio)."""
    pg.click('#btnSalvar'); pg.wait_for_timeout(450)
    if modal_aberto(pg) and 'Confirma?' in pg.inner_text('#confirmModalTexto'):
        confirma(pg, senha)
    return pg.inner_text('#confirmModalTexto') if modal_aberto(pg) else ''


def escolhe_item(pg, campo, caixa, txt, n):
    digita(pg, campo, txt)
    pg.click(caixa + ' .sugestao-item >> nth=%d' % n); pg.wait_for_timeout(200)


# =============================================================== [3] vale de cliente gravado SEM CPF
def s3_vale_sem_cpf():
    pg = nova()
    d = TELAS[0]
    prepara(pg, d, [G_ROBERTA])
    digita(pg, d['campo'], 'roberta sem'); pg.keyboard.press('Enter'); pg.wait_for_timeout(150)
    ok(atual(pg, d) == G_ROBERTA['id'], 'a Roberta (gravada, sem CPF) é escolhida no Incluir vale')
    pg.evaluate("document.querySelector('#incLoja .dropdown-select-item[data-value=\"1\"]').click()"); poe(pg, '#incValor', '50,00'); poe(pg, '#incMotivo', 'Cortesia sem CPF')
    pg.evaluate("document.getElementById('btnIncluir').click()"); pg.wait_for_timeout(300)
    confirma(pg); fecha_aviso(pg)
    v = [x for x in vales_gravados(pg) if x['clienteId'] == G_ROBERTA['id']][0]
    ok(v['doc'] == '' and v['cliente'] == 'Roberta Sem Cpf' and v['valor'] == 50 and v['loja'] == 1, 'o vale nasce com o id dela e documento vazio: %s' % ((v['clienteId'], v['doc']),))
    linha = pg.evaluate("Array.from(document.querySelectorAll('#corpoTabela tr')).filter(tr => tr.textContent.indexOf('Roberta Sem Cpf') >= 0).map(tr => tr.textContent)")
    ok(len(linha) == 1 and 'sem CPF/CNPJ' in linha[0] and 'undefined' not in linha[0], 'a lista mostra a linha dela com "sem CPF/CNPJ" (e não "undefined" nem vazio): %s' % linha)
    pg.evaluate("Array.from(document.querySelectorAll('#corpoTabela tr')).filter(tr => tr.textContent.indexOf('Roberta Sem Cpf') >= 0)[0].click()"); pg.wait_for_timeout(300)
    ok('sem CPF/CNPJ' in pg.inner_text('#drawerCorpo') and 'Roberta Sem Cpf' in pg.inner_text('#drawerCorpo'), 'o painel do vale também diz "sem CPF/CNPJ"')
    n0 = len(erros)
    for busca in ('123', '456.789', 'roberta', 'vc-'):
        pg.fill('#campoBusca', busca); pg.wait_for_timeout(120)
    ok(len(erros) == n0, 'buscar na lista com texto, CPF pela metade e número do vale não quebra com o vale sem documento: %s' % erros[n0:][:1])
    pg.fill('#campoBusca', '')
    abre(pg, VALE_D, '?id=%d' % v['n'])
    corpo = pg.inner_text('body')
    ok('Roberta Sem Cpf' in corpo and 'sem CPF/CNPJ' in corpo and 'undefined' not in corpo, 'a página do vale diz "sem CPF/CNPJ" ao lado do nome dela')
    # o saldo no Pedido, desse cliente
    abre(pg, PED, '?novo=1')
    pg.evaluate("PARAM.bloquearPedidoAtrasoDias = 0; PARAM.aoSalvar = 'ficar'; semSaldo = () => []")
    pg.evaluate("document.querySelector('#inputLoja .dropdown-select-item[data-value=\"1\"]').click()"); pg.wait_for_timeout(250)
    pg.evaluate("ITENS[0] = { nome: 'Fone de Ouvido Bluetooth X200', sku: 'FON-BT-200', qtd: 1, un: 'UN', precoLista: 249.9, desconto: 0, obs: '' }; renderItens(); recalcularTotais()")
    escolhe_item(pg, '#inputCliente', '#sugestoesCliente', 'roberta sem', 0)
    q = quadro(pg)
    ok('Vale-compra disponível' in q and 'R$ 50,00' in q and dono(pg) == G_ROBERTA['id'], 'o Pedido mostra o saldo do vale dela (R$ 50,00): %s' % q.replace('\n', ' | ')[:120])
    pg.fill('#inputValeUsar', '20'); pg.wait_for_timeout(150)
    aviso = salva_ped(pg)
    gr = [x for x in vales_gravados(pg) if x['clienteId'] == G_ROBERTA['id']][0]
    ok(len(gr['usos']) == 1 and gr['usos'][0]['valor'] == 20 and gr['usos'][0]['doc']['tipo'] == 'pedido', 'fazer a venda tira R$ 20,00 do vale DELA (um uso, no pedido): %s' % [(u['valor'], u['doc']['rotulo']) for u in gr['usos']])
    ok('20,00' in aviso and ('VC-%d' % gr['n']) in aviso, 'e o aviso diz de qual vale saiu: %s' % aviso[-130:])
    fecha_aviso(pg)
    # e no PDV
    pg.goto(U(PDV)); pg.wait_for_load_state('load')
    pg.evaluate("localStorage.removeItem('deskPdv')"); pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(600)
    pg.evaluate("document.getElementById('btnAbrirCaixa').click()"); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#abrirLoja .dropdown-select-btn').click()"); pg.wait_for_timeout(120)
    pg.evaluate("document.querySelector('#abrirLoja .dropdown-select-item[data-value=\"1\"]').click()"); pg.wait_for_timeout(120)
    pg.fill('#abrirTroco', '100'); pg.evaluate("document.getElementById('btnConfirmarAbertura').click()"); pg.wait_for_timeout(400)
    pg.fill('#qtdProduto', '1'); pg.fill('#buscaProduto', 'FON-BT-200'); pg.locator('#buscaProduto').press('Enter'); pg.wait_for_timeout(250)
    pg.evaluate("document.getElementById('btnCliente').click()"); pg.wait_for_timeout(300)
    pg.fill('#buscaCliente', 'roberta'); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('#listaClientes .pdv-cli').click()"); pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('btnContinuar').click()"); pg.wait_for_timeout(400)
    q = pg.inner_text('#quadroValeCliente') if pg.locator('#quadroValeCliente').count() else ''
    ok('Vale-compra disponível' in q and 'R$ 30,00' in q, 'o PDV mostra o saldo dela depois do uso no Pedido (R$ 30,00): %s' % q.replace('\n', ' | ')[:120])
    pg.context.close()


# =============================================================== [4] o vale do Pedido e do cliente ESCOLHIDO (2g)
HOMO_A, HOMO_B = 11, G_HOMO['id']          # o do exemplo (R$ 50,00) e o gravado (R$ 30,00), os dois "Auto Peças Imperatriz Ltda"
VALES_HOMO = [vale(1, HOMO_A, HOMO, '29.887.501/0001-22', 1, 50), vale(2, HOMO_B, HOMO, '', 1, 30)]


def s4_vale_do_escolhido():
    pg = nova()
    # --- a escolha na lista decide: o gravado tem R$ 30,00 e o do exemplo, R$ 50,00
    ped_abre(pg, regs=[G_HOMO], vales=VALES_HOMO)
    escolhe_item(pg, '#inputCliente', '#sugestoesCliente', 'auto peças imperatriz', 1)
    q = quadro(pg)
    ok(dono(pg) == HOMO_B and 'R$ 30,00' in q and 'R$ 50,00' not in q, 'escolher o gravado mostra o vale DELE (R$ 30,00), e não os R$ 50,00 do outro: %s' % q.replace('\n', ' | ')[:110])
    pg.fill('#inputValeUsar', '25'); pg.wait_for_timeout(100)
    # --- nome digitado inteiro antes de escolher: o texto nao muda e o dono muda
    pg.click('#inputCliente'); pg.keyboard.press('End'); pg.keyboard.type(' '); pg.keyboard.press('Backspace'); pg.wait_for_timeout(150)
    L = lista(pg, '#sugestoesCliente')
    ok(L['aberta'] and [i['id'] for i in L['itens']] == ['11', str(HOMO_B), None], 'o nome inteiro, digitado de novo, abre a lista com os dois homônimos e o "Cadastrar … como cliente novo"')
    pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(250)
    q = quadro(pg)
    ok(pg.input_value('#inputCliente') == HOMO and dono(pg) == HOMO_A and 'R$ 50,00' in q and 'R$ 30,00' not in q, 'trocar para o homônimo sem mudar o texto repinta o quadro: agora os R$ 50,00 do outro: %s' % q.replace('\n', ' | ')[:110])
    ok(pg.input_value('#inputValeUsar') == '', 'e o valor digitado (R$ 25) zera, porque o dono do saldo mudou: "%s"' % pg.input_value('#inputValeUsar'))
    # --- homonimos sem escolha: sem quadro de vale ate escolher
    digita(pg, '#inputCliente', HOMO)
    ok(dono(pg) is None and quadro(pg) == '', 'dois clientes com o nome e nenhum escolhido: sem quadro de vale (ninguém é o dono)')
    pg.keyboard.press('Escape')
    pg.click('#inputCliente'); pg.keyboard.press('End'); pg.keyboard.type(' '); pg.keyboard.press('Backspace'); pg.wait_for_timeout(150)
    pg.click('#sugestoesCliente .sugestao-item >> nth=1'); pg.wait_for_timeout(250)
    ok(dono(pg) == HOMO_B and 'R$ 30,00' in quadro(pg), 'e escolher o gravado traz o quadro dele (R$ 30,00)')
    # --- o Salvar tira do vale de quem esta no quadro
    pg.fill('#inputValeUsar', '10'); pg.wait_for_timeout(100)
    salva_ped(pg); fecha_aviso(pg)
    v = {x['n']: x for x in vales_gravados(pg)}
    ok(len(v[2]['usos']) == 1 and v[2]['usos'][0]['valor'] == 10 and v[1]['usos'] == [], 'o Salvar tirou R$ 10,00 do vale do GRAVADO (VC-2); o vale do exemplo (VC-1) ficou intacto: %s' % [(k, [u['valor'] for u in x['usos']]) for k, x in v.items()])
    # --- o outro sentido: escolhe o do exemplo e o dinheiro sai do vale dele
    ped_abre(pg, regs=[G_HOMO], vales=VALES_HOMO)
    escolhe_item(pg, '#inputCliente', '#sugestoesCliente', 'auto peças imperatriz', 0)
    ok(dono(pg) == HOMO_A and 'R$ 50,00' in quadro(pg) and 'R$ 30,00' not in quadro(pg), 'escolher o do exemplo mostra os R$ 50,00 dele')
    pg.fill('#inputValeUsar', '15'); pg.wait_for_timeout(100)
    salva_ped(pg); fecha_aviso(pg)
    v = {x['n']: x for x in vales_gravados(pg)}
    ok(len(v[1]['usos']) == 1 and v[1]['usos'][0]['valor'] == 15 and v[2]['usos'] == [], 'o Salvar tirou R$ 15,00 do vale do EXEMPLO (VC-1); o do gravado (VC-2) ficou intacto: %s' % [(k, [u['valor'] for u in x['usos']]) for k, x in v.items()])
    # --- um nome so (sem homonimo): o vale do unico cliente com aquele nome, como sempre
    ped_abre(pg, regs=None, vales=[vale(1, 1, 'Marina Duarte', '123.456.789-00', 1, 40)])
    digita(pg, '#inputCliente', 'Marina Duarte'); pg.keyboard.press('Tab'); pg.wait_for_timeout(250)
    ok(dono(pg) == 1 and 'R$ 40,00' in quadro(pg), 'cliente de nome único: digitar o nome inteiro e sair do campo vale como escolhido, com o vale dele (R$ 40,00)')
    # --- cliente novo com o nome de quem tem vale: sem vale
    ped_abre(pg, regs=[G_HOMO], vales=VALES_HOMO)
    digita(pg, '#inputCliente', HOMO)
    pg.click('#sugestoesCliente .sugestao-item[data-novo]'); pg.wait_for_timeout(250)
    ok(dono(pg) is None and quadro(pg) == '', 'escolher "Cadastrar … como cliente novo" com o nome de quem tem vale: o cliente novo não tem vale, sem quadro')
    # --- o pedido que ja usa vale, salvo depois de surgir um homonimo do nome
    MD2 = reg(8, codigo='DS-00097', nome='Marina Duarte', documento='', nascimento='05/05/1995')      # outro "Marina Duarte", gravado depois
    vs = [vale(1, 1, 'Marina Duarte', '123.456.789-00', 1, 120, usos=[uso(30, id_=1)]), vale(2, MD2['id'], 'Marina Duarte', '', 1, 80)]
    ped_abre(pg, q='?id=1&editar=1', regs=[MD2], vales=vs)
    q = quadro(pg)
    ok(pg.input_value('#inputCliente') == 'Marina Duarte' and dono(pg) == 1 and 'Pago com vale-compra' in q and 'R$ 30,00' in q and 'VC-1' in q,
       'pedido aberto que já usa vale (VC-1, R$ 30,00), com um homônimo surgido depois: o vale continua o de quem já o usava: %s' % q.replace('\n', ' | ')[:120])
    ok('R$ 80,00' not in q, 'e não mostra o saldo do homônimo (R$ 80,00)')
    # com o nome repetido, o Pedido nao salva sem escolha na lista (regra de sempre): e o quadro nao perde o vale de quem ja usava
    pg.fill('#inputValeUsar', '45'); pg.wait_for_timeout(100)
    salva_ped(pg)
    ok(pg.evaluate("document.getElementById('erroCliente').classList.contains('show')") and 'mais de um cliente' in pg.inner_text('#erroCliente') and [(u['valor'], bool(u.get('estornado'))) for u in vales_gravados(pg)[0]['usos']] == [(30, False)],
       'sem escolher na lista o pedido não salva ("Há mais de um cliente com este nome"), e o vale não é tocado')
    pg.click('#inputCliente'); pg.keyboard.press('End'); pg.keyboard.type(' '); pg.keyboard.press('Backspace'); pg.wait_for_timeout(150)
    pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(250)
    ok(dono(pg) == 1 and 'Pago com vale-compra' in quadro(pg) and 'R$ 30,00' in quadro(pg), 'escolher na lista o cliente de sempre (id 1) mantém o dono: o quadro segue com o vale que o pedido já usa')
    pg.fill('#inputValeUsar', '45'); pg.wait_for_timeout(100)
    salva_ped(pg); fecha_aviso(pg)
    v = {x['n']: x for x in vales_gravados(pg)}
    usos1 = [(u['valor'], bool(u.get('estornado'))) for u in v[1]['usos']]
    ok(usos1 == [(30, True), (45, False)] and v[2]['usos'] == [], 'salvar com outro valor estorna o uso antigo e usa R$ 45,00 no vale de quem já usava (VC-1); o do homônimo (VC-2) não é tocado: %s' % usos1)
    ped_abre(pg, q='?id=1&editar=1', regs=[MD2], vales=vs)
    pg.click('#inputCliente'); pg.keyboard.press('End'); pg.keyboard.type(' '); pg.keyboard.press('Backspace'); pg.wait_for_timeout(150)
    pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(250)
    salva_ped(pg); fecha_aviso(pg)
    v = {x['n']: x for x in vales_gravados(pg)}
    ok([(u['valor'], bool(u.get('estornado'))) for u in v[1]['usos']] == [(30, False)] and v[2]['usos'] == [], 'salvar sem mexer no valor mantém o uso (R$ 30,00 em VC-1) e não troca de dono: %s' % [(u['valor'], bool(u.get('estornado'))) for u in v[1]['usos']])
    # --- trocar o cliente (ou a loja) de um pedido que ja usa vale: o vale nao acompanha, volta para o dono ao salvar
    RAF = vale(2, 2, 'Rafael Nogueira', '234.567.890-11', 1, 80)
    com_uso = lambda: vale(1, 1, 'Marina Duarte', '123.456.789-00', 1, 120, usos=[uso(30, id_=1)])
    usos_de = lambda n: [(u['valor'], bool(u.get('estornado'))) for u in {x['n']: x for x in vales_gravados(pg)}[n]['usos']]

    def redigita():
        pg.click('#inputCliente'); pg.keyboard.press('End'); pg.keyboard.type(' '); pg.keyboard.press('Backspace'); pg.wait_for_timeout(150)

    def confere_troca(rotulo, novo_dono, disponivel):
        q = quadro(pg)
        ok(dono(pg) == novo_dono and 'Pago com vale-compra' not in q and 'contando os' not in q and '30,00 voltam para o vale VC-1' in q and
           (('disponível ' + disponivel) in q if disponivel else 'disponível' not in q),
           '%s: o quadro não soma os R$ 30,00 do outro vale e avisa que eles voltam: %s' % (rotulo, q.replace('\n', ' | ')[:170]))

    def salva_troca(rotulo):
        salva_ped(pg); fecha_aviso(pg)
        ok(usos_de(1) == [(30, True)] and quadro(pg).find('voltam para o vale') < 0, '%s: salvar devolve os R$ 30,00 ao vale de onde saíram (VC-1): %s' % (rotulo, usos_de(1)))

    ped_abre(pg, q='?id=1&editar=1', regs=[MD2], vales=[com_uso(), vale(2, MD2['id'], 'Marina Duarte', '', 1, 80)])
    redigita(); pg.click('#sugestoesCliente .sugestao-item >> nth=1'); pg.wait_for_timeout(250)
    confere_troca('trocar para o homônimo com vale', MD2['id'], 'R$ 80,00')
    pg.fill('#inputValeUsar', '30'); pg.wait_for_timeout(100)
    salva_troca('homônimo, com o mesmo valor (R$ 30,00) digitado para ele')
    ok(usos_de(2) == [(30, False)], 'e os R$ 30,00 do pedido saem do vale do homônimo escolhido (VC-2): %s' % usos_de(2))

    ped_abre(pg, q='?id=1&editar=1', regs=[MD2], vales=[com_uso()])
    redigita(); pg.click('#sugestoesCliente .sugestao-item >> nth=1'); pg.wait_for_timeout(250)
    confere_troca('trocar para o homônimo sem vale nenhum', MD2['id'], None)
    salva_troca('homônimo sem vale')

    ped_abre(pg, q='?id=1&editar=1', regs=None, vales=[com_uso(), RAF])
    escolhe_item(pg, '#inputCliente', '#sugestoesCliente', 'rafael', 0)
    confere_troca('trocar para um cliente de outro nome, com vale', 2, 'R$ 80,00')
    salva_troca('cliente de outro nome, sem usar o vale dele')
    ok(usos_de(2) == [], 'e o vale do cliente escolhido fica intacto, porque ninguém pediu para usar: %s' % usos_de(2))

    ped_abre(pg, q='?id=1&editar=1', regs=None, vales=[com_uso(), vale(2, 1, 'Marina Duarte', '123.456.789-00', 2, 80)])
    pg.evaluate("(() => { document.getElementById('inputLoja').setAttribute('data-value', '2'); pintarQuadroVale(true); })()"); pg.wait_for_timeout(100)
    confere_troca('o mesmo cliente em outra loja (o vale só vale na loja que emitiu)', 1, 'R$ 80,00')

    ped_abre(pg, q='?id=1&editar=1', regs=None, vales=[com_uso()])
    redigita(); pg.click('#sugestoesCliente .sugestao-item[data-novo]'); pg.wait_for_timeout(250)
    confere_troca('cadastrar como cliente novo, com o nome de quem já pagava com vale', None, None)
    pg.fill('#inputNascimentoRapido', '02/02/1992'); pg.keyboard.press('Tab'); pg.wait_for_timeout(100)
    salva_troca('cliente novo com o mesmo nome')
    # --- a venda do balcao guarda o id do cliente: o homonimo certo
    pg.context.close(); pg = nova()
    pdv = {'ultimoTurno': {'vendas': [dict(numero=1, quando=HOJE.isoformat() + 'T10:00:00', clienteId=HOMO_B, clienteNome=HOMO, clienteDoc='', total=100, lojaId=1, situacao='entregue', itens=[])]}, 'turno': None}
    ped_abre(pg, q='?id=900001', regs=[G_HOMO], vales=[vale(1, HOMO_A, HOMO, '', 2, 50), vale(2, HOMO_B, HOMO, '', 2, 30)], pdv=pdv)
    txt = pg.evaluate("document.getElementById('quadroValePedido').textContent")   # a leitura esconde as dicas: textContent
    ok(dono(pg) == HOMO_B and 'R$ 30,00' in txt and 'R$ 50,00' not in txt,
       'a venda do balcão guarda o id do cliente: o Pedido que o PDV gerou mostra o vale (de outra loja) do cliente certo, e não o do homônimo: %s' % txt[:120])
    pg.context.close()


# =============================================================== [5] Contas a Receber
def s5_receber():
    pg = nova()
    d = [x for x in TELAS if x['nome'] == 'Contas a Receber'][0]
    prepara(pg, d, [G_HOMO, G_MARINA])
    # --- Consumidor Final: nao tem cadastro, aparece pelo nome
    digita(pg, '#inputCliente', 'consum')
    L = lista(pg, '#sugestoesCliente')
    ok([i['nome'] for i in L['itens']] == ['Consumidor Final'] and L['itens'][0]['meta'] == 'sem cadastro', 'Consumidor Final aparece na lista (sem cadastro): %s' % [(i['nome'], i['meta']) for i in L['itens']])
    pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(150)
    ok(pg.evaluate("fornEscolhido") == 7 and pg.inner_text('#roCliente') == 'Consumidor Final' and pg.evaluate("document.getElementById('linkVerCliente').style.display") == 'none',
       'escolher Consumidor Final: cliente 7 da tela, e o link "visualizar dados do cliente" não aparece (ele não tem cadastro)')
    pg.evaluate("PARAM.aoSalvar = 'ficar'")
    pg.evaluate("rotuloDropdown('ddCategoria', 'Venda de mercadorias', 1)")
    pg.fill('#inputVencimento', '15/12/2026'); pg.fill('#inputEmissao', '01/12/2026'); pg.fill('#inputValor', '10,00'); pg.fill('#inputHistorico', 'Balcão')
    antes = pg.evaluate("TITULOS.length")
    pg.click('#btnSalvarConta'); pg.wait_for_timeout(450)
    if modal_aberto(pg): confirma(pg)
    ok(pg.evaluate("TITULOS.length") == antes + 1 and pg.evaluate("TITULOS[TITULOS.length - 1].cliId") == 7, 'e a conta do Consumidor Final salva: cliente 7')
    # --- a busca pela fantasia
    pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(450)
    grava(pg, [G_HOMO, G_MARINA])
    digita(pg, '#inputCliente', 'dist. nordeste')
    L = lista(pg, '#sugestoesCliente')
    ok([i['nome'] for i in L['itens']] == ['Distribuidora Nordeste Ltda'] and L['itens'][0]['id'] == '3' and 'DS-00002' in L['itens'][0]['meta'], 'a fantasia "Dist. Nordeste" ainda acha o cliente, que volta como o registro do cadastro (id 3): %s' % [(i['nome'], i['id']) for i in L['itens']])
    pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
    ok(pg.evaluate("[fornEscolhido, cliDe(fornEscolhido).cad]") == [6, 3] and 'Dist. Nordeste' in pg.inner_text('#roCliente') and pg.evaluate("document.getElementById('linkVerCliente').style.display") == 'block',
       'escolhido, é o cliente 6 da tela (cad 3), com a fantasia no texto de leitura e o link visível: %s' % pg.inner_text('#roCliente'))
    pg.evaluate("document.getElementById('linkVerCliente').click()"); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
    ok(pg.url.split('/')[-1].startswith(CLI_D + '?id=3') and 'Distribuidora Nordeste' in pg.evaluate("document.querySelector('.main h1').textContent"), '"visualizar dados do cliente" abre o cadastro pelo número dele: %s' % pg.url.split('/')[-1])
    # --- o exemplo editado no cadastro aparece com o nome novo, e o link leva ao id dele
    abre(pg, RECD, ''); grava(pg, [G_HOMO, G_MARINA])
    digita(pg, '#inputCliente', 'marina')
    pg.click('#sugestoesCliente .sugestao-item >> nth=0'); pg.wait_for_timeout(150)
    ok(pg.evaluate("[fornEscolhido, cliDe(fornEscolhido).cad, cliDe(fornEscolhido).nome]") == [3, 1, 'Marina Duarte Souza'] and pg.inner_text('#roCliente') == 'Marina Duarte Souza', 'o exemplo editado em Clientes entra com o nome novo, mantendo o cliente 3 da tela (cad 1)')
    # --- abrir, clonar e editar uma conta: o cliente aparece e nada fica alterado so por abrir
    pg.goto(U(RECD)); pg.wait_for_load_state('load'); pg.wait_for_timeout(400)
    id_marina = pg.evaluate("TITULOS.filter(t => t.cliId === 3 && !t.vale)[0].id")
    for q, rotulo in (('?id=%d' % id_marina, 'abrir'), ('?id=%d' % id_marina, 'editar'), ('?clonar=%d' % id_marina, 'clonar')):
        abre(pg, RECD, q); grava(pg, [G_HOMO, G_MARINA]); pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
        if rotulo == 'editar': pg.evaluate("document.getElementById('btnEditar').click()"); pg.wait_for_timeout(250)
        e = pg.evaluate("[fornEscolhido, document.getElementById('inputCliente').value, document.getElementById('roCliente').textContent, camposAlterados(), campoCli.atual() ? campoCli.atual().id : null]")
        ok(e[0] == 3 and e[1] == 'Marina Duarte Souza' and e[2] == 'Marina Duarte Souza' and e[3] == 0 and e[4] == 1, '%s a conta de Marina: o cliente 3 da tela, com o nome de hoje do cadastro, e nenhum campo alterado só por abrir: %s' % (rotulo.capitalize(), e))
    abre(pg, RECD, '?id=%d' % id_marina); grava(pg, [G_HOMO, G_MARINA]); pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
    pg.evaluate("document.getElementById('btnEditar').click()"); pg.wait_for_timeout(250)
    pg.evaluate("PARAM.aoSalvar = 'ficar'")
    poe(pg, '#inputHistorico', 'Histórico alterado')
    ok(pg.evaluate("camposAlterados()") == 1, 'mexer em um campo acusa uma alteração (o campo do cliente não conta sozinho)')
    pg.click('#btnSalvarConta'); pg.wait_for_timeout(500)
    if modal_aberto(pg): confirma(pg)
    ok(pg.evaluate("TITULOS.filter(t => t.id === %d)[0].cliId" % id_marina) == 3 and pg.evaluate("TITULOS.filter(t => t.id === %d)[0].hist" % id_marina) == 'Histórico alterado',
       'editar e salvar mantém o cliente da conta (3) e grava o que mudou')
    # --- o titulo do vale de um homonimo vai para o cliente certo, na lista e no detalhe
    VS = [vale(1, 11, HOMO, '29.887.501/0001-22', 1, 50, usos=[uso(20, id_=3)]), vale(2, G_HOMO['id'], HOMO, '', 1, 30, usos=[uso(10, id_=2)])]
    for arq in (RECL, RECD):
        abre(pg, arq); limpa(pg); semeia(pg, [G_HOMO], VS); pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
        t = pg.evaluate("TITULOS.filter(t => !!t.vale).map(t => [t.vale.n, CLIENTES.filter(c => c.id === t.cliId)[0].cad, CLIENTES.filter(c => c.id === t.cliId)[0].nome]).sort()")
        ok(t == [[1, 11, HOMO], [2, G_HOMO['id'], HOMO]], '%s: o título do uso de cada vale vai para o cliente DONO do vale (VC-1 do exemplo 11, VC-2 do gravado), mesmo com o mesmo nome: %s' % (arq.replace('pagina-financas-', ''), t))
    ids = pg.evaluate("TITULOS.filter(t => !!t.vale).map(t => [t.vale.n, t.id]).sort()")
    abre(pg, RECD, '?id=%d' % ids[1][1]); grava(pg, [G_HOMO]); pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
    ok(pg.input_value('#inputCliente') == HOMO and pg.evaluate("campoCli.atual().id") == G_HOMO['id'], 'a página do título do VC-2 abre no cliente gravado (id %s), não no exemplo' % G_HOMO['id'])
    pg.evaluate("document.getElementById('linkVerCliente').click()"); pg.wait_for_load_state('load'); pg.wait_for_timeout(450)
    ok(pg.url.split('/')[-1].startswith(CLI_D + '?id=%d' % G_HOMO['id']), 'e o link do cliente leva ao cadastro do gravado: %s' % pg.url.split('/')[-1])
    # o nome com HTML de um cliente gravado que tem vale aparece como texto na lista de titulos (esc)
    abre(pg, RECL); limpa(pg); semeia(pg, [G_NEGRITO], [vale(3, G_NEGRITO['id'], G_NEGRITO['nome'], '', 1, 30, usos=[uso(10, id_=4)])]); pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
    ok(pg.evaluate("Array.from(document.querySelectorAll('.cx-hist')).some(e => e.textContent === '<b>x</b> \"y\"')") and pg.evaluate("document.querySelectorAll('.cx-hist b').length") == 0,
       'contas-receber.html: o nome com HTML do cliente do vale aparece como texto na linha do título (escapado)')
    pg.context.close()


# =============================================================== [6] CRM
def s6_crm():
    pg = nova()
    abre(pg, CRM); limpa(pg); semeia(pg, [G_ROBERTA, G_HELENA, G_NEGRITO, G_INATIVA, G_MARINA], None)
    pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
    # --- criar assunto de um cliente gravado
    def novo_assunto(texto_busca, titulo, n_item=0):
        if 'crm-detalhe' in pg.url: abre(pg, CRM)
        pg.evaluate("abrirAssunto(null)"); pg.wait_for_timeout(350)
        digita(pg, '#novoClienteBusca', texto_busca)
        pg.click('#sugestoesNovoCliente .sugestao-item >> nth=%d' % n_item); pg.wait_for_timeout(150)
        pg.fill('#novoTitulo', titulo)
        pg.click('#btnSalvarAssunto'); pg.wait_for_timeout(600); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
    novo_assunto('roberta sem', 'Assunto da Roberta')
    ok('crm-detalhe' in pg.url and pg.inner_text('#cabNome') == 'Roberta Sem Cpf' and 'roberta.semcpf@exemplo.com' in pg.inner_text('#cabSub') and 'undefined' not in pg.inner_text('#cabSub'),
       'o assunto de cliente gravado abre a página dele, com o nome e os contatos do cadastro: %s' % pg.inner_text('#cabSub'))
    abre(pg, CRM)
    linha = pg.evaluate("Array.from(document.querySelectorAll('#listaCrm tbody tr')).filter(tr => tr.textContent.indexOf('Roberta Sem Cpf') >= 0).map(tr => tr.textContent)")
    ok(len(linha) == 1 and 'Assunto da Roberta' in linha[0], 'na lista aparece uma linha com o cliente gravado e o assunto: %s' % [x[:60] for x in linha])
    pg.evaluate("document.querySelector('#visaoCrm .crm-visao-btn[data-visao=\"quadro\"]').click()"); pg.wait_for_timeout(250)
    ok('Roberta Sem Cpf' in pg.inner_text('#quadroCrm'), 'e no quadro por estágio')
    pg.evaluate("document.querySelector('#visaoCrm .crm-visao-btn[data-visao=\"lista\"]').click()"); pg.wait_for_timeout(200)
    # --- mudar o contato vale para o cliente gravado
    ID_R = G_ROBERTA['id']
    ok(pg.evaluate("contatoDe(clienteDe(%d))" % ID_R) == 'cliente', 'o contato dela é o que o cadastro grava ("cliente")')
    LINHA_R = "Array.from(document.querySelectorAll('#listaCrm tbody tr')).filter(tr => tr.textContent.indexOf('Roberta Sem Cpf') >= 0)[0]"
    pg.evaluate(LINHA_R + ".querySelector('[data-menu]').click()"); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('#menuLinha [data-contato=\"lead\"]').click()"); pg.wait_for_timeout(250)
    ok(pg.evaluate("contatoDe(clienteDe(%d))" % ID_R) == 'lead' and pg.evaluate("JSON.parse(localStorage.getItem('deskCrm')).contatos['%d']" % ID_R) == 'lead', 'mudar o status do contato vale para o cliente gravado e fica guardado (por id)')
    ok(pg.evaluate(LINHA_R + ".querySelector('.crm-ponto').classList.contains('lead')"), 'e a bolinha da linha muda')
    # --- buscar: nome, assunto, CPF (e campos vazios nao quebram)
    novo_assunto('helena af', 'Assunto da Helena'); abre(pg, CRM)
    n0 = len(erros)
    def achados(q):
        pg.fill('#buscaCrm', q); pg.wait_for_timeout(150)
        return pg.evaluate("Array.from(document.querySelectorAll('#listaCrm tbody tr .crm-cli')).map(e => e.textContent)")
    ok('Roberta Sem Cpf' in achados('roberta') and 'Helena Afiliada' in achados('99988877766') and 'Helena Afiliada' in achados('999.888'), 'buscar por nome e por CPF (com ou sem pontuação) acha o cliente gravado')
    achados('123'); achados('semcpf@'); achados('999')
    ok(len(erros) == n0, 'buscar com CPF e e-mail em cliente sem CPF não quebra nada: %s' % erros[n0:][:1])
    pg.fill('#buscaCrm', '')
    # --- o nome editado no cadastro aparece no CRM
    abre(pg, CRM)
    nomes_crm = pg.evaluate("Array.from(document.querySelectorAll('#listaCrm tbody tr .crm-cli')).map(e => e.textContent)")
    ok('Marina Duarte Souza' in nomes_crm and 'Marina Duarte' not in nomes_crm, 'o nome editado em Clientes (Marina Duarte Souza) aparece nas linhas do CRM, no lugar do antigo')
    # --- nome com HTML: aparece como texto na lista, no quadro, no menu e na pagina
    novo_assunto('<b>x', 'Assunto do negrito')
    ok('<b>x</b> "y"' in pg.inner_text('#cabNome') and pg.evaluate("document.querySelectorAll('#cabNome b, #cabSub b').length") == 0, 'o nome com HTML aparece como texto na página do assunto')
    abre(pg, CRM)
    ok(pg.evaluate("document.querySelectorAll('#listaCrm b').length") == 0 and any('<b>x</b> "y"' in x for x in pg.evaluate("Array.from(document.querySelectorAll('#listaCrm tbody tr .crm-cli')).map(e => e.textContent)")), 'e na lista')
    pg.evaluate("document.querySelector('#visaoCrm .crm-visao-btn[data-visao=\"quadro\"]').click()"); pg.wait_for_timeout(200)
    ok(pg.evaluate("document.querySelectorAll('#quadroCrm b').length") == 0, 'e no quadro')
    pg.evaluate("document.querySelector('#visaoCrm .crm-visao-btn[data-visao=\"lista\"]').click()"); pg.wait_for_timeout(200)
    pg.evaluate("Array.from(document.querySelectorAll('#listaCrm tbody tr')).filter(tr => tr.textContent.indexOf('Assunto do negrito') >= 0)[0].querySelector('[data-menu]').click()"); pg.wait_for_timeout(200)
    ok(pg.evaluate("document.querySelectorAll('#menuLinha b').length") == 0 and '<b>x</b> "y"' in pg.inner_text('#menuLinha'), 'e no menu da linha')
    pg.keyboard.press('Escape')
    # --- inativo: nao aparece para assunto novo, mas continua no assunto dele
    pg.evaluate("(id) => { const a = JSON.parse(JSON.stringify(ASSUNTOS[0])); a.id = 999; a.clienteId = id; a.titulo = 'Assunto da inativa'; a.arquivado = false; ASSUNTOS.push(a); gravarCrm(); pintar(); }", G_INATIVA['id'])
    pg.evaluate("abrirAssunto(null)"); pg.wait_for_timeout(300)
    digita(pg, '#novoClienteBusca', 'inativa gravada')
    ok(lista(pg, '#sugestoesNovoCliente')['itens'] == [] and lista(pg, '#sugestoesNovoCliente')['vazia'] is not None, 'o cliente inativo não aparece para assunto novo')
    pg.keyboard.press('Escape'); pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
    pg.evaluate("abrirAssunto(999)"); pg.wait_for_timeout(300)
    ok(pg.input_value('#novoClienteBusca') == 'Inativa Gravada' and pg.evaluate("campoNovoCliente.atual().id") == G_INATIVA['id'], 'mas o assunto dele abre com o cliente inativo no campo')
    digita(pg, '#novoClienteBusca', 'inativa gravada')
    ok([i['nome'] for i in lista(pg, '#sugestoesNovoCliente')['itens']] == ['Inativa Gravada'], 'e ele continua aparecendo na busca desse painel (é o cliente do assunto aberto)')
    pg.keyboard.press('Escape'); pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
    ok(pg.evaluate("contatoDe(clienteDe(%d))" % G_INATIVA['id']) == 'inativo', 'o contato do cliente inativo continua "inativo"')
    # --- cliente apagado do cadastro vira "Cliente removido"
    pg.evaluate("localStorage.setItem('deskClientesGravados', JSON.stringify({ clientes: [], contador: { DS: 95 } }))")
    abre(pg, CRM)
    nomes_crm = pg.evaluate("Array.from(document.querySelectorAll('#listaCrm tbody tr .crm-cli')).map(e => e.textContent)")
    ok(nomes_crm.count('Cliente removido') >= 3 and 'Roberta Sem Cpf' not in nomes_crm, 'cliente que sumiu do cadastro vira "Cliente removido" na lista (%d linhas)' % nomes_crm.count('Cliente removido'))
    ids_a = pg.evaluate("ASSUNTOS.filter(a => a.titulo === 'Assunto da Roberta')[0].id")
    abre(pg, CRMD, '?id=%d' % ids_a)
    ok(pg.inner_text('#cabNome') == 'Cliente removido', 'e na página do assunto')
    pg.evaluate("abrirEditarAssunto()"); pg.wait_for_timeout(300)
    ok(pg.input_value('#edClienteBusca') == 'Cliente removido' and pg.evaluate("campoEdCliente.atual().id") == G_ROBERTA['id'], 'e o painel de editar o assunto guarda o id do cliente que sumiu, para não o perder sem querer')
    pg.context.close()


# =============================================================== [7] Comissoes
def s7_comissoes():
    pg = nova()
    d = [x for x in TELAS if x['nome'] == 'Comissões'][0]
    prepara(pg, d, [G_ROBERTA, G_HELENA])
    # --- desfazer a escolha: o Pix so some se ainda for o e-mail da escolha; as lojas sao remontadas
    digita(pg, d['campo'], 'roberta sem'); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
    lojas = lambda: pg.evaluate("Array.from(document.querySelectorAll('#menuIncLoja .dropdown-select-item')).map(i => i.getAttribute('data-value'))")
    ok(pg.input_value('#incPix') == 'roberta.semcpf@exemplo.com' and lojas() == ['1', '2', '3'], 'escolher a Roberta: o Pix recebe o e-mail do cadastro e as três lojas estão livres: %s' % lojas())
    pg.evaluate("document.querySelector('#incLoja .dropdown-select-item[data-value=\"2\"]').click()"); pg.wait_for_timeout(150)
    pg.keyboard.type('x'); pg.wait_for_timeout(150)
    ok(atual(pg, d) is None and pg.input_value('#incPix') == '' and pg.evaluate("document.getElementById('incLoja').getAttribute('data-value')") == '' and lojas() == ['1', '2', '3'],
       'digitar depois de escolher desfaz: o Pix que a escolha pôs sai, as lojas são remontadas (sem a escolhida)')
    digita(pg, d['campo'], 'roberta sem'); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
    poe(pg, '#incPix', 'meu-pix@exemplo.com')
    pg.keyboard.type('x'); pg.wait_for_timeout(150)
    ok(atual(pg, d) is None and pg.input_value('#incPix') == 'meu-pix@exemplo.com', 'se a pessoa mudou o Pix depois da escolha, desfazer não o apaga')
    # --- incluir a Roberta (sem CPF) com Pix e uma loja
    digita(pg, d['campo'], 'roberta sem'); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('#incLoja .dropdown-select-item[data-value=\"2\"]').click()"); pg.wait_for_timeout(150)
    pg.evaluate("document.getElementById('btnIncluir').click()"); pg.wait_for_timeout(300)
    confirma(pg); fecha_aviso(pg)
    a = pg.evaluate("JSON.parse(localStorage.getItem('deskAfiliados')).novos.slice(-1)[0]")
    ok(a['clienteId'] == G_ROBERTA['id'] and a['doc'] == '' and a['loja'] == 2 and a['pix'] == 'roberta.semcpf@exemplo.com', 'o afiliado sem CPF é gravado com o id dela, documento vazio, a loja e o Pix: %s' % ((a['clienteId'], a['doc'], a['loja'], a['pix']),))
    linha = pg.evaluate("Array.from(document.querySelectorAll('#corpoTabela tr')).filter(tr => tr.textContent.indexOf('Roberta Sem Cpf') >= 0).map(tr => tr.textContent)")
    ok(len(linha) == 1 and 'Desk Brands' in linha[0], 'a lista mostra a linha dela, na loja: %s' % [x[:70] for x in linha])
    # --- quem ja e afiliado da loja nao a oferece de novo; quem ja e de todas some do campo
    pg.evaluate("abrirIncluir()"); pg.wait_for_timeout(300)
    digita(pg, d['campo'], 'roberta sem'); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
    ok(lojas() == ['1', '3'], 'a Roberta já é afiliada da Desk Brands: só sobram as outras duas lojas: %s' % lojas())
    pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
    pg.evaluate("localStorage.setItem('deskAfiliados', JSON.stringify({ novos: [1, 2, 3].map(l => ({ id: 200 + l, cliente: 'Helena Afiliada', clienteId: %d, doc: '999.888.777-66', pix: 'x', loja: l, dias: 0, situacao: 'ativo' })) }))" % G_HELENA['id'])
    pg.evaluate("abrirIncluir()"); pg.wait_for_timeout(300)
    digita(pg, d['campo'], 'helena')
    ok(lista(pg, d['caixa'])['itens'] == [], 'o cliente que já é afiliado das três lojas não aparece no campo')
    pg.keyboard.press('Escape'); pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
    # --- o pedido de afiliacao e a linha do afiliado sem CPF: "sem CPF/CNPJ", e o nome com HTML como texto
    pg.evaluate("localStorage.setItem('deskAfiliados', JSON.stringify({ novos: [{ id: 301, cliente: 'Roberta <i>Sem</i> Cpf', clienteId: %d, doc: '', pix: 'p@x.com', loja: 1, dias: 3, situacao: 'aguardando' }, { id: 302, cliente: 'Zé', clienteId: %d, doc: '', pix: 'z@x.com', loja: 2, dias: 0, situacao: 'ativo' }] }))" % (G_ROBERTA['id'], G_MINIMO['id']))
    pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
    ok('sem CPF/CNPJ' in pg.inner_text('#corpoInscricoes') and pg.evaluate("document.querySelectorAll('#corpoInscricoes i').length") == 0 and 'Roberta <i>Sem</i> Cpf' in pg.inner_text('#corpoInscricoes'),
       'o pedido de afiliação sem CPF diz "sem CPF/CNPJ", e o nome com HTML aparece como texto (agora com esc)')
    pg.evaluate("SAQUES_C.push({ id: 9, chave: 'a302', valor: 10, dias: 1 }); renderSaques()"); pg.wait_for_timeout(150)
    linha_saque = pg.evaluate("Array.from(document.querySelectorAll('#corpoSaques tr')).filter(tr => tr.textContent.indexOf('Zé') >= 0).map(tr => tr.textContent)")
    ok(len(linha_saque) == 1 and 'sem CPF/CNPJ' in linha_saque[0], 'a linha do pedido de pagamento do afiliado sem CPF diz "sem CPF/CNPJ": %s' % [x[:60] for x in linha_saque])
    pg.context.close()
    # --- a pagina dele abre e o pagamento em vale funciona (o saldo vem dos pedidos com a indicacao do nome: Bruno Carvalho, Desk Brands)
    pg = nova()
    LAR = reg(9, codigo='DS-00099', nome='Bruno Carvalho', documento='', email='bruno.gravado@exemplo.com')
    abre(pg, COM); limpa(pg)
    pg.evaluate("([id]) => { localStorage.setItem('deskClientesGravados', JSON.stringify({ clientes: [], contador: { DS: 95 } })); localStorage.setItem('deskAfiliados', JSON.stringify({ novos: [{ id: 101, cliente: 'Bruno Carvalho', clienteId: id, doc: '', pix: 'bruno.gravado@exemplo.com', loja: 2, dias: 0, situacao: 'ativo' }] })); localStorage.setItem('deskValesCompraExemplo', '1'); localStorage.setItem('deskValesCompra', JSON.stringify({ vales: [] })); localStorage.setItem('deskComissoesPagas', JSON.stringify({ pagamentos: [] })); localStorage.setItem('deskComissoesExemplo', '1'); }", [LAR['id']])
    abre(pg, COMD, '?id=a101')
    ok('Bruno Carvalho' in pg.inner_text('#tituloConta') and 'undefined' not in pg.inner_text('body'), 'a página do afiliado sem CPF abre: %s' % pg.inner_text('#tituloConta'))
    saldo = pg.evaluate("saldoDeHoje()")
    pg.evaluate("abrirPagamento()"); pg.wait_for_timeout(350)
    itens = pg.evaluate("Array.from(document.querySelectorAll('#pgForma .dropdown-select-item')).map(i => i.textContent.trim())")
    ok(saldo > 10 and 'Vale-compra' in itens, 'ele tem saldo (R$ %.2f) e a opção Vale-compra no pagamento: %s' % (saldo, itens))
    pg.evaluate("document.querySelector('#pgForma .dropdown-select-item[data-value=\"Vale-compra\"]').click()"); pg.wait_for_timeout(250)
    pg.fill('#pgValor', '10,00'); pg.wait_for_timeout(150)
    pg.evaluate("document.getElementById('btnPgSalvar').click()"); pg.wait_for_timeout(350)
    if modal_aberto(pg): confirma(pg)
    v = pg.evaluate("JSON.parse(localStorage.getItem('deskValesCompra')).vales.slice(-1)[0]")
    ok(v['clienteId'] == LAR['id'] and v['origem'] == 'comissao' and v['doc'] == '' and v['valor'] == 10 and v['loja'] == 2, 'pagar a comissão em vale emite o vale no id do afiliado gravado (sem CPF): %s' % ((v['clienteId'], v['origem'], v['doc'], v['valor']),))
    pg.context.close()


# =============================================================== [8] Devolucao
def s8_devolucao():
    pg = nova()
    abre(pg, DEV, '?id=4'); limpa(pg); pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
    pg.evaluate("DEV.vendaId = 1; montarMenuForma(); pintarValores()")
    ok('cadastro de clientes' in pg.evaluate("motivoSemVale(DEV)") and pg.evaluate("clienteDoVale(vendaDe(DEV.vendaId))") is None, 'PV-4821 (Mariana Rocha, 328.114.907-55) não tem cadastro: a devolução não aceita vale')
    MAR = reg(9, codigo='DS-00098', nome='Mariana Rocha', documento='328.114.907-55', nascimento='01/01/1990')
    grava(pg, [MAR])   # cadastrada DEPOIS de a tela abrir: lido na hora
    ok(pg.evaluate("motivoSemVale(DEV)") == '' and pg.evaluate("clienteDoVale(vendaDe(DEV.vendaId)).id") == MAR['id'], 'depois de cadastrar uma cliente com esse CPF, a mesma tela, sem recarregar, aceita o vale (cliente id %s)' % MAR['id'])
    pg.evaluate("document.querySelector('#inputForma .dropdown-select-btn').click()"); pg.wait_for_timeout(150)
    pg.evaluate("document.querySelector('#menuForma .dropdown-select-item[data-value=\"valetroca\"]').click()"); pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('btnSalvar').click()"); pg.wait_for_timeout(300)
    if modal_aberto(pg): confirma(pg)
    pg.evaluate("finalizar()"); pg.wait_for_timeout(300)
    t = pg.inner_text('#confirmModalTexto') if modal_aberto(pg) else ''
    ok('para Mariana Rocha' in t and 'Desk Tech' in t, 'finalizar diz para quem é o vale e a loja: %s' % t[:130])
    confirma(pg)
    v = pg.evaluate("JSON.parse(localStorage.getItem('deskValesCompra')).vales.slice(-1)[0]")
    ok(v['clienteId'] == MAR['id'] and v['doc'] == '328.114.907-55' and v['origem'] == 'devolucao' and v['loja'] == 3, 'o vale sai no id dela, com o CPF dela: %s' % ((v['clienteId'], v['doc'], v['origem'], v['loja']),))
    # cliente gravado SEM documento nao vira dono de venda nenhuma
    abre(pg, DEV, '?id=4'); limpa(pg); pg.reload(); pg.wait_for_load_state('load'); pg.wait_for_timeout(500)   # a devolucao finalizada acima ficou gravada com a venda trocada
    grava(pg, [reg(10, codigo='DS-00100', nome='Sem Documento', documento='')])
    ok(pg.evaluate("clienteDoVale({ doc: '' })") is None and pg.evaluate("clienteDoVale({})") is None and pg.evaluate("clienteDoVale(null)") is None, 'venda sem documento não acha cliente, e o gravado sem documento não casa com ela')
    # um exemplo com o CPF corrigido no cadastro continua sendo o cliente da venda antiga (DV-0009: Bruno Carvalho, 890.123.456-77)
    BRUNO = reg(0, codigo='DS-00007', nome='Bruno Carvalho Corrigido', documento='111.222.333-96', nascimento='14/04/1983'); BRUNO['id'] = 12
    ok(pg.evaluate("clienteDoVale(vendaDe(DEV.vendaId)).id") == 12, 'antes de corrigir, a venda de Bruno acha o cliente 12 pelo CPF')
    grava(pg, [BRUNO])
    ok(pg.evaluate("[clienteDoVale(vendaDe(DEV.vendaId)).id, clienteDoVale(vendaDe(DEV.vendaId)).nome, motivoSemVale(DEV)]") == [12, 'Bruno Carvalho Corrigido', ''],
       'o CPF do Bruno foi corrigido no cadastro e a venda antiga continua dele (o mesmo id, com o registro de hoje): %s' % pg.evaluate("clienteDoVale(vendaDe(DEV.vendaId)).nome"))
    # o CPF novo, de outro cliente, vence sobre o exemplo
    OUTRO = reg(11, codigo='DS-00101', nome='Outro Dono do CPF', documento='890.123.456-77')
    grava(pg, [BRUNO, OUTRO])
    ok(pg.evaluate("clienteDoVale(vendaDe(DEV.vendaId)).id") == OUTRO['id'], 'se alguém do cadastro tem o CPF da venda, é ele (o CPF do documento vence)')
    pg.context.close()


# =============================================================== a execucao
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)

    if secao(1, 'Os blocos comuns iguais nas telas, a lista fixa que saiu e os `cad` de Contas a Receber'):
        s1_blocos()
    if secao(2, 'O campo em cada tela: gravado por nome/CPF/e-mail/codigo, exemplo editado, teclado, Esc, HTML no nome, cliente quase vazio'):
        s2_campos()
        s2_homonimos()
    if secao(3, 'Vale de cliente gravado sem CPF: emitido pela tela, na lista, na pagina e no saldo do Pedido e do PDV'):
        s3_vale_sem_cpf()
    if secao(4, 'O vale do Pedido e do cliente escolhido, pelo id (homonimos com vale, repintar, salvar, pedido que ja usa vale)'):
        s4_vale_do_escolhido()
    if secao(5, 'Contas a Receber: Consumidor Final, fantasia, link ?id=, abrir/clonar/editar, titulo do vale de um homonimo'):
        s5_receber()
    if secao(6, 'CRM: assunto de cliente gravado, contato, busca, nome editado, HTML, inativo e cliente removido'):
        s6_crm()
    if secao(7, 'Comissoes: afiliado gravado sem CPF, Pix, lojas livres, a pagina dele e o pagamento em vale'):
        s7_comissoes()
    if secao(8, 'Devolucao: PV-4821 antes e depois do cadastro, o vale no id certo e o CPF corrigido no cadastro'):
        s8_devolucao()
    if secao(9, 'Sem erro de JS'):
        ok(not erros, 'nenhum erro de JS nas telas visitadas (a seção só enxerga o que as outras visitaram): %s' % (erros[:3] or 'nenhum'))

    # ============================================================ [10] defeitos plantados
    if secao(10, 'Defeitos plantados: copias das telas com o defeito reprovam pela asserção certa'):
        tmp = tempfile.mkdtemp(prefix='desk-clientes-telas-')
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
                        except Exception as e:   # a copia com defeito pode travar a tela: a seção reprova do mesmo jeito
                            prova[0].append('a seção travou: ' + str(e).splitlines()[0][:80])
                    return list(prova[0])
                finally:
                    COPIA[0] = None; prova[0] = None

            def reprova(nome, dest, fn, esperado):
                r = roda(dest, [fn])
                certa = [m for m in r if esperado in m]
                ok(len(certa) > 0, '%s: reprova pela asserção certa ("%s") — %d falhas; ex.: %s' % (nome, esperado, len(r), (certa or r or ['nenhuma'])[0][:80]))

            # controle: a copia sem defeito passa
            dest = copia_nova()
            r = roda(dest, [s1_blocos, s2_campos, s2_homonimos, s3_vale_sem_cpf, s4_vale_do_escolhido, s5_receber, s6_crm, s7_comissoes, s8_devolucao])
            ok(not r, 'controle: a cópia sem defeito passa nas seções 1 a 8 (%d falhas%s)' % (len(r), (': ' + r[0][:80]) if r else ''))

            d = copia_nova()
            planta(d, PED, "  function valeClienteDoPedido() {\n    const s = situacaoDoCliente();\n", "  function valeClienteDoPedido() {\n    { const nomeX = valeNorma(document.getElementById('inputCliente').value); const vX = nomeX ? valeLer().filter(x => valeNorma(x.cliente) === nomeX)[0] : null; return vX ? vX.clienteId : null; }\n    const s = situacaoDoCliente();\n")
            reprova('DEFEITO 1 (o vale do Pedido volta a ser achado pelo nome)', d, s4_vale_do_escolhido, 'escolher o gravado mostra o vale DELE')

            d = copia_nova()
            planta(d, PED, "    if (!aoSair || valeClienteDoPedido() !== VALE.dono) pintarQuadroVale(false);\n", "")
            reprova('DEFEITO 2 (o quadro do vale não repinta quando o texto não muda)', d, s4_vale_do_escolhido, 'trocar para o homônimo sem mudar o texto repinta o quadro')

            d = copia_nova()
            planta(d, PED, "    if (doPedido) {\n      const doc = valeDocDoPedido()", "    if (false) {\n      const doc = valeDocDoPedido()")
            reprova('DEFEITO 3 (o passo 2 sai: o pedido que já usa vale perde o dono quando surge um homônimo)', d, s4_vale_do_escolhido, 'pedido aberto que já usa vale')

            d = copia_nova()
            planta(d, RECL, "      let cli = CLIENTES.filter(c => c.cad === v.clienteId)[0];", "      let cli = CLIENTES.filter(c => c.nome === v.cliente)[0];")
            reprova('DEFEITO 4 (o título do vale na LISTA de Contas a Receber volta a achar o cliente pelo nome)', d, s5_receber, 'contas-receber.html: o título do uso de cada vale')

            d = copia_nova()
            planta(d, RECD, "      let cli = CLIENTES.filter(c => c.cad === v.clienteId)[0];", "      let cli = CLIENTES.filter(c => c.nome === v.cliente)[0];")
            reprova('DEFEITO 5 (o mesmo na PÁGINA de Contas a Receber)', d, s5_receber, 'contas-receber-detalhe.html: o título do uso de cada vale')

            d = copia_nova()
            planta(d, VALE, "<div class=\"sugestao-nome\">' + esc(c.nome) + '</div><div class=\"sugestao-meta\">'", "<div class=\"sugestao-nome\">' + c.nome + '</div><div class=\"sugestao-meta\">'")
            reprova('DEFEITO 6 (o campo não escapa o nome do cliente)', d, lambda: s2_campos(['Vale-compra']), 'aparece como texto, sem virar negrito')

            d = copia_nova()
            planta(d, CRM, "    function candidatos(termo) {\n      const lista = buscarClientes(termo, clientesParaBusca().filter(pode));", "    const lidosUmaVez = clientesParaBusca();\n    function candidatos(termo) {\n      const lista = buscarClientes(termo, lidosUmaVez.filter(pode));")
            reprova('DEFEITO 7 (a busca lê os clientes gravados só uma vez, ao abrir a tela)', d, lambda: s2_campos(['CRM']), 'CRM: o cliente gravado DEPOIS de a tela abrir')

            d = copia_nova()
            planta(d, COM, "      if (exatos.length) achado = exatos.length === 1 ? exatos[0] : null;", "      if (exatos.length) achado = exatos[0];")
            reprova('DEFEITO 8 (resolver() escolhe o primeiro homônimo)', d, lambda: s2_homonimos(['Comissões']), 'Comissões: dois clientes com o mesmo nome e nenhum escolhido')

            d = copia_nova()
            planta(d, DEV, "    const atuais = clientesParaBusca().filter(c => !!c);", "    const atuais = CLIENTES_BASE_BUSCA.slice();")
            reprova('DEFEITO 9 (a Devolução volta à lista fixa de clientes)', d, s8_devolucao, 'depois de cadastrar uma cliente com esse CPF')

            d = copia_nova()
            planta(d, CRM, "    const r = CAD.filter(c => !!c && c.id === id)[0];", "    const r = CLIENTES.filter(c => c.id === id)[0];")
            reprova('DEFEITO 10 (o CRM lê o cliente da lista fixa e não do cadastro)', d, s6_crm, 'na lista aparece uma linha com o cliente gravado')

            d = copia_nova()
            planta(d, COM, "if (pixDaEscolha !== null && pix.value === pixDaEscolha) pix.value = '';", "pix.value = '';")
            reprova('DEFEITO 11 (desfazer a escolha apaga até o Pix que a pessoa digitou)', d, s7_comissoes, 'desfazer não o apaga')

            d = copia_nova()
            planta(d, CRM, " || document.querySelector('.sugestoes.open')) return;   // lista de sugestoes aberta: o Esc fecha so ela", ") return;")
            reprova('DEFEITO 12 (o Esc da lista de clientes fecha o painel inteiro do CRM)', d, lambda: s2_campos(['CRM']), 'CRM: o Esc fecha só a lista')

            d = copia_nova()
            planta(d, VALE, "<span class=\"vol-sub\">' + esc(v.doc || 'sem CPF/CNPJ') + '</span></td>' +", "<span class=\"vol-sub\">' + esc(v.doc) + '</span></td>' +")
            reprova('DEFEITO 13 (a lista de vales não diz "sem CPF/CNPJ")', d, s3_vale_sem_cpf, 'a lista mostra a linha dela com "sem CPF/CNPJ"')

            d = copia_nova()
            planta(d, CAIXA, "      if (!t) { fechar(); return; }\n      pintar(t);", "      if (!t) { fechar(); return; }\n      pintar(t.toUpperCase());")
            reprova('DEFEITO 14 (o bloco do campo muda numa tela só: cópia diferente)', d, s1_blocos, 'o bloco CAMPO DE CLIENTE é igual nas 6 telas')

            d = copia_nova()
            planta(d, PED, "v.n === u.n && v.clienteId === cid && v.loja === loja", "v.n === u.n")
            reprova('DEFEITO 15 (o vale usado por um cliente soma no disponível de outro)', d, s4_vale_do_escolhido, 'trocar para o homônimo com vale')

            d = copia_nova()
            planta(d, PED, "if (VALE.edita || devolveAlheio) {", "if (VALE.edita) {")
            reprova('DEFEITO 16 (cliente sem vale: o Salvar não devolve o vale do outro)', d, s4_vale_do_escolhido, 'homônimo sem vale: salvar devolve')

            d = copia_nova()
            planta(d, PED, "if (s.tipo === 'novo') return null;", "")
            reprova('DEFEITO 17 (o cliente novo herda o vale de quem tem o mesmo nome)', d, s4_vale_do_escolhido, 'cadastrar como cliente novo, com o nome de quem já pagava com vale')

            d = copia_nova()
            planta(d, PED, "    desfazerEscolha();   // sem isto", "    // sem isto")
            reprova('DEFEITO 18 (com um cliente escolhido, "cliente novo" não faz nada)', d, s4_vale_do_escolhido, 'cadastrar como cliente novo, com o nome de quem já pagava com vale')
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    b.close()

print('\n%d asserções · FALHAS: %d' % (total[0], len(falhas)))
for f in falhas:
    print(' - ' + f)
sys.exit(1 if falhas else 0)
