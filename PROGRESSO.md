*Atualizado em 01/dez/2026: as datas que não existem e a busca de cliente no Pedido e no PDV foram testadas e aprovadas por ele e foram para o HISTORICO.md. Pronto e esperando o teste dele: as outras telas também mostram os clientes cadastrados. Depois dele, o usuário escolhe a próxima etapa (o próximo da fila é o protótipo da vitrine, com o encarte dentro dela).*

Esta página diz **só onde o projeto está hoje**: onde paramos, os números, o próximo da fila, o que está decidido e o
que espera decisão. É **reescrita a cada entrega**, no mesmo commit, e fica curta: quando uma entrega é testada e
aprovada, o texto dela sai daqui e vai para o começo do [HISTORICO.md](HISTORICO.md), que guarda tudo desde o começo
(cada entrega, as rodadas de teste, o balanço de 15/out, o que é dado de exemplo e o que ficou de fora de propósito).
As regras do projeto ficam no `CLAUDE.md`, e o detalhe técnico no §14 do design system.

## Onde paramos

**Os clientes cadastrados em todas as telas (01/dez/2026): pronto, esperando o teste dele.** Pedido dele: "pode fazer ajuste onde ainda não mostra os clientes que cadastramos". Agora o cliente que ele cadastra aparece (por nome, CPF/CNPJ, e-mail ou código) em: Vale-compra (Incluir vale), Contas a Receber (conta nova), lançamento do Caixa, CRM (Incluir e Editar assunto), CRM detalhe (Editar assunto) e Comissões (Incluir afiliado); e a Devolução passa a aceitar vale para quem ele cadastrou (acha o cliente pelo CPF). Todas usam o mesmo campo de busca, com o código do cliente na linha para distinguir dois com o mesmo nome. **Regra que fica: cliente se identifica pelo id, e nunca pelo nome.** Entrou também uma correção que envolve dinheiro: no Pedido, o vale era achado pelo nome do cliente, e com dois clientes de mesmo nome o pedido de um gastava o vale do outro; agora o vale é sempre do cliente que está escolhido na lista. Os exemplos das telas não mudaram. Detalhe técnico no §14.128; a suíte nova é `teste_clientes_telas.py` (322 asserções, 18 defeitos plantados). **Achado na revisão:** num pedido que já usava vale, trocar o cliente (ou a loja) mantinha o vale do cliente anterior pagando o pedido; agora o vale volta para o dono ao salvar, e o quadro avisa. E "Cadastrar … como cliente novo" não fazia nada com um cliente já escolhido.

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

**Data que não existe e a busca de cliente no Pedido e no PDV (30/nov/2026): testadas e aprovadas por ele em 01/dez** ("testei tudo, passou"). O texto foi para o HISTORICO.md, e o detalhe está no §14.127.

**Campos de data (30/nov/2026): testados e aprovados por ele no mesmo dia** ("no mais ok"), menos um ponto, que está no pacote acima: o campo não pode aceitar data que não existe. O texto foi para o HISTORICO.md, e o detalhe está no §14.126.

**Cadastro único de clientes (28/nov/2026): testado e aprovado por ele em 30/nov** ("os testes aí deu ok"), com a data de nascimento em Dados Gerais. O texto foi para o HISTORICO.md, e o detalhe está no §14.125. A Desk Flash não é loja (decisão de 28/nov); o que ela e as outras operações de serviço mandam ao ERP está na parte 7 de [docs/plano-integracao-deskflix-erp.md](docs/plano-integracao-deskflix-erp.md).

**Pacote das oportunidades (28/nov/2026): testado e aprovado por ele em 28/nov** ("teste passou"). O texto foi para o HISTORICO.md, e o detalhe está no §14.124.

**Revisão geral de 26/nov/2026: testada e aprovada por ele em 28/nov** ("deu bom"). O texto foi para o HISTORICO.md, e o detalhe está no §14.123.

**Os ajustes depois do teste das listas (24-25/nov/2026): testados e aprovados por ele em 25/nov** ("testei tudo, passou"). O texto foi para o HISTORICO.md, e o detalhe está no §14.122 (parágrafo "Depois do teste").

**Revisão geral de novembro (pacotes A a E, 16-18/nov/2026): testada e aprovada por ele em 17-18/nov** ("testei, passou").
Os 19 itens da lista, mais o saco plástico como insumo marcável na calculadora (18/nov). O texto foi para o HISTORICO.md, e o
detalhe está no §14.113 a §14.117.

**O preço de atacado: testado por ele em 16/nov/2026** ("teste no PDV ok, passou"). O texto foi para o HISTORICO.md, e o detalhe
está no §14.112.

**Usuários do sistema e Permissões de usuários, entrega 2: testada por ele em 16/nov/2026** ("os demais testes passaram"). O que ele
pediu no teste ficou para a revisão geral (itens 14 a 18). O texto da entrega foi para o HISTORICO.md, e o detalhe está no §14.111.
**Os códigos de exemplo:** 1234 do Administrador Desk (Owner, libera tudo), 2468 do Carlos Mendes (Gerente), 3456 da Marina Costa,
4567 da Ana Souza; o Rafael Andrade (5678) está bloqueado, e a Bianca Furtado e a Fernanda Lima não têm código.

**Usuários do sistema e Permissões de usuários, entrega 1: testada por ele em 11/nov/2026** ("os testes passaram"). O texto da entrega foi para o HISTORICO.md, e o detalhe está no §14.110. O resto do módulo é a entrega 2, o primeiro da fila.

**Promoções e Encartes, entrega 2 (o preço chega na venda): testada por ele em 10/nov/2026.** Os ajustes que ele pediu na hora foram
feitos no mesmo dia (a etiqueta sem o link da promoção, no PDV e no Pedido; o histórico sem "com senha"); os que ele deixou para depois
estão na revisão geral (itens 10 a 12). O texto da entrega foi para o HISTORICO.md, e o detalhe está no §14.109.

**Promoções e Encartes, entrega 1: testada por ele em 09/nov/2026.** Os ajustes que ele pediu estão na revisão geral (itens 4 a 9) e ficam para ela; o texto da entrega foi para o HISTORICO.md, e o detalhe está no §14.108.

**Estoque das embalagens: feito em 03/nov/2026 e testado por ele em 03-04/nov.** A rodada de correção (os três pacotes, de 20 a 24/nov) foi testada e aprovada por ele em 24/nov; o texto está no HISTORICO.md. O que foi feito está lá e o detalhe no §14.107.

**Calculadora de precificação: testada e aprovada por ele em 04/nov/2026** (HISTORICO.md, §14.101). A observação do teste, várias embalagens na calculadora, está na revisão geral (item 3).

**Custos do E-commerce: concluído em 30/out/2026** (HISTORICO.md, §14.95 a §14.100). O que ficou de fora está na lista da revisão geral.

**Vale-compra e Gateways de Pagamento: concluídos e aprovados por ele** (HISTORICO.md, §14.89 a §14.94). Falta o protótipo da vitrine, no "Próximo da fila".

**Como trabalhamos desde 21/out** (combinado com o usuário depois de gastar 78% da cota semanal em 2 dias, com entregas
de 1 a 3 horas; medido: o executor reaproveitado chegou a 840 mil tokens e 300 ações, e esperar o selo em laço relia
o contexto a cada 10 s): **executor novo a cada entrega** (reaproveitar só num ajuste pequeno logo em seguida); **selo uma
vez, no fim, sem espera em laço**, e durante o trabalho só as suítes que a mudança toca; **defeitos injetados: 3 a 4, só
onde há dinheiro ou regra nova**; o executor **lê por trecho** (grep e linhas), nunca a tela inteira; **uma conversa nova
por módulo**, começando por este arquivo; e o principal **sugere esforço médio** ao executor quando a tarefa é mecânica e
de baixo risco (o usuário decide). Os retornos de teste vêm num pacote só.

## Onde estamos

| etapa | o que mede | hoje |
|---|---|---|
| **Protótipo** | itens do menu que já têm tela HTML validada | **46 de 56 (82%)**, em 97 telas |
| **Produção** | o que já virou sistema de verdade | **não começou** |

Os 82% medem só o protótipo. Nenhuma tela virou sistema de verdade ainda. As fases de produção
(F0 a F8) estão em `docs/arquitetura-roadmap-desk-company.md`.

Eram 90 telas e 45 de 55 itens com tela até 03/nov/2026: Promoções e Encartes entrou no menu já com a lista e a página. Em 10/nov entraram as quatro telas de Usuários e Perfis, em Configurações (o menu não mudou).

| módulo | com tela | falta |
|---|---|---|
| Início | 4 de 4 | nada |
| Cadastros | 12 de 13 | Relatórios de Cadastros |
| Estoque | 13 de 14 | Relatórios de Estoque |
| Vendas | 6 de 9 | Notas Fiscais, Margem de Contribuição, Relatórios de Vendas |
| Logística | 5 de 6 | Relatórios de Logística |
| Finanças | 4 de 5 | Relatórios Finanças |
| Integrações | 1 de 4 | Marketplaces e Hubs, Emissão de Notas Fiscais, Relatórios de Integrações |
| Configurações | hub com 24 telas | Formas de pagamento (a lista fiscal da NF-e) |

O detalhe de cada tela está em `docs/mapa-modulos-desk-company.md`.

## Próximo da fila

Refeita em 10/nov, depois do teste da entrega 2 de Promoções e Encartes e da barganha das quatro perguntas.

**O mapa dos canais de venda foi aprovado por ele em 10/nov/2026** ([docs/mapa-canais-venda-desk-company.md](docs/mapa-canais-venda-desk-company.md)):
11 canais, a escada do preço, os 7 perfis (o dele se chama **Owner**; outros tipos de usuário virão, por isso o perfil é um
cadastro), o preço de atacado no cadastro do produto e o aplicativo de vendas do representante, que vem na produção.

1. **O protótipo da vitrine, já com o encarte dentro dela** (decidido em 28/nov/2026). A peça do encarte, a identidade visual e os criativos saem do ERP e vão para a vitrine de cada loja (Desk Shope e Desk Brands; a Desk Tech terá um sistema de ordens de serviço, e a Desk Flash não tem vitrine). O ERP manda o "pacote do encarte" e grava a foto do produto. As decisões estão no topo de [docs/rascunho-barganha-encarte.md](docs/rascunho-barganha-encarte.md). Seguem valendo as regras da vitrine: o preço de venda riscado e o promocional como o preço; o painel da vitrine não cadastra nem muda preço, manda pedidos ao sistema; o "Ativar preço promocional" dela cria uma promoção só da vitrine, na mesma lista de Promoções e Encartes.
2. **A integração DeskFlix → ERP: parada até ele avisar** que o DeskFlix tem clientes reais (hoje só há clientes de teste). Começa pelo placar (os números). A pendência está no `ROADMAP.md` do DeskFlix, na decisão D15.
3. **Começar a produção, F0** (a decidir; conta nova só com o pedido dele).
4. **Os outros itens pós-MVP** (Margem de Contribuição, Relatórios, Notas Fiscais, Integrações). Módulo novo começa pela
   barganha, com os prints, e já nasce com o exemplo no padrão (§14.73).

**Saiu da fila, por decisão do usuário, e volta quando houver banco de dados:** os alinhamentos de
exemplo (X1 a X7); os painéis dos outros cadastros (C3 a C8); os links V4 e L4, que dependiam dos
alinhamentos; o que sobrou do G3 (a página do romaneio conhecer os 9 romaneios, e "abrir a nota"
na Entrada de Notas, que é o item E3); e as cópias do número da meta (R6), que ele tirou em seguida.

## Decidido, e ainda não feito de propósito

- **A Desk Tech é só assistência de celular** (dito por ele em 30/nov/2026): não vende produto. A película da troca de tela vai embutida na OS, e produto avulso é da Desk Shope. Falta tirá-la das opções de venda do ERP, separando antes o que é opção de venda do que é só citação (71 telas, 7 de Vendas); ele ainda não disse quando. O **estoque oficial de peças dela fica no ERP** (fechado por ele em 30/nov), num depósito só da Desk Tech: o sistema dela consulta, reserva e informa o uso na OS, e o ERP dá baixa. Nada construído; o detalhe está na parte 7 de [docs/plano-integracao-deskflix-erp.md](docs/plano-integracao-deskflix-erp.md).
- **Desconto da venda nossa** (barganha de 20/nov/2026): é uma opção que se aplica, não automática; só sem vendedor (e sem indicação, no Pedido); no Pix e no dinheiro; o percentual é a comissão padrão de Parâmetros de vendas; nunca abaixo do preço mínimo da calculadora (em promoção ou atacado soma até o mínimo, e o resto é cortado com aviso); não pede código nem conta no limite de desconto; vendedor escolhido depois tira o desconto, com aviso.
- **Estoque das embalagens** (barganha de 20/nov/2026; os três pacotes estão feitos e aprovados por ele em 24/nov): o motivo do acerto sai de Motivos de Perda, com a marca "vale para embalagens" (de fábrica: avaria, perda, furto, extravio, consumo próprio, sobra, correção e contagem física), sem fila fiscal; o acerto para menos é prejuízo (quantidade × custo médio), mostrado na Movimentação e num card na tela de Embalagens; as embalagens entram no Inventário ("Produtos / Embalagens"); a embalagem ganha o código EMB-001 e segue ordem → nota → entrada; o "Dar entrada" vira "Dar entrada sem nota"; a Movimentação mostra entradas, baixas no pedido, acertos e contagens.
- **Preço promocional** (barganhado com o usuário em 04/nov/2026; mora em Promoções e Encartes, em Vendas).
  O preço tem um dono só, o sistema: o promocional é cadastrado na aba Preços do produto (ou chega pela planilha da promoção e entra no
  cadastro quando ela é aprovada). O painel da vitrine não cadastra nem muda preço: mostra os produtos da loja e manda pedidos ao
  sistema (auditoria de produto, revisão de preço), que viram notificação; o "Ativar preço promocional" dele cria uma promoção só
  da vitrine, com as mesmas travas, na mesma lista.
  - **Vale onde a promoção for ativada:** as vitrines, o PDV e os vendedores (Pedido de Venda), cada um marcado na promoção. Enquanto
    ela está ativa, o preço entra sozinho, sem senha (a decisão foi tomada ao aprovar). *(Feito na entrega 2, no PDV e no Pedido de Venda; a vitrine vem com o protótipo dela.)*
  - **A exceção na hora:** fora de promoção, o botão "Aplicar preço promocional" no item do PDV e do Pedido de Venda pede senha, e só
    quem tem a permissão no cadastro dele aplica; vai para Confirmações por senha e para o Registro de atividades, e respeita a trava do mínimo. *(Feito na entrega 2.)*
    **Muda (resposta dele em 10/nov):** a permissão é **do gerente**, não do vendedor. O vendedor só tem os preços das promoções e
    encartes ativos; fora disso, preço promocional ou desconto acima do limite dele pede a autorização do gerente. *(Feito na entrega 2
    de Usuários: quem libera é quem tem a ação `promocaoNaHora` na permissão efetiva — o perfil Gerente —, e o pedido é feito com o
    código de autorização dele; a linha passa a mostrar o nome de quem autorizou.)*
  - **Desconto por cima:** o preço promocional não conta como desconto; o desconto máximo do PDV (hoje 10%) vale sobre o promocional,
    com a mesma liberação de hoje. *(Feito na entrega 2.)*
  - **Desconto sem senha, por pessoa** (resposta dele em 10/nov, opção b): o PDV continua dando até 10% sem senha e o gerente libera
    acima disso. O parâmetro já existe (Configurações → PDV, `pdvDescontoMaximoPct`). O limite passa a ser **por pessoa**, num
    campo "desconto máximo sem senha" que só o Owner altera; quem não tem o seu fica com o de Configurações → PDV, e vale
    igual no PDV e no Pedido de Venda (hoje o Pedido não tem limite). *(Feito na entrega 2 de Usuários: o limite do PDV e do Pedido de
    Venda passa a ser o do vendedor da venda — o próprio da pessoa, o do perfil, ou o de Configurações → PDV — e a liberação é pelo
    código do gerente.)*
  - **O excedente do limite por cliente** (resposta dele em 10/nov): continua automático, numa linha a parte pelo preço de venda. Na
    linha, o botão "Aplicar preço promocional no excedente": o gerente põe a senha e diz quantas peças recebem o promocional (todas
    ou uma parte), e a linha se divide. Exemplo dele: o cliente pede 5, o máximo é 2, o gerente negocia e libera mais 2. A peça
    liberada **conta no limite total** da promoção e não passa dele. Vai para o Registro de atividades com quem e quantas.
    *(Feito na entrega 2 de Usuários: o botão "Aplicar preço promocional no excedente" aparece na linha que passou do limite por
    cliente, só para quem pode liberar; o gerente diz quantas peças recebem o promocional, a linha se divide e a peça liberada não
    consome a cota do cliente.)*
  - **O exemplo da nº 1 abre com zero vendido** (resposta dele em 10/nov: "deixa como está"). Os pedidos de exemplo 3 e 8 venderam
    pelo preço de venda e não são refeitos.
  - **Prazos:** 7 dias, até uma data, ou até acabar o estoque (este com limite de 30 dias, em Parâmetros de vendas); e, por produto, um limite de unidades.
    Ao acabar, volta sozinho ao preço de venda. *(Feito na entrega 1.)*
  - **Na vitrine:** o preço de venda riscado e o promocional como o preço (de R$ 149,90 por R$ 99,90). **Vem com o protótipo da vitrine.**
  - **Trava do preço mínimo:** promocional abaixo do mínimo da calculadora não ativa, e a vitrine mostra "Peça revisão de preço".
    Bloqueia de vez; vender abaixo do mínimo de propósito passa pela revisão de preço. *(Feito na entrega 1: a revisão deixa a linha fora.)*
  - **O riscado é verdadeiro:** não ativa se o preço de venda subiu nos últimos 30 dias (referência de mercado, não número da lei;
    CDC art. 37), lido do histórico de preço do produto. *(Feito na entrega 1; os 30 dias estão em Parâmetros de vendas.)*
  - **Sem promocional cadastrado:** o "Ativar" fica apagado e leva ao pedido de revisão de preço. **Vem com o protótipo da vitrine.**
  - **O sistema vê e encerra:** a página do produto mostra "Em promoção até <data>, ativada por <nome> pela <origem>", quem está no
    sistema pode encerrar antes, e a ativação vai para o Registro de atividades. *(Feito na entrega 1.)*
- **Usuários do sistema e Permissões de Usuários** (barganha de 10/nov/2026; a entrega 1 fez tudo o que está abaixo, menos o que diz "entrega 2"; com 15 prints do Olist: Configurações → Geral →
  Usuários do sistema, Perfil de usuários, a página do usuário e as permissões adicionais; o print é o piso da tela):
  - **4 telas em Configurações:** a lista de usuários (no padrão da casa: indicadores, busca, filtros, tabela, painel lateral), a
    página do usuário, a lista de perfis e a página do perfil. A aba "Acesso e Permissões" de Vendedores vira só o vínculo com o usuário.
  - **Um perfil por usuário, mais permissões avulsas** (opção A dele): o perfil diz tudo, e a exceção aparece no próprio usuário.
  - **O código de autorização é separado da senha de entrar** (como o "código para liberação de descontos" do Olist): quem autoriza
    digita o código dele, e o sistema sabe quem autorizou. Resolve a senha mocada de Confirmações por senha.
  - **Desconto sem senha:** o perfil traz um padrão, e a pessoa pode ter um valor próprio, que vale no lugar dele.
  - **A grade é a lista do Olist** (opção B dele): cada tela do menu é um item, e dentro dela as funções concretas (abrir e fechar o
    caixa, relatório, incluir, alterar, cancelar, ver os de outros), com "marcar todos" por aba de módulo. No fim, "Permissões de
    ações": as ações que pedem autorização, as mesmas chaves de Confirmações por senha.
  - **Os perfis de partida** são os do mapa dos canais: Owner (não se edita), Gerente, Supervisor de vendas, Vendedor interno,
    Caixa / vendedor de balcão, Representante externo.
  - **Fora do protótipo:** a confirmação da troca de senha por código no e-mail (só o aviso) e as integrações próprias do Olist.
  - **Entrega 2 (feita em 12/nov/2026, esperando o teste dele):** o código de autorização valendo no lugar da senha mocada nas
    outras telas (quem autoriza digita o código dele e o sistema sabe quem foi), e o PDV e o Pedido de Venda lendo o limite de desconto
    da pessoa. Ver §14.111.
- **Promoções e Encartes** (barganha de 04 e 09/nov/2026; a entrega 1 fez o que está marcado como feito):
  - **Quem:** o gerente e quem tiver a permissão no perfil cria; aprovar pede senha (Confirmações por senha). *(A permissão é mocada, como o resto, até Permissões de Usuários existir.)*
  - **A promoção nasce de UMA loja** (o encarte sai com a marca dela); produtos de outra loja não entram (09/nov).
  - **Situações:** rascunho, em revisão, agendada, ativa, encerrada. Começa e termina sozinha.
  - **A planilha:** SKU (obrigatório), Quantidade (número ou "ESTOQUE" = até acabar o estoque) e Preço promocional (opcional: vazio = o do
    cadastro; diferente = a revisão mostra os dois e o novo entra no cadastro ao aprovar), com o modelo para baixar.
  - **A revisão de ponta a ponta:** cada linha "ok" ou "fora", com o motivo (SKU não encontrado, abaixo do mínimo da calculadora, sem preço
    promocional, preço subiu nos últimos 30 dias, já está em outra promoção); corrige ou tira a linha antes de aprovar.
  - **Produto já em outra promoção** ativa ou agendada que se sobrepõe no período fica "fora", motivo "já está na promoção <nome>" (09/nov).
  - **Depois de aprovada** (igual à Bluesoft): preço e produtos só mudam antes de começar; depois de começar, só antecipar (o início vira
    hoje), prorrogar (nova data final) ou encerrar (09/nov).
  - **Clonar** copia a promoção, com os preços, como rascunho novo (09/nov).
  - **Limite por cliente** (unidades por cliente com o preço promocional), além do limite total por produto ("ESTOQUE" = até acabar o estoque) (09/nov).
  - **"Aplicar X% nos selecionados"** calcula o promocional dos marcados a partir do preço de venda, e passa pela mesma revisão (09/nov).
  - **Quanto vendeu:** o painel mostra as unidades vendidas contra o limite e o faturamento, lidos dos Pedidos de Venda e do PDV (09/nov); desde a entrega 2, só a venda com o preço da promoção.
  - **Menu:** Vendas → "Promoções e Encartes", logo depois do PDV (09/nov).
  - **Histórico de preço do produto** na ficha (data, de, para, quem, origem: cadastro, promoção aprovada, planilha); dele sai a trava dos
    30 dias, e a mesma aba mostra "Em promoção até…" com o link e o encerrar antes (09/nov; ele pediu nesta entrega, mesmo sendo o mais caro).
  - **"Gerar encarte":** entrega 3.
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
  exemplo entre telas prontas. A regra da tela nova está no §14.73 e nas duas skills. **Promoções e
  Encartes** usa os produtos de Cadastros › Produtos (a ficha é a dona do preço); os pedidos de exemplo
  vendem o mesmo SKU em lojas diferentes, e a promoção só conta a venda da loja dela (§14.108).
- **Preço com mais de 2 casas** (usuário, 03/nov/2026: "por hora tranquilo"). Configurações aceita até 10 casas no
  preço (`casasPreco`, hoje 2), mas a digitação a partir dos centavos (§14.105) fixa 2 casas nos campos de preço. Quando
  alguém precisar de mais casas, o campo passa a ler o parâmetro.
- **Taxas reais da loja virtual:** na integração da API da InfinitePay, pesquisar se o Checkout Integrado cobra a tabela do Link ou a da maquininha; o protótipo usa a Bronze (decisão do usuário). A vitrine dá o mesmo desconto Pix.
- **A barra que ficou: caiu em 16/nov/2026.** A decisão de 19/out (Necessidades de Compra, CRM e Metas com barra em 1280) foi reaberta por ele; as três passaram a caber sem barra e a suíte `teste_barra_tabelas.py` passou a exigir isso (`PENDENTES` vazio). Os itens da Ordem de Compra e do Pedido de Venda seguem sem barra, com o código comprido (SKU, GTIN) cortando alguns caracteres em 1280. Detalhe no §14.114.

## Para a próxima revisão geral

A revisão geral de 16-18/nov/2026 fez os 19 itens em cinco pacotes (§14.113 a §14.117; o plano em
[docs/plano-revisao-geral-16nov.md](docs/plano-revisao-geral-16nov.md)) e foi aprovada por ele. A de 26/nov/2026 fez os 4 pedidos
que ele tinha deixado (§14.123), e o pacote de 28/nov as 5 oportunidades que ela achou (§14.124); as duas foram aprovadas. **A lista está vazia até o próximo pedido dele.** O que ele pedir
"para a próxima revisão" entra aqui, e não se conserta antes de ele mandar.

## Esperando decisão do usuário

As quatro perguntas da entrega 2, o mapa dos canais e a barganha de Usuários e Permissões foram respondidos em 10/nov e estão em "Decidido". Falta:

1. **Reenviar as skills do ERP pelo claude.ai, se quiser.** As regras que o Claude segue no ERP
   (o padrão de tela e o portão de qualidade) existem em dois lugares: nesta máquina, onde são
   atualizadas a cada entrega, e na conta dele no claude.ai, de onde o plugin foi enviado. A cópia
   da conta ficou com o texto antigo. Só faz diferença se ele trabalhar no ERP fora deste
   computador; para atualizar, reenvia por lá a pasta
   `C:\Claude AI\Skills\Skills ERP System\desk-company-erp`.

## O que está no HISTORICO.md

O que cada entrega fez e como foi testada; o balanço de 15/out/2026 (o que existe, o que ganhamos, a projeção e as
prioridades); o que continua sendo dado de exemplo; e o que ficou de fora da Movimentação de Estoque, de Necessidades de
Compra e de Giro, de propósito.

## Para retomar numa conversa nova

1. Abra o editor na pasta `C:\Claude AI\Desk Company`.
2. Primeira mensagem: "vamos para onde paramos", com os prints do próximo módulo, se for o caso. É
   para ler este arquivo e seguir do próximo da fila. O `HISTORICO.md` só se abre quando precisar do passado.
3. Para ver as telas: `node _ferramentas/servidor.js` na pasta `ERP System`, e depois
   `http://localhost:3000/<pasta>/<arquivo>`. O servidor cai quando a sessão fecha.
4. Antes de dar algo por pronto: `python selo.py --rodar` na pasta `_ferramentas`.
5. Commit e envio ao GitHub a cada entrega (liberado pelo usuário em 13/out/2026). Nada é publicado
   na Cloudflare ainda.
