# -*- coding: utf-8 -*-
# As cinco oportunidades que a revisao geral de 26/nov/2026 achou, feitas em 28/nov/2026 (§14.124):
#   [1] Promocoes e Encartes: o calendario do "Termina em" nao abre em campo travado, e aberto fica por cima do campo Loja (elementFromPoint);
#   [2] Acoes de linha em texto viram botao de icone (§9.5): Comissoes (editar, excluir, reprogramar, cancelar) e Transferencia (editar, remover);
#   [3] A unidade (UN) das linhas de itens e a lista da casa (Pedido de Venda, Ordem de Compra, Entrada de Notas): 14 opcoes, a unidade do cadastro vem
#       com o produto, trocar grava, linha nova comeca em UN;
#   [4] Calendario e sugestao ao digitar tambem travam a rolagem da pagina (a funcao travarRolagemComListaAberta, igual nas 93 telas);
#   [5] Os botoes de fechar e remover (.remove-contato-btn, .pdv-icone-btn, .crm-icone) usam .btn-icone-linha; o CSS morto .item-remover e .remover-linha saiu.
# Roda por endereco de arquivo e respeita DESK_PASTA (copia do projeto para provar o defeito plantado).
from playwright.sync_api import sync_playwright
import datetime, os, re, glob, sys
import localiza
PASTA = os.environ.get('DESK_PASTA') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PASTA)
_ch = glob.glob('/opt/pw-browsers/chromium*/chrome-linux/chrome') + glob.glob('/opt/pw-browsers/chromium*/chrome-linux*/chrome')
CHROME = _ch[0] if _ch else None
SO = (sys.argv[1:] or [''])[0]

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

nomes = localiza.nomes()
MUDA = "([sel, v]) => { const i = document.querySelector(sel); i.value = v; i.dispatchEvent(new Event('input', { bubbles: true })); }"
UNS = ['UN', 'PC', 'PAR', 'KIT', 'CX', 'FD', 'RL', 'KG', 'G', 'L', 'ML', 'M', 'M²', 'M³']
CHAVES_COM = ['deskAfiliados', 'deskComissoesAjustes', 'deskComissoesLanc', 'deskComissoesPagas', 'deskComissoesExemplo', 'deskSaques', 'deskParametros', 'deskLog', 'deskDevolucoes']

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={'width': 1280, 'height': 900})
    pg = ctx.new_page()
    erros = []
    pg.on('pageerror', lambda e: erros.append(str(e)[:160]))
    pg.on('dialog', lambda d: d.dismiss())

    def abre(arq, q='', espera=450):
        pg.goto(localiza.uri(arq) + q); pg.wait_for_load_state('load'); pg.wait_for_timeout(espera)

    def sem_erro(onde):
        ok(not erros, '%s: sem erro de JS%s' % (onde, (' — ' + erros[0]) if erros else ''))
        del erros[:]

    def confirmar():
        pg.wait_for_timeout(250)
        senha = pg.evaluate("(() => { const c = document.getElementById('campoSenhaModal'); return !!c && getComputedStyle(c).display !== 'none' && c.getClientRects().length > 0; })()")
        if senha:
            pg.fill('#inputSenhaModal', '1234')
        pg.evaluate("document.getElementById('btnConfirmModalConfirmar').click()"); pg.wait_for_timeout(350)

    def fechar_aviso():
        pg.wait_for_timeout(200)
        if pg.evaluate("document.getElementById('confirmModal').classList.contains('open')"):
            pg.evaluate("document.getElementById('btnConfirmModalConfirmar').click()"); pg.wait_for_timeout(200)

    # ============================================================ [1] Promocoes: calendario
    if secao(1, 'Promocoes: o calendario do "Termina em"'):
        PR = 'pagina-vendas-promocoes-detalhe.html'
        abre(PR, '?id=1')   # promocao ativa: os campos de data estao travados
        ok(pg.evaluate("document.getElementById('inputFim').disabled && document.getElementById('inputInicio').disabled"), 'promocao ativa: "Começa em" e "Termina em" travados')
        for df in ('dfFim', 'dfInicio'):
            pg.click('#%s .date-btn' % df); pg.wait_for_timeout(250)
            ok(not pg.evaluate("document.querySelector('#%s .date-pop').classList.contains('open')" % df), 'promocao ativa: clicar no ícone de #%s NÃO abre o calendário' % df)
        abre(PR, '?id=3')   # em revisao, prazo "ate uma data": editavel
        ok(not pg.evaluate("document.getElementById('inputFim').disabled"), 'promocao em revisão: "Termina em" editável')
        pg.click('#dfFim .date-btn'); pg.wait_for_timeout(300)
        ok(pg.evaluate("document.querySelector('#dfFim .date-pop').classList.contains('open')"), 'promocao em revisão: o calendário do "Termina em" abre')
        r = pg.evaluate("""() => { const pop = document.querySelector('#dfFim .date-pop'), b = pop.getBoundingClientRect(), loja = document.getElementById('campoLoja');
          const pts = [[.5,.08],[.5,.5],[.5,.92],[.08,.5],[.92,.5],[.12,.12],[.88,.88]];
          const dentro = pts.map(([x, y]) => { const e = document.elementFromPoint(b.left + b.width * x, b.top + b.height * y); return !!e && pop.contains(e); });
          let op = 1; for (let e = pop; e && e !== document.documentElement; e = e.parentElement) op = Math.min(op, parseFloat(getComputedStyle(e).opacity));
          const lb = loja.getBoundingClientRect(), cruza = !(b.right < lb.left || b.left > lb.right || b.bottom < lb.top || b.top > lb.bottom);
          return { dentro: dentro, opacidade: op, cruzaLoja: cruza }; }""")
        ok(all(r['dentro']), 'o calendário aberto fica por cima de tudo: nos 7 pontos medidos, o elemento visto é o próprio calendário %s' % r['dentro'])
        ok(r['opacidade'] == 1, 'o calendário aberto não é translúcido (opacidade %s): o campo Loja não aparece por trás' % r['opacidade'])
        ok(r['cruzaLoja'], 'e ele de fato cobre o campo Loja nesta janela (o caso que o usuário viu)')
        pg.keyboard.press('Escape')
        pg.click('#dfInicio .date-btn'); pg.wait_for_timeout(250)
        ok(pg.evaluate("document.querySelector('#dfInicio .date-pop').classList.contains('open')"), 'promocao em revisão: o calendário do "Começa em" abre')
        pg.keyboard.press('Escape')
        # as listas da tela tambem ficam por cima do campo vizinho
        for dd in ('inputLoja', 'inputPrazo'):
            pg.click('#%s .dropdown-select-btn' % dd); pg.wait_for_timeout(250)
            vis = pg.evaluate("""(id) => { const m = document.querySelector('#' + id + ' .dropdown-select-menu'), b = m.getBoundingClientRect();
              const e = document.elementFromPoint(b.left + b.width / 2, b.top + Math.min(b.height - 4, 20)); return m.classList.contains('open') && !!e && m.contains(e); }""", dd)
            ok(vis, 'a lista #%s abre por cima dos campos de baixo' % dd)
            pg.keyboard.press('Escape'); pg.mouse.click(700, 20); pg.wait_for_timeout(150)
        # prazo de 7 dias: o fim e calculado e o campo trava; o calendario nao abre
        pg.click('#inputPrazo .dropdown-select-btn'); pg.wait_for_timeout(200)
        pg.click('#inputPrazo .dropdown-select-item[data-value="7dias"]'); pg.wait_for_timeout(250)
        ok(pg.evaluate("document.getElementById('inputFim').disabled"), 'prazo de 7 dias: o "Termina em" fica calculado e travado')
        pg.click('#dfFim .date-btn'); pg.wait_for_timeout(250)
        ok(not pg.evaluate("document.querySelector('#dfFim .date-pop').classList.contains('open')"), 'prazo de 7 dias: o calendário do fim travado NÃO abre')
        sem_erro('Promoções')

    # ============================================================ [2] acoes de linha em botao de icone
    if secao(2, 'Comissoes e Transferencia: acoes de linha em botao de icone'):
        CD = 'pagina-financas-comissoes-detalhe.html'
        abre(CD, '?id=v1')
        pg.evaluate("(ks) => { ks.forEach(k => localStorage.removeItem(k)); }", CHAVES_COM)
        abre(CD, '?id=v1')
        # editar (pendentes)
        n_ed = pg.locator('#corpoPendentes [data-ajustar]').count()
        ok(n_ed >= 1 and pg.locator('#corpoPendentes button.btn-icone-linha[data-ajustar][aria-label="Editar comissão pendente"][title="Editar comissão pendente"]').count() == n_ed,
           'Comissões: as %d comissões pendentes têm o lápis (botão, aria-label e title)' % n_ed)
        ok(pg.evaluate("document.querySelectorAll('#corpoPendentes .com-link[data-ajustar], #corpoLanc .com-link[data-remover], #corpoPagtos .com-link[data-reprog-pg], #corpoPagtos .com-link[data-cancelar-pg]').length") == 0,
           'Comissões: nenhuma ação de linha em texto (.com-link) nas tabelas')
        tam = pg.evaluate("(() => { const r = document.querySelector('#corpoPendentes .btn-icone-linha').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })()")
        ok(tam == [28, 28], 'Comissões: o botão tem 28x28 (%s)' % tam)
        pg.evaluate("document.querySelector('#corpoPendentes [data-ajustar]').click()"); pg.wait_for_timeout(300)
        ok(pg.evaluate("(() => { const e = document.getElementById('ajValor'); return !!e && e.getClientRects().length > 0; })()"), 'Comissões: o lápis abre o painel do ajuste (faz o que o texto fazia)')
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
        # excluir (lancamentos): cria um debito pela tela, com senha
        pg.evaluate("abrirLancamento()"); pg.wait_for_timeout(250)
        pg.evaluate("([dd, v]) => document.querySelector('#' + dd + ' .dropdown-select-item[data-value=\"' + v + '\"]').click()", ['lcTipo', 'debito'])
        pg.evaluate(MUDA, ['#lcValor', '40,00']); pg.evaluate(MUDA, ['#lcDescricao', 'Teste das oportunidades'])
        pg.evaluate("document.getElementById('btnLcSalvar').click()"); confirmar(); fechar_aviso()
        n_l = pg.locator('#corpoLanc [data-remover]').count()
        ok(n_l >= 1 and pg.locator('#corpoLanc button.btn-icone-linha.perigo[data-remover][aria-label="Excluir lançamento"][title="Excluir lançamento"]').count() == n_l,
           'Comissões: o lançamento tem a lixeira vermelha (botão, aria-label e title)')
        pg.evaluate("document.querySelector('#corpoLanc [data-remover]').click()"); confirmar(); fechar_aviso()
        ok(pg.locator('#corpoLanc [data-remover]').count() == n_l - 1, 'Comissões: a lixeira exclui o lançamento, como o texto "excluir" excluía (%d -> %d)' % (n_l, pg.locator('#corpoLanc [data-remover]').count()))
        # pagamentos: reprogramar e cancelar (os tres de exemplo). Sao dos ultimos 14 dias, e a conta abre no mes atual: no comeco do mes eles ficam no mes anterior
        pg.fill('#dataIni', (datetime.date.today() - datetime.timedelta(days=60)).strftime('%d/%m/%Y')); pg.keyboard.press('Enter'); pg.wait_for_timeout(250)
        n_r = pg.locator('#corpoPagtos [data-reprog-pg]').count(); n_c = pg.locator('#corpoPagtos [data-cancelar-pg]').count()
        ok(n_r >= 1 and pg.locator('#corpoPagtos button.btn-icone-linha[data-reprog-pg][aria-label="Reprogramar pagamento"][title="Reprogramar pagamento"]').count() == n_r,
           'Comissões: %d pagamento(s) atrasado(s) com o botão de calendário (Reprogramar pagamento)' % n_r)
        ok(n_c >= 1 and pg.locator('#corpoPagtos button.btn-icone-linha.perigo[data-cancelar-pg][aria-label="Cancelar pagamento"][title="Cancelar pagamento"]').count() == n_c,
           'Comissões: %d pagamento(s) com o botão vermelho de cancelar (Cancelar pagamento)' % n_c)
        ok(pg.evaluate("[...document.querySelectorAll('#corpoPagtos a.com-link')].every(a => a.getAttribute('href'))") and pg.locator('#corpoPagtos a.com-link').count() >= 1,
           'Comissões: o número COM-n e o "dar baixa" seguem como link (levam a outra tela, não são ação de linha)')
        pg.evaluate("document.querySelector('#corpoPagtos [data-reprog-pg]').click()"); pg.wait_for_timeout(350)
        ok(pg.evaluate("document.getElementById('rpDrawer').classList.contains('open')"), 'Comissões: o calendário da linha abre o painel de reprogramar')
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
        pg.evaluate("document.querySelector('#corpoPagtos [data-cancelar-pg]').click()"); pg.wait_for_timeout(300)
        ok(pg.evaluate("document.getElementById('confirmModal').classList.contains('open')"), 'Comissões: o botão de cancelar pede a confirmação (e a senha), como o texto pedia')
        confirmar(); fechar_aviso()
        ok(pg.locator('#corpoPagtos [data-cancelar-pg]').count() == n_c - 1, 'Comissões: cancelar tira o botão da linha cancelada (%d -> %d)' % (n_c, pg.locator('#corpoPagtos [data-cancelar-pg]').count()))
        # a cor muda ao passar o mouse
        if pg.locator('#corpoPagtos .btn-icone-linha.perigo').count():
            c0 = pg.evaluate("getComputedStyle(document.querySelector('#corpoPagtos .btn-icone-linha.perigo')).color")
            pg.hover('#corpoPagtos .btn-icone-linha.perigo'); pg.wait_for_timeout(150)
            c1 = pg.evaluate("getComputedStyle(document.querySelector('#corpoPagtos .btn-icone-linha.perigo')).color")
            ok(c0 != c1, 'Comissões: o cancelar muda para o tom de erro ao passar o mouse')
        ok('com-link' in texto(CD) and 'class="com-link" data-' not in texto(CD), 'Comissões: o código não tem mais "com-link" com data-ajustar, remover, reprog ou cancelar')
        sem_erro('Comissões')

        TR = 'pagina-estoque-transferencia-nova.html'
        abre(TR)
        pg.click('#campoOrigemDep .dropdown-select-btn'); pg.wait_for_timeout(150)
        pg.evaluate("document.querySelectorAll('#menuOrigemDep .dropdown-select-item')[0].click()"); pg.wait_for_timeout(200)
        pg.click('#campoDestinoDep .dropdown-select-btn'); pg.wait_for_timeout(150)
        pg.evaluate("document.querySelectorAll('#menuDestinoDep .dropdown-select-item')[1].click()"); pg.wait_for_timeout(200)
        for t in ('a', 'e', 'o'):
            for _ in range(2):
                pg.fill('#campoBuscaProduto', ''); pg.fill('#campoBuscaProduto', t); pg.wait_for_timeout(200)
                if pg.locator('#sugestoes .sugestao-item').count():
                    pg.evaluate("document.querySelector('#sugestoes .sugestao-item').click()"); pg.wait_for_timeout(350)
                    pg.evaluate(MUDA, ['#campoQtd', '1'])
                    pg.evaluate("document.getElementById('btnGravarItem').click()"); pg.wait_for_timeout(300)
                    break
        n_t = pg.evaluate("document.querySelectorAll('[data-acao=\"editar\"][data-k]').length")
        ok(n_t >= 2, 'Transferência: duas linhas na tabela (%d)' % n_t)
        ok(pg.locator('button.btn-icone-linha[data-acao="editar"][aria-label="Editar item"][title="Editar item"]').count() == n_t
           and pg.locator('button.btn-icone-linha.perigo[data-acao="remover"][aria-label="Remover item"][title="Remover item"]').count() == n_t,
           'Transferência: cada linha tem o lápis e a lixeira (botão, aria-label e title)')
        ok(pg.evaluate("[...document.querySelectorAll('[data-acao=\"editar\"][data-k], [data-acao=\"remover\"][data-k]')].every(e => e.tagName === 'BUTTON' && !e.classList.contains('btn-mini'))"), 'Transferência: nenhum .btn-mini de Editar ou Remover sobrou')
        pg.evaluate("document.querySelector('[data-acao=\"editar\"][data-k]').click()"); pg.wait_for_timeout(350)
        ok(pg.evaluate("[...document.querySelectorAll('.event-drawer')].some(d => d.classList.contains('open'))"), 'Transferência: o lápis abre o painel do item')
        pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('[data-acao=\"remover\"][data-k]').click()"); pg.wait_for_timeout(300)
        ok(pg.evaluate("document.querySelectorAll('[data-acao=\"remover\"][data-k]').length") == n_t - 1, 'Transferência: a lixeira tira a linha (%d -> %d)' % (n_t, n_t - 1))
        sem_erro('Transferência')

    # ============================================================ [3] UN vira lista
    if secao(3, 'A unidade (UN) das linhas de itens e uma lista'):
        def confere_lista(tela, quem):
            n = pg.locator('#corpoItens tr').count()
            ok(n >= 1 and pg.locator('#corpoItens tr .un-select').count() == n and pg.locator('#corpoItens input[data-campo="un"]').count() == 0,
               '%s: as %d linhas têm a lista de unidade e nenhum campo de texto "un"' % (quem, n))
            ok(pg.evaluate("document.querySelectorAll('#corpoItens select').length") == 0, '%s: nenhum <select> nativo na tabela' % quem)
            ops = pg.evaluate("[...document.querySelectorAll('#corpoItens tr:last-child .un-select .dropdown-select-item')].map(x => x.getAttribute('data-value'))")
            ok(ops == UNS, '%s: a lista tem as 14 opções, na ordem do cadastro de produto: %s' % (quem, ops))
            ok(pg.evaluate("(() => { const m = document.querySelector('#corpoItens tr:last-child .un-select .dropdown-select-menu'); return [...m.children].map(x => x.textContent.trim().split(' ')[0]).join(',') })()") == ','.join(UNS),
               '%s: o texto de cada opção começa pela sigla' % quem)
            return n

        def troca_un(linha, valor):
            pg.click('#corpoItens tr:nth-child(%d) .un-select .dropdown-select-btn' % linha); pg.wait_for_timeout(250)
            pg.click('#corpoItens tr:nth-child(%d) .un-select .dropdown-select-item[data-value="%s"]' % (linha, valor)); pg.wait_for_timeout(250)

        def rotulo(linha):
            return pg.evaluate("document.querySelector('#corpoItens tr:nth-child(%d) .un-select .dropdown-select-label').textContent" % linha)

        # ---------------- Pedido de Venda
        abre('pagina-vendas-pedidos-detalhe.html')
        pg.click('#btnEditarRegistro'); pg.wait_for_timeout(250)
        n = confere_lista('pedidos', 'Pedido de Venda')
        pg.evaluate("document.querySelector('#corpoItens').scrollIntoView()")
        troca_un(1, 'CX')
        ok(pg.evaluate("ITENS[0].un") == 'CX' and rotulo(1) == 'CX', 'Pedido de Venda: escolher CX grava no item (un: "CX") e mostra a sigla no botão')
        troca_un(1, 'M²')
        ok(pg.evaluate("ITENS[0].un") == 'M²', 'Pedido de Venda: escolher M² grava "M²"')
        ok(pg.evaluate("(() => { renderItens(); return document.querySelector('#corpoItens tr:nth-child(1) .un-select .dropdown-select-label').textContent; })()") == 'M²', 'Pedido de Venda: refazer a tabela mantém a unidade escolhida')
        ok(pg.evaluate("fmtQtd(2.5, 'M²')") == '2,50', 'Pedido de Venda: M² é unidade fracionável (a quantidade aceita casas)')
        # o produto escolhido traz a unidade do cadastro
        pg.evaluate("produtoDe('CAB-HDM-009').un = 'KG'; produtoDe('TEC-MEC-006').un = '';")
        pg.evaluate("(() => { const i = document.querySelector('#corpoItens tr:nth-child(3) input[data-campo=\"sku\"]'); i.value = 'CAB-HDM-009'; i.dispatchEvent(new Event('input', { bubbles: true })); })()"); pg.wait_for_timeout(250)
        ok(pg.evaluate("ITENS[2].un") == 'KG' and rotulo(3) == 'KG', 'Pedido de Venda: digitar o SKU de um produto cadastrado em KG põe KG na linha (a lista acompanha)')
        pg.evaluate("(() => { const i = document.querySelector('#corpoItens tr:nth-child(2) input[data-campo=\"sku\"]'); i.value = 'TEC-MEC-006'; i.dispatchEvent(new Event('input', { bubbles: true })); })()"); pg.wait_for_timeout(250)
        ok(pg.evaluate("ITENS[1].un") == 'UN' and rotulo(2) == 'UN', 'Pedido de Venda: produto sem unidade cadastrada fica com UN')
        pg.click('text=Adicionar outro item'); pg.wait_for_timeout(300)
        nn = pg.locator('#corpoItens tr').count()
        ok(nn == n + 1 and rotulo(nn) == 'UN' and pg.evaluate("ITENS[ITENS.length - 1].un") == 'UN', 'Pedido de Venda: a linha nova de "Adicionar outro item" começa com UN')
        troca_un(nn, 'FD')
        ok(pg.evaluate("ITENS[ITENS.length - 1].un") == 'FD', 'Pedido de Venda: e a linha nova também troca (FD)')
        sem_erro('Pedido de Venda')

        # ---------------- Ordem de Compra
        abre('pagina-estoque-ordens-compra-detalhe.html', '?id=1')
        n = confere_lista('oc', 'Ordem de Compra')
        troca_un(1, 'RL')
        ok(pg.evaluate("ITENS[0].un") == 'RL' and rotulo(1) == 'RL', 'Ordem de Compra: escolher RL grava no item (un: "RL")')
        pg.click('#btnAdicionarItem'); pg.wait_for_timeout(300)
        nn = pg.locator('#corpoItens tr').count()
        ok(nn == n + 1 and rotulo(nn) == 'UN', 'Ordem de Compra: a linha nova começa com UN')
        # a ordem 1 e do fornecedor 2, que so tem a Cadeira no catalogo; muda a unidade do cadastro para ver a lista acompanhar ("M2" e o texto antigo de M²)
        for termo, un_cad, esperado in (('Cadeira', 'CX', 'CX'), ('Cadeira', 'M2', 'M²'), ('Cadeira', '', 'UN')):
            pg.evaluate("(u) => { CATALOGO.filter(x => x.sku === 'CAD-ERG-001')[0].un = u; }", un_cad)
            pg.click('#btnAdicionarItem'); pg.wait_for_timeout(250)
            nn = pg.locator('#corpoItens tr').count()
            pg.click('#corpoItens tr:nth-child(%d) input[data-campo="nome"]' % nn); pg.keyboard.type(termo); pg.wait_for_timeout(300)
            ok(pg.evaluate("document.getElementById('sugestoesItem').classList.contains('open')"), 'Ordem de Compra: digitar "%s" abre a sugestão' % termo)
            pg.evaluate("document.querySelector('#sugestoesItem .sugestao-item').click()"); pg.wait_for_timeout(300)
            ok(rotulo(nn) == esperado and pg.evaluate("ITENS[%d].un" % (nn - 1)) == esperado,
               'Ordem de Compra: escolher o item "%s" cadastrado em "%s" traz %s' % (termo, un_cad or '(sem unidade)', esperado))
        troca_un(nn, 'KG')
        ok(pg.evaluate("ITENS[%d].un" % (nn - 1)) == 'KG', 'Ordem de Compra: e depois a lista ainda troca (KG)')
        sem_erro('Ordem de Compra')

        # ---------------- Entrada de Notas
        abre('pagina-estoque-entrada-notas-detalhe.html')
        pg.click('#btnAdicionarItem'); pg.wait_for_timeout(250)
        pg.click('#btnAdicionarItem'); pg.wait_for_timeout(250)
        n = confere_lista('en', 'Entrada de Notas')
        ok(rotulo(n) == 'UN' and pg.evaluate("ITENS[%d].un" % (n - 1)) == 'UN', 'Entrada de Notas: a linha nova começa com UN')
        troca_un(1, 'PAR')
        ok(pg.evaluate("ITENS[0].un") == 'PAR' and rotulo(1) == 'PAR', 'Entrada de Notas: escolher PAR grava no item (un: "PAR")')
        for termo, un_cad, esperado in (('Teclado', 'CX', 'CX'), ('Teclado', 'M2', 'M²'), ('Teclado', '', 'UN')):
            pg.evaluate("(u) => { CATALOGO.filter(x => x.sku === 'TEC-MEC-006')[0].un = u; }", un_cad)
            pg.click('#corpoItens tr:nth-child(2) input[data-campo="nome"]'); pg.fill('#corpoItens tr:nth-child(2) input[data-campo="nome"]', '')
            pg.keyboard.type(termo); pg.wait_for_timeout(300)
            pg.evaluate("document.querySelector('#sugestoesItem .sugestao-item').click()"); pg.wait_for_timeout(300)
            ok(rotulo(2) == esperado and pg.evaluate("ITENS[1].un") == esperado, 'Entrada de Notas: escolher o item "%s" cadastrado em "%s" traz %s' % (termo, un_cad or '(sem unidade)', esperado))
        # embalagem (sem unidade no cadastro) cai em UN
        troca_un(2, 'KG')
        cod = pg.evaluate("embCodigo(embalagensLer().filter(e => e.status === 'ativo')[0])")
        pg.evaluate("(c) => { const i = document.querySelector('#corpoItens tr:nth-child(2) input[data-campo=\"sku\"]'); i.value = c; i.dispatchEvent(new Event('change', { bubbles: true })); }", cod); pg.wait_for_timeout(250)
        ok(rotulo(2) == 'UN' and pg.evaluate("ITENS[1].un") == 'UN', 'Entrada de Notas: escolher uma embalagem (sem unidade cadastrada) deixa a linha em UN')
        sem_erro('Entrada de Notas')

        # a tabela segue sem barra de rolagem na horizontal em 1280
        for arq, q in (('pagina-vendas-pedidos-detalhe.html', ''), ('pagina-estoque-ordens-compra-detalhe.html', '?id=1'), ('pagina-estoque-entrada-notas-detalhe.html', '')):
            abre(arq, q)
            if 'entrada' in arq:
                pg.click('#btnAdicionarItem'); pg.wait_for_timeout(200)
            sobra = pg.evaluate("(() => { const w = document.querySelector('.itens-table-wrap'); return w.scrollWidth - w.clientWidth; })()")
            ok(sobra <= 1, '%s: a tabela de itens não ganha barra horizontal em 1280 (sobra %s px)' % (arq, sobra))

    # ============================================================ [4] rolagem travada
    if secao(4, 'Calendario e sugestao ao digitar travam a rolagem da pagina'):
        def trava(rotulo, arq, q, abrir, sel_aberto, esperar_dentro=True):
            pg.set_viewport_size({'width': 1280, 'height': 640})   # janela baixa: toda tela passa a ter folga para rolar
            abre(arq, q)
            pg.evaluate("window.scrollTo(0, 150)"); pg.wait_for_timeout(200)
            abrir()
            pg.wait_for_timeout(300)
            aberto = pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && e.getClientRects().length > 0; }", sel_aberto)
            ok(aberto, '%s: abre' % rotulo)
            if not aberto:
                return
            sy = pg.evaluate("window.scrollY")
            ok(pg.evaluate("document.documentElement.scrollHeight") > 640 + 100, '%s: a página tem folga para rolar (%s px)' % (rotulo, pg.evaluate("document.documentElement.scrollHeight")))
            bx = pg.evaluate("(s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }", sel_aberto)
            fora = (bx[0] - 120 if bx[0] > 520 else min(1200, bx[2] + 120), max(160, min(560, (bx[1] + bx[3]) / 2)))
            pg.mouse.move(fora[0], fora[1]); pg.mouse.wheel(0, 500); pg.wait_for_timeout(350)
            ok(pg.evaluate("window.scrollY") == sy, '%s: a roda fora da lista não rola a página (%s -> %s)' % (rotulo, sy, pg.evaluate("window.scrollY")))
            if esperar_dentro:
                pg.mouse.move((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2); pg.mouse.wheel(0, 400); pg.wait_for_timeout(300)
                ok(pg.evaluate("window.scrollY") == sy, '%s: a roda dentro da lista não vaza para a página (%s)' % (rotulo, pg.evaluate("window.scrollY")))
            toque = pg.evaluate("(() => { const e = new Event('touchmove', { bubbles: true, cancelable: true }); document.body.dispatchEvent(e); return e.defaultPrevented; })()")
            ok(toque, '%s: o toque arrastando fora da lista não rola a página' % rotulo)
            ok(pg.evaluate("getComputedStyle(document.body).overflow") != 'hidden', '%s: o body não ganha overflow:hidden (a barra não some)' % rotulo)
            return sel_aberto

        def fecha_e_libera(rotulo, bx_ref):
            pg.keyboard.press('Escape'); pg.evaluate("document.body.click()"); pg.wait_for_timeout(250)
            pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(100)
            pg.mouse.move(700, 500); pg.mouse.wheel(0, 300); pg.wait_for_timeout(400)
            ok(pg.evaluate("window.scrollY") > 0, '%s: fechada a lista, a roda volta a rolar a página (%s)' % (rotulo, pg.evaluate("window.scrollY")))

        # --- calendarios
        CAL = [('Calendário da Ordem de Compra', 'pagina-estoque-ordens-compra-detalhe.html', '', '#dfDataPrevista'),
               ('Calendário da Movimentação', 'pagina-estoque-movimentacao.html', '', '#dfDataDe'),
               ('Calendário das Promoções', 'pagina-vendas-promocoes-detalhe.html', '?id=3', '#dfFim')]
        for rot, arq, q, df in CAL:
            trava(rot, arq, q, lambda df=df: pg.click(df + ' .date-btn'), df + ' .date-pop.open')
            fecha_e_libera(rot, None)
            sem_erro(rot)

        # --- sugestao ao digitar
        def digita(sel, txt):
            def f():
                pg.click(sel); pg.fill(sel, ''); pg.keyboard.type(txt)
            return f
        trava('Sugestão do nome na Ordem de Compra', 'pagina-estoque-ordens-compra-detalhe.html', '?id=1',
              lambda: (pg.click('#btnAdicionarItem'), pg.wait_for_timeout(200), pg.keyboard.type('Te')), '#sugestoesItem.open')
        fecha_e_libera('Sugestão do nome na Ordem de Compra', None); sem_erro('Sugestão da Ordem de Compra')
        trava('Sugestão do nome na Entrada de Notas', 'pagina-estoque-entrada-notas-detalhe.html', '',
              lambda: (pg.click('#btnAdicionarItem'), pg.wait_for_timeout(200), pg.keyboard.type('Te')), '#sugestoesItem.open')
        fecha_e_libera('Sugestão do nome na Entrada de Notas', None); sem_erro('Sugestão da Entrada de Notas')
        trava('Sugestão do produto na Movimentação', 'pagina-estoque-movimentacao.html', '', digita('#buscaProduto', 'a'), '#sugestoesProduto.open')
        fecha_e_libera('Sugestão do produto na Movimentação', None); sem_erro('Sugestão da Movimentação')
        trava('Sugestão do produto nas Promoções', 'pagina-vendas-promocoes-detalhe.html', '?id=3', digita('#buscaProduto', 'a'), '#sugestoesProduto.open')
        fecha_e_libera('Sugestão do produto nas Promoções', None); sem_erro('Sugestão das Promoções')

        # o PDV (sugestao propria, sem a classe .open) e o Vale-compra: o seletor da funcao os conhece
        pdv = texto('pagina-vendas-pdv.html')
        ok(".pdv-sugestoes" in pdv[pdv.index('function travarRolagemComListaAberta'):pdv.index('function travarRolagemComListaAberta') + 700], 'PDV: a função de travar a rolagem conhece a lista .pdv-sugestoes')

        # o bloco e igual em toda tela, e o seletor tem as tres familias
        blocos = set(); sem_bloco = []; sem_contain = []
        for n in nomes:
            t = texto(n)
            if 'function inicializarDropdownSelect' not in t:
                continue
            i = t.find('function travarRolagemComListaAberta')
            if i < 0: sem_bloco.append(n); continue
            blocos.add(t[i:t.find("{ passive: false });\n", t.find("addEventListener('touchmove'", i)) + 20])
            for m in re.finditer(r'^  \.(?:sugestoes|pdv-sugestoes) \{[^\n]*\}', t, re.M):
                if 'overscroll-behavior:contain' not in m.group(0): sem_contain.append(n)
        ok(not sem_bloco and len(blocos) == 1, 'a função de travar é uma só, igual em toda tela com lista suspensa (%d versões, %d sem)' % (len(blocos), len(sem_bloco)))
        bloco = list(blocos)[0] if blocos else ''
        ok(all(s in bloco for s in ('.dropdown-select-menu.open', '.date-pop.open', '.sugestoes.open', '.pdv-sugestoes')), 'a função olha os quatro seletores: menu, calendário e as duas sugestões')
        ok(not sem_contain, 'toda lista de sugestão (.sugestoes e .pdv-sugestoes) tem overscroll-behavior:contain%s' % ((' — falta em ' + ', '.join(sorted(set(sem_contain))[:3])) if sem_contain else ''))

    # ============================================================ [5] botoes de fechar e remover
    if secao(5, 'Os botoes de fechar e remover usam .btn-icone-linha'):
        velhas = ['remove-contato-btn', 'pdv-icone-btn', 'crm-icone', 'item-remover', 'remover-linha']
        sobra = {}
        for n in nomes:
            t = texto(n)
            for v in velhas:
                if v in t: sobra.setdefault(v, []).append(n)
        ok(not sobra, 'nenhuma tela usa mais as classes antigas (.remove-contato-btn, .pdv-icone-btn, .crm-icone, .item-remover, .remover-linha)%s' % ((' — ' + str({k: v[:2] for k, v in sobra.items()})) if sobra else ''))
        for arq in ('pagina-cadastros-clientes-detalhe.html', 'pagina-cadastros-fornecedores-detalhe.html', 'pagina-cadastros-lojas-desk-detalhe.html', 'pagina-cadastros-produtos-detalhe.html',
                    'pagina-molde-referencia.html', 'pagina-vendas-pdv.html', 'pagina-vendas-crm-detalhe.html'):
            t = texto(arq)
            ok('.btn-icone-linha { display:inline-flex;' in t and '.btn-icone-linha.perigo:hover' in t and '.btn-icone-linha:focus-visible' in t, '%s: tem o CSS do botão de ícone (28x28, hover, perigo, foco visível)' % arq)
        # a tag de cada botao tem aria-label e title
        for arq in ('pagina-cadastros-clientes-detalhe.html', 'pagina-cadastros-fornecedores-detalhe.html', 'pagina-cadastros-lojas-desk-detalhe.html', 'pagina-cadastros-produtos-detalhe.html',
                    'pagina-molde-referencia.html', 'pagina-vendas-pdv.html', 'pagina-vendas-crm-detalhe.html', 'pagina-estoque-transferencia-nova.html', 'pagina-financas-comissoes-detalhe.html'):
            tags = re.findall(r'<button[^>]*class="btn-icone-linha[^"]*"[^>]*>', texto(arq))
            falta = [x[:80] for x in tags if 'aria-label=' not in x or 'title=' not in x]
            ok(tags and not falta, '%s: os %d botões de ícone têm aria-label e title%s' % (arq, len(tags), (' — sem: ' + falta[0]) if falta else ''))

        def remove(arq, q, sel, ver, rotulo, antes=None):
            abre(arq, q)
            if antes: antes()
            n0 = pg.locator(sel).count()
            ok(n0 >= 1 and pg.evaluate("[...document.querySelectorAll('%s')].every(e => e.tagName === 'BUTTON' && !!e.getAttribute('aria-label') && e.classList.contains('perigo'))" % sel),
               '%s: %d botão(ões) de remover, com .btn-icone-linha.perigo e aria-label' % (rotulo, n0))
            tam = pg.evaluate("(() => { const c = getComputedStyle(document.querySelector('%s')); return [c.width, c.height]; })()" % sel)   # o medido, mesmo em aba escondida
            ok(tam == ['28px', '28px'], '%s: o botão tem 28x28 (%s)' % (rotulo, tam))
            v0 = pg.evaluate(ver)
            pg.evaluate("document.querySelector('%s').click()" % sel); pg.wait_for_timeout(250)
            v1 = pg.evaluate(ver)
            ok(v1 == v0 - 1, '%s: clicar remove a linha, como antes (%s -> %s)' % (rotulo, v0, v1))
            sem_erro(rotulo)

        remove('pagina-cadastros-clientes-detalhe.html', '', '#tabelaContatos .btn-icone-linha.perigo', 'CONTATOS.length', 'Clientes (contatos)')
        remove('pagina-cadastros-clientes-detalhe.html', '', '#listaAnexos .btn-icone-linha.perigo', 'ANEXOS.length', 'Clientes (anexos)')
        remove('pagina-cadastros-fornecedores-detalhe.html', '', '#tabelaContatos .btn-icone-linha.perigo', 'CONTATOS.length', 'Fornecedores (contatos)')
        remove('pagina-cadastros-lojas-desk-detalhe.html', '', '#listaContatos .btn-icone-linha.perigo', 'CONTATOS.length', 'Lojas Desk (contatos)',
               antes=lambda: (pg.evaluate("document.getElementById('btnAdicionarContato').click()"), pg.wait_for_timeout(250)))
        remove('pagina-cadastros-produtos-detalhe.html', '', '#tabelaFornecedoresProduto .btn-icone-linha.perigo', 'fornecedoresProduto.length', 'Produtos (fornecedores)',
               antes=lambda: (pg.evaluate("document.getElementById('btnAddFornecedor').click()"), pg.wait_for_timeout(250)))
        # CRM: o lapis da acao pendente e o da proposta abrem o painel; a classe antiga nao existe mais
        abre('pagina-vendas-crm-detalhe.html', '?id=1')
        ne = pg.locator('#acoesPendentes button.btn-icone-linha[data-editar-acao][aria-label="Editar ação"]').count()
        ok(ne >= 1, 'CRM: a ação pendente tem o lápis em .btn-icone-linha com aria-label (%d)' % ne)
        pg.evaluate("document.querySelector('#acoesPendentes [data-editar-acao]').click()"); pg.wait_for_timeout(350)
        ok(pg.evaluate("[...document.querySelectorAll('.event-drawer')].some(d => d.classList.contains('open'))"), 'CRM: o lápis abre o painel da ação (o clique faz o que fazia)')
        sem_erro('CRM')
        crm = texto('pagina-vendas-crm-detalhe.html')
        ok('class="btn-icone-linha perigo" data-lt-excluir=' in crm, 'CRM: o excluir da linha do tempo é .btn-icone-linha.perigo (vermelho no hover)')
        pdv = texto('pagina-vendas-pdv.html')
        ok('class="btn-icone-linha perigo" data-remover=' in pdv and 'class="btn-icone-linha perigo" data-receb-remover=' in pdv, 'PDV: o remover do item e o do recebimento são .btn-icone-linha.perigo')

    b.close()

print('\n%d asserções · FALHAS: %d' % (total[0], len(falhas)))
for f in falhas:
    print(' - ' + f)
raise SystemExit(1 if falhas else 0)
