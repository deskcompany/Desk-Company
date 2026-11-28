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

1. **A mesma pessoa em lojas diferentes se reconhece por nome completo + data de nascimento.** Os dois são obrigatórios em
   todo cadastro de pessoa física do ecossistema. O CPF existe em todos os cadastros, mas é **opcional**: ele é pedido quando
   precisa de nota fiscal.
   - Na comparação, o nome é igualado sem acento, maiúscula nem espaço duplo.
   - Se os dois cadastros tiverem CPF e ele for diferente, não é a mesma pessoa.
   - **Muda no ERP:** hoje o cadastro de cliente exige o CPF/CNPJ. Para pessoa física, o CPF passa a opcional e o nascimento a
     obrigatório. Empresa (CNPJ) não tem nascimento: segue com razão social e CNPJ obrigatórios.
2. **Cada loja dá ao cliente um código com o prefixo dela**, gerado sozinho, por exemplo DS-00001 na Desk Shope e DF-00001
   no DeskFlix. A mesma pessoa pode ter um código em cada loja; no ERP ela é uma ficha só, que guarda os códigos de todas as
   lojas onde tem cadastro. O prefixo da Desk Flash ainda está para ser decidido, porque "DF" já ficou com o DeskFlix.
3. **O Desk Flix entra como loja no ERP.**
4. Ainda em aberto: começar só pelo degrau 1 (os números) ou pelo 1 e o 2 juntos. A recomendação é o 1 primeiro.
