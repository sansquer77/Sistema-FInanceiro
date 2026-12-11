---
tipo: spec
area: usuario
status: implementado
versao: 1.16
atualizado: 2026-12-11
relacionados:
  - "[[frontend-modularizacao]]"
  - "[[../arquitetura|Arquitetura]]"
  - "[[../distribuição|Distribuicao]]"
  - "[[../requisitos|Requisitos]]"
tags: [spec, "area/usuario"]
aliases: ["Sobre o App", "Sobre"]
---

# Sobre o App

> [!info] Status
> **implementado** · versão: `1.16` · área: `usuario` · atualizado em 2026-12-11 · relacionados: [[frontend-modularizacao]], [[../arquitetura|Arquitetura]], [[../distribuição|Distribuicao]], [[../requisitos|Requisitos]]

## Problema

O usuário precisa encontrar, dentro do próprio app, uma explicação curta sobre o objetivo do Sistema Financeiro, suas funcionalidades principais, dados de desenvolvimento, contato de suporte e condições mínimas de uso local ou em rede.

## Usuário

Usuários finais e mantenedores que usam o Sistema Financeiro localmente, instalam o pacote em outra máquina ou precisam orientar outra pessoa sobre o app.

## Jornada

1. Usuário autenticado abre o grupo **Usuário** no menu lateral.
2. Acessa o item **Sobre**.
3. Visualiza uma tela informativa com descrição do app, funcionalidades, dados de desenvolvimento e infraestrutura mínima.
4. Usa o contato informado para dúvidas, sugestões ou bugs.

## Dados

- `descricao`: texto estático e sucinto sobre o objetivo do app, sem repetir o título do módulo.
- `funcionalidades`: lista estática de capacidades principais.
- `desenvolvedor`: nome do responsável pelo desenvolvimento.
- `versao_atual`: versão atual do sistema exibida para identificação do que está rodando, lida dos metadados centralizados do app.
- `tecnologias`: lista estática de tecnologias usadas.
- `contato`: e-mail para dúvidas, sugestões e bugs.
- `infraestrutura_minima`: requisitos mínimos para uso local e em rede.

## Regras

- O apoio via Buy Me a Coffee aparece exclusivamente na tela Sobre como link local para `https://www.buymeacoffee.com/sansquerh`, aberto em nova aba somente após clique. Não carregar script, iframe ou botão flutuante global de terceiros.

- A tela **Sobre** deve ficar no grupo **Usuário** do menu lateral.
- A tela deve ser somente leitura e não deve criar tabelas, arquivos de dados ou chamadas externas.
- O conteúdo deve mencionar o objetivo principal: controle financeiro local, privado e simples.
- As funcionalidades devem cobrir contas, cartões, lançamentos, categorias/tags, limites, relatórios, cockpit, planejamento, saúde financeira, portfólio (renda fixa, ações, fundos, cripto, poupança e previdência), importação, histórico/auditoria, instruções e preferências/segurança.
- Os dados de desenvolvimento devem informar:
  - Desenvolvedor: Sansquer.
  - Versão atual do sistema, a partir do endpoint de metadados do app.
  - Tecnologias utilizadas no app.
  - Contato: `darksansquer@gmail.com`.
- A versão de produto deve partir de `1.0.50`, ficar centralizada em `financeiro/app_metadata.py`, ser exposta por `/api/app-info` e seguir versionamento semântico:
  - `PATCH` (`3.0.5` → `3.0.6`): correção compatível, segurança, desempenho ou ajuste operacional sem nova capacidade relevante para o usuário.
  - `MINOR` (`3.0.5` → `3.1.0`): nova funcionalidade ou capacidade relevante, compatível com os fluxos e dados existentes.
  - `MAJOR` (`3.0.5` → `4.0.0`): mudança incompatível em fluxo, regra, dados, configuração ou operação que exija migração/ação dos usuários ou operadores.
  - Mudanças somente em documentação, testes, comentários ou refatorações sem efeito observável não incrementam a versão do produto.
- Agentes e mantenedores devem sugerir explicitamente o incremento recomendado (`PATCH`, `MINOR`, `MAJOR` ou nenhum incremento) ao concluir mudanças, sem atualizar a constante automaticamente salvo pedido explícito ou spec aplicável.
- A infraestrutura mínima deve distinguir uso local e uso em rede/LAN.
- O uso em rede deve ser descrito como adequado apenas para rede confiável; acesso remoto deve usar HTTPS/reverse-proxy.
- A tela deve respeitar o design system existente, sem introduzir nova identidade visual.
- O painel principal não deve repetir o rótulo **Sobre** acima de **Sistema Financeiro**, pois o módulo já informa esse contexto no cabeçalho da página.
- O texto descritivo do painel principal deve aproveitar a largura disponível do card antes de quebrar linha, evitando sensação de coluna estreita em telas largas.
- O texto de **Tecnologias** deve refletir a stack vigente: Python 3 + servidor HTTP da biblioteca padrão, SQLite, HTML/CSS/JS com ES Modules sem build step, PyInstaller, criptografia local de segredos, SMTP local, fontes de cotações (Yahoo Finance, CoinGecko, Banco Central SGS, Mais Retorno) e IA externa opcional.

## API e dados

- `GET /api/app-info`: retorna metadados públicos do app, incluindo `name` e `version`.
- Nenhuma tabela nova.
- Nenhum dado persistido.

## Critérios de aceite

- Dado um usuário autenticado, quando abre o menu **Usuário**, então vê o item **Sobre**.
- Dado o item **Sobre**, quando acionado, então a tela exibe título e conteúdo informativo sem formulário mutável.
- Dada a tela **Sobre**, quando lida, então contém descrição sucinta, funcionalidades principais, versão atual, dados de desenvolvimento, tecnologias, contato e infraestrutura mínima.
- Dado o app em viewport estreita, quando a tela **Sobre** é aberta, então o conteúdo permanece legível e sem overflow horizontal.
- Dado o app em tema claro ou escuro, quando a tela **Sobre** é aberta, então usa os tokens visuais existentes e mantém contraste legível.
- Dada uma viewport larga, quando a tela **Sobre** é aberta, então a descrição do app no painel principal ocupa a largura disponível do card sem quebra prematura.

- Dada qualquer tela diferente de Sobre, quando exibida, então nenhum botão flutuante de apoio aparece.
- Dada a tela Sobre, quando aberta, então o link de apoio está disponível sem carregar recursos de terceiros; somente o clique abre a página externa.

## Fora de escopo

- Tela de changelog/versionamento automático.
- Captura automática de commit.
- Formulário de contato, envio de e-mail ou abertura de cliente externo.
- Diagnóstico automático da máquina ou da rede.

## Plano de implementação desta correção

- [x] Implementar os comportamentos descritos sem alterar regras financeiras.
- [x] Testar sucesso, falha, concorrência e contratos de apresentação aplicáveis.

## Changelog

- `1.16` — 2026-12-11 — Versão do app elevada para `2.2.2` (PATCH), identificando a correção de segurança do instalador macOS (GHSA-qpv9-v244-pjr7).
- `1.15` — 2026-12-10 — Versão do app elevada para `2.2.1` (PATCH), consolidando a correção de configuração e acesso em rede, especialmente no launcher Windows.
- `1.14` — 2026-11-26 — Versão do app elevada para `2.2.0` (MINOR), consolidando a revisão visual premium, a adaptação a desktops compactos e a equalização das telas restantes.
- `1.13` — 2026-10-20 — Versão do app elevada para `2.1.2` (PATCH), acompanhando ajustes compatíveis de apresentação no formulário de investimentos.
- `1.12` — 2026-09-11 — Versão do produto elevada para `2.0.1` como PATCH da correção de resgates fracionários e da precisão de oito casas do Portfólio.
- `1.11` — 2026-08-31 — Widget global removido; apoio disponível somente pelo link local na seção Contato da tela Sobre. Contrato HTML verifica localização e ausência do script externo.

- `1.10` — 2026-08-31 — Especificadas correções de resposta visual, carregamento e escopo do apoio, conforme regras acima.

- `1.9` — 2026-08-20 — Sincronizada a data do callout de status com o frontmatter; sem alteração de comportamento.
- `1.8` — 2026-08-10 — Dados de desenvolvimento atualizados na tela Sobre: desenvolvedor passa a ser **Sansquer** e contato `darksansquer@gmail.com`.
- `1.7` — 2026-08-08 — Tela Sobre atualizada: novo texto de funcionalidades e tecnologias refletindo a stack vigente e widget opcional Buy Me a Coffee ao lado do contato (recurso externo, não bloqueia sem internet).
- `1.6` — 2026-07-31 — Versão atual do app elevada para `1.0.52` após ajustes compatíveis de UX no Cockpit.
- `1.5` — 2026-07-31 — Política de versionamento do produto formalizada com critérios para PATCH, MINOR, MAJOR e casos sem incremento de versão.
- `1.4` — 2026-07-27 — Ajustado layout do texto descritivo no painel principal para usar melhor a largura disponível; versão do app elevada para `1.0.51`.
- `1.3` — 2026-07-27 — Versão do sistema centralizada em metadado do backend, exposta via endpoint e exibida na tela Sobre; versão inicial convencionada como `1.0.50`.
- `1.2` — 2026-07-27 — Tela Sobre passa a exibir a versão atual do sistema para identificação do app em execução.
- `1.1` — 2026-07-24 — Removida repetição do rótulo Sobre no painel principal.
- `1.0` — 2026-07-24 — Criada tela **Sobre** no menu Usuário com descrição, funcionalidades, desenvolvimento, tecnologias, contato e infraestrutura mínima.

## Relacionados

- [[frontend-modularizacao]]
- [[../arquitetura|Arquitetura]]
- [[../distribuição|Distribuicao]]
- [[../requisitos|Requisitos]]
