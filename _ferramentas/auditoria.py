import re, sys, os, subprocess, collections, tempfile

# ---------------------------------------------------------------- utilitarios
# Quatro checagens erravam por olhar o texto cru. Elas agora olham o texto
# LIMPO, ou perguntam ao proprio arquivo se aquilo tem guarda. Auditoria que
# grita a toa e auditoria que ninguem le.

def sem_comentarios(txt):
    """Tira comentario de HTML, de bloco e de linha. Usado por quem procura
    marcacao de verdade — o texto `select` aparece dentro do comentario que
    descreve o dropdown customizado, e isso nunca foi um select nativo."""
    t = re.sub(r'<!--.*?-->', '', txt, flags=re.S)
    t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
    t = re.sub(r'(?m)^\s*//.*$', '', t)
    return t

def tem_guarda(txt, ident):
    """A busca por `ident` esta protegida? Conta como guarda tanto o
    `if (!x) return;` quanto o `if (x)`, o `x &&` e o `?.` logo apos a
    propria chamada. Sem isto o script acusava `menuMaisAcoes` em 13 telas
    onde a linha seguinte e exatamente `if (!raiz) return;`."""
    if re.search(r"getElementById\('" + re.escape(ident) + r"'\)\s*\?\.", txt):
        return True
    for m in re.finditer(r"(?:const|let|var)\s+(\w+)\s*=\s*document\.getElementById\('" + re.escape(ident) + r"'\)", txt):
        v = m.group(1)
        trecho = txt[m.end(): m.end() + 900]
        if re.search(r'if\s*\(\s*!' + v + r'\s*\)', trecho): return True
        if re.search(r'if\s*\(\s*' + v + r'\s*\)', trecho): return True
        if re.search(r'\b' + v + r'\s*&&', trecho): return True
        if re.search(r'\b' + v + r'\s*\?\.', trecho): return True
    return False

def ids_construidos_por_js(txt):
    """Ids que nascem de innerHTML. Uma funcao recebe o id e monta a marcacao
    (`id="' + id + '"`); `getElementById` acha em tempo de execucao. Acusar
    isto e confundir "nao esta escrito no arquivo" com "nao existe" — era o
    caso dos seis dropdowns de periodo em Metas."""
    criados = set()
    for m in re.finditer(r'function\s+(\w+)\s*\(\s*(\w+)', txt):
        nome, prim = m.group(1), m.group(2)
        i = txt.find('{', m.end())
        if i < 0: continue
        d = 0; j = i
        while j < len(txt):
            if txt[j] == '{': d += 1
            elif txt[j] == '}':
                d -= 1
                if d == 0: break
            j += 1
        corpo = txt[i:j]
        if re.search(r'id="\'\s*\+\s*' + prim + r'\b', corpo) or re.search(r'id="\$\{' + prim + r'\}', corpo):
            for c2 in re.finditer(re.escape(nome) + r"\(\s*'([^']+)'", txt):
                criados.add(c2.group(1))
    return criados

def classes_que_estilizam_checkbox(txt):
    """Classes do PAI que o CSS do proprio arquivo usa para estilizar o
    checkbox (ex.: `.dropdown-multi-item input[type="checkbox"]`). Checkbox
    dentro de um desses nao precisa carregar `.item-checkbox` no atributo."""
    css = '\n'.join(re.findall(r'<style[^>]*>(.*?)</style>', txt, re.S))
    fora = set()
    for sel in re.findall(r'([^{}]+)\{', css):
        if 'input[type="checkbox"]' in sel or "input[type='checkbox']" in sel:
            fora.update(re.findall(r'\.([A-Za-z0-9_-]+)', sel))
    return fora


def texto_de_modal(txt):
    """Trechos passados a avisar()/confirmarAcao()/abrirModalConfirmacao().

    Todos tres caem em `confirmModalTexto.textContent`. Tag escrita ali nao
    vira negrito: vira `</b>` na cara do usuario. Ja aconteceu duas vezes,
    entao virou verificacao em vez de lembrete."""
    achados = []
    for chamada in ('avisar(', 'confirmarAcao(', 'abrirModalConfirmacao('):
        i = 0
        while True:
            i = txt.find(chamada, i)
            if i < 0: break
            j = i + len(chamada); nivel = 1; aspas = None
            while j < len(txt) and nivel:
                c = txt[j]
                if aspas:
                    if c == '\\': j += 1
                    elif c == aspas: aspas = None
                elif c in '"\'`': aspas = c
                elif c == '(': nivel += 1
                elif c == ')': nivel -= 1
                j += 1
            achados.append((chamada, txt[i:j]))
            i = j
    return achados

def audita(caminho):
    nome = os.path.basename(caminho)
    txt = open(caminho, encoding='utf-8').read()
    limpo = sem_comentarios(txt)
    probs = []

    # 1A estrutura
    if txt.count('<body') != 1: probs.append('1A <body ocorre %d vez(es)' % txt.count('<body'))
    if txt.count('</html>') != 1: probs.append('1A </html> ausente/duplicado')
    ab = len(re.findall(r'<div\b', txt)); fe = txt.count('</div>')
    if ab != fe: probs.append('1B divs: %d abertas x %d fechadas' % (ab, fe))
    if txt.count('<script') != txt.count('</script>'): probs.append('1B script desbalanceado')
    if txt.count('<style') != txt.count('</style>'): probs.append('1B style desbalanceado')

    # 2 ids duplicados
    ids = re.findall(r'\sid="([^"]+)"', txt)
    dup = [k for k, v in collections.Counter(ids).items() if v > 1]
    if dup: probs.append('2 ids duplicados: ' + ', '.join(dup))

    # 3 getElementById sem id no HTML (ignora ids criados por innerHTML)
    usados = set(re.findall(r"getElementById\('([^']+)'\)", txt))
    criados = set(ids) | set(re.findall(r"id=\\?'?\"?chk", txt))
    dinamicos = set(re.findall(r"id=\"' \+ ", txt))
    faltando = sorted(u for u in usados if u not in set(ids) and not u.startswith('chk'))
    # Busca guardada (`if (!x) return;`, `if (x)`, `x &&`, `?.`) nao e defeito:
    # a tela previu a ausencia. Antes isto era uma lista de dois ids na mao.
    faltando = [u for u in faltando if not tem_guarda(txt, u)]
    faltando = [u for u in faltando if u not in ids_construidos_por_js(txt)]
    if faltando: probs.append('3 getElementById sem elemento: ' + ', '.join(faltando))

    # 4 select nativo e checkbox sem classe do design system
    if re.search(r'<select\b', limpo): probs.append('4 <select> nativo')
    pais_ok = classes_que_estilizam_checkbox(txt)
    for m in re.finditer(r'<input[^>]*type="checkbox"[^>]*>', limpo):
        tag = m.group(0)
        if 'item-checkbox' in tag or 'checkbox-todos' in tag:
            continue
        # o pai estiliza? olha as classes das tags abertas logo antes
        volta = limpo[max(0, m.start() - 400): m.start()]
        herdadas = set(x for cl in re.findall(r'class="([^"]+)"', volta) for x in cl.split())
        if herdadas & pais_ok:
            continue
        probs.append('4 checkbox sem classe do DS: ' + tag[:70])

    # 10 tag escrita dentro de texto de modal (o modal usa textContent)
    for chamada, trecho in texto_de_modal(limpo):
        # so o argumento de TEXTO interessa; a funcao executora vem depois
        corte = trecho.split('() =>')[0].split('function ()')[0]
        tags = set(re.findall(r'</?(?:b|i|u|strong|em|br|span|div|p)\b[^>]*>', corte))
        if tags:
            probs.append('10 tag literal em texto de modal (%s): %s'
                         % (chamada.rstrip('('), ', '.join(sorted(tags))[:60]))

    # 11 item de menu repetido dentro do mesmo flyout
    # Clonar uma tela e renomear em bloco ja transformou o item "Contas a Pagar"
    # em um segundo "Contas a Receber": o menu ficou com o mesmo nome duas vezes
    # e um modulo inteiro sumiu dele. Link quebrado a auditoria oficial pega;
    # item DUPLICADO, nao — os dois apontavam para arquivo existente.
    for fly in re.finditer(r'id="(flyout-[a-z-]+)"(.*?)(?=<div class="flyout-col"|<div class="flyout"|$)', limpo, re.S):
        nome_fly, corpo = fly.group(1), fly.group(2)[:6000]
        rotulos = re.findall(r'class="flyout-item"[^>]*data-label="([^"]+)"', corpo)
        repetidos = [k for k, v in collections.Counter(rotulos).items() if v > 1]
        if repetidos:
            probs.append('11 item de menu repetido em %s: %s' % (nome_fly, ', '.join(repetidos)))

    # 12 a folha de confirmacao executa ANTES de fechar
    # O botao Confirmar chamava o callback e so entao fechava. Callback que
    # termina com `avisar(...)` abria a folha e o fechamento seguinte a derrubava
    # na mesma linha: a explicacao do que acabou de acontecer era escrita e
    # apagada antes de alguem ler. Nenhum teste pegava porque o TEXTO estava la
    # — so a folha e que nao estava aberta. Oito telas; o funil do Pedido de
    # Venda era uma delas.
    if re.search(r'if \(acaoConfirmada\) acaoConfirmada\(\);\s*\n?\s*fecharModalConfirmacao\(\);', limpo):
        probs.append('12 a folha de confirmacao executa antes de fechar: aviso dentro do callback nao aparece')

    # 5 fontes
    fontes = set(re.findall(r"font-family:\s*'([^']+)'", txt))
    ruins = fontes - {'Nunito'}
    if ruins: probs.append('5 fonte fora do padrao: ' + ', '.join(ruins))

    # 6 sintaxe JS
    for i, m in enumerate(re.finditer(r'<script[^>]*>(.*?)</script>', txt, re.S)):
        js = m.group(1)
        f = os.path.join(tempfile.gettempdir(), '_aud_%s_%d.js' % (nome.replace('.', '_'), i))
        open(f, 'w', encoding='utf-8').write(js)
        r = subprocess.run(['node', '--check', f], capture_output=True, text=True)
        if r.returncode != 0:
            probs.append('6 erro de sintaxe no script %d: %s' % (i, r.stderr.strip().splitlines()[-3:]))

    # 7 chaves de senha usadas x catalogo
    chaves_uso = set(re.findall(r"(?:exigeSenha|armarSenhaModal|confirmarAcao)\('([A-Za-z]+)'", txt))
    bases = set(re.findall(r"\{ base:'([A-Za-z]+)'", txt))
    espec = set(re.findall(r"\{ chave:'([A-Za-z]+)'", txt))
    sufixos = ['Criar', 'Editar', 'Exclui']
    catalogo = set(espec)
    for b in bases:
        for s in sufixos: catalogo.add(b + s)
    orfas = sorted(k for k in chaves_uso if k not in catalogo)
    if orfas: probs.append('7 chave fora do catalogo: ' + ', '.join(orfas))

    # 8 localStorage
    for k in set(re.findall(r"localStorage\.\w+Item\(\"([^\"]+)\"|localStorage\.\w+Item\('([^']+)'", txt)):
        pass
    # Sao CINCO os depositos compartilhados, e so cinco (o comentario dizia
    # "tres" e ja listava quatro — a lista e que manda):
    #   deskParametros  - a configuracao do sistema
    #   deskLog         - o registro de atividades
    #   deskCaixaExtras - movimentos que uma tela grava e o Caixa le (baixa de contas)
    #   deskAvisos      - avisos que uma tela publica e a Agenda le (renovacao)
    #   deskNomes       - o dicionario de rotulos das listas FECHADAS (08/out).
    #                     Chave e do codigo e nao muda; rotulo e de quem usa o
    #                     sistema e se edita em Configuracoes > Nomes do sistema.
    #   deskMinMax        - minimo e maximo alterados em Necessidades de Compra; o
    #                       Controle de Estoques le, para o aviso das duas telas valer
    #                       pelo mesmo numero (10/out).
    #   deskOrdensGeradas - ordens criadas em Necessidades de Compra; Ordens de Compra
    #                       le, e devolve quando a ordem e excluida ou cancelada (10/out).
    # Os dois de cima sao deposito compartilhado no mesmo sentido dos cinco: uma tela
    # grava e outra le. O estado proprio do PDV, do CRM e de Tratamento de Perdas tambem
    # esta na lista. A lista e que manda.
    # Qualquer outra chave e tela guardando estado por conta propria: erro.
    OK_LS = {'deskParametros', 'deskLog', 'deskCaixaExtras', 'deskAvisos', 'deskNomes', 'deskPdv', 'deskCrm', 'deskBloqueados', 'deskBloqueiosEntrada',
             'deskMinMax', 'deskOrdensGeradas',
             'deskMotivosPerda',   # 13/out: o cadastro de motivos de perda, que a baixa de Tratamento de Perdas le
             'deskCondicoesPagamento',   # 24/nov: o cadastro de Condicoes de pagamento (em quantos dias vence cada parcela): a tela de Configuracoes grava; a nota de entrada, a ordem de compra, o PDV e os cadastros leem
             'deskTransferencias',   # 12/out: o que a conferencia da chegada apurou da transferencia; a lista, a fila e a contagem leem
             'deskSeparacao',   # 10/out: o que a ficha da Separacao fez com o pedido (concluiu, guardou, devolveu); a fila le
             # 14/out: Comissoes Afiliados. Aprovar, recusar, incluir e suspender afiliado; ajustar comissao; lancar
             # credito ou debito; e o pagamento, que Contas a Pagar le para fazer nascer a conta.
             'deskAfiliados', 'deskComissoesAjustes', 'deskComissoesLanc', 'deskComissoesPagas',
             'deskComissoesExemplo',   # 19/out: marca de que os tres pagamentos de exemplo ja nasceram neste navegador
             'deskValesCompra',   # 19/out: Vale-compra. Os vales (saldo do cliente por loja): a lista inclui, a pagina do vale cancela e reativa, e o cadastro do cliente le
             'deskValesCompraExemplo',   # 19/out: marca de que os cinco vales de exemplo ja nasceram neste navegador
             'deskGateways',   # 20/out: Gateways de Pagamento. Os gateways (tipo, lojas, condicoes comerciais dos cartoes, chave da API): a pagina grava, a lista le, e Contas financeiras le para mostrar a conta de cada um
             'deskGatewaysExemplo',   # 20/out: marca de que os tres gateways de exemplo ja nasceram neste navegador
             'deskDevolucoes',   # 20/out: a devolucao inteira, por id, gravada pelo detalhe a cada acao; a lista le (a gravada vence a de exemplo)
             'deskEmbalagens',   # 30/out: o cadastro de Embalagens (com custo e insumo): a tela de Embalagens grava; a Separacao e a Conferencia de Saida leem
             'deskEmbalagensPedido',   # 30/out: a embalagem de cada pedido (rascunho, separada, confirmada, com o custo do dia): a Separacao e a Conferencia gravam; Custos e a pagina do pedido leem
             'deskMovEmbalagens',   # 20/nov: os movimentos das embalagens (entrada, baixa no pedido, acerto, contagem): Embalagens, a Conferencia de Saida e (pacote 2) a nota e o Inventario gravam; a Movimentacao de Estoque le
             'deskEmbalagensSeq',   # 20/nov: o ultimo numero de embalagem dado (EMB-015 = 15): o cadastro guarda para nunca reaproveitar um codigo
             'deskNotasLancadas',   # 20/nov: as notas de entrada ja lancadas (a chave e o CNPJ do fornecedor + a serie + o numero): a nota nao entra duas vezes; so a Entrada de Notas (detalhe) grava e le
             'deskCustoProduto',   # 16/nov: as linhas da aba Custos da ficha, por id do produto: a ficha grava; o PDV e o Pedido leem para o preco minimo
             'deskCalculoPreco',   # 30/out: o calculo da calculadora de preco, por id do produto (preco, margem, parcelas, caixa...): so Cadastros > Produtos (a ficha) grava e le
             'deskUsuarios',   # 10/nov: Usuarios do sistema. A pagina do usuario e a lista gravam; a pagina do perfil, Vendedores (o usuario vinculado) e as outras telas de Usuarios e Perfis leem
             'deskPerfis',   # 10/nov: os perfis de usuario (menos o Owner, que nao se edita e volta sempre de fabrica): a pagina do perfil e a lista gravam; os usuarios leem
             'deskClientesGravados',   # 28/nov: o cliente novo e as edicoes (com o codigo da loja e o contador de codigos, que so sobe): a pagina do cliente, o PDV e o Pedido de Venda gravam; a lista de Clientes le e apaga
             'deskFornecedoresGravados',   # 11/dez: o fornecedor novo e as edicoes dos exemplos: so a pagina do fornecedor grava; a lista de Fornecedores le
             'deskNomesChave',   # 28/nov: o nomeChave (nome em MAIUSCULAS, sem acento) do vendedor e do fornecedor gravados: so as duas paginas de detalhe gravam
             'deskSaques'}   # 15/out: a decisao sobre o saque que o cliente afiliado pede na vitrine (aprovado ou recusado)
    chaves_ls = set(x for t in re.findall(r"localStorage\.\w+Item\(['\"]([^'\"]+)['\"]", txt) for x in [t])
    # A chave tambem pode estar numa constante (CHAVE_ORDENS = 'deskOrdensGeradas'): ate 10/out so a
    # chave escrita direto na chamada era vista, e a de constante passava sem registro.
    chaves_ls |= set(re.findall(r"const CHAVE\w* = '(desk[A-Za-z]+)'", txt))
    # E num ajudante (lerLocal / gravarLocal, de Comissoes Afiliados): ate 15/out ele tambem passava sem registro.
    chaves_ls |= set(re.findall(r"(?:lerLocal|gravarLocal)\('(desk[A-Za-z]+)'", txt))
    if chaves_ls - OK_LS:
        probs.append('8 chave de localStorage inesperada: ' + ', '.join(chaves_ls - OK_LS))

    # 11 id repetido numa lista de exemplo (10/out/2026). Na Conferencia de Entrada duas notas
    # tinham o mesmo id, e clicar numa abria o painel da outra: quem busca por id acha a primeira.
    for m in re.finditer(r'\n  (?:const|let) ([A-Z_]{3,}) = \[\n(.*?)\n  \];', txt, re.S):
        ids = re.findall(r'^\s*\{ id: *(\d+),', m.group(2), re.M)
        rep = sorted(set(i for i in ids if ids.count(i) > 1), key=int)
        if rep: probs.append('11 id repetido em %s: %s' % (m.group(1), ', '.join(rep)))

    # 12 a tela cita a ferramenta de construcao que saiu de todos os projetos em 10/out/2026. O usuario
    # pediu para apagar toda mencao: vale para o texto que ele le e para comentario de codigo. A
    # palavra fica montada aqui, e so aqui, para a propria auditoria nao ser uma mencao.
    proibida = len(re.findall('lov' + 'able', txt, re.I))
    if proibida: probs.append('12 a tela cita a ferramenta que saiu do projeto: %d vez(es)' % proibida)

    # 13 campo em reais ou de peso sem a mascara de digitacao (02/nov/2026, itens 6 e 17 da revisao geral). Tela nova copia o
    # campo que estiver mais perto: se ele nasce sem data-mascara, o usuario digita "2" e ve "2" onde as outras telas dao 0,02.
    # Reprova <input> com placeholder="0,00", ou "(R$)" / "(kg)" no placeholder ou no rotulo logo acima, sem data-mascara.
    # Porcentagem com placeholder 0,00 declara data-sem-mascara; campo readonly/disabled nao e digitado e fica fora.
    sem_mascara = []
    for m in re.finditer(r'<input\b', txt):
        tag = txt[m.start():txt.find('>', m.start())]
        if re.search(r'type="(checkbox|radio|date|file|hidden|time|password|email|number|color|range)"', tag): continue
        if 'data-mascara=' in tag or 'data-sem-mascara=' in tag: continue
        if re.search(r'\s(readonly|disabled)\b', tag): continue
        ph = re.search(r'placeholder="([^"]*)"', tag)
        dica = ph is not None and (ph.group(1) == '0,00' or '(R$)' in ph.group(1) or '(kg)' in ph.group(1))
        if not dica:
            ant = txt[max(0, m.start() - 300):m.start()]
            i = ant.rfind('</label>')
            if i >= 0 and '<input' not in ant[i:]:
                rot = re.sub(r'<[^>]+>', '', ant[ant.rfind('<label', 0, i):i])
                dica = '(R$)' in rot or '(kg)' in rot
        if dica:
            ide = re.search(r'\s(?:id|data-[a-z-]+)="([^"]+)"', tag)
            sem_mascara.append(ide.group(1) if ide else tag[:40])
    if sem_mascara: probs.append('13 campo de reais ou de peso sem data-mascara: ' + ', '.join(sem_mascara[:6]))

    # 14 a data escrita em minusculo (26/nov/2026, revisao geral). O usuario pediu o formato em maiusculas em todo campo e mensagem:
    # DD/MM/AAAA. Olha o texto sem comentario, entao placeholder, dica e mensagem de erro entram, e a explicacao no codigo nao.
    if 'dd/mm/aaaa' in limpo: probs.append('14 data escrita "dd/mm/aaaa" em minusculo: use DD/MM/AAAA (%d vez(es))' % limpo.count('dd/mm/aaaa'))

    # 15 dia bloqueado do calendario com risco no meio (26/nov/2026): ele fica so apagado e sem clique, nunca riscado.
    for m in re.finditer(r'\.date-dia\.off\s*\{[^}]*\}', limpo):
        if 'line-through' in m.group(0): probs.append('15 .date-dia.off com text-decoration:line-through: o dia bloqueado fica so apagado')

    # 16 acao de linha em texto solto (26/nov/2026): "editar" e "remover" escritos num span/div/a. Acao de linha de tabela e botao de
    # icone (.btn-icone-linha, com title e aria-label). Pega o span que carrega item-remover, remover-linha ou data-editar.
    # Ampliada em 28/nov/2026: tambem o span com data-ajustar, data-remover, data-reprog-pg ou data-cancelar-pg (as acoes de texto das Comissoes)
    # e o botao de texto .btn-mini com data-acao="editar" ou "remover" (Transferencia de estoque).
    soltas = re.findall(r'<(?:span|div|a)\b[^>]*(?:\bitem-remover\b|\bremover-linha\b|\bdata-(?:editar|remover|ajustar|reprog-pg|cancelar-pg)=)[^>]*>', limpo)
    soltas += re.findall(r'<button\b[^>]*\bclass="btn-mini"[^>]*\bdata-acao="(?:editar|remover)"[^>]*>', limpo)
    if soltas: probs.append('16 acao de linha em texto solto (%d): troque por <button class="btn-icone-linha"> com title e aria-label' % len(soltas))

    # 9 botoes/links com id e sem listener
    with_id = set(re.findall(r'<(?:button|div|a)[^>]*\sid="(btn[^"]+|link[^"]+)"', limpo))
    # Link com destino real NAVEGA: nao precisa de listener nenhum. Antes o
    # script acusava seis `a href` como "controle mudo".
    navegam = set()
    for m in re.finditer(r'<a\b[^>]*>', limpo):
        tag = m.group(0)
        mid = re.search(r'\sid="([^"]+)"', tag)
        href = re.search(r'\shref="([^"]*)"', tag)
        if mid and href and href.group(1) not in ('', '#') and not href.group(1).startswith('javascript:'):
            navegam.add(mid.group(1))
    sem_acao = [i for i in with_id
                if i not in navegam
                and ("getElementById('" + i + "')") not in txt
                and ('querySelector' not in txt or ("#" + i) not in txt)]
    if sem_acao: probs.append('9 controle sem acao: ' + ', '.join(sorted(sem_acao)))

    return nome, probs

# O molde consolidado sao DOIS documentos no mesmo arquivo, de proposito: a
# listagem que executa e o Produtos-detalhe anexado como referencia. Dois
# `body`, um `/html` e ids repetidos sao o esperado ali — e so ali. Marcado
# como EXCECAO em vez de silenciado: o problema continua visivel, sem contar
# como falha e sem poluir o resultado das outras 52.
EXCECOES = {
    # O molde tem DOIS documentos no mesmo arquivo, entao tem dois menus — e por
    # isso todo rotulo de menu aparece duas vezes nele, de proposito.
    'pagina-molde-referencia.html': ('1A ', '2 ids duplicados', '11 item de menu repetido'),
}

falhas = 0
for c in sys.argv[1:]:
    nome, probs = audita(c)
    previstos = EXCECOES.get(nome, ())
    reais = [x for x in probs if not any(x.startswith(e) for e in previstos)]
    excecoes = [x for x in probs if x not in reais]
    if reais:
        falhas += 1
        print('FALHA ' + nome)
    elif excecoes:
        print('EXCECAO ' + nome + ' (dois documentos no mesmo arquivo — previsto)')
    else:
        print('OK    ' + nome)
    for p in reais: print('      - ' + p)
    for p in excecoes: print('      ~ (previsto) ' + p[:90])

# O veredito sai SEMPRE, com um arquivo ou com cinquenta, e o codigo de saida
# acompanha. Antes a linha de resumo so aparecia com 2+ arquivos: o `selo.py`,
# que le essa linha, dava a auditoria por reprovada numa rodada de um arquivo so
# — ferramenta limpa, veredito ilegivel. Quem julga precisa de resposta em
# TODA chamada, nao so na chamada grande.
print('\n%d arquivo(s) com falha real, de %d' % (falhas, len(sys.argv) - 1))
sys.exit(1 if falhas else 0)
