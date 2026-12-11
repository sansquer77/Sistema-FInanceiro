---
tipo: adr
area: frontend-v2
status: implementado
versao: 1.5
atualizado: 2026-12-11
relacionados:
  - "[[0002-modularizacao-frontend]]"
  - "[[0008-licenca-apache-2-0]]"
  - "[[../specs/frontend-fundacao-v2]]"
  - "[[../distribuição]]"
  - "[[../design/design-system]]"
tags: [adr, "area/frontend-v2", "status/implementado"]
aliases: ["Dependências do frontend v2", "ApexCharts, IMask e Command Palette"]
---

# ADR-0013 — Dependências e primitives do frontend v2

> [!info] Status
> **implementado** · versão: `1.5` · área: `frontend-v2` · atualizado em 2026-12-11 · relacionados: [[0002-modularizacao-frontend]], [[0008-licenca-apache-2-0]], [[../specs/frontend-fundacao-v2]], [[../distribuição]], [[../design/design-system]]

## Contexto

A fundação da v2 pretende elevar a qualidade dos gráficos, padronizar a digitação de dinheiro e datas, oferecer uma Command Palette por `Cmd+K`/`Ctrl+K` e manter listas extensas responsivas por virtualização. O frontend atual usa HTML, CSS e ES Modules nativos, sem build step, funciona offline e é distribuído sob Apache-2.0.

As escolhas precisam respeitar essas restrições. ApexCharts oferece API para JavaScript sem framework, mas as versões atuais deixaram de usar licença MIT e adotaram condições relacionadas a receita e redistribuição. IMask é uma biblioteca vanilla sem dependências. O pacote `cmdk` é um componente React e requer React, JSX já compilado e dependências transitivas; sua adoção literal criaria uma exceção estrutural desproporcional para um único componente.

## Decisão

### ApexCharts

- Adotar **ApexCharts 4.7.0**, última linha validada nesta decisão sob licença MIT.
- O arquivo minificado e o texto da licença serão vendorizados no repositório e incluídos nos pacotes offline.
- O runtime nunca carregará ApexCharts por CDN.
- Atualização para a linha 5 ou posterior fica bloqueada até revisão explícita de licença e novo ADR.
- Somente recursos presentes na versão fixada e compatíveis com o design system podem ser utilizados.
- A integração ficará atrás de um adaptador local, evitando que views construam configurações divergentes ou dependam diretamente de detalhes da biblioteca.

### Animações e estabilidade

O adaptador desativa animações iniciais, graduais e dinâmicas em todos os navegadores, com precedência sobre as opções das views. A perda de transições decorativas é aceita para reduzir trabalho de renderização e possíveis picos de memória; séries, tooltips e interações permanecem iguais. Desativar somente quando `prefers-reduced-motion` estiver ativo não cobre usuários do Safari sem essa preferência. Não se altera a biblioteca vendorizada.

Esta medida não comprova a resolução dos recarregamentos. Além do descarte de instâncias substituídas ou removidas, o observador compartilhado acompanha mudanças de `hidden` em ancestrais: destrói gráficos ocultos e preserva só a última configuração de apresentação até a reabertura. Configurações são removidas junto com o contêiner ou no reset da sessão. Isso cobre abas e drawers sem espalhar callbacks de limpeza por cada view. O trade-off é recriar o gráfico ao retornar e reter seus dados/opções locais enquanto o contêiner existe; não há recarga de API. A validação de estabilização de memória real continua necessária. Visibilidade controlada exclusivamente por CSS, sem `hidden`, não faz parte deste mecanismo.

### IMask

- Adotar **IMask 7.6.1**, versão fixada e validada nesta decisão sob licença MIT.
- O artefato browser será vendorizado em `web/vendor/imask/7.6.1/`, sem CDN e sem instalar runtime Node no app.
- O adaptador único `input-mask.js` isola views da biblioteca, aplica máscaras monetárias e de data, gerencia ciclo de vida e garante que o valor submetido permaneça compatível com os parsers existentes (formato brasileiro para moeda).
- Máscara é assistência de entrada, nunca regra de negócio: o backend continua validando valores e datas.

### Command Palette

- Incorporar o **contrato de experiência associado ao cmdk** — busca incremental, agrupamento, seleção por teclado, estado vazio e abertura por `Cmd+K`/`Ctrl+K` — mas **não incorporar o pacote React `cmdk`**.
- Implementar a palette como ES Module nativo em `web/modules/command-palette.js`, reutilizando `<dialog>`, `role="dialog"`, `role="listbox"`, `aria-activedescendant`, foco confinado e restauração ao elemento anterior.
- Comandos navegam para views, abrem a busca global (`/`), alternam preferências locais (privacidade, tema, densidade) e abrem ajuda contextual; ações destrutivas abrem os modais de confirmação existentes em vez de executar diretamente.
- O comando `/` permanece reservado à busca global atual; `Cmd+K`/`Ctrl+K` abre a nova palette.
- Adotar literalmente `cmdk` exigiria React e um bundle especial, contrariando [[0002-modularizacao-frontend]]; essa alternativa só pode ser reaberta por novo ADR que justifique a mudança de stack.

### Virtualização

- Implementar virtualização de listas longas internamente, sem dependência externa.
- Cada lista virtualizada deve calcular a janela visível a partir de `scrollTop`, altura da viewport, altura medida/estável da linha e overscan.
- O DOM conterá apenas a janela visível e linhas de segurança; espaçadores superior e inferior preservarão a altura e a posição aparente do conjunto completo.
- A virtualização pertence a um utilitário compartilhado e não pode alterar ordenação, filtros, paginação, seleção, foco ou semântica financeira.

## Empacotamento e cadeia de fornecimento

- Dependências browser ficam em `web/vendor/<biblioteca>/<versao>/` ou estrutura equivalente explícita.
- Cada dependência deve incluir versão, URL de origem, hash SHA-256 do arquivo versionado, hash do artefato upstream e licença no inventário de terceiros.
- Transformações inevitáveis, como renomear um arquivo interno do pacote ou remover uma referência a source map, devem ser registradas no inventário; o manifesto `web/vendor/SHA256SUMS` verifica os bytes efetivamente versionados.
- A atualização de um artefato vendorizado exige revisão de licença, notas de versão e testes de regressão.
- `scripts/verify-vendor.sh` deve rodar nos três workflows de distribuição antes do empacotamento; divergência deve falhar o build.
- O Git não deve normalizar os arquivos vendorizados: `web/vendor/** -text` é uma regra obrigatória de `.gitattributes`.
- O app não faz download dessas dependências em runtime e continua plenamente funcional offline.
- Código vendorizado não é editado manualmente; customizações ficam nos adaptadores locais.

## Consequências positivas

- Gráficos ganham interatividade e consistência sem framework ou build step.
- Máscaras deixam de ser implementadas repetidamente em formulários.
- A Command Palette melhora navegação por teclado sem introduzir React.
- Listas grandes reduzem custo de DOM e renderização.
- Versões, hashes e licenças ficam auditáveis nos pacotes.

## Consequências negativas e limites

- ApexCharts fica congelado em uma versão MIT anterior; correções posteriores exigem avaliação jurídica e técnica.
- Artefatos vendorizados aumentam o tamanho do pacote.
- A aplicação assume responsabilidade pelo ciclo de vida das instâncias de gráficos e máscaras.
- A palette nativa não reutiliza código do pacote `cmdk`; reutiliza apenas o padrão de interação.
- Virtualização com altura variável não faz parte do primeiro contrato e exigiria medição/cache mais complexos.

## Alternativas consideradas

| Alternativa | Decisão |
|---|---|
| ApexCharts atual via CDN | Rejeitada: quebra operação offline, reprodutibilidade e controle de licença. |
| ApexCharts atual vendorizado | Rejeitada nesta fundação: licença atual não é compatível de forma geral com a promessa Apache-2.0 e redistribuição irrestrita do app. |
| Manter todos os gráficos SVG próprios | Rejeitada como direção geral: perpetua implementações duplicadas e limita acessibilidade/interação; pode permanecer apenas onde o gráfico especializado não se adapte ao ApexCharts. |
| Instalar React e `cmdk` somente para a palette | Rejeitada: custo de runtime, build e manutenção desproporcional. |
| Biblioteca externa de virtualização | Rejeitada inicialmente: o contrato de linha fixa e janela visível é pequeno e pode ser implementado de forma nativa. |

## Changelog

- `1.5` — 2026-12-11 — Inventário de terceiros passa a separar hash do arquivo versionado e do upstream, registrar transformações e validar os bytes pelo CI com `scripts/verify-vendor.sh`.
- `1.4` — 2026-09-04 — Command Palette nativa implementada em `web/modules/command-palette.js` com contrato de experiência cmdk (busca, agrupamento, teclado, foco) sem React; comandos delegam a ações existentes e não executam operações destrutivas diretamente.
- `1.3` — 2026-09-04 — IMask fixado na versão 7.6.1, vendorizado em `web/vendor/imask/7.6.1/` e integrado via `web/modules/input-mask.js`; adaptador preserva formato brasileiro enviado ao backend e gerencia ciclo de vida em formulários dinâmicos/logout.
- `1.2` — 2026-08-31 — Suspensão/restauração centralizada por `hidden`, com limpeza de configurações na remoção e no reset da sessão.
- `1.1` — 2026-08-31 — Desativação global de animações como mitigação de renderização/memória, preservando interações e explicitando limites da limpeza de telas ocultas.
- `1.0` — 2026-08-30 — Definidos ApexCharts 4.7.0 MIT e IMask vendorizados, Command Palette nativa com contrato cmdk e virtualização compartilhada sem dependência.

## Relacionados

- [[0002-modularizacao-frontend]]
- [[0008-licenca-apache-2-0]]
- [[../specs/frontend-fundacao-v2]]
- [[../distribuição]]
- [[../design/design-system]]
