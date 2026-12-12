# Histórico do ERP Desk Company

*Criado em 19/out/2026, quando o PROGRESSO.md foi dividido em dois (pedido do usuário, para cada sessão ler menos na largada).*

Este arquivo guarda **tudo o que o PROGRESSO.md dizia até 19/out/2026**, sem cortar nada: cada entrega e as rodadas de
teste dela, o balanço de 15/out, o que é dado de exemplo e o que ficou de fora de propósito. O estado de hoje (onde
paramos, a fila e o que espera decisão) fica no `PROGRESSO.md`. **Daqui em diante, quando uma entrega sai do topo do
PROGRESSO, o texto dela vem para cá**, no começo de "Entregas, da mais nova para a mais velha". O detalhe técnico de cada
entrega continua no §14 do design system, e o código no `git log`.

## Entregas, da mais nova para a mais velha

### O fornecedor cadastrado fica salvo (11/dez/2026) — testado e aprovado pelo usuário em 12/dez (commit 95f12f7)

Achado no teste de 04/dez: "Incluir fornecedor" voltava para a lista sem o fornecedor, e a edição também não ficava. Agora a lista e a página do fornecedor guardam (chave `deskFornecedoresGravados`): o novo aparece na lista e na busca, com o código `FOR-nnnn` gerado sozinho se o campo estiver vazio, e reabrir mostra tudo (nome fantasia, CEP, observações, regime, comprador, condição). Ficam de fora, de propósito: as pessoas de contato, os anexos e os produtos fornecidos, e as outras telas que escolhem fornecedor (Ordem de Compra, Entrada de Notas, Contas a Pagar e a ficha do Produto). Detalhe no §14.129, suíte `teste_fornecedor_gravado.py` (57 asserções).

Para testar: abra `http://localhost:3000/cadastros/pagina-cadastros-fornecedores.html`, clique em "Incluir fornecedor", preencha (razão social, CNPJ, nome fantasia, observações...) e clique em "Salvar alterações": o fornecedor deve aparecer na lista (procure pelo nome na busca). Clique nele, abra "Ver cadastro completo" e confira que os campos voltaram; edite um fornecedor de exemplo (por exemplo `http://localhost:3000/cadastros/pagina-cadastros-fornecedores-detalhe.html?id=2&editar=1`), salve e confira que a lista não ganhou uma linha repetida.

### Os clientes cadastrados em todas as telas (01/dez/2026) — testado e aprovado pelo usuário em 04/dez (commit 7eb9228)

Pedido dele: "pode fazer ajuste onde ainda não mostra os clientes que cadastramos". Agora o cliente que ele cadastra aparece (por nome, CPF/CNPJ, e-mail ou código) em: Vale-compra (Incluir vale), Contas a Receber (conta nova), lançamento do Caixa, CRM (Incluir e Editar assunto), CRM detalhe (Editar assunto) e Comissões (Incluir afiliado); e a Devolução passa a aceitar vale para quem ele cadastrou (acha o cliente pelo CPF). Todas usam o mesmo campo de busca, com o código do cliente na linha para distinguir dois com o mesmo nome. **Regra que fica: cliente se identifica pelo id, e nunca pelo nome.** Entrou também uma correção que envolve dinheiro: no Pedido, o vale era achado pelo nome do cliente, e com dois clientes de mesmo nome o pedido de um gastava o vale do outro; agora o vale é sempre do cliente que está escolhido na lista. Os exemplos das telas não mudaram. Detalhe técnico no §14.128; a suíte nova é `teste_clientes_telas.py` (322 asserções, 18 defeitos plantados). **Achado na revisão:** num pedido que já usava vale, trocar o cliente (ou a loja) mantinha o vale do cliente anterior pagando o pedido; agora o vale volta para o dono ao salvar, e o quadro avisa. E "Cadastrar … como cliente novo" não fazia nada com um cliente já escolhido.

**Roteiro de teste (cada passo é uma tela; antes, cadastre em Cadastros → Clientes um cliente novo, por exemplo "Roberta Teste", sem CPF, com e-mail):**
- Vale-compra: [http://localhost:3000/financas/pagina-financas-vale-compra.html](http://localhost:3000/financas/pagina-financas-vale-compra.html). Clique em "Incluir vale" e digite "roberta" no campo Cliente: ela aparece. Escolha, ponha a loja, o valor e o motivo, e confirme. O vale aparece na lista com "sem CPF/CNPJ".
- Contas a Receber: [http://localhost:3000/financas/pagina-financas-contas-receber-detalhe.html](http://localhost:3000/financas/pagina-financas-contas-receber-detalhe.html). No campo Cliente, digite "roberta": ela aparece. Digite "consumidor": o Consumidor Final aparece. Digite "Dist. Nordeste": acha pela fantasia.
- Caixa: [http://localhost:3000/financas/pagina-financas-caixa-lancamento.html](http://localhost:3000/financas/pagina-financas-caixa-lancamento.html). No campo "Cliente ou fornecedor", digite "roberta" (ela aparece, com o código do cadastro) e "prime" (aparece como fornecedor).
- CRM: [http://localhost:3000/vendas/pagina-vendas-crm.html](http://localhost:3000/vendas/pagina-vendas-crm.html). "Incluir assunto" e digite "roberta". Salve e volte à lista: o assunto dela aparece, com o nome dela.
- CRM, página do assunto: [http://localhost:3000/vendas/pagina-vendas-crm-detalhe.html?id=1](http://localhost:3000/vendas/pagina-vendas-crm-detalhe.html?id=1). "Mais ações" → "Editar assunto", e troque o cliente digitando "roberta".
- Comissões: [http://localhost:3000/financas/pagina-financas-comissoes.html](http://localhost:3000/financas/pagina-financas-comissoes.html). "Mais ações" → "Incluir afiliado", digite "roberta": o Pix vem com o e-mail dela e as lojas aparecem.
- Devolução: [http://localhost:3000/logistica/pagina-logistica-devolucao-detalhe.html?id=2](http://localhost:3000/logistica/pagina-logistica-devolucao-detalhe.html?id=2). Esta é a venda PV-4821, da Mariana Rocha (CPF 328.114.907-55), que hoje não aceita vale. Cadastre uma cliente com esse CPF e abra de novo: a forma Vale-compra deixa de dizer que o cliente não está no cadastro.
- O teste do vale com dois clientes de mesmo nome: em Cadastros → Clientes, cadastre um segundo "Auto Peças Imperatriz Ltda", com outro CNPJ. Em [Vale-compra](http://localhost:3000/financas/pagina-financas-vale-compra.html), inclua R$ 50 para um e R$ 30 para o outro, os dois na Desk Shope (na lista, o código distingue os dois). Abra um [pedido novo](http://localhost:3000/vendas/pagina-vendas-pedidos-detalhe.html?novo=1), ponha a loja Desk Shope, digite "auto peças imperatriz" e escolha o segundo da lista: o quadro do vale deve mostrar só os R$ 30 dele. Digite o nome inteiro e escolha o primeiro: passa a mostrar os R$ 50. Salve com um valor de vale e confira na página de cada vale que o uso saiu do vale do cliente escolhido.
- Trocar o cliente de um pedido que já usa vale: depois do teste acima, sem sair do pedido, troque o cliente para outro. O quadro avisa que o valor volta para o vale de onde saiu; salve e confira na página desse vale que o saldo voltou.

### Data que não existe e a busca de cliente no Pedido e no PDV (30/nov e 01/dez/2026) — testado e aprovado pelo usuário em 01/dez (commit fe56b63)

O que mudou: (1) o campo de data não deixa mais digitar nem colar uma data que não existe (dia 32, mês 13, 31/02, 31/04, ano fora de 1900 a 2099, 29/02 de ano que não é bissexto): a tecla é recusada e aparece um aviso curto embaixo do campo dizendo o porquê; no nascimento também não passa data de amanhã em diante; ao sair do campo com a data pela metade aparece "Complete a data: DD/MM/AAAA."; (2) o campo "Cliente" do Pedido de Venda virou uma busca com lista, como a de produtos: você digita e aparecem os clientes cadastrados (os que você gravou também) por nome, CPF/CNPJ, e-mail ou código; o PDV também passou a enxergar todos os clientes. Detalhe técnico no §14.127.
- **Data impossível:** no [cliente novo](http://localhost:3000/cadastros/pagina-cadastros-clientes-detalhe.html?novo=1) (Pessoa Física), clique em "Data de nascimento" e digite `25802156`: fica `25/8`, porque o 0 do mês 80 não entra, e o resto também não, até você corrigir ("O mês vai de 01 a 12. Apague para corrigir."). Apague o `8` e digite `081996`: vira `25/08/1996`. Digite `25/13/1996` inteiro: tem que parar em `25/1`, e nunca virar outra data. Limpando o campo entre uma e outra, tente `32`, `3102` (31/02), `29022025`, `2501` seguido de `3` (ano 3...) e uma data de amanhã: cada uma é recusada com o motivo. `29022024` e a data de hoje passam. Cole `31/02/2026` sobre uma data boa: a data boa fica. Digite `2501` e saia do campo: "Complete a data: DD/MM/AAAA.".
- **Editar no meio:** com `25/12/1996`, apague o `12` (fica `25/19/96`) e digite `0` e `1`: chega em `25/01/1996`.
- **Outras telas de data:** a [Movimentação](http://localhost:3000/estoque/pagina-estoque-movimentacao.html) (filtro de datas) e a [conta a pagar nova](http://localhost:3000/financas/pagina-financas-contas-pagar-detalhe.html?novo=1) (vencimento) têm a mesma regra; ali uma data no futuro continua valendo (só o nascimento não aceita futuro). No [PDV](http://localhost:3000/vendas/pagina-vendas-pdv.html), abra o caixa, Cliente, "Cadastrar novo cliente": o aviso do nascimento aparece por cima do campo, inteiro dentro do painel.
- **Buscar o cliente no pedido:** no [pedido novo](http://localhost:3000/vendas/pagina-vendas-pedidos-detalhe.html?novo=1) digite `mar` no Cliente: aparece Marina Duarte (com código, CPF, nascimento e cidade) e, no fim, "Cadastrar “mar” como cliente novo". Use as setas e o Enter, ou clique: o nome e o CPF/CNPJ são preenchidos. Esc fecha só a lista. Teste também por CPF (`12345678900`), e-mail (`techsolutions`) e código (`DB-0000`).
- **Cliente que você cadastrou:** crie um cliente em [Clientes](http://localhost:3000/cadastros/pagina-cadastros-clientes-detalhe.html?novo=1), volte ao pedido novo e digite o nome: ele aparece. Faça o mesmo no PDV (Cliente, busca).
- **Nome igual e pessoa que já existe:** digite `Marina Duarte` e clique em "Cadastrar “Marina Duarte” como cliente novo": abre o cadastro rápido; com o nascimento `12/05/1990` o Salvar diz "Este cliente já existe, com o código DT-00001. Escolha na lista." (use um nascimento diferente para criar outra Marina). Com dois clientes de mesmo nome e sem escolher na lista, o Salvar diz "Há mais de um cliente com este nome. Escolha na lista.". Digitar o nome completo de um cliente cadastrado e sair do campo vale como escolhido.
- **Mudou de comportamento (de propósito):** o pedido novo em branco não mostra mais as contas em aberto e o aviso de atraso do cliente de exemplo (Tech Solutions); elas só aparecem quando o cliente do pedido é ele. Antes o pedido em branco herdava essas contas e podia travar o Salvar por atraso de um cliente que ninguém tinha escolhido.
- **Verificação completa (01/dez/2026):** 79 itens, 11.563 asserções, 0 falhas. `teste_oportunidades_28nov` e `teste_trilha` falhavam no começo do mês, e as telas estavam certas (a versão do 1778917 mostra o mesmo nos mesmos dias). Comissões e Contas a Pagar abrem no mês atual, que ainda tem poucos exemplos. O primeiro teste agora abre um período de 60 dias, e o segundo compara "Mostrar tudo" com todos os períodos.
- **O que ainda não mostrava os clientes gravados nesta entrega (ficou para o pacote seguinte, pedido por ele em 01/dez):** Vale-compra (Incluir vale), Contas a Receber detalhe, CRM e CRM detalhe, e a Devolução detalhe.

### Campos de data (30/nov/2026) — testado e aprovado pelo usuário em 30/nov (commit 1778917)

No teste, ele pediu para o campo não aceitar data que não existe (o exemplo foi `25/80/2156`); isso foi feito no pacote seguinte. Onde o roteiro abaixo diz que a data que não existe fica como foi digitada, vale o que era antes. O que mudou: ao digitar uma data, as barras aparecem sozinhas (`25011996` vira `25/01/1996`) em todos os campos de data do sistema; o calendário ganhou a escolha por ano e por mês (clicando no "Novembro 2026" do cabeçalho), e os campos de nascimento abrem direto nos anos; o nascimento do cadastro rápido do PDV e as duas datas dos painéis de Comissões ganharam o calendário; a Desk Flash saiu da "Loja de cadastro" do cliente (o prefixo FL continua reservado, e o cliente que você gravou nela continua abrindo). O detalhe está no §9.2 e no §14.126 do design system.
- **Digitar:** no [cliente novo](http://localhost:3000/cadastros/pagina-cadastros-clientes-detalhe.html?novo=1), escolha Pessoa Física, clique em "Data de nascimento" e digite `25011996`: vira `25/01/1996` com as barras aparecendo no caminho. Aperte Backspace até esvaziar (não trava na barra). Digite `5/1/1996` (vira `05/01/1996`) e `31022026` (a data que não existe fica como você digitou, e o Salvar reclama). Clique no meio da data e digite ou apague um número: o cursor fica onde estava.
- **Escolher:** apague o campo e clique no ícone do calendário: abre nos anos. Clique num ano, depois num mês, depois no dia: só o dia preenche o campo. No calendário dos dias, clicar em "Janeiro 1996" volta para os anos; as setinhas andam 20 anos (nos anos) ou 1 ano (nos meses). Com a data já preenchida, o calendário abre nos dias dela. Veja nos dois temas.
- **PDV:** no [PDV](http://localhost:3000/vendas/pagina-vendas-pdv.html) abra o caixa, vá em Cliente, "Cadastrar novo cliente": o nascimento agora tem o calendário (e abre nos anos). Ele aparece por cima, inteiro dentro do painel.
- **Pedido de Venda:** no [pedido novo](http://localhost:3000/vendas/pagina-vendas-pedidos-detalhe.html?novo=1) digite um cliente que não existe: o nascimento do cadastro rápido abre nos anos.
- **Outra data qualquer:** a [Movimentação](http://localhost:3000/estoque/pagina-estoque-movimentacao.html) (filtro de datas) e a [conta a pagar nova](http://localhost:3000/financas/pagina-financas-contas-pagar-detalhe.html?novo=1) (vencimento): digite sem barras e também escolha por ano e mês. O dia fora do limite fica apagado e o motivo aparece ao passar o mouse.
- **Esc em Comissões:** em [Comissões, a conta da Marina](http://localhost:3000/financas/pagina-financas-comissoes-detalhe.html?id=v1), clique em "Realizar pagamento" (no menu de ações), abra o calendário do vencimento e aperte Esc: fecha só o calendário. Aperte de novo: fecha o painel. (O erro interno que o Esc dava ali foi corrigido.)
- **Desk Flash:** no cliente novo, a "Loja de cadastro" tem só Desk Shope, Desk Brands, Desk Tech e Desk Flix. O cliente FL-00001 que você gravou ao testar (se ainda está no seu navegador) continua na [lista de Clientes](http://localhost:3000/cadastros/pagina-cadastros-clientes.html): abra e veja que mostra "Desk Flash" e salva sem trocar o código. Em [Lojas Desk](http://localhost:3000/cadastros/pagina-cadastros-lojas-desk-detalhe.html?novo=1), digite FL no prefixo: "O prefixo FL está reservado para a Desk Flash."

### Cadastro único de clientes (28/nov/2026) — testado e aprovado pelo usuário em 30/nov (commit 9c6ac8a)

Depois do commit, a data de nascimento passou de Dados Complementares para Dados Gerais, a pedido dele; essa mudança foi enviada junto com o pacote dos campos de data. No teste, ele pediu para tirar a Desk Flash da "Loja de cadastro", o que foi feito no mesmo pacote: onde o roteiro abaixo fala dela, vale o que era antes. O que mudou: o nome da pessoa se arruma sozinho ao sair do campo; CPF e CNPJ do cliente deixam de ser obrigatórios; pessoa física passa a pedir nome e sobrenome e a data de nascimento; o código do cliente sai sozinho ao salvar, com a letra da loja (DS-00009); o Desk Flix entra como loja; e os cadastros rápidos do PDV e do Pedido gravam a loja sozinhos. O detalhe está no §14.125 e a suíte é a `teste_cadastro_unico.py`. O que conferir (o servidor precisa estar de pé, `node _ferramentas/servidor.js`):
- **Os códigos novos:** na [lista de Clientes](http://localhost:3000/cadastros/pagina-cadastros-clientes.html) os 14 de exemplo agora têm a letra da loja e 5 números (DT-00001, DS-00002...). Digite "patricia" na busca: acha a "Patrícia Farias".
- **Cliente novo, pessoa física:** abra o [cadastro novo](http://localhost:3000/cadastros/pagina-cadastros-clientes-detalhe.html?novo=1), escolha Pessoa Física e digite "  joão DA   silva " no nome: ao sair do campo vira "João da Silva". Tente salvar só com "João" (pede o sobrenome) e sem data de nascimento (o campo fica em Dados Gerais, na linha do nome, no lugar do "Nome fantasia", que só a empresa tem). Sem CPF, ele salva. O campo Código diz "gerado ao salvar" e o botão "Gerar" não existe mais; depois de salvar o código aparece (DS-00009 na Desk Shope).
- **Empresa:** escolha Pessoa Jurídica, digite só a razão social (sem CNPJ e sem nascimento): salva, e "LTDA" fica como você digitou.
- **Uma loja por vez:** salve outro cliente trocando a "Loja de cadastro" para Desk Brands (DB-00004), Desk Flix (DF-00001) e Desk Flash (FL-00001). A lista tem Desk Flix e Desk Flash, e a "Matriz / Administrativo" saiu. Abra um cliente gravado, mude a loja dele e salve: o código não muda. Apague um cliente novo na lista e cadastre outro na mesma loja: o número do apagado não volta.
- **A ficha:** perto do código aparece "Códigos nas lojas: DS-00002".
- **Lojas Desk:** na [lista](http://localhost:3000/cadastros/pagina-cadastros-lojas-desk.html) o Desk Flix é a quarta loja (Assinatura digital). Abra qualquer loja: tem o "Prefixo do código de cliente" (DS, DB, DT, DF). Apague o prefixo, ou ponha o de outra loja: não salva.
- **PDV:** no [PDV](http://localhost:3000/vendas/pagina-vendas-pdv.html) abra o caixa de uma loja, vá em Cliente, "Cadastrar novo cliente": tem Tipo de pessoa, nascimento (só pessoa física) e CPF opcional. O cliente nasce na loja do caixa, com o código dela (caixa da Desk Brands: DB-...). Ele aparece na lista de Clientes.
- **Pedido de Venda:** no [pedido novo](http://localhost:3000/vendas/pagina-vendas-pedidos-detalhe.html?novo=1) escolha a Loja e digite um nome que não existe: o bloco "Dados do cliente" pede o nascimento (e o CPF é opcional). Ao salvar o pedido, o aviso diz o código do cliente criado, com a letra da loja do pedido.

### Pacote das oportunidades (28/nov/2026) — testado e aprovado pelo usuário em 28/nov (commit 4c535f8)

As cinco oportunidades que a revisão geral de 26/nov achou, mais o conserto do teste_mascara.py, que dependia da data de hoje. As cinco coisas que a revisão de 26/nov achou e deixou para ele decidir. O que conferir:

1. **Calendário das Promoções.** Abra a promoção [ativa (nº 1)](http://localhost:3000/vendas/pagina-vendas-promocoes-detalhe.html?id=1) e clique no ícone do calendário do "Termina em" e do "Começa em": não abre (o campo está travado). Depois abra a [promoção em revisão (nº 3)](http://localhost:3000/vendas/pagina-vendas-promocoes-detalhe.html?id=3): o calendário abre por cima de tudo, sem transparência, e o campo Loja não aparece por trás.
2. **Ações em botões de ícone.** Em [Comissões, conta da Marina](http://localhost:3000/financas/pagina-financas-comissoes-detalhe.html?id=v1): nas pendentes um lápis; nos lançamentos uma lixeira; nos pagamentos um calendário (reprogramar) e um círculo com barra (cancelar). Passe o mouse (aparece o nome) e clique: tudo faz o que o texto fazia. Em [Nova transferência](http://localhost:3000/estoque/pagina-estoque-transferencia-nova.html): escolha origem e destino, ponha dois produtos; cada linha tem lápis e lixeira.
3. **UN vira lista.** No [Pedido de Venda](http://localhost:3000/vendas/pagina-vendas-pedidos-detalhe.html) (clique em Editar registro), na [Ordem de Compra](http://localhost:3000/estoque/pagina-estoque-ordens-compra-detalhe.html?id=1) e na [Entrada de Notas](http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html) (Adicionar item): a UN de cada linha é uma lista com 14 opções (UN, PC, PAR, KIT, CX, FD, RL, KG, G, L, ML, M, M², M³). Escolha CX numa linha e confira que ela guarda. Linha nova começa em UN. Na Ordem de Compra e na Entrada, digite o nome de um item e escolha na sugestão: a unidade vem com o item.
4. **Calendário e sugestão também travam a rolagem.** Na [Ordem de Compra](http://localhost:3000/estoque/pagina-estoque-ordens-compra-detalhe.html?id=1) abra o calendário da "Data prevista de entrega" e gire a roda com o mouse fora dele: a página não anda. Feche (Esc): volta a andar. O mesmo ao digitar o nome de um item (a sugestão aberta) e na [Movimentação](http://localhost:3000/estoque/pagina-estoque-movimentacao.html) (o calendário e a busca de produto).
5. **Botões de fechar e remover.** Quadradinhos de 28 px, com o X (ou a lixeira) ficando vermelho ao passar o mouse: contatos e anexos em [Clientes](http://localhost:3000/cadastros/pagina-cadastros-clientes-detalhe.html) e [Fornecedores](http://localhost:3000/cadastros/pagina-cadastros-fornecedores-detalhe.html) (detalhe), contatos em [Lojas Desk](http://localhost:3000/cadastros/pagina-cadastros-lojas-desk-detalhe.html) (clique em "adicionar contato" primeiro), fornecedores do [Produto](http://localhost:3000/cadastros/pagina-cadastros-produtos-detalhe.html), remover item e remover recebimento no [PDV](http://localhost:3000/vendas/pagina-vendas-pdv.html), e os lápis do [CRM](http://localhost:3000/vendas/pagina-vendas-crm-detalhe.html?id=1).

Decisões que ficaram para ele: o campo "Unidade" do painel de editar o item do Pedido segue digitado (não era a linha); as listas `.store-menu`, `.periodo-menu`, `.auto-menu` e `.multiselect-menu` não travam a rolagem (não foram pedidas). Detalhe técnico no §14.124.

### Revisão geral de 26/nov/2026 — testada e aprovada pelo usuário em 28/nov (commit 9eaf914)

Os quatro itens da lista "Para a próxima revisão geral", em todas as telas, mais três checagens novas na auditoria (data em minúsculas, calendário com risco, ação de linha em texto), a suíte teste_revisao_26nov.py e o checklist do revisor ampliado. Os quatro itens da lista, feitos de uma vez em todas as telas (§14.123; botão de ícone no §9.5). O que conferir, nesta ordem:

1. **As datas em maiúsculas.** Abra [Movimentação de Estoque](http://localhost:3000/estoque/pagina-estoque-movimentacao.html): os campos de data mostram "DD/MM/AAAA". Digite "2026-01-01" na data inicial e clique em Buscar: a mensagem também diz "Use o formato DD/MM/AAAA nas datas".
2. **O dia bloqueado sem o risco.** Na mesma tela, abra o calendário da data inicial: os dias depois de hoje ficam só apagados, sem o traço no meio, e não respondem ao clique.
3. **As ações das linhas viram botões.** Abra o [Pedido de Venda](http://localhost:3000/vendas/pagina-vendas-pedidos-detalhe.html), clique em Editar registro e olhe a tabela de itens: no lugar de "editar remover" há o lápis e a lixeira. Passe o mouse na lixeira (fica vermelha), use o Tab (aparece o contorno) e remova um item. O mesmo na [Entrada de Notas](http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html) (clique em Adicionar item), na [Ordem de Compra](http://localhost:3000/estoque/pagina-estoque-ordens-compra-detalhe.html?id=1), na [Conferência de Estoque](http://localhost:3000/estoque/pagina-estoque-conferencia.html) (o botão de voltar limpa a contagem do item) e no [Acerto de Estoque](http://localhost:3000/estoque/pagina-estoque-acerto.html) (depois de lançar uma linha).
4. **A lista suspensa trava a página.** No [Caixa](http://localhost:3000/financas/pagina-financas-caixa.html), abra o filtro "Categoria" (lista comprida) e gire a roda: com o mouse fora da lista a página não anda; sobre a lista, ela rola por dentro e não passa para a página. Feche a lista (clique fora ou Esc): a roda volta a rolar a página.

O que ficou de fora de propósito: a lista de sugestão ao digitar e o calendário **têm o mesmo problema** da rolagem (testado no calendário), e os "editar" e "excluir" em texto de Comissões Afiliados seguem como estão. Está tudo no §14.123.

### Os ajustes depois do teste das listas (24-25/nov/2026) — testados e aprovados pelo usuário em 25/nov (commits e6a64f5 e 9f5a4b5)

São os pedidos que ele fez ao testar o pacote das listas, mais o Lançamento do Caixa, que ele aprovou em 25/nov. Na ida, a verificação completa caiu duas vezes (a sessão e a máquina), e a suíte `teste_lanc.py` passou a escolher uma categoria de despesa, porque o lançamento abre em Saída. O roteiro que ele seguiu: são os cinco pedidos que ele fez ao testar o pacote das listas. Para conferir, nesta ordem: (1) Condições de pagamento, [http://localhost:3000/configuracoes/pagina-configuracoes-condicoes-pagamento.html](http://localhost:3000/configuracoes/pagina-configuracoes-condicoes-pagamento.html): os nomes agora são só "2x", "3x", "4x" e "Entrada + 2x", e a lista ganhou "5x" e "6x" (os prazos aparecem na dica, "3 parcelas: 30, 60 e 90 dias"); a antiga "3x (28/56/84)" saiu da lista (são 13 condições); quem já tinha a lista guardada no navegador recebe os nomes novos e as duas condições uma vez só (o nome que você editou fica como está, e o que você apagar depois não volta). (2) Cliente, [http://localhost:3000/cadastros/pagina-cadastros-clientes-detalhe.html?novo=1](http://localhost:3000/cadastros/pagina-cadastros-clientes-detalhe.html?novo=1), aba "Dados Complementares": o "Prazo de pagamento padrão" agora tem a largura do "Status no CRM", logo acima. (3) Entrada de Notas, [http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html](http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html), e Ordem de Compra, [http://localhost:3000/estoque/pagina-estoque-ordens-compra-detalhe.html?novo=1](http://localhost:3000/estoque/pagina-estoque-ordens-compra-detalhe.html?novo=1): o "Transportador" não tem mais "Frota Desk", "Frota Desk · Sul" nem "Retirada no balcão" (são da expedição de vendas). (4) Categorias financeiras, [http://localhost:3000/configuracoes/pagina-configuracoes-categorias-financeiras.html](http://localhost:3000/configuracoes/pagina-configuracoes-categorias-financeiras.html): a lista tem a coluna "Tipo" e o filtro "Receitas e despesas / Só receitas / Só despesas"; "Incluir categoria" pede o Tipo (sem escolher, o painel barra); depois confira que a categoria de receita ("Venda de mercadorias") não aparece na lista da Entrada de Notas, da Ordem de Compra e de [Contas a Pagar](http://localhost:3000/financas/pagina-financas-contas-pagar-detalhe.html?novo=1), e que em [Contas a Receber](http://localhost:3000/financas/pagina-financas-contas-receber-detalhe.html?novo=1) só aparecem as de receita. (5) Condição padrão do fornecedor: no [Fornecedor TechParts](http://localhost:3000/cadastros/pagina-cadastros-fornecedores-detalhe.html?id=2) o campo "Condição de pagamento padrão" abre em "3x"; na Entrada de Notas e na Ordem de Compra (links do item 3), escolha o fornecedor TechParts com a condição vazia: ela vem "3x" e a dica diz "Padrão do fornecedor"; troque para "Embalagens do Vale" e ela vira "28 dias"; troque para "Móveis Nordeste" (sem padrão) e ela esvazia; escolha você mesmo uma condição e troque de fornecedor: a sua não muda. (6) Lançamento do Caixa, [http://localhost:3000/financas/pagina-financas-caixa-lancamento.html](http://localhost:3000/financas/pagina-financas-caixa-lancamento.html): a categoria segue o Tipo. Em "Entrada" só aparecem as de receita, em "Saída" só as de despesa, e em "Saldo" todas. Escolha uma despesa em Saída e troque o Tipo para Entrada: a categoria volta para vazia e a dica diz "Categoria limpa: ela é de despesa e o lançamento agora é de entrada."; de Saída para Saldo ela fica. No menu da categoria, "+ Adicionar nova categoria": em Entrada ou Saída a nova já nasce receita ou despesa, e em Saldo o painel pede o Tipo. Detalhe técnico no §14.122 do design system (parágrafo "Depois do teste"); suítes `teste_condicoes_pagamento.py` (seção 12) e `teste_listas.py` (seções 7 a 10).

### O pacote das listas (24/nov/2026) — testado e aprovado pelo usuário em 24/nov (commit 365f5d2)

ele pediu que o campo de digitação livre que tem cadastro, ou que pede um cadastro, vire lista de escolher (o dropdown da casa, sem digitar, com os itens em ordem). Nasceu a tela **Condições de pagamento** (em Configurações: nome, prazos em dias, para receber, pagar ou os dois, e situação; vêm 12 de fábrica, de "À vista" a "Entrada + 30/60"), e o "30 60 90" digitado saiu de cinco telas. Para conferir, nesta ordem: (1) Condições de pagamento, [http://localhost:3000/configuracoes/pagina-configuracoes-condicoes-pagamento.html](http://localhost:3000/configuracoes/pagina-configuracoes-condicoes-pagamento.html): "Nova condição", nome "15/45", prazos "45, 15": a prévia já diz "2 parcelas: 15 e 45 dias" e a lista grava em ordem; salve, abra de novo, troque "Vale para" para "Só receber" e inative uma das de fábrica; tente prazo 400, prazo repetido ou nome igual a outro: cada um é barrado com a mensagem. (2) Entrada de Notas, [http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html](http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html): na linha de baixo dos totais, "Condição de pagamento" agora é lista (a inativa e a "só receber" não aparecem) e a dica diz as parcelas ("3 parcelas: 30, 60 e 90 dias"); "Categoria financeira" lista as 24 categorias ativas do cadastro (sem a dica "lista mocada") e "Transportador" tem "Sem transportador", "Por conta do fornecedor" e as transportadoras ativas. (3) Ordem de Compra, [http://localhost:3000/estoque/pagina-estoque-ordens-compra-detalhe.html?id=2](http://localhost:3000/estoque/pagina-estoque-ordens-compra-detalhe.html?id=2): escolha "30/60/90" na condição e clique em "Gerar parcelas": saem três parcelas (30, 60 e 90 dias) que somam o total; com "Entrada + 30/60" saem 0, 30 e 60. (4) PDV, [http://localhost:3000/vendas/pagina-vendas-pdv.html](http://localhost:3000/vendas/pagina-vendas-pdv.html): abra o caixa, ponha um produto e receba em Boleto: o campo "Parcelas" virou lista de condições, e cada prazo vira um título. (5) Os cadastros: [Cliente](http://localhost:3000/cadastros/pagina-cadastros-clientes-detalhe.html?novo=1) (o "Vendedor padrão" lista os vendedores ativos e o "Prazo de pagamento padrão" as condições de receber), [Fornecedor](http://localhost:3000/cadastros/pagina-cadastros-fornecedores-detalhe.html?novo=1) (o "Comprador responsável" lista os usuários ativos e a "Condição de pagamento padrão" as de pagar; no teste, ela só ficava guardada, e o preenchimento sozinho na nota e na ordem veio no mesmo dia: ver "Os ajustes depois do teste das listas" no PROGRESSO e o §14.122) e [Produto](http://localhost:3000/cadastros/pagina-cadastros-produtos-detalhe.html?novo=1) (a "Unidade de medida" abre em UN, com 14 opções). (6) Embalagens, [http://localhost:3000/cadastros/pagina-cadastros-embalagens.html](http://localhost:3000/cadastros/pagina-cadastros-embalagens.html): "Dar entrada sem nota", escolha uma embalagem: o fornecedor padrão dela já vem escolhido, e a lista tem "Sem fornecedor" e os 7 fornecedores. (7) Necessidades de Compra, [http://localhost:3000/estoque/pagina-estoque-necessidades-compra.html](http://localhost:3000/estoque/pagina-estoque-necessidades-compra.html): em "Embalagens abaixo do mínimo" marque a Flex G (faltam 8), gere a ordem e mude a quantidade para 4: a linha ganha embaixo do nome "4 a caminho na ordem nº N", com o número em link para a ordem, e as outras linhas não mudam. O Pedido de Venda não mudou (ali são as parcelas do cartão). Ficou de fora, de propósito, o "Prazo médio de entrega" do fornecedor (o preenchimento automático da condição padrão veio depois do teste). Detalhe técnico no §14.122 do design system; suítes `teste_condicoes_pagamento.py` e `teste_listas.py`.

### Os consertos de 24/nov/2026 depois do teste das embalagens — testados e aprovados pelo usuário em 24/nov (commit 322f084)

Depois do teste dos pacotes 1 a 3, o usuário pediu duas mudanças, feitas em 24/nov: o "Adicionar item" da Entrada de Notas nasce com a linha vazia, sem produto copiado (confira em [http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html](http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html): clique em "Adicionar item", o nome e o SKU vêm em branco e o cursor fica no nome; digite e escolha na sugestão), e o "Gerar" do SKU do produto dá sempre o seguinte ao último (Eletrônicos: ELE-1005; sem nenhum SKU na categoria, começa em 0001).

### Rodada do estoque das embalagens, pacote 3 (21/nov/2026) — testado e aprovado pelo usuário em 24/nov (commit 3f8b7e8)

são os sete ajustes que ele pediu ao testar os pacotes 1 e 2. Para conferir, nesta ordem: (1) Movimentação de Estoque, [http://localhost:3000/estoque/pagina-estoque-movimentacao.html?ver=embalagens&busca=EMB-003](http://localhost:3000/estoque/pagina-estoque-movimentacao.html?ver=embalagens&busca=EMB-003): ponha a data inicial de um ano atrás, Buscar e "Imprimir lista" (Ctrl+P): a tabela de nove colunas agora cabe na folha (a última, "Valor em estoque", não sai cortada), o cabeçalho diz o item, o tipo e o período, e o "Imprimir documento" de uma linha segue saindo sozinho. (2) Entrada de Notas, [http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html](http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html): fornecedor "Embalagens do Vale", um item com o código EMB-003 e, no preço, os dígitos 230460796 (a máscara lê em centavos e mostra R$ 2.304.607,96), preencha o resto e salve: o modal avisa em vermelho que o preço está muito acima do custo atual (R$ 5,90) e o botão passa a "Salvar mesmo assim"; com o preço 640 (R$ 6,40) salva direto. (3) Necessidades de Compra, [http://localhost:3000/estoque/pagina-estoque-necessidades-compra.html](http://localhost:3000/estoque/pagina-estoque-necessidades-compra.html): em "Embalagens abaixo do mínimo", marque a Flex G e a Tag e gere a ordem: o painel só oferece o fornecedor dos itens marcados; depois as duas saem da tabela e viram o aviso "2 embalagens já pedidas" acima dela, com o link da ordem; quando a nota atender a ordem, voltam para a tabela. (4) Ordem de Compra, [http://localhost:3000/estoque/pagina-estoque-ordens-compra-detalhe.html?id=2](http://localhost:3000/estoque/pagina-estoque-ordens-compra-detalhe.html?id=2): adicione um item, digite "mou" no campo ITEM (a lista de sugestões abre embaixo, com SKU, GTIN e custo médio; Enter ou clique preenche a linha); "cane" não acha nada na ordem da TechParts, mas acha a Caneta se o fornecedor da ordem for a Papelaria Central; a "Busca avançada de itens" também mostra só os itens do fornecedor da ordem. A Entrada de Notas tem a mesma sugestão (e acha as embalagens). (5) Embalagens, [http://localhost:3000/cadastros/pagina-cadastros-embalagens.html](http://localhost:3000/cadastros/pagina-cadastros-embalagens.html): o painel ganhou "Fornecedor padrão" (as 14 de fábrica estão no Vale), a lista mostra o fornecedor embaixo do nome, e "Nova embalagem" tem o botão "Gerar" ao lado do código. (6) Inventário, [http://localhost:3000/estoque/pagina-estoque-inventario.html](http://localhost:3000/estoque/pagina-estoque-inventario.html): gere o de Embalagens, abra, "Informar quantidades", digite uma quantidade e aperte Enter (vai para o próximo campo); com o campo vazio, o Enter avisa em vermelho "Informe a quantidade para seguir." e não pula. (7) Botão "Gerar" o código: Produtos, [http://localhost:3000/cadastros/pagina-cadastros-produtos-detalhe.html?novo=1](http://localhost:3000/cadastros/pagina-cadastros-produtos-detalhe.html?novo=1) (escolha a loja e a categoria "Eletrônicos" e clique em Gerar ao lado do SKU: ELE-1005), Clientes, [http://localhost:3000/cadastros/pagina-cadastros-clientes-detalhe.html?novo=1](http://localhost:3000/cadastros/pagina-cadastros-clientes-detalhe.html?novo=1) (CLI-0015) e Fornecedores, [http://localhost:3000/cadastros/pagina-cadastros-fornecedores-detalhe.html?novo=1](http://localhost:3000/cadastros/pagina-cadastros-fornecedores-detalhe.html?novo=1) (FOR-0015). Detalhe no §14.121.

### Rodada do estoque das embalagens, pacote 2 (20/nov/2026) — testado e aprovado pelo usuário em 24/nov (commit cb6d05b)

agora a embalagem que falta pode ser comprada e conferida de ponta a ponta: o card das embalagens em Necessidades de Compra gera a ordem de compra, a nota de entrada põe a mercadoria no estoque sozinha (com o custo médio refeito), a mesma nota não entra duas vezes, e o Inventário também conta embalagens. Para conferir, nesta ordem: (1) Necessidades de Compra, [http://localhost:3000/estoque/pagina-estoque-necessidades-compra.html](http://localhost:3000/estoque/pagina-estoque-necessidades-compra.html): role até "Embalagens abaixo do mínimo"; cada linha tem o código e uma caixa de marcar; marque a Flex G e a Tag Desk Brands, clique em "Gerar ordem de compra", escolha o fornecedor "Embalagens do Vale" e gere (o painel pede fornecedor, aceita mudar a quantidade e não tem depósito); depois a linha mostra "Chegando 8 · ordem nº 15" e o "Comprar" cai para 0. (2) Ordens de Compra, [http://localhost:3000/estoque/pagina-estoque-ordens-compra.html](http://localhost:3000/estoque/pagina-estoque-ordens-compra.html): a ordem nº 15 está lá, com o código EMB-003 na linha; abra a ordem completa e use "Gerar nota de entrada" no menu "Mais ações". (3) Entrada de Notas, [http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html?oc=15](http://localhost:3000/estoque/pagina-estoque-entrada-notas-detalhe.html?oc=15): já abre com a ordem escolhida, o fornecedor e os itens que faltam chegar; preencha série (1), número (123), as duas datas, a natureza, o depósito, a condição de pagamento e a categoria, e salve: o aviso diz que as embalagens entraram no saldo e que a ordem ficou atendida. Salve outra vez com o número 000123: a tela barra com "Esta nota já foi lançada em ..." no campo do número. (4) Embalagens, [http://localhost:3000/cadastros/pagina-cadastros-embalagens.html](http://localhost:3000/cadastros/pagina-cadastros-embalagens.html): o saldo da Flex G subiu e o custo foi refeito pela média. (5) Inventário, [http://localhost:3000/estoque/pagina-estoque-inventario.html](http://localhost:3000/estoque/pagina-estoque-inventario.html): em "Gerar inventário" escolha "Embalagens" ao lado de "Produtos" (some o depósito, e a tela diz que nada fica travado e que a diferença é contra o saldo de quando o inventário foi gerado); abra, clique em "Informar quantidades", conte menos do que o sistema tem em uma embalagem, feche (a senha é qualquer texto) e veja o prejuízo no aviso. (6) Movimentação de Estoque, [http://localhost:3000/estoque/pagina-estoque-movimentacao.html?ver=embalagens&busca=EMB-003](http://localhost:3000/estoque/pagina-estoque-movimentacao.html?ver=embalagens&busca=EMB-003): ponha a data inicial de um ano atrás e Buscar: aparecem "Entrada pela nota nº 123" e, na embalagem que você contou a menos, "Contagem física" com o prejuízo em vermelho. Detalhe no §14.120.

### Rodada do estoque das embalagens, pacote 1 (20/nov/2026) — testado e aprovado pelo usuário em 24/nov (commit 9fff013)

cada embalagem ganhou um código (EMB-001, EMB-002...), toda entrada, baixa e acerto de embalagem agora fica registrado (o saldo nunca muda sem deixar rastro), o acerto escolhe o motivo da lista de Motivos de Perda, e a falta vira prejuízo (quantidade vezes o custo). Para conferir: (1) Embalagens, [http://localhost:3000/cadastros/pagina-cadastros-embalagens.html](http://localhost:3000/cadastros/pagina-cadastros-embalagens.html): o código aparece em cada linha e no painel (busque "EMB-005"); no topo há três cards, e o do prejuízo do mês já vem aceso com o exemplo (R$ 13,10); abra a Caixa de Encomenda Flex M, clique em "Acertar saldo", escolha "Quebra ou avaria" (a dica do motivo aparece embaixo), ponha o saldo 80 e escreva uma observação: a confirmação diz o prejuízo de R$ 23,50 (5 × R$ 4,70) e o card sobe; com um motivo de saída e um saldo maior, a tela barra; "Dar entrada sem nota" agora tem "Comprovante (opcional)" no lugar de "Nota". (2) Movimentação de Estoque, [http://localhost:3000/estoque/pagina-estoque-movimentacao.html](http://localhost:3000/estoque/pagina-estoque-movimentacao.html): clique em "Embalagens" (ao lado de "Produtos"), busque EMB-002, ponha a data inicial de um ano atrás e Buscar: a primeira linha é o "Saldo de abertura", cada linha parte de onde a anterior parou, a última termina no saldo do cadastro (85), e o acerto aparece com "prejuízo de R$ 9,40" em vermelho; o card do prejuízo da tela de Embalagens abre esta tela já em Embalagens. (3) Motivos de Perda, [http://localhost:3000/configuracoes/pagina-configuracoes-motivos-perda.html](http://localhost:3000/configuracoes/pagina-configuracoes-motivos-perda.html): os oito motivos de fábrica têm a marca "Embalagens" (quebra, perda, furto, extravio, consumo próprio, sobra, correção e contagem física); abra um, veja a caixa "Vale para embalagens", desmarque e veja o motivo sumir da lista do acerto. A baixa no pedido (Conferência de Saída) também grava o movimento, uma vez só por pedido: conferi por teste e ele aparece na Movimentação como "Baixa no pedido nº X". Detalhe no §14.119. A compra, a nota e o Inventário estão no pacote 2, logo acima.

### Desconto da venda nossa (20/nov/2026) — testado e aprovado pelo usuário em 24/nov (commits a212b32 e, para os botões, 14801fa)

no PDV e no Pedido de Venda, a venda sem vendedor (e sem indicação) paga no Pix ou no dinheiro ganha a opção "Dar o desconto da venda nossa (5%)", que nunca leva um produto abaixo do preço mínimo da calculadora. Dar e tirar são botões (correção de 20/nov, depois do teste dele: antes eram links pequenos no resumo). Para conferir: (1) PDV, [http://localhost:3000/vendas/pagina-vendas-pdv.html](http://localhost:3000/vendas/pagina-vendas-pdv.html): abra o caixa, ponha um produto, Continuar e Pix; nos Recebimentos, logo abaixo do quadro do desconto Pix/dinheiro, o quadro da venda nossa tem o botão "Dar o desconto da venda nossa (5%)"; dê o desconto, veja a linha e o total, tire com "Tirar o desconto da venda nossa" e dê de novo; volte aos itens, troque o produto e veja o desconto acompanhar; escolha um vendedor (o desconto some, com aviso); com o Caderno Universitário (PAP-3001) e o desconto Pix/dinheiro ligado (de fábrica), a venda nossa fica em R$ 0,00, porque o desconto Pix/dinheiro sozinho já leva o caderno ao mínimo, e o quadro diz o porquê; (2) Pedido, [http://localhost:3000/vendas/pagina-vendas-pedidos-detalhe.html?novo=1](http://localhost:3000/vendas/pagina-vendas-pedidos-detalhe.html?novo=1): um produto cadastrado (por exemplo MOB-4002 em "Código (SKU)", ou pela "Busca avançada de itens") e, em "Detalhes da venda", a forma Pix ou Dinheiro (o pedido novo nasce com Boleto, e com boleto a opção não aparece); o card "Desconto da venda nossa (5%)" aparece entre os totais com o botão "Dar o desconto", e depois "Tirar"; com cartão ou boleto, com vendedor, ou num pedido da loja virtual (o pagamento vem da vitrine), não aparece. Mude "Comissão padrão na calculadora" em Configurações → Parâmetros de vendas e o percentual dos botões acompanha. Detalhe no §14.118.

### Revisão geral de novembro, pacotes A a E (16-18/nov/2026) — testada e aprovada pelo usuário em 17-18/nov ("testei, passou")

Os 19 itens da lista "Para a próxima revisão geral" (pedidos dos testes de Promoções e Encartes e de Usuários), em cinco pacotes; o plano, com as escolhas dele, em `docs/plano-revisao-geral-16nov.md`. Em 18/nov, por escolha dele, o Saco plástico ficou insumo e passou a ser marcável na calculadora (como pacote, o Pedido e a Separação sugeririam despachar no saquinho), e o campo "Embalagem" da ficha pega a primeira marcada que não é insumo. No fim, o selo inteiro verde: 70 suítes, 9.853 asserções.

**Revisão geral, pacote E (17/nov/2026):** a calculadora com mais de uma embalagem (item 3). Na [ficha do produto](http://localhost:3000/cadastros/pagina-cadastros-produtos-detalhe.html?editar=1&id=1), aba Preços, "Calcular preço": o campo "Embalagens do produto" é uma lista com caixa de marcar; marque a Flex M e o Envelope de Segurança Pequeno (a garrafa térmica na caixa e no saquinho, o exemplo dele) e confira que a embalagem vira R$ 6,50 e o preço mínimo sobe de R$ 79,28 para R$ 80,86. O PDV, o Pedido de Venda e a promoção leem o mesmo mínimo. O Saco plástico (insumo que não entra sozinho) também aparece na lista de marcar. Detalhe no §14.117.

**Revisão geral, pacote D (17/nov/2026):** Finanças (itens 2 e 13). Em [Contas a Pagar](http://localhost:3000/financas/pagina-financas-contas-pagar.html) e em [Contas a Receber](http://localhost:3000/financas/pagina-financas-contas-receber.html), a aba "atrasadas" mostra toda conta vencida, fora do período, e dá o mesmo número do card "Vencidas". O teste da página da conta deixou de depender da data, e o selo inteiro ficou verde. Detalhe no §14.116.

**Revisão geral, pacote C (16/nov/2026):** as telas, uma a uma (itens 15, 19, 6, 7, 8, 9, 10, 11 e 1). [Registro de atividades](http://localhost:3000/configuracoes/pagina-configuracoes-registro-atividades.html) (clicar na linha abre o painel), [Produtos](http://localhost:3000/cadastros/pagina-cadastros-produtos.html) (clicar numa linha: o preview com os quatro blocos), [painel da promoção](http://localhost:3000/vendas/pagina-vendas-promocoes.html) (botão azul e "Mais ações"), a ficha do produto ([Dados Complementares](http://localhost:3000/cadastros/pagina-cadastros-produtos-detalhe.html?editar=1&id=1) e o "Encerrar antes para este produto" na aba Preços), a revisão da promoção ("Pronto" e "Corrigir"), o [PDV](http://localhost:3000/vendas/pagina-vendas-pdv.html) (o resumo e o "Desconto à vista" sem maquininha) e [Embalagens](http://localhost:3000/cadastros/pagina-cadastros-embalagens.html) (campos de tamanho numa linha). Detalhe no §14.115.

**Revisão geral, pacote B (16/nov/2026):** as tabelas (itens 16, 17, 18 e 4). Nenhuma tabela rola na horizontal a 1280 px e o título da coluna fica numa linha só: [Registro de atividades](http://localhost:3000/configuracoes/pagina-configuracoes-registro-atividades.html) (a coluna "Ação" estreita, com reticências; faça algumas ações para encher o registro), [Necessidades de Compra](http://localhost:3000/estoque/pagina-estoque-necessidades-compra.html) (o fornecedor foi para baixo do produto), [CRM](http://localhost:3000/vendas/pagina-vendas-crm.html), [Metas](http://localhost:3000/vendas/pagina-vendas-metas.html), [Usuários](http://localhost:3000/configuracoes/pagina-configuracoes-usuarios.html) ("Desconto sem liberação") e os títulos encurtados em Giro, Controle de Estoques, Expedição e Custos do E-commerce; o texto solto "De" e "Mínimo" da [promoção](http://localhost:3000/vendas/pagina-vendas-promocoes-detalhe.html?id=1) e o "Total" da Ordem de Compra e da Entrada de Notas alinhados com os campos. Detalhe no §14.114.

**Revisão geral, pacote A (16/nov/2026):** o mínimo do detalhe da promoção lê o custo da aba Custos; o menu abre para cima quando não cabe embaixo (item 14: PDV, [cobrança](http://localhost:3000/vendas/pagina-vendas-pdv.html), venda com um item, "Adicionar recebimento (F4)"); o painel lateral aberto trava a página de trás (item 5, qualquer lista, ex. [Pedidos](http://localhost:3000/vendas/pagina-vendas-pedidos.html)); a bolinha centralizada (item 12, "Desconto / Acréscimo" e "O que esta venda gerou" no PDV). Detalhe no §14.113.

### Preço de atacado (16/nov/2026) — testado pelo usuário em 16/nov ("teste no PDV ok, passou")

A ficha do produto ganhou, na aba Preços, o "Preço de atacado" e o "A partir de N unidades" (saiu a
seção "Preço por lista"); no PDV e no Pedido de Venda, chegou à quantidade mínima, a linha vira o preço de atacado sozinha (a soma do produto na venda inteira decide, a promoção
não divide e não conta uso), e antes do mínimo a linha avisa "faltam N para o atacado (R$ X cada)". O atacado não é desconto. A aba Custos da ficha passou a gravar (o mínimo do atacado usa o custo dela). O detalhe está no §14.112 e o plano em `docs/plano-preco-atacado.md`.
O que conferir (a Luminária de Mesa LED já tem atacado de exemplo: R$ 72,90 a partir de 6, com o preço de venda em R$ 79,90; o Kit Papelaria, R$ 59,50 a partir de 10; os códigos de exemplo: 1234 do Administrador, 2468 do Carlos):
- A ficha, aba Preços: [Luminária, com o atacado de exemplo](http://localhost:3000/cadastros/pagina-cadastros-produtos-detalhe.html?editar=1&id=8) e
  [Fone de Ouvido, para testar as travas](http://localhost:3000/cadastros/pagina-cadastros-produtos-detalhe.html?editar=1&id=1): só o preço sem a quantidade, quantidade 1, preço igual
  ao de venda e preço abaixo de R$ 79,28 (o mínimo da calculadora) recusam, com a mensagem no campo; salvar cria duas linhas no histórico do preço.
- O PDV: [PDV](http://localhost:3000/vendas/pagina-vendas-pdv.html), abra o caixa na Desk Shope, ponha 5 Luminárias (a linha diz "faltam 1 para o atacado (R$ 72,90 cada)"), depois mais 1 (vira "Atacado, a partir de
  6 un." a R$ 72,90; a prévia de "Adicionar produto" já mostra o atacado quando a soma chega a 6); o Kit Papelaria com 10 sai a R$ 59,50 mesmo com a promoção ativa.
- O Pedido de Venda: [novo pedido](http://localhost:3000/vendas/pagina-vendas-pedidos-detalhe.html?novo=1), loja Desk Shope, o mesmo caminho (a conferência acontece ao sair do campo da
  quantidade). Diminuir a quantidade abaixo do mínimo devolve o preço de venda.

### Usuários do sistema e Permissões de usuários, entrega 2 (12-16/nov/2026) — testada pelo usuário em 16/nov ("os demais testes passaram"); o que ele pediu no teste está na revisão geral do PROGRESSO (itens 14 a 18)

O código de autorização entrou no lugar da senha mocada nas 95 telas que têm o envelope da senha: quem libera digita o **código dele** (4 a 6 números) e o sistema passa a saber **quem autorizou**; o registro de atividades grava "autorizado por <nome>". O limite de desconto sem liberação passou a ser **por pessoa** (o do vendedor da venda), no PDV e no Pedido de Venda (que não tinha limite). O pacote do gerente na promoção: o preço promocional fora da promoção só com quem tem a permissão (o gerente), e o botão **"Aplicar preço promocional no excedente"**, que divide a linha e libera N peças pelo preço da promoção sem consumir a cota do cliente. A ficha do vendedor virou ponte para o usuário vinculado. Detalhe técnico no §14.111; o plano em [docs/plano-usuarios-entrega-2.md](docs/plano-usuarios-entrega-2.md). Selo: 67 suítes e 9.564 asserções, provado nos dois sentidos com 4 defeitos de propósito; só `teste_cpd.py` reprova, e é de antes (item 13 da revisão geral). **O que conferir:**
- Excluir um cliente: <http://localhost:3000/cadastros/pagina-cadastros-clientes.html>. O modal pede o "Código de autorização": 9999 dá "Código inválido.", 3456 (Marina) dá "Esse código não libera esta ação." e 1234 libera.
- O registro: <http://localhost:3000/configuracoes/pagina-configuracoes-registro-atividades.html>. A linha da exclusão mostra "autorizado por Administrador Desk".
- O PDV: <http://localhost:3000/vendas/pagina-vendas-pdv.html>. Com a Marina de vendedora, desconto de 19% na venda: o aviso diz "limite de Marina Costa" (18%). A Juliana Prado com 5 do Kit Papelaria: 2 pela promoção e 3 pelo preço de venda, e na linha dos 3 o botão do excedente pede o 2468 (Carlos, gerente) ou o 1234.
- Os códigos de exemplo: 1234 Administrador Desk, 2468 Carlos Mendes, 3456 Marina Costa, 4567 Ana Souza; o Rafael Andrade (5678) está bloqueado, e a Bianca Furtado e a Fernanda Lima não têm código.

### Usuários do sistema e Permissões de usuários, entrega 1 (10-11/nov/2026) — testada pelo usuário em 11/nov ("os testes passaram")

Quatro telas novas em Configurações (as duas listas abrem pelo hub, aba Geral). O detalhe está no §14.110; a suíte `teste_usuarios.py` tem 345 asserções. **O que conferir:**
- A lista de usuários: <http://localhost:3000/configuracoes/pagina-configuracoes-usuarios.html>. Os quatro indicadores (Ativos 6, Bloqueados 1, Autorizam 3, Sem código 2) filtram; busca, perfil, loja e situação; clicar na linha abre o painel (abrir, alterar senha, alterar código, bloquear); "Mais ações → Gerenciar vendedores" leva a Vendedores.
- A página do usuário: <http://localhost:3000/configuracoes/pagina-configuracoes-usuarios-detalhe.html?id=3> (a Marina: perfil Supervisor, uma permissão avulsa, desconto próprio de 18%) e <http://localhost:3000/configuracoes/pagina-configuracoes-usuarios-detalhe.html?novo=1> (em branco; ao salvar, abre o painel da senha). Teste o código (só 4 a 6 números, nunca aparece depois), a senha (12 a 32) e "editar permissões avulsas" (o que o perfil dá vem marcado e travado; salvar pede a senha).
- A lista de perfis: <http://localhost:3000/configuracoes/pagina-configuracoes-perfis-usuario.html>. Clonar copia como perfil novo; só se exclui perfil sem usuário; o Owner não tem "excluir".
- A página do perfil: <http://localhost:3000/configuracoes/pagina-configuracoes-perfis-usuario-detalhe.html?id=2> (o Gerente) e <http://localhost:3000/configuracoes/pagina-configuracoes-perfis-usuario-detalhe.html?id=1> (o Owner abre só para ver, com tudo marcado). Abas por módulo, "Marcar todos", as funções de cada tela e, no fim da aba, as ações que pedem autorização; mudar a grade pede a senha.
- Vendedores: <http://localhost:3000/cadastros/pagina-cadastros-vendedores-detalhe.html?id=1>, aba "Acesso e Permissões": mostra o usuário vinculado e diz onde moram horário, IP e módulos.

Decisões que o executor tomou sozinho e o teste aceitou: o Gerente de exemplo é o Carlos Mendes e a Marina é Supervisor; o Gerente autoriza tudo menos Configurações e Integrações; a grade só tem tela que existe; mudar nome, descrição ou desconto do perfil não pede senha; ninguém bloqueia a si mesmo. Desencontros anotados no §14.110: a Bianca Furtado vende no PDV, nas Metas e no CRM mas não existe em Vendedores; a ficha do vendedor ainda tem "Criar senha", que sai na entrega 2.

### Promoções e Encartes, entrega 2 (09-10/nov/2026) — testada pelo usuário em 10/nov ("os testes passaram"); ajustes feitos no mesmo dia, e o que ele deixou para depois está na revisão geral do PROGRESSO (itens 10 a 12)

**O preço da promoção chega na venda: PDV e Pedido de Venda.** Para abrir:
- `http://localhost:3000/vendas/pagina-vendas-pdv.html` (abra o caixa na Desk Shope e passe `PAP-3002`)
- `http://localhost:3000/vendas/pagina-vendas-pedidos-detalhe.html?novo=1` (loja Desk Shope)
- `http://localhost:3000/vendas/pagina-vendas-promocoes.html` (nº 1 "Volta às aulas": quanto vendeu)

O que entrou: a promoção ativa põe o preço sozinha, sem senha, só na loja dela e no lugar marcado (PDV ou vendedores); agendada, encerrada ou de outra loja entra pelo preço de venda. O limite por cliente divide a linha (o que passa vai pelo preço de venda, com o motivo; sem cliente, o limite vale por venda). O desconto máximo do PDV vale sobre o promocional. Fora de promoção, "Aplicar preço promocional" pede senha e permissão, respeita a trava do mínimo e vai para o Registro de atividades. O "quanto vendeu" conta só o que saiu com o preço da promoção (por isso a nº 1 abre com zero: os pedidos de exemplo venderam pelo preço de venda, e ele decidiu deixar assim). O catálogo da venda ganhou os 8 produtos das promoções. Ajustes do teste dele: a etiqueta do item diz só "de R$ X por R$ Y", sem o nome nem o link da promoção, no PDV e no Pedido; e o histórico da promoção diz só "Aprovou a promoção.", sem "com senha". A queda de energia de 10/nov pegou a entrega antes do selo final; o fechamento consertou uma suíte velha e o `painel-link` sem CSS. As respostas dele às quatro perguntas viraram decisão no PROGRESSO (o gerente aplica o preço fora da promoção e libera o excedente, desconto por pessoa) e dependem de Usuários do sistema e Permissões de Usuários. O detalhe técnico está no §14.109.

### Promoções e Encartes, entrega 1 (09/nov/2026) — testada pelo usuário em 09/nov; os ajustes que ele pediu estão na revisão geral do PROGRESSO (itens 4 a 9)

**A lista, a página da promoção, a revisão com aprovação por senha e o histórico do preço na ficha do produto.** Para abrir:
- `http://localhost:3000/vendas/pagina-vendas-promocoes.html` (a lista; abre em "Em revisão")
- `http://localhost:3000/vendas/pagina-vendas-promocoes-detalhe.html?id=3` (em revisão, com uma linha em cada motivo de "fora") e `?id=8` (em revisão, toda ok: dá para aprovar com senha)
- `http://localhost:3000/cadastros/pagina-cadastros-produtos-detalhe.html?id=7` (aba Preços: "Em promoção até…", o histórico do preço e o encerrar antes)
- `http://localhost:3000/configuracoes/pagina-configuracoes-parametros-vendas.html` (a seção Promoções, com os dois prazos novos)

O que entrou: a lista (cards que filtram, abas por situação, busca, loja, período, a coluna "Vendido / limite", a seleção que encerra ou exclui, o painel com o resumo, quanto vendeu e as ações da situação); a página (dados, onde vale, os produtos pelo SKU, pela seleção detalhada ou pela planilha com o modelo para baixar, limite total e por cliente, "Aplicar X% nos selecionados", a revisão linha por linha e aprovar com senha); depois de aprovada, antecipar, prorrogar, encerrar, alterar antes de começar e clonar; o item no menu logo depois do PDV; as sete ações no catálogo de Confirmações por senha e no Registro de atividades; o módulo no perfil do vendedor; e, na ficha do produto, o histórico do preço de venda e do promocional, de onde sai a trava "o preço de venda subiu nos últimos 30 dias". A trava do mínimo é a conta da própria calculadora de preço, que passou a morar num bloco comum (sem mudar número nenhum). Respostas dele no teste: "Encerrar antes" pela ficha encerra só aquele produto; alterar uma agendada a devolve para "em revisão" e pede senha de novo; os quatro motivos a mais ficam por ora; excluir só rascunho e em revisão, sem senha de fábrica. O detalhe técnico está no §14.108.

### Estoque das embalagens (03/nov/2026) — testado pelo usuário em 03-04/nov; ele pediu para segurar como está, e a rodada de correção está no PROGRESSO

**Mora na tela de Embalagens e em Necessidades de Compra.** Mora na tela de Embalagens (abra `http://localhost:3000/cadastros/pagina-cadastros-embalagens.html`) e em Necessidades de Compra (`http://localhost:3000/estoque/pagina-estoque-necessidades-compra.html`). O que conferir:
- **A lista:** cada embalagem diz "Saldo X · mín. Y"; Flex G, CE-02 e a Tag Desk Brands (de exemplo) trazem o selo "Abaixo do mínimo"; a fita diz "R$ 15,00 a unidade · rende 50 (R$ 0,30 por pedido)".
- **Dar entrada** (botão ao lado de "Nova Embalagem"): escolha a Fita adesiva, quantidade 2, custo 17,00; a prévia diz "Saldo 8 → 10 · custo R$ 15,00 → R$ 15,40 (médio)". Salve e veja a lista e o Registro de atividades ("Editar · Embalagens").
- **Abrir uma embalagem:** a parte "Estoque" (mínimo, saldo só leitura, "Acertar saldo" com motivo obrigatório) e, no insumo, o "Rende" com a dica ao vivo.
- **A baixa:** a Separação do pedido 4 não baixa nada; ao fechar a Conferência de Saída dele, o saldo cai (a fita em 1/50) e o aviso final cita o que ficou abaixo do mínimo ou negativo, sem travar.
- **Necessidades de Compra:** o card "Embalagens abaixo do mínimo" (só as ativas), com o link "Dar entrada" que abre o painel já na embalagem certa (`?entrada=<id>`).
- **Decidido (pelo principal, com a regra que ele aprovou em 30/out):** o custo da entrada é por unidade; o fornecedor é texto livre; o saldo do insumo fica na unidade de compra, com fração; entrada e acerto vão para o Registro de atividades como "Editar · Embalagens" (a chave que já existe, `embalagensEditar`; sem senha de fábrica, segue a trava de editar embalagens); Necessidades de Compra só mostra e leva à entrada, sem ordem de compra (na produção a entrada vem pela nota); não há extrato de movimentações por embalagem (o histórico é o Registro de atividades). Cancelar depois de fechar não devolve.
- **Limite, de propósito:** o saldo é um só por empresa, sem depósito, e vive no navegador como o resto do protótipo. O detalhe técnico e a prova estão no §14.107; a suíte é a seção [13] de `teste_embalagem_pedido.py`.

### Calculadora de precificação (30/out/2026) — testada e aprovada pelo usuário em 04/nov

**Mora na aba Preços do produto.** Mora na aba Preços do produto, no botão "Calcular preço" (abra `http://localhost:3000/cadastros/pagina-cadastros-produtos-detalhe.html?editar=1`). Tem o custo do produto (o da aba Custos, de compra ou médio, como Custos do E-commerce lê), a embalagem completa (a caixa do cadastro do produto mais os insumos que entram sozinhos na loja), o frete, a margem desejada, as parcelas, e o imposto e a comissão de Parâmetros de Vendas. Mostra quatro sugestões (Varejo ,90, Abaixo da faixa, Redondo e Exato), a conta aberta, a margem por forma de pagamento, a "venda nossa" sem comissão e o preço mínimo. A taxa e a tarifa vêm do gateway da loja virtual da loja do produto, a mesma fonte de Custos do E-commerce (hoje a tabela do Link), e por isso acompanha sozinha o item 10 da revisão geral. Parâmetros de Vendas ganhou a comissão padrão (5%) e as parcelas da vitrine (3).
- **Só preenche campos:** o preço continua editável à mão, e só o botão "Aplicar preço" mexe no Preço de venda, na lista Padrão e no Markup, guarda o cálculo (`deskCalculoPreco`, por produto) e escreve no Registro de atividades ("Aplicar o preço calculado").
- **Decidido:** o markup é preço ÷ custo do produto; o Exato sobe ao centavo (a margem nunca fica abaixo da pedida); a embalagem é a de um pedido de uma peça (o produto indo sozinho: junto com outro, a margem só melhora). A pesquisa por trás das quatro sugestões está em `docs/pesquisa-psicologia-de-precos.md`.
- **Limite, de propósito:** a lista de produtos, o PDV e os pedidos seguem com o preço do exemplo; o cadastro novo (`?novo=1`) calcula mas não grava o cálculo, até haver banco. A suíte é `teste_calculadora.py`; o detalhe técnico, o §14.101.

### Custos do E-commerce, entrega 4 (30/out/2026), com o ajuste do mesmo dia — módulo concluído

Testes 1, 2, 3, 4 e 6 da primeira rodada feitos e aprovados pelo usuário; os testes finais do ajuste ele delegou ao principal, que os rodou no navegador no mesmo dia (61 itens, nenhuma falha, temas claro e escuro).

**Custos do E-commerce: entrega 4 feita em 30/out/2026 (§14.99). Ele testou em 30/out: 1, 2, 3, 4 e 6 ok; o 5 (a troca na Conferência) ele não rodou, e foi conferido na revisão do principal. Ele respondeu a pergunta que estava em aberto: o campo "Embalagem estimada por loja" saiu de Configurar, e o pedido ainda não confirmado mostra uma estimativa pelo próprio cadastro (a caixa que cabe e os insumos automáticos), marcada "estimada" (§14.100). A entrega segue esperando o teste desse ajuste.** Telas: `http://localhost:3000/cadastros/pagina-cadastros-embalagens.html`, `http://localhost:3000/logistica/pagina-logistica-separacao-detalhe.html?id=4`, `http://localhost:3000/logistica/pagina-logistica-conferencia-saida-detalhe.html?id=4` (o 4 só aparece lá depois de separado) e `http://localhost:3000/vendas/pagina-vendas-custos-ecommerce.html`.
A entrega 3 (anúncios, oito cards, mês a mês, Parâmetros de Vendas, o módulo no perfil) ele testou e aprovou em 30/out: o texto dela está no começo do HISTORICO.md. O que a entrega 4 trouxe:

- **Cadastro de Embalagens:** campo **Custo** em toda embalagem, **"Cabe até (peças)"** em caixa e envelope (opcional) e o tipo **Insumo** (tag, fita, saco): sem medidas, sem peso, sem virar volume, e com a escolha de **entrar sozinho** no pedido de todas as lojas ou de uma só. De fábrica: as 10 de antes, com custo, mais a Tag Desk Shope, a Tag Desk Brands, a Fita adesiva (todas as lojas) e o Saco plástico (o separador adiciona). A lista agora fica gravada no navegador.
- **Separação:** o pedido online real **4** (Juliana Prado, Desk Brands, 10 peças) entrou na fila. Antes de concluir o separador escolhe as embalagens: a **menor caixa que cabe vem sugerida** (CE-02 para as 10 peças) e os **insumos automáticos já vêm preenchidos** (tag da Desk Brands e fita). Ele vê só os nomes, **nunca o custo**. Falta declarada muda a sugestão enquanto ele não mexe na caixa; "Salvar e continuar depois" guarda, "Devolver para a fila" apaga. A sugestão de pedido grande agora usa várias caixas grandes (46 peças: 2 × Caixa para Eletrônicos), e nunca um envelope.
- **Conferência de Saída:** o 4 só chega depois de separado, já **preenchido** ("Veio da Separação: ..."), com a marca "escolhida na separação" e um bloco novo de **Insumos** (que não viram volume, nem etiqueta, nem romaneio). Pode trocar, e a troca fica no pedido e no Registro de atividades; **vale o que ela confirmou**. Aberto de novo, o pedido aparece conferido e só leitura.
- **O pedido guarda o custo do dia:** mudar o preço no cadastro depois não mexe no pedido antigo (o pedido 16 foi confirmado a 11,90, com o cadastro em 12,50, de propósito).
- **Custos e página do pedido:** a embalagem confirmada aparece com os nomes ("1 Caixa de Encomenda Flex M + 1 Tag Desk Shope + 1 Fita adesiva = R$ 5,40") e a troca, se houve; o pedido ainda não confirmado mostra a **estimativa pelo cadastro** (a menor caixa em que cabem as peças mais os insumos automáticos da loja, a preço de hoje) e diz **"estimada"**; o que a Separação escolheu não mexe no custo, só a Conferência. Mês atual: embalagem 54,60 no total, lucro **R$ 1.050,68** (13,9%), depois dos anúncios **R$ 600,68**. Fazendo o fluxo no 4 sem trocar nada: embalagem 7,20, lucro do 4 em 161,40 e o total não muda.
- **Conferência de Saída:** campo novo **"Total de volumes"** ao lado de "Adicionar volume" (acerta o número de linhas, de 1 a 999; mais repete a caixa da última, menos corta as últimas); as caixas que sobram na troca saem numa entrada só ("− 299 Caixa de Encomenda CE-02"). "Cabe até" é só sugestão: nada trava por capacidade. Quantidade de embalagem e de insumo tem teto de 999.
- **Fora por enquanto:** baixar a embalagem do estoque. **A calculadora de precificação não foi mexida:** ela vem depois que ele aprovar a entrega 4.
- **O que conferir:** criar um insumo no cadastro; separar o pedido 4 (sem R$ na tela), conferir, trocar uma caixa e fechar, e acertar o "Total de volumes"; ver o painel do 4 e do 11 em Custos, e Configurar sem o campo de embalagem; tudo nos temas claro e escuro.

### Custos do E-commerce, entrega 3 (30/out/2026) — testada e aprovada pelo usuário no mesmo dia

**Custos do E-commerce: entrega 3 feita em 30/out/2026 (§14.98), testada e aprovada por ele no mesmo dia.** Tela: `http://localhost:3000/vendas/pagina-vendas-custos-ecommerce.html`; a nova: `http://localhost:3000/configuracoes/pagina-configuracoes-parametros-vendas.html`.
A entrega 2 (itens, destino, devolução, vale de cortesia, produto/categoria/estado, com os quatro ajustes do teste de 28/out) ele testou e aprovou em 29/out: o texto dela está logo abaixo. O que a entrega 3 trouxe:

- **Anúncios, lidos de Contas a Pagar.** A conta a pagar ganhou o campo **Loja** (opcional: "Sem loja (empresa toda)" ou uma loja; a lista não ganhou coluna nem filtro) e seis contas de exemplo na categoria 14. Custos soma as contas da categoria 14 **não canceladas, com vencimento no período, pagas ou não**; com filtro de loja, só as da loja; a conta sem loja só entra em "Todas as lojas". Dois cards novos: **Anúncios** e **Lucro depois dos anúncios** (o lucro dos pedidos menos os anúncios, vermelho se negativo); com pesquisa, categoria, grupo ou card ligado mostram "—" ("anúncio não se divide por pedido ou produto"). No mês atual, em todas as lojas: anúncios R$ 450,00 e lucro depois R$ 606,28; só na Desk Shope: R$ 300,00 e R$ 257,59. A barra e a conta de cada pedido não mudaram.
- **Oito cards, em duas linhas de quatro**, e o "No prejuízo" virou **"Abaixo da margem"** (pedido com margem menor que a mínima, os de lucro negativo incluídos; legenda "2 no prejuízo · mínima de 15%"; continua filtrando). Com 15%: os pedidos 3, 11 e 16. Na coluna Margem, a faixa entre 0 e a mínima fica na cor de atenção, com o title "abaixo da mínima de 15%"; o painel do pedido repete a nota.
- **Gráfico "Mês a mês"**, em abas no card da barra (a barra é a aba "Divisão do faturamento"): os 6 últimos meses terminando no atual, faturamento e lucro com a margem embaixo, e a comparação em texto com o mês anterior. **Só o mês atual vem dos pedidos; os 5 anteriores são dado de exemplo** (por mês e por loja, com um `shortcut:` no código; a tela diz isso).
- **Parâmetros de Vendas** (Configurações › Vendas): imposto padrão (4,00% de fábrica) e margem mínima (15,00%), de 0 a 100, gravados em `deskParametros` (`impostoPadraoPct`, `margemMinimaPct`); a mudança vai para o Registro de atividades ("Alterar os parâmetros de vendas"). Custos lê a margem mínima dali, e Configurar mostra "Margem mínima: 15%. Muda em Parâmetros de Vendas". O imposto ainda não é lido por ninguém: é para a calculadora de preços e a Margem de Contribuição.
- **"Custos do E-commerce" na lista de módulos do perfil do vendedor**, desmarcado de fábrica. Ainda não bloqueia nada: não há tela de permissões.

### Custos do E-commerce, entrega 2 (27/out/2026), com os ajustes do teste de 28/out — testada e aprovada pelo usuário em 29/out

**Custos do E-commerce: entrega 2 feita em 27/out, com os ajustes do teste de 28/out, testada e aprovada por ele em 29/out (§14.97).** Tela: `http://localhost:3000/vendas/pagina-vendas-custos-ecommerce.html`.
A entrega 1 e os ajustes do teste (§14.95, §14.96) seguem como estavam; o "pedido copiado" (o clone vira venda manual) ele aprovou em 26/out. O que a entrega 2 trouxe:
os 8 pedidos online ganharam **itens** (de Cadastros › Produtos, com o custo de cada um) e o **estado de
destino**; a **devolução aceita** (em andamento ou finalizada) entra na conta (valor devolvido, custo que volta do item revendável, perda do avariado, frete da
volta pago pela loja; a taxa do gateway não volta); a **comissão cai na proporção do que voltou quando a devolução abre dentro do prazo** (o prazo de devolução de
Parâmetros de Logística, contado da entrega), e a já liberada vira **estorno** no saldo e no histórico; o **vale de cortesia** sai da venda; a tela ganhou as colunas
Cortesia e Devolução (escondidas quando zero), o agrupar por Produto, Categoria e Estado de destino, os filtros de Produto e Categoria e a repartição dos custos por
item; e a página do pedido, o conserto do vale que paga tudo. **Mais dois ajustes aprovados por ele em 26/out:** o pedido online fica com a forma de recebimento e a
condição só de leitura ("pago na loja virtual"), e o pedido manual no cartão usa o gateway como o PDV (o padrão da forma se estiver habilitado na loja do pedido; senão
a primeira maquininha da loja; sem nenhuma, o Salvar bloqueia). **Regra da comissão com devolução, decidida por ele em 26/out:** dentro do prazo reduz na proporção,
fora do prazo a comissão fica inteira, a já liberada vira estorno, e o afiliado libera na entrega + o prazo de devolução.

**Os quatro ajustes de 28/out (§14.97, "Ajustes do teste"):** a **embalagem é por pedido**, não por unidade (5,00 / 8,00 / 0,00 uma vez por pedido; o pedido 1 foi de 321,26 para 356,26 e o 16 de 266,16 para 341,16; o campo `unidades` dos pedidos manuais saiu); a **devolução não traz de volta a parte paga com o vale de cortesia** (valor devolvido × (total − frete − cortesia) ÷ (total − frete); pedido 3: 334,90 e lucro −265,80; a comissão não muda); a caixa do pedido e o painel de Custos mostram, abaixo do "Valor devolvido", **uma linha por devolução com os nomes dos itens** (DV-0011: 1 Fone de Ouvido Bluetooth X200 e 2 Carregador Turbo 33W), com o número em link para o detalhe da devolução; e **uma caixa de pesquisa só** em Custos ("Pesquise por nº do pedido ou SKU": pedido, cliente, produto e SKU). O "Agrupar por" volta para a linha dos filtros a 1440 px; a 1280 px desce para a segunda linha, e **ele decidiu em 29/out deixar assim**, junto dos filtros. **Testados e aprovados por ele em 29/out.** No mesmo dia, a pedido dele: **número sozinho na pesquisa é só o nº do pedido** ("1" não traz mais os itens de SKU com 1).

### Custos do E-commerce, entrega 1 (21 e 22/out/2026) — testada e aprovada pelo usuário em 22/out

**A barganha (21/out).** Os prints e a ajuda do Olist mostraram que o módulo de lá não é cadastro de custos: é um relatório
do lucro de cada pedido online, com os custos que vêm das integrações. Ele aprovou: só as vendas online (PDV e balcão vão
para a Margem de Contribuição); a taxa do gateway calculada, e não digitada; a comissão de venda e a embalagem como colunas;
a embalagem por loja, nas configurações deste módulo (a calculadora lê dali); o imposto e o custo fixo fora; uma lista viva
em vez de painel com relatório e botão "gerar". Depois de uma pesquisa além do Olist (Bling, guias de margem de
contribuição), aprovou também: a devolução, a antecipação, o vale de cortesia, a margem em %, a barra de composição, o mês a
mês, os alertas de prejuízo e de produto sem custo, mais agrupamentos, o lucro depois dos anúncios, **uma conta só para o
lucro** em todo o sistema, a tela Parâmetros de Vendas e o módulo restrito por perfil. Ficou dividido em três entregas.

**O que nasceu** (§14.95). A tela `vendas/pagina-vendas-custos-ecommerce.html`: os 8 pedidos online, com venda, frete
cobrado, diferencial de frete, taxa do gateway, comissão, embalagem, custo, lucro e margem; os cards (os de alerta filtram);
a barra de composição; agrupar por Loja, Vendedor/Afiliado e Forma de pagamento; o painel do pedido; e ações › configurar
(situações, custo da compra ou médio, embalagem por loja). O pedido ganhou canal, frete pago pela loja, custo médio e
pagamento, e a página dele ganhou a caixa "Resultado do pedido". O bloco `RESULTADO DO PEDIDO` é a conta única, idêntico em
5 telas (a nova, o pedido, as duas de Comissões e o cadastro do cliente); o lucro antigo de Comissões saiu. O selo fechou em
60 suítes e 0 falhas; 4 de 4 defeitos injetados foram pegos.

**O teste dele (22/out).** Os testes passaram. Confirmou: "do mês" vai do dia 1 até hoje, e os cards somam a lista toda.
Pediu um ajuste para depois: o título da barra ("Para onde vai cada R$ 100 vendidos") não ficou claro, e a legenda deve
ficar organizada, com cada nome junto da sua cor e mais centralizada. Ele informou também que a InfinitePay deposita a
venda no cartão, mesmo parcelada, inteira no dia útil seguinte, já sem a taxa: o gateway da loja virtual já estava
cadastrado como "Antecipado" e com as taxas da tabela de 1 dia útil, então a taxa que a conta usa já é a cobrada.

### Gateways de Pagamento, entrega 2 e os ajustes do teste (20 e 21/out/2026) — testados e aprovados pelo usuário em 21/out

**Entrega 2: os cartões leem o gateway** (§14.93). Débito e crédito escolhem o gateway padrão em Formas de Recebimento e
mostram as condições dele só para leitura; no PDV o caixa escolhe a maquininha da loja e a bandeira, e taxa, prazo,
parcelas e repasse vêm do gateway. Pix e Boleto seguem como eram.

**Os ajustes do teste dele** (§14.94): o prazo é em **dias úteis** (a entrega 2 tinha posto dias corridos sem perguntar);
o nome é **InfinitePay**; o exemplo virou a configuração real da Desk, a **maquininha InfinitePay em quatro níveis** com as
taxas oficiais (Bronze habilitada; Prata, Ouro e Infinite desabilitadas), com débito por bandeira, e a loja virtual; e o
**desconto Pix/dinheiro no PDV**, igual à taxa do crédito à vista da maquininha da loja (3,15% na Bronze), só na parte à
vista, tirado com senha, com a chave em Configurações › PDV. O preço do produto já embute a taxa do cartão: quem paga à
vista recebe a taxa de volta como desconto.

Para ver:
- `http://localhost:3000/integracoes/pagina-integracoes-gateways.html` (os quatro níveis)
- `http://localhost:3000/vendas/pagina-vendas-pdv.html` (Pix com desconto, venda dividida, débito Visa × Elo)
- `http://localhost:3000/configuracoes/pagina-configuracoes-pdv.html` ("Pagamento à vista")
- `http://localhost:3000/configuracoes/pagina-configuracoes-formas-recebimento.html`

Ele testou tudo e deu ok. Respostas dele às confirmações: **a comissão é sobre o valor final, já com todos os
descontos, e o vale-compra não entra** (hoje entra: conserto na fila); **a loja virtual usa as mesmas taxas da Bronze** e
dá o mesmo desconto Pix (conserto na fila; a página pública mostra o Link de Pagamento mais caro, conferir na conta);
**os feriados nacionais móveis entram** (Carnaval, Sexta-feira Santa, Corpus Christi; conserto na fila), sabendo que venda
antes de feriado cai no dia útil seguinte. As decisões de quem construiu na entrega 2 (repasse Opcional desligado, venda
sem condição não fecha, padrão desabilitado cai no de fábrica, trocar o padrão pede senha) ficaram sem objeção.

### Gateways de Pagamento, entrega 1: a lista, a página, o menu e a conta (20/out/2026) — testada e aprovada pelo usuário no mesmo dia

**Gateways de Pagamento em Integrações** (§14.92), feito antes da F0 por decisão dele, no piso dos prints do Olist que ele
mandou. Dois tipos: **InfinityPay** (o gateway do roadmap, com a chave da API que nunca volta inteira à tela e pede senha,
testar conexão e o link de conciliação, simulados) e **Outro** (maquininha ou banco sem integração, com a tarifação à mão).
Cada gateway diz em que lojas vale e tem a tabela de condições comerciais dos cartões por bandeira e parcela (até 99
linhas, agrupada por bandeira). A conta financeira do gateway nasce com ele em Contas financeiras, e o item do menu
ganhou destino nas telas (44 de 55 itens, 88 telas).

Ele perguntou se a API de pagamento fica na vitrine. A resposta registrada: o checkout é a tela da vitrine, mas quem fala
com a InfinityPay é o servidor comum (a chave é segredo do servidor e não pode ir ao navegador do cliente), que recebe o
aviso de pagamento e cria o pedido e o título no ERP. O ERP guarda as configurações e as taxas.

Para ver:
- `http://localhost:3000/integracoes/pagina-integracoes-gateways.html` (abrir primeiro: cria os três exemplos)
- `http://localhost:3000/integracoes/pagina-integracoes-gateways-detalhe.html?id=1` (InfinityPay)
- `http://localhost:3000/integracoes/pagina-integracoes-gateways-detalhe.html?id=2` (Stone, tipo Outro, oito bandeiras)
- `http://localhost:3000/configuracoes/pagina-configuracoes-contas-financeiras.html`

Ele testou os seis pontos e deu ok. As escolhas de quem construiu, mostradas a ele na entrega e sem objeção: a chave
pede senha ao guardar, trocar ou apagar (incluir e alterar não); os obrigatórios por tipo; CNPJ com 14 números, sem
conferir os dígitos; "Diners Club" no lugar do "Dinners" do print.

### Vale-compra, entrega 3: o vale nasce da Devolução e da Comissão (20/out/2026) — testada e aprovada pelo usuário no mesmo dia. Com ela o Vale-compra fica concluído

**O vale nasce da Devolução e do pagamento de Comissão de afiliado** (§14.91). Na Devolução, "Vale-compra" deixou de
ser reservado: escolher a forma só anota, e o vale nasce ao finalizar, com o total da devolução, na loja do pedido.
Cancelar a devolução cancela o vale ainda intacto; vale já usado impede o cancelamento. Na Comissão, só o afiliado pode
receber em vale, sem bônus, e o pagamento nasce pago e aparece em Contas a Pagar já pago, só leitura, sem saída do Caixa.
O vendedor não vê a opção. O exemplo DV-0009 passou a ser do Bruno Carvalho, cliente do cadastro, para o fluxo poder
ser testado.

**O conserto do teste dele:** salvar a forma na DV-0009 se perdia ao sair, porque a devolução vivia só na memória da
página, e "Finalizar" ficava escondido em "Mais ações". A devolução passou a ser gravada no navegador (a lista lê o mesmo
gravado), e com Vale-compra salvo a tela diz que o vale nasce em Mais ações → Finalizar. Na revisão, finalizar com
alteração não salva passou a pedir que se salve antes.

Para ver:
- `http://localhost:3000/logistica/pagina-logistica-devolucao-detalhe.html?id=4` (Vale-compra, Salvar alterações, Mais ações → Finalizar)
- `http://localhost:3000/financas/pagina-financas-vale-compra.html`
- `http://localhost:3000/financas/pagina-financas-comissoes-detalhe.html?id=a1` (Realizar pagamento em Vale-compra)
- `http://localhost:3000/financas/pagina-financas-comissoes-detalhe.html?id=v1` (vendedor, sem a opção)

Ele testou os cinco pontos e deu ok, depois do conserto da gravação. As escolhas de quem construiu, mostradas a ele
na entrega e sem objeção: cancelar a comissão paga em vale segue a regra da devolução (vale intacto cancela junto, vale
usado impede); cancelar um vale direto no Vale-compra não desfaz a devolução nem o pagamento; e a troca de cliente
da DV-0009.

**Ficou de fora:** ao salvar uma devolução nova, o endereço continua `?venda=`, e recarregar abre um formulário em
branco (já era assim; ela abre pela lista).

### Vale-compra, entrega 2: o vale se usa (19 e 20/out/2026) — testada e aprovada pelo usuário em 20/out

**O vale se usa** (§14.90). No PDV, tudo ou uma parte, só o saldo da loja do PDV; no Pedido de Venda, desconta ao salvar,
e cancelar, excluir ou mudar a situação para Cancelado devolve, também em massa na lista de Pedidos. A forma de
recebimento passou a se chamar **Vale-compra** (a chave interna segue `valetroca`). A parte paga com vale vira **título
já recebido** em Contas a Receber, **sem entrar no Caixa**. Na revisão, excluir o pedido e cancelar à mão, que não
devolviam o vale, passaram a devolver.

Para ver:
- `http://localhost:3000/vendas/pagina-vendas-pdv.html` (caixa na Desk Shope, venda para a Marina Duarte, R$ 50,00 do vale)
- `http://localhost:3000/vendas/pagina-vendas-pedidos-detalhe.html?id=1&editar=1` (100 em "Usar do vale", salvar, cancelar ou excluir)
- `http://localhost:3000/financas/pagina-financas-contas-receber.html?busca=vale-compra`
- `http://localhost:3000/configuracoes/pagina-configuracoes-formas-recebimento.html`

Ele testou e deu ok, e confirmou as cinco escolhas de quem construiu: um título por uso do vale; "Estornado" e
"Perdido" no histórico do vale; o limite de crédito do pedido olhando só o que falta depois do vale; o vale como nota
no fechamento do caixa, sem contagem; e o cliente do Pedido achado pelo nome (na produção, pelo número do cadastro).

### Vale-compra, entrega 1 e os ajustes do teste (19/out/2026) — testada e aprovada pelo usuário no mesmo dia

**Vale-compra, entrega 1 e os ajustes do teste dela** (§14.89). O vale é saldo do
cliente, só vale na loja que o emitiu, tem validade ajustável (180 dias de fábrica) e fica em Finanças, depois de
Comissões Afiliados. A lista tem indicadores que filtram ao clicar, busca, loja, origem e abas por situação; clicar na
linha abre o painel lateral com o resumo e "Ver vale completo". A página do vale tem usos, histórico, Cancelar e Reativar
(com senha). O cadastro do cliente ganhou a aba Vale-compra, e Configurações → Cadastro de clientes, a validade.

**A barra de paginação padrão** entrou também em Comissões Afiliados, Reposição, Transferência Entre Estoques e Metas e
Performance, a pedido dele. Em Comissões, a planilha e a impressão levavam a tabela das inscrições quando havia inscrição
pendente; agora levam a lista.

Para ver:
- `http://localhost:3000/financas/pagina-financas-vale-compra.html`
- `http://localhost:3000/financas/pagina-financas-comissoes.html`
- `http://localhost:3000/estoque/pagina-estoque-reposicao.html` (já abre com duas páginas)
- `http://localhost:3000/estoque/pagina-estoque-transferencia.html`
- `http://localhost:3000/vendas/pagina-vendas-metas.html`

Ele testou tudo (Vale-compra, Comissões, Reposição, Transferência e Metas) e deu ok, e confirmou as três escolhas de quem
construiu: a busca de cliente por nome, CPF/CNPJ ou e-mail; o "Voltar" da página do vale com os filtros da lista; e o uso
de exemplo do VC-3 no dia do Pedido nº 10.

As seções abaixo são o PROGRESSO.md de 19/out/2026, inteiro.

### Onde paramos

**O usuário testou a entrega 1 do Vale-compra e pediu ajustes: feitos e esperando o teste dele** (§14.89, "Ajustes do teste"). Na lista de Vale-compra
(`http://localhost:3000/financas/pagina-financas-vale-compra.html`): (1) **clicar na linha abre um painel lateral** com o resumo do vale (cliente, loja,
origem, valor, usado, saldo, emitido, vence e os três últimos usos) e o botão "Ver vale completo", que leva os filtros e o "Voltar" devolve; Cancelar e
Reativar continuam só na página do vale; (2) **os três indicadores filtram a lista** (clicar de novo desfaz; combinam com busca, loja e origem; o recorte
vai e volta no endereço); (3) **a barra de paginação padrão** no rodapé. A mesma barra entrou, a pedido dele, em **Comissões Afiliados** (só a lista
principal), **Reposição**, **Transferência Entre Estoques** e **Metas e Performance**, sempre com a contagem e o total do filtro inteiro. Em Comissões a
planilha e a impressão levavam a tabela errada (a das inscrições, quando havia inscrição pendente); agora levam a lista. Para ver, além da lista de
vales: `http://localhost:3000/financas/pagina-financas-comissoes.html`, `http://localhost:3000/estoque/pagina-estoque-reposicao.html`,
`http://localhost:3000/estoque/pagina-estoque-transferencia.html` e `http://localhost:3000/vendas/pagina-vendas-metas.html` (a barra fica embaixo da tabela;
Reposição já mostra duas páginas, 18 bases com 10 por página). Verificação: `teste_vale_compra.py` (317 asserções, com o painel, os indicadores e a paginação), `teste_comissoes.py` (256), `teste_transf_conferencia.py` (87), `teste_metas.py`, a suíte nova `teste_reposicao.py` (17), `teste_planilha.py`, `teste_esc_painel.py` e `teste_barra_tabelas.py` (89) verdes; 22 defeitos injetados numa cópia e os 22 pegos; selo verde, com 55 suítes e 5.956 asserções.

**Vale-compra, entrega 1 de 3: feita e esperando o teste do usuário** (§14.89). O vale nasce à mão e se vê. É o desenho que ele aprovou em 19/out
(mantido depois de saber que o Olist usa código): o vale é **saldo do cliente**, sem código, e **só vale na loja que o emitiu**; a **validade é
ajustável**, 180 dias de fábrica, e o vencido reativa com senha; o menu é **Finanças**, logo depois de Comissões Afiliados. O que foi construído:

- **A lista** (Finanças → Vale-compra): saldo em vales, os que vencem em 30 dias e os vencidos com saldo; busca por cliente, documento ou número,
  loja, origem e abas por situação com contagem; o vencido em vermelho ("vencido há N dias"); a linha abre a página do vale. **Incluir vale**
  (cortesia): cliente pela busca padrão, loja, valor e motivo, com o vencimento (hoje mais o prazo) à vista antes de confirmar, e senha.
- **A página do vale**: dados, usos e histórico; **Cancelar** (só com saldo, com motivo e senha) e **Reativar** (só o vencido, vencimento novo de
  hoje mais o prazo, com senha). O "Voltar" leva a lista de volta com os mesmos filtros.
- **A aba Vale-compra no cadastro do cliente**: saldo por loja, os vales dele e o link "Ver em Vale-compra"; funciona em modo leitura.
- **Configurações → Cadastro de clientes → Vale-compra**: a validade do vale, de 1 a 3650 dias; mudar o prazo não muda os vales que já existem.
- **Cinco vales de exemplo** nascem uma vez por navegador (R$ 170,00 em vales disponíveis, 1 vencido de R$ 50,00, 1 usado, 1 cancelado); as três
  ações novas (`valeCompraIncluir`, `valeCompraCancelar`, `valeCompraReativar`) entraram no catálogo de 17 telas, com senha por padrão.

Para ver: `http://localhost:3000/financas/pagina-financas-vale-compra.html`. Conferir: o VC-1 (Camila Rêgo) vencido, em vermelho; abri-lo e reativar
(a senha do protótipo é qualquer texto); incluir um vale e ver o vencimento no painel antes de confirmar; cancelar um disponível; mudar a validade em
Configurações e ver que os vales que existem não mudam; abrir o cadastro da Marina Duarte e ver a aba Vale-compra. Verificação: `teste_vale_compra.py`
(223 asserções), 23 defeitos injetados numa cópia e os 23 pegos; selo com 54 suítes e 5.787 asserções.

**Entregas que faltam:** (2) o vale se usa, no PDV e no Pedido de Venda, em parte se o cliente quiser, com a sobra valendo, e Formas de Recebimento;
(3) o vale nasce da Devolução e do pagamento de Comissão. Nada de PDV, Pedidos, Devolução, Formas de Recebimento, Contas a Receber nem do
"Vale-troca" reservado foi mexido agora. As escolhas que couberam a quem construiu estão em "Esperando decisão".

**Duas entregas de 19/out, testadas e aprovadas pelo usuário no mesmo dia**, junto com os dois ajustes da 2f. Ele decidiu deixar como estão as 3 telas que a varredura não resolveu e o código cortado em 1280 nos itens da Ordem de Compra e do Pedido (ver "Decidido, e ainda não feito de propósito").

**A. O exemplo de Comissões nasce também em navegador que já tinha pagamento** (§14.87). O usuário não viu os três
pagamentos da Marina Costa porque o navegador dele já guardava pagamentos dos testes da 2b e da 2c, e o bloco do exemplo
saía assim que a chave existia. Agora o exemplo tem marca própria (`deskComissoesExemplo`) e **acrescenta sem apagar**:
navegador com pagamento gravado ganha os três ao fim; navegador que já tinha os três antigos não duplica; excluído ou
cancelado, não volta; limpar o navegador traz de volta. O bloco é o mesmo nas seis telas.

**B. A varredura da barra de rolagem** (§14.88). Das **25 telas** com tabela rolando a 1280px, **22 foram consertadas**, todas
pelo mesmo CSS de Comissões (o `min-width` fixo sai, a coluna de texto e o cabeçalho quebram linha, o número fica numa linha),
sem precisar de mais nada. **3 não cabem só com o bloco e ficaram como estavam, esperando decisão dele:** Necessidades de
Compra, CRM e Metas (o que as segura é texto que não quebra: SKU, selos e linhas de apoio). **Segunda rodada, no mesmo dia:**
a tabela dos itens (`.itens-table`) dos detalhes da Ordem de Compra, do Pedido de Venda e do Rastreamento ganhou o mesmo
bloco, o detalhe do Controle de Estoques com registro aberto também cabe, e a data com hora de Conferência de Saída e de
Separação não quebra mais entre a data e a hora. A suíte nova, `teste_barra_tabelas.py`, mede as 83 telas e esses quatro
detalhes com registro aberto, a 1280 e a 1440, e exige que as 3 pendentes continuem como relatadas. Para ver uma
tela consertada: `http://localhost:3000/estoque/pagina-estoque-ordens-compra.html` (a tabela cabe no cartão, sem barra
embaixo; o mesmo vale para Contas a Pagar, Devolução e Pedidos de Venda).

**Antes disso, Comissões 2f, os pagamentos vencidos: testada e aprovada pelo usuário em 19/out** (§14.87), com a decisão B dele
de 15/out. A conta de comissão vencida **nunca se cancela sozinha**. A lista de Comissões Afiliados ganhou o quadro
**"Pagamentos vencidos"** (o mais atrasado primeiro, com os dias de atraso em vermelho) e três saídas: **dar baixa**
(abre a conta em Contas a Pagar com o painel da baixa aberto, e o pago volta para Comissões), **reprogramar** (o
vencimento novo, de hoje em diante; a conta muda de data em Contas a Pagar, e o histórico guarda de quando para
quando) e **cancelar** (o valor volta ao saldo, com senha). A conta do afiliado mostra "vencido há N dias" e, para o
cliente afiliado, o que a vitrine vai mostrar: **Disponível, Em pagamento e Pago** ("em atraso" quando vencido).
**Cancelar sozinho** é opção em Configurações → Cadastro de clientes → Programa de afiliados, **desligada**, com o
prazo em dias; ligada, só cancela o que não teve nenhuma baixa. Reprogramar entrou no catálogo de ações (Registro de
atividades), sem senha por padrão. Os dois ajustes que ele pediu no teste (o calendário no reprogramar e o espaço dos filtros do histórico) estão feitos e esperam a olhada dele.

Para dar o que ver, **três pagamentos de exemplo da vendedora Marina Costa** nascem sozinhos no navegador, contados
a partir de hoje: R$ 50,00 vencido há 12 dias, R$ 30,00 vencido há 4 e R$ 40,00 que vence em 5. Eles aparecem em
Contas a Pagar como COM-1 a COM-3, descem R$ 120,00 do saldo da Marina, e o Início soma as contas de comissão ao
número de contas a pagar atrasadas. **Achado no caminho:** o link do painel do fornecedor para Contas a Pagar
escondia a conta que vence no mês seguinte (a lista abria em "vencem neste mês"); está consertado. Para ver:
`http://localhost:3000/financas/pagina-financas-comissoes.html`, o quadro fica logo abaixo de "Pagamentos solicitados".

O balanço do projeto continua na seção "Balanço de 15/out/2026", logo abaixo de "Onde estamos".

**Histórico de Comissões sem barra de rolagem, e com filtro por tipo (2e): feito e esperando o teste do
usuário** (§14.86). A tabela do histórico rolava (até em 1440px); agora nenhuma tabela das telas de
Comissões rola de 1180px para cima, e o cabeçalho "Efeito no saldo" virou "Efeito". O histórico ganhou o
filtro por **tipo** (inscrição, venda, comissão, saque, pagamento, lançamento), junto de mês e ano, na conta
e no cadastro do cliente. **A regra "tabela sem barra a partir de 1280px" já existia na skill de QA e foi
reforçada** (design system, skills e a suíte). O levantamento das outras telas achou **25 de 83** com tabela
que rola em 1280px (em 1440, nenhuma); estão em "Esperando decisão".

**Comissões, ajustes do histórico (2d): feitos e esperando o teste do usuário** (§14.85). Ele testou a 2c e
pediu três coisas, as três feitas:

- **Data inicial e final no topo da conta do afiliado**, no lugar de mês e ano: o resumo, os pedidos, os
  lançamentos e os pagamentos passam a ser os do período. Abre no mês inteiro, aceita o que a lista manda
  (`?mes=` e `?ano=`), usa o calendário de Movimentação de Estoque e escreve o período sob o título, para sair
  no papel. "Mês atual" volta ao mês inteiro.
- **O histórico, melhorado, com filtro só de mês e ano** (fica embaixo, no próprio bloco): cada acontecimento
  tem o tipo, o valor, o **efeito no saldo** (+ entra, − sai) e o **saldo depois dele**, que fecha com o saldo
  de hoje linha a linha; pedido e conta a pagar viram link; entraram a comissão a liberar, a vencida, o saque
  aprovado e o pagamento excluído com o valor voltando.
- **O histórico no cadastro do cliente**: o que ele viu faltar. O cadastro só tinha o resumo (o combinado na
  barganha); agora a aba Afiliado mostra também o histórico, o mesmo da conta em Comissões, lido de lá, com o
  mesmo filtro de mês e ano e funcionando com o cadastro em modo leitura.

**Comissões, entrega 2c: feita e esperando o teste do usuário** (§14.84), com a barganha que ele aprovou em
15/out. A conta do afiliado ganhou o **Histórico** de todos os meses (inscrição, aprovação, vendas, comissões
liberadas, saques, pagamentos, baixas, cancelamentos e lançamentos). O cliente afiliado **pede o saque na
vitrine**, a partir do mínimo de Configurações (R$ 50): o pedido chega no quadro "Pagamentos solicitados" da
lista, e aprovar faz nascer a conta a pagar (recusar pede motivo). A **baixa em Contas a Pagar volta para
Comissões**: o pagamento aparece como pago, a conta continua paga ao recarregar, e o estorno desfaz. O cadastro
do cliente ganhou a **aba Afiliado** (loja, situação, comissão, saldo, pagamentos e o link para a conta), e o do
vendedor, o link para a conta dele. **E a limpeza**: o desvio para o Inventário saiu de 18 telas.

**Segunda rodada do teste de Comissões (15/out), consertada** (§14.82). O usuário quer o dropdown sempre para
baixo, mesmo com a tela baixa: agora ele abre para baixo e a página rola até o menu aparecer inteiro, também em
lista curta (para cima só dentro de painel lateral ou modal). E cancelar ou excluir a conta de comissão em Contas
a Pagar não gravava: a conta voltava, refeita a partir do pagamento. Agora cancelar cancela o pagamento em
Comissões (o valor volta ao saldo e a conta fica cancelada no histórico), reativar desfaz, e excluir tira os dois.
Ele testou e a conta cancelada não apareceu em "canceladas", embora o valor tivesse voltado: o Voltar do
navegador trazia a lista da memória, de antes do cancelamento. Contas a Pagar e Comissões passaram a recarregar
quando voltam da memória (§14.83).

**O usuário começou a testar Comissões Afiliados em 15/out e trouxe três pontos, consertados** (§14.81):

- **O menu de filtro abria para cima**, por cima dos indicadores, quando a barra ficava no pé da janela.
  Correção de componente, nas 81 telas que têm o dropdown: antes de abrir para cima, a página rola o que
  faltar; para cima só quando não rola mais, ou dentro de painel fixo.
- **A conta de comissão, editada em Contas a Pagar, voltava ao valor de Comissões.** O valor é de
  Comissões Afiliados: em Contas a Pagar ele fica travado, com o caminho de volta, e Comissões ganhou
  "cancelar" no pagamento, para refazer com o valor certo.
- **O item "Vendas Afiliados" saiu do menu**: abria a mesma tela de Pedidos de Venda. As vendas
  afiliadas seguem no filtro de origem de Pedidos, e Comissões Afiliados leva até lá.

**Comissões Afiliados, entregas 2a e 2b: feitas e esperando o teste do usuário** (§14.79 e §14.80). Duas telas novas
em Finanças: a lista, com uma linha por quem recebe comissão (vendedor do cadastro ou cliente aprovado
como afiliado de uma loja), e a conta do afiliado, nas linhas do Olist. O cliente pede pela vitrine,
aceitando as regras da loja; a aprovação é no quadro "Inscrições aguardando", e há "Incluir afiliado"
para convite. O percentual é por loja, em Configurações → Cadastro de clientes (Programa de
afiliados). O vendedor não gera link: vende pelo ERP. Editar, excluir e lançar comissão à mão pedem
motivo e senha. **Na 2b**, "realizar pagamento" na conta do afiliado: não passa do saldo de hoje,
pede senha, desce o saldo na hora e faz nascer a conta em Contas a Pagar, com o vendedor ou o cliente
afiliado como favorecido e a categoria nova "Comissões de vendedores e afiliados".

**Vendas Afiliados, entrega 1: testada pelo usuário em 14/out** (§14.78). Ele achou um defeito, a
barra de filtros quebrando de linha ao escolher a origem, que está consertado e espera o teste dele. A venda por link é
Pedido de Venda. A lista ganhou o filtro de origem e a marca "indicação de" na linha e no painel; o
item "Vendas Afiliados" do menu abria a lista filtrada nas vendas afiliadas (saiu do menu em 15/out); a página do pedido mostra quem indicou, num campo que não se digita. A aba Comissões passou
a seguir a regra de quem recebe: aplicava 5% e "integral no faturamento" a qualquer vendedor, e o
botão Faturar prometia liberar a comissão a todos. A entrega 2 é Comissões Afiliados.

Decidido pelo usuário em 14/out, com 12 prints de Comissões do Olist (lista por vendedor, impressão,
período por mês, conta do vendedor com pendentes, editar e excluir comissão, outro lançamento de
crédito ou débito, realizar pagamento) e os textos dos (i) das colunas:

- **Venda por link é Pedido de Venda**, com o mesmo funil. O pedido chega da vitrine dizendo que foi
  indicação e de quem; gerar o link e "minhas indicações" são da vitrine, fora do ERP. O item
  "Vendas Afiliados" do menu saiu em 15/out (abria Pedidos filtrado); a tela nova é só Comissões Afiliados,
  em Finanças, que lê os pedidos e cobre cliente afiliado e vendedor.
- **Afiliado é cliente aprovado** no cadastro (programa com aprovação). **Percentual padrão** em
  Configurações; o vendedor segue a regra do cadastro dele.
- **A comissão do link libera com o pedido entregue e 7 dias sem devolução**; devolução cancela.
- **O link vale 30 dias** (pedido do usuário; a recomendação era 7). O último link clicado vale, e
  compra pelo próprio link não gera comissão.
- **Pagar a comissão gera conta a pagar.** Crédito na loja fica para depois: é o vale-troca que
  Devolução, Formas de Recebimento e PDV já deixam reservado, e entra quando esse submódulo existir.
- **Lucro = venda − custo médio dos produtos − comissão.** Frete fora (quem foi indicado paga) e
  imposto fora (ainda não há nota fiscal).

- **Pagar gera a conta a pagar e o saldo de comissão desce na hora**; se a conta for cancelada, o
  valor volta. Contas a Pagar passa a aceitar vendedor e cliente afiliado como favorecido.
- **Uma pessoa recebe por pedido**, a indicação só chega pelo link (ninguém a digita), e o vendedor
  também gera link na vitrine, com a regra do cadastro dele.
- **A lista de Comissões Afiliados é enxuta** (opção B), com as colunas que forem necessárias. A conta
  inteira do afiliado, nas 9 linhas do Olist, fica ao abri-lo e no relatório impresso; os textos dos
  (i) viram a explicação de cada linha ("Comis. vencidas" = comissões vencidas ainda não pagas).
- **Editar, excluir e lançar comissão à mão** pede motivo, fica no histórico e entra em Confirmações
  com senha.
- **Vale-compra (crédito na loja) depois**, como submódulo próprio: liga o vale-troca que Devolução,
  Formas de Recebimento e PDV deixam reservado, e o pagamento de comissão como crédito.

- **Onde se aprova o afiliado** (usuário, 14/out): no ERP, dentro de Comissões Afiliados. O cliente
  pede pela vitrine, aceitando as regras da loja, e o botão de gerar link só aparece depois de
  aprovado. Há também "Incluir afiliado", para convite, escolhendo um cliente que já está no cadastro.
  O painel adm da vitrine não existe: pela arquitetura, a vitrine é só catálogo, carrinho e checkout.
- **O vendedor não gera link** (usuário, 14/out): ele tem acesso ao ERP e vende pelo pedido ou pelo
  PDV. O link é sempre de cliente afiliado.
- **O percentual do afiliado é por loja** (usuário, 14/out): cada vitrine tem as suas regras e a sua
  comissão.

**As melhorias do estoque (E2, E8 e E10 da lista) estão feitas e esperam o teste do usuário**,
junto com as da venda (V2, V3 e V5) e as de Finanças (F1 a F4), entregues antes no mesmo dia. Ele
mandou seguir a lista grupo a grupo; sobre Finanças, voltou com um ponto só, a barra de rolagem na
tabela de Caixa e Bancos, que entrou nesta entrega.

**O usuário já testou o estoque e voltou com três pontos. Os três estão feitos, e os dois últimos
esperam o teste dele.**

- **O link do Kit Home Office** abria uma lista vazia em Entrada de Notas. Era defeito, está
  consertado e ele deu ok (§14.58, no fim).
- **"Itens Bloqueados" passou a se chamar "Tratamento de Perdas"** (§14.59). Barganhado e fechado
  por ele em 12/out. Muda o nome da tela; "bloqueado" segue sendo a situação do saldo, e o arquivo
  continua `pagina-estoque-itens-bloqueados.html`.
- **A chegada da transferência virou conferência** (§14.60). Aprovado por ele em 12/out, com a
  opção (a): ao fechar com falta, a conferência pergunta se o resto ainda vem (segue em trânsito) ou
  se faltou (vai para Tratamento de Perdas, como falta a auditar).

**Ele testou a conferência e pediu um ajuste na baixa de Tratamento de Perdas, que está feito**
(§14.61): o campo abre em branco, o zero digitado vale como resposta, e o motivo da perda é o da
operação que criou o bloqueio.

**Em 13/out ele voltou com mais dois pontos de Tratamento de Perdas, e os dois estão feitos**
(§14.62): a linha dos Resolvidos abre o painel do bloqueio que saiu da fila, e o que se cadastra em
Configurações → Motivos de Perda passou a valer na baixa. Ele também mandou seguir a lista de
melhorias.

**Movimentação de Estoque é tela nova, feita em 13/out e à espera do teste dele** (§14.63). Ele
pediu em 12/out, com quatro prints de um kardex: o histórico individual de cada produto, do saldo de
antes até o saldo de hoje, com o documento inteiro de cada movimento. É só consulta. O item entrou no
menu de Estoque das 81 telas, logo depois de Controle de Estoques.

**Ele testou no mesmo dia e voltou com dois pedidos, que estão feitos e esperam o teste dele**
(§14.65): o produto passou a ser a busca padrão do sistema, no lugar da lista de escolha, e o período
ficou obrigatório, abrindo no mês atual.

**Ele confirmou os dois e mandou tirar a aba "Lançamentos" da página do produto, o que está feito e
espera o teste dele** (§14.66). O histórico do produto mora só na Movimentação de Estoque. A página
do produto, em Controle de Estoques, ficou com os indicadores, Endereços, Reservas e "Incluir
lançamento", e chega ao histórico pelo botão "Movimentações".

**No fim de 13/out ele testou o que saiu no dia, deu ok em tudo (inclusive no que a outra conversa
entregou) e fechou o que estava aberto.** As setas do teclado valem em toda busca de produto (feito,
§14.70). O filtro com data inicial e final fica onde já está. O kit na compra tem regra. O envio ao
GitHub voltou a ser feito a cada entrega; só a publicação na Cloudflare continua parada. Os links do
chat que não trazem o navegador para a frente ele vai olhar antes de mexermos. **O trabalho segue
numa conversa só**, e ele mandou seguir a fila do item 1 ao 6, começando pela página de detalhe
abrir o registro clicado.

**"Abrir o registro clicado" está feito onde valia a pena, e o resto da lista de melhorias saiu da
fila.** O usuário testou em 13/out e deu ok nas setas da busca, no "Ver cadastro completo" dos cinco
cadastros (§14.71) e na página da ordem de compra (§14.72). Na mesma conversa viu que quase tudo o
que restava esbarrava em dado de exemplo que não bate entre as telas, e decidiu: **os exemplos das
telas prontas ficam como estão, a tela nova já nasce no padrão, e corrige-se só o que precisa**
(§14.73). O que precisava era Pedidos de Venda: a lista mandava o número e a página ignorava. Está
feito e espera o teste dele, junto com o botão "Abrir o romaneio", que não mandava o id.

**O primeiro item da fila nova está feito e espera o teste dele** (§14.74). Parâmetros de estoque
tinha nove seções, e cinco não eram de estoque. Agora são duas telas: Parâmetros de estoque e
Parâmetros de logística. O bloqueio de cliente em atraso foi para Configurações do cadastro de
clientes, por decisão dele. Na mesma resposta ele tirou da fila as cópias do número da meta (R6),
pelo mesmo motivo dos outros alinhamentos de exemplo.

**A impressão em formato de relatório está nas 19 telas que imprimem** (§14.75 e §14.76). O usuário
testou o piloto de Ordens de Compra em 14/out, aprovou a folha como estava e mandou seguir. Nas 15
listas, a folha sai com título, data, quem emitiu, os filtros que estavam valendo e a quantidade,
sem caixa de seleção, seta de ordenação, abas nem indicadores; nos 4 documentos (Conferência, Nota
de Entrada, Ordem de Compra e Pedido de Venda), com a data e quem emitiu, mantendo o título da
página. Espera o teste dele nas outras listas.

**A segunda varredura está feita e os achados, consertados; testados e aprovados pelo usuário em 14/out** (§14.77).
Inventário, Acerto, PDV com caixa aberto e a contagem da Conferência de Entrada foram percorridos do
começo ao fim. Saíram seis defeitos e três decisões; ele mandou seguir as sugestões: entrada de
acerto em qualquer depósito, aviso do desconto da venda no campo, e uma confirmação por divergência
na conferência, como já era. O próximo passo, combinado com ele, é a barganha dos módulos novos.

**O `selo.py` voltou a fechar.** A suíte `teste_cad_melhorias.py` travava a rodada porque a prova por
defeitos injetados foi interrompida quando a conversa caiu, e o defeito ficou no arquivo de verdade
(a lixeira da aba nova não removia o produto). O arquivo foi restaurado, o teste ganhou teto no laço
que ficava preso, e a prova passou a rodar numa cópia das telas, fora do projeto (§14.67).

**A lista de melhorias chegou aos cadastros.** O usuário mandou seguir em 13/out, e o primeiro item,
C2 (o painel do fornecedor), está feito. Ele testou, deu ok no resto e pediu uma mudança: a lista
dos produtos sair do painel lateral e virar a aba "Produtos Fornecidos" dentro do cadastro do
fornecedor. Está feita e espera o teste dele (§14.67). Faltam C3 a C8.

**Ainda em 13/out ele voltou com um defeito e dois ajustes, e os três estão feitos e esperam o teste
dele** (§14.68). O Esc não fechava o painel lateral nos cadastros: medido nas 81 telas, eram 42
painéis em seis módulos, e o conserto foi de componente, nas 61 telas que têm painel. O campo de
produto da Movimentação de Estoque ganhou o "x" que tira o produto, e as sugestões de produto do PDV
ficaram com a cara da busca padrão.

**Três assuntos ele quis conversar antes de mexer, respondeu no mesmo dia, e os três estão feitos e
esperam o teste dele** (§14.69). O menu passou a seguir a sequência de trabalho, nas 81 telas, com a
regra escrita para módulo novo. Nos cinco cadastros com página própria, o painel traz "Ver cadastro
completo" e o "Editar cadastro" fica no topo da página. E a caixa de busca de produto do PDV ficou
no formato das outras.

**Duas conversas mexeram no projeto ao mesmo tempo em 13/out**: uma no painel dos resolvidos de
Tratamento de Perdas, outra na Movimentação de Estoque. Cada uma fez o commit só do que era dela, e
o selo completo rodou no fim, com as duas entregas no disco.

Dois itens do grupo da venda não entraram, e o motivo é o mesmo: o exemplo da tela de destino não
tem o registro. V4 (do painel de Metas para os pedidos do mês) e L4 (do Rastreamento para a conta a
receber e o romaneio) esperam o alinhamento dos dados de exemplo, que virou os itens X4 e X5.

A impressão em formato de relatório segue analisada e por fazer: ele pediu para deixar para depois.

### Onde estamos

| etapa | o que mede | hoje |
|---|---|---|
| **Protótipo** | itens do menu que já têm tela HTML validada | **43 de 55 (78%)**, em 86 telas |
| **Produção** | o que já virou sistema de verdade | **não começou** |

Os 78% medem só o protótipo. Nenhuma tela virou sistema de verdade ainda. As fases de produção
(F0 a F8) estão em `docs/arquitetura-roadmap-desk-company.md`.

Eram 80 telas e 41 de 55 itens com tela até 12/out/2026.

| módulo | com tela | falta |
|---|---|---|
| Início | 4 de 4 | nada |
| Cadastros | 12 de 13 | Relatórios de Cadastros |
| Estoque | 13 de 14 | Relatórios de Estoque |
| Vendas | 4 de 8 | Notas Fiscais, Margem de Contribuição, Custos do E-commerce, Relatórios de Vendas |
| Logística | 5 de 6 | Relatórios de Logística |
| Finanças | 4 de 5 | Relatórios Finanças |
| Integrações | 0 de 4 | Marketplaces e Hubs, Emissão de Notas Fiscais, Gateways de Pagamento, Relatórios de Integrações |
| Configurações | hub com 19 telas | Formas de pagamento (a lista fiscal da NF-e) |

O detalhe de cada tela está em `docs/mapa-modulos-desk-company.md`.

### Balanço de 15/out/2026

Pedido do usuário no fim da semana: o que existe, o que ganhamos, quanto falta e quando termina. Os números
são medidos (telas, itens de menu, suítes, commits). A projeção é estimativa, com a premissa dita ao lado.

### O que existe

| | hoje |
|---|---|
| Telas de protótipo | 86 (85 telas e o molde de referência) |
| Itens de menu com tela | 43 de 55 itens (78%) |
| Telas que faltam para fechar o menu | cerca de 20 (12 itens × 1,5 tela, a média das já feitas) |
| Produção (o sistema de verdade) | **0%**: não começou |
| Verificação | 54 suítes, 5.787 asserções, 442 defeitos injetados de propósito e pegos, 2 auditorias nas 86 telas |
| Documentação | design system até a §14.89 |
| Trabalho | 88 commits desde 06/out; o projeto tem 32 dias (14/set a 15/out) |

### O que ganhamos desde 12/out (80 telas e 41 de 55 itens)

- **+4 telas e +2 itens de menu**: Movimentação de Estoque, Parâmetros de logística, e Comissões Afiliados
  (lista e conta do afiliado). O protótipo foi de 75% para 78%.
- **O programa de afiliados inteiro**: a venda por link é Pedido de Venda, a comissão segue a regra de quem
  recebe, o cliente pede para ser afiliado e a aprovação é em Comissões, o percentual é por loja, o saque é
  pedido na vitrine e vira conta a pagar, a baixa volta como "pago", e a conta tem histórico com saldo, período
  por data inicial e final e filtro por tipo, mês e ano. O cadastro do cliente mostra o mesmo histórico.
- **Os detalhes abrem o registro clicado** (cadastros, ordens de compra, pedidos de venda).
- **Impressão em formato de relatório** nas 19 telas de lista e de documento.
- **A segunda varredura**: seis defeitos de Inventário, Acerto e PDV consertados.
- **Regras novas de interface**: todo menu de filtro abre para baixo (81 telas) e a tabela não rola na
  horizontal de 1280 px para cima (regra reforçada; das 25 telas antigas que não cumpriam, 22 foram consertadas em 19/out e 3 esperam decisão).
- **Limpeza**: o desvio morto para o Inventário saiu de 18 telas.
- **Verificação**: de 50 para 52 suítes, de 5.090 para 5.344 asserções.

### Módulos: prontos e faltantes

| módulo | itens com tela | telas | falta |
|---|---|---|---|
| Início | 4 de 4 | 4 | nada |
| Cadastros | 12 de 13 | 17 | Relatórios de Cadastros |
| Estoque | 13 de 14 | 18 | Relatórios de Estoque |
| Vendas | 4 de 8 | 6 | Notas Fiscais, Margem de Contribuição, Custos do E-commerce, Relatórios de Vendas |
| Logística | 5 de 6 | 10 | Relatórios de Logística |
| Finanças | 4 de 5 | 10 | Relatórios Finanças |
| Integrações | 0 de 4 | 0 | Marketplaces e Hubs, Gateways de Pagamento, Emissão de Notas Fiscais, Relatórios de Integrações |
| Configurações | hub (1 item) | 20 | a lista fiscal da NF-e (Formas de pagamento) |

**Fora da contagem de 55**: o Vale-compra (decidido em 14/out; as 2 telas da entrega 1 e a aba do cliente estão feitas), a vitrine da Desk Shope (F3, app
separado, sem protótipo aqui) e as Ordens de Serviço da Desk Tech (F7, sem protótipo).

### Onde cada fase do roadmap está

| fase | protótipo | produção |
|---|---|---|
| F0 Fundação técnica | n/a | não começou (sem contas de Supabase e Cloudflare, por decisão dele) |
| F1 Acesso e Core | Dashboard, Interface do usuário, Confirmações com senha, Registro de atividades | não |
| F2 Cadastros base | 12 de 13 itens | não |
| F3 Vitrine MVP | **não existe**: a vitrine é outro app | não |
| F4 Fulfillment | Separação, Conferência de Saída, Expedição, Rastreamento, Devolução | não |
| F5 Estoque e Financeiro | Estoque 13 de 14, Finanças 4 de 5 | não |
| F6 Lançamento | n/a | não |
| F7 Réplica Desk Tech | **não existe**: Ordens de Serviço | não |
| F8 Pós-MVP | feito adiantado: CRM, PDV, Metas, Comissões; falta NF-e, Marketplaces, Relatórios, Margem, Custos | não |

Dos 12 itens que faltam, **só Gateways de Pagamento está no caminho do MVP** (F0 a F6). Os outros 11 são
pós-MVP (F8) pelo próprio roadmap. Para vender, o protótipo está praticamente completo; o que não existe é o
sistema de verdade.

### Projeção (estimativa)

- **Protótipo do menu inteiro.** Premissa: cada item novo leva de 1 a 3 dias (barganha, construção e uma a
  duas rodadas de teste dele), mais cerca de 7 dias dos itens já decididos (vale-compra, pagamentos vencidos,
  varredura da barra). São de 19 a 43 dias de trabalho. A partir de 19/out: **mais cedo, 13/nov; mais
  provável, entre 30/nov (5 dias por semana) e 11/dez (4 dias por semana); mais tarde, 3/jan.** Esta semana o
  limite semanal fechou na quinta, e é o que decide quantos dias por semana existem.
- **Produção F0 a F6**, sem medida própria (nada foi feito). Referência: o protótipo levou 32 dias para 84
  telas, e tela de verdade (banco, regra, teste, segurança) custa de 2 a 3 vezes o protótipo: de 3 a 5 meses
  depois de começar. **Começando agora, a primeira venda real (F6) cai entre fevereiro e abril/2027; começando
  depois do protótipo (dezembro), entre abril e junho/2027.** A meta do roadmap (F0 a F6 até dezembro/2026) não
  fecha nesse ritmo; dá para ter em dezembro F0, F1 e parte da F2 funcionando, se começar já.

### Prioridades dos próximos passos

1. **Decidir quando começar a produção** (F0: contas, esquema do banco, login). É o caminho crítico, e hoje
   está em 0%. Recomendação: começar já, em paralelo com o protótipo que sobra. Conta nova só nasce com o
   pedido dele.
2. **Vale-compra, entregas 2 e 3** (1 a 2 dias): usar o vale no PDV e no Pedido de Venda, e nascer da Devolução e da Comissão; liga o vale-troca que Devolução, Formas de Recebimento e PDV deixam reservado.
3. **Gateways de Pagamento**: o único item do menu que está no caminho do MVP.
4. **O protótipo da vitrine Desk Shope** (F3): não existe; decidir quando desenhar.
5. **Os 11 itens pós-MVP**, quando a produção estiver de pé: Margem de Contribuição e Custos do E-commerce
   (leem o que já existe), depois Relatórios, Notas Fiscais e Integrações.
6. **Parados de propósito**: kit com composição (depende do cadastro de produtos) e o alinhamento dos exemplos
   (volta com o banco).

### O que ficou pronto nesta conversa

**1. Necessidades de Compra e Giro de Estoque** (10/out, §14.52 do design system).

**2. A primeira leva de melhorias dos módulos prontos** (10/out, §14.53): os links entre as telas,
imprimir e baixar planilha de verdade em 20 listas, os painéis de Ordens de Compra e de Clientes, os
indicadores do Controle de Estoques, o Início com destino e o menu de Integrações enxuto.

**3. O retorno do usuário sobre essa leva** (12/out, §14.54):

- **Metas e Performance é uma página só.** A lista junta meta, realizado, atingimento, ritmo,
  vendas com ticket médio e devolução; o painel lateral traz a meta, como vendeu, a comparação e o
  botão de definir ou editar a meta. O seletor entre duas telas, que ele recusou, saiu.
- **"Incluir" abre em branco:** a ordem de compra e os cinco cadastros com página própria.
- **Ordens de Compra e Pedidos de Venda abrem do nº 1 para o maior.**
- **O filtro de período fecha quando outro filtro abre**, nas doze telas que o têm.
- **Necessidades de Compra** abre em "A comprar", o produto sai da lista quando a ordem é gerada, e
  digitar a quantidade marca o produto.
- **Separação:** concluir volta para a fila, que diz o que aconteceu; "Devolver este pedido para a
  fila" funciona, inclusive em separação já concluída; o que a ficha fez fica guardado.
- **Etapa que passou não volta:** a Conferência de Saída não leva mais à Separação. O Pedido de
  Venda mostra a etapa em que o pedido está e leva para a ficha daquele pedido, que tem o botão de
  voltar para o pedido.
- **Contas a Receber:** pedido cancelado não deve. O painel do cliente lê de lá quanto ele deve.
- **Dashboard:** os botões 5/10/15/20 mostram mais itens **sem esticar o quadro**: a lista rola
  por dentro e os três quadros da linha ficam na mesma altura. Clicar numa loja filtra o painel
  inteiro; clicar de novo volta a todas.
- **Boas-vindas:** o quadro **Pendências do Dia** (nasceu como "O que precisa de você hoje"; o
  usuário pediu um nome mais formal), de lado a lado, com a quantidade de cada fila. Os atalhos
  ganharam dois botões, e a agenda e os atalhos fecham na mesma altura.
- **A ferramenta de construção que saiu do projeto** não é mais citada em lugar nenhum: telas,
  documentos, skills e os outros projetos da pasta.

**4. Finanças, itens F1 a F4 da lista** (12/out, §14.56):

- **O painel da conta.** Em Contas a Pagar e em Contas a Receber, clicar na linha abre a conta ao
  lado, sem sair da lista: situação e prazo, valor, pago e saldo, os dados, de onde veio, os
  pagamentos já feitos, e os botões "Pagar" ou "Receber" e "Abrir a conta".
- **A origem com link.** Conta a pagar que nasceu de nota leva à nota de entrada e à ordem de
  compra, no painel e na página da conta. Três contas novas nasceram de notas que a Entrada de Notas
  tem como lançadas, com o mesmo fornecedor e o mesmo valor; e a nota leva de volta à conta. Conta a
  receber leva ao pedido e ao cadastro do cliente.
- **Indicadores** nas duas listas: vencidas, vencem hoje, próximos 7 dias e total. Clicar num deles
  deixa na lista exatamente aquelas contas; clicar de novo desfaz.
- **Caixa e Bancos:** a origem do lançamento ("CP 1", "CR 3") é link para a conta que o gerou.

**5. A venda, itens V2, V3 e V5 da lista** (12/out, §14.57):

- **A página do pedido** ganhou o quadro "Acompanhamento": Separação, Conferência de Saída,
  Expedição, Rastreamento, Contas a Receber e Devolução, cada uma com o estado e o link. Os itens
  "Acompanhar no galpão" e "na bancada" saíram do menu.
- **Indicadores em Pedidos de Venda:** a aprovar, a faturar, atrasados para entrega e vendido em 30
  dias. Clicar deixa na lista exatamente aqueles pedidos; clicar de novo desfaz.
- **A venda do PDV aparece no resto do sistema:** entra em Pedidos de Venda como "PDV-0001", já
  entregue; o dinheiro recebido na hora entra no Caixa de Finanças; e a conclusão da venda tem o
  link para o pedido. Contas a Receber e Metas ainda não leem a venda de balcão.

**6. O estoque, itens E2, E8 e E10 da lista, e o Caixa sem barra de rolagem** (12/out, §14.58):

- **Caixa e Bancos:** a tabela cabe no quadro. A data vai sem o ano (a competência ao lado já o
  mostra, e a data inteira aparece ao passar o mouse), e o histórico e a categoria quebram de linha.
  Cabe em tela de 1440, 1366 e 1280 de largura, mesmo com histórico comprido.
- **Indicadores em Ordens de Compra:** valor em aberto, a receber em 7 dias, atrasadas e sem data
  prevista. Clicar deixa na lista exatamente aquelas ordens; clicar de novo desfaz. A ordem nº 6 do
  exemplo passou a estar atrasada, para o indicador ter o que mostrar.
- **Transferência Entre Estoques:** clicar na linha abre o painel da transferência, com os itens,
  o enviado e o recebido, quem enviou, quem recebeu e o tempo em trânsito. (O recebimento que saía
  dali virou conferência: item 7.)
- **Tratamento de Perdas** (na época, Itens Bloqueados): "De onde veio" leva ao documento: a nota em Entrada de Notas e a ficha do
  pedido na Separação e na Conferência de Saída. Acerto, devolução e bloqueio manual seguem em
  texto.

**7. A chegada da transferência é uma conferência de entrada** (12/out, §14.60), pedido do usuário:

- **Na Transferência Entre Estoques** o painel "Confirmar recebimento", que já vinha com a
  quantidade preenchida, saiu. O botão é "Conferir chegada", na linha e no painel.
- **A contagem é a da nota de entrada**, na mesma tela: cega (a quantidade enviada fica escondida
  até contar, e não vaza pelo resumo), com motivo em toda divergência.
- **No fechamento, do que não veio a tela pergunta:** "o resto ainda vem" (segue em trânsito, e
  depois se confere só o resto) ou "faltou" (vai para Tratamento de Perdas, como falta a auditar).
  Avaria que ficou conosco também vai para lá; a que voltou com o transportador segue em trânsito.
- **Fechar devolve a pessoa para a lista de transferências**, que diz o que aconteceu, e o painel
  passa a mostrar quem recebeu, quando, e o que faltou ou veio avariado por item.
- **A fila da Conferência de Entrada mostra a transferência a caminho**, junto das notas e das
  devoluções, e leva à contagem dela. As colunas passaram a "Documento" e "De onde vem".
- **Em Tratamento de Perdas**, a origem "TR-0101" leva à transferência, e a tela ganhou a busca
  pelo endereço, como as outras listas.
- **A senha** é a mesma que o recebimento já pedia. Em Configurações ela agora se chama "Fechar
  conferência de chegada de transferência".

**8. Tratamento de Perdas: o zero e os motivos da baixa** (12/out, §14.61), pedido do usuário depois
de testar a conferência:

- **Os campos de "O que fazer" abrem em branco.** O "0" cinza que aparecia parecia valor, e confirmar
  era barrado.
- **Zero digitado é resposta.** 0 em "Volta para a venda" quer dizer que nada foi recuperado: a linha
  inteira vai para a baixa por perda, e a tela pede o motivo.
- **O motivo da perda é o da operação que criou o bloqueio.** Transferência: perda em trânsito,
  avaria no percurso, furto ou roubo no trajeto. Conferência de entrada: avaria do fornecedor, no
  recebimento, no transporte da compra. Separação e conferência de saída: avaria na separação, no
  picking, na embalagem, não encontrado no endereço. Eles vêm antes dos motivos gerais.
- **O cadastro de Motivos de Perda** (Configurações) ganhou o campo "Em que baixa o motivo aparece".
  Os dez motivos novos estão lá, e ele pode trocar, renomear ou criar outros.
- **Na ficha da Separação**, o campo "Quantidade que você achou" tinha o mesmo "0" cinza; saiu.
- **A linha dos Resolvidos abre o painel** (13/out, §14.62): de onde veio, quem bloqueou, quanto
  tempo ficou parado, quem liberou ou baixou, o desfecho, o valor e a história do bloqueio.
- **O cadastro de Motivos de Perda vale na baixa** (13/out): motivo criado, renomeado, inativado ou
  excluído em Configurações aparece assim na baixa de Tratamento de Perdas. A lista do Acerto de
  Estoque continua fixa.

**9. Movimentação de Estoque** (13/out, §14.63), módulo novo pedido pelo usuário:

- **A tela abre só com os filtros**, na ordem que ele pediu: depósito, produto, tipo de movimento,
  data inicial, data final e Buscar. O produto é a busca padrão do sistema: digitar nome, código (SKU)
  ou GTIN e escolher na sugestão. Produto e período são obrigatórios, e as datas abrem no mês atual.
  Vindo do botão "Movimentações" da página do produto, a tela já mostra o mês daquele produto.
- **Depois de Buscar:** o quadro do produto, cinco indicadores (estoque atual, reservado, disponível,
  custo médio e valor em estoque) e a lista em ordem de data, até o saldo de hoje. Cada linha traz
  data e hora, movimento, cliente ou fornecedor, saldo anterior, quantidade, saldo atual, valor
  unitário, custo médio e valor em estoque.
- **Clicar no movimento abre o documento inteiro**, no painel ao lado: de onde veio, para quem foi,
  quem lançou, peso, valor e todos os itens que foram junto, com o produto consultado marcado.
- **É só consulta.** O que sai da tela é papel e planilha: "Imprimir documento" manda só o documento
  aberto para a folha; a lista tem "Imprimir lista", "Baixar planilha" e "Resumo por tipo".
- **A tela não tem dado próprio de compra e venda.** Ela monta o histórico com o mesmo bloco de dados
  do Giro de Estoque e de Necessidades de Compra. Por isso o saldo final de cada produto, em cada
  depósito, é o do Controle de Estoques, e as vendas de um período são as que o Giro mostra.
- **As vizinhas levam para lá:** Controle de Estoques ("Mais ações"), a página do produto (botão
  "Movimentações") e o painel do Giro. A tela leva de volta à página do produto e ao Giro.
- **A aba "Lançamentos" saiu da página do produto** (13/out, §14.66), por decisão dele: eram duas
  listas para a mesma pergunta. Saíram junto os filtros de período e de tipo, que só serviam à lista.
  A página abre em Endereços, e "Incluir lançamento" passou a dizer no aviso o que gravou.

**10. Cadastros: o painel do fornecedor, item C2 da lista** (13/out, §14.64):

- **O painel mostra o que as outras telas têm do fornecedor:** ordens de compra em aberto e quanto
  falta receber, a última compra, as contas a pagar em aberto e quanto se deve, e de quantos produtos
  ele é o fornecedor padrão. Ordens e contas têm link.
- **A lista dos produtos mora no cadastro, na aba "Produtos Fornecidos"** (pedido dele, §14.67),
  antes de Observações. Cada linha tem o custo neste fornecedor e o pedido mínimo, que se editam, e
  o custo médio, o giro mensal, o preço de venda e o lucro por unidade caso a compra seja feita ali.
  Adiciona-se pela busca padrão de produto; a lixeira tira da lista.
- **O cadastro de exemplo passou a ser a TechParts**, que tem produtos; era um fornecedor de quem
  nunca se comprou.
- **O exemplo do cadastro foi alinhado.** Ele trazia nomes de cliente; seis registros viraram os
  fornecedores que Ordens de Compra, Entrada de Notas e Contas a Pagar usam, com o mesmo nome e o
  mesmo CNPJ, e a Papelaria Central perdeu o "Ltda" que só existia ali.

**11. Esc fecha o painel lateral, em toda tela** (13/out, §14.68), defeito relatado pelo usuário:

- **O Esc não fechava 42 painéis**, em seis módulos (12 só em Cadastros), embora todo painel mostre
  "ESC" ao lado de fechar. Cada tela escrevia o seu tratamento da tecla, e a maioria só fechava o
  modal de confirmação.
- **O conserto é um bloco comum**, nas 61 telas com painel e no molde: o Esc vale como clicar no
  "fechar" do painel aberto. Com menu, calendário, sugestão ou modal por cima, o de cima fecha
  primeiro.
- **Sete telas tinham tratamento próprio que fechava o painel com algo na frente** (Estágios do
  funil, Formas de recebimento, Contas a Pagar, Contas a Receber, Transferência, Conferência de
  Entrada e Inventário). O tratamento próprio saiu delas; ficou o bloco comum.
- **Movimentação de Estoque:** o campo de produto tem um "x" que tira o produto e deixa o cursor
  pronto para pesquisar outro.
- **PDV:** as sugestões de produto saem com o nome em cima e os dados embaixo, como na busca padrão.
  Lado a lado, o texto não cabia e a caixa ganhava barra de rolagem.

**12. O menu por sequência de trabalho, "Ver cadastro completo" e a busca do PDV** (13/out, §14.69):

- **O menu segue a sequência de trabalho, e não o alfabeto**, igual nas 81 telas. A regra: a tela de
  consulta do módulo, depois as telas na ordem em que o trabalho acontece, depois a análise, e
  Relatórios por último. Mudaram Cadastros, Estoque, Vendas, Finanças e Integrações.
- **Módulo ou item novo entra na posição da função dele.** A regra está no §4 do design system, no
  mapa dos módulos e nas skills, e a seção 11 de `teste_menu.py` reprova o menu fora da ordem.
- **Um nome de menu estava diferente em duas telas:** "Gateways de Recebimento" em Contas a Receber e
  na página da conta, contra "Gateways de Pagamento" nas outras 79. Voltou o nome comum.
- **"Ver cadastro completo"** no painel de Clientes, Fornecedores, Produtos, Vendedores e Lojas
  Desk. A página abre só para leitura, e o botão "Editar cadastro", no topo, destrava.
- **PDV:** a caixa de busca de produto é arredondada e tem a lupa, como as outras.
- **Setas do teclado em toda busca de produto** (§14.70): ↑ e ↓ andam pela lista de sugestões, dando
  a volta no fim, e o Enter escolhe o item marcado. Vale nas cinco telas que usam a busca padrão
  (Acerto, Nova Transferência, Tratamento de Perdas, Movimentação e Produtos Fornecidos); antes, só o
  PDV tinha.
- **O cadastro completo abre o registro clicado** (§14.71, item G3), nos cinco cadastros. A página
  mostra o que a lista sabe daquele registro (título, situação, documento, endereço, contato). Só o
  registro do exemplo tem o cadastro inteiro desenhado; nos outros, o que a lista não sabe fica em
  branco, em vez de herdar o dado do exemplo. No fornecedor, a aba Produtos Fornecidos traz os
  produtos de que ele é o fornecedor padrão.
- **Quatro defeitos de antes, achados no caminho:** trocar a loja ou a categoria no cadastro
  estragava o subtítulo ("Cadastro Manual — undefined", "Vinculado à undefined"); o cadastro novo
  herdava código, contatos, anexos e custo do exemplo; o documento duplicado do cliente acusaria o
  próprio cliente aberto; e o fornecedor do exemplo mostrava "Fornece para" e "Fornecedor desde" de
  outro registro.
- **Contas a Pagar e Contas a Receber** levam ao cadastro do fornecedor e do cliente pelo nome: a
  numeração delas não é a do cadastro.
- **A página da ordem de compra abre a ordem clicada** (§14.72): fornecedor, depósito, datas,
  situação, itens e total. O total da página fecha com o da lista nas 14 ordens. Clonar copia a
  ordem aberta, a Conferência leva à ordem da nota, e a ordem criada em Necessidades de Compra abre
  com os itens dela. Ordem atendida ou cancelada deixou de oferecer "Receber mercadorias".
- **A página do pedido de venda abre o pedido clicado** (§14.73): cliente, loja, vendedor, datas,
  situação, itens e total, nos 16 pedidos e na venda de balcão. O total da página fecha com o da
  lista. Pedido sem itens no exemplo mostra um "Item de exemplo" pelo valor dele, e não acusa falta
  de saldo. O clone parte do pedido aberto, e "Dados do cliente" abre o cadastro daquele cliente.
- **"Abrir o romaneio"** leva o id. A página do romaneio conhece 3 dos 9; para os outros ela abre o
  romaneio padrão e avisa.
- **Parâmetros de estoque se dividiu em dois** (§14.74). Em Parâmetros de estoque ficaram a
  conferência de compra, o endereçamento, a base de picking, a compra e o giro, e a reserva do
  pedido. Em Parâmetros de logística, tela nova, as filas do galpão, a expedição e o romaneio, o
  MDF-e e a devolução. "Bloquear novo pedido de cliente em atraso" está em Configurações do
  cadastro de clientes. Os 22 parâmetros continuam tendo tela, cada um numa só, e salvar numa tela
  não mexe no que é da outra.
- **Comissões Afiliados, entrega 2b** (§14.80). Realizar pagamento: a conta nasce em Contas a Pagar
  (lista e página da conta leem o mesmo bloco), a categoria nova está nas 8 telas que repetem as
  categorias, e a ação entrou no catálogo de senha.
- **Comissões Afiliados, entrega 2a** (§14.79). A lista e a conta do afiliado, as inscrições, o
  percentual por loja em Configurações e as ações com senha. Cada comissão é arredondada em centavos
  antes de somar.
- **Vendas Afiliados, entrega 1** (§14.78). A venda por link é Pedido de Venda, com filtro de origem
  e a marca de quem indicou; o item do menu abre a lista filtrada; a aba Comissões e o botão Faturar
  seguem a regra de quem recebe (cadastro do vendedor ou programa de afiliados).
- **Os achados da segunda varredura** (§14.77). Inventário: fechar sem senha diz por quê; cancelar com
  contagem pergunta; os códigos recusados do arquivo aparecem, com o motivo. Acerto: cada depósito
  uma vez; entrada em qualquer depósito; saída maior que o endereço para na linha. PDV: o desconto
  da venda acima do máximo avisa no campo. As duas telas que mostravam outro usuário mostram o mesmo
  das outras 80.
- **Impressão em formato de relatório nas 19 telas** (§14.75 e §14.76). O cabeçalho do relatório só
  existe no papel. "Imprimir", no menu, e o Ctrl+P dão a mesma folha, com a lista inteira. O
  código está no bloco comum de planilha e impressão, igual nas 19.

**13. A verificação.** Dezessete suítes novas: `teste_retorno.py`, `teste_fin_melhorias.py`,
`teste_venda_melhorias.py`, `teste_estoque_melhorias.py`, `teste_transf_conferencia.py`,
`teste_perdas_baixa.py`, `teste_movimentacao.py`, `teste_cad_melhorias.py`, `teste_esc_painel.py`,
`teste_busca_setas.py`, `teste_cad_detalhe.py`, `teste_doc_detalhe.py`, `teste_parametros.py` e
`teste_impressao.py`, `teste_varredura2.py`, `teste_afiliados.py` e `teste_comissoes.py`. Trezentos
e oitenta e sete defeitos injetados de propósito, um por vez; os trezentos e oitenta e sete são pegos. A auditoria do
projeto reprova qualquer menção à ferramenta que saiu e enxerga chave de armazenamento guardada em
constante.

**14. As skills do ERP** ganharam o que o retorno ensinou, na seção "A tela dentro do sistema" e no
"mapa de vizinhança". O texto está na cópia que o Claude carrega neste computador e em
`C:\Claude AI\Skills\Skills ERP System`.

**15. Comissões 2f: os pagamentos vencidos** (19/out, §14.87): o quadro "Pagamentos vencidos" com dar baixa,
reprogramar e cancelar, "vencido há N dias" na conta e no cadastro, o que a vitrine vai mostrar ao cliente, o
cancelar sozinho como opção desligada, reprogramar no catálogo de ações, o exemplo de fábrica em seis telas, o
Início somando as contas de comissão, e o link para Contas a Pagar que escondia a conta do mês seguinte. A seção 10
de `teste_comissoes.py` tem 71 asserções; 23 defeitos injetados e os 23 pegos. Selo: 52 suítes, 5.414 asserções.

**16. O exemplo de Comissões em navegador com pagamento** (19/out, §14.87): marca própria `deskComissoesExemplo`, que
acrescenta os três pagamentos sem apagar nem duplicar. Quatro asserções novas na seção 10 de `teste_comissoes.py`.

**17. A varredura da barra de rolagem** (19/out, §14.88): 22 das 25 telas com tabela rolando a 1280px consertadas pelo
bloco de Comissões, 3 pendentes de decisão, e a suíte `teste_barra_tabelas.py`. Na segunda rodada: a `.itens-table` dos
três detalhes de documento, a data com hora que não quebra em Conferência de Saída e Separação, e a suíte passou a medir
quatro detalhes com registro aberto (87 asserções). Selo: 53 suítes, 5.519 asserções.

**18. Vale-compra, entrega 1** (19/out, §14.89): a lista, a página do vale, a aba do cliente e a validade em Configurações; o vale é saldo do
cliente por loja, nasce como cortesia (com senha), cancela e reativa. `teste_vale_compra.py` tem 223 asserções; 23 defeitos injetados e os 23 pegos.
Selo: 54 suítes, 5.787 asserções.

### Próximo da fila

Refeita em 19/out, depois da varredura da barra (a lista completa e os porquês estão em "Prioridades dos próximos passos").

1. **Começar a produção, F0** (a decidir; conta nova só com o pedido dele).
2. **Vale-compra, entregas 2 e 3** (a 1 está feita, §14.89): (2) o vale se usa, no PDV e no Pedido de Venda, com Formas de
   Recebimento; (3) o vale nasce da Devolução e do pagamento de Comissão. Liga o vale-troca reservado nas telas prontas.
3. **Gateways de Pagamento**, o único item do menu no caminho do MVP, e o protótipo da vitrine.
4. **Os 11 itens pós-MVP** (Margem, Custos, Relatórios, Notas Fiscais, Integrações). Módulo novo começa pela
   barganha, com os prints, e já nasce com o exemplo no padrão (§14.73).

**Saiu da fila, por decisão do usuário, e volta quando houver banco de dados:** os alinhamentos de
exemplo (X1 a X7); os painéis dos outros cadastros (C3 a C8); os links V4 e L4, que dependiam dos
alinhamentos; o que sobrou do G3 (a página do romaneio conhecer os 9 romaneios, e "abrir a nota"
na Entrada de Notas, que é o item E3); e as cópias do número da meta (R6), que ele tirou em seguida.

### Decidido, e ainda não feito de propósito

- **Hospedagem: Cloudflare Pages, com o banco no Supabase** (usuário, 10/out/2026). A Vercel fica
  como destino de migração, para quando o projeto pedir mais. **Nenhuma conta foi criada e nada foi
  publicado:** ele quer mais módulos prontos antes de subir. O detalhe está na seção 2 de
  `docs/arquitetura-roadmap-desk-company.md`.
- **GitHub:** em 13/out/2026 o usuário liberou o envio normal, a cada entrega, "até por segurança".
  O pedido de 10/out, de segurar o envio, era sobre publicar: o que continua parado é a Cloudflare.
- **Kit na compra** (usuário, 13/out/2026): o kit entra em Necessidades de Compra como item
  individual, pelo estoque mínimo do próprio kit. A necessidade de cada componente passa a juntar o
  mínimo do produto com o que falta para fechar o mínimo do kit; se a conta fecha, ela se atualiza e
  passa direto, sem aviso nem bloqueio. **Depende da composição do kit, que ainda não existe no
  cadastro:** entra junto com ela. Até lá o kit segue como produto comum, que é a primeira metade
  da regra.
- **Filtro com data inicial e final** (usuário, 13/out/2026): fica onde já existe (Movimentação de
  Estoque, Tratamento de Perdas e Giro de Estoque). As outras telas seguem com as opções prontas.
- **Exemplos como estão** (usuário, 13/out/2026): "telas mais simples, sem muita complexidade para
  teste, pode deixar os exemplos como estão, mas deixe registrado também que as próximas telas devem
  seguir um padrão melhor, corrija as que realmente precisa agora". Não se abre entrega para alinhar
  exemplo entre telas prontas. A regra da tela nova está no §14.73 e nas duas skills.

- **A barra que ficou** (usuário, 19/out/2026, depois de ouvir o custo): Necessidades de Compra, CRM e Metas seguem com
  barra em 1280 (de 95 a 160px), e os itens da Ordem de Compra e do Pedido de Venda seguem sem barra, com o código comprido
  (SKU, GTIN) cortando alguns caracteres em 1280. De 1440 para cima nada disso acontece. Volta quando as telas forem
  refeitas na produção, ou antes se alguém trabalhar em 1280 todo dia. A suíte `teste_barra_tabelas.py` segura as três
  como estão.

- **Para a próxima revisão geral: a barra do caminho** (usuário, 19/out/2026, "não mexa agora"). Ele quer usá-la como
  no Olist, para voltar uma tela ou mudar de módulo. Análise: é um bloco comum (`renderBreadcrumb`) em 87 telas, e cada
  nome é um texto, não um link. Clicar num nome do meio só corta o caminho e troca o título, sem sair da tela. O primeiro
  nome sempre leva ao Início, mesmo quando é o módulo: em "Finanças › Vale-compra › VC-6", "Finanças" abre o Início.
  Proposta para a revisão: o módulo abre o menu daquele módulo, a tela de lista leva à lista (com os filtros, como o
  "Voltar" faz) e o último nome continua parado. Consertar no bloco comum, nas 87 de uma vez, com uma suíte que clica em
  cada nome de cada tela.

### Esperando decisão do usuário

Duas pendências, que são dele:

1. **Reenviar as skills do ERP pelo claude.ai, se quiser.** As regras que o Claude segue no ERP
   (o padrão de tela e o portão de qualidade) existem em dois lugares: nesta máquina, onde são
   atualizadas a cada entrega, e na conta dele no claude.ai, de onde o plugin foi enviado. A cópia
   da conta ficou com o texto antigo. Só faz diferença se ele trabalhar no ERP fora deste
   computador; para atualizar, reenvia por lá a pasta
   `C:\Claude AI\Skills\Skills ERP System\desk-company-erp`.

2. **Confirmar quatro escolhas da entrega 1 do Vale-compra** (§14.89): (a) a busca de cliente do "Incluir vale" é a busca padrão de produto, adaptada
   (nome, CPF/CNPJ ou e-mail), porque o sistema só tinha a de produto; (b) o "Voltar" da página do vale leva os filtros da lista pelo endereço, o que
   Comissões não fazia; (c) os três indicadores da lista não filtram ao clicar; (d) o uso do VC-3 é de 11 dias atrás, e não dos 10 do plano, para
   cair no dia do Pedido nº 10. De fábrica nenhum vale vence em 30 dias (o prazo é 180), então esse indicador abre em zero.

O defeito dos links do chat que não traziam o navegador para a frente era da sessão do editor e
sumiu sozinho (confirmado por ele em 13/out).

### O que continua sendo dado de exemplo

O usuário aceitou, em 10/out/2026, que isto fique assim nesta fase:

- **Cada tela tem os seus registros de exemplo.** Um link entre telas cai na lista vizinha já
  filtrada; quando o exemplo de lá não tem o registro, a faixa da lista explica isso.
- **O pedido não anda sozinho de uma fila para a outra.** Concluir a separação guarda o que foi
  feito, mas o pedido não aparece na fila da Conferência de Saída por causa disso.
- **Quatro títulos de Contas a Receber** têm cliente ou valor diferente do pedido que citam, e os
  romaneios da Expedição levam pedidos que o Pedido de Venda dá como em separação.
- **Nos cinco cadastros, só o registro do exemplo tem o cadastro inteiro:** dos outros a página
  mostra o que a lista sabe.
- **Doze dos 16 pedidos de venda não têm itens no exemplo.** O painel e a página mostram um "Item de
  exemplo" pelo valor do pedido. Do cliente, só o do exemplo tem contas em aberto e últimas vendas.
- **O pedido nº 2 existe em duas versões:** aberto pela lista, traz os itens e o total da lista; a
  página sem id abre o exemplo desenhado nela, com os mesmos produtos em outras quantidades e outro
  total.
- **O romaneio:** a página conhece 3 dos 9 da lista. Para os outros ela abre o romaneio padrão e
  avisa que o pedido não está naquela fila.
- **A Nota de Entrada não tem "abrir a nota":** a lista só leva à nota nova.
- **Dez das 14 ordens de compra não têm itens no exemplo.** O painel da lista e a página da ordem
  mostram um "Item de exemplo" pelo total da ordem. Escrever os itens de verdade mexe no "já pedido"
  de Necessidades de Compra e do Giro, e entra com os alinhamentos: é o item X7.
- **Conferência de Saída:** três dos nove pedidos da fila (os já conferidos) não estão na página do
  pedido, que avisa quando o pedido não existe nela.
- **Fornecedor ou cliente de Finanças que o cadastro não tem** (sete dos dez fornecedores de Contas
  a Pagar, e o "Consumidor Final" de Contas a Receber): "visualizar dados" abre o cadastro de
  exemplo. É o item X6.
- **A categoria do produto não aparece no cadastro completo:** a página só aceita categoria depois
  da Loja Desk, e a lista não diz a loja. Entra com o C3.
- **A venda do PDV e a ordem criada em Necessidades de Compra** não aparecem em todas as telas
  vizinhas (a ordem aparece em Ordens de Compra; a página dela abre o exemplo fixo).
- **Os valores financeiros do Dashboard** são próprios, e os de cada loja são uma fatia do total.
- **A conferência da transferência não mexe no saldo das outras telas.** A lista de transferências,
  a fila e Tratamento de Perdas enxergam o resultado; Necessidades de Compra continua contando a
  transferência como "a caminho", e o Controle de Estoques não recebe as unidades. "Registrar
  chegada", na fila, vale até recarregar a página, como já era com as notas.

- **Na Movimentação de Estoque, compra e venda vêm do bloco de dados do Giro**, que guarda dia e
  quantidade. Depósito, documento, cliente, preço e peso são montados pela própria tela, sempre do
  mesmo jeito. O exemplo guarda 12 meses: o que havia antes aparece como "saldo antes".
- **O documento do movimento não é link para a tela de origem.** A nota, o pedido e a transferência
  do histórico não existem no exemplo de Entrada de Notas, de Pedidos de Venda nem da Transferência.
  O painel mostra o documento inteiro; o link nasce quando os exemplos se alinharem.
- **Os três pagamentos de comissão de exemplo** (2f) nascem no primeiro acesso de cada navegador, contados a partir
  daquele dia; limpar o navegador traz de volta. O Início soma as contas de comissão ao número de contas a pagar, mas
  o resto daquele número é o do exemplo da própria tela.
- **Reservado aparece 0 em todo produto:** o Controle de Estoques ainda não calcula a reserva a
  partir dos pedidos, e a Movimentação lê de lá.
- **O lançamento feito na página do produto vale até recarregar a página**, como o saldo dela. O
  aviso diz o que foi gravado; ele não aparece na Movimentação de Estoque, que lê outro exemplo.

Quando o sistema rodar de verdade, o usuário limpa tudo e configura do zero.

### Ficou de fora da Movimentação de Estoque, de propósito

- **Lote:** o sistema não controla lote.
- **Multiplicador de embalagem**, que o print tinha na lista de itens: o cadastro do exemplo não tem.
- **O botão "Nota Fiscal" e os valores de ICMS:** são fiscais, e a NF-e não está habilitada. A linha
  aparece como reservada, igual aos outros campos fiscais.
- **Mudança de situação sem mudança de saldo** (endereçar, bloquear, reservar): a lista mostra o que
  entra e o que sai do saldo físico. Endereçar se vê em Endereçamento, e bloquear em Tratamento de
  Perdas; a página do produto mostra a situação de hoje, por endereço.

### Ficou de fora de Necessidades de Compra e Giro, de propósito

- **Tags** (filtrar por tags e "aplicar tags"): marcador não existe neste sistema (§12.1).
- **Natureza de operação:** é fiscal, e a NF-e não está habilitada.
- **Prazo de entrega do fornecedor:** não existe no cadastro; a data prevista da ordem é digitada.
- **Os pedidos que ainda vão sair** são dado de exemplo da própria tela: Pedidos de Venda tem outro
  cadastro de produtos.

### Para retomar numa conversa nova

1. Abra o editor na pasta `C:\Claude AI\Desk Company`.
2. Primeira mensagem: "vamos para onde paramos", com os prints do próximo módulo, se for o caso. É
   para ler este arquivo e seguir do próximo da fila.
3. Para ver as telas: `node _ferramentas/servidor.js` na pasta `ERP System`, e depois
   `http://localhost:3000/<pasta>/<arquivo>`. O servidor cai quando a sessão fecha.
4. Antes de dar algo por pronto: `python selo.py --rodar` na pasta `_ferramentas`.
5. Commit e envio ao GitHub a cada entrega (liberado pelo usuário em 13/out/2026). Nada é publicado
   na Cloudflare ainda.
