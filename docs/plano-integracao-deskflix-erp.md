# Plano: a primeira integração, DeskFlix → ERP

*Rascunho de 28/nov/2026, para barganhar com o usuário. Nada foi construído e nada muda no DeskFlix sem ele aprovar.
O DeskFlix é tocado por outro assistente (Antigravity); a parte 4 é o que levar para lá.*

## 1. O ponto de partida

| | DeskFlix | ERP |
|---|---|---|
| estado | no ar: site `deskflix.com.br`, APK, painel, banco no Supabase, tudo publicado na Cloudflare, código no GitHub | protótipo HTML com dados de exemplo; sem banco ainda |
| clientes | tabela `clientes`: nome, usuário, telefone, plano, início, vencimento, bloqueado, em teste, revendedor. O e-mail aparece só no pedido do site (`pedidos_site`) | cadastro completo: nome, CPF/CNPJ, nascimento, celular, e-mail, endereço, "Cliente desde", **Loja de cadastro** |
| dinheiro | `pagamentos` (o que entrou, por cliente), `pedidos_site` e `transacoes_pix` (vendas do site), despesas operacionais pelo painel (`painel_salvar_despesa_operacional`) | Contas a Receber, Contas a Pagar, Caixa, Dashboard |

Regra da casa: **cada sistema tem a sua conta.** O ERP vai ter o banco dele, numa conta própria. Então os dois não dividem
banco: o DeskFlix **publica** um resumo, e o ERP **busca**. Um não escreve no banco do outro.

## 2. O que passa do DeskFlix para o ERP, em três degraus

**Degrau 1: os números (primeiro, e já serve).** Um resumo por dia e por mês:
- clientes ativos, em teste, vencidos, bloqueados;
- clientes novos e cancelados (que não renovaram) no período;
- quantos por plano;
- receita do período (pagamentos e vendas do site, por forma de pagamento);
- despesas do período (as operacionais do painel);
- o resultado (receita − despesas).

**Degrau 2: os clientes.** Cada cliente do DeskFlix aparece em Clientes do ERP, com "Loja de cadastro = Desk Flix". Esse é o
passo que cria o **cadastro único do ecossistema**: a mesma pessoa, vista por todas as lojas, com aniversário, para o "mês
grátis" no DeskFlix ou o cupom na vitrine da Desk Shope ou da Desk Brands.

**Degrau 3: cada recebimento.** Cada pagamento do DeskFlix vira um recebimento em Finanças (Contas a Receber/Caixa), em vez
de só o total do mês. Fica para quando o ERP estiver em produção.

## 3. Como a ponte funciona

- **No DeskFlix:** uma função no Supabase só de leitura, `erp_resumo(periodo)`, e depois `erp_clientes(desde)`. Ela devolve
  os números já somados, em JSON. Fica protegida por uma **chave só da integração**: não é a chave pública do app nem a chave
  mestra do banco. Se vazar, troca-se só ela, e ela não dá acesso a mais nada.
- **No ERP, hoje (protótipo):**
  - Uma tela "Desk Flix" mostra os números no formato exato que a função vai devolver. Ela fica dentro de Integrações, ou é
    um bloco no Dashboard.
  - Enquanto o ERP não tem servidor, os dados de exemplo seguem esse formato.
  - A chave **nunca** entra numa tela nem no GitHub.
  - Se ele quiser ver dado real já no protótipo: um script local busca o resumo com a chave guardada fora do repositório e grava
    um arquivo que a tela lê. Esse arquivo também fica fora do GitHub.
- **No ERP, em produção:** o servidor do ERP busca o resumo de hora em hora, ou uma vez por dia, e guarda no banco dele. Os
  clientes vêm só os novos e os alterados desde a última busca.

## 4. O que o DeskFlix precisa mudar (para levar ao assistente de lá)

**Cadastro do cliente mais completo,** no padrão do ERP:

| campo | obrigatório? | onde pedir |
|---|---|---|
| nome completo (nome e sobrenome) | sim (hoje é só "nome") | site e painel |
| celular/WhatsApp | sim (já existe) | site e painel |
| e-mail | sim | site (já pede no pedido; passa a ficar no cliente) |
| data de nascimento | sim | site e painel |
| CPF | não (opcional) | site e painel |
| código do cliente DF-00001 | automático | — |
| CEP, cidade e UF | não | área do cliente ("Minha conta"), depois |
| aceite de receber ofertas, com a data | sim (uma caixa de marcar) | site |
| origem (site, revendedor, painel) | automático | — |

**Por que o aceite de ofertas:** a LGPD pede que o cliente saiba que os dados vão ser usados para mensagem de aniversário e
cupom de outras lojas do grupo. Vai numa linha na política de privacidade do site e numa caixa de marcar no cadastro.

**Os clientes de hoje:** os que já existem ficam sem nascimento e sem e-mail. O painel pode pedir no próximo pagamento, ou a
área do cliente pede ao entrar. Ninguém é bloqueado por isso.

**As duas funções** `erp_resumo` e `erp_clientes`, com a chave só da integração, e um teste que confere os números contra o
painel (o resumo tem de bater com o Dashboard e com Custos e Lucro do próprio DeskFlix).

## 5. O que muda no ERP (protótipo)

1. **Desk Flix entra como loja** em Lojas Desk, do tipo "assinatura digital". Ele vira opção em "Loja de cadastro", nos
   filtros e no Dashboard.
2. **A tela "Desk Flix"**, com os números do degrau 1, no padrão das telas de painel: indicadores no topo, a evolução mês a mês
   e a divisão por plano.
3. **Clientes** passam a aceitar o filtro "Loja de cadastro = Desk Flix" e mostram a origem.
4. **Aniversariantes do mês** (pedido dele para todo o ecossistema): uma lista em Clientes ou no CRM. Ela vira a base da
   mensagem de aniversário e do cupom.

## 6. Decidido em 28/nov/2026

**A integração está parada até o usuário avisar.** Hoje o DeskFlix só tem clientes de teste, que sujariam os números. Quando
houver clientes reais e o DeskFlix estiver rodando 100%, ele avisa, e a ponte começa pelo degrau 1 (o placar). A pendência
está registrada no `ROADMAP.md` do DeskFlix (decisão D15), para o assistente de lá saber o que precisa.

1. **A mesma pessoa em lojas diferentes se reconhece por nome completo + data de nascimento.** Os dois são obrigatórios em
   todo cadastro de pessoa física do ecossistema.
   - Na comparação, o nome é padronizado: MAIÚSCULAS, sem acento e sem espaço duplo.
   - O CPF existe em todos os cadastros, mas é **opcional**. Quando os dois cadastros têm CPF, ele desempata: CPF diferente não
     é a mesma pessoa. Com o crescimento da base, homônimos nascidos no mesmo dia vão aparecer, e o CPF é o que amarra.
2. **No ERP, CPF e CNPJ deixam de ser obrigatórios.** O combinado é sempre se esforçar para colher o máximo de informação, e
   quem cadastra direto no ERP já põe o documento. O nascimento passa a obrigatório para pessoa física. Empresa não tem
   nascimento: fica com a razão social obrigatória.
3. **Cada loja gera sozinha o código do cliente com o prefixo dela,** em sequência, sem mostrar a ninguém na hora de cadastrar:
   DS (Desk Shope), DB (Desk Brands), DT (Desk Tech), DF (DeskFlix) e FL (Desk Flash, que é a transportadora, um terceirizado
   próprio do ecossistema). Por exemplo, DS-00001, DS-00002... O código nunca muda nem é reaproveitado. A mesma pessoa pode ter
   um código em cada loja; no ERP ela é uma ficha só, com todos os códigos.
   A Desk Flash **não é loja** e não entra em Lojas Desk: ela terá um site próprio, mais à frente, e o prefixo FL fica para os
   clientes dela.
4. **O Desk Flix entra como loja no ERP.**

## 7. Quem vende e quem presta serviço (dito pelo usuário em 30/nov/2026)

| operação | o que manda ao ERP | o que o ERP faz |
|---|---|---|
| Desk Shope e Desk Brands (têm vitrine) | pedidos | o fluxo inteiro: separação, expedição, frete |
| Desk Tech | ordens de serviço (OS) prestadas, e os clientes | recebe a informação e dá baixa nas peças usadas |
| Desk Flash (bem mais à frente) | pedidos de frete prestados, e os clientes | só recebe a informação |
| DeskFlix | assinaturas, como serviço prestado, e os clientes | só recebe a informação |

- **Serviço prestado não gera separação, expedição nem frete no ERP.** Ele chega pronto, só como informação do que foi feito.
- **O padrão é o mesmo para todas:** o cadastro de cliente, o código com o prefixo da operação e a ponte só de leitura.
- **A Desk Flash sai da "Loja de cadastro" do cliente** até o sistema dela existir. O prefixo FL fica reservado para ela.

### A Desk Tech é só assistência (decidido por ele em 30/nov/2026)

- **Ela não vende produto:** só faz manutenção de celular.
- **Item que faz parte do serviço vai embutido na OS.** Exemplo: a película da troca de tela entra no orçamento, porque ajuda a
  proteger a tela nova e faz parte da garantia. Não vira venda separada.
- **Produto avulso é da Desk Shope.** Quem quer, por exemplo, um carregador é indicado para lá. Ele não entra na OS.
- **Consequência, ainda não feita:** tirar a Desk Tech das opções de venda do ERP. O nome dela aparece em 71 telas (7 de Vendas),
  e nem toda citação é opção de venda: é preciso separar uma da outra antes. Ela continua existindo como operação, para os
  clientes (DT), as finanças e os resultados.

### O estoque de peças da Desk Tech (decidido por ele em 30/nov/2026, nada construído)

**Decisão: o estoque oficial fica no ERP, num depósito só da Desk Tech. O sistema dela consulta o saldo e usa a peça na
OS.** Ter dois estoques oficiais traria entrada em dobro e saldos diferentes.

| fica no ERP | fica no sistema da Desk Tech |
|---|---|
| cadastro da peça, fornecedor, compra e entrada de nota | cliente, aparelho, defeito, orçamento, técnico e garantia |
| custo, saldo, transferência, inventário, perdas e reposição | a peça separada e a peça usada em cada OS |

1. A peça é comprada e entra pelo ERP, no depósito da Desk Tech.
2. O sistema da Desk Tech mostra o saldo. Com o orçamento aprovado, a peça fica reservada para a OS.
3. O técnico confirma a peça usada, e o ERP dá baixa pelo custo. OS cancelada antes do uso libera a reserva.
4. Com o valor cobrado na OS e o custo das peças e da película, o ERP calcula o resultado do serviço, antes da mão de obra e das
   outras despesas.

- **A baixa de peça é a exceção ao "só recebe a informação".** Continua sem pedido, separação, expedição e frete. Quem muda o
  saldo é sempre o ERP: um sistema não escreve no banco do outro.
- **Cada uso tem um código único,** para a mesma peça não ter baixa duas vezes se a mensagem se repetir.
- **Se a ligação cair,** a OS continua, e o uso fica na fila até o ERP voltar. O saldo mostrado pode estar desatualizado, e a
  divergência aparece para conferência.
- **Peça de assistência não aparece para venda** no PDV, no Pedido, nas promoções nem nas vitrines.
- **A película pode existir nos dois depósitos:** no da Desk Shope, para vender, e no da Desk Tech, para usar na OS. O que passa de
  um para o outro sai por transferência. Se as empresas tiverem CNPJs diferentes, o contador define o documento.

**O que já existe no ERP:** o depósito com "Loja Desk vinculada", compra, entrada de notas, transferência, inventário, acerto e
movimentação. **O que falta:** o tipo "peça de assistência" (fora da venda), a reserva e a baixa por OS, a devolução de peça
com defeito ao fornecedor (garantia) e a ponte.

**A combinar quando o projeto da Desk Tech começar:** os modelos de celular compatíveis e a qualidade de cada peça, quais peças
precisam de lote ou número de série, e as perdas (peça quebrada na bancada ou com defeito).

### Ainda a decidir com ele

1. Quando a Desk Flash entregar um pedido da Desk Shope ou da Desk Brands, o frete é custo da loja e receita da Flash. Proposta:
   mostrar os dois valores em cada empresa e descontar essa parte no total do grupo, para não contar em dobro. A separação e a
   expedição desse pedido continuam no ERP, porque ele é da loja.
